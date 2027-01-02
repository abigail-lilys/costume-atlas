# Costume Atlas

日系二次元服装结构与视觉设计图鉴。仓库采用 Markdown + YAML Frontmatter 管理词条，使用规范化标签字典驱动检索，并生成 Web 与 AI/RAG 两类索引。

## 当前规模

- 22 个服装词条，7 个兼容目录分类
- 35 个旧版结构标签 + 12 个规范化结构标签 + 48 个三维分类值（服装形态 / 风格主题 / 使用语境）
- Draft 2020-12 JSON Schema / 标签与三维分类注册表校验
- P3–P6 语义治理：95 个节点、42 条受治理显式别名、362 个规范化检索词项、11 组多义词项、16 条待审核关系边；P6 建立 58 项证据审阅队列（11 条别名链接候选来源，尚未验证）
- 别名与关系图扩展的可解释检索（含组合筛选、可解释路径及可选向量适配协议；默认非向量）
- 本地 Web 图鉴与 AI JSON 索引（schema_version 3.5.0）；P8 新增独立词条设计原型/变体关系层，默认不改变检索排序
- P7 双人盲标与视觉主张审阅：25 条分层检索任务（200 个候选判断）、3 张现存图像的 33 项候选视觉主张；盲标包不含参考答案，评分器输出一致性与冲突清单
- WebP 服装参考图资产（持续补齐中；19 张待制作，当前覆盖率 13.6%）
- P9 成人同人本编辑视觉系统：7 种画面模式、19 条缺图任务的词条级视觉方向、结构化 prompt blueprint 与 7 项人工 QC（≥22/28）
- P10 UNI-06 旗袍首张样板：完成结构分类纠错、右开式大襟/盘扣/挂脖/侧开衩构造地图、中英 prompt、构图几何和后期叠加规格；图像仍待生成

## 快速开始

先安装依赖：

```bash
python3 -m pip install -r requirements.txt
```

再执行：

```bash
python3 scripts/migrate_structure_tags.py  # 可重复运行：从旧 tags_cut 补齐规范结构字段
python3 scripts/validate.py
python3 scripts/build_index.py  # 内部会再次执行校验；失败时不会覆盖旧索引
python3 scripts/query_atlas.py "奶牛纹比基尼" --form form.bikini --theme theme.cow_print --context context.swimwear --mode AND
python3 scripts/query_atlas.py --path-from "比基尼" --path-to "泳装" --max-depth 2
python3 scripts/audit_semantics.py  # 多义别名、别名审校与关系来源状态审计
python3 scripts/evaluate_retrieval.py --output dist/retrieval_eval.json  # 65 条分层内部检索回归评测
python3 scripts/build_evidence_review_queue.py  # 生成 42 别名 + 16 关系的人工审阅队列
python3 scripts/build_asset_queue.py  # 生成 19 张缺失配图任务队列（queue_version 1.3.0，含词条级 master art direction、视觉方向与 QC）
python3 scripts/export_uni06_prompt_pack.py  # 从 UNI-06 主规格导出独立中英 prompt pack
python3 scripts/audit_images.py
python3 scripts/build_asset_manifest.py
python3 scripts/prepare_p7_review_packs.py  # 生成 A/B 双人盲标包、内部答案键与视觉审阅任务
python3 -m unittest discover -s tests -v
```

两位审校人完成 JSON 后，使用 `python3 scripts/score_p7_reviews.py --kind retrieval --a <A.json> --b <B.json> --output dist/p7_retrieval_agreement.json` 计算一致性；视觉包将 `--kind` 改为 `visual`。评分器不修改知识数据。

本地浏览器打开 `web/index.html` 即可查看图鉴。AI/RAG 工作流可读取 `dist/atlas_ai.json`；配图状态可读取 `dist/asset_manifest.json`；待审核知识项可读取 `dist/evidence_review_queue.json`；缺失配图任务可读取 `dist/asset_production_queue.json`。

## 项目文档

