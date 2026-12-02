@echo off
chcp 65001 >nul
cd /d "%~dp0"
python tools\launch_demo.py --sdk
pause
