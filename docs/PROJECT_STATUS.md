# Costume Atlas — 项目状态

## 当前数据规模

- 词条：22
- 分类：7（ANI、UNI、SWM、LIN、FAN、BND、TRD）
- 注册标签：35
- Schema 与标签校验脚本：通过（当前为手写规则校验，尚未统一调用 JSON Schema 引擎）
- AI JSON 与 Web 数据索引：可构建；163 次规范化标签引用均已纳入全文搜索字段
- 构建门禁：校验失败时终止，且不覆盖已有索引
- P0 回归测试：3/3 通过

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

1. 将手写校验规则与 `schemas/entry.schema.json` 统一，构建时执行 Draft 2020-12 校验。
2. 建立服装形态、风格主题、使用语境的正交分类映射。
3. 拆分剪裁、开口、闭合与连接结构标签。
4. 按 `docs/ASSET_PRODUCTION_SPEC.md` 补齐缺失图像。
5. 每完成一批，先做人工质量检查，再运行校验脚本和回归测试。
6. 以 `dist/asset_manifest.json` 作为配图覆盖率和文件状态的机器可读清单。
7. 最终发布包同时包含源词条、Schema、脚本、Web/AI 索引、manifest 和已完成图片。

## 构建命令

```bash
python3 scripts/validate.py
python3 scripts/build_index.py
python3 scripts/audit_images.py
python3 scripts/build_asset_manifest.py
python3 -m unittest discover -s tests -v
```
