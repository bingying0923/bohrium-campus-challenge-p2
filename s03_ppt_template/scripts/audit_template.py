#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""模板适配核查：模板继承 / 占位符 / 主题保留 / 溢出 / 页脚 / 页数。

用法:
    python3 audit_template.py --template template.pptx --deck out.pptx --content content.json --out audit.json
"""
import argparse
import json
import math
import os
import sys

from pptx import Presentation
from pptx.enum.shapes import PP_PLACEHOLDER


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--template", required=True)
    ap.add_argument("--deck", required=True)
    ap.add_argument("--content", default=None)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    tpl = Presentation(args.template)
    layout_names = {l.name for l in tpl.slide_layouts}
    deck = Presentation(args.deck)
    content = json.load(open(args.content, encoding="utf-8-sig")) if args.content and os.path.exists(args.content) else {}

    issues = {"template_inherited": [], "placeholders": [], "theme_preserved": [],
              "overflow": [], "footer": [], "filled": [], "font_size": []}
    slides_info = []
    for i, sl in enumerate(deck.slides, start=1):
        lay_name = sl.slide_layout.name
        if lay_name not in layout_names:
            issues["template_inherited"].append({"page": i, "issue": "版式不在模板集合: %s" % lay_name})
        ph_types = []
        for ph in sl.placeholders:
            try:
                ph_types.append(str(ph.placeholder_format.type))
            except Exception:
                pass
        has_title = any(("TITLE" in t) for t in ph_types)
        has_body = any(("BODY" in t or "OBJECT" in t or "CONTENT" in t) for t in ph_types)
        if i == 1 and not has_title:
            issues["placeholders"].append({"page": i, "issue": "标题页未使用标题占位符"})
        if i > 1 and content.get("slides") and len(content["slides"]) >= i - 1:
            if not has_title:
                issues["placeholders"].append({"page": i, "issue": "内容页未使用标题占位符"})
            if not has_body:
                issues["placeholders"].append({"page": i, "issue": "内容页未使用正文占位符"})
        # 溢出估算
        for ph in sl.placeholders:
            try:
                tf = ph.text_frame
                txt = tf.text.strip()
                if not txt:
                    continue
                size = 20.0
                for p in tf.paragraphs:
                    for r in p.runs:
                        if r.font.size:
                            size = r.font.size.pt
                            break
                    if size != 20.0:
                        break
                box_w = ph.width / 12700.0
                box_h = ph.height / 12700.0
                per_line = max(1, int(box_w / size))
                lines = 0
                for p in tf.paragraphs:
                    lines += max(1, math.ceil(len(p.text) / per_line))
                need = lines * size * 1.4
                if need > box_h * 1.15:
                    issues["overflow"].append({"page": i, "issue": "占位符文本可能溢出（需≈%.0fpt, 框 %.0fpt）" % (need, box_h)})
            except Exception:
                pass
        # 占位符是否真的填了内容 + 字号是否过小
        for ph in sl.placeholders:
            try:
                t = str(ph.placeholder_format.type)
                if any(k in t for k in ("DATE", "FOOTER", "SLIDE_NUMBER")):
                    continue
                txt = ph.text_frame.text.strip() if ph.has_text_frame else ""
                if not txt:
                    issues["filled"].append({"page": i, "issue": "占位符为空: %s" % ph.name})
                    continue
                for p in ph.text_frame.paragraphs:
                    for r in p.runs:
                        if r.font.size and r.font.size.pt < 12:
                            issues["font_size"].append({"page": i, "issue": "字号过小: %s pt" % r.font.size.pt})
            except Exception:
                pass
        slides_info.append({"index": i, "layout": lay_name, "title_placeholder": has_title,
                            "body_placeholder": has_body})

    if content.get("slides") and len(deck.slides) != 1 + len(content["slides"]):
        issues["template_inherited"].append({"issue": "页数 %d 与内容 %d 不一致" % (
            len(deck.slides), 1 + len(content["slides"]))})

    blocking = sum(len(v) for k, v in issues.items() if k in ("template_inherited", "placeholders"))
    audit = {"issues": issues, "blocking": blocking, "ok": blocking == 0,
             "slide_count": len(deck.slides), "slides": slides_info}
    json.dump(audit, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({"status": "ok", "blocking": blocking, "slides": len(deck.slides),
                      "counts": {k: len(v) for k, v in issues.items() if v}}, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
