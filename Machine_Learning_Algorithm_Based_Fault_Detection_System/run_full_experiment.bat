@echo off
setlocal
"%~dp0.venv\Scripts\python.exe" "%~dp0scripts\objective_1.py"
if errorlevel 1 exit /b %errorlevel%
"%~dp0.venv\Scripts\python.exe" "%~dp0scripts\objective_2.py"
if errorlevel 1 exit /b %errorlevel%
"%~dp0.venv\Scripts\python.exe" "%~dp0scripts\objective_3.py" batch
if errorlevel 1 exit /b %errorlevel%
"%~dp0.venv\Scripts\python.exe" "%~dp0scripts\objective_4.py"
if errorlevel 1 exit /b %errorlevel%
"%~dp0.venv\Scripts\python.exe" -m pytest -q
