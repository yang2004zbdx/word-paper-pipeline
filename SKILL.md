---
name: word-paper-pipeline
description: 从零做一篇中文课程论文/文献综述/技术报告的完整流水线：解析课程要求 → 定模板 → 检索筛选文献 → 按清单批量下载 PDF（校园网/WebVPN/数据库登录人机分工、队列断点续传、下载后自动体检）→ 题录核验与 Zotero 入库 → 大纲与正文写作 → 生成插图（示意图/数据图/引文图）→ 渲染 Word（三线表、自动编号、GB/T 7714）→ 挂真 Zotero 引用域 → 字数与格式验收 → 导出 PDF 与可跳转阅读版。当用户要"写课程报告/文献综述/开题报告""帮我找文献并写论文""我发你一批文献目录你去下载""做一张论文插图""把引用改成 Zotero 引用""字数不够/格式不对要改"时使用。适用于 Windows + Microsoft Word + Zotero 7。
---

# 中文论文全流程（检索 → 下载 → 写作 → 出图 → 引用 → 交付）

一句话：**先定要求，再定素材，再定骨架，最后才写字**。写反了必返工。

```
0 读要求 → 0.5 定模板 → 1 检索筛选 → 2 批量下载 → 3 题录/Zotero 入库
                                                    ↓
9 交付 ← 8 字数格式验收 ← 7 挂引用域 ← 6 渲染 docx ← 5 出图 ← 4 大纲写作
```

每个阶段的产出都要落盘到项目目录，**中间态可复查**（这是后面出问题能回退的唯一保障）。

---

## 阶段 0：把要求翻译成可验收的清单

读课程要求文件（`课程报告要求.docx` 之类）与用户口述，抽出这些硬指标，写成 `课程报告_选题与写作框架.md`：

| 项目 | 要落到 |
|---|---|
| 字数 | 按 Word「字符数(不计空格)」还是「字数」；下限/上限 |
| 结构 | 是否要摘要、关键词、目录、结论、参考文献 |
| 参考文献 | 篇数下限、近五年占比、中文/外文比例、著录格式 |
| 图表 | 是否要求图、表、公式编号；图表标题位置 |
| 排版 | 字体字号、行距、页边距、页码、封面格式 |
| 交付 | 纸质/电子、docx/pdf、命名规则、截止时间 |

**没有明确指标的项，按"能验收"的方式假设并写进框架文件**，让用户确认一次，别写到一半再改。

> 常见坑：课程要求写"字数不少于 6000"，实际统计口径是**不计空格的字符数**，和 Word 状态栏"字数"差 10%–20%。开工前就用 `scripts/measure_chars.py` 量一份既有文档校准口径。

## 阶段 0.5：先定模板（别跳过）

**动笔前必须问一句**：有没有指定的期刊/学校/课程模板？

| 用户提供 | 处理 |
|---|---|
| Word 模板（`.docx`） | `python scripts/inspect_template.py 模板.docx --out work/template.json`，渲染时 `--template work/template.json` |
| PDF 模板 | 量页边距/字号/行距/缩进，手写 `template.json`（字段见 `references/00-template.md`） |
| **没有模板** | 直接用内置默认模板 `assets/template-default.json`：A4、边距 2.5cm、正文宋体小四 1.5 倍行距首行缩进 2 字符、黑体标题、五号图表注与参考文献 |

默认模板就是本项目那篇课程报告实际交付的版式，可直接用。模板详情与读模板的坑见 `references/00-template.md`。

> 为什么先定模板：字体字号决定"每行多少字"，进而决定每节写多少段。写到一半换模板，全文行数、页数、图表宽度全要重排。

## 阶段 1：检索与筛选（别一上来就下载）

1. 拆 3–5 个检索主题（如：总体架构综述 / 线控制动 / 线控转向 / 智能悬架 / 底盘域控协同）。
2. 每个主题分别检索中文（知网、万方、维普、百度学术）与外文（Web of Science、Scopus、IEEE Xplore、ScienceDirect、Springer）。
3. 候选先只存**题录**：标题、作者、期刊、年份、DOI、来源库。落在 `.workbuddy/cand_list.txt`（或 CSV）。
4. 初筛规则：标题命中主题词 → 摘要确认有方法/结果 → 综述类单独标记（写引言与背景用）→ 剔除重复（同 DOI、同标题不同译名）。
5. 目标数量按"正文引用处数 × 1.1"倒推，别贪多；每篇都要能被正文引用到，否则是负担。

参考 `references/01-search.md`（主题拆分模板、各库检索式、中外文配额、去重规则）。

## 阶段 2：批量下载与归档（用户给清单，你来下）

用户往往一次给一批文献目录（标题列表 / DOI 列表 / 知网、WoS 导出的 RIS / Excel）。**不要一篇篇手动找**，按队列跑：

**2.1 编队**（先确认再动手）

```powershell
python scripts/make_queue.py --from-text 文献目录.txt `
    --buckets "01_总体架构与综述,02_线控制动与驱动,03_线控转向,04_智能悬架,05_底盘域协同" `
    --out "00_题录与获取状态/download_queue.csv" `
    --preview-md "00_题录与获取状态/队列预览.md"
