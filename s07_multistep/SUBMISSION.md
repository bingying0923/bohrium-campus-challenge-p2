# SUBMISSION — 多步骤数据分析 Agent（multistep-data-analysis-agent）

## 好任务

端到端分析（导入→画像→清洗→统计→出图→报告）常被写成一个大脚本：中途失败全盘重来、哪步做了什么查不到、报告里的数字对不上中间结果。这个任务值得做，因为它要求过程可审计、可续跑、失败有说明。不处理：实验设计、深度学习建模。

## 好作品

`scripts/pipeline_lib.py` 实现 6 步；`scripts/run_pipeline.py` 是执行器：每步记录 status/seconds/outputs/error 到 state，`--resume` 跳过已 success 步骤；load 失败终止，其余步骤失败不拖垮全程（analyze 可降级为描述、visualize 可跳过）；`scripts/audit_pipeline.py` 查步骤完整、状态合法、失败/跳过有原因、报告数字可回溯；`scripts/make_result.py` 出 result.json；`scripts/stats_core.py` 提供不依赖 scipy 的 p 值计算。契约在 `rules/pipeline_rules.md`：状态取值 success/partial/failed/skipped 及各自义务。

## 好效果

自备 16 行两组数据（outcome=score，group=group，design=two_group）跑全流程：6 步全部 success（load 0.0s、profile 0.02s、clean 0.01s、analyze 0.24s、visualize 0.01s、report 0.0s），产出 report.md / chart.svg / cleaned.csv / analysis.json / pipeline_state.json；Welch t=15.5823、p≈0（<1e-6）、Cohen's d=7.79；audit blocking=0。局限：出图固定为分组均值柱状图；analyze 以两组/多组比较为主；不做多重比较校正；未在平台固定案例上运行。


## 第二次提交的改进（同为自备样例实测）

- analyze 新增 design=correlation（Pearson r + p）与 design=categorical（列联表 χ²）
- SKILL 增加 Step 0（读 case.json / output_contract / 绝对路径）
- 自测：16 行两组示例 6 步全 success（Welch t=15.58，d=7.79）；改动后重跑通过
