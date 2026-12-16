#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""可读性核查：标题/轴标签/图例/刻度/色彩/尺寸。

用法:
    python3 audit_viz.py --svg out/chart.svg --spec work/spec.json --out work/audit.json
"""
import argparse
import json
import os
import re
import sys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--svg", required=True)
    ap.add_argument("--spec", default=None)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    svg = open(args.svg, encoding="utf-8").read()
    spec = json.load(open(args.spec, encoding="utf-8-sig")) if args.spec and os.path.exists(args.spec) else {}
    issues = {"title": [], "axis": [], "legend": [], "colors": [], "size": []}

    texts = re.findall(r"<text[^>]*>(.*?)</text>", svg, re.S)
    if not spec.get("title") and not texts:
        issues["title"].append({"issue": "SVG 中没有标题文本"})
    if not spec.get("ylabel") and "unit n/a" not in svg and "(unit n/a)" not in svg:
        issues["axis"].append({"issue": "y 轴未标注单位（可接受 unit n/a 占位）"})
    if spec.get("group") and "rotate" not in svg and not texts:
        issues["legend"].append({"issue": "分组数据但未生成图例"})
    numeric_ticks = [t for t in texts if re.fullmatch(r"-?\d+(\.\d+)?", t.strip() or "x")]
    if len(numeric_ticks) < 3:
        issues["size"].append({"issue": "刻度标签少于 3 个"})
    if re.search(r"gradient|3d|preserveAspectRatio", svg, re.I):
        issues["colors"].append({"issue": "出现渐变或 3D 风格元素"})
    if not re.search(r"#4C72B0|#DD8452|#55A868|#C44E52", svg, re.I):
        issues["colors"].append({"issue": "未使用约定色板"})
    m = re.search(r'viewBox="0 0 (\d+) (\d+)"', svg)
    if not m or int(m.group(1)) < 600:
        issues["size"].append({"issue": "画布宽度不足 600"})

    blocking = sum(len(v) for k, v in issues.items() if k in ("title", "axis", "size"))
    audit = {"issues": issues, "blocking": blocking, "ok": blocking == 0,
             "svg_chars": len(svg)}
    json.dump(audit, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({"status": "ok", "blocking": blocking,
                      "counts": {k: len(v) for k, v in issues.items() if v}}, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
