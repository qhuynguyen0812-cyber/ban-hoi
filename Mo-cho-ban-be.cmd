@echo off
cd /d "%~dp0"
powershell.exe -NoLogo -NoProfile -File "%~dp0bin\friends.ps1" -Action start -Open
if errorlevel 1 pause
