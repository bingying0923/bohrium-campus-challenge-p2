# 科研数据可视化 Skill

先按数据形态与问题选图，再设编码（色板、坐标、标注），生成带标题/单位/图例的 SVG，最后检查可读性。

## 快速开始

```bash
python3 scripts/choose_chart.py --input data.csv --spec work/spec.json --out work/choose.json
python3 scripts/render_chart.py --input data.csv --spec work/spec.json --out output/chart.svg
python3 scripts/audit_viz.py --svg output/chart.svg --spec work/spec.json --out work/audit.json
python3 scripts/make_result.py --case-json case.json --choose work/choose.json \
    --audit work/audit.json --spec work/spec.json --out output/result.json
```

产物：`chart.svg`、`viz_notes.md`、`result.json`。

## spec.json

```json
{"chart": "auto", "x": "site", "y": "conc_ugL", "group": "group",
 "question": "比较", "title": "各站点浓度对比",
 "xlabel": "站点", "ylabel": "浓度 (µg/L)", "unit": "µg/L"}
```

- `chart`：`auto / bar / line / scatter / histogram`，`auto` 时按 `question` 与列类型判断
- 缺 `xlabel/ylabel` 时用列名；缺单位时图注写 `unit n/a`

## 支持图表

bar（类别均值）、histogram（自动分箱）、line（按 x 排序，可分组）、scatter（可分组）

## 适用与不适用

- ✅ 组会/论文图：比较、分布、趋势、相关
- ❌ 实验设计、统计推断（配 `research-stats-interpret`）、图像后期美化

## 限制

- **不依赖 matplotlib**：内置纯标准库 SVG 渲染器（800×500，色盲友好色板）
- 只做二维图；不做分面/小提琴/热图
- 类别超过 15 个时按值取前 14 + 其他
- 不输出位图；需要 PNG 时可用 `rsvg-convert`/浏览器导出

## 维护

- 规则在 `rules/viz_rules.md`
- 新增图型：在 `render_chart.py` 加一个分支
- 版本：1.0.0
