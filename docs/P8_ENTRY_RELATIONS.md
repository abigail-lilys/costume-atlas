# P8 — 词条级设计原型与变体关系

**状态：本地补丁提案；待在目标仓库运行完整回归后再合并。**

P8 新增第二层关系：词条关系。它与 `schemas/relations.yaml` 中的语义概念关系严格分离。

- 概念关系端点是 `form.*`、`theme.*`、`mat.*`、`opening.*` 等概念节点。
- 词条关系端点是 `ANI-01`、`SWM-02` 等具体图鉴词条。
- `variant_of` 是有向关系，source 是变体，target 是原型。
- 第一条试点为 `ANI-02 -> ANI-01`，代表逆兔女郎保留兔耳、领结、假袖口和腿部装饰识别锚点，同时反转躯干覆盖拓扑。
- 初始状态保持 `editorial_hypothesis / needs_review`，不将策展判断伪装成外部证据或专家确认。
- 变体关系默认不影响检索排序；本补丁只生成独立的 `entry_relations` 索引与每个词条的父/子关联字段。

## 新增文件

- `schemas/entry_relations.yaml`：词条级关系的唯一事实源。
- `scripts/entry_relations.py`：关系校验和索引构建。
- `tests/test_p8_entry_relations.py`：8 项关系层测试。

## 新增索引字段

- 顶层 `entry_relations`：包含关系类型、关系边、证据状态和计数。
- 每个 entry 增加 `related_entries`、`variant_parent_ids`、`variant_child_ids`。
- `semantic_registry.nodes` 与 `semantic_registry.relations` 不增加任何词条 ID。
- AI 索引版本升为 `3.5.0`，`registry_versions.entry_relations` 记录独立注册表版本。

## 验证

```bash
python3 scripts/validate.py
python3 scripts/build_index.py
python3 -m unittest tests.test_p8_entry_relations -v
python3 -m unittest discover -s tests -v
```

完整通过后，才能把 P8 计为完成。Web 详情页分区展示、CLI 显式变体扩展、第二个服装家族均留待后续阶段。
