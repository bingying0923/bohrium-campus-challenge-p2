#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""推断统计：Welch t / Mann-Whitney / 单因素 ANOVA / 相关 / χ²。

用法:
    python3 infer.py --input data.csv --spec work/spec.json --out work/infer.json
"""
import argparse
import json
import math
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stats_core import chi2_upper, f_upper, t_two_tailed  # noqa: E402


def read_table(path):
    if path.lower().endswith((".xlsx", ".xls")):
        return pd.read_excel(path)
    for enc in ("utf-8-sig", "utf-8", "gb18030"):
        try:
            return pd.read_csv(path, encoding=enc)
        except Exception:
            continue
    return pd.read_csv(path, encoding="utf-8", errors="ignore")


def welch_t(a, b):
    na, nb = len(a), len(b)
    va, vb = a.var(ddof=1), b.var(ddof=1)
    se = math.sqrt(va / na + vb / nb)
    if se == 0:
        return 0.0, na + nb - 2, 1.0
    t = (a.mean() - b.mean()) / se
    df = (va / na + vb / nb) ** 2 / ((va / na) ** 2 / (na - 1) + (vb / nb) ** 2 / (nb - 1))
    return t, df, t_two_tailed(t, df)


def mans_whitney(a, b):
    """正态近似 U 检验（含并列校正）。"""
    allv = np.concatenate([a, b])
    ranks = pd.Series(allv).rank().to_numpy()
    r1 = ranks[:len(a)].sum()
    u1 = r1 - len(a) * (len(a) + 1) / 2
    n = len(a) + len(b)
    tie_counts = pd.Series(ranks).value_counts().to_numpy()
    tie_corr = (tie_counts ** 3 - tie_counts).sum()
    var = len(a) * len(b) / 12 * ((n + 1) - tie_corr / (n * (n - 1)))
    if var <= 0:
        return u1, 1.0
    z = (u1 - len(a) * len(b) / 2) / math.sqrt(var)
    p = 2 * (1 - 0.5 * (1 + math.erf(abs(z) / math.sqrt(2))))
    return u1, p


def bootstrap_diff(a, b, n_boot=2000, seed=0):
    rng = np.random.default_rng(seed)
    diffs = []
    for _ in range(n_boot):
        diffs.append(rng.choice(a, len(a), replace=True).mean() - rng.choice(b, len(b), replace=True).mean())
    lo, hi = np.percentile(diffs, [2.5, 97.5])
    return float(lo), float(hi)


def cohen_d(a, b):
    n1, n2 = len(a), len(b)
    sp = math.sqrt(((n1 - 1) * a.var(ddof=1) + (n2 - 1) * b.var(ddof=1)) / (n1 + n2 - 2))
    return (a.mean() - b.mean()) / sp if sp > 0 else 0.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--spec", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    df = read_table(args.input)
    spec = json.load(open(args.spec, encoding="utf-8-sig"))
    design = spec.get("design", "two_group")
    outcome, group = spec.get("outcome"), spec.get("group")
    alpha = float(spec.get("alpha", 0.05))
    tests = []
    unresolved = []

    if design in ("two_group", "multi_group", "correlation"):
        if outcome not in df.columns:
            raise SystemExit("outcome 列不存在: %s" % outcome)
        df[outcome] = pd.to_numeric(df[outcome], errors="coerce")

    if design == "two_group":
        g = df[group].dropna().unique()
        if len(g) < 2:
            unresolved.append({"issue": "分组变量不足 2 组", "why": "无法比较"})
        else:
            subs = [df.loc[df[group] == g[0], outcome].dropna().to_numpy(),
                    df.loc[df[group] == g[1], outcome].dropna().to_numpy()]
            if min(len(subs[0]), len(subs[1])) < 3:
                unresolved.append({"issue": "某组样本量 <3", "why": "不做检验"})
            else:
                skew = max(abs(pd.Series(s).skew()) for s in subs if len(s) > 2)
                if skew < 1 and min(len(subs[0]), len(subs[1])) >= 30:
                    t, d, p = welch_t(subs[0], subs[1])
                    lo, hi = bootstrap_diff(subs[0], subs[1])
                    tests.append({"name": "welch_t", "groups": [str(g[0]), str(g[1])],
                                  "statistic": round(t, 4), "df": round(d, 2), "p": round(p, 6),
                                  "alpha": alpha, "significant": p < alpha,
                                  "effect_size": {"name": "cohens_d", "value": round(cohen_d(subs[0], subs[1]), 4)},
                                  "ci95": {"low": round(lo, 4), "high": round(hi, 4), "method": "bootstrap"}})
                else:
                    u, p = mans_whitney(subs[0], subs[1])
                    tests.append({"name": "mann_whitney_u", "groups": [str(g[0]), str(g[1])],
                                  "statistic": round(u, 4), "p": round(p, 6), "alpha": alpha,
                                  "significant": p < alpha,
                                  "effect_size": {"name": "rank_biserial", "value": round(1 - 2 * u / (len(subs[0]) * len(subs[1])), 4)},
                                  "ci95": {"low": None, "high": None, "method": "非参数"}})

    elif design == "multi_group":
        groups = [k for k, sub in df.groupby(group) if pd.notna(k)]
        arrs = [df.loc[df[group] == k, outcome].dropna().to_numpy() for k in groups]
        arrs = [(k, a) for k, a in zip(groups, arrs) if len(a) >= 2]
        if len(arrs) < 2:
            unresolved.append({"issue": "有效组数 <2", "why": "不做方差分析"})
        else:
            grand = np.concatenate([a for _, a in arrs])
            ss_b = sum(len(a) * (a.mean() - grand.mean()) ** 2 for _, a in arrs)
            ss_w = sum(((a - a.mean()) ** 2).sum() for _, a in arrs)
            df1, df2 = len(arrs) - 1, len(grand) - len(arrs)
            f = (ss_b / df1) / (ss_w / df2) if ss_w > 0 else 0.0
            p = f_upper(f, df1, df2)
            eta = ss_b / (ss_b + ss_w) if (ss_b + ss_w) > 0 else 0.0
            tests.append({"name": "oneway_anova", "groups": [str(k) for k, _ in arrs],
                          "statistic": round(f, 4), "df": [df1, df2], "p": round(p, 8),
                          "alpha": alpha, "significant": p < alpha,
                          "effect_size": {"name": "eta_squared", "value": round(eta, 4)},
                          "ci95": {"low": None, "high": None, "method": "无（多组比较用事后检验）"}})

    elif design == "correlation":
        y = spec.get("y")
        df[y] = pd.to_numeric(df[y], errors="coerce")
        sub = df[[outcome, y]].dropna()
        if len(sub) < 4:
            unresolved.append({"issue": "样本量过小", "why": "不做相关"})
        else:
            r = sub[outcome].corr(sub[y])
            n = len(sub)
            t = r * math.sqrt((n - 2) / max(1e-12, 1 - r * r))
            p = t_two_tailed(t, n - 2)
            z = np.arctanh(r)
            se = 1 / math.sqrt(n - 3) if n > 3 else None
            lo, hi = (math.tanh(z - 1.96 * se), math.tanh(z + 1.96 * se)) if se else (None, None)
            tests.append({"name": "pearson_r", "variables": [outcome, y], "n": n,
                          "statistic": round(r, 4), "p": round(p, 8), "alpha": alpha,
                          "significant": p < alpha,
                          "effect_size": {"name": "r", "value": round(r, 4)},
                          "ci95": {"low": None if lo is None else round(lo, 4),
                                   "high": None if hi is None else round(hi, 4), "method": "Fisher z"}})

    elif design == "categorical":
        y = spec.get("y")
        tab = pd.crosstab(df[outcome], df[y])
        chi2 = 0.0
        n = tab.to_numpy().sum()
        for i in range(tab.shape[0]):
            for j in range(tab.shape[1]):
                e = tab.iloc[i].sum() * tab.iloc[:, j].sum() / n
                if e > 0:
                    chi2 += (tab.iloc[i, j] - e) ** 2 / e
        dof = (tab.shape[0] - 1) * (tab.shape[1] - 1)
        p = chi2_upper(chi2, dof) if dof > 0 else 1.0
        k = min(tab.shape) - 1
        cramer = math.sqrt(chi2 / (n * k)) if n > 0 and k > 0 else 0.0
        tests.append({"name": "chi_square", "variables": [outcome, y], "n": int(n),
                      "statistic": round(chi2, 4), "df": dof, "p": round(p, 8), "alpha": alpha,
                      "significant": p < alpha,
                      "effect_size": {"name": "cramers_v", "value": round(cramer, 4)},
                      "ci95": {"low": None, "high": None, "method": "无"}})

    if len(tests) > 1:
        for t in tests:
            t["corrected_p"] = min(1.0, t["p"] * len(tests))
            t["correction"] = "bonferroni x%d" % len(tests)

    out = {"design": design, "outcome": outcome, "group": group, "alpha": alpha,
           "n": int(len(df)), "tests": tests, "unresolved": unresolved}
    os.makedirs(os.path.dirname(os.path.abspath(args.out)) or ".", exist_ok=True)
    json.dump(out, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({"status": "ok", "tests": len(tests),
                      "p_values": [t["p"] for t in tests]}, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
