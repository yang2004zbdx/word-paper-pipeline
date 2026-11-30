# 03 题录核验与 Zotero 入库

## 1. 题录清单是唯一事实来源

`00_题录与获取状态/40篇文献题录清单.csv` 字段：

```
序号,文件名,标题,作者,期刊或会议,年,卷,期,页码,DOI,语言,是否综述,引用节
```

正文 `[@key]` 的 key、Zotero 条目 key、PDF 文件名，三者通过"序号"对齐。**改一处，同步三处**。

## 2. 生成导入文件

```powershell
# 由清单生成 bib 与 ris（两个都生成，ris 对中文条目兼容更好）
python - <<'PY'
import csv, json
# 见项目 .workbuddy 中的导入脚本；核心是逐条写 @article{key, ...}
PY
```

导入 Zotero：文件 → 导入 → 选择 `.ris` → 新建集合「XXX 文献」。

## 3. 入库时就要改对的字段

从 Crossref/知网自动导入的中文文献，**九成有错**，必须逐条核对：

| 常见错误 | 表现 | 修法 |
|---|---|---|
| 作者整体缺失 | 只有标题没有作者 | 补 `creators`，中文名用单字段 |
| 标题被换成英文 | 中文期刊论文标题是英文 | 改回中文标题，`language=zh-CN` |
| 页码只剩起始页 | `143` 而非 `143-160` | 补全页码 |
| 期号与卷号颠倒 | 卷=期 | 对照 PDF 首页 |
| 类型错误 | 期刊挂成 conference | 改 itemType |

中文作者的正确写法（写库时）：`firstName=''`、`lastName='熊璐'`、`fieldMode=1`。

## 4. 与正文引用对应

在 Zotero 里给每篇打标签或按序号命名集合，正文写作时用 `[@09]` 这样的 key 占位，最后由 `build_report.py` 按首次出现顺序编号。

**不要手写 `[9]`**：一旦插入新文献，后面全部要重编。

## 5. 本地 API 与改库

- 本地 API（`127.0.0.1:23119`）**只读**，可用于取 csljson 校验题录；
- 需要批量修元数据时才动 `zotero.sqlite`：先关 Zotero、备份库文件、事务内改完提交；
- 细节见 `06-citations.md` 第 5–6 节。

## 6. 入库验收

```powershell
python scripts/zotero_items.py --collection <KEY> --out work --api-key ... --server-id ...
```

逐条看输出表：**无作者 / 英文标题 / 页码单值**三项必须为零，否则回到 Zotero 改。
