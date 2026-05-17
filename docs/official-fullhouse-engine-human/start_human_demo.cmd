@echo off
cd /d "%~dp0"
"..\official-fullhouse-engine\.venv310\Scripts\python.exe" human_demo.py >> human-demo-server.log 2>&1
