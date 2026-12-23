---
name: multistep-data-analysis-agent
description: 多步骤数据分析 Agent：把"导入→清洗→统计→出图→写报告"编排成可断点续跑、可审计的流水线。每一步都落盘（状态、输入输出、参数、耗时），失败可重试或降级，最终输出分析报告、图表、中间产物和完整运行日志。当任务要求端到端做一次数据分析、多步骤自动分析、跑一套分析流程并给出可复核结果时使用。
version: 1.0.0
---

# 多步骤数据分析 Agent：每一步都留痕

把分析拆成 6 个步骤，每步落盘、可续跑、可审计；一步失败不拖垮全程。

## 1. 适用条件

- 输入：表格数据 + 分析需求（结果变量、分组、问题）
- 输出：分析报告 + 图表 + 中间文件 + 运行状态
- 不适用：实验设计、深度学习建模、纯写作

## 2. 输入

| 来源 | 说明 |
|---|---|
| `/input/case.json` | `case_id`、数据路径、分析需求 |
| `/input/*.csv` | 数据 |
| `spec.json`（可选） | `{"outcome":"","group":"","design":"two_group|multi_group|correlation|categorical","question":""}` |

## 3. 输出（必须）

`/app/output/result.json` + `/app/output/report.md` + `/app/output/chart.svg` + `/app/output/cleaned.csv` + `/app/output/pipeline_state.json`

## 4. 执行流程

### Step 0 先读输入（重要）

1. 读 /input/case.json：数据路径、列名、参数、output_contract（result.json 必须字段，逐项对照补全）。
2. ls /input 看实际文件名。
3. 脚本用绝对路径：技能挂在 /skills/weekly-skill（不在就 ls /skills 找到实际目录），不要用 scripts/... 相对路径。

```bash
python3 scripts/run_pipeline.py --input data.csv --spec work/spec.json --out-dir /app/output \
    --state work/state.json
# 中断后重跑（已完成的步骤会跳过）
python3 scripts/run_pipeline.py --resume --spec work/spec.json --out-dir /app/output --state work/state.json
```

| 步骤 | 做什么 | 产物 | 失败处置 |
|---|---|---|---|
| 1 load | 读 CSV/XLSX，规范化列名 | `work/loaded.csv` | 失败即停，报列名错误 |
| 2 profile | 缺失/唯一值/异常值/重复行 | `work/profile.json` | 数值列非数值 → 记录并跳过 |
| 3 clean | 去重、缺失填充、异常标记 | `cleaned.csv`、`clean_log.json` | 必填列缺失 → 删行并记日志 |
| 4 analyze | 描述统计 + 检验 + 效应量/CI | `work/analysis.json` | 样本不足 → 只描述，标 `partial` |
| 5 visualize | 选图 + SVG 出图 | `chart.svg` | 无可用数值列 → 跳过，记原因 |
| 6 report | 汇总数字、结论、限制 | `report.md` | 模板失败 → 输出最小报告 |

每步写 `state.steps[i] = {"name","status":"success|partial|failed|skipped","outputs":[...],"error":"","started":0,"seconds":0}`。

### 5 运行核查

```bash
python3 scripts/audit_pipeline.py --state work/state.json --report /app/output/report.md \
    --cleaned /app/output/cleaned.csv --out work/audit.json
```

| 检查 | 判据 |
|---|---|
| 步骤完整 | 6 步都有记录（skipped 也算） |
| 状态合法 | 每步 status 取值合法 |
| 报告有数 | 报告里的 n / 关键统计量能在 `analysis.json` 找到 |
| 引用一致 | 报告提到的图/文件真实存在 |
| 失败有说明 | failed/skipped 步骤有 error 或 reason |

### 6 产出

```bash
python3 scripts/make_result.py --case-json /input/case.json --state work/state.json \
    --audit work/audit.json --out /app/output/result.json
```

## 5. 状态与诚实性

- `success`：6 步全成功；`partial`：有 skipped/partial 步骤；`failed`：关键步骤失败
- `pipeline_state.json` 记录每步输入指纹（行数/列数）与耗时
- 不把"描述统计"说成"证明"；不补造缺失的分析结果

## 6. result.json 契约

```json
{
  "case_id": "", "status": "success|partial|failed|stuck",
  "steps": [{"name": "load", "status": "success", "seconds": 0.1, "outputs": ["cleaned.csv"], "error": ""}],
  "rows": {"input": 0, "output": 0},
  "analysis": {"design": "", "tests": [], "descriptive": {}},
  "artifacts": [{"path": "report.md", "kind": "markdown"}, {"path": "chart.svg", "kind": "svg"},
                {"path": "cleaned.csv", "kind": "csv"}, {"path": "pipeline_state.json", "kind": "json"}],
  "unresolved": [{"step": "", "issue": "", "why": "", "suggested_action": ""}],
  "checks": {"steps_complete": {"ok": true, "issues": []},
             "numbers_traceable": {"ok": true, "issues": []},
             "failures_explained": {"ok": true, "issues": []}}
}
```

## 7. 异常处理

| 情况 | 处置 |
|---|---|
| 缺 outcome 列 | load 后检查，`failed` 并写明列名 |
| 分组只有一个水平 | analyze 降级为描述统计，`partial` |
| 无法出图 | 跳过 visualize，`partial`，报告说明 |
| 中途中断 | `--resume` 从 state 继续 |
| 数据为空 | 直接 `failed`，不生成空报告 |

## 8. 目录

```
SKILL.md                       本文件
environment/resources.yaml     资源清单
README.md                      快速开始、状态文件、限制
rules/pipeline_rules.md        步骤契约、状态取值、失败处置
scripts/pipeline_lib.py        步骤实现（profile/clean/analyze/svg/report）
scripts/run_pipeline.py        流水线执行器（断点续跑）
scripts/audit_pipeline.py      运行核查
scripts/make_result.py         result.json
examples/                      最小示例（示意）
```
