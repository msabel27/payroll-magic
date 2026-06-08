@echo off
REM Launch Payroll Magic directly with Python (no build step).
REM Requires Python from https://python.org. Handy for testing,
REM or if you'd rather not build the .exe at all.
cd /d "%~dp0"
set "PY="
where py >nul 2>nul && set "PY=py"
if not defined PY ( where python >nul 2>nul && set "PY=python" )
if not defined PY (
  echo Python not found. Install it from https://python.org then try again.
  pause
  exit /b 1
)
%PY% payroll_magic.py
