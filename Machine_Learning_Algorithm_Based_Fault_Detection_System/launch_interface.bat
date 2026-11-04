@echo off
setlocal
"%~dp0.venv\Scripts\streamlit.exe" run "%~dp0app.py" --server.address 127.0.0.1 --server.headless=true --browser.gatherUsageStats=false
