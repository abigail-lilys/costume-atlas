# Stage03 P7：双人盲标、视觉证据关联与一致性统计

## 1. P7 的边界

P7 不宣布任何别名、语义关系或视觉标签已经获得专家认证。它将 P6 的机器派生回归集转换成可供两位审校人独立判断的盲标任务，并为现有图片建立逐条视觉主张审阅模板。

- 检索盲标：25 条分层查询（21 正向、4 负向；每条 8 个候选，共 200 个候选判断），两份任务包候选顺序独立打乱，不含系统排名、参考相关 ID 或原始案例 ID。
- 候选池：系统 top-5、隐藏的 P6 参考正例（确保旧正例处于候选池中）以及确定性干扰项组成。由于候选池不是 22 条词目全量，因此该盲标用于评估候选相关性和审校一致性，不单独计算全库召回率。
- 视觉审阅：22 条词目全部建档；当前 3 张真实存在的图像生成 3 个双人审阅任务，共 33 项 Frontmatter 候选主张；19 张缺图保持 `blocked_missing_asset`，不得对不存在的图像做视觉判断。

## 2. 生成任务包

在项目根目录运行：

```bash
python3 scripts/prepare_p7_review_packs.py
```

默认每个正向分层抽取 7 项（legacy、日文规范名、中文别名），另纳入全部负向控制项。生成：

- `eval/p7/retrieval_blind/annotator_A.json`
- `eval/p7/retrieval_blind/annotator_B.json`
- `eval/p7/visual_blind/annotator_A.json`
- `eval/p7/visual_blind/annotator_B.json`
- `research/visual_review_tasks.json`
- `eval/p7/private/answer_key.json`

**盲标分发规则：** 只能分别把 A、B 对应任务包交给不同审校人；不得把 `eval/p7/private/answer_key.json`、完整开发仓库或另一位审校人的文件发给审校人。该 key 是项目维护者内部文件，并非加密存储。若需要真正外部盲标，应通过分离的文件权限或单独导出的审校包进行分发。

## 3. 检索相关性评分

每个候选按 0–3 评分：

| 分值 | 定义 |
|---:|---|
| 0 | 不相关 |
| 1 | 弱相关 / 只在主题上接近 |
| 2 | 相关 / 满足查询的一部分核心意图 |
| 3 | 最佳匹配 / 完整满足主要意图 |

每项可填写 confidence（low / medium / high）和 note。留空代表缺失，不能自动当作 0。

## 4. 视觉主张审阅

每条视觉主张来自现有 Frontmatter，仅是待核对候选，不是图像事实。审校人必须独立查看 `image_path` 指向的文件，并选择：

- `visible`：有清晰可见证据；
- `not_visible`：图像完整、视角充分且特征明确不存在；
- `ambiguous`：有线索但不能可靠确认；
- `not_assessable`：视角、遮挡、分辨率或媒介使其无法判断。

可以填写局部区域/面板（例如 front view、back view、detail panel），不得仅凭词条名称或文字标注反推视觉事实。图像本身的创作者、模型与许可状态仍需独立审核；未确认许可前不得对外分发现有图像。

## 5. 一致性与裁决

两位审校人完成后，分别保存各自 JSON，再运行：

```bash
python3 scripts/score_p7_reviews.py --kind retrieval \
  --a path/to/annotator_A_completed.json \
  --b path/to/annotator_B_completed.json \
  --output dist/p7_retrieval_agreement.json

python3 scripts/score_p7_reviews.py --kind visual \
  --a path/to/visual_annotator_A_completed.json \
  --b path/to/visual_annotator_B_completed.json \
  --output dist/p7_visual_agreement.json
```

检索评分输出精确一致率、二次加权 Cohen's kappa（0–3 序数评分）和阈值 2 的二元 Cohen's kappa。视觉评分输出多类别 Cohen's kappa。任何评分冲突均进入 `conflicts`，不能通过均值或自动多数决改写知识库。若出现缺失评分，报告覆盖率并仅基于配对完成项计算一致性。

Cohen's kappa 受类别分布和患病率/边际偏态影响；报告必须同时保留样本量、原始一致率、类别分布与冲突清单，不能只看单一系数。两位审校人的一致不等于结论必然正确。

## 6. 知识库变更门槛

- 盲标结果只生成一致性/冲突报告，不自动修改 `schemas/tags.yaml`、`schemas/relations.yaml` 或 Markdown Frontmatter。
- 别名/关系升级为 `verified` 仍须满足 P5/P6 来源与审校字段约束。
- 视觉标签只有在审校证据支持时才可更新；`not_assessable` 不应自动转为 `not_visible`。
- 任何新图片必须先补齐来源/作者或模型/许可/生成时间/人工 QC，再计入图像覆盖率。

## 7. 现阶段已知限制

- 当前审校任务是由项目内部案例和词条元数据派生的试点包，不是真实用户查询样本。
- 候选池刻意纳入 P6 参考正例，审校人看不到答案标签，但候选池构建使用了旧参考标签；因此不应用该试点评估全库检索召回。
- 目前只对 3 张现存图像生成视觉审阅包，19 张缺失图像不能进行视觉标签验证。
- 项目内的 `private/answer_key.json` 不是访问控制系统；外部盲标时必须分开分发任务包。

## 8. 单独分发检索审校包

运行准备脚本还会生成：

- `dist/p7_retrieval_annotator_A.zip`
- `dist/p7_retrieval_annotator_B.zip`

每个 ZIP 只包含对应一位审校人的盲标 JSON 和协议，不包含另一个审校人的任务包或内部答案键。应分别私下发送给两位审校人。视觉审阅包仍引用项目内图片路径；在图片来源与许可状态确认之前，不提供包含图像的外部分发 ZIP。
