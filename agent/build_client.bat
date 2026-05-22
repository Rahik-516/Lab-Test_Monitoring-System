@echo off
rem Build script for the student client launcher using PyInstaller.
pip install pyinstaller
pyinstaller --onefile --noconsole --name student_client student_app.py
echo Build complete. Executable is in dist\student_client.exe
pause
