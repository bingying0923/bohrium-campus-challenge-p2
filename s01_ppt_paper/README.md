# 论文转学术 PPT Skill

把一篇论文变成"一页一个主张、一页一个证据"的学术汇报 PPT：先建论文地图，再定每页主张与证据锚点，生成可编辑 `.pptx` 并写入讲稿备注，最后自动核查图表编号、数值、长度。

## 快速开始

```bash
# 1) 论文地图：章节、段落锚点、图表题注、数值
python3 scripts/paper_map.py --input paper.pdf --out work/paper_map.json

# 2) 页结构建议（生成后按论文主线手工调整主张/要点）
python3 scripts/plan_slides.py --map work/paper_map.json --out work/plan.json --max-slides 12

# 3) 生成 PPT（可带模板）
python3 scripts/build_deck.py --plan work/plan.json --out output/deck.pptx [--template tpl.pptx]

# 4) 核查
python3 scripts/audit_deck.py --plan work/plan.json --map work/paper_map.json \
    --deck output/deck.pptx --out work/audit.json

# 5) 产出
python3 scripts/make_result.py --case-json case.json --map work/paper_map.json \
    --plan work/plan.json --audit work/audit.json --out output/result.json
```

产物：`deck.pptx`、`outline.md`、`evidence_map.csv`、`result.json`。

## 输入格式

- 论文：PDF / Markdown / 纯文本（扫描件需先 OCR）
- 模板（可选）：`.pptx`；有则沿用其母版与配色
- 页数上限：默认 12 页

## 六项核查

| 检查 | 判据 |
|---|---|
| 证据存在 | 每页 evidence 锚点在图/表/段中找得到 |
| 数值一致 | 页面数字能在论文数值表中找到 |
| 图表编号 | Figure N / Table N 与题注一致 |
| 长度 | 每页 ≤5 条要点、每条 ≤22 字、页数 ≤ 上限 |
| 备注 | 每页有 notes，且不与页面文字重复 |
| 可打开 | python-pptx 重新打开核对页数 |

## 适用与不适用

- ✅ 组会汇报、答辩 PPT、会议报告；任何"每页内容要能回到原文"的场合
- ❌ 营销/创意演示；❌ 没有原文可核对的素材

## 限制

- `plan_slides.py` 给的是**建议骨架**（主张取原文首句），正式汇报前需要按论文贡献重排页序
- 论文里的图片不会被自动插入（只保留图号引用）；如需配图，后续按 `evidence` 锚点手工补
- 公式为图片时只记位置，不转写数值
- 默认版式是最简版（标题/主张/要点/证据行），套模板时会沿用母版但仍是自绘文本框

## 维护

- 页级规则集中在 `rules/slide_rules.md`
- 改版式改 `build_deck.py`；改核查口径改 `audit_deck.py`
- 版本：1.0.0
