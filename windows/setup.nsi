Unicode true
ManifestSupportedOS all
!include "x64.nsh"
!include "WinVer.nsh"
!include "MUI2.nsh"
Name "Classic Writer 2.0"
OutFile "${OUT}"
InstallDir "$LOCALAPPDATA\Programs\Classic Writer 2.0"
RequestExecutionLevel user
SetCompressor /SOLID lzma
SetCompressorDictSize 16
VIProductVersion "2.0.0.0"
VIAddVersionKey "ProductName" "Classic Writer"
VIAddVersionKey "FileDescription" "Classic Writer 2.0 Setup"
VIAddVersionKey "FileVersion" "2.0.0"
VIAddVersionKey "LegalCopyright" "Classic Writer contributors"
!define REG "Software\Microsoft\Windows\CurrentVersion\Uninstall\ClassicWriter20"
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"
Function .onInit
 !ifndef X86
 ${IfNot} ${RunningX64}
 MessageBox MB_OK "An x64 Windows installation is required."
 Abort
 ${EndIf}
 !endif
 !ifdef MODERN
 ${IfNot} ${AtLeastWin10}
 MessageBox MB_OK "For Windows 7 SP1, 8 and 8.1 use the legacy x64 installer."
 Abort
 ${EndIf}
 !else
 ${IfNot} ${AtLeastWin7}
 MessageBox MB_OK "Windows 7 SP1 or later is required."
 Abort
 ${EndIf}
 !endif
 StrCpy $INSTDIR "$LOCALAPPDATA\Programs\Classic Writer 2.0"
 !ifdef X86
 IfFileExists "$INSTDIR\ClassicWriter.exe" 0 okarch
 IfFileExists "$INSTDIR\x86.flag" okarch
 !else
 IfFileExists "$INSTDIR\x86.flag" 0 okarch
 !endif
 MessageBox MB_OK "Uninstall the other architecture of Classic Writer 2.0 before switching."
 Abort
 okarch:
FunctionEnd
Section
 SetOutPath "$INSTDIR"
 File /r "${PAYLOAD}/*"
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
