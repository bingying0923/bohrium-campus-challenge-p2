# SUBMISSION — 科研数据可视化（research-data-visualization）

## 好任务

科研图的问题常常是"选错图 + 缺标注"：类别比较用了饼图、坐标轴没单位、多系列没图例、颜色不友好。这个任务值得做，因为可读性可以逐项检查，而且出图要能被别人复跑。不处理：实验设计、统计推断、图像后期美化。

## 好作品

`scripts/choose_chart.py` 按问题与列类型选图（比较→柱状、分布→直方、趋势→折线、相关→散点）并给理由；`scripts/render_chart.py` 是**纯标准库 SVG 渲染器**（不依赖 matplotlib），支持 bar/histogram/line/scatter，自动刻度、坐标轴标签、标题、图例、色盲友好色板（#4C72B0/#DD8452/#55A868/#C44E52/#8172B3）；`scripts/audit_viz.py` 查标题、轴标签/单位、图例、刻度≥3、色板、画布宽度、是否用了渐变/3D；`scripts/make_result.py` 出 result.json + viz_notes.md。规则在 `rules/viz_rules.md`，`spec.json` 可指定 chart/x/y/group/title/label/unit。

## 好效果

自备 4 站点浓度数据 + question=比较：自动选 bar，生成 800×500 SVG（标题、站点轴、浓度 µg/L 纵轴、5 个刻度），audit blocking=0，result.json success。验证过 `chart=auto` 时按列类型判断（类别 x + 数值 y → bar），也修过 render 里自动模式误走折线分支的问题。局限：只做二维单图（不分面、不热图、不小提琴）；类别 >15 取前 14+其他；不出 PNG（可用外部工具转）；未在平台固定案例上运行。


## 第二次提交的改进（同为自备样例实测）

- 新增箱线图（chart=box：IQR 箱体、中位数线、须线），看分布时可分组
- SKILL 增加 Step 0（读 case.json / output_contract / 绝对路径）
- 自测：4 站点浓度示例用 box 生成 800×500 SVG，audit 0 blocking
