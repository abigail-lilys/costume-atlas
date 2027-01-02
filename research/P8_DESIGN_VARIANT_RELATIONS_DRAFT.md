# Costume Atlas P8 研究草案：设计原型与变体关系层

**状态：研究提案，不是已合并的仓库变更**  
**目标：把“服装是什么”与“某个具体设计如何从另一个设计变来”分开建模。**

## 1. 为什么需要 P8

当前 Costume Atlas 已有三维分类：

- `garment_forms`：服装物理形态；
- `style_themes`：视觉主题与设计语言；
- `wearing_contexts`：穿着/表现语境。

同时，`schemas/relations.yaml` 管理语义节点之间的上下位、常见组合、结构相似和冲突提示。这里的节点来自标签注册表与 facet 注册表，例如 `form.bodysuit`、`theme.bunny_girl`、`opening.backless`。

但具体词条是另一种对象：例如 `ANI-01`（经典兔女郎）和 `ANI-02`（逆兔女郎）。它们都使用 `theme.bunny_girl`，但 ANI-02 明确保留兔耳、领结、袖口、网袜等识别锚点，同时反转躯干覆盖方式。现有语义关系图不能直接表达“ANI-02 是 ANI-01 的设计变体”，因为词条 ID 并不是当前语义节点。

因此，不能只在现有关系类型里增加一个 `variant_of` 就结束。那会把“标签概念关系”与“具体作品/词条之间的关系”混在一起。

## 2. P8 设计原则

1. **双层图，边界清楚。** 保留现有概念关系图；另建词条关系图。两层可以互相引用，但不能混用端点。
2. **变体不是别名。** “逆兔女郎”不是“经典兔女郎”的同义词，而是保留部分识别锚点、同时改变覆盖拓扑或构造逻辑的独立设计。
3. **变体不是简单下位词。** `narrower_than` 用于概念范围；`variant_of` 描述具体设计之间的原型/变体关系。
4. **描述的是设计谱系，不是历史考证。** `variant_of` 仅表示图鉴策展层面的设计家族关系，不声称真实世界的发明先后、文化源流或作者影响关系。
5. **关系要可解释。** 每条边必须说清保留了哪些识别锚点、改变了哪些结构/视觉维度，以及判断依据。
6. **不把编辑判断伪装成证据。** 初始关系统一 `editorial_hypothesis / needs_review`，不自动升为 verified。
7. **扩展必须渐进。** 第一版只引入 `variant_of`；混合、致敬、结构相似等其他词条关系待出现真实案例后再定义。

## 3. 第一版关系类型

### `variant_of`（设计变体）

- 方向：有向，`source_entry` 是变体，`target_entry` 是其设计原型。
- 适用条件：能指出至少一个明确保留的原型识别锚点，并能指出一个或多个有意义的结构/视觉变换。
- 不适用：只有配色不同、材质替换或配件增减，但没有形成可辨认设计分支；这种情况先作为同一词条的变体矩阵，不必新建词条关系。
- 默认不改变检索主排序。后续可提供显式“显示相关变体”开关，避免普通查询被大量衍生条目淹没。

### 暂不加入的关系

- `inspired_by`：容易被读成真实历史影响，需要外部来源支持。
- `hybridizes_with`：适合两个原型被明确混合的设计，但需要先定义混合方向和多父节点行为。
- `shares_construction_with`：结构相似不等于设计谱系，应等有足够案例后再作为独立关系。

## 4. 首个试点：ANI-02 → ANI-01

| 项目 | 试点内容 |
|---|---|
| 变体 | `ANI-02` 逆兔女郎 |
| 原型 | `ANI-01` 经典兔女郎 |
| 保留锚点 | 兔耳、领结、假袖口、兔女郎主题符号、网袜/腿部装饰语言 |
| 主要变换 | 躯干覆盖拓扑由传统连体衣转为极简绑带/局部几何遮挡；识别重心由主体衣片转向符号配饰与身体中轴 |
| 关系含义 | 同一设计家族中的高辨识度结构变体，不表示历史起源判断 |
| 初始证据状态 | `editorial_hypothesis` / `needs_review` |

这个案例有价值，因为当前词条正文已经明确写了“对经典兔女郎遮挡区域做拓扑反转，并保留全部标志性符号配饰”。关系层是把已存在的编辑知识结构化，而不是凭空发明新分类。

## 5. 建议的数据文件

新增独立文件：`schemas/entry_relations.yaml`

