#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""质量核查：必填列完整 / 重复行 / 处理有记录 / 数值可解析 / 单位一致 / 行数守恒。

用法:
    python3 audit_clean.py --profile work/profile.json --cleaned out/cleaned.csv \
        --log out/clean_log.json --rules work/rules.json --out work/audit.json
"""
import argparse
import json
import os
import sys

import pandas as pd


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--profile", default=None)
    ap.add_argument("--cleaned", required=True)
    ap.add_argument("--log", required=True)
    ap.add_argument("--rules", default=None)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    df = pd.read_csv(args.cleaned)
    log = json.load(open(args.log, encoding="utf-8-sig"))
    rules = json.load(open(args.rules, encoding="utf-8-sig")) if args.rules and os.path.exists(args.rules) else {}
    required = rules.get("required", [])

    issues = {"required_complete": [], "duplicates": [], "covered": [],
              "numeric": [], "units": [], "rows_conserved": []}

    for c in required:
        if c not in df.columns:
            issues["required_complete"].append({"issue": "必填列缺失: %s" % c})
        else:
            n = int(df[c].isna().sum())
            if n:
                issues["required_complete"].append({"issue": "%s 仍有 %d 个缺失" % (c, n)})

    dup = int(df.duplicated().sum())
    if dup:
        issues["duplicates"].append({"issue": "清洗后仍有 %d 行完全重复" % dup})

    covered = {r["column"] for r in log.get("rules_applied", [])}
    prof = (json.load(open(args.profile, encoding="utf-8-sig")) if args.profile and os.path.exists(args.profile) else {})
    pcols = {c["name"]: c for c in prof.get("columns", [])}
    for c in (rules.get("columns", {}) or {}):
        if c not in df.columns:
            continue
        miss = (pcols.get(c) or {}).get("missing", 0)
        outl = (pcols.get(c) or {}).get("iqr_outliers", 0)
        needs = miss > 0 or outl > 0 or ("unit" in (rules["columns"].get(c) or {}))
        if needs and c not in covered:
            issues["covered"].append({"issue": "字段有规则但无处理记录: %s" % c})

    for c in df.columns:
        if str(df[c].dtype) == "object":
            num = pd.to_numeric(df[c], errors="coerce")
            if num.notna().mean() > 0.6 and num.isna().sum() > df[c].isna().sum():
                issues["numeric"].append({"issue": "%s 含无法解析的数值" % c})

    units = {}
    for r in log.get("rules_applied", []):
        if r.get("rule") == "unit":
            c = r["column"]
            if c in units and units[c] != r["params"].get("to"):
                issues["units"].append({"issue": "%s 被换算过多次" % c})
            units[c] = r["params"].get("to")

    rows_in, rows_out = log.get("rows_in"), log.get("rows_out")
    dropped = sum(r.get("affected_rows", 0) for r in log.get("rules_applied", [])
                  if r.get("rule") in ("drop_duplicates", "missing:drop"))
    if rows_in is not None and rows_out is not None and rows_in - dropped != rows_out:
        issues["rows_conserved"].append({"issue": "行数不守恒：%d - %d != %d" % (rows_in, dropped, rows_out)})

    blocking = len(issues["required_complete"]) + len(issues["units"])
    audit = {"issues": issues, "blocking": blocking, "ok": blocking == 0,
             "rows": {"input": rows_in, "output": rows_out,
                      "dropped": None if rows_in is None or rows_out is None else rows_in - rows_out}}
    json.dump(audit, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({"status": "ok", "blocking": blocking,
                      "counts": {k: len(v) for k, v in issues.items() if v}}, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
