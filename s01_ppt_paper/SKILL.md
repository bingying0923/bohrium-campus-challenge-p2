---
name: paper-to-academic-ppt
description: 把一篇科研论文转换成"页级主张 + 证据锚点 + 讲稿备注"的学术汇报 PPT：先抽取章节/图表/数值形成论文地图，再规划每页主张与支撑证据，按模板生成可编辑 .pptx 并写入演讲者备注，最后自动核查图表编号、数值、单位是否与原文一致、页面是否溢出。当任务要求把论文做成学术 PPT、组会汇报、答辩幻灯片，或要求"每页内容能回到原文图表"时使用。
version: 1.0.0
---

# 论文转学术 PPT：一页一个主张，一页一个证据

论文是连续叙述，PPT 是页级离散表达。这个技能不做"把段落切块贴进页面"，而是：
**先建论文地图 → 再定每页主张 → 每页挂证据锚点 → 生成可编辑 PPT + 讲稿 → 自动核查。**

## 1. 适用条件

- 输入是一篇论文（PDF/Markdown/文本）+ 可选的 PPT 模板（.pptx）
- 需要：学术汇报幻灯片（组会/答辩/会议），且每页内容要能回溯原文
- 不适用：创意演示、营销 PPT、没有原文可核对的素材

## 2. 输入

| 来源 | 说明 |
|---|---|
| `/input/case.json` | `case_id`、论文路径、模板路径（可选）、页数上限 |
| `/input/*.pdf` / `*.md` / `*.txt` | 论文正文 |
| `/input/*.pptx` | 模板（可选，有则沿用其母版与配色） |

## 3. 输出（必须）

`/app/output/result.json`（契约见 §6），以及：

- `/app/output/deck.pptx`：可编辑演示文稿（16:9，每页含标题、要点、演讲者备注）
- `/app/output/outline.md`：页级大纲（每页主张 + 证据）
- `/app/output/evidence_map.csv`：页 → 原文图表/章节的映射表

## 4. 执行流程

### Step 0 读题

确认：论文路径、是否有模板、页数上限、目标受众。写入 `work/plan.json`。

### Step 1 建论文地图

```bash
python3 scripts/paper_map.py --input paper.pdf --out work/paper_map.json
```

抽取：
- 章节结构（Abstract / Introduction / Methods / Results / Discussion / Conclusion）
- 段落（带锚点 `pNNN` 与页码）
- 图/表题注（`Figure 1`、`Table 2` + 题注原文 + 所在页）
- 文中数值与单位（`0.8 µg/L`、`p < 0.05`、`n = 36` 等）

### Step 2 规划页结构（核心）

```bash
python3 scripts/plan_slides.py --map work/paper_map.json --out work/plan.json --max-slides 12
```

默认页序（可按论文调整）：

| 页 | 类型 | 主张 | 证据来源 |
|---|---|---|---|
| 1 | 标题 | 论文题目 + 作者/单位 | 首页 |
| 2 | 背景 | 要解决的问题 | Introduction 首段 |
| 3 | 方法总览 | 技术路线一句话 | Methods 首段 + Figure 1 |
| 4..k | 结果 | 每条结果一页，只放一个数字型结论 | Results 段 + 图表编号 |
| k+1 | 局限 | 明确写得出的限制 | Discussion/Limitations |
| 末页 | 结论 | 3 条以内可核对的结论 | Conclusion |

规则：
- 每页**一个主张**，要点 ≤ 5 条，每条 ≤ 22 字
- 每个数字、每条比较必须写进 `evidence`（图号/表号/段号）
- 图注编号照抄原文，不重编号；不把示意图当实验数据
- 演讲者备注写"过渡 + 强调点"，**不复述页面文字**

### Step 3 生成 PPT

```bash
python3 scripts/build_deck.py --plan work/plan.json --out /app/output/deck.pptx \
    [--template /input/template.pptx]
```

