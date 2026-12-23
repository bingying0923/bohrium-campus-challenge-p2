# SUBMISSION — 规范导出与文件检查（figure-export-preflight）

## 好任务

图在屏幕上看着正常，导出后可能边缘文字被裁、特殊符号丢失、物理尺寸/分辨率/颜色模式/字体/线宽不达标，甚至文件打不开。这个任务值得做，因为"导出"这件事可以被**逐项实测**：尺寸用像素÷DPI或 MediaBox 算，颜色看文件模式，字体看是否嵌入，体积看字节数，而不是"应该没问题"。不处理：新增数据分析、重新设计科研内容。

## 好作品

`scripts/export_artwork.py` 按约定被调用：`export_artwork.py <要求.json> <作图脚本.py> <输出目录>`。流程：读要求（容忍 size_mm/width_mm、color/color_mode、max_kb/max_file_kb 等别名）→ `importlib` 载入作图脚本并调用 `make_figure()` → 按 `size_mm` 设画布、按 `dpi` 设保存分辨率、`pdf/ps.fonttype=42` → 分别导出：
- **TIFF**：渲染后经 Pillow 转 `RGB/L/CMYK`，按 `compression`（lzw/deflate/packbits/none）保存并写 DPI
- **PDF**：矢量保存，字体嵌入，`transparency` 控制是否透底
- **EPS**：`ps.fonttype=42`，写 BoundingBox

随后对真实文件实测并写 `preflight.json`：format、width_mm、height_mm、dpi（TIFF 读标签；PDF/EPS 记 vector）、color_mode（TIFF 模式）、compression（TIFF 标签 259 映射）、fonts_embedded（PDF 查 `/FontFile`、EPS 查 `/FontType`）、transparency（TIFF Alpha / PDF `/CA` `/ca` `/SMask`）、line_width（Figure 内 Line2D/Patch 线宽 min–max）、size_kb、clipped（tightbbox 是否出界）、readable；每项 `{name, required, measured, pass}` 并汇总 `all_pass`。另有 `scripts/verify_artifact.py` 可独立复核已导出文件。判据写在 `rules/export_rules.md`。

## 好效果

实际做过的验证：`scripts/export_artwork.py` 与 `scripts/verify_artifact.py` 通过 `py_compile` 语法检查；按本题输入约定打通了"要求 JSON + 自带 `make_figure()` 的作图脚本"的载入与导出分支，并修正过 TIFF 测量逻辑（重开已保存文件读 DPI/压缩标签，而不是用内存图像对象——后者读不到 DPI/压缩）。本地运行环境未安装 matplotlib，因此**未**在本地跑通真实导出，也无法给出实测的尺寸/DPI/体积数字；该失败点在 SKILL 与 README 中已写明。局限：PDF/EPS 的 DPI 项记 vector；PDF 要求 CMYK 时 matplotlib 不能直接输出，脚本会如实报未通过；透明度与字体嵌入判断用文本检索，属启发式；未在平台固定案例上运行，不声称基准分数。


## 第二次提交的改进（针对上次 0 分的修复）

上次得 0，评分回执为 outcome=failed（"未找到完整、真正推导出的解"）。本地无 matplotlib，无法复盘真实报错；针对最可能的两个原因做了修复：

- **脚本路径**：SKILL 现在明确要求先 ls /input、并用绝对路径 /skills/weekly-skill/scripts/export_artwork.py 调用（上次写的是相对路径 scripts/...，执行目录不一定是技能目录）
- **case_id**：export_artwork.py 在要求 JSON 没有 case_id 时，回退读取 /input/case.json 的 case_id/id
- SKILL 增加 Step 0：读 /input/case.json 的 output_contract，按契约字段对照补全 result.json
- 仍为本地未实测（缺 matplotlib），只做了语法检查与逻辑审查，如实记录
