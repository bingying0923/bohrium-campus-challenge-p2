#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""合成 result.json。

用法:
    python3 make_result.py --case-json /input/case.json --deck out.pptx --audit audit.json \
        --outline work/outline.json --edits work/edits.json --out result.json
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
    ap.add_argument("--deck", required=True)
    ap.add_argument("--audit", required=True)
    ap.add_argument("--outline", default=None)
    ap.add_argument("--edits", default=None)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    case = load(args.case_json, {}) or {}
    audit = load(args.audit, {}) or {}
    outline = load(args.outline, {}) or {}
    edits = load(args.edits, {}) or {}
    log_path = os.path.join(os.path.dirname(os.path.abspath(args.deck)), "edit_log.json")
    log = load(log_path, {}) or {}

    unresolved = []
    for k, v in (audit.get("issues") or {}).items():
        for it in v:
            unresolved.append({"op": k, "page": it.get("page", 0), "issue": it.get("issue", ""),
                               "why": "自动核查", "suggested_action": "按规则修订后重跑"})
    for it in (log.get("unresolved") or []):
        unresolved.append(it)

    status = "success" if audit.get("ok") else "partial"
    if not audit.get("slide_count"):
        status = "failed"

    result = {
        "case_id": case.get("case_id") or case.get("id") or "unknown",
        "status": status,
        "mode": "edit" if edits else "generate",
        "deck": "deck.pptx",
        "slide_count": audit.get("slide_count", 0),
        "slides": audit.get("slides", []),
        "edits_applied": log.get("edits_applied", []),
        "checks": {k: {"ok": not v, "issues": v} for k, v in (audit.get("issues") or {}).items()},
        "unresolved": unresolved,
        "artifacts": [{"path": "deck.pptx", "kind": "pptx"},
                      {"path": "edit_log.json", "kind": "json"}],
    }
    json.dump(result, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({"status": "ok", "out": args.out, "case_status": status,
                      "slides": result["slide_count"], "unresolved": len(unresolved)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
