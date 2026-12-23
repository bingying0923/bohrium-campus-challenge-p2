# SUBMISSION — 统计分析与结果解读（research-stats-interpret）

## 好任务

统计报告最容易出的问题不是算错，而是"选错检验、只报 p 值、过度解读"。这个任务值得做，因为要求可检查：检验与设计匹配、报告效应量与 95% 置信区间、多次比较有校正、观察性数据不写因果。不处理：实验设计、样本量估算、论文写作。

## 好作品

`scripts/describe.py` 分组描述统计（n/均值/标准差/中位数/IQR/偏度）；`scripts/infer.py` 按设计自动选检验：两组在 n≥30 且 |skew|<1 时用 Welch t（Cohen's d + bootstrap 95% CI），否则 Mann-Whitney U（秩二列相关）；多组用单因素 ANOVA（η²）；相关用 Pearson r（Fisher z 区间）；分类用 χ²（Cramér's V）；多次比较给 Bonferroni 校正；`scripts/interpret.py` 生成 result.json、stats_report.md、analysis.json，附限制说明。p 值由自带的 `scripts/stats_core.py` 计算（不完全 Beta/Gamma 函数），**不依赖 scipy**。规则在 `rules/stats_rules.md`。

## 好效果

自备示例：两组各 8 个观测。因样本量 <30 自动改用 Mann-Whitney：U=64，p=0.000778，秩二列相关 -1.0；描述统计 A 组 n=8 均值 12.06、B 组 n=8 均值 9.93；result.json success。局限：不做事后两两检验（只做校正）；不做正态性检验（样本量+偏度 heuristic）；小样本结论外推需谨慎；未在平台固定案例上运行。


## 第二次提交的改进（同为自备样例实测）

- 新增 design=paired（配对 t，Cohen's dz，t 区间）与 design=proportion（两比例 z，Cohen's h，Wald 区间）
- 多重比较同时给 Bonferroni 与 Holm 校正
- 描述统计每组增加均值 95% CI；stats_core 增加 t 临界值 t_crit
- SKILL 增加 Step 0（读 case.json / output_contract / 绝对路径）
- 自测：两组示例仍走 Mann-Whitney（U=64，p=0.000778）；配对示例 n=6 得 t 检验 p=0.1967；两比例示例 z 检验 p=0.1967
