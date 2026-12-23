---
name: figure-export-preflight
description: 科研图稿的规范导出与文件检查：读取技术要求（格式、物理尺寸、分辨率、颜色模式、压缩、字体嵌入、透明度、线宽、文件大小），调用给定作图脚本生成图，导出 TIFF/PDF/EPS，再对真实文件逐项实测（尺寸、DPI、色彩、压缩、字体、透明度、可读性、边缘裁切、线宽、体积），输出带 required/measured/pass 的 preflight.json 与 result.json。当任务要求按规范导出科研图、生成 TIFF/PDF/EPS、做导出前检查或写预检报告时使用。
version: 1.0.0
---

# 规范导出与文件检查：导出后必须实测

图在屏幕上正常，不等于导出后正常。这个技能的顺序是：**读要求 → 制作图稿 → 导出 → 对文件实测 → 写 preflight → 写 result**。

## 1. 适用条件

- 输入：技术要求 JSON + 提供 `make_figure()`（返回 matplotlib Figure）的 Python 作图脚本
- 输出：按 `file_name` 命名的 TIFF/PDF/EPS + `preflight.json` + `result.json`
- 不处理：新增数据分析、重新设计科研内容

## 2. 输入

| 来源 | 说明 |
|---|---|
| `/input/*.json` | 技术要求：`file_name`、`format`、`size_mm`、`dpi`、`color_mode`、`compression`、`transparency`、`font_embed`、`line_width`、`max_kb` |
| `/input/*.py` | 作图脚本（定义 `make_figure()`） |

## 3. 输出（必须）

`/app/output/<file_name>`、`/app/output/preflight.json`、`/app/output/result.json`

## 4. 执行流程

### Step 0 先定位文件（很重要）

不要假设文件在固定位置。先做三件事：

1. 读 `/input/case.json`：里面有 `case_id`、作图脚本路径、要求 JSON 路径、以及 `output_contract`（result.json 必须带的字段，**逐个字段对照补全，缺字段是硬伤**）。
2. `ls /input` 看实际文件名（可能是 `requirements.json` / `figure.py` 或带前缀的名字）。
3. 找到本技能脚本的绝对路径：通常在 `/skills/weekly-skill/scripts/export_artwork.py`（若不在，`ls /skills` 找到挂载目录）。

### Step 1 导出

```bash
python3 /skills/weekly-skill/scripts/export_artwork.py /input/<要求>.json /input/<作图脚本>.py /app/output
# 或参数形式：
python3 /skills/weekly-skill/scripts/export_artwork.py --requirements /input/<要求>.json \
    --script /input/<作图脚本>.py --out-dir /app/output
```

> 若 `/skills/weekly-skill` 不存在，把路径换成 `ls /skills` 看到的实际目录；**不要**用 `scripts/...` 相对路径（当前目录不一定是技能目录）。

### Step 2 合成 result.json

`export_artwork.py` 会写一份基础 `result.json`（含 case_id / file / format / preflight / all_pass / checks / unresolved / artifacts）。**建议**再用 `/input/case.json` 的 `output_contract` 对照一遍：字段名不同就改成契约里的名字，契约要求而脚本没给的字段补上（值必须来自实测或输入文件）。

脚本做五件事：

1. **载入作图脚本**：`importlib` 载入并调用 `make_figure()`，拿到 Figure
2. **套规格**：`fig.set_size_inches(w_mm/25.4, h_mm/25.4)`；`savefig.dpi`；`pdf.fonttype/ps.fonttype=42`；透明/白底按 `transparency`
3. **导出**：
   - TIFF：渲染到内存 PNG → `PIL` 转 `color_mode`（RGB / L / CMYK）→ 按 `compression`（lzw / tiff_deflate / none）保存并写 dpi
   - PDF：矢量保存，字体嵌入（Type 42），再读回测尺寸/字体/透明对象/图像
   - EPS：`ps.fonttype=42`，写 BoundingBox，再读回测尺寸/字体/PS 结构
