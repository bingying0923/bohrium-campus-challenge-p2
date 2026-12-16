#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""合成 result.json。

用法:
    python3 make_result.py --case-json /input/case.json --labels work/label_map.json \
        --layout work/layout.json --check work/label_check.json --out /app/output/result.json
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
    ap.add_argument("--labels", required=True)
    ap.add_argument("--layout", required=True)
    ap.add_argument("--check", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    case = load(args.case_json, {}) or {}
    plan = load(args.labels, {}) or {}
    layout = load(args.layout, {}) or {}
    check = load(args.check, {}) or {}

    labels = [{"id": l.get("id"), "before": l.get("before"), "after": l.get("after"),
               "changed": l.get("changed"), "reason": "glossary/rule"} for l in plan.get("labels", [])]
    issues = check.get("issues", {})
    unresolved = []
    for k, v in issues.items():
        for it in v:
            unresolved.append({"label": it.get("label", ""), "issue": "%s: %s" % (k, it.get("issue", "")),
                               "why": "改后读回核对", "suggested_action": "按规划文本重新编辑该标签"})
    for u in (plan.get("unresolved") or []) + (layout.get("unresolved") or []):
        unresolved.append({"label": u.get("label", ""), "issue": u.get("issue", ""),
                           "why": u.get("why", ""), "suggested_action": u.get("suggested_action", "")})

    status = "success" if check.get("ok") else ("partial" if labels else "failed")
    result = {
        "case_id": case.get("case_id") or case.get("id") or "unknown",
        "status": status,
        "lang": plan.get("lang"),
        "labels": labels,
        "layout": {"font_plan": {"zh_pt": layout.get("base_pt"), "en_pt": layout.get("en_pt")},
                   "wrapped": sum(1 for l in layout.get("layouts", []) if l.get("lines", 1) > 1),
                   "overlap_risks": layout.get("overlap_risks", [])},
        "checks": {k: {"ok": not v, "issues": v} for k, v in issues.items()},
        "unresolved": unresolved,
        "artifacts": [{"path": "labels_after.json", "kind": "json"},
                      {"path": "label_check.json", "kind": "json"}],
    }
    json.dump(result, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({"status": "ok", "out": args.out, "case_status": status,
                      "unresolved": len(unresolved)}, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
