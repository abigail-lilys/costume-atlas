# Stage03 P4：组合检索、关系路径与向量适配层

## 1. 目标与边界

P4 在 P3 确定性语义检索之上增加：

- 多维 facet / 标签组合筛选，支持 AND 与 OR；
- 依据关系类型逆向定义进行 BFS 最短路径查询，并返回每条边的理由与审核状态；
- 多义别名诊断，不静默选择候选节点；
- provider-neutral 向量检索协议，允许宿主应用注入模型或向量数据库适配器；
- 关系证据状态治理，区分编辑假设与已审核关系。

本轮没有内置 embedding 模型、API、数据库或向量索引。默认运行仍是离线确定性检索。

## 2. 组合筛选

Python API：`semantic_registry.semantic_search(query, payload, filters=None, filter_mode="AND", category=None)`。

`filters` 使用词条 Frontmatter 字段名到 ID 列表的映射，例如：

```python
filters = {
    "garment_forms": ["form.bikini"],
    "style_themes": ["theme.cow_print"],
    "wearing_contexts": ["context.swimwear"],
}
```

- AND：所有选中 ID 都必须出现在对应词条字段；
- OR：任一选中条件成立即可；
- `category` 始终作为附加的目录限制，与语义查询和 facet 过滤取交集。
- `tags_any` 是便捷字段，用于跨结构/材质/配件/状态标签按 ID 匹配。

CLI 示例：

```bash
python3 scripts/query_atlas.py "奶牛纹比基尼" \
  --form form.bikini --theme theme.cow_print --context context.swimwear --mode AND
python3 scripts/query_atlas.py "前拉链" --structure-tag closure.front_zip --category SWM
python3 scripts/query_atlas.py "乳胶" --material mat.latex --theme theme.latex
```

注意：组合筛选是严格约束；查询文本本身仍按 P3 直接概念 + 一跳关系评分。

## 3. 多义别名诊断

注册表当前有 352 个规范化检索词项，其中 12 个词项映射到多个节点，例如 `latex` 同时指向材料 `mat.latex` 与主题 `theme.latex`。这属于不同语义维度共用术语的情况，不应自动丢弃其中一个候选。

`semantic_registry.alias_collisions` 导出所有多义词项。`diagnose_query_aliases()` 只报告当前查询实际命中的歧义词，并列出候选节点 ID、类型与中文名称。用 `--material`、`--theme` 等字段辅助消歧。

运行完整审计：

```bash
python3 scripts/audit_semantics.py
```

审计报告是结构一致性审计，不代替专业人员对别名是否自然、是否符合行业术语的判断。

## 4. 关系路径查询

```bash
python3 scripts/query_atlas.py --path-from "比基尼" --path-to "泳装" --max-depth 2
python3 scripts/query_atlas.py --path-from form.bikini --path-to context.swimwear --max-depth 1
```

路径查询：

- 接受节点 ID 或规范化别名；
- 对多义别名保留所有起终点候选，并在输出中标记歧义；
- 使用关系类型 `inverse` / `symmetric` 规则建立双向遍历；
- 采用 BFS 返回最短路径；
- 每条边返回关系类型、rationale、evidence_basis 与 review_status。

当前最多建议查询 3 层，CLI 上限为 8 层。路径存在不代表两个节点等价；路径语义仍取决于各条边的类型。

## 5. 关系证据治理

`schemas/relations.yaml` 版本为 1.1.0。每条关系必须包含：

- `evidence_basis`：`editorial_hypothesis`、`curatorial_definition`、`corpus_observation` 或 `external_source`；
- `review_status`：`needs_review`、`verified` 或 `rejected`。

本轮现有 16 条关系全部设为 `editorial_hypothesis` / `needs_review`。它们可用于探索性路径和检索建议，但不得被描述为已验证知识。若标记 `verified`，不能继续使用 `editorial_hypothesis` 作为唯一依据。

## 6. 向量检索适配协议

`scripts/retrieval_backends.py` 定义 `VectorSearchBackend` Protocol：

```python
class VectorSearchBackend(Protocol):
    name: str
    def search(self, query: str, entries: list[dict], limit: int) -> list[dict]:
        ...
```

适配器返回 `{ "id": entry_id, "score": similarity_score }` 列表。`hybrid_search()` 将确定性语义得分与向量得分归一化后加权融合；未知词条 ID、非法分数会被忽略。传入 `vector_backend=None` 时回退至确定性搜索。

宿主项目负责模型、嵌入生成、持久化、权限、删除与数据同步。本项目不存放 API 密钥，也不强制增加外部运行依赖。

## 7. 索引契约 3.3.0

`retrieval` 新增：

- `supported_filters` 与 `filter_modes`；
- `graph_path_max_depth_default`；
- `vector_adapter` 合约、是否包含 embedding 和 provider 状态；
- `semantic_registry.alias_collisions` 多义词项映射。

关系 registry 版本升至 1.1.0。词条 Frontmatter Schema 仍为 3.1.0，P4 没有改动任何词条字段。

## 8. 验证命令

```bash
python3 scripts/validate.py
python3 scripts/build_index.py
python3 scripts/audit_semantics.py
python3 scripts/query_atlas.py "奶牛纹比基尼" --form form.bikini --theme theme.cow_print --context context.swimwear --mode AND
python3 scripts/query_atlas.py --path-from "比基尼" --path-to "泳装" --max-depth 2
python3 -m unittest discover -s tests -v
```

P4 新增测试覆盖 AND/OR 组合筛选、别名歧义、最短路径、关系审核元数据、无向量服务回退、外部适配器融合、无效向量行过滤以及 CLI 输出。

## 9. 不在本轮范围内

- 不训练或选择具体 embedding 模型；
- 不连接云向量数据库；
- 不把现有编辑假设关系自动升级为 verified；
- 不更改现有词条 ID、图像或 P0–P3 兼容字段。
