# 多步骤数据分析 Agent Skill

把"导入→画像→清洗→统计→出图→报告"编排成可断点续跑、每步留痕的流水线。

## 快速开始

```bash
python3 scripts/run_pipeline.py --input data.csv --spec work/spec.json \
    --out-dir output --state work/state.json
# 中断后重跑：已成功步骤自动跳过
python3 scripts/run_pipeline.py --resume --spec work/spec.json \
    --out-dir output --state work/state.json

python3 scripts/audit_pipeline.py --state work/state.json --out-dir output --out work/audit.json
python3 scripts/make_result.py --case-json case.json --state work/state.json \
    --audit work/audit.json --out output/result.json
```

## spec.json

```json
{"outcome": "score", "group": "group", "design": "two_group",
 "title": "两组分数对比", "xlabel": "组别", "ylabel": "score"}
```

`design`：`two_group` / `multi_group` / `correlation` / `categorical`

## 产物

- `report.md`：报告（描述统计、检验、说明）
- `chart.svg`：柱状图（按分组均值）
- `cleaned.csv`、`clean_log.json`、`analysis.json`
- `pipeline_state.json`：每步状态、耗时、产物、错误
- `result.json`：总结果

## 六步状态

`load / profile / clean / analyze / visualize / report`，取值 `success|partial|failed|skipped`。

## 适用与不适用

- ✅ 端到端小规模数据分析；需要过程可查、可重跑的场景
- ❌ 实验设计、深度学习建模、纯写作

## 限制

- 依赖 `numpy` / `pandas`
- 只支持两组/多组均值比较；相关与分类变量需在 `spec.design` 指定（当前 analyze 实现以比较为主）
- 出图固定为分组均值柱状图（其他图型请用 `research-data-visualization`）
- 不做多重比较校正（单次比较时不受影响）

## 维护

- 步骤契约在 `rules/pipeline_rules.md`
- 新增步骤：在 `run_pipeline.py` 的 `run()` 调用序列里加一步，并更新 `STEP_NAMES`
- 版本：1.0.0
