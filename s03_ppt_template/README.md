# 学术 PPT 模板与格式适配 Skill

把内容套进指定 PPT 模板：先读模板的母版/版式/占位符/主题，再往占位符里填内容，最后核查"模板是否被真实套用、占位符是否齐、文字是否溢出"。

## 快速开始

```bash
python3 scripts/inspect_template.py --template template.pptx --out work/tmap.json
python3 scripts/apply_template.py --template template.pptx --content work/content.json --out output/deck.pptx
python3 scripts/audit_template.py --template template.pptx --deck output/deck.pptx \
    --content work/content.json --out work/audit.json
python3 scripts/make_result.py --case-json case.json --template-map work/tmap.json \
    --content work/content.json --audit work/audit.json --out output/result.json
```

产物：`deck.pptx`、`fit_report.md`、`result.json`。

## 输入格式

`content.json`：

```json
{"title": "汇报题目", "subtitle": "组会汇报",
 "slides": [{"title": "研究背景", "bullets": ["要点1", "要点2"], "notes": "讲解备注"}]}
```

## 六项核查

| 检查 | 判据 |
|---|---|
| 模板继承 | 每页版式来自模板版式集合 |
| 占位符 | 标题/正文写在占位符中 |
| 主题保留 | 不硬编码覆盖主题字体/配色 |
| 溢出 | 文本估算高度不超过占位符高度 |
| 页脚 | 模板带页脚时输出保留 |
| 页数 | 与内容一致 |

## 适用与不适用

- ✅ 按单位/会议模板做 PPT；把已有内容迁进模板；检查版式合规
- ❌ 没有模板的从零设计（用 `academic-ppt-generate-edit`）

## 限制

- 依赖 `python-pptx`
- 只填标题/正文占位符；图表、图片占位符不自动填素材
- 模板示例页会被清空（母版/版式/主题保留）
- 溢出判断是按字符数估算，不是真实排版引擎

## 维护

- 规则在 `rules/template_rules.md`
- 新增占位符类型：在 `apply_template.py` 里加一个处理分支
- 版本：1.0.0
