# AGENTS.md — Costume Atlas 协作协议

### 配图最低标准（一句话）

如果去掉衣服后，身体上还留有被勒过、被撑过、被切割过的痕迹感，这张图才算合格。不同材质可用包覆、支撑、拉伸、压缩、垂坠或表面张力作为相应证据；不要机械地给所有衣物添加勒痕。详细标准见：

- `docs/ASSET_PRODUCTION_SPEC.md`（格式、命名、硬性质量）
- `docs/IMAGE_CREATION_GUIDE.md`（成人同人本张力、材质、咬合关系）
- `docs/DOUJINSHI_EDITORIAL_VISUAL_SYSTEM.md`（概念、构图、编辑式视觉层级与 7 项 QC）
- `research/DOUJINSHI_VISUAL_RESEARCH.md`（外部学习来源与方法转化）
- `research/asset_pilots/UNI-06-master-art-direction.yaml`（首张旗袍样板的结构锁定、动作镜头、双语 prompt、后期排版和 QC）
- `research/asset_pilots/UNI-06-qc-scorecard-template.json`（正式图像生成后填写，不得预填通过）
- `research/external_tag_mappings.json`（外部图像标签仅作互操作映射，不替代内部结构语义）

缺失配图任务由 `python3 scripts/build_asset_queue.py` 生成，输出 `dist/asset_production_queue.json`（`queue_version` **1.3.0**）：保留词条原文结构描述，按词条提供不同的视觉模式、动作、镜头、锚点、材质与版式方向，输出结构化 prompt blueprint 和 7 项人工 QC；若存在 `research/asset_pilots/*-master-art-direction.yaml`，必须校验并嵌入对应缺图任务；UNI-06 prompt pack 由 `python3 scripts/export_uni06_prompt_pack.py` 从主规格导出；按 `exposure_level` 忠实处理服装覆盖，不做强制降敏改写。

### 最短命令路径

```bash
python3 -m pip install -r requirements.txt
python3 scripts/validate.py
python3 scripts/build_index.py
python3 scripts/audit_images.py
```

本地预览：打开 `web/index.html`

### 写词条时记住 4 条

1. **ID 稳定**：格式为 `<CATEGORY_CODE>-<2位数字>`（如 `ANI-01`、`SWM-02`）。目录和 `category` 前缀必须一致，不要为了主题好看去改已有 ID。
2. **标签必须已注册**：所有 `tags_*` 与三维分类只能使用 `schemas/tags.yaml`、`schemas/facets.yaml` 中已有的 ID。
3. **正文要有身体感**：不要只写说明书。优先写清「布料如何咬住身体」（参考 `docs/IMAGE_CREATION_GUIDE.md`）。
4. **图和词条绑定**：图片只放 `images/`，文件名必须是词条 ID，格式统一为 WebP。

### 文档索引

| 文档 | 用途 |
|------|------|
| `README.md` | 项目总览与快速开始 |
| `docs/PROJECT_STATUS.md` | 当前规模与下一步 |
| `docs/ASSET_PRODUCTION_SPEC.md` | 配图硬性规范 |
| `docs/IMAGE_CREATION_GUIDE.md` | 成人同人本张力、材质、剪裁与视觉表现 |
| `docs/DOUJINSHI_EDITORIAL_VISUAL_SYSTEM.md` | 概念、构图、版式和最低视觉 QC |
| `research/DOUJINSHI_VISUAL_RESEARCH.md` | 同人本封面、动态服装与参考分析 |
| `docs/DYNAMIC_FIGURE_AND_CLOTH_MOTION.md` | 人物动态、重心与布料运动 |
| `schemas/entry.schema.json` | 词条字段规范 |
| `schemas/tags.yaml` | 标签、结构维度与治理 |
| `schemas/facets.yaml` | 三维分类注册表 |
| `schemas/relations.yaml` | 关系图与证据状态 |

---

## 1. Repository Purpose

本仓库以 Markdown + YAML Frontmatter 管理二次元服装结构与视觉设计知识，生成 Web 与 AI/RAG 检索索引。  
仓库中的词条以结构、材质、剪裁、视觉线索和多语标签为主；图片资产统一放在 `images/`。

---

## 2. Sources of Truth

