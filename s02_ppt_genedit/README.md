# 学术 PPT 生成与编辑 Skill

把大纲变成可编辑 PPT，或对已有 PPT 做安全编辑，并留下改动记录与核查结果。

## 快速开始

```bash
# 生成
python3 scripts/build_deck.py --outline work/outline.json --out output/deck.pptx

# 编辑（保留原版式）
python3 scripts/edit_deck.py --deck input.pptx --edits work/edits.json --out output/deck.pptx

# 核查
python3 scripts/audit_deck.py --deck output/deck.pptx --outline work/outline.json \
    --edits work/edits.json --out work/audit.json

# 产出
python3 scripts/make_result.py --case-json case.json --deck output/deck.pptx \
    --audit work/audit.json --outline work/outline.json --edits work/edits.json --out output/result.json
```

## 输入格式

大纲 `outline.json`：

```json
{"slides": [
  {"layout": "title", "title": "论文题目", "claim": "", "bullets": [], "notes": "开场"},
  {"layout": "content", "title": "方法", "claim": "一句话主张", "bullets": ["要点1", "要点2"], "notes": "讲解"}
]}
```

编辑 `edits.json`：

```json
{"edits": [
  {"op": "replace_text", "page": 2, "old": "旧", "new": "新"},
  {"op": "set_notes", "page": 2, "text": "备注"},
  {"op": "add_slide", "after": 2, "layout": "content", "title": "T", "claim": "C", "bullets": ["a"], "notes": "N"},
  {"op": "delete_slide", "page": 5},
  {"op": "move_slide", "from": 3, "to": 1}
]}
```

## 六项核查

| 检查 | 判据 |
|---|---|
| 可打开 | python-pptx 能打开，页数与预期一致 |
| 有标题 | 每页有非空标题 |
| 无空页 | 每页至少一个非空文本或图片 |
| 要点长度 | 每条 ≤60 字符 |
| 备注 | 每页有演讲者备注 |
| 编辑落地 | 替换后的新文本能在 PPT 中找到 |

## 适用与不适用

- ✅ 组会/答辩 PPT 初稿；改已有 PPT 的标题、正文、备注、页序
- ❌ 论文精读、绘图算法、文字润色

## 限制

- 依赖 `python-pptx`（不可用时无法生成/编辑，会在 `unresolved` 说明）
- 不改 SmartArt、图表内部结构；跨 run 替换会按整段重写（格式取首 run）
- 默认版式为最简版（标题/主张/要点/证据/页码）

## 维护

- 编辑约束在 `rules/edit_rules.md`
- 新增操作：在 `edit_deck.py` 的分支里加一个 `op`，并在 `audit_deck.py` 增加对应核查
- 版本：1.0.0
