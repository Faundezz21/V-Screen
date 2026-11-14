Set WshShell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
strPath = fso.GetParentFolderName(WScript.ScriptFullName)

WshShell.CurrentDirectory = strPath

pyPath = "D:\Programacion\laragon\bin\python\python-3.13\pythonw.exe"
If Not fso.FileExists(pyPath) Then
    pyPath = "pythonw.exe"
End If

cmdSidebar = """" & pyPath & """ """ & strPath & "\vortex_sidebar.py"""
WshShell.Run cmdSidebar, 0, False
