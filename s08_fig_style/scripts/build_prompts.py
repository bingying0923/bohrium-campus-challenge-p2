#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成每张图的生图提示词（共用样式前缀 + 本图内容段）。

用法:
    python3 build_prompts.py --spec work/style_spec.json --map work/asset_map.json \
        --case work/case_norm.json --out-dir work/prompts
"""
import argparse
import json
import os
import sys


def style_block(spec, lang="zh"):
    p = spec.get("palette", {})
    f = spec.get("fonts", {})
    ln = spec.get("lines", {})
    ic = spec.get("icons", {})
    pl = spec.get("panel_labels", {})
    cv = spec.get("canvas", {})
    if lang == "en":
        return ("STYLE (identical for every figure in the series):\n"
                "- palette: primary %s, secondary %s, accent %s, warm %s, neutral %s, background %s, text %s\n"
                "- fonts: %s, title %spt, labels %spt, ticks %spt, panel %spt\n"
                "- lines: axis %s, series %s, grid %s (%s)\n"
                "- icons: %s style, stroke %s, %s corners, monochrome=%s\n"
                "- panel labels: %s at %s, %spt\n"
                "- canvas: %sx%s mm, %s dpi, %s background\n"
                "- forbidden: %s\n"
                % (p.get("primary"), p.get("secondary"), p.get("accent"), p.get("warm"),
                   p.get("neutral"), p.get("background"), p.get("text"),
                   f.get("family"), f.get("title_pt"), f.get("label_pt"), f.get("tick_pt"), f.get("panel_pt"),
                   ln.get("axis_width"), ln.get("series_width"), ln.get("grid"), ln.get("grid_color"),
                   ic.get("style"), ic.get("stroke"), ic.get("corner"), ic.get("monochrome"),
                   pl.get("style"), pl.get("position"), pl.get("size_pt"),
                   cv.get("width_mm"), cv.get("height_mm"), cv.get("dpi"), cv.get("background"),
                   ", ".join(spec.get("forbidden", []))))
    return ("样式约束（整套图共用，逐张保持一致）：\n"
            "- 配色：主色 %s，辅色 %s，强调 %s，暖色 %s，中性 %s，背景 %s，文字 %s\n"
            "- 字体：%s；标题 %spt，标签 %spt，刻度 %spt，面板 %spt\n"
            "- 线：坐标轴 %s，数据线 %s，网格 %s（%s）\n"
            "- 图标：%s 风格，描边 %s，%s 转角，单色=%s\n"
            "- 面板标签：%s，位置 %s，%spt\n"
            "- 画布：%s×%s mm，%s dpi，背景 %s\n"
            "- 禁止：%s\n"
            % (p.get("primary"), p.get("secondary"), p.get("accent"), p.get("warm"),
               p.get("neutral"), p.get("background"), p.get("text"),
               f.get("family"), f.get("title_pt"), f.get("label_pt"), f.get("tick_pt"), f.get("panel_pt"),
               ln.get("axis_width"), ln.get("series_width"), ln.get("grid"), ln.get("grid_color"),
               ic.get("style"), ic.get("stroke"), ic.get("corner"), ic.get("monochrome"),
               pl.get("style"), pl.get("position"), pl.get("size_pt"),
               cv.get("width_mm"), cv.get("height_mm"), cv.get("dpi"), cv.get("background"),
               "、".join(spec.get("forbidden", []))))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True)
    ap.add_argument("--map", required=True)
    ap.add_argument("--case", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--lang", default="zh", choices=["zh", "en", "both"])
    args = ap.parse_args()

    spec = json.load(open(args.spec, encoding="utf-8-sig"))
    amap = json.load(open(args.map, encoding="utf-8-sig"))
    case = json.load(open(args.case, encoding="utf-8-sig"))
    objs = {o["id"]: o for o in amap.get("objects", [])}

    os.makedirs(args.out_dir, exist_ok=True)
    written = 0
    for f in amap.get("figures", []):
        used = [objs[i] for i in f.get("objects", []) if i in objs]
        if args.lang == "en":
            head = ("You are a scientific figure assistant. Redraw this series figure strictly "
                    "following the style below; the reference figure is the style source.\n")
        else:
            head = ("你是一名科研绘图助手，请严格按下列样式重绘这张系列图。"
                    "参考图作为样式依据（配色、字体、线宽、图标、面板标签）。\n")
        body = ["", "【本图内容 / this figure】", "图名: %s" % f.get("name", ""),
                "内容: %s" % f.get("content", ""), "", "使用对象（编号—名称—素材，数量固定）:"]
        for o in used:
            body.append("- %s | %s | %s | 数量 %s" % (o.get("id"), o.get("name"), o.get("asset"), o.get("count")))
        if f.get("keep_elements"):
            body.append("必须保留的科学要素: " + "；".join(f.get("keep_elements", [])))
        body += ["", "输出要求: 只重绘本图，不新增/删除对象；不改变对象之间的指示关系；"
                     "不换配色；不添加 3D、渐变、阴影、水印；面板标签沿用样式规范。",
                 "若案例要求替换/新增对象，只改本图对象清单，其余沿用 style_spec 与 asset_map。"]
        txt = head + style_block(spec, "en" if args.lang == "en" else "zh") + "\n".join(body)
        path = os.path.join(args.out_dir, "%s.txt" % f.get("name", "fig"))
        open(path, "w", encoding="utf-8").write(txt)
        written += 1

    json.dump({"prompts": written, "out_dir": args.out_dir},
              open(os.path.join(args.out_dir, "prompt_index.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(json.dumps({"status": "ok", "prompts": written}, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
