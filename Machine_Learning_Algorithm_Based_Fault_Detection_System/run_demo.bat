@echo off
setlocal
"%~dp0.venv\Scripts\python.exe" "%~dp0scripts\objective_3.py" quick --event-id client_demo_normal
if errorlevel 1 exit /b %errorlevel%
"%~dp0.venv\Scripts\python.exe" "%~dp0scripts\objective_3.py" quick --fault LG --phases 1 --bus process --resistance 0.1 --load-scale 1.0 --source-pu 1.0 --event-id client_demo_lg
if errorlevel 1 exit /b %errorlevel%
echo Quick demonstration complete. See results\objective_iii for measurements, metadata and figures.
