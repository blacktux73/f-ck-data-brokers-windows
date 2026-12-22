@echo off
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1" %* >"%TEMP%\fdb_setup.log" 2>&1
