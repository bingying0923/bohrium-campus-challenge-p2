---
name: research-data-visualization
description: 科研数据可视化：先按数据类型与问题选图（比较/分布/相关/组成/时序），再设定编码（颜色、坐标、误差线、样本量），生成带标题、单位、图例与注释的矢量图（SVG，可选 PNG），并检查可读性与发表级导出。当任务要求画科研图表、选图表类型、改图配色标注、生成可发表图形或检查图表是否可读时使用。
version: 1.0.0
---

# 科研数据可视化：先选图，再编码，最后查可读性

图是论据，不是装饰。选图看数据类型与问题；编码看可读性；交付看导出与标注。

## 1. 适用条件

- 输入：表格数据 + 想要回答的问题（比较/分布/趋势/相关/组成）
- 输出：SVG（可选 PNG）图 + 选图理由 + 编码说明 + 可读性检查
- 不适用：实验设计、统计方法创新、论文写作、图像后期美化

## 2. 输入

| 来源 | 说明 |
|---|---|
| `/input/case.json` | `case_id`、数据路径、问题类型、分组/结果列 |
| `/input/*.csv` | 数据 |
| `spec.json`（可选） | `{"chart":"auto|bar|line|scatter|histogram","x":"","y":"","group":"","title":"","xlabel":"","ylabel":"","unit":""}` |

## 3. 输出（必须）

`/app/output/result.json` + `/app/output/chart.svg`（+ `chart.png` 若可） + `/app/output/viz_notes.md`

## 4. 执行流程

### Step 0 先读输入（重要）

1. 读 /input/case.json：数据路径、列名、参数、output_contract（result.json 必须字段，逐项对照补全）。
2. ls /input 看实际文件名。
3. 脚本用绝对路径：技能挂在 /skills/weekly-skill（不在就 ls /skills 找到实际目录），不要用 scripts/... 相对路径。

### Step 1 选图

```bash
python3 scripts/choose_chart.py --input data.csv --spec work/spec.json --out work/choose.json
```

| 问题 | 数据形态 | 图表 |
|---|---|---|
| 比较类别 | 分类 + 数值 | 柱状图（降序） |
| 看分布 | 单数值（可按类分组） | 直方图 / 箱线图（chart=box） |
| 看趋势 | 时间 + 数值 | 折线图 |
| 看相关 | 两个数值 | 散点图（可加拟合线） |
| 看组成 | 部分/整体 | 柱状或堆叠（不用 3D 饼图） |

### Step 2 编码与出图

```bash
python3 scripts/render_chart.py --input data.csv --spec work/spec.json --out /app/output/chart.svg
```

固定编码约定：
- 顺序色板（色盲友好）：`#4C72B0 #DD8452 #55A868 #C44E52 #8172B3`
- 坐标轴必须有标签 + 单位；图例位于右上角外侧；标题一句话说结论
- 误差线（如给出）说明是 SD 还是 SEM；标注样本量 n
- 字号：轴标题 12、刻度 10、标题 14（SVG 用户单位）；线宽 1.5
- 不使用 3D、阴影、渐变填充

### Step 3 可读性核查

```bash
python3 scripts/audit_viz.py --svg /app/output/chart.svg --spec work/spec.json --out work/audit.json
```

| 检查 | 判据 |
|---|---|
| 有标题 | `<text>` 中存在标题 |
| 轴有标签 | x/y 轴标签非空且带单位（或由图注说明） |
| 有图例 | 多系列时存在图例 |
| 刻度 | 有 ≥3 个刻度标签 |
| 色彩 | 使用约定色板，不使用 3D/渐变 |
| 尺寸 | viewBox 宽度 ≥ 600 |
| 可复跑 | `spec + data` 能重新生成同一 SVG |

### Step 4 产出

```bash
python3 scripts/make_result.py --case-json /input/case.json --choose work/choose.json \
    --audit work/audit.json --spec work/spec.json --out /app/output/result.json
```

## 5. 状态与诚实性

- `success` / `partial`（缺单位/样本量等）/ `failed` / `stuck`
- 数据为空或列不存在：报错写明缺哪列，不画空图
- 单位缺失：图上标注 `(unit n/a)` 并在 `unresolved` 说明

## 6. result.json 契约

```json
{
  "case_id": "", "status": "success|partial|failed|stuck",
  "chart": {"type": "bar", "path": "chart.svg", "width": 800, "height": 500,
            "title": "", "xlabel": "", "ylabel": "", "legend": ["A", "B"], "n": 0},
  "reason": [""],
  "encodings": [{"channel": "x", "field": "", "note": ""}],
  "audit": {"title": {"ok": true, "issues": []}, "axis": {"ok": true, "issues": []},
            "legend": {"ok": true, "issues": []}, "colors": {"ok": true, "issues": []},
            "size": {"ok": true, "issues": []}},
  "unresolved": [{"issue": "", "why": "", "suggested_action": ""}],
  "artifacts": [{"path": "chart.svg", "kind": "svg"}, {"path": "viz_notes.md", "kind": "markdown"}]
}
```

## 7. 异常处理

| 情况 | 处置 |
|---|---|
| 无 matplotlib | 用内置纯标准库 SVG 渲染器（本技能自带） |
| 类别太多（>15） | 取 Top 15 或合并为"其他" |
| 数值列是文本 | 提示先清洗（属于数据清洗课题） |
| 缺单位 | 图上写 `(unit n/a)`，`unresolved` 标注 |

## 8. 目录

```
SKILL.md                       本文件
environment/resources.yaml     资源清单
README.md                      快速开始、spec 格式、限制
rules/viz_rules.md             选图、编码、可读性、导出规则
scripts/choose_chart.py        按数据形态与问题选图
scripts/render_chart.py        纯标准库 SVG 出图（bar/line/scatter/histogram）
scripts/audit_viz.py           标题/轴/图例/刻度/色彩/尺寸 核查
scripts/make_result.py         result.json + viz_notes.md
examples/                      最小示例（示意）
```