4. **实测**（全部读真实文件，不靠"理论上应该"）：
   - 文件存在、可读、格式与后缀一致
   - 物理尺寸（TIFF：像素/DPI；PDF：MediaBox；EPS：BoundingBox）
   - 分辨率（TIFF DPI 标签；PDF/EPS 为矢量，记 `vector`）
   - 颜色模式（TIFF mode；PDF/EPS 的 RGB/灰度线索）
   - 压缩方式（TIFF compression 标签）
   - 字体（PDF：`/FontFile` 计数；EPS：PostScript 字体段；TIFF：是否含文字栅格）
   - 透明度（TIFF 是否 alpha；PDF：`/CA`、`/ca`、`/SMask`）
   - 线宽（对 Figure 内 Line2D 与 Patch 的 linewidth 取 min/max）
   - 体积（≤ `max_kb`）
   - 画面完整性（text/annotations 的 bbox 是否超出 Figure 边界，判断边缘裁切）
5. **写 preflight**：每项 `{name, required, measured, pass}`，汇总 `all_pass`；然后写 `result.json`（含 `case_id`、导出文件、preflight、状态）

## 5. 状态与诚实性

- `success`：`all_pass=true`；`partial`：有项未通过但文件已导出；`failed`：脚本加载/导出失败
- **preflight 的 measured 必须来自实测**；没在某个软件里跑过，就不写"已验证该软件兼容"
- 不得把"改文件头 DPI 标签或插值放大"说成"恢复原生高分辨率"
- 内嵌位图或已栅格化的输出，在报告里如实写"位图"

## 6. preflight.json 契约

```json
{
  "file": "figure.tiff",
  "checks": [
    {"name": "exists", "required": true, "measured": true, "pass": true},
    {"name": "format", "required": "tiff", "measured": "tiff", "pass": true},
    {"name": "width_mm", "required": 180, "measured": 180.0, "pass": true},
    {"name": "height_mm", "required": 120, "measured": 120.0, "pass": true},
    {"name": "dpi", "required": 300, "measured": 300, "pass": true},
    {"name": "color_mode", "required": "RGB", "measured": "RGB", "pass": true},
    {"name": "compression", "required": "lzw", "measured": "tiff_lzw", "pass": true},
    {"name": "size_kb", "required": 5000, "measured": 412.3, "pass": true}
  ],
  "all_pass": true
}
```

## 7. result.json 契约

```json
{
  "case_id": "", "status": "success|partial|failed|stuck",
  "file": "figure.tiff", "format": "tiff",
  "preflight": "preflight.json", "all_pass": true,
  "checks": {"format": {"ok": true, "issues": []}, "size": {"ok": true, "issues": []},
             "dpi": {"ok": true, "issues": []}, "color": {"ok": true, "issues": []},
             "compression": {"ok": true, "issues": []}, "fonts": {"ok": true, "issues": []},
             "transparency": {"ok": true, "issues": []}, "line_width": {"ok": true, "issues": []},
             "file_size": {"ok": true, "issues": []}, "clipping": {"ok": true, "issues": []}},
  "unresolved": [{"check": "", "issue": "", "why": "", "suggested_action": ""}],
  "artifacts": [{"path": "preflight.json", "kind": "json"}]
}
```

## 8. 异常处理

| 情况 | 处置 |
|---|---|
| 作图脚本没有 `make_figure()` | 试 `plot()`/模块内唯一的 Figure；都不行 `failed` 并说明 |
| 不能装依赖（matplotlib 缺失） | `failed`，说明缺依赖，不伪造导出 |
| PDF 要求 CMYK | matplotlib 不直接出 CMYK PDF；如实记 `color_mode=rgb` 未通过，建议改为 TIFF 交付或后处理 |
| 字体未嵌入 | 改用 `fonttype=42` 重导出；仍不行则记失败，不声称已嵌入 |
| 边缘被裁 | 用 `bbox_inches=None` 固定画布；仍有文字出界则缩字号并重导 |
| 文件超限 | 降 DPI 或换压缩（lzw/deflate）重导，并在 preflight 记实测值 |

## 9. 目录

```
SKILL.md                       本文件
environment/resources.yaml     资源清单
README.md                      快速开始、调用方式、限制
rules/export_rules.md          导出口径与 preflight 字段定义
scripts/export_artwork.py      导出 + 实测 + preflight + result.json
scripts/verify_artifact.py     独立复核已导出文件（不重新生成）
examples/                      最小示例 requirements（示意）
```
