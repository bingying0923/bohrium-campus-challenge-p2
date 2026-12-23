---
name: research-data-cleaning
description: 对科研表格做"规则化清洗 + 可复核记录"：先做字段画像（类型、缺失、重复、异常值、量纲），再按规则处理缺失值、异常值、重复记录、格式/单位转换，输出清洗后数据、清洗日志、规则清单和质量报告。当任务要求清洗实验数据、整理问卷/测序/临床表格、处理缺失与异常值、统一单位或做数据质量报告时使用。
version: 1.0.0
---

# 科研数据清洗与处理：每个字段一条规则

不写"一把梭"脚本。先画像，再定规则，再执行，最后按字段核对。

## 1. 适用条件

- 输入：CSV/TSV/Excel 表格 + 可选的数据字典或清洗要求
- 需要：清洗后数据 + 可复跑的规则与日志 + 质量报告
- 不适用：非表格数据（图像、文本、时序原始信号）

## 2. 输入

| 来源 | 说明 |
|---|---|
| `/input/case.json` | `case_id`、数据路径、主键列、必填列、单位要求 |
| `/input/*.csv` / `*.xlsx` | 原始数据 |
| `rules.json`（可选） | 每列的清洗规则；缺省用自动建议 |

## 3. 输出（必须）

`/app/output/result.json` + `/app/output/cleaned.csv` + `/app/output/clean_log.json` + `/app/output/quality_report.md`

## 4. 执行流程

### Step 0 先读输入（重要）

1. 读 /input/case.json：数据路径、列名、参数、output_contract（result.json 必须字段，逐项对照补全）。
2. ls /input 看实际文件名。
3. 脚本用绝对路径：技能挂在 /skills/weekly-skill（不在就 ls /skills 找到实际目录），不要用 scripts/... 相对路径。

### Step 1 字段画像

```bash
python3 scripts/profile_data.py --input data.csv --out work/profile.json [--key id]
```

每个字段给出：dtype、缺失数/率、唯一值数、数值的 min/max/中位数、IQR 异常值数、重复行数、样例值。

### Step 2 定规则（先写规则，再清洗）

```bash
python3 scripts/clean_data.py --input data.csv --profile work/profile.json \
    --rules work/rules.json --out output/cleaned.csv
```

支持的规则（每条都记进 `clean_log.json`）：

| 问题 | 规则 | 记录 |
|---|---|---|
| 重复行 | `drop_duplicates`（按主键或全列） | 删除行数 |
| 缺失值 | `drop` / `median` / `mean` / `mode` / `ffill` | 每列填充值 + 新列 `col__imputed` |
| 异常值 | `iqr`（1.5 倍）/ `zscore`（3σ）/ `keep` | 标记或截尾，保留原值列 |
| 格式/类型 | `to_numeric` / `to_datetime` / `strip` | 转换失败行数 |
| 单位 | `unit`（如 mg/L→µg/L、%→小数） | 换算因子 |
| 编码/大小写 | `lower` / `category_map` | 合并的类别 |

默认规则（无 `rules.json` 时）：去重 → 必填列缺失则删行、可选列用中位数/众数填充并加 `__imputed` → IQR 异常值只标记不改值。

### Step 3 质量核查

```bash
python3 scripts/audit_clean.py --profile work/profile.json --cleaned output/cleaned.csv \
    --log output/clean_log.json --rules work/rules.json --out work/audit.json
```

| 检查 | 判据 |
|---|---|
| 必填列完整 | 必填列缺失数 = 0 |
| 重复行 | 清洗后无完全重复行（或已说明保留原因） |
| 每列有处理记录 | 发生变化（缺失/异常/类型/单位）的列在日志里能找到 |
| 数值可解析 | 数值列全部能转成数字（允许空） |
| 单位一致 | 同一列单位唯一；换算有因子记录 |
| 行数守恒 | 原行数 − 删行 = 清洗后行数（或已说明） |

### Step 4 产出

```bash
python3 scripts/make_result.py --case-json /input/case.json --profile work/profile.json \
    --log output/clean_log.json --audit work/audit.json --out /app/output/result.json
```

## 5. 状态与诚实性

- `status`：`success` / `partial`（有未处理字段或规则冲突）/ `failed` / `stuck`
- `rules_applied` 逐条列出：字段、规则、参数、影响行数
- 缺数据字典时：规则为"自动建议"，在 `unresolved` 注明需人工确认
- 禁止：静默删行、把异常值改成中位数却不标记

## 6. result.json 契约

```json
{
  "case_id": "", "status": "success|partial|failed|stuck",
  "rows": {"input": 0, "output": 0, "dropped": 0},
  "columns": [{"name": "age", "dtype": "float", "missing_before": 2, "missing_after": 0,
               "rule": "median", "affected_rows": 2, "unit": "", "note": ""}],
  "rules_applied": [{"column": "", "rule": "", "params": {}, "affected_rows": 0}],
  "audit": {"required_complete": {"ok": true, "issues": []}, "duplicates": {"ok": true, "issues": []},
            "covered": {"ok": true, "issues": []}, "numeric": {"ok": true, "issues": []},
            "units": {"ok": true, "issues": []}, "rows_conserved": {"ok": true, "issues": []}},
  "unresolved": [{"column": "", "issue": "", "why": "", "suggested_action": ""}],
  "artifacts": [{"path": "cleaned.csv", "kind": "csv"}, {"path": "clean_log.json", "kind": "json"},
                {"path": "quality_report.md", "kind": "markdown"}]
}
```

## 7. 异常处理

| 情况 | 处置 |
|---|---|
| 缺必填列 | 报错并列出缺列，`failed` |
| 数值列混入文本 | 记转换失败行，不强行变 0 |
| 日期格式不一 | 记失败行，不猜格式 |
| 单位不统一 | 按规则换算；无规则则不换算，标 `unresolved` |
| 数据量大 | 分块读取，先抽样画像 |

## 8. 目录

```
SKILL.md                       本文件
environment/resources.yaml     资源清单
README.md                      快速开始、规则格式、限制
rules/cleaning_rules.md        每类问题的规则与判定口径
scripts/profile_data.py        字段画像
scripts/clean_data.py          规则化清洗 + 日志
scripts/audit_clean.py         六项质量核查
scripts/make_result.py         result.json + quality_report.md
examples/                      最小示例（示意）
```
