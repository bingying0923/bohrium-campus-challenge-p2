---
name: figure-series-style-unify
description: 科研系列图"素材复用 + 风格统一"：从参考图提取样式规范（配色/字体/线宽/图标/面板标签/画布），把案例素材对应到图中对象，逐张生成风格一致的系列图提示词并调用生图模型，最后核查对象是否用对、风格是否统一、内容是否保留，输出可复用的 style_spec.json 与 asset_map.json。当任务要求一套图风格统一、系列图批量生成、替换或新增图稿时沿用已有样式、或整理绘图素材与样式配置时使用。
version: 1.0.0
---

# 系列图的素材与风格统一：先立规范，再逐张生成

系列图最容易坏在两处：每张图各自调色、同一对象每张画法不同；以及替换/新增图时，上一版确认过的样式和素材没被沿用。这个技能把"样式"和"素材对应关系"固化成可复用的文本配置，每次生成前先对齐配置，生成后逐项核查。

## 1. 适用条件

- 输入：参考图（作为样式依据）、案例指定对象/素材清单、每张图要表达的内容要点
- 输出：`style_spec.json`（可复用样式）、`asset_map.json`（对象↔素材对应）、每张图的生成提示词、生成后的 PNG/PDF，以及 `result.json`
- 不处理：科学内容的增删与改写（只允许按案例要求排版/替换对象）；不负责数据计算

## 2. 输入

| 来源 | 说明 |
|---|---|
| `/input/case.json` | `case_id`、参考图路径、素材目录、每张图的内容与对象要求、输出规格 |
| 参考图 | 样式依据（配色、线宽、图标、面板标签） |
| 素材清单 | 允许使用的图标/对象与数量 |
| `task.md` | 本题具体交付要求 |

## 3. 输出（必须）

`/app/output/result.json`（含 `case_id` 及 output_contract 全部字段）+ `/app/output/style_spec.json` + `/app/output/asset_map.json` + `/app/output/prompts/*.txt` + 生成的图稿文件

## 4. 执行流程

### Step 1 读参考图，定样式规范

先让具备视觉能力的模型看参考图，提取：主色/辅色（hex）、背景、字体家族与字号层级、线宽、描边、图标风格（线/面）、面板标签（a/b/c 位置与字号）、图例位置。用 `scripts/style_spec.py` 生成或合并规范：

```bash
python3 scripts/style_spec.py init --out work/style_spec.json
python3 scripts/style_spec.py merge --spec work/style_spec.json --overrides work/style_overrides.json --out work/style_spec.json
```

### Step 2 建对象↔素材映射

```bash
python3 scripts/asset_map.py --case work/case_norm.json --out work/asset_map.json
```

核对：案例要求的对象是否都有素材、数量是否一致、同一对象是否只对应一个素材、是否有未使用的多余素材。

### Step 3 逐张生成提示词

```bash
python3 scripts/build_prompts.py --spec work/style_spec.json --map work/asset_map.json \
    --case work/case_norm.json --out-dir work/prompts
```

每张图一个提示词文件，包含：参考图（样式来源）、对象与素材（名称+编号）、配色 hex、字体与字号、线宽、面板标签、必须保留的科学要素、否定约束（不新增对象、不改数据关系、不换配色、不加 3D/渐变/水印）。调用生图模型时**同一参考图 + 同一 style_spec 前缀**贯穿全套图，只在"本图内容"段变化。

### Step 4 生成与核查

生成后用 `scripts/audit_series.py` 记录并核查：

```bash
python3 scripts/audit_series.py --spec work/style_spec.json --map work/asset_map.json \
    --record work/generation_record.json --out work/audit.json
```

| 检查 | 判据 |
|---|---|
| 对象用对 | 每张图用到的对象/素材与 `asset_map` 一致，数量不超 |
| 样式统一 | 全套图的配色、字体、线宽、面板标签写法一致（与 style_spec 一致） |
| 内容保留 | 案例要求的科学要素都在，未被替换/删除 |
| 新增或替换同样适用 | 替换/新增图只改"本图内容"段，其余沿用 style_spec 与 asset_map |
| 交付齐全 | 图稿、`style_spec.json`、`asset_map.json` 都在 |

## 5. 状态与诚实性

- `success` / `partial`（个别图未通过核查）/ `failed` / `stuck`
- 生成结果必须逐张核查并写进 `result.json`，不凭"应该没问题"写通过
- 不在 `SUBMISSION.md`、代码或配置里放账号/令牌
- 不把"重生成"说成"修好了"：必须对照 style_spec 重查

## 6. result.json 契约

```json
{
  "case_id": "", "status": "success|partial|failed|stuck",
  "style_spec": "style_spec.json",
  "asset_map": "asset_map.json",
  "figures": [{"name": "", "file": "", "objects": [""], "checks": {"objects": true, "style": true, "content": true}}],
  "checks": {"objects": {"ok": true, "issues": []},
             "style": {"ok": true, "issues": []},
             "content": {"ok": true, "issues": []},
             "delivery": {"ok": true, "issues": []}},
  "unresolved": [{"figure": "", "issue": "", "why": "", "suggested_action": ""}],
  "artifacts": [{"path": "style_spec.json", "kind": "json"}, {"path": "asset_map.json", "kind": "json"}]
}
```

## 7. 异常处理

| 情况 | 处置 |
|---|---|
| 参考图缺失 | 用上次确认的 style_spec；没有则用默认规范并标 `partial` |
| 案例对象无对应素材 | 不擅自替换，记 `unresolved` 并说明缺哪个 |
| 生图模型偏色 | 重生成并把 hex 写进提示词（两处都要：对象描述 + 全局约束） |
| 新增长标签导致拥挤 | 见 G04 文字修正技能（字号/换行规则） |
| 输出格式要求 TIFF/PDF/EPS | 见 S06 规范导出技能 |

## 8. 目录

```
SKILL.md                       本文件
environment/resources.yaml     资源清单
README.md                      快速开始与限制
rules/prompt_templates.md      提示词模板（中文/英文）
rules/style_spec.schema.json   样式规范字段
scripts/style_spec.py          样式规范初始化/合并
scripts/asset_map.py           对象↔素材映射与核对
scripts/build_prompts.py       生成每张图的提示词
scripts/audit_series.py        系列一致性核查
examples/                      最小示例（示意）
```
