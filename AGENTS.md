# AGENTS.md — Costume Atlas AI Integration Protocol

## 1. Repository Purpose

本仓库以 Markdown + YAML Frontmatter 管理二次元服装结构与视觉设计知识，生成 Web 与 AI/RAG 检索索引。
仓库中的词条以结构、材质、剪裁、视觉线索和多语标签为主；图片资产统一放在 `images/`。

## 2. Sources of Truth

1. **旧目录分类与结构标签**：`schemas/tags.yaml`。所有旧版 `tags_*` 字段必须使用其中注册的规范化 ID，例如 `cut.highleg`、`mat.pvc`。
2. **字段与类型约束**：`schemas/entry.schema.json`，采用 JSON Schema Draft 2020-12。
3. **三维分类词汇**：`schemas/facets.yaml`。`garment_forms`、`style_themes`、`wearing_contexts` 只能使用已注册 ID。
4. **规范结构标签**：`schemas/tags.yaml` 中的 `structure_dimensions`。四个字段为 `tags_silhouette`、`tags_opening`、`tags_closure`、`tags_connection`；`legacy_cut_migrations` 是全部旧 `cut.*` 标签的强制映射表。新查询优先使用这四个字段，`tags_cut` 只为兼容保留。
5. **语义治理与关系图**：`schemas/tags.yaml` 的 `governance` 管理别名与生命周期；`schemas/relations.yaml` 管理上下位、常见组合、结构相似和冲突提示。每条关系必须包含 rationale。
6. **P5 别名证据治理**：`governance.aliases` 每条记录必须声明 `status`、`review_status`、`evidence_basis`、`evidence_records` 与待审核时的 `evidence_gap`。`needs_review` 别名仍可用于兼容检索，但不得称为专业确认术语；`retired` 或 `rejected` 别名不得进入实时解析索引。标记 `verified` / `rejected` 必须有审核人、ISO 日期和来源记录；编辑假设不得标记为 verified。
7. **关系来源账本**：`schemas/relations.yaml` 每条边保留 `rationale`、`evidence_basis`、`review_status`、`evidence_records`、`evidence_gap`。`verified` / `rejected` 必须记录 reviewer、reviewed_at 和 provenance evidence；不能把编辑性理由伪装成外部来源。
8. **稳定 ID**：`<CATEGORY_CODE>-<2位数字>`，例如 `ANI-01`、`UNI-04`、`SWM-02`。文件名格式为 `<ID>-<slug>.md`。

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
      python3 scripts/query_atlas.py "奶牛纹比基尼" --form form.bikini --theme theme.cow_print --context context.swimwear --mode AND
   python3 scripts/query_atlas.py --path-from "比基尼" --path-to "泳装" --max-depth 2
   python3 scripts/audit_semantics.py
   python3 -m unittest discover -s tests -v
   python3 scripts/audit_images.py
   python3 scripts/build_asset_manifest.py
   ```

5. 构建产物：
   - `web/data.js`：供 `web/index.html` 本地加载；
   - `dist/atlas_ai.json`：供外部 AI / RAG / Prompt 工作流读取，当前 `schema_version` 为 `3.4.0`；包含 `semantic_registry`、entry `semantic_node_ids` 和解释性检索字段，并声明组合筛选与向量适配协议；
   - `dist/asset_manifest.json`：配图覆盖率与文件状态清单。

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
- 关系边必须引用已注册节点、带有 rationale，且 `narrower_than` 不得形成循环。
- `conflicts_with` 只产生人工复核提示，不自动拒绝，以兼容拼贴/混合材质设计。
- 语义检索是词典别名 + 一跳关系图的确定性扩展，不是内置向量嵌入检索。
- 多维过滤字段通过 `--form`、`--theme`、`--context`、`--structure-tag`、`--material` 等组合；`--mode AND|OR` 控制筛选语义。
- 关系路径查询使用 `--path-from` 与 `--path-to`；多义别名必须保留候选并显示歧义，不能静默挑选。
- `schemas/relations.yaml` 每条关系必须声明 `evidence_basis`、`review_status`、`evidence_records` 和 `evidence_gap`；未经审核的编辑假设不得标记为已验证。标为 `verified` / `rejected` 必须提供 reviewer、ISO 日期和可追溯来源记录。
- 内部检索基准位于 `eval/retrieval_cases.json`，由 `scripts/evaluate_retrieval.py` 运行；该集合只代表当前词条元数据回归，不是外部专业金标准。新增案例必须说明相关词条 ID、判断依据与负向样例。
- 外部向量服务只通过 `scripts/retrieval_backends.py::VectorSearchBackend` 注入；不将模型、密钥或向量数据库写入仓库。没有适配器时必须回退到确定性检索。
- 校验失败时不得覆盖既有 `web/data.js` 或 `dist/atlas_ai.json`。


## 5. P7 Blind Review and Visual Grounding

- `scripts/prepare_p7_review_packs.py` creates two independently shuffled retrieval review packs and two visual claim review packs. Reviewer packs must not contain P6 reference labels, source case IDs or entry IDs for candidates.
- `eval/p7/private/answer_key.json` is maintainer-only and must never be sent to annotators. The repository does not enforce filesystem access control; distribute reviewer packs separately.
- Retrieval ratings use 0–3; visual claim verdicts are `visible`, `not_visible`, `ambiguous`, or `not_assessable`. Missing ratings are missing data, never automatic negatives.
- `scripts/score_p7_reviews.py` reports exact agreement and Cohen's kappa (quadratic weighted for ordinal retrieval scores, nominal for visual verdicts). Disagreements require human adjudication.
- P7 visual claims are candidates copied from Frontmatter, not asserted visual truth. Annotators must inspect the actual image and record evidence regions. Missing-image entries are blocked until an image exists.
- Blind review results never automatically modify `schemas/tags.yaml`, `schemas/relations.yaml` or entry Frontmatter. Knowledge governance rules in P5/P6 remain authoritative.
