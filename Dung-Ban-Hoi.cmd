@echo off
cd /d "%~dp0"
powershell.exe -NoLogo -NoProfile -File "%~dp0bin\site.ps1" -Action stop
if errorlevel 1 pause
