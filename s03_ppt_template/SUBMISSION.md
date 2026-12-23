# SUBMISSION — 学术 PPT 模板与格式适配（academic-ppt-template-fit）

## 好任务

单位、会议、学院常常给一份固定模板，要求"按这个版式做"。常见错误是直接覆盖模板配色/字体、把内容贴成图片、套不上模板却不说。这个任务值得做，因为"是否真的套了模板"可以查：版式来自模板集合、内容写在占位符里、主题字体与配色未被覆盖、页脚保留。不处理：没有模板时的从零设计。

## 好作品

四步：`scripts/inspect_template.py` 读页尺寸、版式列表（占位符类型/名称）、主题字体与配色；`scripts/apply_template.py` 先清空模板自带示例页（保留母版/版式/主题），标题页用 Title Slide 版式、内容页用 Title and Content 版式，标题/正文/备注写进占位符，找不到占位符时退回空白版式并记 `unresolved`；`scripts/audit_template.py` 查模板继承、占位符使用、主题保留、溢出估算、页脚、页数；`scripts/make_result.py` 出 result.json 与 fit_report.md。规则在 `rules/template_rules.md`。

## 好效果

用 python-pptx 默认模板（11 个版式：Title Slide / Title and Content 等）实测：1 页标题 + 3 页内容全部写进占位符，套用版式名正确，六项核查 blocking=0，`result.json` success。同时修正过一个真实问题：模板自带示例页会让页数与标题占位符核查报错，`apply_template.py` 现在会先清空示例页再填。局限：溢出是字符数估算而非真实排版引擎；只填标题/正文占位符，图表图片占位符不自动填；未在平台固定案例上运行。


## 第二次提交的改进（同为自备样例实测）

- 版式选择改为**按占位符类型**（TITLE/CENTER_TITLE；BODY/OBJECT）而不是只按版式名，找不到再退回空白版式
- 支持两栏版式（two_content：left/right）与图片占位符插图（insert_picture）
- 标题/正文自动缩字号到放得下（下限 12pt）
- 核查新增两项：占位符是否真的填了内容（filled）、字号是否过小（font_size）
- SKILL 增加 Step 0（读 case.json / output_contract / 绝对路径）
- 自测：默认模板 11 版式下，标题页+3 内容页全部写进占位符，六项核查 0 blocking
