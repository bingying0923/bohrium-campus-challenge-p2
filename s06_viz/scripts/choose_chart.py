#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""选图：按数据形态与问题推荐图表类型，并给出理由与编码建议。

用法:
    python3 choose_chart.py --input data.csv --spec work/spec.json --out work/choose.json
"""
import argparse
import json
import os
import sys

import pandas as pd


def read_table(path):
    if path.lower().endswith((".xlsx", ".xls")):
        return pd.read_excel(path)
    for enc in ("utf-8-sig", "utf-8", "gb18030"):
        try:
            return pd.read_csv(path, encoding=enc)
        except Exception:
            continue
    return pd.read_csv(path, encoding="utf-8", errors="ignore")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--spec", default=None)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    df = read_table(args.input)
    spec = json.load(open(args.spec, encoding="utf-8-sig")) if args.spec and os.path.exists(args.spec) else {}
    question = (spec.get("question") or spec.get("type") or "").lower()
    chart = spec.get("chart", "auto")
    x, y, group = spec.get("x"), spec.get("y"), spec.get("group")

    num_cols = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
    cat_cols = [c for c in df.columns if c not in num_cols]

    reason = []
    if chart == "auto":
        if any(k in question for k in ("趋势", "trend", "时间", "time")):
            chart = "line"
            reason.append("问题是趋势/时间：折线图能保留顺序与斜率")
        elif any(k in question for k in ("相关", "correlat", "关系", "relationship")):
            chart = "scatter"
            reason.append("问题是两个数值变量的关系：散点图 + 可选拟合线")
        elif any(k in question for k in ("分布", "distribut", "hist")):
            chart = "histogram"
            reason.append("问题看分布形状：直方图")
        elif x in cat_cols and (y in num_cols or not y):
            chart = "bar"
            reason.append("类别 + 数值：柱状图（按值降序）")
        elif len(num_cols) >= 2:
            chart = "scatter"
            reason.append("两个数值列：先看相关用散点")
        else:
            chart = "histogram"
            reason.append("只有数值列：直方图看分布")

    # 字段默认
    if not x:
        x = cat_cols[0] if cat_cols and chart == "bar" else (num_cols[0] if num_cols else df.columns[0])
    if not y:
        if chart == "histogram":
            y = num_cols[0] if num_cols else None
        else:
            y = num_cols[0] if num_cols else None
    if chart == "line" and not x:
        x = df.columns[0]
    if y and group is None and len(num_cols) > 1 and chart == "line":
        group = spec.get("group")

    out = {"chart": chart, "x": x, "y": y, "group": group,
           "n": int(len(df)), "x_kind": "numeric" if x in num_cols else "category",
           "y_kind": "numeric" if y in num_cols else "unknown",
           "title_suggestion": spec.get("title") or ("%s 与 %s" % (y, x) if y else ""),
           "xlabel": spec.get("xlabel") or (x or ""),
           "ylabel": spec.get("ylabel") or (y or ""),
           "unit": spec.get("unit", ""),
           "reason": reason or ["按数据形态默认选图，可在 spec.chart 中覆盖"],
           "alternatives": [c for c in ("bar", "line", "scatter", "histogram") if c != chart]}
    os.makedirs(os.path.dirname(os.path.abspath(args.out)) or ".", exist_ok=True)
    json.dump(out, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({"status": "ok", "chart": chart, "x": x, "y": y}, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