1. **旧目录分类与结构标签**：`schemas/tags.yaml`。所有旧版 `tags_*` 字段必须使用其中注册的规范化 ID，例如 `cut.highleg`、`mat.pvc`。其中 `sil.highleg` 专指泳装/连体衣式高腿口；裙装侧开衩使用 `opening.side_slit`；真实承担衣襟闭合功能的盘扣使用 `closure.pankou`，纯装饰结扣不得自动标为闭合标签。
2. **字段与类型约束**：`schemas/entry.schema.json`，采用 JSON Schema Draft 2020-12。
3. **三维分类词汇**：`schemas/facets.yaml`。`garment_forms`、`style_themes`、`wearing_contexts` 只能使用已注册 ID。
4. **规范结构标签**：`schemas/tags.yaml` 中的 `structure_dimensions`。四个字段为 `tags_silhouette`、`tags_opening`、`tags_closure`、`tags_connection`；`legacy_cut_migrations` 是全部旧 `cut.*` 标签的强制映射表。新查询优先使用这四个字段，`tags_cut` 只为兼容保留。
5. **语义治理与概念关系图**：`schemas/tags.yaml` 的 `governance` 管理别名与生命周期；`schemas/relations.yaml` 管理概念节点之间的上下位、常见组合、结构相似和冲突提示。每条关系必须包含 `rationale`。
6. **P5 别名证据治理**：`governance.aliases` 每条记录必须声明 `status`、`review_status`、`evidence_basis`、`evidence_records` 与待审核时的 `evidence_gap`。`needs_review` 别名仍可用于兼容检索，但不得称为专业确认术语；`retired` 或 `rejected` 别名不得进入实时解析索引。标记 `verified` / `rejected` 必须有审核人、ISO 日期和来源记录；编辑假设不得标记为 `verified`。
7. **关系来源账本**：`schemas/relations.yaml` 每条边保留 `rationale`、`evidence_basis`、`review_status`、`evidence_records`、`evidence_gap`。`verified` / `rejected` 必须记录 reviewer、reviewed_at 和 provenance evidence；不能把编辑性理由伪装成外部来源。
8. **稳定 ID**：`<CATEGORY_CODE>-<2位数字>`，例如 `ANI-01`、`UNI-04`、`SWM-02`。文件名格式为 `<ID>-<slug>.md`。
9. **词条级设计关系**：`schemas/entry_relations.yaml` 管理具体词条之间的原型/变体关系；端点必须是词条 ID，不得混入 `semantic_registry` 概念节点。

`category`（ANI/UNI/SWM/LIN/FAN/BND/TRD）是为旧 ID、目录结构和历史检索保留的 legacy 分类；新语义检索优先使用三个可多选的 facet 字段：

- `garment_forms`：服装物理形态
- `style_themes`：视觉主题、文化引用或设计语言
- `wearing_contexts`：穿着场景或使用语境

三个维度不能互相替代，也不要求互斥。一个词条可以同时拥有多个值。

---

## 3. Standard Workflow

### 3.1 新增或修改词条

1. 阅读 `schemas/tags.yaml` 与 `schemas/facets.yaml`，确认所有结构标签和三维分类 ID 均已注册。
2. 按现有 Markdown Frontmatter 格式更新 `data/**/*.md`。不要因主题跨界而修改既有 ID 或 `category`；`category` 仍须与 ID 前缀一致。
3. 若需要新标签或 facet，先更新对应注册表，并同步更新/检查 JSON Schema（字段命名空间或类型有变化时）。
4. 正文「服装解构」与「视觉与绘制要点」优先写清结构如何作用于身体，避免空泛形容词。配图相关表达参考 `docs/IMAGE_CREATION_GUIDE.md`。
5. 安装依赖并执行验证（见 3.3）。

### 3.2 制作或更新配图

