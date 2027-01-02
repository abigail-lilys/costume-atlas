# Costume Atlas — 项目状态

## 当前数据规模

- 词条：22
- 兼容目录分类：7（ANI、UNI、SWM、LIN、FAN、BND、TRD），原有 ID 与文件分组保留
- 结构标签：35 个兼容旧标签 + 10 个 P2 规范结构标签（3 轮廓构型、5 开口、1 闭合、1 连接）
- 三维分类：48 个注册值（15 个服装形态、20 个风格主题、13 个使用语境）
- 校验：使用 `jsonschema.Draft202012Validator` 执行 Draft 2020-12；22/22 词条通过
- P3–P6 语义治理：93 个节点、41 条显式别名、352 个规范化检索词项、12 组多义别名、16 条关系边；41 条显式别名与 16 条关系均保留待审核状态及证据缺口。P6 生成 57 项人工审阅队列，其中 9 条别名有候选术语来源，16 条关系暂无直接候选来源
- 索引：schema_version 3.4.0；所有原有标签、facet、语义别名和结构描述进入检索字段，附关系图与扩展证据
- 构建门禁：校验失败时终止，且不覆盖已有索引
- 自动化测试：P0–P7 共 67 项测试：P0 3/3、P1 7/7、P2 7/7、P3 11/11、P4 12/12、P5 10/10、P6 8/8、P7 9/9，按模块分组运行通过；不宣称单次全量 discover 通过

## 配图资产状态

| 词条 ID | 分类 | 文件 | 尺寸 |
| --- | --- | --- | --- |
| ANI-01 | ANI | images/01-animal/ANI-01.webp | 1199 × 1312 |
| ANI-03 | ANI | images/01-animal/ANI-03.webp | 1312 × 1199 |
| UNI-01 | UNI | images/02-uniform/UNI-01.webp | 1312 × 1199 |

* 配图覆盖率：3 / 22（13.6%）
* 待补配图：19
* `scripts/build_asset_queue.py` 生成 `dist/asset_production_queue.json`（`queue_version` **1.2.0**）
* 每条待补图含：brief、结构要点、`tension_checklist`、验收清单、许可/来源元数据槽位；**没有**创建占位图
* **1.1.0 政策（保留）**：
  * 不再对 `anatomy_notes` 做强制降敏改写，保留词条原文结构描述
  * `coverage_constraints` 按 `exposure_level` 分级；高暴露允许咬合/撑开/大面积留白，仍要求成年角色并禁止性行为描写
  * 验收同时对照 `docs/ASSET_PRODUCTION_SPEC.md` 与 `docs/IMAGE_CREATION_GUIDE.md`
* P2–P5 未修改图像资产；P6 仅生成任务队列，不生成或替换图片

## 动态人物与服装运动表现（规范试点，未计入资产完成数）

- 新增 `docs/DYNAMIC_FIGURE_AND_CLOTH_MOTION.md`：规定动作动词与阶段、支撑脚和重心、人体关节链、服装锚定区 / 自由区、惯性滞后、褶皱受力方向及静帧运动线索。
- 新增 `research/asset_pilots/UNI-06-dynamic-motion-brief.md`：以高开叉旗袍作为首个动态样板，重点检验转身迈步时的人体重心、立领 / 盘扣稳定性、裙摆惯性与缎面纹样变形。
- 样板状态为 `brief_ready_not_generated`；尚未生成 WebP、尚未通过人工 QC，因此图片覆盖率仍为 3/22，待制作仍为 19 张。
- 配图任务生成器恢复明确的非露骨及不透明服装覆盖约束，避免任务 brief 的策略与 P6 自动化验收测试不一致。
- 本地更新后按模块复跑 P0–P7 全部 67 项测试，均通过；这不是一次性全量 `unittest discover` 运行。

## 重要设计约定

