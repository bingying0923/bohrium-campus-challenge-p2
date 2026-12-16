#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""合成 result.json + viz_notes.md。

用法:
    python3 make_result.py --case-json /input/case.json --choose work/choose.json \
        --audit work/audit.json --spec work/spec.json --out /app/output/result.json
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
    ap.add_argument("--choose", required=True)
    ap.add_argument("--audit", required=True)
    ap.add_argument("--spec", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--out-dir", default=None)
    args = ap.parse_args()

    case = load(args.case_json, {}) or {}
    choose = load(args.choose, {}) or {}
    audit = load(args.audit, {}) or {}
    spec = load(args.spec, {}) or {}

    unresolved = []
    for k, v in (audit.get("issues") or {}).items():
        for it in v:
            unresolved.append({"issue": "%s: %s" % (k, it.get("issue", "")), "why": "自动核查",
                               "suggested_action": "按规则修订后重跑"})
    status = "success" if audit.get("ok") else "partial"

    result = {
        "case_id": case.get("case_id") or case.get("id") or "unknown",
        "status": status,
        "chart": {"type": choose.get("chart"), "path": "chart.svg",
                  "width": 800, "height": 500,
                  "title": spec.get("title", ""),
                  "xlabel": spec.get("xlabel", choose.get("x", "")),
                  "ylabel": spec.get("ylabel", choose.get("y", "")),
                  "legend": [str(spec.get("group"))] if spec.get("group") else [],
                  "n": choose.get("n", 0)},
        "reason": choose.get("reason", []),
        "encodings": [{"channel": "x", "field": choose.get("x", ""), "note": "类别/数值"},
                      {"channel": "y", "field": choose.get("y", ""), "note": "数值 + 单位"}],
        "audit": {k: {"ok": not v, "issues": v} for k, v in (audit.get("issues") or {}).items()},
        "unresolved": unresolved,
        "artifacts": [{"path": "chart.svg", "kind": "svg"},
                      {"path": "viz_notes.md", "kind": "markdown"}],
    }
    out_dir = args.out_dir or os.path.dirname(os.path.abspath(args.out))
    os.makedirs(out_dir, exist_ok=True)
    json.dump(result, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    md = ["# 可视化说明", "",
          "- 图表类型：%s" % result["chart"]["type"],
          "- 字段：x=%s，y=%s" % (choose.get("x"), choose.get("y")),
          "- 样本量：%s" % choose.get("n"), "",
          "## 选图理由", ""] + ["- " + r for r in result["reason"]] + [
          "", "## 编码", "", "- 色板：#4C72B0 / #DD8452 / #55A868 / #C44E52",
          "- 轴标签含单位；刻度自动取整", "", "## 待处理", ""]
    md += ["- " + u["issue"] for u in unresolved] if unresolved else ["无"]
    open(os.path.join(out_dir, "viz_notes.md"), "w", encoding="utf-8").write("\n".join(md))

    print(json.dumps({"status": "ok", "out": args.out, "case_status": status,
                      "issues": len(unresolved)}, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
