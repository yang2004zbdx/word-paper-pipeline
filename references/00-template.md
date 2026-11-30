# 00 模板：先定版式，再动笔

## 1. 开工第一句就该问

> 有指定的期刊/学校/课程模板吗？（Word 或 PDF 都行）没有的话我用内置默认模板。

三种情况：

| 情况 | 做法 |
|---|---|
| 用户给了 `.docx` 模板 | `python scripts/inspect_template.py 模板.docx --out template.json`，再 `build_report.py --template template.json` |
| 用户给了 `.pdf` 模板 | 先用 `pdf` 技能转 docx（或直接量关键值：页边距、字号、行距、缩进），手写 `template.json` |
| 没有模板 | 用 `assets/template-default.json`（A4、2.5cm 边距、宋体小四、1.5 倍行距、首行缩进 2 字符、黑体标题、五号图表注与参考文献） |

**默认模板不是随便定的**：它就是本项目那篇 6000 字课程报告实际交付用的版式，能直接过答辩审阅。

## 2. 模板控制什么

```json
{
  "page":   {"width_cm": 21, "height_cm": 29.7, "margin_cm": 2.5},
  "title":  {"size": 18, "zh": "黑体", "align": "center", "after": 12},
  "body":   {"size": 12, "zh": "宋体", "en": "Times New Roman", "line": 1.5, "indent_chars": 2},
  "h1":     {"size": 15, "zh": "黑体", "before": 14, "after": 8},
  "h2":     {"size": 13, "zh": "黑体", "before": 8, "after": 4},
  "caption":{"size": 10.5, "line": 1.2},
  "refs":   {"title_size": 15, "size": 10.5, "line": 1.3, "hanging_pt": 21},
  "table":  {"size": 10.5, "top_bottom_pt": 1.5, "mid_pt": 0.75}
}
```

模板**不控制**、需要人工确认的：页眉页脚文字、封面、目录、页码格式（罗马/阿拉伯）、双栏、脚注样式。
这几项在交付前单独检查一遍，`build_report.py` 只负责正文与参考文献。

## 3. 从 docx 模板读数

```powershell
python scripts/inspect_template.py "期刊模板.docx" --out work/template.json
```

脚本读的是 `styles.xml` 里的 Normal / Heading 1 / Heading 2 / Title：

- 字号、加粗、中西文字体、行距、首行缩进、页面与页边距；
- 读不到的值输出 `null`，渲染时落回默认；
- 末尾 `_observed_body_size` 是"正文里出现最多的字号"，用来核对 Normal 是否被实际使用。

**人工核对三件事**：正文字号、行距、一级标题字号。模板里常把标题写成"小三加粗"，脚本读到的可能是段落样式继承值，看着不对就直接改 JSON。

## 4. PDF 模板

PDF 没有样式表，只能量：

| 项 | 量法 |
|---|---|
| 页边距 | 版面上下左右留白 ÷ 页面尺寸；A4 = 21×29.7cm |
| 正文字号 | 按"每行约多少字"反推：行宽 16cm、每行 40 字 → 约 10.5–12pt |
| 行距 | 行基线间距 ÷ 字号 |
| 缩进 | 段首空 2 字符则 `indent_chars=2` |

量完手写 `template.json`，字段同上。

## 5. 常见模板坑

- 模板要求"正文小四、但表格五号"——`table.size` 单独给；
- 模板要求"参考文献不加编号"——把 `refs` 段改成非列表格式（本项目默认是 GB/T 顺序编码制，带 `[n]`）；
- 模板是双栏——`build_report.py` 不支持双栏，需在 Word 里分节后手工设栏，或改用单栏再排版；
- 模板带封面与目录——正文从第 2 节开始，封面手写，别让脚本覆盖。
