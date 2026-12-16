---
name: figure-text-fix-bilingual
description: 科研图标签的文字修正与中英双语排版：先读出图内全部标签，对照纠错表与符号/单位规范改错（拼写、缺失符号、单位写法、大小写、空格），再为长标签与双语版本安排字号阶梯、换行与避让位置，生成只改文字、不动图形的编辑提示词，最后逐条核对文字是否准确、语言版本是否符合要求、是否遮挡图形。当任务要求改正图中错别字/符号、把标签改成长标签、做中英双语图或核对图内文字时使用。
version: 1.0.0
---

# 图中文字修正与中英双语排版

只改文字，不动图形。改前先建"标签清单"，改后逐条核对。

## 1. 适用条件

- 输入：带文字标签的科研图 + 纠错表/中英对照表（可选）+ 目标语言要求（zh/en/bilingual）
- 输出：修正后的图（由执行 AI 调用生图/编辑模型生成）+ `label_map.json` + `label_check.json` + `result.json`
- 不处理：重绘整张图、改数据、重做科学内容

## 2. 输入

| 来源 | 说明 |
|---|---|
| `/input/case.json` | `case_id`、图片路径、目标语言、纠错表路径 |
| `glossary.csv` | `wrong,right,note`（可选） |
| `labels.json` | 读出的标签清单：`{"labels":[{"id":"l1","text":"…","box":[x,y,w,h],"region":"…"}]}` |

## 3. 输出（必须）

`/app/output/result.json` + 修正后的图 + `/app/output/labels_after.json`（改后读回） + `/app/output/label_check.json`

## 4. 执行流程

### Step 1 读标签

让具备视觉能力的模型逐个读出图中文字，登记 `id / text / box / region`。**不认识的符号按原样记录**，不要替它猜。

### Step 2 对照纠错

```bash
python3 scripts/build_label_map.py --labels work/labels.json --glossary work/glossary.csv \
    --lang bilingual --out work/label_map.json
```

规则：先查纠错表精确匹配；再按 `rules/text_rules.md` 检查符号（µ、×、°C、±、≥）、单位写法（数值与单位之间一个空格，% 与 ° 除外）、大小写、重复空格。每条改动写进 `changes`；查不到依据的存疑项进 `unresolved`，不擅自改。

### Step 3 排版计划

```bash
python3 scripts/plan_layout.py --labels work/label_map.json --out work/layout.json
```

- 长标签/双语：按标签框宽度算每行字符数，必要时换行
- 字号阶梯：双语时中文 `label_pt`、英文 `label_pt-2`；单语沿用原字号
- 行数增加时优先向空白方向扩展，不压图形；有重叠风险的标出来
- 双语顺序：中文在上、英文在下；不混排在同行

### Step 4 编辑（生成提示词）

只允许"替换指定区域的文字"：
- 指明要改的标签 id、原文、改后文本
- 明确"除这些标签外，其余图形、线条、颜色、箭头保持不变"
- 双语版本给出两行文字与字号
- 不允许重绘对象、改数值、改颜色

### Step 5 核对

生成后重新读出图中文字，写入 `labels_after.json`，再比对：

```bash
python3 scripts/check_labels.py --planned work/label_map.json --readback work/labels_after.json \
    --lang bilingual --out work/label_check.json
```

| 检查 | 判据 |
|---|---|
| 文字准确 | 每个 id 的读回文本与规划文本完全一致（含符号、单位） |
| 完整 | 计划内的标签都出现了，无遗漏 |
| 语言版本 | 目标语言的每一行都在；不出现未要求的语言 |
| 图形未动 | 非目标区域未被修改（人工/视觉复核后写入记录） |

## 5. 状态与诚实性

- `success` / `partial`（个别标签未改对或需人工确认）/ `failed` / `stuck`
- 读回文本以"实际看到的"为准，不按"应该改成什么"填
- 存疑不猜：`unresolved` 里写清是哪个标签、疑点是什么

## 6. result.json 契约

```json
{
  "case_id": "", "status": "success|partial|failed|stuck",
  "lang": "zh|en|bilingual",
  "labels": [{"id": "l1", "before": "", "after": "", "changed": true, "reason": "glossary|rule|layout"}],
  "layout": {"font_plan": {"zh_pt": 12, "en_pt": 10}, "wrapped": 2, "overlap_risks": []},
  "checks": {"accuracy": {"ok": true, "issues": []}, "completeness": {"ok": true, "issues": []},
             "language": {"ok": true, "issues": []}, "untouched": {"ok": true, "issues": []}},
  "unresolved": [{"label": "", "issue": "", "why": "", "suggested_action": ""}],
  "artifacts": [{"path": "labels_after.json", "kind": "json"}, {"path": "label_check.json", "kind": "json"}]
}
```

## 7. 异常处理

| 情况 | 处置 |
|---|---|
| 图内文字模糊 | 标为存疑，不猜；请人确认或补拍 |
| 符号是图片 | 记 `unresolved`，不转写 |
| 改后文字放不下 | 加行或降字号（不低于 8pt），仍不行则缩写并在记录里说明 |
| 双语只要求一种语言 | 严格只出要求的语言，不额外加 |
| 纠错表与规范冲突 | 以纠错表为准，并在 `changes.reason` 写明 |

## 8. 目录

```
SKILL.md                       本文件
environment/resources.yaml     资源清单
README.md                      快速开始与限制
rules/text_rules.md            符号/单位/大小写/空格规则 + 双语排版约定
scripts/build_label_map.py     纠错：查表 + 规则检查
scripts/plan_layout.py         字号阶梯、换行、重叠风险
scripts/check_labels.py        改后读回逐条核对
scripts/make_result.py         合成 result.json
examples/                      最小示例（示意）
```
