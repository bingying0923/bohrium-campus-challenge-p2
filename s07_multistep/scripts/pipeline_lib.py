#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""流水线各步骤实现：加载/画像/清洗/统计/SVG出图/报告。"""
import math
import os
import re

import numpy as np
import pandas as pd

from stats_core import chi2_upper, f_upper, t_two_tailed


def read_table(path):
    if path.lower().endswith((".xlsx", ".xls")):
        return pd.read_excel(path)
    for enc in ("utf-8-sig", "utf-8", "gb18030"):
        try:
            return pd.read_csv(path, encoding=enc)
        except Exception:
            continue
    return pd.read_csv(path, encoding="utf-8", errors="ignore")


def norm_columns(df):
    df = df.copy()
    df.columns = [re.sub(r"\s+", "_", str(c).strip()) for c in df.columns]
    return df


def step_load(path):
    df = norm_columns(read_table(path))
    return df, {"rows": int(len(df)), "cols": int(len(df.columns)), "columns": [str(c) for c in df.columns]}


def step_profile(df):
    cols = []
    for c in df.columns:
        s = df[c]
        num = pd.to_numeric(s, errors="coerce")
        info = {"name": str(c), "missing": int(s.isna().sum()),
                "unique": int(s.nunique(dropna=True)),
                "numeric": bool(num.notna().mean() > 0.8 and num.notna().sum() > 0)}
        if info["numeric"] and num.notna().sum() > 3:
            q1, q3 = num.quantile(0.25), num.quantile(0.75)
            iqr = q3 - q1
            info["iqr_outliers"] = int(((num < q1 - 1.5 * iqr) | (num > q3 + 1.5 * iqr)).sum()) if iqr > 0 else 0
        cols.append(info)
    return {"rows": int(len(df)), "columns": cols, "duplicates": int(df.duplicated().sum())}


def step_clean(df, spec):
    log = {"rules_applied": []}
    before = len(df)
    df = df.drop_duplicates()
    log["rules_applied"].append({"column": "*", "rule": "drop_duplicates", "affected": before - len(df)})
    required = spec.get("required") or ([spec["group"]] if spec.get("group") in df.columns else [])
    for c in df.columns:
        miss = int(df[c].isna().sum())
        if not miss:
            continue
        if c in required:
            b = len(df)
            df = df[df[c].notna()]
            log["rules_applied"].append({"column": c, "rule": "missing:drop", "affected": b - len(df)})
        else:
            if pd.api.types.is_numeric_dtype(df[c]):
                v = df[c].median()
                df[c] = df[c].fillna(v)
                log["rules_applied"].append({"column": c, "rule": "missing:median", "affected": miss, "value": float(v)})
            else:
                v = df[c].mode()
                df[c] = df[c].fillna(v.iloc[0] if len(v) else "")
                log["rules_applied"].append({"column": c, "rule": "missing:mode", "affected": miss})
    log["rows_in"], log["rows_out"] = before, len(df)
    return df, log


