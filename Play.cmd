@echo off
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File "%~dp0tools\Start-LocalGame.ps1" %*
if errorlevel 1 pause
