Unicode true
!include "MUI2.nsh"
!include "LogicLib.nsh"
!include "x64.nsh"
!include "WinVer.nsh"
!include "FileFunc.nsh"
!include "TextFunc.nsh"

!ifndef APP_ID
!define APP_ID "WorkNode"
!endif
!ifndef APP_NAME
!define APP_NAME "WorkNode"
!endif
!ifndef APP_EXE
!define APP_EXE "WorkNode.exe"
!endif

Name "${APP_NAME} ${VERSION}"
OutFile "${OUTPUT}"
InstallDir "$LOCALAPPDATA\Programs\${APP_ID}"
InstallDirRegKey HKCU "Software\${APP_ID}" "InstallDir"
DirText "请选择空目录，或原有的 ${APP_ID} 安装目录。用户配置会单独保存在个人应用数据目录。"
RequestExecutionLevel user
SetCompressor /SOLID lzma
ShowInstDetails show
ShowUninstDetails show
Icon "${STAGE}\app\assets\icon.ico"
!define MUI_ABORTWARNING
!define MUI_FINISHPAGE_RUN "$INSTDIR\${APP_EXE}"
!define MUI_FINISHPAGE_RUN_TEXT "启动 ${APP_ID}"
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
    MessageBox MB_ICONSTOP "${APP_ID} 需要 Windows x64。"
    Abort
  ${EndIf}
  ${IfNot} ${AtLeastWin10}
    MessageBox MB_ICONSTOP "${APP_ID} 需要 Windows 10 或更新版本。"
    Abort
  ${EndIf}
FunctionEnd

Function VerifyDestination
  ClearErrors
  IfFileExists "$INSTDIR\installer\product.txt" check_product
!ifndef MIRROR_ONLY
  IfFileExists "$INSTDIR\installer\release-id.txt" 0 scan_directory
  IfFileExists "$INSTDIR\WorkNode.exe" allowed
!endif
!ifndef MIRROR_ONLY
  scan_directory:
!endif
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
    Goto allowed
  check_product:
    FileOpen $0 "$INSTDIR\installer\product.txt" r
    FileRead $0 $1
    FileClose $0
    StrCmp $1 "${APP_ID}" allowed
    SetErrors
    Return
  allowed:
    ClearErrors
FunctionEnd

Function .onVerifyInstDir
  Call VerifyDestination
FunctionEnd

Section "${APP_ID} 主程序和运行环境（安装时联网下载）" Main
  SectionIn RO
  Call VerifyDestination
  ${If} ${Errors}
    MessageBox MB_ICONSTOP "请选择空目录，或原有的 ${APP_ID} 安装目录。"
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
  CreateDirectory "$SMPROGRAMS\${APP_ID}"
  CreateShortcut "$SMPROGRAMS\${APP_ID}\${APP_ID}.lnk" "$INSTDIR\${APP_EXE}"
  CreateShortcut "$SMPROGRAMS\${APP_ID}\卸载 ${APP_ID}.lnk" "$INSTDIR\Uninstall.exe"
  CreateShortcut "$DESKTOP\${APP_ID}.lnk" "$INSTDIR\${APP_EXE}"
  WriteRegStr HKCU "Software\${APP_ID}" "InstallDir" "$INSTDIR"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APP_ID}" "DisplayName" "${APP_NAME}"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APP_ID}" "DisplayVersion" "${VERSION}"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APP_ID}" "UninstallString" '$\"$INSTDIR\Uninstall.exe$\"'
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APP_ID}" "DisplayIcon" "$INSTDIR\${APP_EXE}"
SectionEnd

!ifndef MIRROR_ONLY
Section /o "本地知识库 / 向量检索（较大，可选）" Knowledge
  nsExec::ExecToLog /TIMEOUT=1800000 '"$SYSDIR\WindowsPowerShell\v1.0\powershell.exe" -NoLogo -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "$INSTDIR\installer\install-runtime.ps1" -InstallDirectory "$INSTDIR" -Profile knowledge'
  Pop $0
  ${If} $0 != 0
    MessageBox MB_ICONSTOP "知识库组件安装失败，主程序环境已安装。可稍后重新运行安装程序勾选此组件。日志：$INSTDIR\install-logs"
    SetErrorLevel 1
    Abort
  ${EndIf}
SectionEnd

!endif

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
  Delete "$INSTDIR\${APP_EXE}"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
  Delete "$DESKTOP\${APP_ID}.lnk"
  RMDir /r "$SMPROGRAMS\${APP_ID}"
  DeleteRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APP_ID}"
  DeleteRegKey HKCU "Software\${APP_ID}"
  ; User settings, projects and login information are outside the installation.
  Goto done
  invalid_root:
    MessageBox MB_ICONSTOP "安装目录校验失败，已停止卸载。"
    SetErrorLevel 1
  done:
SectionEnd
