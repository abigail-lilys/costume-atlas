# Costume Atlas — 项目状态

## 当前数据规模

- 词条：22
- 分类：7（ANI、UNI、SWM、LIN、FAN、BND、TRD）
- 注册标签：35
- Schema 与标签校验：通过
- AI JSON 与 Web 数据索引：可构建

## 配图资产状态

本次整合历史批次后，以下 3 张 WebP 已放回仓库标准目录：

| 词条 ID | 分类 | 文件 | 尺寸 |
|---|---|---|---|
| ANI-01 | 动物拟态 | `images/01-animal/ANI-01.webp` | 1199 × 1312 |
| ANI-03 | 动物拟态 | `images/01-animal/ANI-03.webp` | 1312 × 1199 |
| UNI-01 | 制服职业 | `images/02-uniform/UNI-01.webp` | 1312 × 1199 |

- 配图覆盖率：3 / 22（13.6%）
- 待补配图：19
- 已检查现有 WebP 文件可读取，且词条引用路径匹配。

## 下一步顺序

1. 按 `docs/ASSET_PRODUCTION_SPEC.md` 补齐缺失图像。
2. 每完成一批，先做人工质量检查，再运行校验脚本。
3. 以 `dist/asset_manifest.json` 作为配图覆盖率和文件状态的机器可读清单。
4. 最终发布包同时包含源词条、Schema、脚本、Web/AI 索引、manifest 和已完成图片。

## 构建命令

```bash
python3 scripts/validate.py
python3 scripts/build_index.py
python3 scripts/audit_images.py
python3 scripts/build_asset_manifest.py
```
