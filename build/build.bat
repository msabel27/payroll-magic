@echo off
setlocal
REM ============================================================
REM  Payroll Magic - one-time Windows build
REM
REM  Produces a standalone "dist\Payroll Magic.exe" (no Python
REM  needed afterward). Run this once; then just double-click
REM  the .exe every week.
REM
REM  Requires Python installed from https://python.org
REM  (tick "Add python.exe to PATH" in the installer).
REM ============================================================

REM Move to the project root (folder above this build\ folder)
cd /d "%~dp0\.."

REM Find a Python launcher: prefer "py", fall back to "python"
set "PY="
where py >nul 2>nul && set "PY=py"
if not defined PY ( where python >nul 2>nul && set "PY=python" )

if not defined PY (
  echo.
  echo  ERROR: Python was not found.
  echo  Install it from https://python.org  ^(check "Add python.exe to PATH"^),
  echo  then run this file again.
  echo.
  pause
  exit /b 1
)

echo Using Python launcher: %PY%
echo.
echo [1/2] Installing PyInstaller (one time)...
%PY% -m pip install --upgrade pyinstaller || goto :err

echo.
echo [2/2] Building "Payroll Magic.exe" ...
%PY% -m PyInstaller --onefile --windowed --name "Payroll Magic" payroll_magic.py || goto :err

echo.
echo ============================================================
echo  Done!  Your app is here:
echo     %CD%\dist\Payroll Magic.exe
echo  Double-click it to run Payroll Magic.
echo ============================================================
pause
exit /b 0

:err
echo.
echo  Build failed. Make sure Python installed correctly and try again.
pause
exit /b 1