```
`--from-text / --from-csv / --from-bib / --from-ris` 四选一，`--append` 可补单。
把 `队列预览.md` 给用户过一眼（条数、年份、主题桶），确认后再下。

**2.2 问清通路**（一次问完）：能不能连校园网？内网直连还是 WebVPN？学校订了哪些库？

| 通路 | 谁来做 |
|---|---|
| 校园网内网直连 | 你来，直接访问 `doi.org` 与数据库 |
| WebVPN / CARSI 机构登录 / 验证码 | **用户来做**，用 `interaction_request_action` 请其接管，登录完继续 |
| 会话过期 | 停下请用户重登，从中断那条接着跑 |

**2.3 逐条下载**：每篇按 `DOI 直解 → 出版社 PDF → 开放获取 → 知网/万方 → 放弃` 顺序，一条只试两条路径；
文件名 `序号_一作_年_短标题.pdf`，按主题桶落盘；**每下完一条立刻写回 CSV**（断点续传的唯一保障）；
每 5–8 条停 20–40 秒，别触发风控；不并行开一堆标签页。

**2.4 体检**（必做，最容易翻车的一步）

```powershell
python scripts/verify_pdfs.py --dir . --queue "00_题录与获取状态/download_queue.csv" --rename
```
判四件事：文件头 `%PDF-`、页数 ≥3、大小 ≥20KB、首页文本与标题重合度 ≥0.12。
`非PDF / 过小 / 页数少 / 标题不符` 一律重下或降级，别凑合。

**2.5 收尾**：受阻条目写进 `00_题录与获取状态/下载说明.md`（状态只用 `无权限 / 无法定位 / 标题不符` 三种口径）；
全部 PDF 抽一次首页文本供写作使用：

```powershell
python scripts/extract_pdf_images.py --abstracts --dir "0*" --out .workbuddy/abstracts_dump.txt
```

完整协议（校园网三种形态、知网 CAJ 处置、失败降级链、合规边界）见 `references/02b-ai-download.md`；
落盘规范与抽图见 `references/02-download.md`。

## 阶段 3：题录核验与 Zotero 入库

1. 生成 `00_题录与获取状态/40篇文献题录清单.csv`：序号、文件名、标题、作者、期刊、年卷期页、DOI、获取状态。
2. **逐条核对元数据**，尤其从 Crossref 自动导入的中文文献：常出现"标题变英文""作者缺失""页码只有一个数"。
3. 导出 `论文参考文献_XX条_Zotero导入.bib` 与 `.ris`，导入 Zotero 并建专用收藏夹；确认条数与清单一致。
4. 正文要引用的条目，先在 Zotero 里把作者、页码、语言改对——**入库时改，比事后改库便宜十倍**。

参考 `references/03-zotero.md`（导入、收藏夹、元数据修复、sqlite 直改的安全流程）。

## 阶段 4：先写骨架，再填肉

写作顺序固定为：**标题 → 摘要 → 章节大纲 → 每节论点句 → 展开成段 → 图表位 → 结论**。

- 大纲落 `课程报告_选题与写作框架.md`：每节一句话论点 + 计划引用哪几篇（用 key，如 `[@09]`）。
- 正文用**结构化内容文件**而不是直接改 docx：`report_blocks.py` 里一个 `BLOCKS` 列表，元素是 `("h1"|"h2"|"p"|"fig"|"table"|"quote", 内容)`。
- 段落写法：一句判断 + 一到两句证据（带引用）+ 一句承接。**不要写"随着…的发展"这类空转句**。
- 中文文献与外文文献的观点要**对照**着写（国外提出方法、国内做改进/验证），这是综述的评分点。

参考 `references/04-writing.md`（大纲模板、段落模板、常见退稿句式、如何把摘要写成 200 字）。

## 阶段 5：出图（三类图，三种做法）

| 类型 | 用途 | 做法 |
|---|---|---|
| 示意/架构图 | 自己的框架、分类、流程 | Pillow 手绘（`scripts/fig_primitives.py`），矢量感靠白底+细线+统一字号 |
| 引文图 | 借用他人机理图/构型图 | 从 PDF 抽嵌入位图（`scripts/extract_pdf_images.py`），**图注必须写"引自文献[n]"** |
| 数据图 | 对比、趋势、性能 | matplotlib 出 300dpi PNG；中文用 `SimHei`，负号 `axes.unicode_minus=False` |

硬规则：
- 同一篇文章里**字号只有两档**（标题 34、正文 26 之类），线宽统一，配色不超过三色；
- 图宽按栏宽给（A4 单栏 12–15 cm），别让 Word 二次缩放；
- 每张图必须有"图N　说明"，N 与正文首次提及顺序一致；
- 抽来的位图若分辨率低于 150dpi，宁可重画也别硬插。

参考 `references/05-figures.md`（图元函数、matplotlib 中文配置、抽图筛选阈值、图注规范）。

## 阶段 6：渲染 Word

```powershell
python scripts/build_report.py --spec work/content.json --figs work/figs --out "报告.docx" `
    [--template work/template.json]
```

