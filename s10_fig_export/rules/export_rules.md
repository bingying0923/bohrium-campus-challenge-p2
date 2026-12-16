# 导出口径与 preflight 字段

## 一、格式

| 格式 | 物理尺寸来源 | 分辨率 | 字体 | 透明度 |
|---|---|---|---|---|
| TIFF | 像素 ÷ DPI × 25.4 | DPI 标签 | 栅格（不做嵌入检查） | 看是否带 Alpha |
| PDF | MediaBox（点→mm） | 矢量（不适用） | `/FontFile` 是否存在 | `/CA`、`/ca`、`/SMask` |
| EPS | BoundingBox（点→mm） | 矢量（不适用） | `/FontType` 定义数 | 不适用 |

- 尺寸允许误差：±1 mm 或 ±2%（取大者）
- DPI 允许误差：±2

## 二、颜色模式

- 要求 `rgb` → TIFF 应为 `RGB`
- 要求 `gray/greyscale` → `L`
- 要求 `cmyk` → `CMYK`（PDF/EPS 由 matplotlib 输出时为 RGB，如实记未通过）

## 三、压缩

TIFF 标签 259：1=none，5=lzw，7=jpeg，8=deflate，32946=deflate，32773=packbits。
`required` 写要求值，`measured` 写实测映射名。

## 四、体积与线宽

- 文件体积：KB 实测 ≤ `max_kb`
- 线宽：取 Figure 内所有 Line2D/Patch 的 linewidth 的 min–max，需落在要求区间

## 五、preflight.json

每条：`{name, required, measured, pass}`；顶层 `{file, checks, all_pass}`。
**measured 必须是实测读数**；不做的事不写"已验证"。
