# AGENTS.md — Costume Atlas AI Integration Protocol

## 1. Repository Purpose

本仓库以 Markdown + YAML Frontmatter 管理二次元服装结构与视觉设计知识，生成 Web 与 AI/RAG 检索索引。
仓库中的词条以结构、材质、剪裁、视觉线索和多语标签为主；图片资产统一放在 `images/`。

## 2. Sources of Truth

1. **旧目录分类与结构标签**：`schemas/tags.yaml`。所有 `tags_*` 字段必须使用其中注册的规范化 ID，例如 `cut.highleg`、`mat.pvc`。
2. **字段与类型约束**：`schemas/entry.schema.json`，采用 JSON Schema Draft 2020-12。
3. **三维分类词汇**：`schemas/facets.yaml`。`garment_forms`、`style_themes`、`wearing_contexts` 只能使用已注册 ID。
4. **稳定 ID**：`<CATEGORY_CODE>-<2位数字>`，例如 `ANI-01`、`UNI-04`、`SWM-02`。文件名格式为 `<ID>-<slug>.md`。

`category`（ANI/UNI/SWM/LIN/FAN/BND/TRD）是为旧 ID、目录结构和历史检索保留的 legacy 分类；新语义检索优先使用三个可多选的 facet 字段：

- `garment_forms`：服装物理形态；
- `style_themes`：视觉主题、文化引用或设计语言；
- `wearing_contexts`：穿着场景或使用语境。

三个维度不能互相替代，也不要求互斥。一个词条可以同时拥有多个值。

## 3. Standard Workflow

新增或修改词条时：

1. 阅读 `schemas/tags.yaml` 与 `schemas/facets.yaml`，确认所有结构标签和三维分类 ID 均已注册。
2. 按现有 Markdown Frontmatter 格式更新 `data/**/*.md`。不要因主题跨界而修改既有 ID 或目录；`category` 仍须与 ID 前缀一致。
3. 若需要新标签或 facet，先更新对应注册表，并同步更新/检查 JSON Schema（字段命名空间或类型有变化时）。
4. 安装项目依赖并执行完整验证：

   ```bash
   python3 -m pip install -r requirements.txt
   python3 scripts/validate.py
   python3 scripts/build_index.py
   python3 -m unittest discover -s tests -v
   python3 scripts/audit_images.py
   python3 scripts/build_asset_manifest.py
   ```

5. 构建产物：
   - `web/data.js`：供 `web/index.html` 本地加载；
   - `dist/atlas_ai.json`：供外部 AI / RAG / Prompt 工作流读取，当前 `schema_version` 为 `3.0.0`；
   - `dist/asset_manifest.json`：配图覆盖率与文件状态清单。

## 4. Machine-Readable Rules

- `exposure_level` 范围为 1（保守/全包）至 5（极简/大面积镂空）。
- `rating` 范围为 1~5。
- `danbooru_tags` 仅存放小写下划线英文标签，不含权重语法或空格。
- 所有数组去重；同一标签不得在同一字段重复出现。
- 未注册的 `tags_*` 或三维 facet ID 必须阻止索引构建。
- 若存在 `conflicts_with` 中的标签同时出现（例如 `mat.latex` 与 `mat.ribbed_knit`），需在校验报告中提示人工确认是否属于拼贴材质。
- 校验失败时不得覆盖既有 `web/data.js` 或 `dist/atlas_ai.json`。
