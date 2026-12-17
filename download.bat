@echo off
chcp 65001 >nul
cd /d "%~dp0"
py download_audio.py %*
pause
