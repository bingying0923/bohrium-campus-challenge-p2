#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把内容套进 PPT 模板（按占位符类型选版式、写占位符、自动缩字号、可插图）。

用法:
    python3 apply_template.py --template template.pptx --content work/content.json \
        --out /app/output/deck.pptx

content.json:
{"title": "...", "subtitle": "...",
 "slides": [
   {"title": "...", "bullets": ["..."], "notes": "...",
    "layout": "content|two_content|section", "left": [...], "right": [...],
    "image": "img.png"}
 ]}
"""
import argparse
import json
import math
import os
import sys

from pptx import Presentation
from pptx.enum.shapes import PP_PLACEHOLDER
from pptx.util import Pt

TITLE_TYPES = {PP_PLACEHOLDER.TITLE, PP_PLACEHOLDER.CENTER_TITLE, PP_PLACEHOLDER.VERTICAL_TITLE}
BODY_TYPES = {PP_PLACEHOLDER.BODY, PP_PLACEHOLDER.OBJECT, PP_PLACEHOLDER.VERTICAL_BODY,
              PP_PLACEHOLDER.VERTICAL_OBJECT}
SUB_TYPES = {PP_PLACEHOLDER.SUBTITLE}
PIC_TYPES = {PP_PLACEHOLDER.PICTURE}
IGNORE_TYPES = {PP_PLACEHOLDER.DATE, PP_PLACEHOLDER.FOOTER, PP_PLACEHOLDER.SLIDE_NUMBER}


def ph_type(ph):
    try:
        return ph.placeholder_format.type
    except Exception:
        return None


def layout_by_name(prs, keywords):
    for lay in prs.slide_layouts:
        if any(k.lower() in lay.name.lower() for k in keywords):
            return lay
    return None


def layout_by_types(prs, need_title=True, need_body=True):
    for lay in prs.slide_layouts:
        types = {ph_type(p) for p in lay.placeholders}
        has_t = bool(types & TITLE_TYPES)
        has_b = bool(types & BODY_TYPES)
        if (has_t or not need_title) and (has_b or not need_body):
            return lay
    return None


def pick_layout(prs, kind):
    if kind == "title":
        lay = layout_by_name(prs, ["Title Slide", "标题幻灯片", "标题页"])
    elif kind == "two_content":
        lay = layout_by_name(prs, ["Two Content", "两栏", "双栏", "Comparison", "比较"])
    elif kind == "section":
        lay = layout_by_name(prs, ["Section Header", "节标题"])
    else:
        lay = layout_by_name(prs, ["Title and Content", "标题和内容", "Content"])
    if lay is None:
        if kind == "title":
            lay = layout_by_types(prs, True, False)
        else:
            lay = layout_by_types(prs, True, True)
    if lay is None:
        lay = prs.slide_layouts[min(6, len(prs.slide_layouts) - 1)]
    return lay


def first_ph(slide, types):
    for ph in slide.placeholders:
        if ph_type(ph) in types:
            return ph
    return None


def body_phs(slide):
    out = []
    for ph in slide.placeholders:
        if ph_type(ph) in BODY_TYPES:
            out.append(ph)
    return out


def fit_size(text, box_w_emu, box_h_emu, start=20, minimum=12):
    """按文本长度估算可用字号（中文 1 字符≈1em，英文≈0.55em）。"""
    if not text:
        return start
    w_pt = box_w_emu / 12700.0
    h_pt = box_h_emu / 12700.0
    size = start
    while size > minimum:
        cjk = sum(1 for ch in text if ord(ch) > 0x2E80)
        width_units = cjk + (len(text) - cjk) * 0.55
        per_line = max(1, int(w_pt / size))
        lines = math.ceil(width_units / per_line)
        need = lines * size * 1.45
        if need <= h_pt * 0.95:
            return size
        size -= 1
    return minimum


def set_text(ph, text, size=None, bold=False):
    tf = ph.text_frame
    tf.word_wrap = True
    tf.clear()
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = text
    if size is None:
        size = fit_size(text, ph.width or 6000000, ph.height or 2000000)
    r.font.size = Pt(size)
    r.font.bold = bold


def set_bullets(ph, bullets, start=20, minimum=12):
    tf = ph.text_frame
    tf.word_wrap = True
    tf.clear()
    bullets = [b for b in bullets if str(b).strip()]
    if not bullets:
        r = tf.paragraphs[0].add_run()
        r.text = ""
        return
    size = fit_size("\n".join(str(b) for b in bullets), ph.width or 6000000,
                    ph.height or 2500000, start=start, minimum=minimum)
    for i, b in enumerate(bullets[:8]):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        r = p.add_run()
        r.text = str(b)
        r.font.size = Pt(size)


def set_picture(ph, image_path):
    """把图片放进图片占位符（用 insert_picture 保留占位符位置尺寸）。"""
    try:
        from pptx.util import Emu
        pic = ph.insert_picture(image_path)
        return pic is not None
    except Exception:
        return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--template", required=True)
    ap.add_argument("--content", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    content = json.load(open(args.content, encoding="utf-8-sig"))
    prs = Presentation(args.template)
    # 清空模板自带的示例页（保留母版/版式/主题）
    while len(prs.slides._sldIdLst):
        sldId = prs.slides._sldIdLst[0]
        rId = sldId.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id")
        prs.part.drop_rel(rId)
        prs.slides._sldIdLst.remove(sldId)

    unresolved = []

    # 标题页
    title_lay = pick_layout(prs, "title")
    slide1 = prs.slides.add_slide(title_lay)
    tp = first_ph(slide1, TITLE_TYPES)
    if tp:
        set_text(tp, content.get("title", ""), bold=True)
    else:
        tb = slide1.shapes.add_textbox(0, 0, 1, 1)
        tb.text = content.get("title", "")
        unresolved.append({"page": 1, "issue": "标题页无标题占位符", "why": "版式占位符缺失",
                           "suggested_action": "自绘文本框"})
    sp = first_ph(slide1, SUB_TYPES)
    if content.get("subtitle"):
        if sp:
            set_text(sp, content["subtitle"])
        else:
            tb = slide1.shapes.add_textbox(0, 0, 1, 1)
            tb.text = content["subtitle"]

    # 内容页
    for i, s in enumerate(content.get("slides", []), start=2):
        kind = s.get("layout", "content")
        if kind == "section" and content.get("sections"):
            pass
        lay = pick_layout(prs, kind if kind in ("two_content", "section") else "content")
        slide = prs.slides.add_slide(lay)
        tp = first_ph(slide, TITLE_TYPES)
        if tp:
            set_text(tp, s.get("title", ""), bold=True)
        else:
            unresolved.append({"page": i, "issue": "内容页无标题占位符", "why": "版式占位符缺失",
                               "suggested_action": "改用带标题占位符的版式"})
        bodies = body_phs(slide)
        if kind == "two_content" and len(bodies) >= 2:
            set_bullets(bodies[0], s.get("left") or (s.get("bullets") or [])[:4])
            set_bullets(bodies[1], s.get("right") or (s.get("bullets") or [])[4:])
        elif bodies:
            set_bullets(bodies[0], s.get("bullets") or [])
        elif s.get("bullets"):
            tb = slide.shapes.add_textbox(0, 0, 1, 1)
            tf = tb.text_frame
            for j, b in enumerate(s.get("bullets", [])[:6]):
                p = tf.paragraphs[0] if j == 0 else tf.add_paragraph()
                p.add_run().text = str(b)
            unresolved.append({"page": i, "issue": "内容页无正文占位符", "why": "版式占位符缺失",
                               "suggested_action": "改用带正文占位符的版式"})
        if s.get("image"):
            for ph in slide.placeholders:
                if ph_type(ph) in PIC_TYPES:
                    if not set_picture(ph, s["image"]):
                        unresolved.append({"page": i, "issue": "图片插入失败", "why": "占位符/路径问题",
                                           "suggested_action": "检查图片路径或改用空白版式插入"})
                    break
        if s.get("notes"):
            slide.notes_slide.notes_text_frame.text = s["notes"]

    out_dir = os.path.dirname(os.path.abspath(args.out)) or "."
    os.makedirs(out_dir, exist_ok=True)
    prs.save(args.out)
    log = {"title_layout": title_lay.name, "slides": 1 + len(content.get("slides", [])),
           "unresolved": unresolved}
    json.dump(log, open(os.path.join(out_dir, "apply_log.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(json.dumps({"status": "ok", "out": args.out, "title_layout": title_lay.name,
                      "unresolved": len(unresolved)}, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
