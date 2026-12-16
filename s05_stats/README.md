# 统计分析与结果解读 Skill

按研究设计选检验，报效应量与 95% 置信区间，写清前提与外推边界。

## 快速开始

```bash
python3 scripts/describe.py --input data.csv --spec work/spec.json --out work/describe.json
python3 scripts/infer.py --input data.csv --spec work/spec.json --out work/infer.json
python3 scripts/interpret.py --describe work/describe.json --infer work/infer.json \
    --spec work/spec.json --out output/result.json --out-dir output
```

产物：`stats_report.md`、`analysis.json`、`result.json`。

## spec.json

```json
{"design": "two_group", "outcome": "score", "group": "group", "alpha": 0.05}
```

- `design`：`two_group` / `multi_group` / `correlation`（配 `y`）/ `categorical`（配 `y`）
- 其余可选：`alpha`（默认 0.05）

## 检验规则

| 情况 | 检验 |
|---|---|
| 两组，n≥30 且偏度<1 | Welch t + Cohen's d + bootstrap 95% CI |
| 两组，小样本或偏态 | Mann-Whitney U + 秩二列相关 |
| 多组 | 单因素 ANOVA + η² |
| 相关 | Pearson r + Fisher z 95% CI |
| 分类 | χ² + Cramér's V |
| 多次比较 | Bonferroni 校正 |

## 适用与不适用

- ✅ 组间比较、相关分析、频数关联、统计报告
- ❌ 实验设计、样本量估算、论文写作

## 限制

- 依赖 `numpy` / `pandas`；**不需要 scipy**（p 值用内置分布函数计算）
- 不做正态性检验（用样本量 + 偏度 heuristic）
- 不做多重比较的事后两两检验（只做校正）
- 数值精度：p 值保留 6–8 位有效数字

## 维护

- 口径在 `rules/stats_rules.md`
- 新增检验：在 `infer.py` 加分支并补 `interpret.py` 的解释句
- 版本：1.0.0