- 有模板：沿用模板母版与配色，用标题/内容占位符
- 无模板：默认 16:9、深色标题条 + 浅色正文、微软雅黑
- 每页写入演讲者备注（`slide.notes_slide.notes_text_frame`）
- 生成后必须能打开、可编辑：不把文字转成图片

### Step 4 核查（决定"没改坏"）

```bash
python3 scripts/audit_deck.py --plan work/plan.json --map work/paper_map.json \
    --deck /app/output/deck.pptx --out work/audit.json
```

| 检查 | 判据 |
|---|---|
| 证据存在 | 每页 evidence 的图/表/段锚点能在论文地图中找到 |
| 数值一致 | 页面上的数字与单位能在对应锚点文本中找到 |
| 图表编号 | `Figure N` / `Table N` 与论文题注编号一致 |
| 页数 | ≤ max-sides（默认 12） |
| 要点长度 | 每条 ≤ 22 字、每页 ≤ 5 条（防溢出） |
| 备注 | 每页有 notes，且不与页面文字完全相同 |
| 可打开 | 用 python-pptx 重新打开验证页数与文本 |

### Step 5 产出

```bash
python3 scripts/make_result.py --case-json /input/case.json --map work/paper_map.json \
    --plan work/plan.json --audit work/audit.json --out /app/output/result.json
```

## 5. 状态与诚实性

- `status`：`success`（核查全过）/ `partial`（有告警）/ `failed` / `stuck`
- 缺图/缺表/公式为图片：在 `unresolved` 写清，不编造数值
- 模板占位符不足：改用默认版式，并在 `unresolved` 说明
- 禁止：改写原文数值、重编图表号、把示意图标成"实验数据"

## 6. result.json 契约

```json
{
  "case_id": "",
  "status": "success|partial|failed|stuck",
  "deck": "deck.pptx",
  "slide_count": 0,
  "slides": [{"index": 1, "layout": "title|content", "title": "", "claim": "",
              "bullets": [""], "evidence": [{"type": "figure|table|section|paragraph",
                                              "ref": "Figure 2", "anchor": "p004"}],
              "notes": ""}],
  "paper_map": {"sections": 0, "figures": 0, "tables": 0, "numbers": 0},
  "checks": {"evidence": {"ok": true, "issues": []}, "numbers": {"ok": true, "issues": []},
             "figures": {"ok": true, "issues": []}, "length": {"ok": true, "issues": []},
             "notes": {"ok": true, "issues": []}, "open": {"ok": true, "issues": []}},
  "unresolved": [{"page": 0, "issue": "", "why": "", "suggested_action": ""}],
  "artifacts": [{"path": "deck.pptx", "kind": "pptx"},
                {"path": "outline.md", "kind": "markdown"},
                {"path": "evidence_map.csv", "kind": "csv"}]
}
```

## 7. 异常处理

| 情况 | 处置 |
|---|---|
| 论文是扫描件 | 先 OCR；无文字层则 `partial` 并说明 |
| 图/表抽不到题注 | 只引用章节，`evidence.type=section`；`unresolved` 记录 |
| 公式是图片 | 只引位置与题注，不转写数值 |
| 模板占位符不匹配 | 用默认版式生成，`unresolved` 说明"未套模板" |
| 论文很长 | 只保留主线页，细节进备注；≤ 页数上限 |
| 无 python-pptx | 使用内置纯标准库回退生成器（脚本内置） |

## 8. 目录

```
SKILL.md                        本文件
environment/resources.yaml      资源清单
rules/slide_rules.md            页级规则：主张/密度/证据/备注写法
scripts/paper_map.py            论文地图（章节/段落/图表/数值）
scripts/plan_slides.py          页结构建议（可直接编辑）
scripts/build_deck.py           生成 .pptx（python-pptx 或纯标准库回退）
scripts/audit_deck.py           证据/数值/编号/长度/备注/可打开 六项核查
scripts/make_result.py          合成 result.json + outline.md + evidence_map.csv
templates/slide_plan.schema.json 页结构 schema
templates/result.schema.json    输出契约
examples/                       最小示例（示意，非正式答案）
```