def step_analyze(df, spec):
    outcome, group, design = spec.get("outcome"), spec.get("group"), spec.get("design", "two_group")
    out = {"design": design, "outcome": outcome, "group": group, "descriptive": [], "tests": [], "notes": []}
    if not outcome or outcome not in df.columns:
        out["notes"].append("未指定或找不到 outcome 列，跳过推断统计")
        return out
    df[outcome] = pd.to_numeric(df[outcome], errors="coerce")
    if group and group in df.columns:
        for g, sub in df.groupby(group, dropna=False):
            x = sub[outcome].dropna().to_numpy(dtype=float)
            if len(x):
                out["descriptive"].append({"group": str(g), "n": int(len(x)),
                                           "mean": round(float(x.mean()), 4),
                                           "sd": round(float(x.std(ddof=1)), 4) if len(x) > 1 else None,
                                           "median": round(float(np.median(x)), 4)})
    else:
        x = df[outcome].dropna().to_numpy(dtype=float)
        out["descriptive"].append({"group": "all", "n": int(len(x)),
                                   "mean": round(float(x.mean()), 4) if len(x) else None})
    if design == "two_group" and group and group in df.columns:
        keys = [k for k in df[group].dropna().unique()]
        if len(keys) >= 2:
            a = df.loc[df[group] == keys[0], outcome].dropna().to_numpy(dtype=float)
            b = df.loc[df[group] == keys[1], outcome].dropna().to_numpy(dtype=float)
            if len(a) >= 3 and len(b) >= 3:
                va, vb = a.var(ddof=1), b.var(ddof=1)
                se = math.sqrt(va / len(a) + vb / len(b))
                t = (a.mean() - b.mean()) / se if se > 0 else 0.0
                dfree = (va / len(a) + vb / len(b)) ** 2 / ((va / len(a)) ** 2 / (len(a) - 1) + (vb / len(b)) ** 2 / (len(b) - 1)) if se > 0 else len(a) + len(b) - 2
                p = t_two_tailed(t, dfree)
                sp = math.sqrt(((len(a) - 1) * va + (len(b) - 1) * vb) / (len(a) + len(b) - 2))
                d = (a.mean() - b.mean()) / sp if sp > 0 else 0.0
                rng = np.random.default_rng(0)
                diffs = [rng.choice(a, len(a), True).mean() - rng.choice(b, len(b), True).mean() for _ in range(1000)]
                lo, hi = np.percentile(diffs, [2.5, 97.5])
                out["tests"].append({"name": "welch_t", "groups": [str(keys[0]), str(keys[1])],
                                     "statistic": round(float(t), 4), "df": round(float(dfree), 2),
                                     "p": round(float(p), 6), "effect_size": {"name": "cohens_d", "value": round(float(d), 4)},
                                     "ci95": {"low": round(float(lo), 4), "high": round(float(hi), 4)}})
            else:
                out["notes"].append("某组样本 <3，未做检验")
    elif design == "multi_group" and group and group in df.columns:
        arrs = [df.loc[df[group] == k, outcome].dropna().to_numpy(dtype=float) for k in df[group].dropna().unique()]
        arrs = [a for a in arrs if len(a) >= 2]
        if len(arrs) >= 2:
            grand = np.concatenate(arrs)
            ssb = sum(len(a) * (a.mean() - grand.mean()) ** 2 for a in arrs)
            ssw = sum(((a - a.mean()) ** 2).sum() for a in arrs)
            d1, d2 = len(arrs) - 1, len(grand) - len(arrs)
            f = (ssb / d1) / (ssw / d2) if ssw > 0 else 0.0
            out["tests"].append({"name": "oneway_anova", "statistic": round(float(f), 4), "df": [d1, d2],
                                 "p": round(float(f_upper(f, d1, d2)), 8),
                                 "effect_size": {"name": "eta_squared", "value": round(float(ssb / (ssb + ssw)), 4)}})
    elif design == "correlation":
        y = spec.get("y")
        if y and y in df.columns:
            a = pd.to_numeric(df[outcome], errors="coerce")
            b = pd.to_numeric(df[y], errors="coerce")
            sub = pd.concat([a, b], axis=1).dropna()
            if len(sub) >= 4:
                r = float(sub.iloc[:, 0].corr(sub.iloc[:, 1]))
                n = len(sub)
                t = r * math.sqrt((n - 2) / max(1e-12, 1 - r * r))
                pv = t_two_tailed(t, n - 2)
                out["tests"].append({"name": "pearson_r", "n": n,
                                      "statistic": round(r, 4), "p": round(float(pv), 6),
                                      "effect_size": {"name": "r", "value": round(r, 4)}})
            else:
                out["notes"].append("样本量不足，未做相关")
        else:
            out["notes"].append("缺少 y 列，未做相关")
    elif design == "categorical":
        y = spec.get("y")
        if y and y in df.columns:
            tab = pd.crosstab(df[outcome].astype(str), df[y].astype(str))
            n = int(tab.to_numpy().sum())
            chi2 = 0.0
            for i in range(tab.shape[0]):
                for j in range(tab.shape[1]):
                    e = tab.iloc[i].sum() * tab.iloc[:, j].sum() / n if n else 0
                    if e > 0:
                        chi2 += (tab.iloc[i, j] - e) ** 2 / e
            dof = (tab.shape[0] - 1) * (tab.shape[1] - 1)
            pv = chi2_upper(chi2, dof) if dof > 0 else 1.0
            out["tests"].append({"name": "chi_square", "n": n, "statistic": round(float(chi2), 4),
                                  "df": dof, "p": round(float(pv), 8)})
        else:
            out["notes"].append("缺少 y 列，未做卡方检验")
    return out


