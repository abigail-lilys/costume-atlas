# Stage03 P1：Schema 统一与三维分类迁移

## 1. 本轮目标与结果

P1 完成两项工作：

1. `scripts/validate.py` 使用 `jsonschema.Draft202012Validator` 真正执行 `schemas/entry.schema.json`，不再用“手写规则通过”代替 Schema 校验。
2. 为全部 22 条词目添加三个正交、多选的分类维度：`garment_forms`、`style_themes`、`wearing_contexts`。

本轮没有改动任何既有词条 ID（22/22 保持不变），也没有重命名原有 `category`、数据文件夹或四组结构标签字段。

## 2. 新的分类模型

| 字段 | 关注的问题 | 例子 | 不负责描述 |
|---|---|---|---|
| `garment_forms` | 服装在物理上由什么形态/部件构成？ | `form.bikini`、`form.corset`、`form.sweater` | 主题、职业或穿着场景 |
| `style_themes` | 视觉主题、文化引用或设计语言是什么？ | `theme.bunny_girl`、`theme.medical_uniform`、`theme.science_fiction` | 具体剪裁尺寸或穿着状态 |
| `wearing_contexts` | 作品中通常把它放在什么穿着语境？ | `context.swimwear`、`context.cosplay`、`context.sleepwear` | 服装本体结构 |

一个词条可以拥有多个值。选择依据是词条中明确记载的形态、主题或场景，不根据角色身份、现实使用或图片中未记录的信息自行推断。三个维度的注册词汇和解释统一保存在 `schemas/facets.yaml`。

## 3. 旧 category 的兼容策略

原 `category`（ANI/UNI/SWM/LIN/FAN/BND/TRD）保留为**旧版目录分类/存储分组**，并继续满足既有 ID 前缀约定。它不再承担完整、互斥的语义分类职责。

因此：

- `ANI-03` 仍然是 `category: ANI`，但同时有 `form.bikini`、`theme.animal_motif`、`theme.cow_print` 和 `context.swimwear`。
- `UNI-06` 仍然是 `category: UNI`，同时通过 `form.qipao` 和 `theme.east_asian_traditional` 表达形态与主题。
- 不通过改 ID、移动目录或重命名文件来“纠正”跨类别词条。

旧前端目录筛选继续可用，新的三维筛选与旧分类筛选并存。未来新查询和统计优先使用三维字段；旧 `category` 只用于兼容、目录组织和历史检索。

## 4. 22 条词目的映射矩阵

| ID | 旧目录分类 | 服装形态 | 风格主题 | 使用语境 |
|---|---|---|---|---|
| ANI-01 | ANI | `form.bodysuit` | `theme.bunny_girl` | `context.performance_costume`, `context.cosplay` |
| ANI-02 | ANI | `form.bodysuit` | `theme.bunny_girl` | `context.performance_costume`, `context.cosplay` |
| ANI-03 | ANI | `form.bikini` | `theme.animal_motif`, `theme.cow_print` | `context.swimwear`, `context.cosplay` |
| UNI-01 | UNI | `form.dress`, `form.apron` | `theme.maid` | `context.roleplay`, `context.cosplay` |
| UNI-02 | UNI | `form.apron` | `theme.domestic_apron` | `context.domestic_roleplay` |
| UNI-03 | UNI | `form.dress` | `theme.medical_uniform` | `context.occupational_roleplay`, `context.cosplay` |
| UNI-04 | UNI | `form.robe` | `theme.religious_iconography` | `context.roleplay`, `context.cosplay` |
| UNI-05 | UNI | `form.blouse_skirt_set` | `theme.office_wear` | `context.office_fashion`, `context.roleplay` |
| UNI-06 | UNI | `form.qipao` | `theme.east_asian_traditional` | `context.formal_fashion`, `context.cosplay` |
| SWM-01 | SWM | `form.bikini` | `theme.minimalist_swimwear` | `context.swimwear` |
| SWM-02 | SWM | `form.one_piece_swimsuit` | `theme.minimalist_swimwear` | `context.swimwear` |
| SWM-03 | SWM | `form.bikini` | `theme.hardware_accent` | `context.swimwear` |
| SWM-04 | SWM | `form.one_piece_swimsuit` | `theme.sport_technical` | `context.swimwear` |
| LIN-01 | LIN | `form.sleep_dress` | `theme.lingerie` | `context.sleepwear`, `context.lingerie` |
| LIN-02 | LIN | `form.corset`, `form.garter_set` | `theme.lingerie`, `theme.corset` | `context.lingerie` |
| LIN-03 | LIN | `form.bodystocking` | `theme.lingerie`, `theme.fishnet` | `context.lingerie` |
| FAN-01 | FAN | `form.bodysuit` | `theme.fantasy_demon` | `context.cosplay`, `context.roleplay` |
| FAN-02 | FAN | `form.catsuit` | `theme.science_fiction` | `context.cosplay` |
| BND-01 | BND | `form.harness` | `theme.bondage` | `context.fetishwear` |
| BND-02 | BND | `form.catsuit` | `theme.latex` | `context.fetishwear`, `context.cosplay` |
| TRD-01 | TRD | `form.sweater` | `theme.viral_knitwear` | `context.casual_fashion`, `context.trend_fashion` |
| TRD-02 | TRD | `form.sweater` | `theme.viral_knitwear` | `context.casual_fashion`, `context.trend_fashion` |

