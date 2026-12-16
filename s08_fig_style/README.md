# 系列图素材与风格统一 Skill

把"一套图用同一套样式"固化成 `style_spec.json`，把"哪个对象用哪个素材"固化成 `asset_map.json`，然后逐张生成提示词并核查。

## 快速开始

```bash
# 1) 样式规范
python3 scripts/style_spec.py init --out work/style_spec.json
python3 scripts/style_spec.py merge --spec work/style_spec.json --overrides work/style_overrides.json --out work/style_spec.json

# 2) 对象↔素材映射
python3 scripts/asset_map.py --case work/case_norm.json --out work/asset_map.json

# 3) 逐张提示词
python3 scripts/build_prompts.py --spec work/style_spec.json --map work/asset_map.json \
    --case work/case_norm.json --out-dir work/prompts

# 4) 生成后登记并核查
python3 scripts/audit_series.py --spec work/style_spec.json --map work/asset_map.json \
    --record work/generation_record.json --out work/audit.json
```

生成的提示词在 `work/prompts/<图名>.txt`：前半段是整套图共用的样式前缀，后半段是本图对象与内容。

## case_norm.json

```json
{"objects": [{"id": "o1", "name": "线粒体", "asset": "mito_line.svg", "count": 1, "required": true}],
 "figures": [{"name": "fig1", "content": "…", "objects": ["o1"], "keep_elements": ["膜结构"]}]}
```

## 替换/新增图稿

- 只改 `[本图内容]` 段；样式前缀与 asset_map 不变
- 新对象先补 asset_map，再生成提示词
- 改画布/分辨率要全套图一起改

## 适用与不适用

- ✅ 多张科研插图统一配色/字体/线宽/图标；替换或新增一张图时沿用既定样式
- ❌ 生成科学数据、重做数据分析、改写科学结论

## 限制

- 本技能不直接调用生图模型：它产出**提示词 + 配置 + 核查规则**，由执行任务的 AI 实际调用生图模型
- 风格统一依赖提示词与核查表，不能保证生图模型 100% 一致
- `audit_series.py` 核查的是登记表（人工/模型填写的生成记录），不是像素级比对

## 维护

- 样式字段在 `rules/style_spec.schema.json`
- 提示词结构在 `rules/prompt_templates.md`
- 版本：1.0.0
