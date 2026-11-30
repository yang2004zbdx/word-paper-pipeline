# 环境与安装

## 必需组件

| 组件 | 要求 | 检查方式 |
|---|---|---|
| Windows | 10/11 | — |
| Microsoft Word | 2016 及以上（Office16） | `Get-Item "C:\Program Files\Microsoft Office\root\Office16\WINWORD.EXE"` |
| Zotero | 7.x 桌面版 | `Get-Process zotero` |
| Word 插件 | `%APPDATA%\Microsoft\Word\STARTUP\Zotero.dotm` | 文件存在即已装 |
| Python | 3.9+ | `python --version` |
| python-docx | `pip install python-docx` | `python -c "import docx"` |
| pypdf（可选） | 校验 PDF 链接 | `pip install pypdf` |

## 关键路径（按机器实际情况替换）

```
Zotero 数据目录     %USERPROFILE%\Zotero            （含 styles\、zotero.sqlite）
Zotero 配置目录     %APPDATA%\Zotero\Zotero\Profiles\<随机>.default
Word 启动模板       %APPDATA%\Microsoft\Word\STARTUP\Zotero.dotm
Word 可执行         C:\Program Files\Microsoft Office\root\Office16\WINWORD.EXE
Zotero 可执行       C:\Program Files\Zotero\zotero.exe 或 D:\Zotero\zotero.exe
```

确认数据目录：读 `%APPDATA%\Zotero\Zotero\Profiles\*.default\prefs.js` 中
`user_pref("extensions.zotero.dataDir", "...")`。

## 安装 GB/T 7714-2015 样式

Zotero 自带样式里没有该国标样式，需手工放入数据目录：

```powershell
# 下载（zotero.org 可直连；raw.githubusercontent.com 在部分网络下会被截断/超时）
Invoke-WebRequest "https://www.zotero.org/styles/china-national-standard-gb-t-7714-2015-numeric" `
  -OutFile "$env:USERPROFILE\Zotero\styles\china-national-standard-gb-t-7714-2015-numeric.csl"
```

校验：文件 >10KB、以 `</style>` 结尾、含 `<id>http://www.zotero.org/styles/china-national-standard-gb-t-7714-2015-numeric</id>`。

**然后必须完全退出并重启 Zotero**，样式只在启动时扫描；否则请求该样式会静默回退到默认的 author-date 样式。

样式 ID 速查：

```
GB/T 7714-2015 顺序编码制  http://www.zotero.org/styles/china-national-standard-gb-t-7714-2015-numeric
IEEE                        http://www.zotero.org/styles/ieee
APA                         http://www.zotero.org/styles/apa
```

## Zotero 本地 API（读条目用）

- 基址 `http://127.0.0.1:23119/api/users/0`
- 需请求头：`Zotero-API-Key: <本机 key>`、`Zotero-Server-ID: <本机 id>`
  （从 Zotero 设置 → 高级 → 或首次调用报错信息中获取；也可读取 `prefs.js` 中 `extensions.zotero.httpServer.*`）
- 常用：`GET /collections/<KEY>/items?format=csljson&limit=100`、`GET /items/<KEY>?format=csljson`
- 注意：**只读**。PATCH/POST 会直接断开连接。写库必须走 sqlite（见 internals.md）。

## 文档偏好里的用户 ID

citationItems 的 `uris` 形如 `http://zotero.org/users/<USERID>/items/<KEY>`，
`USERID` 可在上述 API 返回的 csljson `id` 字段（也是 URI）里看到，或查询 `zotero.sqlite` 的 `settings` 表。

## 与 WPS 共存

`.docx` 默认可能关联 WPS。用 COM 调 Word 时必须显式用 `WINWORD.EXE`，
不要依赖 `start "" file.docx`（会拉起 WPS，域结构可能被改写）。
