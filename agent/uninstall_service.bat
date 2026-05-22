@echo off
rem Uninstalls the Lab Exam Monitor Windows services.
sc stop LabMonitorAgent
sc stop LabMonitorWatchdog
sc delete LabMonitorAgent
sc delete LabMonitorWatchdog
echo Services removed.
pause
