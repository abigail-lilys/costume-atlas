# Costume Atlas

日系二次元服装结构与视觉设计图鉴。仓库采用 Markdown + YAML Frontmatter 管理词条，使用规范化标签字典驱动检索，并生成 Web 与 AI/RAG 两类索引。

## 当前规模

- 22 个服装词条，7 个兼容目录分类
- 35 个旧版结构标签 + 10 个规范化结构标签 + 48 个三维分类值（服装形态 / 风格主题 / 使用语境）
- Draft 2020-12 JSON Schema / 标签与三维分类注册表校验
- P3 语义治理：93 个节点、40 条显式别名、351 个规范化检索词条、16 条关系边
- 别名与关系图扩展的可解释检索（非向量嵌入）
- 本地 Web 图鉴与 AI JSON 索引（schema_version 3.2.0）
- WebP 服装参考图资产（持续补齐中）

## 快速开始

先安装依赖：

```bash
python3 -m pip install -r requirements.txt
```

再执行：

```bash
python3 scripts/migrate_structure_tags.py  # 可重复运行：从旧 tags_cut 补齐规范结构字段
python3 scripts/validate.py
python3 scripts/build_index.py  # 内部会再次执行校验；失败时不会覆盖旧索引
python3 scripts/query_atlas.py "奶牛纹比基尼" --limit 5  # 别名与关系图扩展检索
python3 scripts/audit_images.py
python3 scripts/build_asset_manifest.py
python3 -m unittest discover -s tests -v
```

本地浏览器打开 `web/index.html` 即可查看图鉴。AI/RAG 工作流可读取 `dist/atlas_ai.json`；配图状态可读取 `dist/asset_manifest.json`。

## 项目文档

- `AGENTS.md`：AI/自动化协作约定
- `docs/ASSET_PRODUCTION_SPEC.md`：配图制作与质量验收规范
- `docs/PROJECT_STATUS.md`：当前项目进度与后续工作
- `docs/P0_FIXES.md`：Stage03 P0 修复记录与验证结果
- `schemas/entry.schema.json`：词条字段规范
- `schemas/tags.yaml`：旧目录分类、兼容结构标签、P2 结构标签及迁移映射注册表
- `schemas/facets.yaml`：服装形态、风格主题、使用语境的正交分类注册表
- `schemas/relations.yaml`：语义关系类型、节点关系边与解释理由
- `docs/P1_FACETS_MIGRATION.md`：P1 Schema 与三维分类迁移记录
- `docs/P2_STRUCTURE_TAGS.md`：P2 结构标签拆分与兼容迁移记录
- `docs/P3_SEMANTIC_NETWORK.md`：P3 别名、生命周期、关系图与可解释检索契约

## 约束

新增词条或标签前先检查 Schema 与标签字典。图片只放在 `images/`，文件名必须对应词条 ID，格式统一为 WebP；`data/` 目录只存文本元数据与分析内容。
