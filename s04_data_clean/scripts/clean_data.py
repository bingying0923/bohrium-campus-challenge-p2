#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""按规则清洗数据，输出 cleaned.csv + clean_log.json。

用法:
    python3 clean_data.py --input data.csv --profile work/profile.json \
        --rules work/rules.json --out /app/output/cleaned.csv

rules.json:
{
  "key": "id",
  "required": ["id", "age"],
  "drop_duplicates": true,
  "columns": {
     "age": {"missing": "median", "outliers": "flag"},
     "site": {"missing": "mode", "strip": true},
     "conc": {"missing": "drop", "unit": {"from": "mg/L", "to": "µg/L", "factor": 1000}}
  }
}
缺省规则：去重 → 必填列缺失删行；可选列数值用中位数、文本用众数，并加 __imputed 列；异常值只标记。
"""
import argparse
import json
import os
import re
import sys

import pandas as pd


def loose_numeric(s):
    """从文本里抽取数字（"12.3 mg/L" → 12.3）。返回 (Series, 转换数, 失败数)"""
    direct = pd.to_numeric(s, errors="coerce")
    if direct.notna().sum() >= s.notna().sum() * 0.95:
        return direct, int(direct.notna().sum()), int(s.notna().sum() - direct.notna().sum())
    def pick(x):
        if pd.isna(x):
            return None
        if isinstance(x, (int, float)):
            return x
        m = re.search(r"[-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?", str(x).replace(",", ""))
        return float(m.group(0)) if m else None
    out = s.map(pick)
    return out, int(out.notna().sum()), int(s.notna().sum() - out.notna().sum())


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
    ap.add_argument("--profile", default=None)
    ap.add_argument("--rules", default=None)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    df = read_table(args.input)
    profile = json.load(open(args.profile, encoding="utf-8-sig")) if args.profile and os.path.exists(args.profile) else {}
    rules = json.load(open(args.rules, encoding="utf-8-sig")) if args.rules and os.path.exists(args.rules) else {}
    log = {"rules_applied": [], "rows_in": int(len(df)), "unresolved": []}

    # 1) 去重
    if rules.get("drop_duplicates", True):
        before = len(df)
        df = df.drop_duplicates()
        log["rules_applied"].append({"column": "*", "rule": "drop_duplicates",
                                     "params": {}, "affected_rows": before - len(df)})

    key = rules.get("key")
    required = rules.get("required", [key] if key else [])
    col_rules = rules.get("columns", {})

    # 2) 每列规则
    for c in df.columns:
        r = col_rules.get(c, {})
        if r.get("strip"):
            df[c] = df[c].apply(lambda x: x.strip() if isinstance(x, str) else x)
        if r.get("lower"):
            df[c] = df[c].apply(lambda x: x.lower() if isinstance(x, str) else x)
        if r.get("numeric") or r.get("parse_number"):
            num, conv, fail = loose_numeric(df[c])
            df[c] = num
            log["rules_applied"].append({"column": c, "rule": "coerce:numeric",
                                         "params": {"converted": conv, "failed": fail},
                                         "affected_rows": conv})
        if "category_map" in r:
            before = df[c].copy()
            df[c] = df[c].replace(r["category_map"])
            log["rules_applied"].append({"column": c, "rule": "category_map",
                                         "params": r["category_map"],
                                         "affected_rows": int((before != df[c]).sum())})
        if "unit" in r:
            u = r["unit"]
            df[c] = pd.to_numeric(df[c], errors="coerce") * float(u.get("factor", 1))
            log["rules_applied"].append({"column": c, "rule": "unit",
                                         "params": u, "affected_rows": int(df[c].notna().sum())})
            df.attrs.setdefault("units", {})[c] = u.get("to", "")

        if "missing" in r:
            mode = r["missing"]
        elif c in required:
            mode = "drop"
        else:
            mode = "median"
            if str(df[c].dtype) not in ("int64", "float64"):
                mode = "mode"

        miss = int(df[c].isna().sum())
        if miss:
            if mode == "drop":
                before = len(df)
                df = df[df[c].notna()]
                log["rules_applied"].append({"column": c, "rule": "missing:drop",
                                             "params": {}, "affected_rows": before - len(df)})
            elif mode == "median":
                val = pd.to_numeric(df[c], errors="coerce").median()
                df[c + "__imputed"] = df[c].isna()
                df[c] = df[c].fillna(val)
                log["rules_applied"].append({"column": c, "rule": "missing:median",
                                             "params": {"value": float(val) if pd.notna(val) else None},
                                             "affected_rows": miss})
            elif mode == "mean":
                val = pd.to_numeric(df[c], errors="coerce").mean()
                df[c + "__imputed"] = df[c].isna()
                df[c] = df[c].fillna(val)
                log["rules_applied"].append({"column": c, "rule": "missing:mean",
                                             "params": {"value": float(val) if pd.notna(val) else None},
                                             "affected_rows": miss})
            elif mode == "mode":
                val = df[c].mode()
                val = val.iloc[0] if len(val) else ""
                df[c + "__imputed"] = df[c].isna()
                df[c] = df[c].fillna(val)
                log["rules_applied"].append({"column": c, "rule": "missing:mode",
                                             "params": {"value": str(val)}, "affected_rows": miss})

        # 异常值
        if r.get("outliers") == "winsorize":
            num2 = pd.to_numeric(df[c], errors="coerce")
            if num2.notna().sum() > 3:
                q1, q3 = num2.quantile(0.25), num2.quantile(0.75)
                iqr = q3 - q1
                if iqr > 0:
                    lo, hi = q1 - 1.5 * iqr, q3 + 1.5 * iqr
                    mask = (num2 < lo) | (num2 > hi)
                    if mask.any():
                        df[c + "__orig"] = df[c]
                        df[c] = num2.clip(lower=lo, upper=hi)
                        log["rules_applied"].append({"column": c, "rule": "outliers:winsorize",
                                                     "params": {"method": "iqr", "low": float(lo), "high": float(hi)},
                                                     "affected_rows": int(mask.sum())})
        if r.get("outliers", "flag") == "flag":
            num = pd.to_numeric(df[c], errors="coerce")
            if num.notna().sum() > 3:
                q1, q3 = num.quantile(0.25), num.quantile(0.75)
                iqr = q3 - q1
                if iqr > 0:
                    mask = (num < q1 - 1.5 * iqr) | (num > q3 + 1.5 * iqr)
                    if mask.any():
                        df[c + "__outlier"] = mask
                        log["rules_applied"].append({"column": c, "rule": "outliers:flag",
                                                     "params": {"method": "iqr"},
                                                     "affected_rows": int(mask.sum())})

    os.makedirs(os.path.dirname(os.path.abspath(args.out)) or ".", exist_ok=True)
    df.to_csv(args.out, index=False, encoding="utf-8-sig")
    log["rows_out"] = int(len(df))
    log_path = os.path.join(os.path.dirname(os.path.abspath(args.out)), "clean_log.json")
    json.dump(log, open(log_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({"status": "ok", "rows_in": log["rows_in"], "rows_out": log["rows_out"],
                      "rules": len(log["rules_applied"])}, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
