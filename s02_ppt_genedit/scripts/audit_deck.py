#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""核查：可打开 / 有标题 / 无空页 / 要点长度 / 备注 / 编辑落地。

用法:
    python3 audit_deck.py --deck out.pptx --outline outline.json --edits edits.json --out audit.json
"""
import argparse
import json
import os
import sys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--deck", required=True)
    ap.add_argument("--outline", default=None)
    ap.add_argument("--edits", default=None)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    issues = {"open": [], "titles": [], "empty": [], "length": [], "notes": [], "edits": []}
    slides_info = []
    try:
        from pptx import Presentation
        prs = Presentation(args.deck)
    except Exception as e:
        issues["open"].append({"issue": "无法打开: %s" % str(e)[:120]})
        json.dump({"issues": issues, "blocking": 1, "ok": False},
                  open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(json.dumps({"status": "ok", "blocking": 1}, ensure_ascii=False))
        return 0

    for i, sl in enumerate(prs.slides, start=1):
        texts, has_title, has_notes = [], False, False
        try:
            notes = sl.notes_slide.notes_text_frame.text.strip() if sl.has_notes_slide else ""
            has_notes = bool(notes)
        except Exception:
            pass
        bullet_count = 0
        for sh in sl.shapes:
            if sh.has_text_frame:
                t = sh.text_frame.text.strip()
                if t:
                    texts.append(t)
                    if len(t) <= 40 and (i == 1 or not has_title):
                        has_title = True
                for para in sh.text_frame.paragraphs:
                    if para.text.strip().startswith("▪"):
                        bullet_count += 1
                        if len(para.text.strip()) > 60:
                            issues["length"].append({"page": i, "issue": "要点过长: %s" % para.text[:20]})
        if not texts:
            issues["empty"].append({"page": i, "issue": "该页没有文字内容"})
        if not has_title:
            issues["titles"].append({"page": i, "issue": "该页没有标题"})
        if not has_notes:
            issues["notes"].append({"page": i, "issue": "缺少演讲者备注"})
        slides_info.append({"index": i, "title": texts[0][:40] if texts else "",
                            "bullet_count": bullet_count, "has_notes": has_notes})

    if args.edits and os.path.exists(args.edits):
        edits = json.load(open(args.edits, encoding="utf-8-sig")).get("edits", [])
        all_text = " ".join(sh.text_frame.text for sl in prs.slides for sh in sl.shapes if sh.has_text_frame)
        for e in edits:
            if e.get("op") == "replace_text" and e.get("new") and e["new"] not in all_text:
                issues["edits"].append({"issue": "替换后的文本未在 PPT 中出现: %s" % e["new"][:30]})

    blocking = sum(len(issues[k]) for k in ("open", "empty", "edits"))
    audit = {"issues": issues, "blocking": blocking, "ok": blocking == 0,
             "slide_count": len(prs.slides), "slides": slides_info}
    json.dump(audit, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({"status": "ok", "blocking": blocking, "slides": len(prs.slides),
                      "counts": {k: len(v) for k, v in issues.items() if v}}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
