# AGENTS.md — Costume Atlas AI Integration Protocol

## 1. Repository Purpose
本仓库是一个基于 **Markdown + YAML Frontmatter** 的成人同人本情趣服装结构化图鉴与检索库。
- 仅在仓库内保存**纯文本元数据、剪裁解构分析、视觉材质特征与多语标签**。
- **严禁**提交或建议提交任何露骨图片文件至 Git（`images/` 目录已在 `.gitignore` 中忽略）。

## 2. Source of Truth
1. **标签字典**：`schemas/tags.yaml`（所有 `tags.*` 字段必须使用此文件中定义的规范化 `id`，如 `cut.highleg`、`mat.pvc`，禁止自造同义词）。
2. **字段校验**：`schemas/entry.schema.json`（新增或修改 `data/**/*.md` 后必须满足此 Schema）。
3. **唯一ID规则**：`<CATEGORY_CODE>-<2位数字>`（例如 `ANI-01`, `UNI-04`, `SWM-02`），文件名格式 `<ID>-<slug>.md`。

## 3. Standard Workflow for AI Agents
当用户要求“新增词条 / 批量分类 / 补充标签 / 审查冲突”时：
1. 先读取 `schemas/tags.yaml`，确认所用标签 ID 均已注册；若确需新标签，先提议添加到 `schemas/tags.yaml`。
2. 按 `data/01-animal/ANI-02-reverse-bunny.md` 的格式生成或更新词条文件。
3. 执行构建与校验：
   ```bash
   python3 scripts/build_index.py

4.  构建产物说明：
      - web/data.js：供 web/index.html 本地双击 file:// 加载。
      - dist/atlas_ai.json：供外部 AI / RAG / Prompt 工作流调用的标准 JSON。

4. Machine-Readable Rules

  - exposure_level 范围：1（保守/全包）至 5（极简/大面积镂空）。
  - danbooru_tags 字段仅存放小写下划线英文标签，不含权重语法。
  - 若存在 conflicts_with 中的标签同时出现（如 mat.latex 与
    mat.ribbed_knit），需在校验报告中提示确认是否为拼贴材质。
