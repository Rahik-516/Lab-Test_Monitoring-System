@echo off
rem Build script for agent.exe and watchdog.exe using PyInstaller.
pip install pyinstaller
pyinstaller --onefile --noconsole --name agent agent.py
pyinstaller --onefile --noconsole --name watchdog watchdog.py
echo Build complete. Executables are in dist/
pause
