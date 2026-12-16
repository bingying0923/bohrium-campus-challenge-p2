# 图中文字修正与中英双语排版 Skill

先读出全部标签，对照纠错表与符号规则改错，再安排字号/换行/避让，只改文字不动图形，最后读回逐条核对。

## 快速开始

```bash
python3 scripts/build_label_map.py --labels work/labels.json --glossary work/glossary.csv \
    --lang bilingual --out work/label_map.json
python3 scripts/plan_layout.py --labels work/label_map.json --out work/layout.json
# （按 layout 生成"只改文字"的编辑提示词，调用生图/编辑模型后读回文字）
python3 scripts/check_labels.py --planned work/label_map.json --readback work/labels_after.json \
    --lang bilingual --out work/label_check.json
python3 scripts/make_result.py --case-json case.json --labels work/label_map.json \
    --layout work/layout.json --check work/label_check.json --out output/result.json
```

## 输入格式

`labels.json`：

```json
{"labels": [{"id": "l1", "text": "线粒体", "box": [40, 20, 120, 30], "region": "top-left"}]}
```

`glossary.csv`：`wrong,right,note`（例如 `ug/L,µg/L,单位符号`）

`readback`（改后读回）：`{"labels": [{"id": "l1", "text": "线粒体"}]}`

## 双语约定

- 中文在上、英文在下；不混排
- 中文 `label_pt`，英文 `label_pt−2`（最小 8pt）
- 只出案例要求的语言，不额外加

## 适用与不适用

- ✅ 改错别字/符号/单位写法；短标签换长标签；做中英双语版本；核对改后文字
- ❌ 重绘整张图、改数据、改科学结论

## 限制

- 本技能不直接生成图片：产出标签清单、排版计划与编辑提示词，由执行任务的 AI 调用生图/编辑模型
- 文字读取依赖视觉模型，模糊文字会标存疑而不是猜
- 换行与高度为经验估算（字符宽度≈0.6×字号），不保证与实际渲染完全一致
- 图形是否被误改需人工/视觉复核后写入记录

## 维护

- 规则在 `rules/text_rules.md`（符号表可继续补）
- 改纠错逻辑改 `scripts/build_label_map.py` 的 `RULES`
- 版本：1.0.0
