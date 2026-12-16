#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""合成 result.json + quality_report.md。

用法:
    python3 make_result.py --case-json /input/case.json --profile work/profile.json \
        --log output/clean_log.json --audit work/audit.json --out /app/output/result.json
"""
import argparse
import json
import os
import sys


def load(path, default=None):
    if not path or not os.path.exists(path):
        return default
    return json.load(open(path, encoding="utf-8-sig"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--case-json", default=None)
    ap.add_argument("--profile", required=True)
    ap.add_argument("--log", required=True)
    ap.add_argument("--audit", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--out-dir", default=None)
    args = ap.parse_args()

    case = load(args.case_json, {}) or {}
    profile = load(args.profile, {}) or {}
    log = load(args.log, {}) or {}
    audit = load(args.audit, {}) or {}

    unresolved = []
    for k, v in (audit.get("issues") or {}).items():
        for it in v:
            unresolved.append({"column": it.get("column", ""), "issue": "%s: %s" % (k, it.get("issue", "")),
                               "why": "自动核查", "suggested_action": "补充规则或人工确认后重跑"})
    for it in (log.get("unresolved") or []):
        unresolved.append(it)

    status = "success" if audit.get("ok") else "partial"
    cols = []
    prof_cols = {c["name"]: c for c in profile.get("columns", [])}
    applied = {}
    for r in log.get("rules_applied", []):
        applied.setdefault(r.get("column"), []).append(r.get("rule"))
    for name, c in prof_cols.items():
        cols.append({"name": name, "dtype": c.get("dtype"),
                     "missing_before": c.get("missing"),
                     "rule": ",".join(applied.get(name, [])) or "none",
                     "affected_rows": sum(r.get("affected_rows", 0) for r in log.get("rules_applied", [])
                                          if r.get("column") == name)})

    result = {
        "case_id": case.get("case_id") or case.get("id") or "unknown",
        "status": status,
        "rows": {"input": log.get("rows_in"), "output": log.get("rows_out"),
                 "dropped": None if log.get("rows_in") is None or log.get("rows_out") is None
                 else log["rows_in"] - log["rows_out"]},
        "columns": cols,
        "rules_applied": log.get("rules_applied", []),
        "audit": {k: {"ok": not v, "issues": v} for k, v in (audit.get("issues") or {}).items()},
        "unresolved": unresolved,
        "artifacts": [{"path": "cleaned.csv", "kind": "csv"},
                      {"path": "clean_log.json", "kind": "json"},
                      {"path": "quality_report.md", "kind": "markdown"},
                      {"path": "rules.json", "kind": "json"}],
    }
    out_dir = args.out_dir or os.path.dirname(os.path.abspath(args.out))
    os.makedirs(out_dir, exist_ok=True)
    json.dump(result, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    md = ["# 数据质量报告（%s）" % result["case_id"], "",
          "- 输入行数：%s，输出行数：%s，删除：%s" % (result["rows"]["input"], result["rows"]["output"], result["rows"]["dropped"]),
          "- 字段数：%d" % len(cols), "",
          "| 字段 | 类型 | 清洗前缺失 | 规则 | 影响行数 |", "|---|---|---|---|---|"]
    for c in cols:
        md.append("| %s | %s | %s | %s | %s |" % (c["name"], c["dtype"], c["missing_before"], c["rule"], c["affected_rows"]))
    md += ["", "## 规则明细", ""]
    for r in result["rules_applied"]:
        md.append("- `%s` → %s（影响 %d 行）%s" % (r.get("column"), r.get("rule"),
                                                 r.get("affected_rows", 0),
                                                 "，参数 %s" % r.get("params") if r.get("params") else ""))
    md += ["", "## 待确认", ""]
    md += ["- %s" % u["issue"] for u in unresolved] if unresolved else ["无"]
    open(os.path.join(out_dir, "quality_report.md"), "w", encoding="utf-8").write("\n".join(md))

    print(json.dumps({"status": "ok", "out": args.out, "case_status": status,
                      "rows": result["rows"], "unresolved": len(unresolved)}, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
