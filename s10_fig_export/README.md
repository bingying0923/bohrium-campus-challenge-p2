# 规范导出与文件检查 Skill

读要求 → 调作图脚本 → 导出 TIFF/PDF/EPS → 对真实文件逐项实测 → 写 `preflight.json` 与 `result.json`。

## 调用方式（本题约定）

```bash
python3 scripts/export_artwork.py <要求.json> <作图脚本.py> <输出目录>
# 或
python3 scripts/export_artwork.py --requirements req.json --script fig.py --out-dir /app/output
```

输出目录里会有：按 `file_name` 命名的图文件、`preflight.json`、`result.json`。

独立复核：

```bash
python3 scripts/verify_artifact.py --file output/figure.tiff --requirements req.json --out check.json
```

## 技术要求 JSON（常见字段）

```json
{"case_id": "s06-001", "file_name": "figure.tiff", "format": "tiff",
 "size_mm": {"width": 180, "height": 120}, "dpi": 300,
 "color_mode": "rgb", "compression": "lzw",
 "transparency": false, "font_embed": true,
 "line_width": {"min": 0.5, "max": 2.0}, "max_kb": 5000}
```

字段容忍别名：`size_mm`/`physical_size_mm`/`width_mm`、`color`/`color_mode`、`embed_fonts`/`font_embed`、`max_file_kb`/`max_kb`；`line_width` 也支持单个数字。

## preflight 检查项

 format、width_mm、height_mm、dpi、color_mode、compression、fonts_embedded、transparency、line_width、size_kb、clipped、readable —— 每项 `{name, required, measured, pass}`，顶层 `all_pass`。

## 适用与不适用

- ✅ 按规范导出科研图；TIFF/PDF/EPS；写实测量的 preflight 报告
- ❌ 新增数据分析、重新设计科研内容

## 限制

- 依赖 `matplotlib`（作图脚本本身需要）与 `Pillow`
- PDF/EPS 是矢量格式：DPI 项记 `vector`；CMYK 的 PDF 需后处理，脚本会如实报未通过
- 透明度的 PDF 判断用文本检索 `/CA`、`/ca`、`/SMask`，属于启发式
- `clipped` 用 Figure 的 tightbbox 与画布比较判断，不替代人工查验
- 未在平台固定案例上运行，不声称基准分数

## 维护

- 判据在 `rules/export_rules.md`
- 新增格式：在 `export_artwork.py` 的导出与 `measure()` 分支各加一段
- 版本：1.0.0
