#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把读出标签与纠错表/规范对照，生成 label_map.json（改前→改后 + 原因）。

用法:
    python3 build_label_map.py --labels work/labels.json --glossary work/glossary.csv \
        --lang bilingual --out work/label_map.json
"""
import argparse
import csv
import json
import os
import re
import sys

# 常见符号/单位写法问题（规范见 rules/text_rules.md）
RULES = [
    (re.compile(r"(?<=\d)ug/"), "µg/", "ug → µg"),
    (re.compile(r"(?<=\d)um\b"), None, "um → µm 需人工确认（避免与英文单词混淆）"),
    (re.compile(r"(?<=\d)L(?![a-z])"), None, "单位用 L，检查是否漏空格"),
    (re.compile(r"\b(c|C)elsius\b"), None, "改用 °C"),
    (re.compile(r"(?<=\d) %"), "%", "百分号前不加空格"),
    (re.compile(r"  +"), " ", "多余空格"),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--labels", required=True)
    ap.add_argument("--glossary", default=None)
    ap.add_argument("--lang", default="zh", choices=["zh", "en", "bilingual"])
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    labels = json.load(open(args.labels, encoding="utf-8-sig")).get("labels", [])
    glossary = {}
    if args.glossary and os.path.exists(args.glossary):
        with open(args.glossary, encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                w = (row.get("wrong") or "").strip()
                if w:
                    glossary[w] = {"right": (row.get("right") or "").strip(),
                                   "note": (row.get("note") or "").strip()}

    out_labels, changes, unresolved = [], [], []
    for lab in labels:
        lid = lab.get("id")
        before = (lab.get("text") or "")
        after, reason = before, "unchanged"
        if before in glossary:
            after = glossary[before]["right"]
            reason = "glossary: " + (glossary[before]["note"] or "对照表")
        else:
            for pat, repl, note in RULES:
                if repl is None:
                    if pat.search(after):
                        unresolved.append({"label": lid, "issue": note, "why": "规则无法安全自动改",
                                           "suggested_action": "按 rules/text_rules.md 人工确认"})
                    continue
                new = pat.sub(repl, after)
                if new != after:
                    after, reason = new, "rule: " + note
        if after != before:
            changes.append({"id": lid, "before": before, "after": after, "reason": reason})
        out_labels.append({"id": lid, "before": before, "after": after,
                           "box": lab.get("box"), "region": lab.get("region"),
                           "changed": after != before})

    plan = {"lang": args.lang, "labels": out_labels, "changes": changes,
            "unresolved": unresolved}
    os.makedirs(os.path.dirname(os.path.abspath(args.out)) or ".", exist_ok=True)
    json.dump(plan, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({"status": "ok", "labels": len(out_labels), "changed": len(changes),
                      "unresolved": len(unresolved)}, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
