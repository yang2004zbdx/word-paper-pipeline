# 内部结构与原理

## 1. Word 侧的域长什么样

docx 里每个引用由 5 个 run 组成（`word/document.xml`）：

```xml
<w:r><w:fldChar w:fldCharType="begin"/></w:r>
<w:r><w:instrText xml:space="preserve"> ADDIN ZOTERO_ITEM CSL_CITATION {...json...} </w:instrText></w:r>
<w:r><w:fldChar w:fldCharType="separate"/></w:r>
<w:r><w:rPr><w:vertAlign w:val="superscript"/></w:rPr><w:t>[12]</w:t></w:r>   <!-- 结果区 -->
<w:r><w:fldChar w:fldCharType="end"/></w:r>
```

- `instrText` 必须带 ` ADDIN ` 前缀和 `ZOTERO_` 前缀，**前后各一个空格**；Zotero DLL 会自己加/去前缀。
- 结果区可以多 run；Zotero 刷新时整体重写它。
- 文献表域：` ADDIN ZOTERO_BIBL {"uncited":[],"omitted":[],"custom":[]} CSL_BIBLIOGRAPHY `。
- 文献表通常是**一个域跨多个段落**：结果区里每条文献是一个 `<w:p>`。

## 2. 引用 JSON 结构

```json
{
  "citationID": "cit1",
  "properties": {"formattedCitation": "[12]", "plainCitation": "[12]", "noteIndex": 0},
  "citationItems": [
    {"id": 1878,
     "uris": ["http://zotero.org/users/14657492/items/DSYLZZ3T"],
     "itemData": {"id": "DSYLZZ3T", "type": "article-journal", "title": "...", "...": "..."}}
  ],
  "schema": "https://raw.githubusercontent.com/citation-style-language/schema/raw/master/csl-citation.json"
}
```

- 条目识别优先用 `uris`；`id` 用库内数字 itemID（只用于引用去重/索引），没有也能刷新，但建议补上。
- `itemData` 直接放 API 返回的 csljson 对象（**注意 API 返回的是数组，要取 `[0]`，否则 itemData 会变成 list**）。
- `formattedCitation` 只是刷新前的占位，刷新后会被真实排版覆盖。

## 3. 文档首选项（DocumentData）

Zotero 从 Word 自定义文档属性 `ZOTERO_PREF_1`、`ZOTERO_PREF_2`… 读取，**每段最多 255 字符**，按序号拼接。
内容是 XML（不是 JSON）：

```xml
<data data-version="3" zotero-version="7.0">
  <session id="<随机ID>"/>
  <style id="http://www.zotero.org/styles/china-national-standard-gb-t-7714-2015-numeric"
         locale="zh-CN" hasBibliography="1" bibliographyStyleHasBeenSet="0"/>
  <prefs><pref name="fieldType" value="Field"/></prefs>
</data>
```

要点：

- 缺这段属性时，Zotero 刷新会先弹"文档首选项"对话框并**阻塞**，自动化就会卡死。
- 用 Word COM 的 `CustomDocumentProperties.Add(name, False, 4, value)` 写长字符串**不可靠**（会截断/不落盘），
  因此直接改 zip 里的 `docProps/custom.xml` 最稳。
- Zotero 刷新后会**改写**这段属性（换成它自己的序列化，含 `bibliographyStyleHasBeenSet="1"`），属正常现象。

## 4. Word 宏入口

`Zotero.dotm` 的 `Zotero` 模块里是**无参**的 Public Sub：

```
ZoteroRefresh            -> ZoteroCommand "refresh"
ZoteroSetDocPrefs        -> "setDocPrefs"
ZoteroAddEditCitation    -> "addEditCitation"
ZoteroAddEditBibliography-> "addEditBibliography"
ZoteroRemoveCodes        -> "removeCodes"
```

`ZoteroCommand` 找到 Zotero 的窗口（Zotero 6 是 `ZoteroMessageWindow`，Zotero 7 是 `Mozilla_zotero_*_RemoteWindow`），
用 `WM_COPYDATA` 发命令行给 `zotero.exe -silent -ZoteroIntegrationAgent WinWord -ZoteroIntegrationCommand <cmd> -ZoteroIntegrationDocument <doc路径>`。

- **不要**调 `ZoteroRibbon.ZoteroRibbonRefresh`：那是功能区回调，签名要求 `IRibbonControl`，COM 调用会报 449。
- 调用方式：VBScript 的 `word.Run "ZoteroRefresh"` 最省事（PowerShell 的 COM 可选参数处理会报 DISP_E_PARAMNOTOPTIONAL）。

## 5. sqlite 只读查询（取数字 itemID）

```python
import sqlite3
c = sqlite3.connect("file:C:/Users/<u>/Zotero/zotero.sqlite?immutable=1", uri=True)
cur = c.cursor()
cur.execute("select itemID, key from items where key=?", ("DSYLZZ3T",)).fetchone()
```

## 6. sqlite 改题录（补作者 / 改标题 / 补页码）

前提：**关闭 Zotero**，先备份 `zotero.sqlite`。表结构：

- 字段值：`itemData(itemID, fieldID, valueID)` + `itemDataValues(valueID, value)`；`fields(fieldID, fieldName)`
  常用 fieldID：title=1、date=6、language=7、volume=19、pages=32、publicationTitle=38、DOI=59、issue=76（各库可能不同，先查 `fields`）。
- 作者：`itemCreators(itemID, creatorID, creatorTypeID, orderIndex)` + `creators(creatorID, firstName, lastName, fieldMode)`。
  中文姓名为单字段：`firstName=''`、`lastName='熊璐'`、`fieldMode=1`。`author` 的 creatorTypeID 通常是 8。
- 复用已存在的 creator（`lastName+firstName+fieldMode` 有唯一约束），不要盲目 insert。
- 改完 `update items set dateModified=..., synced=0`，Zotero 重启后生效；本地 API 立即能读到新值。

## 7. 可跳转阅读版

Zotero 域**本身不支持点击跳转**（Ctrl+单击是"编辑引用"）。若用户要"点角标跳到文末"：

1. 复制主文件为 `..._可跳转阅读版.docx`；
2. 给每条文献段插书签 `ref_1`…`ref_n`（`bookmarkStart`/`bookmarkEnd`，id 唯一）；
3. 把每个引用域的**结果区** run 包进 `<w:hyperlink w:anchor="ref_N">`，N 取结果文字里第一个数字；
4. 给这些 run 的 rPr 补 `color=000000`、`u=none`，避免变成蓝色下划线。

代价：这版一旦在 Word 里点 Zotero Refresh，超链接会被重写掉，只能当只读稿。
导出 PDF 后可用 pypdf 检查 `/Annots` 数量是否等于引用数。

## 8. 字体与 PDF 渲染

文献表 run 若只设了 `ascii/hAnsi`（如 Cambria）而没有 `eastAsia`，中文会走主题回退字体，
PDF 导出容易出现**字符重叠/字距错乱**。统一设：

```
w:rFonts ascii="Times New Roman" hAnsi="Times New Roman" eastAsia="宋体" cs="Times New Roman"
w:sz=21 w:szCs=21   （五号 10.5pt）
```

## 9. 调试素材

- 宏源码：从 `Zotero.dotm` 里取 `word/vbaProject.bin`，用 `oletools` 反编译：
  `pip install oletools` → `VBA_Parser(path).extract_macros()`
- 域指令：`docx` 解压后 `word/document.xml` 里搜 `CSL_CITATION`
- 刷新日志：`zotero_refresh.vbs` 会逐条打印字段结果，用于判断 Zotero 是否真的接管了
