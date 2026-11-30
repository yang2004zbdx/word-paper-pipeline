' 导出 PDF (ASCII only)
' 用法: cscript //nologo export_pdf.vbs "<in.docx>" "<out.pdf>"
Option Explicit

Dim src, dst, fso
src = WScript.Arguments(0)
dst = WScript.Arguments(1)
Set fso = CreateObject("Scripting.FileSystemObject")

Dim word, doc
Set word = CreateObject("Word.Application")
word.Visible = False
word.DisplayAlerts = 0
Set doc = word.Documents.Open(src, False, True)
doc.ExportAsFixedFormat dst, 17
doc.Close 0
word.Quit
WScript.Echo "pdf exported: " & fso.FileExists(dst)
