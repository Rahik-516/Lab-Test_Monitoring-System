Name "Lab Exam Monitor Client"
OutFile "LabExamMonitorClientSetup.exe"
InstallDir "$PROGRAMFILES\LabExamMonitor\Client"
RequestExecutionLevel admin

; Startup registration is owned solely by the client itself, which writes a
; per-user HKCU Run entry ("LabExamMonitorStudentClient") on each launch. The
; installer therefore does NOT create its own Run key, to avoid a duplicate
; startup entry that would launch the client twice per login. The value name
; below is kept only so the uninstaller can clean up the client-created key.
!define RUN_KEY "Software\Microsoft\Windows\CurrentVersion\Run"
!define RUN_VALUE "LabExamMonitorStudentClient"

Page directory
Page instfiles
UninstPage instfiles

Section "Install"
  SetOutPath "$INSTDIR"
  File "dist\student_client.exe"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  CreateShortcut "$DESKTOP\Lab Exam Monitor Client.lnk" "$INSTDIR\student_client.exe"
  ; Launch once; the client self-registers for startup in HKCU on first run.
  Exec '"$INSTDIR\student_client.exe"'
SectionEnd

Section "Uninstall"
  Delete "$DESKTOP\Lab Exam Monitor Client.lnk"
  ; Remove the startup entry the client created for the current user.
  DeleteRegValue HKCU "${RUN_KEY}" "${RUN_VALUE}"
  Delete "$INSTDIR\student_client.exe"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
SectionEnd
