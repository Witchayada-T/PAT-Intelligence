Option Explicit
Dim shell, result
Set shell = CreateObject("WScript.Shell")
result = shell.Run("taskkill /F /IM pat-intelligence.exe", 0, True)
If result = 0 Then
  MsgBox "PAT Intelligence has stopped.", 64, "PAT Intelligence"
Else
  MsgBox "PAT Intelligence was not running.", 48, "PAT Intelligence"
End If
