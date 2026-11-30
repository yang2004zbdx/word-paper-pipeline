' 把 Zotero 引用域的“结果区”重新设为上标（刷新会丢掉上标）(ASCII only)
' 用法: cscript //nologo apply_superscript.vbs "<docx>" "<log.txt>"
Option Explicit

Dim docPath, logPath, fso
docPath = WScript.Arguments(0)
logPath = WScript.Arguments(1)
Set fso = CreateObject("Scripting.FileSystemObject")

Sub LogMsg(msg)
  Dim f
  Set f = fso.OpenTextFile(logPath, 8, True, -1)
  f.WriteLine msg
  f.Close
End Sub

Dim word, doc, fld, cits, bibs, code
Set word = CreateObject("Word.Application")
word.Visible = False
word.DisplayAlerts = 0
Set doc = word.Documents.Open(docPath, False, False)
LogMsg "opened fields=" & doc.Fields.Count

cits = 0
bibs = 0
For Each fld In doc.Fields
  code = fld.Code.Text
  If InStr(code, "CSL_CITATION") > 0 Then
    cits = cits + 1
    fld.Result.Font.Superscript = True
  ElseIf InStr(code, "CSL_BIBLIOGRAPHY") > 0 Then
    bibs = bibs + 1
  End If
Next
LogMsg "citation fields=" & cits & " bibliography fields=" & bibs

doc.Save
LogMsg "saved"
doc.Close 0
word.Quit
LogMsg "done"