1. 阅读对应词条 Frontmatter，确认 `id`、`category`、剪裁标签、材质标签和配件标签。
2. 阅读：
   - `docs/ASSET_PRODUCTION_SPEC.md`（格式、命名、硬性质量）
   - `docs/IMAGE_CREATION_GUIDE.md`（成人同人本张力、材质、剪裁）
   - `docs/DOUJINSHI_EDITORIAL_VISUAL_SYSTEM.md`（概念、镜头、版式和人工 QC）
   - `docs/DYNAMIC_FIGURE_AND_CLOTH_MOTION.md`（动作链、重心、布料惯性与褶皱）
   - `research/asset_direction_overrides.yaml`（词条级视觉方向）
   - 若词条有 `*-master-art-direction.yaml`，以其结构锁定和暴露等级为该词条的最高优先级制作规格
3. 出图后自检：动作因果、支撑与重心、布料受力、材质高光、关键结构、全身完整和背景干扰。
4. 导出为 WebP，文件名严格使用词条 ID，放入 `images/<category-dir>/`。
5. 运行图像与索引相关脚本（见 3.3）。
6. 需要刷新待补图任务列表时运行：

```bash
python3 scripts/build_asset_queue.py
```

确认 `dist/asset_production_queue.json` 的 `queue_version` 为 `1.3.0`，且每个任务有 `art_direction`（包含正/负向 prompt blueprint）、`visual_qc_rubric` 与 `tension_checklist`。

### 3.3 完整验证命令

```bash
python3 -m pip install -r requirements.txt
python3 scripts/migrate_structure_tags.py  # 可重复运行：从旧 tags_cut 补齐规范结构字段
python3 scripts/validate.py
python3 scripts/build_index.py  # 内部会再次执行校验；失败时不会覆盖旧索引
python3 scripts/query_atlas.py "奶牛纹比基尼" --form form.bikini --theme theme.cow_print --context context.swimwear --mode AND
python3 scripts/query_atlas.py --path-from "比基尼" --path-to "泳装" --max-depth 2
python3 scripts/audit_semantics.py  # 多义别名、别名审校与关系来源状态审计
python3 scripts/evaluate_retrieval.py --output dist/retrieval_eval.json  # 可选：检索回归评测
python3 scripts/build_evidence_review_queue.py  # 可选：生成审阅队列
python3 scripts/build_asset_queue.py  # 可选：生成缺失配图任务队列
python3 scripts/audit_images.py
python3 scripts/build_asset_manifest.py
python3 -m unittest discover -s tests -v
```

### 3.4 构建产物

- `web/data.js`：供 `web/index.html` 本地加载
- `dist/atlas_ai.json`：供外部 AI / RAG / Prompt 工作流读取，当前 `schema_version` 为 `3.5.0`；包含 `semantic_registry`、entry `semantic_node_ids` 和解释性检索字段，并声明组合筛选与向量适配协议
- `dist/asset_manifest.json`：配图覆盖率与文件状态清单
- `dist/evidence_review_queue.json`：待审核知识项（若已生成）
- `dist/asset_production_queue.json`：缺失配图任务队列（若已生成；`queue_version` 1.3.0，含词条级视觉方向、prompt blueprint、分级覆盖约束与 7 项 QC）

校验失败时不得覆盖既有 `web/data.js` 或 `dist/atlas_ai.json`。

---

## 4. Machine-Readable Rules

