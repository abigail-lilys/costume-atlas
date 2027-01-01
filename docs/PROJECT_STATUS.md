# Costume Atlas — 项目状态

## 当前数据规模

- 词条：22
- 兼容目录分类：7（ANI、UNI、SWM、LIN、FAN、BND、TRD），原有 ID 与文件分组保留
- 结构标签：35 个兼容旧标签 + 10 个 P2 规范结构标签（3 轮廓构型、5 开口、1 闭合、1 连接）
- 三维分类：48 个注册值（15 个服装形态、20 个风格主题、13 个使用语境）
- 校验：使用 `jsonschema.Draft202012Validator` 执行 Draft 2020-12；22/22 词条通过
- 索引：schema_version 3.1.0；163 次原结构标签引用与所有三维分类值均进入 `search_blob`
- 构建门禁：校验失败时终止，且不覆盖已有索引
- 自动化测试：P0 + P1 + P2 共 17 项测试全部通过

## 配图资产状态

| 词条 ID | 分类 | 文件 | 尺寸 |
|---|---|---|---|
| ANI-01 | ANI | `images/01-animal/ANI-01.webp` | 1199 × 1312 |
| ANI-03 | ANI | `images/01-animal/ANI-03.webp` | 1312 × 1199 |
| UNI-01 | UNI | `images/02-uniform/UNI-01.webp` | 1312 × 1199 |

- 配图覆盖率：3 / 22（13.6%）
- 待补配图：19
- P2 未修改图像资产；与 P1 归档逐项比对哈希一致。

## 重要设计约定

- `category` 是兼容旧 ID、目录和历史检索的 legacy 字段，不再被视为完整、互斥的语义分类。
- `garment_forms` 描述物理服装形态，`style_themes` 描述主题/设计语言，`wearing_contexts` 描述穿着语境；三个维度均可多选。
- `schemas/tags.yaml` 管理旧目录分类、兼容旧结构标签、P2 规范结构标签和旧→新迁移映射；`schemas/facets.yaml` 管理三维分类注册值。
- 详细映射矩阵与迁移原则见 `docs/P1_FACETS_MIGRATION.md`。

## 构建命令

```bash
python3 -m pip install -r requirements.txt
python3 scripts/validate.py
python3 scripts/build_index.py
python3 scripts/audit_images.py
python3 scripts/build_asset_manifest.py
python3 -m unittest discover -s tests -v
```

## 下一步

1. 为结构标签与 facet 建立别名、弃用值和版本迁移规范，避免未来重命名破坏检索。
2. 定义标签之间的互斥、协同与冲突关系，并加入人工复核提示。
3. 完善 schema_version 3.1.0 的 AI/RAG 消费说明与导出契约。
4. 按配图规范补齐 19 张缺失图像，并持续运行资产清单检查。
