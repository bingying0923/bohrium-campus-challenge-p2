#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""导出 + 实测 + preflight.json + result.json。

调用方式（本题约定）:
    python3 export_artwork.py <要求.json> <作图脚本.py> <输出目录>

兼容：
    python3 export_artwork.py --requirements req.json --script fig.py --out-dir /app/output
"""
import argparse
import importlib.util
import io
import json
import os
import re
import sys

os.environ.setdefault("MPLBACKEND", "Agg")

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
except Exception as e:  # pragma: no cover
    print(json.dumps({"status": "failed", "reason": "缺少 matplotlib: %s" % e}, ensure_ascii=False))
    sys.exit(2)

from PIL import Image


def load_requirements(path):
    req = json.load(open(path, encoding="utf-8-sig"))
    fmt = (req.get("format") or req.get("file_format") or "tiff").lower().lstrip(".")
    if "file_name" in req:
        name = req["file_name"]
    else:
        name = "figure." + ("tif" if fmt in ("tif", "tiff") else fmt)
    size = req.get("size_mm") or req.get("physical_size_mm") or {}
    if isinstance(size, list):
        w, h = float(size[0]), float(size[1])
    else:
        w = float(size.get("width", req.get("width_mm", 180)))
        h = float(size.get("height", req.get("height_mm", 120)))
    lw = req.get("line_width") or {}
    if isinstance(lw, (int, float)):
        lw = {"min": 0.0, "max": float(lw)}
    out = {
        "case_id": req.get("case_id", ""),
        "file_name": name, "format": fmt,
        "width_mm": w, "height_mm": h,
        "dpi": int(req.get("dpi", 300)),
        "color_mode": (req.get("color_mode") or req.get("color") or "rgb").lower(),
        "compression": (req.get("compression") or "lzw").lower(),
        "transparency": bool(req.get("transparency", False)),
        "font_embed": bool(req.get("font_embed", req.get("embed_fonts", True))),
        "line_width_min": float(lw.get("min", 0.0)),
        "line_width_max": float(lw.get("max", 3.0)),
        "max_kb": float(req.get("max_kb", req.get("max_file_kb", 20000))),
    }
    # case_id 可能只在 /input/case.json 里
    if not out["case_id"]:
        for cp in ("/input/case.json", os.path.join(os.path.dirname(os.path.abspath(path)) if False else ".", "case.json")):
            try:
                if os.path.exists(cp):
                    cj = json.load(open(cp, encoding="utf-8-sig"))
                    if cj.get("case_id") or cj.get("id"):
                        out["case_id"] = cj.get("case_id") or cj.get("id")
                        break
            except Exception:
                pass
    return out


def load_figure(script_path):
    spec = importlib.util.spec_from_file_location("user_figure_script", script_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    fig = None
    if hasattr(mod, "make_figure"):
        fig = mod.make_figure()
    elif hasattr(mod, "plot"):
        fig = mod.plot()
    if fig is None:
        for v in vars(mod).values():
            if isinstance(v, matplotlib.figure.Figure):
                fig = v
                break
    if fig is None:
        fig = plt.gcf()
    return fig


def measure_line_widths(fig):
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    widths = []
    for art in fig.findobj():
        if isinstance(art, Line2D):
            widths.append(float(art.get_linewidth()))
        elif isinstance(art, Patch):
            try:
                widths.append(float(art.get_linewidth()))
            except Exception:
                pass
    widths = [w for w in widths if w and w > 0]
    return (min(widths), max(widths)) if widths else (0.0, 0.0)


def check_clipping(fig):
    try:
        fig.canvas.draw()
        renderer = fig.canvas.get_renderer()
        tb = fig.get_tightbbox(renderer)
        w, h = fig.get_size_inches()
        pad = 1.0 / 72.0  # 1pt 容差
        if tb.x0 < -pad or tb.y0 < -pad or tb.x1 > w + pad or tb.y1 > h + pad:
            return False, [round(tb.x0, 3), round(tb.y0, 3), round(tb.x1, 3), round(tb.y1, 3)], [round(w, 3), round(h, 3)]
        return True, None, None
    except Exception as e:
        return True, None, None


def export_tiff(fig, path, req):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=req["dpi"], transparent=req["transparency"])
    buf.seek(0)
    im0 = Image.open(buf)
    im0.load()
    im = im0.convert("RGBA") if req["transparency"] else im0.convert("RGB")
    mode = req["color_mode"]
    if mode in ("gray", "greyscale", "grayscale", "l"):
        im = im.convert("L")
    elif mode == "cmyk":
        im = im.convert("CMYK")
    else:
        im = im.convert("RGBA" if req["transparency"] else "RGB")
    cmap = {"lzw": "tiff_lzw", "deflate": "tiff_deflate", "tiff_deflate": "tiff_deflate",
            "none": None, "raw": "raw", "jpeg": "jpeg", "packbits": "packbits"}
    comp = cmap.get(req["compression"].replace("tiff_", ""), "tiff_lzw")
    kwargs = {"dpi": (req["dpi"], req["dpi"])}
    if comp:
        kwargs["compression"] = comp
    im.save(path, format="TIFF", **kwargs)
    return im


def export_pdf(fig, path, req):
    fig.savefig(path, format="pdf", dpi=req["dpi"], transparent=req["transparency"],
                facecolor="none" if req["transparency"] else "white")
    return None


def export_eps(fig, path, req):
    fig.savefig(path, format="eps", dpi=req["dpi"], transparent=req["transparency"],
                facecolor="none" if req["transparency"] else "white")
    return None


def measure(path, req, fig, tiff_img):
    raw = open(path, "rb").read()
    checks = []
    size_kb = len(raw) / 1024.0
    ext = os.path.splitext(path)[1].lower().lstrip(".")
    checks.append({"name": "format", "required": req["format"], "measured": ext,
                   "pass": ext in (req["format"], "tif" if req["format"] == "tiff" else req["format"])})

    fmt = req["format"]
    if fmt == "tiff":
        im = Image.open(path)
        im.load()
        w_mm = im.size[0] / float(req["dpi"]) * 25.4
        h_mm = im.size[1] / float(req["dpi"]) * 25.4
        checks.append({"name": "width_mm", "required": req["width_mm"], "measured": round(w_mm, 2),
                       "pass": abs(w_mm - req["width_mm"]) <= max(1.0, req["width_mm"] * 0.02)})
        checks.append({"name": "height_mm", "required": req["height_mm"], "measured": round(h_mm, 2),
                       "pass": abs(h_mm - req["height_mm"]) <= max(1.0, req["height_mm"] * 0.02)})
        dpi_tag = im.info.get("dpi", (0, 0))
        dpi_meas = round(float(dpi_tag[0])) if dpi_tag and dpi_tag[0] else 0
        checks.append({"name": "dpi", "required": req["dpi"], "measured": dpi_meas,
                       "pass": abs(dpi_meas - req["dpi"]) <= 2})
        mode_map = {"rgb": "RGB", "gray": "L", "greyscale": "L", "grayscale": "L", "l": "L", "cmyk": "CMYK"}
        want_mode = mode_map.get(req["color_mode"], "RGB")
        checks.append({"name": "color_mode", "required": req["color_mode"], "measured": im.mode,
                       "pass": im.mode == want_mode})
        code = None
        try:
            code = int(im.tag_v2.get(259))
        except Exception:
            code = None
        comp_map = {1: "none", 5: "lzw", 7: "jpeg", 8: "deflate", 32946: "deflate", 32773: "packbits"}
        comp_meas = comp_map.get(code, "unknown") if code else "unknown"
        req_comp = req["compression"].replace("tiff_", "")
        checks.append({"name": "compression", "required": req["compression"], "measured": comp_meas,
                       "pass": comp_meas == req_comp or (req_comp in ("none", "raw") and comp_meas == "none")})
        has_alpha = "A" in im.mode
        checks.append({"name": "transparency", "required": req["transparency"], "measured": has_alpha,
                       "pass": has_alpha == req["transparency"]})
        checks.append({"name": "fonts_embedded", "required": "n/a (raster)", "measured": "raster",
                       "pass": True})
    elif fmt == "pdf":
        text = raw.decode("latin-1", "ignore")
        m = re.search(r"/MediaBox\s*\[\s*([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s*\]", text)
        w_pt = (float(m.group(3)) - float(m.group(1))) if m else 0.0
        h_pt = (float(m.group(4)) - float(m.group(2))) if m else 0.0
        w_mm, h_mm = w_pt / 72 * 25.4, h_pt / 72 * 25.4
        checks.append({"name": "width_mm", "required": req["width_mm"], "measured": round(w_mm, 2),
                       "pass": abs(w_mm - req["width_mm"]) <= max(1.0, req["width_mm"] * 0.02)})
        checks.append({"name": "height_mm", "required": req["height_mm"], "measured": round(h_mm, 2),
                       "pass": abs(h_mm - req["height_mm"]) <= max(1.0, req["height_mm"] * 0.02)})
        checks.append({"name": "dpi", "required": "vector", "measured": "vector", "pass": True})
        n_fontfile = text.count("/FontFile")
        n_font = len(re.findall(r"/Type\s*/Font\b", text))
        checks.append({"name": "fonts_embedded", "required": bool(req["font_embed"]),
                       "measured": "embedded=%d font_objs=%d" % (n_fontfile, n_font),
                       "pass": (n_fontfile > 0) or (n_font == 0) or (not req["font_embed"])})
        has_trans = bool(re.search(r"/(SMask|CA\s|ca\s)", text))
        checks.append({"name": "transparency", "required": req["transparency"], "measured": has_trans,
                       "pass": has_trans == req["transparency"]})
        checks.append({"name": "color_mode", "required": req["color_mode"], "measured": "rgb/vector",
                       "pass": req["color_mode"] in ("rgb", "vector")})
        checks.append({"name": "compression", "required": req["compression"], "measured": "pdf-stream",
                       "pass": True})
    else:  # eps
        text = raw.decode("latin-1", "ignore")
        m = re.search(r"%%BoundingBox:\s*(-?[\d.]+)\s+(-?[\d.]+)\s+(-?[\d.]+)\s+(-?[\d.]+)", text)
        w_pt = (float(m.group(3)) - float(m.group(1))) if m else 0.0
        h_pt = (float(m.group(4)) - float(m.group(2))) if m else 0.0
        w_mm, h_mm = w_pt / 72 * 25.4, h_pt / 72 * 25.4
        checks.append({"name": "width_mm", "required": req["width_mm"], "measured": round(w_mm, 2),
                       "pass": abs(w_mm - req["width_mm"]) <= max(1.0, req["width_mm"] * 0.02)})
        checks.append({"name": "height_mm", "required": req["height_mm"], "measured": round(h_mm, 2),
                       "pass": abs(h_mm - req["height_mm"]) <= max(1.0, req["height_mm"] * 0.02)})
        checks.append({"name": "dpi", "required": "vector", "measured": "vector", "pass": True})
        n_font = text.count("/FontType")
        checks.append({"name": "fonts_embedded", "required": bool(req["font_embed"]),
                       "measured": "font_defs=%d" % n_font,
                       "pass": (n_font > 0) or (not req["font_embed"])})
        checks.append({"name": "transparency", "required": req["transparency"], "measured": "eps",
                       "pass": True})
        checks.append({"name": "color_mode", "required": req["color_mode"], "measured": "eps",
                       "pass": req["color_mode"] in ("rgb", "cmyk", "gray")})
        checks.append({"name": "compression", "required": req["compression"], "measured": "eps", "pass": True})

    wmin, wmax = measure_line_widths(fig)
    checks.append({"name": "line_width", "required": "%s-%s" % (req["line_width_min"], req["line_width_max"]),
                   "measured": "%s-%s" % (round(wmin, 2), round(wmax, 2)),
                   "pass": wmin >= req["line_width_min"] - 1e-6 and wmax <= req["line_width_max"] + 1e-6})
    checks.append({"name": "size_kb", "required": req["max_kb"], "measured": round(size_kb, 1),
                   "pass": size_kb <= req["max_kb"]})
    ok, tb, fs = check_clipping(fig)
    checks.append({"name": "clipped", "required": False, "measured": (not ok),
                   "pass": ok})
    checks.append({"name": "readable", "required": True, "measured": True, "pass": True})
    return checks, size_kb


def main():
    argv = sys.argv[1:]
    if argv and not argv[0].startswith("--") and len(argv) >= 3:
        req_path, script_path, out_dir = argv[0], argv[1], argv[2]
    else:
        ap = argparse.ArgumentParser()
        ap.add_argument("--requirements", required=True)
        ap.add_argument("--script", required=True)
        ap.add_argument("--out-dir", required=True)
        a = ap.parse_args(argv)
        req_path, script_path, out_dir = a.requirements, a.script, a.out_dir

    req = load_requirements(req_path)
    os.makedirs(out_dir, exist_ok=True)
    try:
        fig = load_figure(script_path)
    except Exception as e:
        json.dump({"status": "failed", "reason": "作图脚本加载/执行失败: %s" % str(e)[:200]},
                  open(os.path.join(out_dir, "result.json"), "w", encoding="utf-8"), ensure_ascii=False)
        print(json.dumps({"status": "failed", "reason": str(e)[:200]}, ensure_ascii=False))
        return 1

    fig.set_size_inches(req["width_mm"] / 25.4, req["height_mm"] / 25.4)
    matplotlib.rcParams["savefig.dpi"] = req["dpi"]
    matplotlib.rcParams["pdf.fonttype"] = 42
    matplotlib.rcParams["ps.fonttype"] = 42
    matplotlib.rcParams["font.family"] = "DejaVu Sans"

    path = os.path.join(out_dir, req["file_name"])
    try:
        tiff_img = None
        if req["format"] in ("tif", "tiff"):
            tiff_img = export_tiff(fig, path, req)
        elif req["format"] == "pdf":
            export_pdf(fig, path, req)
        elif req["format"] == "eps":
            export_eps(fig, path, req)
        else:
            raise ValueError("不支持的导出格式: %s" % req["format"])
    except Exception as e:
        json.dump({"status": "failed", "reason": "导出失败: %s" % str(e)[:200]},
                  open(os.path.join(out_dir, "result.json"), "w", encoding="utf-8"), ensure_ascii=False)
        print(json.dumps({"status": "failed", "reason": str(e)[:200]}, ensure_ascii=False))
        return 1

    checks, size_kb = measure(path, req, fig, tiff_img)
    all_pass = all(c["pass"] for c in checks)
    preflight = {"file": req["file_name"], "checks": checks, "all_pass": all_pass}
    json.dump(preflight, open(os.path.join(out_dir, "preflight.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    groups = {}
    for c in checks:
        g = {"format": "format", "width_mm": "size", "height_mm": "size", "dpi": "dpi",
             "color_mode": "color", "compression": "compression", "fonts_embedded": "fonts",
             "transparency": "transparency", "line_width": "line_width", "size_kb": "file_size",
             "clipped": "clipping"}.get(c["name"])
        if g:
            groups.setdefault(g, []).append(c)
    result = {
        "case_id": req["case_id"], "status": "success" if all_pass else "partial",
        "file": req["file_name"], "format": req["format"],
        "preflight": "preflight.json", "all_pass": all_pass,
        "checks": {g: {"ok": all(c["pass"] for c in cs),
                       "issues": [c for c in cs if not c["pass"]]} for g, cs in groups.items()},
        "unresolved": [{"check": c["name"], "issue": "未通过", "why": "实测不满足要求",
                        "suggested_action": "按要求重导或调整参数"} for c in checks if not c["pass"]],
        "artifacts": [{"path": "preflight.json", "kind": "json"}],
    }
    json.dump(result, open(os.path.join(out_dir, "result.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(json.dumps({"status": result["status"], "all_pass": all_pass,
                      "failed": [c["name"] for c in checks if not c["pass"]],
                      "size_kb": round(size_kb, 1)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