- `exposure_level` 范围为 1（保守/全包）至 5（极简/大面积镂空）。
- `rating` 范围为 1~5。
- `danbooru_tags` 仅存放小写下划线英文标签，不含权重语法或空格。
- 所有数组去重；同一标签不得在同一字段重复出现。
- 未注册的 `tags_*` 或三维 facet ID 必须阻止索引构建。
- 旧 `tags_cut` 中每个标签必须在 `legacy_cut_migrations` 中有映射，词条必须包含该映射目标；新结构字段为规范查询入口，旧字段仅为兼容保留。
- 修改 `tags_cut` 时，必须同步检查迁移映射和 P2 结构字段；可运行 `python3 scripts/migrate_structure_tags.py` 幂等补齐映射目标。
- `governance.aliases` 的每条别名必须指向已注册节点，并声明 `status`、`review_status`、`evidence_basis`、`evidence_records`；同一 locale 下规范化后的显式别名不能重复。`needs_review` 可以保持检索兼容，但必须显示未审核状态；`retired` / `rejected` 不进入实时解析索引。
- 生命周期默认 `active`；`deprecated` 可在迁移期继续使用但会警告，`retired` 禁止出现在当前词条中。
- 关系边必须引用已注册节点、带有 `rationale`，且 `narrower_than` 不得形成循环。
- `conflicts_with` 只产生人工复核提示，不自动拒绝，以兼容拼贴/混合材质设计。
- 语义检索是词典别名 + 一跳关系图的确定性扩展，不是内置向量嵌入检索。
- 多维过滤字段通过 `--form`、`--theme`、`--context`、`--structure-tag`、`--material` 等组合；`--mode AND|OR` 控制筛选语义。
- 关系路径查询使用 `--path-from` 与 `--path-to`；多义别名必须保留候选并显示歧义，不能静默挑选。
- `schemas/relations.yaml` 每条关系必须声明 `evidence_basis`、`review_status`、`evidence_records` 和 `evidence_gap`；未经审核的编辑假设不得标记为已验证。标为 `verified` / `rejected` 必须提供 reviewer、ISO 日期和可追溯来源记录。
- 内部检索基准位于 `eval/retrieval_cases.json`，由 `scripts/evaluate_retrieval.py` 运行；该集合只代表当前词条元数据回归，不是外部专业金标准。新增案例必须说明相关词条 ID、判断依据与负向样例。
- 外部向量服务只通过 `scripts/retrieval_backends.py::VectorSearchBackend` 注入；不将模型、密钥或向量数据库写入仓库。没有适配器时必须回退到确定性检索。
- 校验失败时不得覆盖既有 `web/data.js` 或 `dist/atlas_ai.json`。
- 图片只放在 `images/`，文件名必须对应词条 ID，格式统一为 WebP；`data/` 目录只存文本元数据与分析内容。

---

## 5. 给 AI Agent 的额外约束

- 修改前先读对应 schema 与注册表，不要发明未注册标签或 facet。
- 不要静默挑选多义别名；保留候选并提示用维度筛选消歧。
- 不要把 `editorial_hypothesis` / `needs_review` 标成 `verified`。
- 不要提交非 WebP、或文件名与词条 ID 不一致的图片。
- 不要为了主题跨界修改既有词条 ID 或 `category` 前缀。
- 正文「视觉与绘制要点」优先描述身体与布料的咬合关系、材质响应与结构张力；每张图另需明确概念、动作/状态、镜头与第一眼主焦点，避免空泛的 sexy / beautiful 类表述。
- 动态姿势必须交代动作动词、动作阶段、支撑脚与重心；布料褶皱必须能追溯到固定点、材料属性、受力方向或重力，不得用无来源的飞扬特效替代人体与服装动力学。
- 不要把低机位、3/4 侧面、全身三视图和统一色卡固定为所有资产的模板；按概念选择视觉模式，允许有理由的局部裁切、特写和非对称排版。
- 成人主题服装图像必须使用明确成年角色，按词条 `exposure_level` 忠实呈现覆盖结构，不擅自增加遮挡或开口；不描绘露骨性行为。
- 新增关系边必须带 `rationale`，并如实填写证据状态；无外部证据时保持 `needs_review` 与 `evidence_gap`。
- 变更 schema、标签字典或关系图后，必须跑通 `validate.py` 与 `build_index.py` 再视为完成。

---

## 6. 完成定义（Definition of Done）

### 词条变更完成

- Frontmatter 通过 schema 校验
- 所有标签与 facet 均已注册
- 正文至少包含清晰的结构解构与可执行的视觉要点
- `python3 scripts/validate.py` 与 `python3 scripts/build_index.py` 通过

### 配图完成

- 文件存在于正确路径，文件名 = 词条 ID，格式为 WebP
- 通过 `docs/ASSET_PRODUCTION_SPEC.md` 硬性门槛
- 通过 `docs/IMAGE_CREATION_GUIDE.md` 的张力与咬合检查
- 通过 `docs/DOUJINSHI_EDITORIAL_VISUAL_SYSTEM.md` 的 7 项 QC：总分 ≥22/28，结构忠实度与身体—服装张力均 ≥3/4，且无硬性失败项
- `python3 scripts/audit_images.py` 与 `python3 scripts/build_asset_manifest.py` 通过

仅有词条、提示词、视觉 brief、草图或临时预览，不计入配图完成。
