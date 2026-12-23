# SUBMISSION — 学术 PPT 生成与编辑（academic-ppt-generate-edit）

## 好任务

学术 PPT 有两类高频需求：从大纲生成初稿，以及在已有 PPT 上做批量修改（改标题/正文、改备注、增删页、调页序）。后者的风险是"一改就把版式弄坏"：重建母版、把文字转成图片、静默跳过没找到的文本。这个任务值得做，因为改稿既要落到文字，又要保版式、留记录。不处理：论文精读、绘图算法、写作润色。

## 好作品

`scripts/build_deck.py` 从 `outline.json` 生成可编辑 .pptx（标题页/内容页、要点 ≤5、来源行、页码、演讲者备注）。`scripts/edit_deck.py` 支持 6 种操作：`replace_text`（在 run 级替换，跨 run 才退回整段并标注）、`set_notes`、`delete_slide`、`add_slide`、`move_slide`、`replace_image`，输出 `edit_log.json`（每条操作、页、命中数、前后文本）。`scripts/audit_deck.py` 做可打开/有标题/无空页/要点长度/备注/编辑落地六项核查；`scripts/make_result.py` 合成 result.json。约束写在 `rules/edit_rules.md`：只改文字 run、不重建版式、未命中的替换必须进 `unresolved`。

## 好效果

自备 3 页大纲生成 `deck0.pptx`，再执行 3 条编辑（第 2 页标题"方法"→"方法与流程"、第 2 页改备注、第 3 页"结果"→"主要结果"）：3 条全部命中（hits=3/3，unresolved=0），复核 blocking=0，`result.json` 为 success。局限：不改 SmartArt/图表内部结构；跨 run 替换会整段重写（格式取首 run）；未在平台的 3 个固定案例上运行，不声称基准分数。


## 第二次提交的改进（同为自备样例实测）

- 生成时可自动缩字号（按文本框宽度/高度估算，最低 11pt），避免长要点溢出
- 生成时支持 image 字段插图片
- SKILL 增加 Step 0：先读 /input/case.json 的 output_contract、用绝对路径 /skills/weekly-skill/scripts/ 调脚本
- 自测：3 页 demo 大纲重新生成成功（3 页），六项核查 0 blocking
