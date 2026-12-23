#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""大纲 JSON → .pptx（生成模式）。

用法:
    python3 build_deck.py --outline work/outline.json --out /app/output/deck.pptx [--template tpl.pptx]
"""
import argparse
import json
import os
import sys

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

FONT = "微软雅黑"
RED = RGBColor(0x8C, 0x1C, 0x13)
DARK = RGBColor(0x2B, 0x2B, 0x2B)
GRAY = RGBColor(0x6B, 0x6B, 0x6B)
W, H = 13.333, 7.5


def add_text(slide, x, y, w, h, lines, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, gap=6, spacing=1.15):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    for m in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
        setattr(tf, m, 0)
    for i, (text, size, bold, color) in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(gap)
        p.line_spacing = spacing
        r = p.add_run()
        r.text = text
        r.font.size = Pt(size)
        r.font.bold = bold
        r.font.color.rgb = color
        r.font.name = FONT
        rPr = r._r.get_or_add_rPr()
        ea = rPr.find("{http://schemas.openxmlformats.org/drawingml/2006/main}ea")
        if ea is None:
            ea = rPr.makeelement("{http://schemas.openxmlformats.org/drawingml/2006/main}ea", {})
            rPr.append(ea)
        ea.set("typeface", FONT)


def fit_bullet_size(bullets, width_emu, height_emu, start=16, minimum=11):
    import math
    if not bullets:
        return start
    text = "\n".join(str(b) for b in bullets)
    cjk = sum(1 for ch in text if ord(ch) > 0x2E80)
    units = cjk + (len(text) - cjk) * 0.55
    w_pt = width_emu / 12700.0
    h_pt = height_emu / 12700.0
    size = start
    while size > minimum:
        per = max(1, int(w_pt / size))
        lines = math.ceil(units / per)
        if lines * size * 1.45 <= h_pt * 0.95:
            break
        size -= 1
    return size


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--outline", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--template", default=None)
    args = ap.parse_args()

    outline = json.load(open(args.outline, encoding="utf-8-sig"))
    prs = Presentation(args.template) if args.template and os.path.exists(args.template) else Presentation()
    prs.slide_width, prs.slide_height = Inches(W), Inches(H)
    slides = outline.get("slides", [])
    total = len(slides)

    for i, s in enumerate(slides, start=1):
        slide = prs.slides.add_slide(prs.slide_layouts[min(6, len(prs.slide_layouts) - 1)])
        layout = s.get("layout", "content")
        if layout == "title":
            add_text(slide, 1.0, 2.2, 11.3, 1.4, [(s.get("title", ""), 34, True, RED)])
            if s.get("claim"):
                add_text(slide, 1.0, 3.6, 11.3, 0.8, [(s["claim"], 16, False, DARK)])
            if s.get("evidence"):
                add_text(slide, 1.0, 5.6, 11.3, 0.5,
                         [("来源：" + "；".join(e.get("ref", "") for e in s["evidence"]), 11, False, GRAY)])
        else:
            add_text(slide, 0.8, 0.45, 11.7, 0.9, [(s.get("title", ""), 24, True, RED)])
            y = 1.5
            if s.get("claim"):
                add_text(slide, 0.8, y, 11.7, 0.7, [(s["claim"], 16, True, DARK)])
                y += 0.85
            bullets = s.get("bullets") or []
            if bullets:
                bsize = fit_bullet_size(bullets[:5], Inches(11.5), Inches(3.6), start=16)
                add_text(slide, 0.85, y, 11.5, 3.6,
                         [("▪ " + b, bsize, False, DARK) for b in bullets[:5]], gap=10, spacing=1.3)
            if s.get("image") and os.path.exists(s["image"]):
                try:
                    slide.shapes.add_picture(s["image"], Inches(8.6), Inches(2.2), Inches(4.0), Inches(3.0))
                except Exception:
                    pass
            if s.get("evidence"):
                add_text(slide, 0.8, 6.55, 11.7, 0.4,
                         [("证据：" + "；".join(e.get("ref", "") for e in s["evidence"]), 10.5, False, GRAY)])
            add_text(slide, 11.9, 6.95, 1.0, 0.3, [("%02d / %02d" % (i, total), 10, False, GRAY)],
                     align=PP_ALIGN.RIGHT)
        if s.get("notes"):
            slide.notes_slide.notes_text_frame.text = s["notes"]

    os.makedirs(os.path.dirname(os.path.abspath(args.out)) or ".", exist_ok=True)
    prs.save(args.out)
    print(json.dumps({"status": "ok", "out": args.out, "slides": total}, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
