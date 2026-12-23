---
name: academic-ppt-template-fit
description: 把论文/汇报内容套进指定 PPT 模板：先读模板的母版、版式、占位符、主题字体与配色，再按占位符填标题/正文/页脚，字号按占位符约束自适应，最后核查"模板是否被真实套用、占位符是否齐、文字是否溢出、主题色字体是否被覆盖"。当任务要求"按单位/会议模板做 PPT""把内容迁进模板""检查版式合规"时使用。
version: 1.0.0
---

# 学术 PPT 模板与格式适配

模板不是背景图，是**母版 + 版式 + 占位符 + 主题**。这个技能先读模板，再往占位符里填内容，最后证明"确实套了模板"。

## 1. 适用条件

- 输入：一份内容（JSON/论文要点）+ 一份 `.pptx` 模板
- 需要：套模板后的可编辑 PPT + 版式合规核查
- 不适用：没有模板的从零设计（用 `academic-ppt-generate-edit`）

## 2. 输入

| 来源 | 说明 |
|---|---|
| `/input/case.json` | `case_id`、模板路径、内容路径、页数上限 |
| `template.pptx` | 模板（母版/版式/占位符/主题） |
| `content.json` | 标题、副标题、每页标题/要点/备注 |

## 3. 输出（必须）

`/app/output/result.json` + `/app/output/deck.pptx` + `/app/output/fit_report.md`

## 4. 执行流程

### Step 0 先读输入（重要）

1. 读 `/input/case.json`：`case_id`、模板路径、内容路径、`output_contract`（result.json 必须包含的字段，**逐字段对照补全**）。
2. `ls /input` 看实际文件名。
3. 脚本用绝对路径调用（技能挂载在 `/skills/weekly-skill`；不在就 `ls /skills` 找到实际目录），不要用 `scripts/...` 相对路径。

```bash
python3 /skills/weekly-skill/scripts/inspect_template.py --template /input/template.pptx --out work/tmap.json
```

### Step 1 读模板

```bash
python3 scripts/inspect_template.py --template template.pptx --out work/template_map.json
```

输出：页尺寸、母版数、版式列表（名称 + 占位符类型/名称）、主题字体（major/minor）、主题色、页脚占位符。

### Step 2 套模板填内容

```bash
python3 scripts/apply_template.py --template template.pptx --content work/content.json \
    --out /app/output/deck.pptx
```

规则：
- 标题页用「标题幻灯片」版式；内容页用「标题和内容」版式；找不到则退回空白版式 + 自绘文本框（记 `unresolved`）
- 标题/正文写进**占位符**，不新建文本框
- 字号：标题 ≤ 占位符默认字号；要点 ≤ 20pt；超长自动降 2pt，最低 14pt
- 每条要点 ≤ 40 字；超长截断并在 `unresolved` 记录
- 保留模板的页脚/页码占位符；不覆盖主题字体与主题色

### Step 3 核查

```bash
python3 scripts/audit_template.py --template template.pptx --deck /app/output/deck.pptx \
    --content work/content.json --out work/audit.json
```

| 检查 | 判据 |
|---|---|
| 模板继承 | 每个 slide 的 layout 来自模板版式集合 |
| 占位符使用 | 标题/正文写在占位符里（不是新增文本框） |
| 主题一致 | 页面文字未硬编码覆盖主题字体/色（或与主题同色） |
| 溢出 | 文本估算高度 ≤ 占位符高度 |
| 页脚 | 模板有页脚时，输出也保留 |
| 页数 | ≤ 上限 |

### Step 4 产出

```bash
python3 scripts/make_result.py --case-json /input/case.json --template-map work/template_map.json \
    --content work/content.json --audit work/audit.json --out /app/output/result.json
```

## 5. 状态与诚实性

- `success` / `partial`（模板缺版式或占位符不足）/ `failed` / `stuck`
- 套不上模板的页写进 `unresolved`，不悄悄改用默认版式

## 6. result.json 契约

```json
{
  "case_id": "", "status": "success|partial|failed|stuck",
  "template": {"slide_size": "13.333x7.5", "layouts": ["Title Slide", "Title and Content"],
               "fonts": {"major": "", "minor": ""}, "colors": {"accent1": ""}},
  "deck": "deck.pptx", "slide_count": 0,
  "slides": [{"index": 1, "layout": "", "title_placeholder": true, "body_placeholder": true}],
  "checks": {"template_inherited": {"ok": true, "issues": []},
             "placeholders": {"ok": true, "issues": []},
             "theme_preserved": {"ok": true, "issues": []},
             "overflow": {"ok": true, "issues": []},
             "footer": {"ok": true, "issues": []}},
  "unresolved": [{"page": 0, "issue": "", "why": "", "suggested_action": ""}],
  "artifacts": [{"path": "deck.pptx", "kind": "pptx"}, {"path": "fit_report.md", "kind": "markdown"}]
}
```

## 7. 异常处理

| 情况 | 处置 |
|---|---|
| 模板无"标题和内容"版式 | 用空白版式 + 自绘文本框，`unresolved` 说明 |
| 占位符数量不足 | 只填能填的，其余进备注 |
| 模板带母版图片/Logo | 不删不改；正文避让 |
| 页脚字段是图片 | 保留原样 |
| 字体在目标机缺失 | 用主题字体，不硬编码 |

## 8. 目录

```
SKILL.md                       本文件
environment/resources.yaml     资源清单
README.md                      快速开始与限制
rules/template_rules.md        占位符填写/字号/页脚规则
scripts/inspect_template.py    读母版/版式/占位符/主题
scripts/apply_template.py      套模板填内容
scripts/audit_template.py      六项合规核查
scripts/make_result.py         合成 result.json + fit_report.md
examples/                      最小示例（示意）
```
