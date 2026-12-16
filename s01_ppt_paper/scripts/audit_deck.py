#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""核查页结构：证据锚点 / 数值一致 / 图表编号 / 长度 / 备注 / 可打开。

用法:
    python3 audit_deck.py --plan work/plan.json --map work/paper_map.json \
        --deck /app/output/deck.pptx --out work/audit.json
"""
import argparse
import json
import os
import re
import sys

NUM_RE = re.compile(r"\d+(?:[.,]\d+)?")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", required=True)
    ap.add_argument("--map", required=True)
    ap.add_argument("--deck", default=None)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    plan = json.load(open(args.plan, encoding="utf-8-sig"))
    m = json.load(open(args.map, encoding="utf-8-sig"))
    paras = {p["anchor"]: p for p in m.get("paragraphs", [])}
    figs = {f["ref"].lower(): f for f in m.get("figures", [])}
    tabs = {t["ref"].lower(): t for t in m.get("tables", [])}
    paper_nums = {n["value"] for n in m.get("numbers", [])}

    issues = {"evidence": [], "numbers": [], "figures": [], "length": [], "notes": [], "open": []}
    slides = plan.get("slides", [])
    max_slides = plan.get("max_slides", 12)
    if len(slides) > max_slides:
        issues["length"].append({"issue": "页数 %d 超过上限 %d" % (len(slides), max_slides)})

    for i, s in enumerate(slides, start=1):
        ev = s.get("evidence") or []
        if not ev:
            issues["evidence"].append({"page": i, "issue": "该页没有证据锚点"})
        for e in ev:
            anchor = e.get("anchor", "")
            ref = (e.get("ref") or "").lower()
            if e.get("type") == "paragraph" and anchor not in paras:
                issues["evidence"].append({"page": i, "issue": "锚点不存在: %s" % anchor})
            if e.get("type") in ("figure", "table"):
                key = ref
                if key not in figs and key not in tabs:
                    issues["figures"].append({"page": i, "issue": "图表编号不在论文中: %s" % e.get("ref")})
        # 数值一致
        text = " ".join([s.get("title", ""), s.get("claim", "")] + (s.get("bullets") or []))
        for num in NUM_RE.findall(text):
            if num in ("1", "2", "3") and num not in paper_nums:
                continue
            if num not in paper_nums:
                issues["numbers"].append({"page": i, "number": num,
                                          "issue": "页面数字未在论文数值表中出现（需人工确认）"})
        # 长度
        if len(s.get("bullets") or []) > 5:
            issues["length"].append({"page": i, "issue": "要点超过 5 条"})
        for b in (s.get("bullets") or []):
            if len(b) > 24:
                issues["length"].append({"page": i, "issue": "要点过长: %s" % b[:20]})
        # 备注
        notes = (s.get("notes") or "").strip()
        if not notes:
            issues["notes"].append({"page": i, "issue": "缺少演讲者备注"})
        elif notes in " ".join(s.get("bullets") or []):
            issues["notes"].append({"page": i, "issue": "备注与页面文字重复"})

    # 可打开
    slide_count = 0
    if args.deck and os.path.exists(args.deck):
        try:
            from pptx import Presentation
            prs = Presentation(args.deck)
            slide_count = len(prs.slides)
            if slide_count != len(slides):
                issues["open"].append({"issue": "PPT 页数 %d 与计划 %d 不一致" % (slide_count, len(slides))})
        except Exception as e:
            issues["open"].append({"issue": "PPT 无法打开: %s" % str(e)[:120]})
    elif args.deck:
        issues["open"].append({"issue": "PPT 文件不存在"})

    blocking = sum(len(v) for k, v in issues.items() if k in ("evidence", "figures", "open"))
    audit = {"issues": issues, "blocking": blocking, "ok": blocking == 0, "slide_count": slide_count}
    os.makedirs(os.path.dirname(os.path.abspath(args.out)) or ".", exist_ok=True)
    json.dump(audit, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({"status": "ok", "blocking": blocking,
                      "counts": {k: len(v) for k, v in issues.items() if v}}, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
