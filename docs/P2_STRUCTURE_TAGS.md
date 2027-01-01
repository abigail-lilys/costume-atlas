# Stage03 P2：结构标签拆分与兼容迁移

## 1. 目标与结果

P2 将含义混杂的旧 `tags_cut` 拆为四个正交的规范结构字段：

- `tags_silhouette`：轮廓与穿着构型（`sil.*`）
- `tags_opening`：开口与镂空（`opening.*`）
- `tags_closure`：闭合与固定（`closure.*`）
- `tags_connection`：连接与五金（`connection.*`）

旧 `tags_cut` 原样保留，不改词条 ID、文件名、旧标签 ID 或目录分类。它在兼容期内继续参与搜索和筛选；规范化新字段成为新检索、分析与标注的首选入口。

## 2. 旧标签迁移矩阵

| 旧标签 | 新字段 | 新规范标签 | 归类依据 |
|---|---|---|---|
| `cut.highleg` | `tags_silhouette` | `sil.highleg` | 腿口/裤脚线决定外轮廓 |
| `cut.halterneck` | `tags_silhouette` | `sil.halterneck` | 肩带向颈后汇合的穿着构型 |
| `cut.strapless` | `tags_silhouette` | `sil.strapless` | 无肩带的上身构型 |
| `cut.keyhole` | `tags_opening` | `opening.keyhole` | 局部、边界闭合的镂空 |
| `cut.backless` | `tags_opening` | `opening.backless` | 背部大面积开放形成负空间 |
| `cut.sideboob` | `tags_opening` | `opening.sideboob` | 侧胸区域的开口 |
| `cut.underboob` | `tags_opening` | `opening.underboob` | 下胸区域的开口 |
| `cut.crotchless` | `tags_opening` | `opening.crotchless` | 裆部功能性开口 |
| `cut.front_zip` | `tags_closure` | `closure.front_zip` | 前中拉链承担闭合/调节功能 |
| `cut.o_ring` | `tags_connection` | `connection.o_ring` | O 形环作为布片/织带连接节点 |

迁移映射是显式配置在 `schemas/tags.yaml` 的 `legacy_cut_migrations` 中，而不是散落在脚本或 UI 里。校验器要求映射表覆盖全部 10 个旧 `cut.*` 注册值；每个词条只要引用旧标签，就必须同时包含映射目标。

## 3. 注册表与 Schema

- `tags.yaml` 版本升至 `2.1.0`。
- 新增 `structure_version: 1.0.0` 和 `migrations_version: 1.0.0`。
- 结构标签注册表新增 4 个维度，共 10 个规范 ID（3 + 5 + 1 + 1）。
- `entry.schema.json` 版本升至 `3.1.0`；四个新数组成为必填字段，数组可为空，但不能有重复项，ID 必须使用正确命名空间。
- JSON Schema 校验字段形态，`validate.py` 校验标签是否注册，以及旧标签到新结构标签的迁移完整性。

## 4. 兼容策略

1. 不删除 `tags_cut`，不重命名 `cut.*`。
2. 新工具、查询和统计优先使用四个规范结构字段。
3. 现有 Web 仍可按旧 `cut.*` 筛选，同时新增四组规范结构筛选。
4. AI 索引同时保留旧字段与新字段；`search_blob` 同时索引两套 ID。
5. 迁移脚本 `scripts/migrate_structure_tags.py` 可安全重复运行；它只根据注册表映射补齐目标字段，不会清除用户已有的新结构标签。

## 5. 索引与 Web

- AI 索引 `schema_version` 升至 `3.1.0`。
- `registry_versions` 增加 `structure_tags` 与 `tag_migrations` 版本。
- `tag_definitions` 携带中文结构标签定义，供 Web 芯片和详情面板显示。
- 全文 `search_blob` 同时包含旧 `tags_cut` 与四个新结构字段。
- Web 新增四组结构筛选，并将旧剪裁筛选标记为兼容筛选；详情面板分开展示三维分类与四组结构拆解。

## 6. 验证

执行：

```bash
python3 scripts/migrate_structure_tags.py
python3 scripts/validate.py
python3 scripts/build_index.py
python3 -m unittest discover -s tests -v
python3 scripts/audit_images.py
python3 scripts/build_asset_manifest.py
```

本轮目标验收：22/22 词条通过 Draft 2020-12 校验；全部 10 个旧 cut 标签均有迁移映射；22 条词目的新字段均完整覆盖旧标签引用；新旧结构 ID 均进入全文搜索索引；迁移脚本幂等；校验失败时不覆盖已有索引。

## 7. 明确不在本轮范围内

- 不删除或自动废弃旧标签。
- 不重新分类旧目录 `category` 或修改任何稳定 ID。
- 不改动图片资产；配图覆盖率仍须由 `audit_images.py` 实测。
- 不将语义上存在歧义的标签强行归并；遇到争议应新增解释或安排人工复核。