- `AGENTS.md`：AI/自动化协作约定
- `docs/ASSET_PRODUCTION_SPEC.md`：配图制作与质量验收规范
- `docs/IMAGE_CREATION_GUIDE.md`：成人同人本张力、材质与服装视觉表现
- `docs/DOUJINSHI_EDITORIAL_VISUAL_SYSTEM.md`：概念、构图、版式、画面模式与最低 QC
- `docs/P9_VISUAL_SYSTEM_RELEASE.md`：P9 视觉系统升级内容、验证结果与未完成事项
- `docs/P10_UNI06_MASTER_ART_DIRECTION.md`：首张旗袍样板规格、结构分类修正与出图验收要求
- `research/asset_pilots/UNI-06-master-art-direction.yaml`：UNI-06 完整主视觉制作数据（非图像资产，spec 1.2.0）
- `dist/UNI-06-image-prompt-pack.json`：由主规格脚本导出的中英 prompt 与 QC 数据包
- `research/asset_pilots/UNI-06-qc-scorecard-template.json`：待正式生图后填写的七项人工 QC 评分表
- `research/external_tag_mappings.json`：外部图像语料标签与项目内部结构标签的映射边界
- `research/DOUJINSHI_VISUAL_RESEARCH.md`：同人本封面与动态服装的外部研究及方法转化
- `research/visual_direction_profiles.yaml`：七种视觉模式定义
- `research/asset_direction_overrides.yaml`：逐词条视觉方向配置
- `docs/DYNAMIC_FIGURE_AND_CLOTH_MOTION.md`：人物动态、重心与布料运动规范
- `docs/PROJECT_STATUS.md`：当前项目进度与后续工作
- `docs/P0_FIXES.md`：Stage03 P0 修复记录与验证结果
- `schemas/entry.schema.json`：词条字段规范
- `schemas/tags.yaml`：旧目录分类、兼容结构标签、P2 结构标签及迁移映射注册表
- `schemas/facets.yaml`：服装形态、风格主题、使用语境的正交分类注册表
- `schemas/relations.yaml`：语义关系类型、概念节点关系边与解释理由
- `schemas/entry_relations.yaml`：词条级设计关系（原型/变体），与概念关系图分离
- `docs/P8_ENTRY_RELATIONS.md`：P8 词条级设计原型与变体关系规范
- `docs/P1_FACETS_MIGRATION.md`：P1 Schema 与三维分类迁移记录
- `docs/P2_STRUCTURE_TAGS.md`：P2 结构标签拆分与兼容迁移记录
- `docs/P3_SEMANTIC_NETWORK.md`：P3 别名、生命周期、关系图与可解释检索契约
- `docs/P4_RETRIEVAL.md`：组合筛选、最短关系路径、多义别名诊断与可插拔向量检索协议
- `docs/P5_TRUST_AND_EVAL.md`：别名审校、关系来源账本、可信度门禁与检索评测
- `docs/P6_EVIDENCE_AND_ASSETS.md`：P6 术语来源审阅、65 条分层评测和配图制作任务队列
- `docs/P6_RELEASE_REPORT.md`：P6 发布验收与兼容性报告
- `docs/P6_TERMINOLOGY_SOURCE_NOTES.md`：日文服装术语的候选来源与审阅限制
- `docs/P7_BLIND_REVIEW_AND_VISUAL_GROUNDING.md`：P7 双人盲标、视觉主张审阅、一致性统计与裁决协议
- `docs/P7_RELEASE_REPORT.md`：P7 发布验收与测试汇总
- `research/terminology_sources.json`：结构化候选来源登记册
- `research/terminology_candidate_assessments.json`：候选概念与待回答的审核问题
- `research/visual_review_tasks.json`：22 条词目的视觉审阅任务和图像哈希
- `research/asset_pilots/UNI-06-dynamic-motion-brief.md`：旗袍动态视觉样板 brief（未生成资产）
- `eval/p7/`：双人盲标任务包；`private/answer_key.json` 仅供维护者

## 约束

新增词条或标签前先检查 Schema 与标签字典。图片只放在 `images/`，文件名必须对应词条 ID，格式统一为 WebP；`data/` 目录只存文本元数据与分析内容。
