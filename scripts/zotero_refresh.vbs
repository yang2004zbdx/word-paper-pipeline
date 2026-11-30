' 打开文档 -> 调 Zotero 的 refresh 宏 -> 保存 (ASCII only, cscript 以 ANSI 读取)
' 用法: cscript //nologo zotero_refresh.vbs "<docx>" "<log.txt>" [等待轮数, 每轮2秒]
Option Explicit

Dim docPath, logPath, waitLoop, fso
docPath = WScript.Arguments(0)
logPath = WScript.Arguments(1)
If WScript.Arguments.Count > 2 Then
  waitLoop = CInt(WScript.Arguments(2))
Else
  waitLoop = 12
End If
Set fso = CreateObject("Scripting.FileSystemObject")

Sub LogMsg(msg)
  Dim f
  Set f = fso.OpenTextFile(logPath, 8, True, -1)
  f.WriteLine "[" & Right("0" & Hour(Now), 2) & ":" & Right("0" & Minute(Now), 2) & ":" & Right("0" & Second(Now), 2) & "] " & msg
  f.Close
End Sub

Dim word, doc, props
Set word = CreateObject("Word.Application")
word.Visible = False
word.DisplayAlerts = 0
Set doc = word.Documents.Open(docPath, False, False)
Set props = doc.CustomDocumentProperties
LogMsg "opened fields=" & doc.Fields.Count & " props=" & props.Count
If props.Count = 0 Then
  LogMsg "WARN: no ZOTERO_PREF properties, Zotero may block on Document Preferences dialog"
End If

On Error Resume Next
Err.Clear
word.Run "ZoteroRefresh"
LogMsg "Run ZoteroRefresh err=" & Err.Number & " " & Err.Description
Err.Clear
On Error GoTo 0

Dim k
For k = 1 To waitLoop
  WScript.Sleep 2000
  LogMsg "  t=" & (k * 2) & "s fields=" & doc.Fields.Count
Next

doc.Save
LogMsg "saved; fields=" & doc.Fields.Count

Dim fld, n, total
n = 0
total = doc.Fields.Count
For Each fld In doc.Fields
  n = n + 1
  If n <= 2 Or n > total - 1 Then
    LogMsg "FIELD " & n & " = " & Left(fld.Result.Text, 100)
  End If
Next
doc.Close 0
word.Quit
LogMsg "done"
