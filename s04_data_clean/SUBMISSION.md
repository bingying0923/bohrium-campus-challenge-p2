# SUBMISSION — 科研数据清洗与处理（research-data-cleaning）

## 好任务

科研表格最常见的问题是缺失、异常、重复、单位不一、格式混乱。清洗的风险是"洗得没记录"：删了行不知道删了多少、填了缺失不知道填了什么值、换算单位没留因子。这个任务值得做，因为它要求每个字段有规则、每个动作有记录、清洗后能直接支撑下游统计。不处理：统计推断（另题）。

## 好作品

`scripts/profile_data.py` 字段画像（类型、缺失数/率、唯一值、数值 min/max/中位数、IQR 异常值、重复行）；`scripts/clean_data.py` 按 `rules.json` 执行：去重、缺失（drop/median/mean/mode，填充加 `__imputed` 标记列）、异常值（IQR 只标记 `__outlier`，不改值）、单位换算（记录因子与目标单位）、类别归一（strip/lower/category_map）；`scripts/audit_clean.py` 六项核查（必填列完整、无重复行、变化字段有记录、数值可解析、单位一致、行数守恒）；`scripts/make_result.py` 出 result.json + quality_report.md。口径在 `rules/cleaning_rules.md`，缺省规则写在 SKILL.md。

## 好效果

自备 15 行示例（含 1 行重复、age/conc 缺失、1 个 9.99 异常值、mg/L 单位）：清洗后 14 行（去重 1 行），age 用中位数填充并标记、conc_mgL 中位数填充并换算 ×1000 为 µg/L、异常值只标记；六项核查 blocking=0。另修过一处误报：规则存在但该列本无缺失时不再报"无处理记录"。局限：不做统计推断；缺失率 >50% 的列不建议填充；单位只按显式规则换算、不自动猜；未在平台固定案例上运行。


## 第二次提交的改进（同为自备样例实测）

- 新增宽松数值解析 loose_numeric：从 "12.3 mg/L" 这类文本里抽出数字并记录转换/失败数（规则 numeric: true）
- 异常值新增 outliers: winsorize（IQR 截尾，保留原列加 __orig，记上下界与影响行数）
- SKILL 增加 Step 0（读 case.json / output_contract / 绝对路径）
- 自测：15 行示例清洗后 14 行，六项核查 0 blocking；改动后日志记录 4 条规则
