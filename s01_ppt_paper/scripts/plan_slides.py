#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从论文地图生成页结构建议（可直接编辑后交给 build_deck.py）。

用法:
    python3 plan_slides.py --map work/paper_map.json --out work/plan.json --max-slides 12
"""
import argparse
import json
import os
import re
import sys

CMP_RE = re.compile(r"\b(higher|lower|increase[sd]?|decrease[sd]?|improve[sd]?|reduce[sd]?|"
                    r"outperform\w*|significant\w*|compared with)\b", re.I)
SENT_RE = re.compile(r"(?<=[.!?。！？])\s+")


def sentences(text, n=2):
    parts = [x.strip() for x in SENT_RE.split(text) if x.strip()]
    return parts[:n]


def claim_of(text, limit=60):
    parts = sentences(text, 1)
    c = parts[0] if parts else text
    return c[:limit]


def bullets_of(text, limit=22):
    out = []
    for s in sentences(text, 3)[1:]:
        out.append(s[:limit])
    return out[:2]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--map", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--max-slides", type=int, default=12)
    args = ap.parse_args()

    with open(args.map, "r", encoding="utf-8") as f:
        m = json.load(f)
    paras = m.get("paragraphs", [])
    figs = m.get("figures", [])

    def find(sec_words, cue=None):
        for p in paras:
            if any(w.lower() in p["section"].lower() for w in sec_words):
                if cue is None or re.search(cue, p["text"], re.I):
                    return p
        return None

    slides = []
    title = paras[0]["text"][:80] if paras else ""
    title = re.sub(r"^#+\s*", "", title)

    bg = find(["Introduction", "Background"]) or find(["Abstract"]) or (paras[1] if len(paras) > 1 else None)
    meth = find(["Methods", "Methodology"]) or (paras[2] if len(paras) > 2 else None)
    lim = find(["Discussion", "Conclusion", "Limitation"],
               r"limitation|only|not (yet )?(tested|validated)|future work")
    concl = find(["Conclusion"]) or (paras[-1] if paras else None)

    slides.append({"layout": "title", "title": title, "claim": "",
                   "bullets": [],
                   "evidence": [{"type": "section", "ref": "Title", "anchor": paras[0]["anchor"] if paras else ""}],
                   "notes": "开场：一句话说清这篇论文解决什么问题。"})
    if bg:
        slides.append({"layout": "content", "title": "研究背景与问题", "claim": claim_of(bg["text"]),
                       "bullets": bullets_of(bg["text"]),
                       "evidence": [{"type": "section", "ref": bg["section"], "anchor": bg["anchor"]}],
                       "notes": "从“为什么要做”过渡到“别人做到哪”。"})
    if meth:
        bullets = bullets_of(meth["text"])
        ev = [{"type": "section", "ref": meth["section"], "anchor": meth["anchor"]}]
        for f in figs[:1]:
            bullets.append("总览图：%s" % f["ref"])
            ev.append({"type": "figure", "ref": f["ref"], "anchor": f["anchor"]})
        slides.append({"layout": "content", "title": "方法总览", "claim": claim_of(meth["text"]),
                       "bullets": bullets, "evidence": ev,
                       "notes": "讲清输入→处理→输出这条链，不要念公式。"})

    results = [p for p in paras if re.search(r"Results?", p["section"], re.I)]
    picked = [p for p in results if CMP_RE.search(p["text"]) or re.search(r"\d", p["text"])][:max(1, args.max_slides - 5)]
    for i, p in enumerate(picked, start=1):
        ev = [{"type": "paragraph", "ref": p["section"], "anchor": p["anchor"]}]
        bullets = []
        for f in figs:
            if f["page"] == p["page"] or f["anchor"] == p["anchor"]:
                bullets.append("见 %s" % f["ref"])
        slides.append({"layout": "content", "title": "结果 %d" % i,
                       "claim": claim_of(p["text"]),
                       "bullets": bullets + bullets_of(p["text"]), "evidence": ev,
                       "notes": "先说结论，再指图；被追问时给补充数据。"})

    if lim:
        slides.append({"layout": "content", "title": "局限与边界", "claim": claim_of(lim["text"]),
                       "bullets": bullets_of(lim["text"]),
                       "evidence": [{"type": "paragraph", "ref": lim["section"], "anchor": lim["anchor"]}],
                       "notes": "主动讲限制，比被问出来好。"})
    if concl:
        slides.append({"layout": "content", "title": "结论", "claim": claim_of(concl["text"]),
                       "bullets": bullets_of(concl["text"]),
                       "evidence": [{"type": "paragraph", "ref": concl["section"], "anchor": concl["anchor"]}],
                       "notes": "收束到主结论，不要引入新数据。"})

    slides = slides[:args.max_slides]
    plan = {"title": title, "max_slides": args.max_slides, "slides": slides}
    os.makedirs(os.path.dirname(os.path.abspath(args.out)) or ".", exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(plan, f, ensure_ascii=False, indent=1)
    print(json.dumps({"status": "ok", "slides": len(slides)}, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
