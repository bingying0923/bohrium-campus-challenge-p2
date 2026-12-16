#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""合成 result.json + fit_report.md。

用法:
    python3 make_result.py --case-json /input/case.json --template-map work/template_map.json \
        --content work/content.json --audit work/audit.json --out /app/output/result.json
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
    ap.add_argument("--template-map", required=True)
    ap.add_argument("--content", required=True)
    ap.add_argument("--audit", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--out-dir", default=None)
    args = ap.parse_args()

    case = load(args.case_json, {}) or {}
    tmap = load(args.template_map, {}) or {}
    content = load(args.content, {}) or {}
    audit = load(args.audit, {}) or {}

    unresolved = []
    for k, v in (audit.get("issues") or {}).items():
        for it in v:
            unresolved.append({"page": it.get("page", 0), "issue": "%s: %s" % (k, it.get("issue", "")),
                               "why": "自动核查", "suggested_action": "按规则修订后重跑"})
    status = "success" if audit.get("ok") else "partial"

    result = {
        "case_id": case.get("case_id") or case.get("id") or "unknown",
        "status": status,
        "template": {"slide_size": tmap.get("slide_size", ""),
                     "layouts": [l.get("name") for l in tmap.get("layouts", [])],
                     "fonts": tmap.get("fonts", {}),
                     "colors": tmap.get("colors", {})},
        "deck": "deck.pptx",
        "slide_count": audit.get("slide_count", 0),
        "slides": audit.get("slides", []),
        "checks": {k: {"ok": not v, "issues": v} for k, v in (audit.get("issues") or {}).items()},
        "unresolved": unresolved,
        "artifacts": [{"path": "deck.pptx", "kind": "pptx"},
                      {"path": "fit_report.md", "kind": "markdown"}],
    }
    out_dir = args.out_dir or os.path.dirname(os.path.abspath(args.out))
    os.makedirs(out_dir, exist_ok=True)
    json.dump(result, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    md = ["# 模板适配报告（%s）" % result["case_id"], "",
          "- 模板页尺寸：%s" % result["template"]["slide_size"],
          "- 模板版式：%s" % "、".join(result["template"]["layouts"][:8]),
          "- 主题字体：%s / %s" % (result["template"]["fonts"].get("major", "-"),
                                 result["template"]["fonts"].get("minor", "-")),
          "- 输出页数：%d" % result["slide_count"], "",
          "| 页 | 版式 | 标题占位符 | 正文占位符 |", "|---|---|---|---|"]
    for s in result["slides"]:
        md.append("| %s | %s | %s | %s |" % (s.get("index"), s.get("layout"),
                                             "是" if s.get("title_placeholder") else "否",
                                             "是" if s.get("body_placeholder") else "否"))
    md += ["", "## 待处理问题", ""]
    md += ["- %s" % u["issue"] for u in unresolved] if unresolved else ["无"]
    open(os.path.join(out_dir, "fit_report.md"), "w", encoding="utf-8").write("\n".join(md))

    print(json.dumps({"status": "ok", "out": args.out, "case_status": status,
                      "slides": result["slide_count"], "unresolved": len(unresolved)}, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
