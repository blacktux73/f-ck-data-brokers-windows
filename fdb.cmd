@echo off
rem Double-click launcher for fdb_standalone.py (keep both files together).
where py >nul 2>nul && (py -3 "%~dp0fdb_standalone.py" %* ) || (python "%~dp0fdb_standalone.py" %* )
if "%~1"=="" pause
