#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""按页结构生成 .pptx（优先 python-pptx；缺失时用内置纯标准库回退）。

用法:
    python3 build_deck.py --plan work/plan.json --out /app/output/deck.pptx [--template tpl.pptx]
"""
import argparse
import json
import os
import sys

try:
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
    from pptx.util import Inches, Pt
    HAVE_PPTX = True
except Exception:
    HAVE_PPTX = False

RED = None
GOLD = None
DARK = None
WHITE = None
CREAM = None
W, H = 13.333, 7.5
FONT = "微软雅黑"


def load_pptx_consts():
    global RED, GOLD, DARK, WHITE, CREAM
    RED = RGBColor(0x8C, 0x1C, 0x13)
    GOLD = RGBColor(0xC8, 0xA4, 0x5C)
    DARK = RGBColor(0x2B, 0x2B, 0x2B)
    WHITE = RGBColor(0xFF, 0xFF, 0xFF)
    CREAM = RGBColor(0xF2, 0xD9, 0xB8)


def build_with_pptx(plan, out_path, template=None):
    load_pptx_consts()
    prs = Presentation(template) if template and os.path.exists(template) else Presentation()
    prs.slide_width, prs.slide_height = Inches(W), Inches(H)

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
        return tb

    total = len(plan.get("slides", []))
    for i, s in enumerate(plan.get("slides", []), start=1):
        slide = prs.slides.add_slide(prs.slide_layouts[min(6, len(prs.slide_layouts) - 1)])
        layout = s.get("layout", "content")
        if layout == "title":
            add_text(slide, 1.0, 2.2, 11.3, 1.4, [(s.get("title", "")[:60], 34, True, RED)])
            sub = s.get("claim") or s.get("subtitle") or ""
            if sub:
                add_text(slide, 1.0, 3.6, 11.3, 0.8, [(sub[:90], 16, False, DARK)])
            ev = s.get("evidence") or []
            if ev:
                add_text(slide, 1.0, 5.6, 11.3, 0.5,
                         [("来源：%s" % "；".join(e.get("ref", "") for e in ev), 11, False, RGBColor(0x6B, 0x6B, 0x6B))])
        else:
            add_text(slide, 0.8, 0.45, 11.7, 0.9, [(s.get("title", "")[:60], 24, True, RED)])
            claim = s.get("claim", "")
            y = 1.5
            if claim:
                add_text(slide, 0.8, y, 11.7, 0.7, [(claim[:80], 16, True, DARK)])
                y += 0.85
            bullets = s.get("bullets") or []
            if bullets:
                lines = []
                for b in bullets[:5]:
                    lines.append(("▪ " + b[:60], 16, False, DARK))
                add_text(slide, 0.85, y, 11.5, 3.6, lines, gap=10, spacing=1.3)
            ev = s.get("evidence") or []
            if ev:
                add_text(slide, 0.8, 6.55, 11.7, 0.4,
                         [("证据：%s" % "；".join(e.get("ref", "") for e in ev), 10.5, False, RGBColor(0x6B, 0x6B, 0x6B))])
            add_text(slide, 11.9, 6.95, 1.0, 0.3, [("%02d / %02d" % (i, total), 10, False, RGBColor(0x6B, 0x6B, 0x6B))],
                     align=PP_ALIGN.RIGHT)
        notes = s.get("notes", "")
        if notes:
            slide.notes_slide.notes_text_frame.text = notes
    os.makedirs(os.path.dirname(os.path.abspath(out_path)) or ".", exist_ok=True)
    prs.save(out_path)


def build_fallback(plan, out_path):
    """纯标准库最小 pptx 生成器（无 python-pptx 时使用）。"""
    import zipfile

    def esc(t):
        return (t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                .replace('"', "&quot;"))

    def textbox(sid, name, x, y, w, h, lines, size=18, color="2B2B2B", bold=False):
        paras = []
        for line in lines:
            paras.append(
                '<a:p><a:r><a:rPr lang="zh-CN" sz="%d" b="%d"><a:solidFill><a:srgbClr val="%s"/></a:solidFill>'
                '<a:latin typeface="微软雅黑"/><a:ea typeface="微软雅黑"/></a:rPr>'
                '<a:t>%s</a:t></a:r></a:p>' % (size * 100, 1 if bold else 0, color, esc(line)))
        return ('<p:sp><p:nvSpPr><p:cNvPr id="%d" name="%s"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr>'
                '<p:spPr><a:xfrm><a:off x="%d" y="%d"/><a:ext cx="%d" cy="%d"/></a:xfrm>'
                '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/></p:spPr>'
                '<p:txBody><a:bodyPr wrap="square"/><a:lstStyle/>%s</p:txBody></p:sp>' % (
                    sid, name, int(x * 914400), int(y * 914400), int(w * 914400), int(h * 914400),
                    "".join(paras)))

    slide_xml = []
    for i, s in enumerate(plan.get("slides", []), start=1):
        parts = [textbox(2, "Title", 0.8, 0.4, 11.7, 0.9, [s.get("title", "")[:60]], 26, "8C1C13", True)]
        if s.get("layout") != "title":
            y = 1.5
            if s.get("claim"):
                parts.append(textbox(3, "Claim", 0.8, y, 11.7, 0.7, [s["claim"][:80]], 16, "2B2B2B", True))
                y += 0.85
            for j, b in enumerate((s.get("bullets") or [])[:5]):
                parts.append(textbox(4 + j, "Bullet%d" % j, 0.9, y, 11.5, 0.5, ["▪ " + b[:60]], 16))
                y += 0.62
            ev = s.get("evidence") or []
            if ev:
                parts.append(textbox(20, "Evidence", 0.8, 6.5, 11.7, 0.4,
                                     ["证据：" + "；".join(e.get("ref", "") for e in ev)], 10, "6B6B6B"))
        slide_xml.append(
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<p:sld xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
            'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">'
            '<p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
            '<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
            '%s</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>' % "".join(parts))

    n = len(slide_xml)
    ct = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
          '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">',
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>',
          '<Default Extension="xml" ContentType="application/xml"/>',
          '<Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>',
          '<Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideMaster+xml"/>',
          '<Override PartName="/ppt/slideLayouts/slideLayout1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideLayout+xml"/>',
          '<Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>']
    for i in range(1, n + 1):
        ct.append('<Override PartName="/ppt/slides/slide%d.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>' % i)
    ct.append("</Types>")

    rels = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">',
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="ppt/presentation.xml"/>',
            "</Relationships>"]

    pres_rels = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
                 '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">',
                 '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="slideMasters/slideMaster1.xml"/>']
    ids = []
    for i in range(1, n + 1):
        rid = "rId%d" % (i + 1)
        pres_rels.append('<Relationship Id="%s" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide%d.xml"/>' % (rid, i))
        ids.append('<p:sldId id="%d" r:id="%s"/>' % (255 + i, rid))
    pres_rels.append("</Relationships>")

    pres = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<p:presentation xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
            'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">'
            '<p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst>'
            '<p:sldIdLst>%s</p:sldIdLst>'
            '<p:sldSz cx="12192000" cy="6858000"/><p:notesSz cx="6858000" cy="9144000"/></p:presentation>' % "".join(ids))

    master = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
              '<p:sldMaster xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
              'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
              'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">'
              '<p:cSld><p:bg><p:bgRef idx="1001"><a:schemeClr val="bg1"/></p:bgRef></p:bg>'
              '<p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
              '<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
              '</p:spTree></p:cSld>'
              '<p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" '
              'accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/>'
              '<p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst></p:sldMaster>')

    master_rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                   '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>'
                   '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme" Target="../theme/theme1.xml"/>'
                   '</Relationships>')

    layout = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
              '<p:sldLayout xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
              'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
              'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" type="blank">'
              '<p:cSld name="Blank"><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
              '<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
              '</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sldLayout>')

    layout_rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                   '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="../slideMasters/slideMaster1.xml"/>'
                   '</Relationships>')

    theme = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
             '<a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="Office Theme">'
             '<a:themeElements><a:clrScheme name="Office">'
             '<a:dk1><a:srgbClr val="000000"/></a:dk1><a:lt1><a:srgbClr val="FFFFFF"/></a:lt1>'
             '<a:dk2><a:srgbClr val="44546A"/></a:dk2><a:lt2><a:srgbClr val="E7E6E6"/></a:lt2>'
             '<a:accent1><a:srgbClr val="8C1C13"/></a:accent1><a:accent2><a:srgbClr val="C8A45C"/></a:accent2>'
             '<a:accent3><a:srgbClr val="A5A5A5"/></a:accent3><a:accent4><a:srgbClr val="FFC000"/></a:accent4>'
             '<a:accent5><a:srgbClr val="5B9BD5"/></a:accent5><a:accent6><a:srgbClr val="70AD47"/></a:accent6>'
             '<a:hlink><a:srgbClr val="0563C1"/></a:hlink><a:folHlink><a:srgbClr val="954F72"/></a:folHlink>'
             '</a:clrScheme><a:fontScheme name="Office"><a:majorFont><a:latin typeface="微软雅黑"/>'
             '<a:ea typeface="微软雅黑"/></a:majorFont><a:minorFont><a:latin typeface="微软雅黑"/>'
             '<a:ea typeface="微软雅黑"/></a:minorFont></a:fontScheme><a:fmtScheme name="Office">'
             '<a:fillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:fillStyleLst>'
             '<a:lnStyleLst><a:ln w="6350"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln><a:ln w="12700"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln><a:ln w="19050"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln></a:lnStyleLst>'
             '<a:effectStyleLst><a:effectStyle><a:effectLst/></a:effectStyle><a:effectStyle><a:effectLst/></a:effectStyle><a:effectStyle><a:effectLst/></a:effectStyle></a:effectStyleLst>'
             '<a:bgFillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:bgFillStyleLst>'
             '</a:fmtScheme></a:themeElements></a:theme>')

    slide_rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                  '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                  '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>'
                  '</Relationships>')

    os.makedirs(os.path.dirname(os.path.abspath(out_path)) or ".", exist_ok=True)
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", "".join(ct))
        z.writestr("_rels/.rels", "".join(rels))
        z.writestr("ppt/presentation.xml", pres)
        z.writestr("ppt/_rels/presentation.xml.rels", "".join(pres_rels))
        z.writestr("ppt/slideMasters/slideMaster1.xml", master)
        z.writestr("ppt/slideMasters/_rels/slideMaster1.xml.rels", master_rels)
        z.writestr("ppt/slideLayouts/slideLayout1.xml", layout)
        z.writestr("ppt/slideLayouts/_rels/slideLayout1.xml.rels", layout_rels)
        z.writestr("ppt/theme/theme1.xml", theme)
        for i, xml in enumerate(slide_xml, start=1):
            z.writestr("ppt/slides/slide%d.xml" % i, xml)
            z.writestr("ppt/slides/_rels/slide%d.xml.rels" % i, slide_rels)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--template", default=None)
    args = ap.parse_args()

    with open(args.plan, "r", encoding="utf-8-sig") as f:
        plan = json.load(f)

    if HAVE_PPTX:
        build_with_pptx(plan, args.out, args.template)
        engine = "python-pptx"
    else:
        build_fallback(plan, args.out)
        engine = "stdlib-fallback"
    print(json.dumps({"status": "ok", "engine": engine, "slides": len(plan.get("slides", [])),
                      "out": args.out}, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
