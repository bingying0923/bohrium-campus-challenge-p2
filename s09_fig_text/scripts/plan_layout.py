#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""排版计划：字号阶梯、换行估算、重叠风险。

用法:
    python3 plan_layout.py --labels work/label_map.json --out work/layout.json [--base-pt 12]
"""
import argparse
import json
import math
import os
import sys


def est_lines(text, box_w, font_pt):
    # 经验估算：每个字符宽度 ≈ 0.55 × 字号（中文 1.0 × 字号），取偏保守
    cw = font_pt * 0.6
    per_line = max(1, int(box_w / cw)) if box_w else 20
    return max(1, math.ceil(len(text) / per_line)), per_line


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--labels", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--base-pt", type=float, default=12)
    args = ap.parse_args()

    plan = json.load(open(args.labels, encoding="utf-8-sig"))
    lang = plan.get("lang", "zh")
    base = args.base_pt
    en_pt = max(8, base - 2)
    layouts, overlap, unresolved = [], [], []

    for lab in plan.get("labels", []):
        box = lab.get("box") or [0, 0, 0, 0]
        w = float(box[2] or 0)
        h = float(box[3] or 0)
        text = lab.get("after", "")
        lines, per_line = est_lines(text, w, base)
        need_h = lines * base * 1.35 + (en_pt * 1.35 if lang == "bilingual" else 0)
        risk = bool(h and need_h > h * 1.1)
        if risk:
            overlap.append({"id": lab.get("id"), "issue": "预计高度 %.1f 超过框高 %.1f" % (need_h, h),
                            "text": text})
        layouts.append({"id": lab.get("id"), "text": text,
                        "font_plan": {"zh_pt": base if lang != "en" else None,
                                      "en_pt": en_pt if lang in ("en", "bilingual") else None},
                        "lines": lines, "per_line_chars": per_line,
                        "height_est": round(need_h, 1),
                        "shift": "down" if risk else "none"})

    if lang == "bilingual":
        for lab in plan.get("labels", []):
            if not (lab.get("after") or "").strip():
                unresolved.append({"label": lab.get("id"), "issue": "双语文案缺失",
                                   "why": "未给出英文/中文对应", "suggested_action": "补对照表"})

    out = {"lang": lang, "base_pt": base, "en_pt": en_pt,
           "layouts": layouts, "overlap_risks": overlap, "unresolved": unresolved}
    os.makedirs(os.path.dirname(os.path.abspath(args.out)) or ".", exist_ok=True)
    json.dump(out, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({"status": "ok", "labels": len(layouts), "overlap": len(overlap),
                      "unresolved": len(unresolved)}, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
