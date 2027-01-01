# Costume Atlas

日系二次元服装结构与视觉设计图鉴。仓库采用 Markdown + YAML Frontmatter 管理词条，使用规范化标签字典驱动检索，并生成 Web 与 AI/RAG 两类索引。

## 当前规模

- 22 个服装词条，7 个分类
- 35 个注册标签
- Schema / 标签校验脚本
- 本地 Web 图鉴与 AI JSON 索引
- WebP 服装参考图资产（持续补齐中）

## 快速开始

```bash
python3 scripts/validate.py
python3 scripts/build_index.py  # 内部会再次执行校验；失败时不会覆盖旧索引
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
- `schemas/tags.yaml`：分类与标签唯一来源

## 约束

新增词条或标签前先检查 Schema 与标签字典。图片只放在 `images/`，文件名必须对应词条 ID，格式统一为 WebP；`data/` 目录只存文本元数据与分析内容。
