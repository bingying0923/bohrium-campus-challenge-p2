# SUBMISSION — 论文转学术 PPT（paper-to-academic-ppt）

## 好任务

把一篇论文转成"页级主张 + 证据锚点"的学术汇报 PPT，是组会、答辩、会议报告每周都会遇到的事。常见失败不是"生成不出幻灯片"，而是把段落切块贴进页面：主线丢失、图表编号与正文错位、数值与单位被改写、示意图被当成实验数据、长句溢出、模板被覆盖、备注缺失。这个任务值得做，因为它有明确的"做对/做错"判据：每页能否回溯到论文的图、表、章节。不处理：论文精读结论的生成、绘图美化、写作润色。

## 好作品

入口 `SKILL.md` 定义流程：`scripts/paper_map.py`（论文地图：段落锚点 pNNN、图表题注、数值单位）→ `scripts/plan_slides.py`（页结构：标题页/背景/方法/结果/局限/结论，主张取原文句）→ `scripts/build_deck.py`（生成 16:9 .pptx，写演讲者备注；缺 python-pptx 时走内置纯标准库回退）→ `scripts/audit_deck.py`（证据锚点、数值一致、图表编号、长度、备注、可打开 六项核查）→ `scripts/make_result.py`（result.json + outline.md + evidence_map.csv）。规则集中在 `rules/slide_rules.md`，结构 schema 在 `templates/`。换一篇论文只需重跑 5 条命令；主张与要点可在 `plan.json` 上手改后重建。

## 好效果

用自备的最小示例论文（8 个段落、1 个图题注、1 个表题注、12 个带单位数值）实测：抽出 9 段、1 图、1 表、12 个数值；生成 8 页 PPT；六项核查 blocking=0，`result.json` 为 success。也验证过无 python-pptx 时的纯标准库回退路径（脚本内置）。局限：不自动插图（只保留图号引用）；`plan_slides.py` 给的是建议骨架，正式汇报前需按论文贡献重排页序；未在平台的 3 个固定案例上运行过，不声称基准分数。
