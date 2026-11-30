<div align="center">

# 从零写一篇课程报告

![platform](https://img.shields.io/badge/Windows-Word%20%2B%20Zotero%207-1f6feb?style=flat-square)
![python](https://img.shields.io/badge/python-3.9%2B-3776ab?style=flat-square&logo=python&logoColor=white)



## 流程

```mermaid
flowchart TD
    A["读要求"] --> B["定模板"] --> C["找文献"] --> D["下载"] --> E["录 Zotero"]
    E --> F["写正文"] --> G["做图"] --> H["排版出 docx"] --> I["挂引用"] --> J["验收交付"]
```

<p align="center">图 1　从读要求到交付 PDF 的先后顺序</p>

顺序不能乱，每一步都留下一个文件，后面出问题能退回去（图 1 从上往下）。下面按步说，具体怎么做在 `references/` 里。

**先把要求翻译成条目。** 字数按哪个口径、参考文献要几篇、近五年占多少、图表要不要编号、封面什么格式，一条条写下来。含糊的地方先假设一个，让对方确认，别写到一半再改。

**版式先定。** 有学校或期刊模板就读它，没模板就用 `assets/template-default.json`，那是这篇报告实际交上去的版式：A4，边距 2.5 厘米，正文宋体小四、1.5 倍行距、首行缩进两字。字号行距全写在 JSON 里，代码里没有写死，换模板不用改脚本。

**文献按章节分。** 我把选题拆成五个主题，一个主题一个目录，也正好是正文的五个小节。找的时候就知道这篇将来用在哪，不至于下了一堆发现没处引。

**下载这件事交给程序。** 你给一份清单，几十条也行，脚本编成队列，一条一行。有校园网就直接下，要在校外就你先登录 WebVPN，登录完剩下的重复劳动交给程序跑。下完自动检查一遍，落到磁盘上的经常是登录页，不是论文。

**写完再动 docx。** 正文写在 `content.json` 里，`[@key]` 标引用位置，渲染时按出现顺序自动编号。改文字改 JSON，重跑，不手改 Word。

**交之前逐页看 PDF。** 中文缺字、图被拆到下一页、表格只剩两行在第二页，这些在 Word 里看不出来，导出 PDF 才看得见。

走到哪一步都该留下一个文件，出问题顺着往回找（表 1）。

<p align="center">表 1　各阶段留下的文件</p>

| 步骤 | 留下的文件 | 给谁用 |
| :--- | :--- | :--- |
| 读要求 | `选题与写作框架.md` | 自己对照，也是给老师看的依据 |
| 定模板 | `template.json` | 渲染时读，换版式只改这一个 |
| 找文献 | 候选题录 CSV | 确认篇数和年份分布 |
| 下载 | `download_queue.csv` + 五个主题目录 | 断点续传，也知道谁没下到 |
| 录 Zotero | 题录清单、`.bib`、`.ris` | 导入、以后改文献 |
| 写作 | `content.json` | 渲染的唯一来源 |
| 做图 | `figs/*.png` | 插进 docx |
| 验收 | 导出的 PDF | 逐页看 |

## 脚本

`scripts/` 下有十七个，常用的七个列在表 2。

<p align="center">表 2　常用脚本</p>

| 脚本 | 干什么 |
| :--- | :--- |
| `inspect_template.py` | 读一个 docx 模板，把页边距、字体、字号、行距、缩进导成 JSON |
| `build_report.py` | 把 `content.json` 渲染成排好版的 docx，表格是三线表，图表编号自动 |
| `measure_chars.py` | 按 Word「字符数（不计空格）」的口径分节数，告诉你还差多少、差在哪节 |
| `make_queue.py` | 把文献清单（粘贴的文本、CSV、BibTeX、RIS）编成下载队列 |
| `verify_pdfs.py` | 检查下到的 PDF 是不是真论文，顺便回写队列状态、按序改名 |
| `extract_pdf_images.py` | 从 PDF 里抽图，或者批量抽首页摘要给写作用 |
| `fig_primitives.py` | 画示意图用的几个图元：方框、箭头、序号圆圈 |

表 2 之外还有十个，是 Zotero 引用那一套（`prepare_docx.py`、`build_citations.py`、`zotero_refresh.vbs` 等），只有在需要把文本引用升级成真引用域时才用得上，步骤写在 `references/06-citations.md`。

## 磨人的地方

这些都是一条条试出来的，写在这里省得再试一遍。

**字数口径会骗人。** 要求写的「不少于六千字」，多半指字符数不计空格，Word 状态栏那个「字数」会少一成多。按那个数写，交上去就差点。开工前拿一份旧文档量一下，心里有数。

**表格能拆到两页，哪怕它只有两行。** Word 默认允许行跨页。要加 `cantSplit`、表头重复、行间 `keep_with_next`，一张表才会整块换页。

**图在 Word 里拉大会糊。** 图片插入时给的宽度就是它的有效分辨率，后面再拉大等于插值放大。按栏宽（A4 单栏 12 到 15 厘米）一次给定，位图做 300dpi。

**中文字体只设一个会出事。** 只设西文字体，文档里看着正常，导出 PDF 标题的字会挤在一起。每个 run 都要显式设 `eastAsia`。

**Zotero 装的新样式不生效。** csl 文件放进 `styles/` 了，输出还是老的，因为它只在启动时扫一遍，得重启。刷新宏要调无参的 `ZoteroRefresh`，带 `ZoteroRibbon.` 前缀会报 449。文档里缺 `ZOTERO_PREF_*` 那几个偏好，刷新会卡在弹窗上等不到结果。

**下载按钮点下去，落盘的常常不是论文。** 权限页、登录页、0 字节占位文件都可能。看文件头是不是 `%PDF-`，页数够不够，第一页的文字跟标题对不对得上。

**Word 会锁文件。** 上次没退干净的 `WINWORD.EXE`，加上同目录的 `~$xxx.docx`，会让下一次保存提示只读。操作前先清掉。

## 目录

```
SKILL.md                       给 agent 读的完整工作流
assets/template-default.json   默认版式
references/
  00-template.md               怎么要模板、怎么读模板
  01-search.md                 拆主题、检索、去重
  02-download.md               下载后的落盘规范、抽摘要、抽图
  02b-ai-download.md           批量下载：编队、校园网登录、体检、失败的怎么记
  03-zotero.md                 题录核验与入库
  04-writing.md                大纲、段落写法、content.json 结构
  05-figures.md                三类图怎么做
  06-citations.md              Zotero 引用域的原理和排错
  07-environment.md            环境、路径、样式
scripts/                       十七个脚本
```

## 用法

可以直接把 `SKILL.md` 和相关 `references/` 交给支持读文件的 AI 助手，让它按流程做；脚本单独也能用，都是命令行加参数，`python 脚本名 --help` 有说明。

只在 Windows + Microsoft Word + Zotero 7 上验证过，别的环境没试。

没附许可证，要开源自己加一个。