```yaml
version: 0.1.0
relation_types:
  variant_of:
    zh: 设计变体
    direction: directed
    description: A specific entry is a recognizable design variant of another entry.
    query_expansion: opt_in

relations:
  - source_entry: ANI-02
    type: variant_of
    target_entry: ANI-01
    rationale: >-
      逆兔女郎保留经典兔女郎的兔耳、领结、假袖口与腿部装饰识别锚点，
      同时反转躯干覆盖拓扑，形成独立且可识别的结构变体。
    retained_anchors:
      - 兔耳
      - 领结
      - 假袖口
      - 腿部网袜装饰
    transformations:
      - 躯干覆盖拓扑反转
      - 主体衣片缩减为局部几何遮挡或细带结构
    evidence_basis: editorial_hypothesis
    review_status: needs_review
    evidence_records: []
    evidence_gap: 当前依据为项目词条内部的策展性结构分析，尚无独立审校记录。
    reviewed_by: null
    reviewed_at: null
    review_note: ''
```

`retained_anchors` 与 `transformations` 第一版先保留为解释性文本，不急着再造一批受控标签。等积累到足够多关系样本，再决定是否将它们规范化为可筛选维度。

## 6. 校验与索引要求

### 校验器

- `source_entry`、`target_entry` 必须引用现有且唯一的词条 ID。
- 不允许自环、重复边或缺少 `rationale`。
- `variant_of` 必须有向；同一对词条不能同时出现正反两条 `variant_of`。
- 设计变体关系不得形成循环。
- `review_status`、`evidence_basis`、`evidence_records`、`evidence_gap` 沿用 P5/P6 证据治理规则。
- `verified` 仍必须具备可追溯来源、审核人和日期；不能因为这是编辑性分类就降低门槛。
- 校验失败时不得覆盖既有 `web/data.js` 和 `dist/atlas_ai.json`。

### 索引

建议在 `dist/atlas_ai.json` 增加独立的 `entry_relations`，不要塞入现有 `semantic_registry.relations`。

每个 entry 可附加：

- `related_entries`：关系摘要，用于详情页展示；
- `variant_parent_ids`：直接原型 ID；
- `variant_child_ids`：直接衍生变体 ID。

这些字段由构建脚本生成，Markdown Frontmatter 不重复维护，避免双份事实源。

### 检索与前端

- 默认搜索仍维持当前确定性别名/词法/概念关系逻辑，不自动把整条变体支系注入排名。
- 详情页新增独立区域：**设计原型与变体**。
- 从 ANI-02 详情可跳转 ANI-01 原型；ANI-01 可展示其变体 ANI-02。
- CLI 后续可新增显式参数，例如 `--include-variants`，再决定一跳还是递归展开。
- UI 必须把“概念关系”和“词条关系”分区展示，不能都笼统叫“关联标签”。

## 7. 最小测试集

1. **正常关系**：ANI-02 `variant_of` ANI-01 能通过校验，并在索引中双向生成父/子关联摘要。
2. **未知端点**：把 target 改为不存在的 ID，校验失败，旧索引保持不变。
3. **自环**：ANI-02 指向自身，校验失败。
4. **循环**：ANI-02 → ANI-01，同时 ANI-01 → ANI-02，校验失败。
5. **关系隔离**：现有 93 个语义节点和 16 条概念关系统计不变；新词条关系不混入 `semantic_registry.nodes`。
6. **搜索默认稳定**：不带相关变体参数时，原有 P0–P7 检索用例排名不变。
7. **显式扩展**：带 `--include-variants` 时，查询 ANI-01 可以返回 ANI-02，并标注该结果来自 `variant_of` 关系，而非直接标签命中。
8. **证据门禁**：未审核的编辑假设保持 `needs_review`；不得自动显示为 verified。

## 8. 实施顺序

1. 建立 `schemas/entry_relations.yaml` 与独立校验函数；只录入 ANI-02 → ANI-01。
2. 构建 `entry_relations` 索引并补齐上述测试。
3. 在 Web 详情页展示原型/变体关系，不修改现有搜索默认排序。
4. 根据真实浏览反馈决定是否启用 `--include-variants` 和 UI 过滤器。
5. 再选择第二个家族作为扩展试点，例如旗袍家族；先新增明确独立的变体词条，再建立关系，不为了填图谱而虚构词条。

## 9. 本轮不做什么

- 不修改现有 93 个语义节点、16 条概念边和三维 facet。
- 不新增泛化的 `variant` 标签来替代具体关系。
- 不把 `subtype` 自由文本直接当作可验证关系。
- 不把材质替换、配色变化一律拆成独立词条。
- 不声称图片已生成、术语已获专家确认或设计关系已获历史证实。

## 10. 完成定义

P8 第一小步只有在以下条件全部满足时才算完成：独立关系文件通过校验；ANI-02 → ANI-01 被索引；概念图谱统计不变；默认检索回归测试通过；详情页可以区分展示原型和变体；证据状态仍准确显示。
