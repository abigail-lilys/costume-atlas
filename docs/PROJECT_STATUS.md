# Costume Atlas — 项目状态

## 当前数据规模

- 词条：22
- 兼容目录分类：7（ANI、UNI、SWM、LIN、FAN、BND、TRD），原有 ID 与文件分组保留
- 结构标签：35 个兼容旧标签 + 10 个 P2 规范结构标签（3 轮廓构型、5 开口、1 闭合、1 连接）
- 三维分类：48 个注册值（15 个服装形态、20 个风格主题、13 个使用语境）
- 校验：使用 `jsonschema.Draft202012Validator` 执行 Draft 2020-12；22/22 词条通过
- P3/P4/P5 语义治理：93 个节点、41 条显式别名、352 个规范化检索词项、12 组多义别名、16 条关系边；41 条显式别名与 16 条关系均保留待审核状态及证据缺口
- 索引：schema_version 3.4.0；所有原有标签、facet、语义别名和结构描述进入检索字段，附关系图与扩展证据
- 构建门禁：校验失败时终止，且不覆盖已有索引
- 自动化测试：P0–P5 共 50 项测试：P0 3/3、P1 7/7、P2 7/7、P3 11/11、P4 12/12、P5 10/10，均按模块独立运行通过；一次整套 discover 在当前执行环境达到时限，因此按模块结果记录，不宣称单次全量 discover 通过

## 配图资产状态

| 词条 ID | 分类 | 文件 | 尺寸 |
|---|---|---|---|
| ANI-01 | ANI | `images/01-animal/ANI-01.webp` | 1199 × 1312 |
| ANI-03 | ANI | `images/01-animal/ANI-03.webp` | 1312 × 1199 |
| UNI-01 | UNI | `images/02-uniform/UNI-01.webp` | 1312 × 1199 |

- 配图覆盖率：3 / 22（13.6%）
- 待补配图：19
- P2、P3、P4、P5 均未修改图像资产；P5 保留此前资产基线。

## 重要设计约定

- `category` 是兼容旧 ID、目录和历史检索的 legacy 字段，不再被视为完整、互斥的语义分类。
- `garment_forms` 描述物理服装形态，`style_themes` 描述主题/设计语言，`wearing_contexts` 描述穿着语境；三个维度均可多选。
- `schemas/tags.yaml` 管理旧目录分类、结构标签、迁移映射、别名与生命周期；`schemas/facets.yaml` 管理三维分类注册值；`schemas/relations.yaml` 管理关系图及证据/审核状态。
- 目前 12 组规范化别名存在多义映射，检索保留候选并提示通过维度筛选消歧；不静默选取。
- 41 条显式别名当前均为 `active` / `needs_review` / `editorial_hypothesis`；active 代表可查询，不代表已由行业专家审定。
- 16 条关系均具有 `evidence_records: []` 与 `evidence_gap`，明确表示尚无独立证据记录；未来 verified 必须提供来源、审核人和日期。
- 内部检索评测集含 18 条正向与 1 条负向案例，当前 top1 accuracy 1.000、MRR@10 1.000、Recall@5 1.000、negative no-hit accuracy 1.000；该结果受小规模内部判断集限制，不可外推为实际用户质量。
- 16 条关系均标记 `editorial_hypothesis` / `needs_review`，是可解释探索提示，不是已验证知识。
- 详细映射矩阵与迁移原则见 `docs/P1_FACETS_MIGRATION.md`；语义治理规则见 `docs/P3_SEMANTIC_NETWORK.md`。

## 构建命令

```bash
python3 -m pip install -r requirements.txt
python3 scripts/validate.py
python3 scripts/build_index.py
python3 scripts/query_atlas.py "奶牛纹比基尼" --form form.bikini --theme theme.cow_print --context context.swimwear --mode AND
python3 scripts/query_atlas.py --path-from "比基尼" --path-to "泳装" --max-depth 2
python3 scripts/audit_semantics.py
python3 scripts/evaluate_retrieval.py --output dist/retrieval_eval.json
python3 scripts/audit_images.py
python3 scripts/build_asset_manifest.py
python3 -m unittest discover -s tests -v
```

## 下一步

1. 人工复核 12 组多义别名与 16 条待审核关系，并逐步补充日文同义词。
2. 如有实际数据/资源，再接入经过评估的 embedding 模型与向量后端；保持确定性检索独立可用。
3. 在不改变现有 ID 的前提下，扩大词条与关系图覆盖。
4. 按配图规范补齐 19 张缺失图像，并持续运行资产清单检查。
5. 人工审校显式别名与关系边；只有提供可追溯来源和审核记录后才可升级为 verified。
