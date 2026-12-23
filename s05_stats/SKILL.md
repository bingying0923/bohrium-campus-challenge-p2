---
name: research-stats-interpret
description: 对科研数据做"描述统计 + 推断统计 + 效应量 + 置信区间 + 结果解释"：按研究问题选检验（Welch t、Mann-Whitney、χ²、相关、单因素方差分析），检查前提（样本量、偏态、多组比较），报告效应量与 95% 置信区间，写出带边界的解读，并给出可复跑代码。当任务要求做组间比较、显著性检验、相关分析、统计报告或"结果怎么解读"时使用。
version: 1.0.0
---

# 统计分析与结果解读：先问设计，再选检验

不报"p<0.05 就有效"。按设计选检验，报效应量与区间，写清前提和限制。

## 1. 适用条件

- 输入：表格数据（CSV/XLSX）+ 研究问题（比较/相关/频数）
- 需要：统计结果 + 解释 + 可复跑代码
- 不适用：实验设计、样本量估算、论文写作（相邻课题）

## 2. 输入

| 来源 | 说明 |
|---|---|
| `/input/case.json` | `case_id`、数据路径、分组变量、结果变量、研究问题类型 |
| `/input/*.csv` | 数据（一行一个观测） |
| `spec.json`（可选） | `{"design":"two_group|multi_group|correlation|categorical","outcome":"","group":"","alpha":0.05}` |

## 3. 输出（必须）

`/app/output/result.json` + `/app/output/stats_report.md` + `/app/output/analysis.json`

## 4. 执行流程

### Step 0 先读输入（重要）

1. 读 /input/case.json：数据路径、分组/结果列、output_contract（result.json 必须字段，逐项对照补全）。
2. 脚本用绝对路径（技能在 /skills/weekly-skill，不在就 ls /skills 找）。

### Step 1 描述统计

```bash
python3 scripts/describe.py --input data.csv --spec work/spec.json --out work/describe.json
```

按组给：n、均值、标准差、中位数、IQR、最小/最大、缺失数；分类变量给频数表。

### Step 2 推断统计

```bash
python3 scripts/infer.py --input data.csv --spec work/spec.json --out work/infer.json
```

| 设计 | 检验 | 效应量 | 区间 |
|---|---|---|---|
| 两组连续 | Welch t（默认）/ Mann-Whitney | Cohen's d / 秩二列相关 | 差值 95% CI（bootstrap） |
| 多组连续 | 单因素 ANOVA | η² | 组均值 CI |
| 连续×连续 | Pearson r（偏态用 Spearman） | r | Fisher z 区间 |
| 配对前后测 | paired t | Cohen's dz | t 区间 |
| 两组比例 | 两比例 z 检验 | Cohen's h | Wald 区间 |
| 分类×分类 | χ²（2×2 用 Yates） | Cramér's V | — |

- 缺省 α = 0.05；多重比较时给 Bonferroni 校正结果并注明
- 不做正态性硬门槛：样本量 ≥30 且偏度 |skew| < 1 时用参数检验，否则同时给非参数结果
- 相关不给因果句

### Step 3 结果解释与报告

```bash
python3 scripts/interpret.py --describe work/describe.json --infer work/infer.json \
    --spec work/spec.json --out /app/output/result.json --out-dir /app/output
```

解释模板：
1. 研究问题 → 设计 → 选了什么检验、为什么
2. 描述：两组的中位数/均值与离散
3. 推断：检验统计量、p、效应量、95% CI
4. 解读：以效应量和区间为主，写"在什么条件下成立"
5. 限制：样本、测量、多重比较、外推边界

### Step 4 核查

| 检查 | 判据 |
|---|---|
| 设计匹配 | 检验与 design 一致 |
| 数字自洽 | 报告里的 n/均值/检验统计量能回到 analysis.json |
| 效应量+CI | 每个显著性结论都附效应量与区间 |
| 多重比较 | 多于一次比较时有校正说明 |
| 因果措辞 | 观察性数据不出现"导致/引起" |

## 5. 状态与诚实性

- `status`：`success` / `partial`（前提不满足/样本小，已降级处理）/ `failed` / `stuck`
- 检验前提不满足：改用非参数或 bootstrap，并在 `unresolved` 说明
- 不编造 p 值；样本量太小（n<3）时给描述统计、不做检验

## 6. result.json 契约

```json
{
  "case_id": "", "status": "success|partial|failed|stuck",
  "design": "two_group|multi_group|correlation|categorical",
  "outcome": "", "group": "",
  "descriptive": {"groups": [{"name": "", "n": 0, "mean": 0, "sd": 0, "median": 0, "iqr": 0}]},
  "tests": [{"name": "welch_t", "statistic": 0, "df": 0, "p": 0, "alpha": 0.05,
             "effect_size": {"name": "cohens_d", "value": 0},
             "ci95": {"low": 0, "high": 0}, "correction": ""}],
  "interpretation": [""],
  "limitations": [""],
  "code": "scripts/*.py",
  "artifacts": [{"path": "stats_report.md", "kind": "markdown"},
                {"path": "analysis.json", "kind": "json"}]
}
```

## 7. 异常处理

| 情况 | 处置 |
|---|---|
| 组样本 <3 | 只描述，不做检验，`unresolved` |
| 结果变量非数值 | 报错并提示改 design=categorical |
| 缺失值 | 成对删除，报告删除数 |
| 组内方差极大 | 用 Welch（不等方差）并注明 |

## 8. 目录

```
SKILL.md                       本文件
environment/resources.yaml     资源清单
README.md                      快速开始、spec 格式、限制
rules/stats_rules.md           选检验、效应量、区间、措辞规则
scripts/describe.py            描述统计
scripts/infer.py               Welch t / Mann-Whitney / ANOVA / 相关 / χ²
scripts/interpret.py           result.json + stats_report.md
examples/                      最小示例（示意）
```
