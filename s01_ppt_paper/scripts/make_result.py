#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""合成 result.json + outline.md + evidence_map.csv。

用法:
    python3 make_result.py --case-json /input/case.json --map work/paper_map.json \
        --plan work/plan.json --audit work/audit.json --out /app/output/result.json
"""
import argparse
import csv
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
    ap.add_argument("--map", required=True)
    ap.add_argument("--plan", required=True)
    ap.add_argument("--audit", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--out-dir", default=None)
    args = ap.parse_args()

    case = load(args.case_json, {}) or {}
    m = load(args.map, {}) or {}
    plan = load(args.plan, {}) or {}
    audit = load(args.audit, {}) or {}
    slides = plan.get("slides", [])

    issues = []
    for k, v in (audit.get("issues") or {}).items():
        for it in v:
            issues.append({"page": it.get("page", 0), "issue": "%s: %s" % (k, it.get("issue", "")),
                           "why": "自动核查", "suggested_action": "回到原文核对后修订该页"})

    status = "success" if audit.get("ok") else ("partial" if slides else "failed")
    result = {
        "case_id": case.get("case_id") or case.get("id") or "unknown",
        "status": status,
        "deck": "deck.pptx",
        "slide_count": len(slides),
        "slides": [{
            "index": i,
            "layout": s.get("layout", "content"),
            "title": s.get("title", ""),
            "claim": s.get("claim", ""),
            "bullets": s.get("bullets", []),
            "evidence": s.get("evidence", []),
            "notes": s.get("notes", ""),
        } for i, s in enumerate(slides, start=1)],
        "paper_map": {
            "sections": len(m.get("sections", [])),
            "paragraphs": len(m.get("paragraphs", [])),
            "figures": len(m.get("figures", [])),
            "tables": len(m.get("tables", [])),
            "numbers": len(m.get("numbers", [])),
        },
        "checks": {k: {"ok": not v, "issues": v} for k, v in (audit.get("issues") or {}).items()},
        "unresolved": issues,
        "artifacts": [
            {"path": "deck.pptx", "kind": "pptx"},
            {"path": "outline.md", "kind": "markdown"},
            {"path": "evidence_map.csv", "kind": "csv"},
        ],
    }
    out_dir = args.out_dir or os.path.dirname(os.path.abspath(args.out))
    os.makedirs(out_dir, exist_ok=True)
    json.dump(result, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    md = ["# 汇报大纲（%s）" % result["case_id"], ""]
    for i, s in enumerate(slides, start=1):
        md.append("## %d. %s" % (i, s.get("title", "")))
        if s.get("claim"):
            md.append("")
            md.append("**主张**：" + s["claim"])
        for b in (s.get("bullets") or []):
            md.append("- " + b)
        if s.get("evidence"):
            md.append("")
            md.append("证据：" + "；".join(e.get("ref", "") for e in s["evidence"]))
        if s.get("notes"):
            md.append("")
            md.append("> 备注：" + s["notes"])
        md.append("")
    open(os.path.join(out_dir, "outline.md"), "w", encoding="utf-8").write("\n".join(md))

    with open(os.path.join(out_dir, "evidence_map.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["page", "title", "evidence_type", "ref", "anchor"])
        for i, s in enumerate(slides, start=1):
            for e in (s.get("evidence") or []):
                w.writerow([i, s.get("title", ""), e.get("type", ""), e.get("ref", ""), e.get("anchor", "")])

    print(json.dumps({"status": "ok", "out": args.out, "case_status": status,
                      "slides": len(slides), "issues": len(issues)}, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
