#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把论文文本/PDF 转成"论文地图"：章节、段落锚点、图表题注、数值单位。

用法:
    python3 paper_map.py --input paper.pdf --out work/paper_map.json
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys

PAGE_RE = re.compile(r"^\[page\s*(\d+)\]$", re.I)
HEAD_RE = re.compile(
    r"^(?:\d+(?:\.\d+)*\.?\s+)?(abstract|introduction|background|related work|methods?|"
    r"materials and methods|methodology|results?|discussion|conclusions?|limitations?|"
    r"acknowledge?ments?|references)\b", re.I)
CAPTION_RE = re.compile(r"^(figure|fig\.?|table|scheme)\s*(\d+)", re.I)
NUM_RE = re.compile(r"\d+(?:[.,]\d+)?")
UNIT_RE = re.compile(r"(?:%|‰|mg|g|kg|µg|ng|mL|L|µL|mm|cm|km|nm|min|h|°C|K|Pa|kPa|MPa|Hz|MHz|V|mV|A|W|kJ|mol|mM|µM|nM|rpm|Da|kDa|ppm|ppb)\b")


def read_pdf(path):
    exe = shutil.which("pdftotext")
    if exe:
        tmp = path + ".txt"
        try:
            r = subprocess.run([exe, "-layout", path, tmp], capture_output=True, timeout=120)
            if r.returncode == 0 and os.path.exists(tmp) and os.path.getsize(tmp) > 200:
                return open(tmp, "r", encoding="utf-8", errors="ignore").read()
        except Exception:
            pass
    for mod in ("pypdf", "PyPDF2"):
        try:
            m = __import__(mod, fromlist=["PdfReader"])
        except Exception:
            continue
        try:
            reader = m.PdfReader(path)
            return "\n".join("[page %d]\n%s" % (i, (p.extract_text() or ""))
                             for i, p in enumerate(reader.pages, 1))
        except Exception:
            continue
    try:
        from pdfminer.high_level import extract_text
        text = extract_text(path)
        return "\n".join("[page %d]\n%s" % (i + 1, p) for i, p in enumerate(text.split("\f")) if p.strip())
    except Exception:
        pass
    return None


def read_text(path):
    for enc in ("utf-8-sig", "utf-8", "gb18030"):
        try:
            return open(path, "r", encoding=enc).read().replace("\r\n", "\n")
        except (UnicodeDecodeError, LookupError):
            continue
    return open(path, "r", encoding="utf-8", errors="ignore").read()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    if not os.path.exists(args.input):
        print(json.dumps({"status": "failed", "reason": "输入文件不存在"}, ensure_ascii=False))
        return 2

    if args.input.lower().endswith(".pdf"):
        raw = read_pdf(args.input)
        if not raw or len(raw.strip()) < 100:
            print(json.dumps({"status": "failed",
                              "reason": "PDF 未抽出有效文本（可能为扫描件，需 OCR）"}, ensure_ascii=False))
            return 3
    else:
        raw = read_text(args.input)

    pages = []
    cur, no = [], 1
    for ln in raw.split("\n"):
        m = PAGE_RE.match(ln.strip())
        if m:
            if cur:
                pages.append((no, "\n".join(cur)))
            cur, no = [], int(m.group(1))
        else:
            cur.append(ln)
    if cur:
        pages.append((no, "\n".join(cur)))

    paragraphs, section, idx = [], "Front Matter", 0
    for page_no, ptxt in pages:
        buf = []
        for ln in ptxt.split("\n"):
            s = re.sub(r"^#+\s*", "", ln.strip())
            if not s:
                if buf:
                    text = " ".join(buf)
                    buf = []
                    if len(text) >= 12:
                        idx += 1
                        paragraphs.append({"anchor": "p%03d" % idx, "page": page_no,
                                           "section": section, "text": text})
                continue
            hm = HEAD_RE.match(s)
            if hm and len(s) < 80:
                section = hm.group(1).title()
                continue
            buf.append(s)
        if buf:
            text = " ".join(buf)
            if len(text) >= 12:
                idx += 1
                paragraphs.append({"anchor": "p%03d" % idx, "page": page_no,
                                   "section": section, "text": text})

    figures, tables = [], []
    for p in paragraphs:
        m = CAPTION_RE.match(p["text"])
        if m:
            kind = "figure" if m.group(1).lower().startswith("fig") else "table"
            item = {"ref": ("Figure %s" % m.group(2)) if kind == "figure" else ("Table %s" % m.group(2)),
                    "caption": p["text"][:300], "anchor": p["anchor"], "page": p["page"]}
            (figures if kind == "figure" else tables).append(item)

    numbers = []
    for p in paragraphs:
        for m in NUM_RE.finditer(p["text"]):
            tail = p["text"][m.end():m.end() + 8]
            um = UNIT_RE.match(tail.strip())
            numbers.append({"value": m.group(0), "unit": um.group(0) if um else "",
                            "anchor": p["anchor"], "page": p["page"]})

    out = {"engine": "pdf" if args.input.lower().endswith(".pdf") else "text",
           "pages": len(pages), "sections": sorted({p["section"] for p in paragraphs}),
           "paragraphs": paragraphs, "figures": figures, "tables": tables,
           "numbers": numbers[:400]}
    os.makedirs(os.path.dirname(os.path.abspath(args.out)) or ".", exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(json.dumps({"status": "ok", "paragraphs": len(paragraphs),
                      "figures": len(figures), "tables": len(tables),
                      "numbers": len(numbers), "sections": out["sections"]}, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
