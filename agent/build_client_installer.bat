@echo off
rem Build NSIS installer for the student client. Requires makensis on PATH.
if not exist "dist\student_client.exe" (
  echo student_client.exe not found. Run build_client.bat first.
  pause
  exit /b 1
)
makensis client_installer.nsi
if %errorlevel% neq 0 (
  echo Failed to build installer. Ensure NSIS is installed and makensis is on PATH.
  pause
  exit /b %errorlevel%
)
echo Installer created: LabExamMonitorClientSetup.exe
pause
