#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""改后读回逐条核对：文字准确 / 完整 / 语言版本。

readback.json: {"labels": [{"id": "l1", "text": "改后读到的文字"}]}

用法:
    python3 check_labels.py --planned work/label_map.json --readback work/labels_after.json \
        --lang bilingual --out work/label_check.json
"""
import argparse
import json
import os
import re
import sys


def norm(t):
    return re.sub(r"\s+", " ", (t or "")).strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--planned", required=True)
    ap.add_argument("--readback", required=True)
    ap.add_argument("--lang", default="zh", choices=["zh", "en", "bilingual"])
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    planned = json.load(open(args.planned, encoding="utf-8-sig")).get("labels", [])
    rb = json.load(open(args.readback, encoding="utf-8-sig")).get("labels", [])
    rb_map = {x.get("id"): x.get("text", "") for x in rb}

    issues = {"accuracy": [], "completeness": [], "language": []}
    for lab in planned:
        lid, want = lab.get("id"), lab.get("after", "")
        got = rb_map.get(lid)
        if got is None:
            issues["completeness"].append({"label": lid, "issue": "改后图中未找到该标签"})
            continue
        if norm(got) != norm(want):
            issues["accuracy"].append({"label": lid, "issue": "文字不一致：期望 %r，实际 %r"
                                       % (norm(want)[:40], norm(got)[:40])})
        if args.lang == "bilingual":
            parts = [p.strip() for p in want.split("|") if p.strip()]
            for p in parts:
                if norm(p) not in norm(got):
                    issues["language"].append({"label": lid, "issue": "缺少语言版本片段: %s" % p[:30]})
        elif args.lang == "en":
            if re.search(r"[\u4e00-\u9fff]", norm(got)):
                issues["language"].append({"label": lid, "issue": "要求英文但出现中文"})
        elif args.lang == "zh":
            pass

    if args.lang == "zh":
        texts = [norm(rb_map.get(l.get("id"), "")) for l in planned]
        if texts and not any(re.search(r"[\\u4e00-\\u9fff]", t) for t in texts):
            issues["language"].append({"label": "*", "issue": "要求中文但图中未见中文"})

    out = {"lang": args.lang, "checked": len(planned),
           "issues": issues,
           "ok": not any(issues.values()),
           "blocking": len(issues["accuracy"]) + len(issues["completeness"])}
    json.dump(out, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({"status": "ok", "blocking": out["blocking"],
                      "counts": {k: len(v) for k, v in issues.items() if v}}, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
