#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""合成 result.json。

用法:
    python3 make_result.py --case-json /input/case.json --state work/state.json \
        --audit work/audit.json --out /app/output/result.json
"""
import argparse
import json
import os
import sys

STEPS = ["load", "profile", "clean", "analyze", "visualize", "report"]


def load(path, default=None):
    if not path or not os.path.exists(path):
        return default
    return json.load(open(path, encoding="utf-8-sig"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--case-json", default=None)
    ap.add_argument("--state", required=True)
    ap.add_argument("--audit", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    case = load(args.case_json, {}) or {}
    state = load(args.state, {}) or {}
    audit = load(args.audit, {}) or {}
    steps = state.get("steps", {})

    unresolved = []
    for k, v in (audit.get("issues") or {}).items():
        for it in v:
            unresolved.append({"step": it.get("step", k), "issue": it.get("issue", ""),
                               "why": "自动核查", "suggested_action": "补齐或修订该步骤后重跑"})
    for u in state.get("unresolved", []):
        unresolved.append({"step": u.get("step", ""), "issue": u.get("issue", ""),
                           "why": u.get("why", ""), "suggested_action": "检查数据后重跑该步"})

    statuses = [steps.get(n, {}).get("status", "missing") for n in STEPS]
    if all(s == "success" for s in statuses):
        status = "success"
    elif any(s == "success" for s in statuses):
        status = "partial"
    else:
        status = "failed"

    result = {
        "case_id": case.get("case_id") or case.get("id") or "unknown",
        "status": status,
        "steps": [{"name": n, "status": steps.get(n, {}).get("status", "missing"),
                   "seconds": steps.get(n, {}).get("seconds", 0),
                   "outputs": steps.get(n, {}).get("outputs", []),
                   "error": steps.get(n, {}).get("error", "")} for n in STEPS],
        "rows": state.get("rows", {}),
        "analysis": state.get("analysis", {}),
        "artifacts": [{"path": "report.md", "kind": "markdown"},
                      {"path": "chart.svg", "kind": "svg"},
                      {"path": "cleaned.csv", "kind": "csv"},
                      {"path": "analysis.json", "kind": "json"},
                      {"path": "pipeline_state.json", "kind": "json"}],
        "unresolved": unresolved,
        "checks": {k: {"ok": not v, "issues": v} for k, v in (audit.get("issues") or {}).items()},
    }
    json.dump(result, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({"status": "ok", "out": args.out, "case_status": status,
                      "unresolved": len(unresolved)}, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
