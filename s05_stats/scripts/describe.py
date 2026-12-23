#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""描述统计：按组给 n/均值/标准差/中位数/IQR/极值/缺失；分类变量给频数表。

用法:
    python3 describe.py --input data.csv --spec work/spec.json --out work/describe.json
"""
import argparse
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stats_core import t_crit  # noqa: E402


def read_table(path):
    if path.lower().endswith((".xlsx", ".xls")):
        return pd.read_excel(path)
    for enc in ("utf-8-sig", "utf-8", "gb18030"):
        try:
            return pd.read_csv(path, encoding=enc)
        except Exception:
            continue
    return pd.read_csv(path, encoding="utf-8", errors="ignore")


def summarize(x):
    x = np.asarray(pd.to_numeric(pd.Series(x), errors="coerce").dropna(), dtype=float)
    if len(x) == 0:
        return {"n": 0}
    q1, q3 = np.percentile(x, [25, 75])
    ci = None
    if len(x) > 1:
        se = x.std(ddof=1) / np.sqrt(len(x))
        tc = t_crit(len(x) - 1) if len(x) - 1 >= 1 else 1.96
        ci = [round(float(x.mean() - tc * se), 4), round(float(x.mean() + tc * se), 4)]
    return {"n": int(len(x)), "mean": round(float(x.mean()), 4),
            "sd": round(float(x.std(ddof=1)), 4) if len(x) > 1 else None,
            "ci95": ci,
            "iqr": round(float(q3 - q1), 4),
            "min": round(float(x.min()), 4), "max": round(float(x.max()), 4),
            "skew": round(float(((x - x.mean()) ** 3).mean() / (x.std() ** 3 + 1e-12)), 3)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--spec", default=None)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    df = read_table(args.input)
    spec = json.load(open(args.spec, encoding="utf-8-sig")) if args.spec and os.path.exists(args.spec) else {}
    outcome, group = spec.get("outcome"), spec.get("group")

    out = {"rows": int(len(df)), "missing_total": int(df.isna().sum().sum()), "groups": []}
    if outcome and outcome in df.columns:
        df[outcome] = pd.to_numeric(df[outcome], errors="coerce")
        if group and group in df.columns:
            for g, sub in df.groupby(group, dropna=False):
                out["groups"].append({"name": str(g), **summarize(sub[outcome])})
            out["groups"].append({"name": "__overall__", **summarize(df[outcome])})
        else:
            out["groups"].append({"name": "__overall__", **summarize(df[outcome])})
    else:
        out["columns"] = {}
        for c in df.columns:
            if pd.api.types.is_numeric_dtype(df[c]):
                out["columns"][c] = summarize(df[c])
            else:
                vc = df[c].astype(str).value_counts().head(10)
                out["columns"][c] = {"n": int(df[c].notna().sum()), "top": {str(k): int(v) for k, v in vc.items()}}

    os.makedirs(os.path.dirname(os.path.abspath(args.out)) or ".", exist_ok=True)
    json.dump(out, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({"status": "ok", "rows": len(df), "groups": len(out.get("groups", []))}, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
