#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""合成 result.json + stats_report.md（含效应量、区间、边界和限制）。

用法:
    python3 interpret.py --describe work/describe.json --infer work/infer.json \
        --spec work/spec.json --out /app/output/result.json --out-dir /app/output
"""
import argparse
import json
import os
import sys


def load(path, default=None):
    if not path or not os.path.exists(path):
        return default
    return json.load(open(path, encoding="utf-8-sig"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--describe", required=True)
    ap.add_argument("--infer", required=True)
    ap.add_argument("--spec", required=True)
    ap.add_argument("--case-json", default=None)
    ap.add_argument("--out", required=True)
    ap.add_argument("--out-dir", default=None)
    args = ap.parse_args()

    desc = load(args.describe, {}) or {}
    inf = load(args.infer, {}) or {}
    spec = load(args.spec, {}) or {}
    case = load(args.case_json, {}) or {}
    tests = inf.get("tests", [])
    groups = desc.get("groups", [])
    unresolved = []
    for u in inf.get("unresolved", []):
        unresolved.append({"issue": u.get("issue", ""), "why": u.get("why", ""),
                           "suggested_action": "补充样本或改用描述统计"})

    # 解释句
    interp, limitations = [], []
    if groups:
        gs = "；".join("%s n=%s 均值=%s 中位数=%s" % (g.get("name"), g.get("n"), g.get("mean"), g.get("median"))
                      for g in groups if g.get("n"))
        interp.append("描述统计：%s。" % gs)
    for t in tests:
        direction = ""
        if t.get("name") == "welch_t":
            d = t["effect_size"]["value"]
            direction = "均值差为 %s（d=%.2f，95%% CI %s~%s），" % (
                "正" if d > 0 else "负", d, t["ci95"]["low"], t["ci95"]["high"])
            interp.append("Welch t 检验：t=%.2f，df=%.1f，p=%.4g，%s%s。"
                          % (t["statistic"], t["df"], t["p"],
                             "在 α=%.2f 下差异显著；" % t["alpha"] if t["significant"] else "未达显著性；",
                             direction + "效应量按 Cohen 标准为 %s" % ("小" if abs(d) < 0.5 else "中" if abs(d) < 0.8 else "大")))
        elif t.get("name") == "mann_whitney_u":
            interp.append("Mann-Whitney U 检验：U=%.1f，p=%.4g，%s（两组分布位置差异的稳健检验）。"
                          % (t["statistic"], t["p"], "差异显著" if t["significant"] else "未达显著性"))
        elif t.get("name") == "paired_t":
            interp.append("配对 t 检验：t=%.2f，df=%d，p=%.4g，均值差 95%% CI %s~%s，dz=%.2f，%s。"
                          % (t["statistic"], t["df"], t["p"], t["ci95"]["low"], t["ci95"]["high"],
                             t["effect_size"]["value"],
                             "差异显著" if t["significant"] else "差异未达显著性"))
        elif t.get("name") == "two_proportion_z":
            interp.append("两比例 z 检验：z=%.2f，p=%.4g，比例 %s vs %s，效应量 h=%.2f，%s。"
                          % (t["statistic"], t["p"], t["rates"][0], t["rates"][1],
                             t["effect_size"]["value"],
                             "差异显著" if t["significant"] else "差异未达显著性"))
        elif t.get("name") == "oneway_anova":
            interp.append("单因素 ANOVA：F(%d,%d)=%.2f，p=%.4g，η²=%.3f，%s。"
                          % (t["df"][0], t["df"][1], t["statistic"], t["p"],
                             t["effect_size"]["value"],
                             "组间差异显著" if t["significant"] else "组间差异未达显著性"))
        elif t.get("name") == "pearson_r":
            interp.append("Pearson 相关：r=%.3f（n=%d，p=%.4g，95%% CI %s~%s），%s。"
                          % (t["statistic"], t["n"], t["p"], t["ci95"]["low"], t["ci95"]["high"],
                             "相关显著" if t["significant"] else "相关未达显著性"))
        elif t.get("name") == "chi_square":
            interp.append("χ² 检验：χ²(%d)=%.2f，p=%.4g，Cramér's V=%.3f，%s。"
                          % (t["df"], t["statistic"], t["p"], t["effect_size"]["value"],
                             "关联显著" if t["significant"] else "关联未达显著性"))
        if t.get("correction"):
            interp.append("已做 Bonferroni 校正：校正后 p=%s。" % t["corrected_p"])

    n = inf.get("n", 0)
    limitations.append("样本量 n=%d，外推到更大总体时需谨慎。" % n)
    limitations.append("观察性数据只能说明相关，不能证明因果。")
    if any(t.get("name") == "mann_whitney_u" for t in tests):
        limitations.append("部分比较因偏态或样本量改用非参数检验，效应量解释与参数检验不同。")
    if any(t.get("correction") for t in tests):
        limitations.append("多组比较已校正，但未做事后两两检验。")

    status = "success" if tests and not unresolved else ("partial" if tests or groups else "failed")
    result = {
        "case_id": case.get("case_id") or case.get("id") or "unknown",
        "status": status,
        "design": inf.get("design"),
        "outcome": inf.get("outcome"),
        "group": inf.get("group"),
        "descriptive": {"groups": groups},
        "tests": tests,
        "interpretation": interp,
        "limitations": limitations,
        "code": "scripts/describe.py, scripts/infer.py",
        "artifacts": [{"path": "stats_report.md", "kind": "markdown"},
                      {"path": "analysis.json", "kind": "json"}],
        "unresolved": unresolved,
    }
    out_dir = args.out_dir or os.path.dirname(os.path.abspath(args.out))
    os.makedirs(out_dir, exist_ok=True)
    json.dump(result, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump({"descriptive": desc, "infer": inf, "spec": spec},
              open(os.path.join(out_dir, "analysis.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    md = ["# 统计分析报告", "",
          "- 设计：%s；结果变量：%s；分组：%s" % (inf.get("design"), inf.get("outcome"), inf.get("group")), ""]
    md += ["## 描述统计", "", "| 组 | n | 均值 | 标准差 | 中位数 | IQR |", "|---|---|---|---|---|---|"]
    for g in groups:
        md.append("| %s | %s | %s | %s | %s | %s |" % (g.get("name"), g.get("n"), g.get("mean"),
                                                       g.get("sd"), g.get("median"), g.get("iqr")))
    md += ["", "## 检验结果", ""]
    for t in tests:
        md.append("- **%s**：统计量 %s，p=%s，效应量 %s=%s，95%% CI %s~%s %s" % (
            t.get("name"), t.get("statistic"), t.get("p"),
            t.get("effect_size", {}).get("name"), t.get("effect_size", {}).get("value"),
            t.get("ci95", {}).get("low"), t.get("ci95", {}).get("high"),
            ("（校正后 p=%s）" % t["corrected_p"]) if t.get("correction") else ""))
    md += ["", "## 解读", ""] + ["- " + x for x in interp]
    md += ["", "## 限制", ""] + ["- " + x for x in limitations]
    md += ["", "## 待确认", ""] + (["- " + u["issue"] for u in unresolved] or ["无"])
    open(os.path.join(out_dir, "stats_report.md"), "w", encoding="utf-8").write("\n".join(md))

    print(json.dumps({"status": "ok", "out": args.out, "case_status": status,
                      "tests": len(tests)}, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
