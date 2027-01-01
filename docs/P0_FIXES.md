# Stage03 P0 修复记录

本次修复聚焦两个阻断后续扩展的质量问题，不修改现有词条 ID、分类、Frontmatter 字段或标签字典。

## 1. 将规范化标签纳入全文搜索索引

`build_index.py` 新增 `build_search_blob()`，将以下字段中的规范化标签并入每条词目的 `search_blob`：

- `tags_cut`
- `tags_material`
- `tags_accessory`
- `tags_state`

同时将 `category` 与 `subtype` 纳入搜索文本。前端沿用既有 `search_blob` 搜索机制，无需改动 UI 搜索逻辑。

修复前，现有 22 条词目共有 163 次规范化标签引用（34 个不同标签），其中没有任何一个标签字符串出现在相应词目的 `search_blob` 中。修复后，163/163 次引用均可在各自词目的搜索串中找到。

## 2. 校验失败时阻断索引构建

`build_index.py` 在读取词条、构造索引和写入输出文件之前，先调用 `scripts/validate.py`。若校验脚本返回非零退出码，构建立即终止，且不覆盖现有 `web/data.js` 与 `dist/atlas_ai.json`。

当前 `validate.py` 仍是纯 Python 手写校验器，并非 JSON Schema 引擎。本修复复用它作为构建门禁，没有声称它已经执行 `schemas/entry.schema.json` 的完整 Draft 2020-12 校验。Schema 与手写规则的统一仍属于后续任务。

## 3. 回归测试

新增标准库 `unittest` 测试：

```bash
python -m unittest discover -s tests -v
```

覆盖：

1. 四组规范化标签命名空间均进入搜索串。
2. 当前已生成索引中所有词条标签均可搜索。
3. 人为制造无效词条时，构建返回失败，并保持旧 Web/AI 索引不变。

本次验证结果：3 项测试全部通过。

## 4. 本轮验证结果

- 词条：22
- 注册分类：7
- 注册标签：35
- 规范化标签引用：163
- 搜索索引遗漏：0
- 回归测试：3/3 通过
- 数据校验：通过
- 图片资产：3/22（13.6%），缺失 19 张；本轮未修改图片资产。

## 5. 建议的下一阶段

1. 让 `validate.py` 直接调用 JSON Schema Draft 2020-12 校验，并将额外业务规则保留为独立检查。
2. 将分类、服装形态、风格主题、使用语境拆为正交维度，先建立映射，不立即迁移旧 ID。
3. 按语义拆分剪裁标签、开口结构、闭合方式与连接结构。
4. 继续补齐图片资产，并加入自动检查 image_path、文件名与 ID 的一致性。