PALETTE = ["#4C72B0", "#DD8452", "#55A868", "#C44E52", "#8172B3"]


def step_chart(df, spec, svg_path):
    outcome, group = spec.get("outcome"), spec.get("group")
    if not outcome or outcome not in df.columns or not pd.api.types.is_numeric_dtype(pd.to_numeric(df[outcome], errors="coerce")):
        return None, "没有可用的数值结果列，跳过出图"
    W, H, ML, MT, PW, PH = 800, 500, 75, 55, 695, 375
    els = []
    title = spec.get("title") or ("%s 对比" % outcome)
    els.append('<text x="%d" y="26" font-family="Arial, sans-serif" font-size="14" text-anchor="middle" fill="#111">%s</text>'
               % (W // 2, title))
    d = pd.to_numeric(df[outcome], errors="coerce")
    if group and group in df.columns:
        cats = [str(k) for k in df.groupby(group)[outcome].mean().sort_values(ascending=False).index][:15]
        vals = [float(d[df[group] == k].mean()) for k in df.groupby(group)[outcome].mean().sort_values(ascending=False).index][:15]
    else:
        cats, vals = [outcome], [float(d.mean())]
    hi = max(vals) * 1.15 if vals else 1.0
    els.append('<rect x="%d" y="%d" width="%d" height="%d" fill="#ffffff"/>' % (ML, MT, PW, PH))
    for k in range(5):
        y = MT + PH * k / 4
        els.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#e3e3e3"/>' % (ML, y, ML + PW, y))
        els.append('<text x="%d" y="%.1f" font-family="Arial" font-size="10" text-anchor="end">%.2g</text>' % (ML - 8, y + 4, hi * (4 - k) / 4))
    n = len(cats)
    bw = PW / max(1, n) * 0.6
    for i, v in enumerate(vals):
        cx = ML + PW * (i + 0.5) / n
        h = PH * v / hi if hi else 0
        els.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s"/>' % (cx - bw / 2, MT + PH - h, bw, h, PALETTE[0]))
        if n <= 12:
            els.append('<text x="%.1f" y="%d" font-family="Arial" font-size="10" text-anchor="middle">%s</text>' % (cx, MT + PH + 18, cats[i][:12]))
    els.append('<text x="%d" y="%d" font-family="Arial" font-size="12" text-anchor="middle">%s</text>' % (W // 2, H - 18, spec.get("xlabel") or group or ""))
    els.append('<text x="16" y="%d" font-family="Arial" font-size="12" text-anchor="middle" transform="rotate(-90 16 %d)">%s</text>'
               % (MT + PH // 2, MT + PH // 2, spec.get("ylabel") or outcome))
    svg = ('<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" width="800" height="500" viewBox="0 0 800 500">\n'
           '<rect width="800" height="500" fill="#ffffff"/>\n%s\n</svg>\n' % "\n".join(els))
    open(svg_path, "w", encoding="utf-8").write(svg)
    return svg_path, ""


def step_report(state, analysis, rows, out_path):
    lines = ["# 数据分析报告", ""]
    lines.append("- 数据：输入 %s 行，清洗后 %s 行" % (rows.get("input"), rows.get("output")))
    lines.append("- 设计：%s；结果变量：%s；分组：%s" % (analysis.get("design"), analysis.get("outcome"), analysis.get("group")))
    lines += ["", "## 描述统计", ""]
    for g in analysis.get("descriptive", []):
        lines.append("- %s：n=%s，均值=%s，中位数=%s" % (g.get("group"), g.get("n"), g.get("mean"), g.get("median")))
    lines += ["", "## 检验", ""]
    if analysis.get("tests"):
        for t in analysis["tests"]:
            lines.append("- %s：统计量 %s，p=%s，效应量 %s=%s" % (
                t.get("name"), t.get("statistic"), t.get("p"),
                t.get("effect_size", {}).get("name"), t.get("effect_size", {}).get("value")))
    else:
        lines.append("- 未做推断检验（见“说明”）")
    lines += ["", "## 说明", ""]
    lines += ["- " + n for n in analysis.get("notes", [])] or ["无"]
    lines += ["- 观察性数据只支持相关/关联解读，不证明因果。"]
    open(out_path, "w", encoding="utf-8").write("\n".join(lines))
    return out_path
