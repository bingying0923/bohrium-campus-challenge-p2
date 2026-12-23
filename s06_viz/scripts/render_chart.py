#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""纯标准库 SVG 出图（bar/line/scatter/histogram）。

用法:
    python3 render_chart.py --input data.csv --spec work/spec.json --out out/chart.svg
"""
import argparse
import json
import math
import os
import sys

import pandas as pd

PALETTE = ["#4C72B0", "#DD8452", "#55A868", "#C44E52", "#8172B3", "#937860", "#DA8BC3"]
W, H = 800, 500
ML, MR, MT, MB = 75, 30, 55, 70


def esc(t):
    return (str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def nice_ticks(lo, hi, n=5):
    if hi <= lo:
        hi = lo + 1
    span = hi - lo
    step = 10 ** math.floor(math.log10(span / n))
    for m in (1, 2, 2.5, 5, 10):
        if span / (step * m) <= n:
            step *= m
            break
    start = math.floor(lo / step) * step
    ticks, v = [], start
    while v <= hi + step * 0.5:
        ticks.append(round(v, 10))
        v += step
    return ticks


def read_table(path):
    if path.lower().endswith((".xlsx", ".xls")):
        return pd.read_excel(path)
    for enc in ("utf-8-sig", "utf-8", "gb18030"):
        try:
            return pd.read_csv(path, encoding=enc)
        except Exception:
            continue
    return pd.read_csv(path, encoding="utf-8", errors="ignore")


class Canvas:
    def __init__(self, title, xlabel, ylabel):
        self.els = []
        self.title, self.xlabel, self.ylabel = title, xlabel, ylabel
        self.legend = []
        self.pw, self.ph = W - ML - MR, H - MT - MB

    def add(self, s):
        self.els.append(s)

    def rect(self, x, y, w, h, fill, extra=""):
        self.add('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s" %s/>' % (x, y, w, h, fill, extra))

    def line(self, x1, y1, x2, y2, stroke="#333", width=1, dash=""):
        self.add('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="%s"%s/>'
                 % (x1, y1, x2, y2, stroke, width, (' stroke-dasharray="%s"' % dash) if dash else ""))

    def text(self, x, y, t, size=12, anchor="middle", fill="#222", rotate=None):
        tr = ' transform="rotate(%d %.1f %.1f)"' % (rotate, x, y) if rotate else ""
        self.add('<text x="%.1f" y="%.1f" font-family="Helvetica, Arial, sans-serif" font-size="%d" '
                 'text-anchor="%s" fill="%s"%s>%s</text>' % (x, y, size, anchor, fill, tr, esc(t)))

    def axes(self, xticks, yticks, xmap, ymap, xlabel_ticks=None, xpos=None):
        self.rect(ML, MT, self.pw, self.ph, "#ffffff")
        for v in yticks:
            y = ymap(v)
            self.line(ML, y, ML + self.pw, y, "#e3e3e3", 1)
            self.text(ML - 8, y + 4, ("%g" % v), 10, "end")
        for i, v in enumerate(xticks):
            x = xpos[i] if xpos is not None else xmap(i)
            self.line(x, MT + self.ph, x, MT + self.ph + 4, "#333", 1)
            lab = xlabel_ticks[i] if xlabel_ticks is not None else ("%g" % v)
            self.text(x, MT + self.ph + 18, str(lab)[:14], 10)
        self.line(ML, MT, ML, MT + self.ph, "#333", 1)
        self.line(ML, MT + self.ph, ML + self.pw, MT + self.ph, "#333", 1)

    def labels(self):
        self.text(W / 2, 26, self.title, 14, "middle", "#111")
        self.text(W / 2, H - 18, self.xlabel, 12)
        self.text(18, MT + self.ph / 2, self.ylabel, 12, rotate=-90)
        if self.legend:
            ly = MT + 6
            for i, name in enumerate(self.legend[:6]):
                self.rect(ML + self.pw - 130, ly + i * 18, 12, 10, PALETTE[i % len(PALETTE)])
                self.text(ML + self.pw - 114, ly + i * 18 + 9, str(name)[:16], 10, "start")

    def svg(self):
        self.labels()
        return ('<?xml version="1.0" encoding="UTF-8"?>\n'
                '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">\n'
                '<rect width="%d" height="%d" fill="#ffffff"/>\n%s\n</svg>\n'
                % (W, H, W, H, W, H, "\n".join(self.els)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--spec", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    df = read_table(args.input)
    spec = json.load(open(args.spec, encoding="utf-8-sig"))
    chart = spec.get("chart", "bar")
    x, y, group = spec.get("x"), spec.get("y"), spec.get("group")
    if chart == "auto":
        x_num = x in df.columns and pd.api.types.is_numeric_dtype(df[x])
        y_num = y in df.columns and pd.api.types.is_numeric_dtype(df[y])
        q = (spec.get("question") or "").lower()
        if any(k in q for k in ("趋势", "trend", "时间", "time")):
            chart = "line"
        elif any(k in q for k in ("相关", "correlat", "关系")):
            chart = "scatter"
        elif any(k in q for k in ("分布", "distribut", "hist")):
            chart = "histogram"
        elif x and not x_num and y_num:
            chart = "bar"
        elif x_num and y_num:
            chart = "scatter"
        else:
            chart = "histogram"
    title = spec.get("title") or ""
    xlabel = spec.get("xlabel") or (x or "")
    ylabel = spec.get("ylabel") or ((y or "") + ((" (" + spec["unit"] + ")") if spec.get("unit") else ""))
    if y and not spec.get("ylabel") and not spec.get("unit"):
        ylabel = y + " (unit n/a)"

    cv = Canvas(title, xlabel, ylabel)
    pw, ph = cv.pw, cv.ph

    if chart == "bar":
        vals = df[[x, y]].dropna()
        agg = vals.groupby(x)[y].mean().sort_values(ascending=False)
        if len(agg) > 15:
            head = agg.head(14)
            agg = pd.concat([head, pd.Series({others_label: agg.iloc[14:].sum()})])
        cats = [str(k) for k in agg.index]
        ys = [float(v) for v in agg.values]
        lo, hi = min(0.0, min(ys)), max(ys) * 1.15 if ys else 1
        yticks = nice_ticks(lo, hi)
        ylo, yhi = yticks[0], yticks[-1]
        cv.axes([0] * len(cats), yticks, lambda i: ML + pw * (i + 0.5) / len(cats),
                lambda v: MT + ph * (1 - (v - ylo) / (yhi - ylo)), cats)
        bw = pw / len(cats) * 0.6
        for i, v in enumerate(ys):
            cx = ML + pw * (i + 0.5) / len(cats)
            yv = MT + ph * (1 - (v - ylo) / (yhi - ylo))
            y0 = MT + ph * (1 - (0 - ylo) / (yhi - ylo))
            cv.rect(cx - bw / 2, min(yv, y0), bw, abs(y0 - yv), PALETTE[0])
        cv.legend = []

    elif chart == "histogram":
        s = df[y].dropna().astype(float)
        n = max(5, min(20, int(math.ceil(math.log2(len(s) + 1) + 1))))
        cnt, edges = pd.cut(s, bins=n, retbins=True)
        counts = pd.Series(cnt).value_counts().sort_index()
        yticks = nice_ticks(0, max(counts.values) if len(counts) else 1)
        ylo, yhi = yticks[0], yticks[-1]
        xlabs = ["%.2g" % edges[i] for i in range(len(edges) - 1)]
        cv.axes([0] * len(counts), yticks, lambda i: ML + pw * (i + 0.5) / len(counts),
                lambda v: MT + ph * (1 - (v - ylo) / (yhi - ylo)), xlabs)
        bw = pw / max(1, len(counts)) * 0.9
        for i, v in enumerate(counts.values):
            cx = ML + pw * (i + 0.5) / len(counts)
            cv.rect(cx - bw / 2, MT + ph * (1 - (v - ylo) / (yhi - ylo)), bw,
                    ph * v / (yhi - ylo), PALETTE[0])

    elif chart == "box":
        d = df[[x, y]].dropna()
        d[y] = pd.to_numeric(d[y], errors="coerce")
        d = d.dropna()
        groups = [str(k) for k in d[x].unique()][:15]
        stats = []
        for g in groups:
            a = d.loc[d[x].astype(str) == g, y].to_numpy(dtype=float)
            if len(a) == 0:
                continue
            q1, med, q3 = pd.Series(a).quantile([0.25, 0.5, 0.75]).tolist()
            iqr = q3 - q1
            lo = a[a >= q1 - 1.5 * iqr].min() if iqr > 0 else a.min()
            hi = a[a <= q3 + 1.5 * iqr].max() if iqr > 0 else a.max()
            stats.append((g, q1, med, q3, float(lo), float(hi)))
        groups = [t[0] for t in stats]
        lo_v = min(t[4] for t in stats) if stats else 0
        hi_v = max(t[5] for t in stats) if stats else 1
        yticks = nice_ticks(lo_v, hi_v)
        ylo, yhi = yticks[0], yticks[-1]
        cv.axes([0] * len(stats), yticks, lambda i: ML + pw * (i + 0.5) / max(1, len(stats)),
                lambda v: MT + ph * (1 - (v - ylo) / (yhi - ylo)), groups)
        bw = pw / max(1, len(stats)) * 0.5
        line = PALETTE[0]
        for i, (g, q1, med, q3, mn, mx) in enumerate(stats):
            cx = ML + pw * (i + 0.5) / max(1, len(stats))
            yq1 = MT + ph * (1 - (q1 - ylo) / (yhi - ylo))
            yq3 = MT + ph * (1 - (q3 - ylo) / (yhi - ylo))
            ymed = MT + ph * (1 - (med - ylo) / (yhi - ylo))
            ymn = MT + ph * (1 - (mn - ylo) / (yhi - ylo))
            ymx = MT + ph * (1 - (mx - ylo) / (yhi - ylo))
            cv.add('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1"/>' % (cx, ymn, cx, yq1, line))
            cv.add('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1"/>' % (cx, yq3, cx, ymx, line))
            cv.add('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="none" stroke="%s" stroke-width="1.5"/>' % (cx - bw / 2, yq3, bw, yq1 - yq3, line))
            cv.add('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="2"/>' % (cx - bw / 2, ymed, cx + bw / 2, ymed, line))

    else:  # line / scatter
        if group and group in df.columns:
            series = [(str(k), sub.sort_values(x)) for k, sub in df.dropna(subset=[x, y]).groupby(group)]
            cv.legend = [s[0] for s in series]
        else:
            series = [(y or "series", df.dropna(subset=[x, y]).sort_values(x))]
        allx = pd.concat([s[1][x] for s in series]).astype(float)
        ally = pd.concat([s[1][y] for s in series]).astype(float)
        xt = nice_ticks(float(allx.min()), float(allx.max()))
        yt = nice_ticks(float(ally.min()), float(ally.max()))
        xlo, xhi = xt[0], xt[-1]
        ylo, yhi = yt[0], yt[-1]
        xmap = lambda v: ML + pw * (float(v) - xlo) / (xhi - xlo)
        ymap = lambda v: MT + ph * (1 - (float(v) - ylo) / (yhi - ylo))
        cv.axes(xt, yt, xmap, ymap, ["%g" % v for v in xt], xpos=[xmap(v) for v in xt])
        for si, (name, sub) in enumerate(series):
            col = PALETTE[si % len(PALETTE)]
            if chart == "line":
                pts = " ".join("%.1f,%.1f" % (xmap(a), ymap(b)) for a, b in zip(sub[x], sub[y]))
                cv.add('<polyline points="%s" fill="none" stroke="%s" stroke-width="1.5"/>' % (pts, col))
            for a, b in zip(sub[x], sub[y]):
                cv.add('<circle cx="%.1f" cy="%.1f" r="3" fill="%s"/>' % (xmap(a), ymap(b), col))

    os.makedirs(os.path.dirname(os.path.abspath(args.out)) or ".", exist_ok=True)
    open(args.out, "w", encoding="utf-8").write(cv.svg())
    print(json.dumps({"status": "ok", "chart": chart, "out": args.out, "n": int(len(df))}, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
