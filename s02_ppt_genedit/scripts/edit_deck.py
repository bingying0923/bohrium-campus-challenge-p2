#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""对已有 .pptx 做安全编辑（只改 run 级文字，不重建版式）。

用法:
    python3 edit_deck.py --deck input.pptx --edits work/edits.json --out /app/output/deck.pptx

edits.json:
{"edits": [
  {"op": "replace_text", "page": 2, "old": "旧文字", "new": "新文字"},
  {"op": "set_notes", "page": 2, "text": "备注"},
  {"op": "delete_slide", "page": 5},
  {"op": "add_slide", "after": 2, "layout": "content", "title": "T", "claim": "C", "bullets": ["a"], "notes": "N"},
  {"op": "move_slide", "from": 3, "to": 1},
  {"op": "replace_image", "page": 3, "shape": 0, "path": "img.png"}
]}
"""
import argparse
import json
import os
import sys

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

FONT = "微软雅黑"
RED = RGBColor(0x8C, 0x1C, 0x13)
DARK = RGBColor(0x2B, 0x2B, 0x2B)
W, H = 13.333, 7.5


def replace_in_slide(slide, old, new):
    hits = 0
    for shape in slide.shapes:
        if not shape.has_text_frame:
            continue
        for para in shape.text_frame.paragraphs:
            for run in para.runs:
                if old in run.text:
                    run.text = run.text.replace(old, new)
                    hits += 1
            if hits == 0 and old in para.text:
                # 跨 run：退回整段改写（格式取第一 run），并在日志中标注
                if para.runs:
                    first = para.runs[0]
                    for r in para.runs[1:]:
                        r._r.getparent().remove(r._r)
                    first.text = para.text.replace(old, new)
                    hits += 1
    return hits


def new_slide(prs, s):
    slide = prs.slides.add_slide(prs.slide_layouts[min(6, len(prs.slide_layouts) - 1)])
    tb = slide.shapes.add_textbox(Inches(0.8), Inches(0.45), Inches(11.7), Inches(0.9))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = s.get("title", "")
    r.font.size = Pt(24)
    r.font.bold = True
    r.font.color.rgb = RED
    r.font.name = FONT
    y = 1.5
    if s.get("claim"):
        tb2 = slide.shapes.add_textbox(Inches(0.8), Inches(y), Inches(11.7), Inches(0.7))
        p2 = tb2.text_frame.paragraphs[0]
        r2 = p2.add_run()
        r2.text = s["claim"]
        r2.font.size = Pt(16)
        r2.font.bold = True
        r2.font.color.rgb = DARK
        r2.font.name = FONT
        y += 0.85
    if s.get("bullets"):
        tb3 = slide.shapes.add_textbox(Inches(0.85), Inches(y), Inches(11.5), Inches(3.6))
        tf3 = tb3.text_frame
        tf3.word_wrap = True
        for i, b in enumerate(s["bullets"][:5]):
            p3 = tf3.paragraphs[0] if i == 0 else tf3.add_paragraph()
            r3 = p3.add_run()
            r3.text = "▪ " + b
            r3.font.size = Pt(16)
            r3.font.color.rgb = DARK
            r3.font.name = FONT
    if s.get("notes"):
        slide.notes_slide.notes_text_frame.text = s["notes"]
    return slide


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--deck", required=True)
    ap.add_argument("--edits", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    prs = Presentation(args.deck)
    edits = json.load(open(args.edits, encoding="utf-8-sig")).get("edits", [])
    log, unresolved = [], []

    for e in edits:
        op = e.get("op")
        page = e.get("page")
        try:
            if op == "replace_text":
                slides = [prs.slides[page - 1]] if page else list(prs.slides)
                hits = sum(replace_in_slide(sl, e.get("old", ""), e.get("new", "")) for sl in slides)
                log.append({"op": op, "page": page, "hits": hits,
                            "before": e.get("old", ""), "after": e.get("new", "")})
                if hits == 0:
                    unresolved.append({"op": op, "page": page,
                                       "issue": "未找到待替换文本",
                                       "why": "原 PPT 中不存在该文字",
                                       "suggested_action": "核对原文或在页内手工定位"})
            elif op == "set_notes":
                sl = prs.slides[page - 1]
                sl.notes_slide.notes_text_frame.text = e.get("text", "")
                log.append({"op": op, "page": page, "hits": 1, "before": "", "after": e.get("text", "")})
            elif op == "delete_slide":
                sldId = prs.slides._sldIdLst[page - 1]
                rId = sldId.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id")
                prs.part.drop_rel(rId)
                prs.slides._sldIdLst.remove(sldId)
                log.append({"op": op, "page": page, "hits": 1, "before": "slide %d" % page, "after": ""})
            elif op == "add_slide":
                sl = new_slide(prs, e)
                after = e.get("after")
                if after:
                    lst = prs.slides._sldIdLst
                    lst.remove(lst[-1])
                    lst.insert(after, sl._element)
                log.append({"op": op, "page": e.get("after", 0), "hits": 1,
                            "before": "", "after": e.get("title", "")})
            elif op == "move_slide":
                lst = prs.slides._sldIdLst
                item = lst[e["from"] - 1]
                lst.remove(item)
                lst.insert(e["to"] - 1, item)
                log.append({"op": op, "page": e["from"], "hits": 1,
                            "before": "from %d to %d" % (e["from"], e["to"]), "after": ""})
            elif op == "replace_image":
                sl = prs.slides[page - 1]
                pics = [s for s in sl.shapes if s.shape_type == MSO_SHAPE_TYPE.PICTURE]
                idx = e.get("shape", 0)
                if idx >= len(pics):
                    raise IndexError("图片序号越界")
                old = pics[idx]
                left, top, width, height = old.left, old.top, old.width, old.height
                old._element.getparent().remove(old._element)
                sl.shapes.add_picture(e["path"], left, top, width, height)
                log.append({"op": op, "page": page, "hits": 1, "before": "", "after": e["path"]})
            else:
                unresolved.append({"op": op, "page": page or 0, "issue": "未知操作",
                                   "why": "edits.json 中 op 不在支持列表",
                                   "suggested_action": "改用 replace_text/set_notes/add_slide/delete_slide/move_slide/replace_image"})
        except Exception as ex:
            unresolved.append({"op": op, "page": page or 0, "issue": str(ex)[:120],
                               "why": "执行出错", "suggested_action": "检查参数后重试"})

    os.makedirs(os.path.dirname(os.path.abspath(args.out)) or ".", exist_ok=True)
    prs.save(args.out)
    log_path = os.path.join(os.path.dirname(os.path.abspath(args.out)), "edit_log.json")
    json.dump({"edits_applied": log, "unresolved": unresolved},
              open(log_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({"status": "ok", "applied": len(log), "unresolved": len(unresolved),
                      "out": args.out}, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
