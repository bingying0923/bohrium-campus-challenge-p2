#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""字段画像：类型、缺失、唯一值、数值统计、IQR 异常值、重复行。

用法:
    python3 profile_data.py --input data.csv --out work/profile.json [--key id]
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
    ap.add_argument("--out", required=True)
    ap.add_argument("--key", default=None)
    args = ap.parse_args()

    df = read_table(args.input)
    cols = []
    for c in df.columns:
        s = df[c]
        info = {"name": str(c), "dtype": str(s.dtype),
                "missing": int(s.isna().sum()),
                "missing_rate": round(float(s.isna().mean()), 4),
                "unique": int(s.nunique(dropna=True))}
        num = pd.to_numeric(s, errors="coerce")
        if num.notna().sum() > 0 and num.notna().mean() > 0.8:
            q1, q3 = num.quantile(0.25), num.quantile(0.75)
            iqr = q3 - q1
            lo, hi = q1 - 1.5 * iqr, q3 + 1.5 * iqr
            out = int(((num < lo) | (num > hi)).sum()) if iqr > 0 else 0
            info.update({"numeric": True, "min": float(num.min()), "max": float(num.max()),
                         "median": float(num.median()), "iqr_outliers": out,
                         "non_numeric": int(s.notna().sum() - num.notna().sum())})
        else:
            info["numeric"] = False
            info["sample"] = [str(x)[:30] for x in s.dropna().head(3).tolist()]
        cols.append(info)

    dup_all = int(df.duplicated().sum())
    dup_key = int(df.duplicated(subset=[args.key]).sum()) if args.key and args.key in df.columns else None
    out = {"rows": int(len(df)), "columns": cols,
           "duplicates_all": dup_all, "duplicates_key": dup_key}
    os.makedirs(os.path.dirname(os.path.abspath(args.out)) or ".", exist_ok=True)
    json.dump(out, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({"status": "ok", "rows": len(df), "cols": len(cols),
                      "dup_all": dup_all, "dup_key": dup_key}, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