此表是本轮初始标注，不意味着所有词条只能属于这些值。新增值必须先进入 `facets.yaml`，再由词条引用；发现映射含糊时应修改映射并记录原因，而非强行扩大某个既有词汇的含义。

## 5. Draft 2020-12 Schema 质量门槛

- 新增运行依赖：`jsonschema>=4.18,<5`、`PyYAML>=6.0,<7`，见 `requirements.txt`。
- `validate.py` 先执行 `Draft202012Validator.check_schema()`，再对每个 frontmatter 执行 `iter_errors()`。
- Schema 负责字段类型、必填项、数值范围、命名空间格式、数组唯一性和额外字段拒绝。
- `tags.yaml` 与 `facets.yaml` 作为注册表，负责检查标签/分类值是否真实注册；跨字段 ID 前缀一致性也作为业务规则检查。
- YAML Frontmatter 解析由 `build_index.py` 提供的共享解析器负责，校验器和索引器不再各自解释 YAML。
- `additionalProperties: false` 防止拼写错误字段悄悄进入知识库。

安装依赖：

```bash
python3 -m pip install -r requirements.txt
```

## 6. 对既有标签数据的一致性修复

Schema 真正启用后，发现 4 个词条中有 5 个 Danbooru 标签值使用连字符，与 `AGENTS.md` 已声明的“小写下划线”规则冲突。本轮按项目规范统一为：

- `o-ring_bikini` → `o_ring_bikini`
- `o-ring` → `o_ring`（出现 2 次）
- `see-through` → `see_through`（出现 2 次）

这只调整 `danbooru_tags` 的格式，不修改词条 ID 或结构化标签 ID。

## 7. 索引与 Web 端

- `dist/atlas_ai.json` 的 `schema_version` 升至 `3.0.0`，表明新消费者应识别三维必填字段。
- payload 新增 `facet_definitions`，包含每个 ID 的中英文标签定义；`registry_versions` 记录 entry schema、facet 注册表和旧标签注册表版本。
- `search_blob` 同时收录 4 组原有结构标签和 3 组新分类 facet。
- Web 侧保留旧目录筛选，增加三个独立 facet 筛选组；原有 AND/OR 组合行为可跨新旧维度使用。
- 词条详情展示三维分类名称与 ID。

## 8. 测试与结果

运行：

```bash
python3 scripts/validate.py
python3 scripts/build_index.py
python3 -m unittest discover -s tests -v
python3 scripts/audit_images.py
python3 scripts/build_asset_manifest.py
```

本轮结果：22 条通过 Draft 2020-12 校验；22 个既有 ID 保持不变；全部三维分类值均在注册表内；P0/P1 自动化测试 10/10 通过，覆盖 Schema 类型与必填错误、未注册值、ID 稳定性、索引搜索与构建门禁。图片资产未更改，仍为 3/22（13.6%）。

## 9. 后续建议

1. 下一批拆分 `tags_cut` 中的开口、闭合与连接方式，先加独立字段，再做词条迁移。
2. 增加标签/分类的别名与废弃值迁移表，便于未来重命名而不丢历史查询。
3. 逐步把 UI 的筛选状态、导出格式和 AI 消费文档统一到 schema_version 3.0.0。
4. 继续补齐 19 张缺失图像；图像生成/录入不应绕过词条结构与资产清单校验。
