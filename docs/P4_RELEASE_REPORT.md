# Costume Atlas Stage03 P4 交付报告

## 交付范围

P4 在 P3 基线上交付组合筛选、关系路径查询、多义别名诊断、关系证据状态治理及可插拔向量检索适配协议。未接入具体 embedding 模型或向量数据库；默认检索继续使用离线确定性实现。

## 核心指标

- 词条：22；稳定 ID：22/22 保留。
- 语义节点：93。
- 显式治理别名：41；规范化检索词项：352。
- 多义别名：12 组，全部保留多候选并可诊断，不做静默选义。
- 关系边：16；当前 16/16 标记 `editorial_hypothesis` / `needs_review`，没有将编辑假设冒充成已验证事实。
- 索引版本：3.3.0；关系注册表：1.1.0；词条 JSON Schema：3.1.0（未增 Frontmatter 字段）。
- 图片资产：3/22（13.6%），19 张待补；P4 未修改图片。

## 新能力

1. 多维组合筛选：服装形态、主题、语境、结构标签、材质、配件、状态及兼容目录分类；支持 AND / OR。
2. 关系路径：节点 ID 或别名作为端点，使用 inverse / symmetric 语义做 BFS 最短路径，返回每条边的理由、证据基础与审核状态。
3. 多义别名诊断：例如 `latex` 会返回 `mat.latex` 和 `theme.latex` 两个候选。
4. 向量适配协议：`scripts/retrieval_backends.py::VectorSearchBackend`；外部适配器由宿主注入，结果与确定性检索分数融合；无适配器或后端调用失败时回退至离线确定性检索。
5. Web 图鉴新增关系路径查询面板，并在关联网络展示中标明待审核假设状态。

## 自动化测试

| 模块 | 通过数 |
|---|---:|
| P0 | 3/3 |
| P1 | 7/7 |
| P2 | 7/7 |
| P3 | 11/11 |
| P4 | 12/12 |
| **合计** | **40/40** |

各测试模块分别执行并通过；在当前执行环境中，统一 discovery 命令曾触及执行时限，因此测试按模块拆分复核。另有 `node --check` 对 Web 内联 JavaScript 通过。

## P3 → P4 无损核验

- `data/`：22 个 Markdown 文件，文件级 SHA-256 与 P3 完全一致。
- `images/`：3 个图片文件，文件级 SHA-256 与 P3 完全一致。
- 原有词条 ID、Frontmatter 与图像均未修改。

## 构建与复核命令

```bash
python3 scripts/validate.py
python3 scripts/build_index.py
python3 scripts/audit_semantics.py
python3 scripts/query_atlas.py "奶牛纹比基尼" --form form.bikini --theme theme.cow_print --context context.swimwear --mode AND
python3 scripts/query_atlas.py --path-from "比基尼" --path-to "泳装" --max-depth 2
python3 scripts/audit_images.py
python3 scripts/build_asset_manifest.py
python3 -m unittest tests.test_p0_fixes -q
python3 -m unittest tests.test_p1_taxonomy -q
python3 -m unittest tests.test_p2_structure_tags -q
python3 -m unittest tests.test_p3_semantic_network -q
python3 -m unittest tests.test_p4_retrieval -q
```

## 尚未完成 / 不应误读

- 16 条关系仍需领域人员复核；路径查询表示“存在一条登记关系链”，不表示节点等价或关系已经被外部证据验证。
- 12 组多义别名仍需逐项做术语审核；系统当前以候选诊断和维度筛选处理。
- 向量适配协议已提供，但本次没有运行真实模型、生成 embeddings 或连接数据库。
- 19 张缺失配图仍待制作；本轮未生成替代图片。
