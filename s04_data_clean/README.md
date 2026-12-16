# 科研数据清洗与处理 Skill

先画像、再定规则、再清洗、最后按字段核对——每一步都有记录。

## 快速开始

```bash
python3 scripts/profile_data.py --input data.csv --out work/profile.json --key id
python3 scripts/clean_data.py --input data.csv --profile work/profile.json \
    --rules work/rules.json --out output/cleaned.csv
python3 scripts/audit_clean.py --profile work/profile.json --cleaned output/cleaned.csv \
    --log output/clean_log.json --rules work/rules.json --out work/audit.json
python3 scripts/make_result.py --case-json case.json --profile work/profile.json \
    --log output/clean_log.json --audit work/audit.json --out output/result.json
```

产物：`cleaned.csv`、`clean_log.json`、`quality_report.md`、`result.json`。

## rules.json 格式

```json
{
  "key": "id",
  "required": ["id", "age"],
  "drop_duplicates": true,
  "columns": {
    "age": {"missing": "median", "outliers": "flag"},
    "site": {"missing": "mode", "strip": true, "lower": true},
    "conc_mgL": {"missing": "drop",
                 "unit": {"from": "mg/L", "to": "µg/L", "factor": 1000}}
  }
}
```

缺省规则：去重；必填列缺失删行；数值列中位数填充、文本列众数填充（都加 `__imputed` 标记列）；异常值只标记（`__outlier`）。

## 六项核查

| 检查 | 判据 |
|---|---|
| 必填列完整 | 必填列缺失 = 0 |
| 重复行 | 无完全重复行 |
| 处理有记录 | 缺失/异常/单位字段都能在日志里找到 |
| 数值可解析 | 数值列没有混入文本 |
| 单位一致 | 同列单位唯一、不重复换算 |
| 行数守恒 | 输入 − 删除 = 输出 |

## 适用与不适用

- ✅ 实验/问卷/临床/测序表格的清洗与质量报告
- ❌ 图像、文本、原始信号等非表格数据

## 限制

- 依赖 `pandas`（读 `.xlsx` 还需 `openpyxl`）
- 不做统计推断（属于"统计分析与结果解读"课题）
- 缺失率 > 50% 的列不建议填充，会在报告里标注
- 单位换算只按显式规则执行，不自动猜

## 维护

- 口径在 `rules/cleaning_rules.md`
- 新增规则：在 `clean_data.py` 的 `missing` 分支加一种 mode，并在 `audit_clean.py` 加对应核查
- 版本：1.0.0
