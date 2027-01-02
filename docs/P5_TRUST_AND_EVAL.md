# Stage03 P5：可信度治理与检索评测

## 1. 本轮目标

P5 不把“可检索”混同于“已证实”。本轮为两类语义主张建立可追踪的审校与来源账本，并为确定性检索加入小规模可重复评测。

- 别名（`governance.aliases`）：包含生命周期 `status`、`review_status`、`evidence_basis`、`evidence_records`、`evidence_gap`。
- 关系边（`schemas/relations.yaml`）：包含 `evidence_records`、`evidence_gap`、`reviewed_by`、`reviewed_at`、`review_note`。
- 检索索引：升级至 3.4.0，导出别名审校摘要、关系审核摘要与评测入口契约。

## 2. 别名审校契约

每条显式别名保留原有 `term`、`locale`、`target`，并新增：

- `status`: `active`、`deprecated`、`retired`；
- `review_status`: `needs_review`、`verified`、`rejected`；
- `evidence_basis`: `editorial_hypothesis`、`curatorial_definition`、`corpus_observation`、`external_source`；
- `evidence_records`: 来源记录数组；
- `evidence_gap`: 尚待补足的证据说明。

`active` 表示当前可以参与解析，不表示专业审校已经通过。`needs_review` 别名为兼容现有查询仍可检索，但诊断信息暴露它的审核状态。`retired` 与 `rejected` 别名保留在 registry 审计记录中，不进入实时解析索引。

当前 41 条显式别名全部保持 `active` / `needs_review` / `editorial_hypothesis`，均无独立来源记录。这是诚实的待审核基线，不是 41 条已确认术语。

## 3. 来源记录类型与审核门禁

`evidence_records` 支持以下记录类型：

- `external_source`：必须包含标题和有效 HTTP(S) URI；
- `internal_entry`：必须指向内部词条 ID 或文件路径；
- `corpus_observation`：必须写明数据集与正整数样本量；
- `expert_review`：必须记录审校人和 ISO 日期；
- `curatorial_definition`：必须记录策展/术语负责人和 ISO 日期。

将别名或关系标为 `verified` / `rejected`，还必须提供 `reviewed_by`、`reviewed_at` 和至少一条 provenance 记录。`editorial_hypothesis` 不得标为 `verified`。本轮没有为任何关系或别名虚构外部资料、审校人或日期。

当前 16 条关系全部保持 `editorial_hypothesis` / `needs_review`，并以 `evidence_gap` 明确记录“尚无独立来源或专家审核”。关系仍可用于探索性检索，但不能表述为外部证实的服装学事实。

## 4. 检索评测集

数据：`eval/retrieval_cases.json`。
运行：

```bash
python3 scripts/validate.py
python3 scripts/build_index.py
python3 scripts/evaluate_retrieval.py --output dist/retrieval_eval.json
```

评测集当前包含 19 项：18 条正向查询和 1 条明确负向查询。覆盖中文、英文别名、多义词消歧、结构标签、facet 组合筛选与无结果场景。

当前确定性检索结果：

| 指标 | 结果 |
|---|---:|
| 正向案例数 | 18 |
| 负向案例数 | 1 |
| Top-1 Accuracy | 1.000 |
| MRR@10 | 1.000 |
| Recall@5 | 1.000 |
| Negative No-Hit Accuracy | 1.000 |

**解释限制：** 这是根据当前 22 条词目元数据制作的小型内部回归集，相关性标签并非独立专家标注，也不是外部行业金标准。当前案例多为明确概念查询，尚未充分覆盖口语变体、错别字、长尾描述、跨语种混合语句和真实用户行为。不能把这些指标外推为产品上线质量或泛化能力。

## 5. 验收结果

- Draft 2020-12 与项目注册表校验：22/22 词条通过。
- 内部检索评测：18 个正向案例、1 个负向案例；Top-1 Accuracy 1.000、MRR@10 1.000、Recall@5 1.000、Negative No-Hit Accuracy 1.000。
- 分模块自动化测试：P0 3/3、P1 7/7、P2 7/7、P3 11/11、P4 12/12、P5 10/10，共 50/50。
- 一次整体 `unittest discover` 在当前执行环境触及时限；为避免把超时误报为通过，测试按模块分别运行并记录上述结果。
- Web 数据 JS 语法检查通过；图片资产覆盖率维持 3/22（13.6%），19 张缺失图像清单保持不变。

## 6. 与 P4 的兼容性

- 保留 22 个词条、所有稳定 ID、Frontmatter 字段和 3 张现有图片。
- 保留确定性词典检索、组合过滤、关系路径和向量适配协议。
- 保留 P4 关系边类型及其 rationale；仅补充来源/审校账本字段。
- `alias_index` 保持原有映射结构；新增 `alias_records`、`alias_record_index`、审校摘要供新消费者使用。

## 7. 下一步

1. 逐条核验 41 条显式别名，优先处理多义词与日文术语。
2. 对 16 条关系逐条寻找可靠来源或标记为 rejected / 保持 needs_review。
3. 扩充至少 50–100 条由多人独立判断的检索评测案例，分层覆盖精确术语、口语表达、多语种与负向查询。
4. 在拥有人工相关性标注后，比较确定性检索与真实 embedding 模型的离线指标。
5. 19 张缺失配图仍是独立资产任务，不以检索评测替代视觉资产质量。
