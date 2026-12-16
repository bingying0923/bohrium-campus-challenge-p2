#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把内容套进 PPT 模板（写占位符，保留母版/主题）。

用法:
    python3 apply_template.py --template template.pptx --content work/content.json \
        --out /app/output/deck.pptx
"""
import argparse
import json
import os
import sys

from pptx import Presentation
from pptx.enum.shapes import PP_PLACEHOLDER
from pptx.util import Pt


def pick_layout(prs, keywords, fallback_idx=6):
    for lay in prs.slide_layouts:
        if any(k.lower() in lay.name.lower() for k in keywords):
            return lay
    return prs.slide_layouts[min(fallback_idx, len(prs.slide_layouts) - 1)]


def has_title(lay):
    for ph in lay.placeholders:
        try:
            if ph.placeholder_format.type in (PP_PLACEHOLDER.TITLE, PP_PLACEHOLDER.CENTER_TITLE):
                return True
        except Exception:
            pass
    return False


def title_ph(slide):
    for ph in slide.placeholders:
        try:
            if ph.placeholder_format.type in (PP_PLACEHOLDER.TITLE, PP_PLACEHOLDER.CENTER_TITLE):
                return ph
        except Exception:
            pass
    return None


def body_ph(slide):
    for ph in slide.placeholders:
        try:
            if ph.placeholder_format.type in (PP_PLACEHOLDER.BODY, PP_PLACEHOLDER.OBJECT):
                return ph
        except Exception:
            pass
    return None


def sub_ph(slide):
    for ph in slide.placeholders:
        try:
            if ph.placeholder_format.type == PP_PLACEHOLDER.SUBTITLE:
                return ph
        except Exception:
            pass
    return None


def set_text(ph, text, size, bold=False):
    tf = ph.text_frame
    tf.clear()
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = text
    r.font.size = Pt(size)
    r.font.bold = bold


def set_bullets(ph, bullets, size=20):
    tf = ph.text_frame
    tf.clear()
    for i, b in enumerate(bullets[:6]):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        r = p.add_run()
        r.text = b[:60]
        r.font.size = Pt(min(size, 20))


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
    title_lay = pick_layout(prs, ["Title Slide", "标题"])
    body_lay = pick_layout(prs, ["Title and Content", "标题和内容", "Content"])
    if not has_title(title_lay):
        unresolved.append({"page": 1, "issue": "未找到标题版式", "why": "模板无标题版式",
                           "suggested_action": "检查模板或改用空白版式"})

    slide1 = prs.slides.add_slide(title_lay)
    tp = title_ph(slide1)
    if tp:
        set_text(tp, content.get("title", ""), 28, True)
    else:
        tb = slide1.shapes.add_textbox(0, 0, 1, 1)
        tb.text = content.get("title", "")
        unresolved.append({"page": 1, "issue": "标题页无标题占位符", "why": "版式占位符缺失",
                           "suggested_action": "自绘文本框"})
    sp = sub_ph(slide1)
    if content.get("subtitle"):
        if sp:
            set_text(sp, content["subtitle"], 18)
        else:
            tb = slide1.shapes.add_textbox(0, 0, 1, 1)
            tb.text = content["subtitle"]

    for i, s in enumerate(content.get("slides", []), start=2):
        slide = prs.slides.add_slide(body_lay)
        tp = title_ph(slide)
        if tp:
            set_text(tp, s.get("title", ""), 24, True)
        else:
            unresolved.append({"page": i, "issue": "内容页无标题占位符", "why": "版式占位符缺失",
                               "suggested_action": "改用带标题占位符的版式"})
        bp = body_ph(slide)
        bullets = s.get("bullets") or []
        if bp:
            set_bullets(bp, bullets)
        elif bullets:
            tb = slide.shapes.add_textbox(0, 0, 1, 1)
            tf = tb.text_frame
            for j, b in enumerate(bullets[:6]):
                p = tf.paragraphs[0] if j == 0 else tf.add_paragraph()
                p.add_run().text = b[:60]
            unresolved.append({"page": i, "issue": "内容页无正文占位符", "why": "版式占位符缺失",
                               "suggested_action": "改用带正文占位符的版式"})
        if s.get("notes"):
            slide.notes_slide.notes_text_frame.text = s["notes"]

    os.makedirs(os.path.dirname(os.path.abspath(args.out)) or ".", exist_ok=True)
    prs.save(args.out)
    log = {"title_layout": title_lay.name, "body_layout": body_lay.name,
           "slides": 1 + len(content.get("slides", [])), "unresolved": unresolved}
    json.dump(log, open(os.path.join(os.path.dirname(os.path.abspath(args.out)), "apply_log.json"),
                        "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({"status": "ok", "out": args.out, "title_layout": title_lay.name,
                      "body_layout": body_lay.name, "unresolved": len(unresolved)}, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
