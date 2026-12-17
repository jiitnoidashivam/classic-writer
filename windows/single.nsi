Unicode true
ManifestSupportedOS all
!include "x64.nsh"
!include "WinVer.nsh"
!include "MUI2.nsh"
Name "Classic Writer 2.0"
OutFile "${OUT}"
InstallDir "$LOCALAPPDATA\Programs\Classic Writer 2.0"
RequestExecutionLevel user
SetCompressor zlib
Var target
VIProductVersion "2.0.0.0"
VIAddVersionKey "ProductName" "Classic Writer"
VIAddVersionKey "FileDescription" "Classic Writer 2.0 Setup"
VIAddVersionKey "FileVersion" "2.0.0"
VIAddVersionKey "LegalCopyright" "Classic Writer contributors"
!define REG "Software\Microsoft\Windows\CurrentVersion\Uninstall\ClassicWriter20"

!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_RUN "$INSTDIR\ClassicWriter.exe"
!define MUI_FINISHPAGE_RUN_TEXT "Open Classic Writer"
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"
Function .onInit
 ${IfNot} ${AtLeastWin7}
    MessageBox MB_OK "Windows 7 SP1 or later is required."
    Abort
 ${EndIf}
 ${If} ${IsWin7}
 ${AndIfNot} ${AtLeastServicePack} 1
    MessageBox MB_OK "Windows 7 requires Service Pack 1."
    Abort
 ${EndIf}
 StrCpy $target "x86"
 ${If} ${RunningX64}
    StrCpy $target "38"
    ${If} ${AtLeastWin10}
       StrCpy $target "312"
    ${EndIf}
 ${EndIf}
 StrCpy $INSTDIR "$LOCALAPPDATA\Programs\Classic Writer 2.0"
FunctionEnd
Section
 SetOutPath "$INSTDIR"
 IfFileExists "$INSTDIR\ClassicWriter.exe" 0 ready
 retry:
 ClearErrors
 Delete "$INSTDIR\ClassicWriter.exe"
 IfErrors 0 ready
 MessageBox MB_RETRYCANCEL "Close Classic Writer before installing." /SD IDCANCEL IDRETRY retry
 Abort
 ready:
 Delete "$INSTDIR\x86.flag"
 !include "${INSTALL}"
 SetOutPath "$INSTDIR"
 WriteUninstaller "$INSTDIR\Uninstall.exe"
 CreateDirectory "$SMPROGRAMS\Classic Writer 2.0"
 CreateShortcut "$SMPROGRAMS\Classic Writer 2.0\Classic Writer 2.0.lnk" "$INSTDIR\ClassicWriter.exe"
 CreateShortcut "$SMPROGRAMS\Classic Writer 2.0\Classic Writer Diagnostics.lnk" "$INSTDIR\ClassicWriter.exe" "--self-test"
 CreateShortcut "$DESKTOP\Classic Writer 2.0.lnk" "$INSTDIR\ClassicWriter.exe"
 WriteRegStr HKCU "${REG}" "DisplayName" "Classic Writer 2.0"
 WriteRegStr HKCU "${REG}" "DisplayVersion" "2.0.0"
 WriteRegStr HKCU "${REG}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
 WriteRegStr HKCU "Software\Classes\Applications\ClassicWriter.exe\shell\open\command" "" '"$INSTDIR\ClassicWriter.exe" "%1"'
SectionEnd
Section "Uninstall"
 !include "${REMOVE}"
 Delete "$SMPROGRAMS\Classic Writer 2.0\Classic Writer 2.0.lnk"
 Delete "$SMPROGRAMS\Classic Writer 2.0\Classic Writer Diagnostics.lnk"
 RMDir "$SMPROGRAMS\Classic Writer 2.0"
 Delete "$DESKTOP\Classic Writer 2.0.lnk"
 Delete "$INSTDIR\Uninstall.exe"
 RMDir "$INSTDIR"
 DeleteRegKey HKCU "${REG}"
 DeleteRegKey HKCU "Software\Classes\Applications\ClassicWriter.exe\shell\open\command"
SectionEnd
