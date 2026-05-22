Name "Lab Exam Monitor Client"
OutFile "LabExamMonitorClientSetup.exe"
InstallDir "$PROGRAMFILES\LabExamMonitor\Client"
RequestExecutionLevel admin

!define RUN_KEY "Software\Microsoft\Windows\CurrentVersion\Run"
!define RUN_VALUE "LabExamMonitorClient"

Page directory
Page instfiles
UninstPage instfiles

Section "Install"
  SetOutPath "$INSTDIR"
  File "dist\student_client.exe"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  CreateShortcut "$DESKTOP\Lab Exam Monitor Client.lnk" "$INSTDIR\student_client.exe"
  WriteRegStr HKLM "${RUN_KEY}" "${RUN_VALUE}" "$\"$INSTDIR\student_client.exe$\""
  Exec '"$INSTDIR\student_client.exe"'
SectionEnd

Section "Uninstall"
  Delete "$DESKTOP\Lab Exam Monitor Client.lnk"
  DeleteRegValue HKLM "${RUN_KEY}" "${RUN_VALUE}"
  Delete "$INSTDIR\student_client.exe"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
SectionEnd
