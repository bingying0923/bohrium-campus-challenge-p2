#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""读取 PPT 模板：页尺寸、版式、占位符、主题字体与配色。

用法:
    python3 inspect_template.py --template template.pptx --out work/template_map.json
"""
import argparse
import json
import os
import re
import sys
import zipfile

from pptx import Presentation
from pptx.enum.shapes import PP_PLACEHOLDER


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--template", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    prs = Presentation(args.template)
    w, h = prs.slide_width / 914400, prs.slide_height / 914400

    layouts = []
    for i, lay in enumerate(prs.slide_layouts):
        phs = []
        for ph in lay.placeholders:
            try:
                ptype = str(ph.placeholder_format.type)
            except Exception:
                ptype = "UNKNOWN"
            phs.append({"idx": ph.placeholder_format.idx, "type": ptype, "name": ph.name})
        layouts.append({"index": i, "name": lay.name, "placeholders": phs})

    # 主题字体与配色（从 theme xml 提取）
    fonts = {"major": "", "minor": ""}
    colors = {}
    try:
        with zipfile.ZipFile(args.template) as z:
            names = [n for n in z.namelist() if n.startswith("ppt/theme/theme")]
            if names:
                xml = z.read(names[0]).decode("utf-8", "ignore")
                mm = re.search(r'<a:majorFont>.*?<a:latin typeface="([^"]*)"', xml, re.S)
                if mm:
                    fonts["major"] = mm.group(1)
                mm = re.search(r'<a:minorFont>.*?<a:latin typeface="([^"]*)"', xml, re.S)
                if mm:
                    fonts["minor"] = mm.group(1)
                for m in re.finditer(r'<a:(accent\d|dk1|lt1)><a:srgbClr val="([0-9A-Fa-f]{6})"', xml):
                    colors[m.group(1)] = m.group(2)
    except Exception:
        pass

    out = {"slide_size": "%gx%g" % (w, h), "width_in": round(w, 3), "height_in": round(h, 3),
           "layouts": layouts, "fonts": fonts, "colors": colors,
           "footer_layouts": [l["name"] for l in layouts if any("FOOTER" in p["type"] for p in l["placeholders"])]}
    os.makedirs(os.path.dirname(os.path.abspath(args.out)) or ".", exist_ok=True)
    json.dump(out, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({"status": "ok", "layouts": len(layouts), "size": out["slide_size"],
                      "fonts": fonts}, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