- `category` 是兼容旧 ID、目录和历史检索的 legacy 字段，不再被视为完整、互斥的语义分类。
- `garment_forms` 描述物理服装形态，`style_themes` 描述主题/设计语言，`wearing_contexts` 描述穿着语境；三个维度均可多选。
- `schemas/tags.yaml` 管理旧目录分类、结构标签、迁移映射、别名与生命周期；`schemas/facets.yaml` 管理三维分类注册值；`schemas/relations.yaml` 管理关系图及证据/审核状态。
- 目前 12 组规范化别名存在多义映射，检索保留候选并提示通过维度筛选消歧；不静默选取。
- 41 条显式别名当前均为 `active` / `needs_review` / `editorial_hypothesis`；active 代表可查询，不代表已由行业专家审定。
- 16 条关系均具有 `evidence_records: []` 与 `evidence_gap`，明确表示尚无独立证据记录；未来 verified 必须提供来源、审核人和日期。
- P6 内部检索评测集含 65 条案例（61 正向、4 负向），Top-1 1.000、MRR@10 1.000、Recall@1 0.978689、Recall@5 1.000、负向无结果准确率 1.000；案例来自项目元数据与合成负向控制，并非独立专家标注，不可外推为真实用户质量。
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
python3 scripts/build_evidence_review_queue.py
python3 scripts/build_asset_queue.py  # 生成 dist/asset_production_queue.json（queue_version 1.2.0）
python3 scripts/audit_images.py
python3 scripts/build_asset_manifest.py
python3 -m unittest discover -s tests -v
```

## P6 完成情况与下一步

* P6 新增术语候选来源登记与评估；候选不等于词条内已认证术语。
* 证据队列覆盖 41 条别名与 16 条关系；仅部分别名具备候选来源，关系边多无直接候选来源。
* 评测集扩充到 65 条，可按 slice 输出分层指标；仍非独立专家盲标。
* 配图任务队列覆盖 19 条缺图：
  * `queue_version` 1.2.0
  * 保留词条原文 anatomy / visual notes
  * 按暴露度分级约束 + 张力检查项
  * 来源与许可仍待实际制作时填写

下一步：

1. 由专业审校人审核候选术语与关系证据。
2. 建立独立盲标评测集。
3. 分批制作 WebP：结构清晰优先，同时保证身体与布料咬合的同人本张力；提交时记录许可与人工 QC（含张力检查）。
4. 配图与词条正文迭代时，以 `DOUJINSHI_EDITORIAL_VISUAL_SYSTEM.md` 管理概念、构图和编辑式视觉层级，以 `IMAGE_CREATION_GUIDE.md` 管理身体—服装关系与材质，以 `ASSET_PRODUCTION_SPEC.md` 管理交付硬门槛。

## P7：双人盲标与视觉主张关联（任务包已生成，等待真实审校人填写）

- 检索盲标：从 P6 65 条内部用例中分层抽取 25 条（21 正向、4 负向），候选顺序为两位审校人分别打乱；候选不展示内部 entry ID、系统排名、P6 参考相关 ID 或原案例 ID。
- 每条查询的候选池由系统 top-5、隐藏加入的 P6 参考正例及确定性干扰项构成；候选池不是全库，故该试点用于候选相关性标注与审校一致性，不代表全库召回率评测。
- P7 评分：0–3 序数相关性；输出精确一致率、二次加权 Cohen's kappa、二元相关性 kappa。视觉审核使用四分类 verdict 和名义 Cohen's kappa。空白是缺失，不是负面。
- 视觉审阅：22 个词目均有任务记录；现有 3 张图片生成 3 个双人审阅任务、共 33 条候选主张。所有主张明确标注为从 Frontmatter 复制的候选，不是视觉事实。19 张缺图状态为 blocked。
- 维护者答案键 `eval/p7/private/answer_key.json` 与审校包分离；A/B 任务包分别导出，审校人不得访问答案键或对方包。项目仓库本身不提供访问控制，外部盲标需分开分发。
- `scripts/score_p7_reviews.py` 仅输出共识候选和冲突清单，不会自动改写标签、关系或词条。任何知识变更仍须按 P5/P6 的来源与审校门槛人工处理。
- 当前没有真实审校人提交的评分；一致性系数尚未计算。P7 的成果是可执行审校协议、任务包与评分工具，不是专家审核已经完成。


## P9：成人同人本编辑视觉系统（文档与任务编译器已更新）

验收报告：`docs/P9_VISUAL_SYSTEM_RELEASE.md`。

- 新增 `docs/DOUJINSHI_EDITORIAL_VISUAL_SYSTEM.md`：将项目定位明确为成人主题二次元服装图鉴，新增概念先行、第一/第二/第三眼层级、镜头裁切、编辑式版式和 7 项人工视觉 QC。
- 新增 `research/DOUJINSHI_VISUAL_RESEARCH.md`：记录 Pixivision 专业同人本封面设计访谈、2026 年创作者访谈和 CLIP STUDIO / Art Rocket 布料绘制教程的可迁移方法；区分外部观察、项目假设与已验证事实。
- 新增 `research/visual_direction_profiles.yaml`：定义动势封面、时装编辑照、结构特写、剪影海报、材质叙事、五金几何和三拍动态页 7 种视觉模式。
- 新增 `research/asset_direction_overrides.yaml`：为 19 个缺图词条分别编写概念、动作、阶段、镜头、结构锚点、身体—服装张力、次级运动、配色与图形母题。现有 3 张正式资产不被改写或计入新队列。
- 升级 `scripts/build_asset_queue.py` 至队列版本 `1.2.0`：缺图任务包含结构化 `art_direction`、正/负 prompt blueprint 和 7 项 QC 量表。生成内容仅为制作 brief，不是图像，不代表视觉审核通过。
- 更新 `AGENTS.md`、`IMAGE_CREATION_GUIDE.md`、`DYNAMIC_FIGURE_AND_CLOTH_MOTION.md`、`ASSET_PRODUCTION_SPEC.md` 和 README，使视觉模式不再被单一低机位 3/4 全身模板限制，同时保留身体—服装咬合原则和 `exposure_level` 忠实度。
- 视觉 QC 内部建议门槛：7 项各 0–4 分，总分至少 22/28；结构忠实度与身体—服装关系至少 3/4，且无硬性失败项。此门槛是项目内部提案，尚待独立审校人校准。
- 配图覆盖率仍为 **3/22（13.6%）**，待制作仍为 **19 张**。没有新增 WebP，没有虚增完成数。

### P9 下一步

1. 先以 `UNI-06` 动态旗袍 brief 作为首个验证样板；
2. 用新 QC 对现有 `ANI-01`、`ANI-03`、`UNI-01` 做一次诊断审查，形成后续重绘优先级，但不自动改写资产状态；
3. 有图像额度后分批生成，优先验证不同视觉模式能否带来真正的主题差异；
4. 收集至少两位独立审校人的评分后，再校准 22/28 阈值。
