Option Explicit
Dim shell, files, root, command, result, message
Set shell = CreateObject("WScript.Shell")
Set files = CreateObject("Scripting.FileSystemObject")
root = files.GetParentFolderName(WScript.ScriptFullName)
command = "cmd.exe /c """ & root & "\Start-PAT-Quiet.bat"""
result = shell.Run(command, 0, True)
If result <> 0 Then
  If result = 11 Then
    message = "Windows Python 3.11 or newer was not found. Install Python with Add Python to PATH enabled."
  ElseIf result = 12 Then
    message = "PAT application files are missing. Extract the complete Windows ZIP into C:\PAT again."
  ElseIf result = 13 Then
    message = "First-time administrator setup is required. Run Start-PAT.bat once, then use Open-PAT.vbs next time."
  Else
    message = "PAT Intelligence could not start. Run Start-PAT.bat to see the detailed error."
  End If
  MsgBox message, 16, "PAT Intelligence"
End If
