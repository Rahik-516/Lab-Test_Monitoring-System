@echo off
rem Installs the Lab Exam Monitor Windows services.
echo Installing Lab Exam Monitor services...
sc create LabMonitorAgent binPath= "%~dp0agent.exe" start= auto DisplayName= "Lab Exam Monitor Agent"
sc create LabMonitorWatchdog binPath= "%~dp0watchdog.exe" start= auto DisplayName= "Lab Exam Monitor Watchdog"
sc description LabMonitorAgent "Monitors student activity during lab exams."
sc description LabMonitorWatchdog "Ensures Lab Exam Monitor Agent stays running."
sc start LabMonitorWatchdog
sc start LabMonitorAgent
echo Done. Both services installed and started.
pause
