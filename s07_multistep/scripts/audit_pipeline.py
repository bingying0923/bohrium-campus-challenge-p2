#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""流水线核查：步骤完整 / 状态合法 / 失败有说明 / 报告可追溯。

用法:
    python3 audit_pipeline.py --state work/state.json --out-dir /app/output --out work/audit.json
"""
import argparse
import json
import os
import re
import sys

STEPS = ["load", "profile", "clean", "analyze", "visualize", "report"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--state", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    state = json.load(open(args.state, encoding="utf-8-sig"))
    steps = state.get("steps", {})
    issues = {"steps_complete": [], "status_valid": [], "failures_explained": [], "report_traceable": []}

    for name in STEPS:
        if name not in steps:
            issues["steps_complete"].append({"step": name, "issue": "步骤无记录"})
        elif steps[name].get("status") not in ("success", "partial", "failed", "skipped"):
            issues["status_valid"].append({"step": name, "issue": "状态取值非法: %s" % steps[name].get("status")})
        elif steps[name].get("status") in ("failed", "skipped") and not steps[name].get("error"):
            issues["failures_explained"].append({"step": name, "issue": "失败/跳过但无原因"})

    report_path = os.path.join(args.out_dir, "report.md")
    analysis_path = os.path.join(args.out_dir, "analysis.json")
    if os.path.exists(report_path) and os.path.exists(analysis_path):
        report = open(report_path, encoding="utf-8").read()
        analysis = json.load(open(analysis_path, encoding="utf-8-sig"))
        n_vals = [g.get("n") for g in analysis.get("descriptive", []) if g.get("n")]
        if n_vals and str(n_vals[0]) not in report:
            issues["report_traceable"].append({"issue": "报告未出现描述统计中的样本量 %s" % n_vals[0]})
        for fname in ("chart.svg", "cleaned.csv"):
            if fname in report and not os.path.exists(os.path.join(args.out_dir, fname)):
                issues["report_traceable"].append({"issue": "报告提到 %s 但文件不存在" % fname})
    else:
        issues["report_traceable"].append({"issue": "缺少 report.md 或 analysis.json"})

    blocking = len(issues["steps_complete"]) + len(issues["failures_explained"])
    audit = {"issues": issues, "blocking": blocking, "ok": blocking == 0,
             "steps": {n: steps.get(n, {}).get("status", "missing") for n in STEPS}}
    json.dump(audit, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({"status": "ok", "blocking": blocking,
                      "counts": {k: len(v) for k, v in issues.items() if v}}, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
