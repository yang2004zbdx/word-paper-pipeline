# 从 0 写一篇课程报告：完整流水线

一套可执行的中文论文/课程报告生产流程：**读要求 → 定模板 → 检索文献 → 下载归档 → 题录入库 → 写作 → 出图 → 渲染 Word → 挂 Zotero 引用 → 验收交付**。每一步都有脚本，产出落盘可复查。

本仓库的内容来自一次真实的 6000 字课程报告实践（《智能线控底盘一体化协同控制研究综述》），流程与坑都是一手踩出来的。

## 它解决什么

| 痛点 | 本流程的做法 |
|---|---|
| 不知道从哪下手 | 9 个阶段，每阶段有明确产出物与验收点 |
| 排版反复返工 | 先定模板（用户上传或内置默认），排版参数独立成 JSON |
| 文献下了却写不进去 | 检索时按章节主题分桶，写作时 `[@key]` 占位自动编号 |
| 字数总差一点 | 每节字数预算 + `measure_chars.py` 按 Word 口径实时核对 |
| 图不清楚/编号乱 | 三类图三种做法，渲染器自动编图号表号 |
| 参考文献格式不对 | GB/T 7714-2015 顺序编码制自动生成，可升级为真 Zotero 域 |

## 流程

```
0 读要求 → 0.5 定模板 → 1 检索筛选 → 2 下载归档 → 3 题录/Zotero 入库
                                                        ↓
9 交付 ← 8 字数格式验收 ← 7 挂引用域 ← 6 渲染 docx ← 5 出图 ← 4 大纲写作
```

## 快速开始

```powershell
# 0.5 有模板就读模板，没有就用内置默认
python scripts/inspect_template.py "期刊模板.docx" --out work/template.json

# 4 写作：先写 content.json（正文 + [@key] 引用占位）
# 5 出图：示意图 / 数据图 / 从 PDF 抽的引文图
python scripts/fig_primitives.py                                  # 示例架构图
python scripts/extract_pdf_images.py "文献.pdf" --out figs/cand --min-width 400

# 6 渲染
python scripts/build_report.py --spec work/content.json --figs work/figs `
    --out "报告.docx" --template work/template.json

# 8 验收
python scripts/measure_chars.py "报告.docx" --min 6000
python scripts/check_refs.py "报告.docx" --expect 42

# 7（可选）升级为真 Zotero 引用域
python scripts/prepare_docx.py "报告.docx" --out work
cscript //nologo scripts/export_pdf.vbs "报告.docx" "报告.pdf"
```

## 脚本一览

| 脚本 | 阶段 | 作用 |
|---|---|---|
| `inspect_template.py` | 0.5 | 读 docx 模板的页面/字体/行距/缩进 → template.json |
| `build_report.py` | 6 | content.json → 排版好的 docx（三线表、图表编号、GB/T 文献表） |
| `measure_chars.py` | 8 | 按 Word「字符数(不计空格)」口径分节统计，对照下限 |
| `fig_primitives.py` | 5 | Pillow 图元：盒、箭头、序号徽标、中文字体 |
| `extract_pdf_images.py` | 2/5 | 批量抽 PDF 嵌入位图，或批量抽首页摘要 |
| `prepare_docx.py` | 7 | 抽取正文上标引用锚点与文末条目 |
| `zotero_items.py` | 3/7 | 走本地 API 取 csljson，查 sqlite 取 itemID |
| `build_citations.py` | 7 | 写入 `ZOTERO_ITEM CSL_CITATION` / `ZOTERO_BIBL` 域 |
| `inject_prefs.py` | 7 | 注入文档首选项，避免刷新弹窗卡死 |
| `zotero_refresh.vbs` | 7 | Word COM 调 `ZoteroRefresh` |
| `apply_superscript.vbs` | 7 | 刷新后恢复角标上标 |
| `fix_bib_fonts.py` | 7 | 文献表中西文字体统一，修 PDF 字形重叠 |
| `make_jump.py` | 9 | 生成“点角标跳到文末”的阅读版 |
| `check_refs.py` | 8 | 域数量、文献表、文档偏好、PDF 链接数自检 |
| `export_pdf.vbs` | 8/9 | Word 导出 PDF |

## 默认模板

`assets/template-default.json`：A4、页边距 2.5cm、正文宋体小四 / Times New Roman、1.5 倍行距、首行缩进 2 字符、标题黑体、图表注与参考文献五号、参考文献悬挂缩进。这是实际交付过课程报告的版式。

要换成期刊/学校模板：`inspect_template.py` 读出参数后 `--template` 传入即可，代码里没有写死任何字号。

## 血泪坑（每条都实测踩过）

1. **先定模板再写字**：字号决定每行字数，写完再换版式等于重排。
2. **字数口径**：课程要求多半是「字符数(不计空格)」，与 Word 状态栏「字数」差 10%–20%。
3. **不要手写 `[n]`**：用 `[@key]` 让渲染器按首次出现顺序编号，插入新文献不致全篇错位。
4. **表格会跨页**：必须 `cantSplit` + 表头重复 + 行间 keep_with_next，否则一张两行表也能被拆两页。
5. **图宽一次给定**：Word 里拉伸会改变有效 dpi，位图低于 150dpi 直接糊。
6. **中文缺字/重叠**：run 必须显式设 `eastAsia`，只设西文字体时 PDF 会走主题回退。
7. **Zotero 刷新无反应**：缺 `ZOTERO_PREF_*` 文档偏好会弹窗阻塞；宏要调无参的 `ZoteroRefresh`，带 `ZoteroRibbon.` 前缀会报 449。
8. **Word 文件被锁**：残留 `WINWORD.EXE` 与 `~$*.docx` 会让保存报“只读”，操作前先清。
9. **VBScript 只能 ASCII**：cscript 按 ANSI 读文件，中文字符串会导致“无效字符”语法错。

## 目录

```
SKILL.md                    技能主文件（给 agent 读的完整工作流）
assets/template-default.json 内置默认模板
references/00-template.md   模板索取、读模板、PDF 模板量法
references/01-search.md     检索与筛选
references/02-download.md   下载与归档
references/03-zotero.md     题录核验与入库
references/04-writing.md    大纲、段落模板、content.json
references/05-figures.md    三类图的做法
references/06-citations.md  Zotero 域原理与排错
references/07-environment.md 环境与路径
scripts/                    14 个脚本
```

## License

未附带许可证；如需开源请自行添加（MIT / CC BY 4.0 等）。
