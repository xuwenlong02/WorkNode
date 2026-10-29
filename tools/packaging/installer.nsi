Unicode true
!include "MUI2.nsh"
!include "LogicLib.nsh"
!include "x64.nsh"
!include "WinVer.nsh"
!include "FileFunc.nsh"
!include "TextFunc.nsh"

Name "WorkNode ${VERSION}"
OutFile "${OUTPUT}"
InstallDir "$LOCALAPPDATA\Programs\WorkNode"
InstallDirRegKey HKCU "Software\WorkNode" "InstallDir"
DirText "请选择空目录，或原有的 WorkNode 安装目录。用户配置会单独保存在个人应用数据目录。"
RequestExecutionLevel user
SetCompressor /SOLID lzma
ShowInstDetails show
ShowUninstDetails show
Icon "${STAGE}\app\assets\icon.ico"
!define MUI_ABORTWARNING
!define MUI_FINISHPAGE_RUN "$INSTDIR\WorkNode.exe"
!define MUI_FINISHPAGE_RUN_TEXT "启动 WorkNode"
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_LICENSE "${STAGE}\app\LICENSE"
!insertmacro MUI_PAGE_COMPONENTS
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "SimpChinese"
!insertmacro MUI_LANGUAGE "English"

Function .onInit
  ${IfNot} ${RunningX64}
    MessageBox MB_ICONSTOP "WorkNode 需要 Windows x64。"
    Abort
  ${EndIf}
  ${IfNot} ${AtLeastWin10}
    MessageBox MB_ICONSTOP "WorkNode 需要 Windows 10 或更新版本。"
    Abort
  ${EndIf}
FunctionEnd

Function VerifyDestination
  ClearErrors
  IfFileExists "$INSTDIR\installer\release-id.txt" allowed
  FindFirst $0 $1 "$INSTDIR\*"
  next_entry:
    StrCmp $1 "" empty
    StrCmp $1 "." skip_entry
    StrCmp $1 ".." skip_entry
    FindClose $0
    SetErrors
    Return
  skip_entry:
    FindNext $0 $1
    Goto next_entry
  empty:
    FindClose $0
  allowed:
    ClearErrors
FunctionEnd

Function .onVerifyInstDir
  Call VerifyDestination
FunctionEnd

Section "WorkNode 主程序和运行环境（安装时联网下载）" Main
  SectionIn RO
  Call VerifyDestination
  ${If} ${Errors}
    MessageBox MB_ICONSTOP "请选择空目录，或原有的 WorkNode 安装目录。"
    Abort
  ${EndIf}
  SetOutPath "$INSTDIR"
  File /r "${STAGE}\*"
  FileOpen $0 "$INSTDIR\installer\install-root.txt" w
  FileWrite $0 "$INSTDIR$\r$\n"
  FileClose $0
  DetailPrint "正在下载 Python 和依赖，首次安装可能需要数分钟。"
  nsExec::ExecToLog /TIMEOUT=1200000 '"$SYSDIR\WindowsPowerShell\v1.0\powershell.exe" -NoLogo -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "$INSTDIR\installer\install-runtime.ps1" -InstallDirectory "$INSTDIR"'
  Pop $0
  ${If} $0 != 0
    MessageBox MB_ICONSTOP "依赖安装未完成。请检查网络后重新运行安装程序。日志：$INSTDIR\install-logs"
    SetErrorLevel 1
    Abort
  ${EndIf}
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  CreateDirectory "$SMPROGRAMS\WorkNode"
  CreateShortcut "$SMPROGRAMS\WorkNode\WorkNode.lnk" "$INSTDIR\WorkNode.exe"
  CreateShortcut "$SMPROGRAMS\WorkNode\卸载 WorkNode.lnk" "$INSTDIR\Uninstall.exe"
  CreateShortcut "$DESKTOP\WorkNode.lnk" "$INSTDIR\WorkNode.exe"
  WriteRegStr HKCU "Software\WorkNode" "InstallDir" "$INSTDIR"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\WorkNode" "DisplayName" "WorkNode"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\WorkNode" "DisplayVersion" "${VERSION}"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\WorkNode" "UninstallString" '$\"$INSTDIR\Uninstall.exe$\"'
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\WorkNode" "DisplayIcon" "$INSTDIR\WorkNode.exe"
SectionEnd

Section /o "本地知识库 / 向量检索（较大，可选）" Knowledge
  nsExec::ExecToLog /TIMEOUT=1800000 '"$SYSDIR\WindowsPowerShell\v1.0\powershell.exe" -NoLogo -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "$INSTDIR\installer\install-runtime.ps1" -InstallDirectory "$INSTDIR" -Profile knowledge'
  Pop $0
  ${If} $0 != 0
    MessageBox MB_ICONSTOP "知识库组件安装失败，主程序环境已安装。可稍后重新运行安装程序勾选此组件。日志：$INSTDIR\install-logs"
    SetErrorLevel 1
    Abort
  ${EndIf}
SectionEnd

Section "Uninstall"
  ; Only our marked installation root owns these runtime/resource directories.
  FileOpen $0 "$INSTDIR\installer\install-root.txt" r
  IfErrors invalid_root
  FileRead $0 $1
  FileClose $0
  ${TrimNewLines} $1 $1
  StrCmp $1 "$INSTDIR" 0 invalid_root
  RMDir /r "$INSTDIR\app"
  RMDir /r "$INSTDIR\runtime"
  RMDir /r "$INSTDIR\python"
  RMDir /r "$INSTDIR\runtime-tools"
  RMDir /r "$INSTDIR\runtime-downloads"
  RMDir /r "$INSTDIR\install-logs"
  RMDir /r "$INSTDIR\installer"
  Delete "$INSTDIR\WorkNode.exe"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
  Delete "$DESKTOP\WorkNode.lnk"
  RMDir /r "$SMPROGRAMS\WorkNode"
  DeleteRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\WorkNode"
  DeleteRegKey HKCU "Software\WorkNode"
  ; User settings, projects and login information are outside the installation.
  Goto done
  invalid_root:
    MessageBox MB_ICONSTOP "安装目录校验失败，已停止卸载。"
    SetErrorLevel 1
  done:
SectionEnd
