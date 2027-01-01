# Stage03 P3：语义别名、生命周期与关系网络

## 1. 目标与边界

P3 在 P1/P2 的稳定 ID、三维 facet、四组规范结构标签之上增加可解释的语义层：

- 别名：把中、日、英文常见写法、俗称和检索同义词归一到规范 ID。
- 生命周期：用 `active`、`deprecated`、`retired` 描述受控词汇的使用状态。
- 关系图：记录上下位、常见组合、结构相似和需要人工复核的冲突关系。
- 检索扩展：对命中的节点做有限的一跳关系扩展，并保留扩展证据与理由。

P3 使用确定性词典与关系图扩展，不包含向量嵌入，也不声称具备机器学习语义模型能力。

## 2. 数据源

### `schemas/tags.yaml`

`governance` 管理语义治理：

- `version`：别名与生命周期注册表版本。
- `aliases[]`：`term`、`locale`、`target`；目标必须是已注册节点。
- `lifecycle.default_status`：默认 `active`。
- `lifecycle.overrides`：只记录非默认状态；`deprecated` / `retired` 必须提供原因，replacement（若提供）必须指向有效节点。

生命周期约定：

| 状态 | 当前词条能否继续引用 | 校验行为 | 检索行为 |
|---|---|---|---|
| active | 可以 | 正常 | 正常 |
| deprecated | 暂时可以 | 输出警告，便于安排迁移 | 保留旧词命中 |
| retired | 不可以 | 阻断校验与索引构建 | 不应新增引用；历史迁移需先处理 |

默认状态为 active，因此只有需要治理的节点才需写入 override。deprecated 是迁移期而不是即时删除；retired 则是硬门禁。

### `schemas/relations.yaml`

每条关系包含 `source`、`type`、`target`、`rationale`。关系类型定义：

- `narrower_than`：有向；命中更具体的节点时可扩展到上位节点。
- `broader_than`：为 `narrower_than` 的逆关系保留类型。
- `commonly_combined_with`：对称；用于常见组合的一跳扩展，不代表等价。
- `structurally_similar_to`：对称；可用于相似结构的一跳扩展。
- `conflicts_with`：对称；不参与检索扩展，只产生人工复核提示。

校验器检查节点注册、关系类型、理由、重复边、自环和 `narrower_than` 环路。冲突共现只提示、不自动拒绝，因为拼接或混合材质设计可能合理。

## 3. 当前首批关系与别名

- 40 条显式别名；索引总计 351 个规范化检索词条（含节点中、日、英文名称和 ID）。
- 93 个语义节点，覆盖旧标签、P2 结构标签与 P1 三维 facet。
- 16 条有理由说明的关系边。
- 当前生命周期 override 为 0，所有节点默认 active；生命周期机制由自动化测试验证。
- 当前冲突规则示例：`mat.latex` 与 `mat.ribbed_knit` 同时出现时提示人工检查，不直接判错。

关系是可维护的知识主张，不是绝对规则。修改关系时应更新 rationale 并复核是否会造成检索扩展过宽。

## 4. 索引契约 3.2.0（P3 基线）

`dist/atlas_ai.json` 与 `web/data.js` 增加：

- `semantic_registry.nodes`：节点的中、日、英文名称、说明、状态和替代节点。
- `semantic_registry.alias_index`：规范化词项到节点 ID 列表的映射；规范名称可能天然存在多义映射。
- `semantic_registry.relation_types` / `relations`：关系定义、边及 rationale。
- `semantic_registry.legacy_cut_migrations`：旧 `cut.*` 查询词到 P2 结构标签的兼容映射。
- 每条 entry 的 `semantic_node_ids`、`semantic_terms`、`semantic_descriptions`。
- `retrieval.method`：`alias-aware-lexical-plus-one-hop-relation-expansion`。

`schema_version` 升至 `3.2.0`；词条 JSON Schema 本身仍为 `3.1.0`，因为 P3 未增加 Frontmatter 字段。

## 5. 查询方式

先构建索引：

```bash
python3 scripts/validate.py
python3 scripts/build_index.py
```

再执行语义查询：

```bash
python3 scripts/query_atlas.py "奶牛纹比基尼" --limit 5
python3 scripts/query_atlas.py "前拉链" --no-expand-relations
```

检索采用直接别名命中优先、关系扩展次之的确定性评分，并返回 `direct_matches`、`related_matches`、`matched_terms` 和 `expansion_evidence`。关系扩展可以关闭。若查询没有匹配到词典词项，则退回 `search_blob` 的全文包含匹配。

Web 搜索框也使用同一份 alias index 与关系类型定义；详情面板展示关联概念及关系理由。

## 6. 验证

```bash
python3 scripts/validate.py
python3 scripts/build_index.py
python3 -m unittest discover -s tests -v
python3 scripts/query_atlas.py "奶牛纹比基尼"
python3 scripts/audit_images.py
python3 scripts/build_asset_manifest.py
```

P3 自动化覆盖别名规范化、查询扩展、旧标签迁移、关系图完整性与环路检测、deprecated/retired 行为、冲突人工复核、未知关系端点阻断、索引保护和 CLI 可解释输出。

## 7. 不在本轮范围内

- 不迁移或重命名现有词条 ID、旧标签 ID、category 或文件路径。
- 不自动删除 deprecated/retired 节点；需先安排显式迁移。
- 不建立向量数据库或声称自然语言 embedding 检索已实现。
- 不改动图片资产；覆盖率由资产审计独立报告。


## P4 维护说明

P4 将关系表升级至 1.1.0，为每条关系增加 `evidence_basis` 与 `review_status`。当前 16 条均明确标记为 `editorial_hypothesis` / `needs_review`；这是待审核的编辑假设，不是外部证据或已验证事实。P4 细节见 `docs/P4_RETRIEVAL.md`。
