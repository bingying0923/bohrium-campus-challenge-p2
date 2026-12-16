# 流水线规则

## 一、步骤契约

| 步骤 | 输入 | 输出 | 可跳过 |
|---|---|---|---|
| load | CSV/XLSX | 规范化 DataFrame + 行列数 | 否 |
| profile | DataFrame | profile.json | 否 |
| clean | DataFrame + spec | cleaned.csv、clean_log.json | 否（失败则继续用原表） |
| analyze | cleaned + spec | analysis.json | 否（可降级为描述） |
| visualize | cleaned + spec | chart.svg | 是（无数值列时跳过） |
| report | state.analysis + rows | report.md | 是（降级为最小报告） |

## 二、状态取值

- `success`：产物齐全、结果可复核
- `partial`：降级完成（如样本不足只做描述）
- `failed`：无法完成，必须在 `error` 里写原因
- `skipped`：无可用输入或不需要，必须写原因

## 三、失败处置

- 单步失败不终止全程（除 load）
- 失败/跳过都要在 `unresolved` 记录，写明建议动作
- 断点续跑：`--resume` 跳过已 success 的步骤

## 四、报告要求

1. 写明输入/输出行数
2. 每个数字都能回到 analysis.json
3. 提到文件时，文件必须真实存在
4. 观察性数据不作因果结论
5. 限制与待确认单列一节
