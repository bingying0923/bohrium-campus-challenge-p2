#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""对象↔素材映射与核对。

case_norm.json:
{"objects": [{"id": "o1", "name": "线粒体", "asset": "mito_line.svg", "count": 1, "required": true}],
 "figures": [{"name": "fig1", "content": "…", "objects": ["o1"], "keep_elements": ["…"]}]}

用法:
    python3 asset_map.py --case work/case_norm.json --out work/asset_map.json
"""
import argparse
import json
import os
import sys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    case = json.load(open(args.case, encoding="utf-8-sig"))
    objs = case.get("objects", [])
    issues = []
    ids = [o.get("id") for o in objs]
    if len(ids) != len(set(ids)):
        issues.append("对象 id 重复")
    for o in objs:
        if o.get("required") and not o.get("asset"):
            issues.append("必选对象缺素材: %s" % o.get("name"))

    used = set()
    for f in case.get("figures", []):
        for oid in f.get("objects", []):
            used.add(oid)
            if oid not in ids:
                issues.append("图 %s 引用了未定义对象 %s" % (f.get("name"), oid))
    unused = [o["id"] for o in objs if o["id"] not in used]
    missing_req = [o.get("name") for o in objs if o.get("required") and o["id"] not in used]
    if missing_req:
        issues.append("必选对象未被任何图使用: %s" % "、".join(str(x) for x in missing_req))

    amap = {"objects": [{"id": o.get("id"), "name": o.get("name"), "asset": o.get("asset"),
                         "count": o.get("count", 1), "required": bool(o.get("required"))} for o in objs],
            "figures": [{"name": f.get("name"), "objects": f.get("objects", []),
                         "content": f.get("content", ""),
                         "keep_elements": f.get("keep_elements", [])} for f in case.get("figures", [])],
            "unused_objects": unused, "issues": issues}
    os.makedirs(os.path.dirname(os.path.abspath(args.out)) or ".", exist_ok=True)
    json.dump(amap, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({"status": "ok", "objects": len(objs), "figures": len(amap["figures"]),
                      "issues": len(issues)}, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
