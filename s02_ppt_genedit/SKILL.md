---
name: academic-ppt-generate-edit
description: 学术 PPT 的生成与迭代编辑：把大纲（每页主张/要点/备注）生成可编辑演示稿，或对已有 .pptx 做安全的批量编辑（改标题/正文、换图、增删页、改备注、重排），全程保留原有版式与字体，并输出改动记录与核查结果。当任务要求做组会/答辩幻灯片、修改已有 PPT、把大纲变成幻灯片、或检查页面是否溢出时使用。
version: 1.0.0
---

# 学术 PPT 生成与编辑

两条路径：**从大纲生成**，或**在已有 PPT 上做安全编辑**。都不破坏原有版式：只改文字 run，不重建版式，不把文字转图片。

## 1. 适用条件

- 输入：大纲 JSON（生成）或已有 `.pptx` + 编辑指令（编辑）
- 需要：可继续编辑的 `.pptx`、改动记录、版面核查
- 不适用：论文精读、科研绘图算法、写作润色（相邻课题负责）

## 2. 输入

| 来源 | 说明 |
|---|---|
| `/input/case.json` | `case_id`、模式 `generate`/`edit`、模板路径（可选） |
| `outline.json` | 生成模式：每页 `layout/title/claim/bullets/notes/evidence` |
| `deck.pptx` | 编辑模式：原文件 |
| `edits.json` | 编辑模式：操作列表（见 §4） |

## 3. 输出（必须）

`/app/output/result.json` + `/app/output/deck.pptx` + `/app/output/edit_log.json`

## 4. 执行流程

### Step 0 读输入 + 定脚本路径（重要）

1. 读 `/input/case.json`：模式（generate/edit）、大纲或 deck 路径、模板路径、`output_contract`（result.json 必须字段，逐项对照补全）。
2. 脚本用绝对路径：技能在 `/skills/weekly-skill`（不在就 `ls /skills` 找）；不要用 `scripts/...` 相对路径。

### Step 0b 读题

确认模式、模板、页数上限、是否要求页脚/页码。写 `work/plan.json`。

### Step 1（生成模式）从大纲生成

```bash
python3 scripts/build_deck.py --outline work/outline.json --out /app/output/deck.pptx [--template tpl.pptx]
```

- 页型 `title`（标题页）与 `content`（内容页）；16:9
- 每页：标题、主张、≤5 条要点、来源行、页码、演讲者备注
- 有模板时沿用其 16:9 尺寸与母版；无模板用默认深红/金版式

### Step 1（编辑模式）执行编辑操作

```bash
python3 scripts/edit_deck.py --deck input.pptx --edits work/edits.json --out /app/output/deck.pptx
```

支持的操作（全部**保留 run 级格式**）：

| op | 参数 | 说明 |
|---|---|---|
| `replace_text` | `old`、`new`、`page`（可选） | 在指定页/全篇替换文字（在 run 内替换，不改段落格式） |
| `set_notes` | `page`、`text` | 改演讲者备注 |
| `delete_slide` | `page` | 删页（保留其余页顺序） |
| `add_slide` | `after`、`layout`、`title`、`claim`、`bullets`、`notes` | 新增页 |
| `move_slide` | `from`、`to` | 调整页序 |
| `replace_image` | `page`、`shape`、`path` | 替换图片（保留位置尺寸） |

### Step 2 核查

```bash
python3 scripts/audit_deck.py --deck /app/output/deck.pptx --outline work/outline.json \
    --edits work/edits.json --out work/audit.json
```

| 检查 | 判据 |
|---|---|
| 可打开 | python-pptx 能重新打开，页数与预期一致 |
| 有标题 | 每页有非空标题 |
| 无空页 | 每页至少有一个非空文本或图片 |
| 要点长度 | 每条 ≤60 字符（防止溢出） |
| 备注 | 每页有 notes（若要求） |
| 编辑落地 | 每个 `replace_text` 的 `new` 都能在目标页找到（删除类操作除外） |

### Step 3 产出

```bash
python3 scripts/make_result.py --case-json /input/case.json --deck /app/output/deck.pptx \
    --audit work/audit.json --outline work/outline.json --out /app/output/result.json
```

## 5. 状态与诚实性

- `status`：`success`（核查全过）/ `partial`（有告警）/ `failed` / `stuck`
- `edit_log.json` 逐条记录：操作、页、命中数、前/后文本
- 未命中的 `replace_text` 必须写进 `unresolved`，不静默跳过

## 6. result.json 契约

```json
{
  "case_id": "",
  "status": "success|partial|failed|stuck",
  "mode": "generate|edit",
  "deck": "deck.pptx",
  "slide_count": 0,
  "slides": [{"index": 1, "title": "", "bullet_count": 0, "has_notes": true}],
  "edits_applied": [{"op": "", "page": 1, "hits": 1, "before": "", "after": ""}],
  "checks": {"open": {"ok": true, "issues": []}, "titles": {"ok": true, "issues": []},
             "empty": {"ok": true, "issues": []}, "length": {"ok": true, "issues": []},
             "notes": {"ok": true, "issues": []}, "edits": {"ok": true, "issues": []}},
  "unresolved": [{"op": "", "page": 0, "issue": "", "why": "", "suggested_action": ""}],
  "artifacts": [{"path": "deck.pptx", "kind": "pptx"},
                {"path": "edit_log.json", "kind": "json"}]
}
```

## 7. 异常处理

| 情况 | 处置 |
|---|---|
| 原 PPT 用 SmartArt/图表 | 不改其结构，只改文本；记 `unresolved` |
| 找不到要替换的文本 | 记 `hits=0`，进 `unresolved`，不报错中断 |
| 页数超限 | 合并次要页，`partial` |
| 模板打不开 | 用默认版式，说明"未套模板" |
| 字体缺失 | 用通用字体（微软雅黑/宋体）并在 `unresolved` 说明 |

## 8. 目录

```
SKILL.md                       本文件
environment/resources.yaml     资源清单
README.md                      快速开始与限制
rules/edit_rules.md            编辑约束与版面规则
scripts/build_deck.py          大纲 → .pptx
scripts/edit_deck.py           对已有 .pptx 的安全编辑
scripts/audit_deck.py          六项核查
scripts/make_result.py         合成 result.json
examples/                      最小示例（示意）
```