渲染器负责：标题层级样式、正文两端对齐首行缩进 2 字符、图居中+图注、三线表、页码、参考文献区。
`[@key]` 在正文里按**首次出现顺序**自动编号为 `[1][2]`，文末按 GB/T 7714-2015 顺序编码制生成条目。
不给 `--template` 时用 `assets/template-default.json`；所有字号/行距/边距都来自模板 JSON，**不写死在代码里**。

要求：内容与排版分离——**改文字只改 content.json，重跑渲染，不要手改 docx**。

参考 `references/04-writing.md` 的 "content.json 结构"。

## 阶段 7：挂真 Zotero 引用（可选但推荐）

课程报告若要求"用文献管理软件"，或后续还要改文献，就把文本 `[n]` 升级为 Zotero 域：

```powershell
python scripts/prepare_docx.py "报告.docx" --out work
python scripts/zotero_items.py --collection <KEY> --out work      # 需 Zotero 运行
# 人工建 work/num2key.json
python scripts/build_citations.py "报告.docx" --anchors work/anchors.json --map work/num2key.json `
    --items work/csl_items.json --ids work/item_ids.json --out work/draft.docx
python scripts/inject_prefs.py inject work\draft.docx
cscript //nologo scripts/zotero_refresh.vbs work\draft.docx work\refresh.log 12
cscript //nologo scripts/apply_superscript.vbs work\draft.docx work\sup.log
python scripts/fix_bib_fonts.py work\draft.docx
```

细节、失败对照、sqlite 改库见 `references/06-citations.md`。

## 阶段 8：字数与格式验收

```powershell
python scripts/measure_chars.py "报告.docx" --min 6000
python scripts/check_refs.py "报告.docx" --expect 42
```

- 字数：按课程口径统计，分节列出，标出离下限还差多少字、差在哪一节；
- 引用：正文编号连续、每条都出现在文末、文末每条都被引用过（孤儿条目要删）；
- 图表：编号连续、正文都有"如图N所示"；
- 页面：导出 PDF 后**逐页看图**，检查孤行、图表跨页、中文缺字、公式错位。

## 阶段 9：交付

- 交付物：`报告.docx` + `报告.pdf`；需要点角标跳转再加 `_可跳转阅读版.docx/.pdf`（`scripts/make_jump.py`）。
- 备份：`00_题录与获取状态/` 放原稿备份与文本上标备份。
- 交付说明里写清：用 **Microsoft Word** 打开（WPS 另存会破坏域）、改文献后点 Zotero → Refresh。

---

## 全局约束（每条都踩过）

1. **顺序不能反**：没有要求清单就写作 = 返工；没有模板就排版 = 重排；没有题录就写引用 = 编号全错。
2. **内容与排版分离**：正文只存在 content 文件里，docx 是编译产物。
3. **先备份再动手**：任何批量改写前，原稿复制一份带"备份"字样。
4. **同一时刻只留一个 Word 实例**：操作前 `Get-Process WINWORD | Stop-Process -Force`，删同目录 `~$*.docx`。
5. **数字要能追溯**：字数、篇数、图号、引用编号，都能用脚本重算，不靠眼看。
6. **不擅自改用户库**：动 Zotero 题录前备份 `zotero.sqlite`，且只在 Zotero 关闭时写。

## 失败速查

| 现象 | 原因 | 处置 |
|---|---|---|
| 字数总差一点 | 口径不一致 / 引言与结论太薄 | `measure_chars.py` 校准；补"对比表"与"研究空白"段最省字 |
| 参考文献编号乱 | 手写编号 | 用 `[@key]` 自动编号，或阶段 7 挂域 |
| 图在 Word 里糊 | 位图 <150dpi 或被放大 | 重出 300dpi，宽度按栏宽给定 |
| 三线表变网格表 | 直接套用表格样式 | 用渲染器的 `table` 块（只保留上/中/下三条线） |
| PDF 中文字形重叠 | run 只设了西文字体 | 显式设 `eastAsia=宋体`，见 `fix_bib_fonts.py` |
| Zotero 刷新无反应 | 缺文档首选项 / 宏名不对 | 见 `references/06-citations.md` |

## 目录

```
SKILL.md
assets/template-default.json   内置默认模板（本项目交付版式）
references/00-template.md      模板索取、读模板、PDF 模板量法
references/01-search.md        检索、主题拆分、去重
references/02-download.md      下载归档、摘要抽取、合法边界
references/02b-ai-download.md  AI 批量下载：编队、校园网/WebVPN 登录、体检、降级、合规
references/03-zotero.md        导入、收藏夹、元数据修复
references/04-writing.md       大纲、段落模板、content.json 结构
references/05-figures.md       三类图的做法与规范
references/06-citations.md     Zotero 域注入原理与排错
references/07-environment.md   环境、路径、样式安装
scripts/                       渲染、量字、抽图、制图、引用域全套
```
