<div align="center">

# 从 0 写一篇课程报告

**读要求 → 定模板 → 检文献 → 批量下载 → 题录入库 → 写作 → 出图 → 排版 → 挂引用 → 验收交付**

一套可执行的中文论文 / 课程报告生产流水线，每一步都有脚本，中间产物全部落盘可复查。

![platform](https://img.shields.io/badge/platform-Windows%20%7C%20Word%20%7C%20Zotero%207-1f6feb?style=flat-square)
![python](https://img.shields.io/badge/python-3.9%2B-3776ab?style=flat-square&logo=python&logoColor=white)
![format](https://img.shields.io/badge/GB%2FT%207714--2015-顺序编码制-2da44e?style=flat-square)
![stage](https://img.shields.io/badge/pipeline-10%20stages-8250df?style=flat-square)

</div>

---

本仓库内容来自一次真实的 6000 字课程报告实践（《智能线控底盘一体化协同控制研究综述》）。
流程、脚本和踩过的坑都是一手整理，不是纸上推演。

## 它解决什么

| 卡点 | 这里的做法 |
| :--- | :--- |
| 不知道从哪下手 | 10 个阶段，每阶段有**产出物**和**验收点**，没做完不进下一步 |
| 排版反复返工 | 动笔前先定模板；排版参数独立成 JSON，代码里没有写死字号 |
| 文献太多下不完 | 把清单编成队列，AI 逐条下载 + 自动体检，登录交给人、劳动交给机器 |
| 下了却写不进去 | 检索阶段按章节分桶，写作时 `[@key]` 占位，渲染时自动编号 |
| 字数总差一点 | 每节字数预算 + 按 Word「字符数(不计空格)」口径实时核对 |
| 图不清楚、编号乱 | 三类图三种做法；渲染器自动编图号、表号 |
| 参考文献格式不对 | GB/T 7714-2015 顺序编码制自动生成，可进一步升级为真 Zotero 域 |

## 流程

```mermaid
flowchart LR
    A["0 读要求<br/>验收清单"] --> B["0.5 定模板<br/>上传 or 默认"]
    B --> C["1 检索筛选<br/>主题分桶"]
    C --> D["2 AI 批量下载<br/>队列 + 体检"]
    D --> E["3 题录核验<br/>Zotero 入库"]
    E --> F["4 大纲写作<br/>content.json"]
    F --> G["5 出图<br/>示意/引文/数据"]
    G --> H["6 渲染 docx<br/>三线表·自动编号"]
    H --> I["7 挂 Zotero 域<br/>可选"]
    I --> J["8 字数格式验收"]
    J --> K["9 交付<br/>docx + pdf"]
```

## 快速开始

```powershell
# 0.5 有模板就读模板，没有就用内置默认（A4 / 宋体小四 / 1.5 倍行距）
python scripts/inspect_template.py "期刊模板.docx" --out work/template.json

# 2 用户给一堆文献清单，先编成下载队列
python scripts/make_queue.py --from-text 文献目录.txt `
    --buckets "01_综述,02_方法,03_应用" `
    --out "00_题录与获取状态/download_queue.csv" `
    --preview-md "00_题录与获取状态/队列预览.md"

# 2 每轮下载后体检，并把状态回写到队列（断点续传靠它）
python scripts/verify_pdfs.py --dir . --queue "00_题录与获取状态/download_queue.csv" --rename

# 4 写作：content.json 里写正文 + [@key] 引用占位
# 5 出图：示意图 / 从 PDF 抽的引文图
python scripts/fig_primitives.py
python scripts/extract_pdf_images.py "文献.pdf" --out figs/cand --min-width 400

# 6 渲染
python scripts/build_report.py --spec work/content.json --figs work/figs `
    --out "报告.docx" --template work/template.json

# 8 验收
python scripts/measure_chars.py "报告.docx" --min 6000
python scripts/check_refs.py "报告.docx" --expect 42
```

## 阶段一览

| 阶段 | 做什么 | 产出物 | 参考 |
| :--- | :--- | :--- | :--- |
| 0 | 把课程要求翻译成硬指标 | `选题与写作框架.md` | `SKILL.md` |
| 0.5 | 定模板（用户上传 / 内置默认） | `template.json` | [00-template](references/00-template.md) |
| 1 | 拆主题、检索、初筛 | 候选题录 CSV | [01-search](references/01-search.md) |
| 2 | 批量下载、归档、体检 | `download_queue.csv` + 分桶 PDF | [02b-ai-download](references/02b-ai-download.md) |
| 3 | 题录核验、导入 Zotero | 题录清单 + bib/ris | [03-zotero](references/03-zotero.md) |
| 4 | 大纲、段落、结构化内容 | `content.json` | [04-writing](references/04-writing.md) |
| 5 | 示意图 / 引文图 / 数据图 | `figs/*.png` | [05-figures](references/05-figures.md) |
| 6 | 渲染成排版好的 docx | `报告.docx` | `SKILL.md` |
| 7 | 升级为真 Zotero 引用域 | 带 CSL 域的 docx | [06-citations](references/06-citations.md) |
| 8 | 字数、引用、图表、逐页验收 | 验收报告 | `SKILL.md` |
| 9 | 交付 docx + pdf（+ 可跳转版） | 交付包 | `SKILL.md` |

## 脚本

**写作与排版**

| 脚本 | 作用 |
| :--- | :--- |
| `inspect_template.py` | 读 docx 模板的页面 / 字体 / 行距 / 缩进 → `template.json` |
| `build_report.py` | `content.json` → 排版好的 docx（三线表、图表编号、GB/T 文献表） |
| `measure_chars.py` | 按 Word「字符数(不计空格)」口径分节统计 |
| `export_pdf.vbs` | Word 导出 PDF |

**文献与下载**

| 脚本 | 作用 |
| :--- | :--- |
| `make_queue.py` | 文献清单（文本 / CSV / BibTeX / RIS）→ `download_queue.csv` |
| `verify_pdfs.py` | 体检 PDF（文件头 / 页数 / 标题比对）并回写队列、可选改名 |
| `extract_pdf_images.py` | 批量抽 PDF 嵌入位图，或批量抽首页摘要 |

**插图**

| 脚本 | 作用 |
| :--- | :--- |
| `fig_primitives.py` | Pillow 图元库：盒子、箭头、序号徽标、中文字体 |

**Zotero 引用域（阶段 7 全套）**

| 脚本 | 作用 |
| :--- | :--- |
| `prepare_docx.py` | 抽取正文上标引用锚点与文末条目 |
| `zotero_items.py` | 走本地 API 取 csljson，查 sqlite 取 itemID |
| `build_citations.py` | 写入 `ZOTERO_ITEM CSL_CITATION` / `ZOTERO_BIBL` 域 |
| `inject_prefs.py` | 注入文档首选项，避免刷新弹窗卡死 |
| `zotero_refresh.vbs` | Word COM 调 `ZoteroRefresh` |
| `apply_superscript.vbs` | 刷新后恢复角标上标 |
| `fix_bib_fonts.py` | 文献表中西文字体统一，修 PDF 字形重叠 |
| `make_jump.py` | 生成"点角标跳到文末"的阅读版 |
| `check_refs.py` | 域数量、文献表、文档偏好、PDF 链接数自检 |

## 模板

有模板：`inspect_template.py` 读出参数，`build_report.py --template` 传入。
没模板：`assets/template-default.json` —— A4、边距 2.5cm、正文宋体小四 / Times New Roman、1.5 倍行距、首行缩进 2 字符、标题黑体、图表注与参考文献五号。这是实际交付过的课程报告版式。

## 一点经验

<details>
<summary><b>流程顺序（点开）</b></summary>

1. **先定模板再写字**：字号决定每行字数，写完再换版式等于重排。
2. **没有要求清单就开写 = 返工**：字数口径、篇数下限、图表编号，先问清楚。
3. **不要手写 `[n]`**：用 `[@key]` 让渲染器按首次出现顺序编号，插入新文献不致全篇错位。
4. **下载完必须体检**：落到磁盘的常常是登录页 HTML，不是论文。
</details>

<details>
<summary><b>排版细节（点开）</b></summary>

1. **字数口径**：课程要求多半是「字符数(不计空格)」，与 Word 状态栏「字数」差 10%–20%。
2. **表格会跨页**：必须 `cantSplit` + 表头重复 + 行间 keep_with_next。
3. **图宽一次给定**：Word 里拉伸会改变有效 dpi，位图低于 150dpi 直接糊。
4. **中文字形重叠**：run 必须显式设 `eastAsia`，只设西文字体会走主题回退。
</details>

<details>
<summary><b>Zotero 与 Word（点开）</b></summary>

1. **刷新无反应**：缺 `ZOTERO_PREF_*` 文档偏好会弹窗阻塞；宏要调无参的 `ZoteroRefresh`，带 `ZoteroRibbon.` 前缀报 449。
2. **Word 文件被锁**：残留 `WINWORD.EXE` 与 `~$*.docx` 会让保存报"只读"，操作前先清。
3. **VBScript 只能 ASCII**：cscript 按 ANSI 读文件，中文字符串会报"无效字符"。
4. **样式要重启 Zotero**：新增 `.csl` 后 Zotero 只在启动时扫描，不重启仍输出旧样式。
</details>

## 目录结构

```
word-paper-pipeline/
├─ SKILL.md                    技能主文件：10 阶段完整工作流
├─ references/
│  ├─ 00-template.md           模板索取、读模板、PDF 模板量法
│  ├─ 01-search.md             检索、主题拆分、去重
│  ├─ 02-download.md           落盘规范、摘要抽取、抽图
│  ├─ 02b-ai-download.md       AI 批量下载：编队、校园网、体检、降级
│  ├─ 03-zotero.md             题录核验与入库
│  ├─ 04-writing.md            大纲、段落模板、content.json 结构
│  ├─ 05-figures.md            三类图的做法与规范
│  ├─ 06-citations.md          Zotero 域原理与排错
│  └─ 07-environment.md        环境、路径、样式安装
├─ scripts/                    17 个脚本
└─ assets/template-default.json 内置默认模板
```

## License

未附带许可证；如需开源请自行添加（MIT / CC BY 4.0 等）。
