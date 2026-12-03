@echo off
chcp 65001 >nul
cd /d "%~dp0"
python editor_server.py --open
pause
