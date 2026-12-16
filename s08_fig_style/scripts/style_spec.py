#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""样式规范：初始化 / 合并覆盖项。

用法:
    python3 style_spec.py init --out work/style_spec.json [--ref-note "从参考图读到的样式"]
    python3 style_spec.py merge --spec work/style_spec.json --overrides ov.json --out work/style_spec.json
"""
import argparse
import json
import os
import sys

DEFAULT = {
    "name": "series-style-v1",
    "source": "reference figure",
    "palette": {
        "primary": "#4C72B0", "secondary": "#DD8452", "accent": "#55A868",
        "warm": "#C44E52", "neutral": "#8172B3", "background": "#FFFFFF", "text": "#222222"
    },
    "fonts": {"family": "Arial", "title_pt": 14, "label_pt": 12, "tick_pt": 10, "panel_pt": 12},
    "lines": {"axis_width": 1.0, "series_width": 1.5, "grid": "light", "grid_color": "#E3E3E3"},
    "icons": {"style": "line", "stroke": 1.5, "corner": "round", "monochrome": True},
    "panel_labels": {"style": "lowercase_bold", "position": "top-left", "size_pt": 12},
    "canvas": {"width_mm": 180, "height_mm": 120, "dpi": 300, "background": "#FFFFFF"},
    "forbidden": ["3D", "gradient fill", "drop shadow", "watermark", "extra objects",
                  "misleading data arrows", "mixed colour systems"],
    "notes": []
}


def deep_merge(a, b):
    out = dict(a)
    for k, v in b.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = deep_merge(out[k], v)
        else:
            out[k] = v
    return out


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p1 = sub.add_parser("init")
    p1.add_argument("--out", required=True)
    p1.add_argument("--ref-note", default="")
    p2 = sub.add_parser("merge")
    p2.add_argument("--spec", required=True)
    p2.add_argument("--overrides", required=True)
    p2.add_argument("--out", required=True)
    args = ap.parse_args()

    if args.cmd == "init":
        spec = json.loads(json.dumps(DEFAULT))
        if args.ref_note:
            spec["source"] = args.ref_note
        os.makedirs(os.path.dirname(os.path.abspath(args.out)) or ".", exist_ok=True)
        json.dump(spec, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(json.dumps({"status": "ok", "out": args.out}, ensure_ascii=False))
    else:
        base = json.load(open(args.spec, encoding="utf-8-sig"))
        ov = json.load(open(args.overrides, encoding="utf-8-sig"))
        merged = deep_merge(base, ov)
        json.dump(merged, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(json.dumps({"status": "ok", "out": args.out, "changed_keys": list(ov.keys())}, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
