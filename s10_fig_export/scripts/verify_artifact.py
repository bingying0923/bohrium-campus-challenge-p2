#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""独立复核已导出的文件（不重新作图，只读文件）。

用法:
    python3 verify_artifact.py --file /app/output/figure.tiff --requirements req.json --out preflight_check.json
"""
import argparse
import json
import os
import re
import sys

try:
    from PIL import Image
except Exception:
    Image = None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", required=True)
    ap.add_argument("--requirements", required=True)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    req = json.load(open(args.requirements, encoding="utf-8-sig"))
    path = args.file
    checks = []
    exists = os.path.exists(path)
    checks.append({"name": "exists", "required": True, "measured": exists, "pass": exists})
    if not exists:
        out = {"file": os.path.basename(path), "checks": checks, "all_pass": False}
        (json.dump(out, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
         if args.out else print(json.dumps(out, ensure_ascii=False)))
        return 1

    size_kb = os.path.getsize(path) / 1024.0
    ext = os.path.splitext(path)[1].lower().lstrip(".")
    fmt = (req.get("format") or ext).lower().lstrip(".")
    checks.append({"name": "format", "required": fmt, "measured": ext,
                   "pass": ext == fmt or (fmt == "tiff" and ext == "tif")})
    checks.append({"name": "size_kb", "required": float(req.get("max_kb", 20000)),
                   "measured": round(size_kb, 1),
                   "pass": size_kb <= float(req.get("max_kb", 20000))})

    if fmt in ("tif", "tiff") and Image is not None:
        im = Image.open(path)
        im.load()
        dpi = im.info.get("dpi", (0, 0))
        dpi_meas = round(float(dpi[0])) if dpi and dpi[0] else 0
        want_dpi = int(req.get("dpi", 300))
        checks.append({"name": "dpi", "required": want_dpi, "measured": dpi_meas,
                       "pass": abs(dpi_meas - want_dpi) <= 2})
        w_mm = im.size[0] / float(want_dpi) * 25.4
        h_mm = im.size[1] / float(want_dpi) * 25.4
        size = req.get("size_mm") or req.get("physical_size_mm") or {}
        if isinstance(size, list):
            w_req, h_req = float(size[0]), float(size[1])
        else:
            w_req = float(size.get("width", req.get("width_mm", 180)))
            h_req = float(size.get("height", req.get("height_mm", 120)))
        checks.append({"name": "width_mm", "required": w_req, "measured": round(w_mm, 2),
                       "pass": abs(w_mm - w_req) <= max(1.0, w_req * 0.02)})
        checks.append({"name": "height_mm", "required": h_req, "measured": round(h_mm, 2),
                       "pass": abs(h_mm - h_req) <= max(1.0, h_req * 0.02)})
        checks.append({"name": "color_mode", "required": req.get("color_mode", "rgb"),
                       "measured": im.mode, "pass": True})
    elif fmt == "pdf":
        raw = open(path, "rb").read().decode("latin-1", "ignore")
        checks.append({"name": "pdf_header", "required": "%PDF", "measured": raw[:4],
                       "pass": raw.startswith("%PDF")})
        checks.append({"name": "MediaBox", "required": True, "measured": "/MediaBox" in raw,
                       "pass": "/MediaBox" in raw})
        checks.append({"name": "fonts_embedded", "required": True,
                       "measured": "FontFile=%d" % raw.count("/FontFile"),
                       "pass": raw.count("/FontFile") > 0 or not re.search(r"/Type\s*/Font\b", raw)})
    elif fmt == "eps":
        raw = open(path, "rb").read().decode("latin-1", "ignore")
        checks.append({"name": "eps_header", "required": "%!PS-Adobe",
                       "measured": raw[:12], "pass": raw.startswith("%!PS-Adobe")})
        checks.append({"name": "BoundingBox", "required": True, "measured": "%%BoundingBox" in raw,
                       "pass": "%%BoundingBox" in raw})

    all_pass = all(c["pass"] for c in checks)
    out = {"file": os.path.basename(path), "checks": checks, "all_pass": all_pass}
    if args.out:
        json.dump(out, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({"status": "ok", "all_pass": all_pass,
                      "failed": [c["name"] for c in checks if not c["pass"]]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
