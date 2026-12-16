#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""系列一致性核查：对象用对 / 样式统一 / 内容保留。

generation_record.json（生成后逐图登记）:
{"figures": [{"name": "fig1", "file": "fig1.png", "palette_primary": "#4C72B0",
              "font_family": "Arial", "line_width": 1.5, "panel_label": "a",
              "objects": ["o1","o2"], "elements_present": ["…"]}]}

用法:
    python3 audit_series.py --spec work/style_spec.json --map work/asset_map.json \
        --record work/generation_record.json --out work/audit.json
"""
import argparse
import json
import os
import sys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True)
    ap.add_argument("--map", required=True)
    ap.add_argument("--record", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    spec = json.load(open(args.spec, encoding="utf-8-sig"))
    amap = json.load(open(args.map, encoding="utf-8-sig"))
    rec = json.load(open(args.record, encoding="utf-8-sig"))

    issues = {"objects": [], "style": [], "content": [], "delivery": []}
    want_obj = {f["name"]: set(f.get("objects", [])) for f in amap.get("figures", [])}
    keep = {f["name"]: f.get("keep_elements", []) for f in amap.get("figures", [])}
    seen = set()

    for f in rec.get("figures", []):
        name = f.get("name")
        seen.add(name)
        if name not in want_obj:
            issues["objects"].append({"figure": name, "issue": "记录中出现未计划的图"})
            continue
        got = set(f.get("objects", []))
        if got != want_obj[name]:
            issues["objects"].append({"figure": name, "issue": "对象与 asset_map 不一致：缺 %s 多 %s"
                                      % (sorted(want_obj[name] - got), sorted(got - want_obj[name]))})
        p = spec.get("palette", {})
        if f.get("palette_primary") and f["palette_primary"].lower() != str(p.get("primary")).lower():
            issues["style"].append({"figure": name, "issue": "主色不一致: %s" % f.get("palette_primary")})
        fam = spec.get("fonts", {}).get("family")
        if f.get("font_family") and fam and f["font_family"].lower() != str(fam).lower():
            issues["style"].append({"figure": name, "issue": "字体不一致: %s" % f.get("font_family")})
        lw = spec.get("lines", {}).get("series_width")
        if f.get("line_width") is not None and lw is not None and float(f["line_width"]) != float(lw):
            issues["style"].append({"figure": name, "issue": "线宽不一致: %s" % f.get("line_width")})
        miss = [e for e in keep.get(name, []) if e not in (f.get("elements_present") or [])]
        if miss:
            issues["content"].append({"figure": name, "issue": "缺少必须保留要素: %s" % "、".join(miss)})
        if not f.get("file"):
            issues["delivery"].append({"figure": name, "issue": "无图稿文件"})

    for name in want_obj:
        if name not in seen:
            issues["delivery"].append({"figure": name, "issue": "计划中的图未生成"})

    blocking = sum(len(v) for k, v in issues.items() if k in ("objects", "delivery"))
    audit = {"issues": issues, "blocking": blocking, "ok": blocking == 0,
             "figures": sorted(seen)}
    json.dump(audit, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({"status": "ok", "blocking": blocking,
                      "counts": {k: len(v) for k, v in issues.items() if v}}, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
