@echo off
setlocal enabledelayedexpansion
title Build Payroll Magic
REM ============================================================
REM  ONE-CLICK BUILD for Payroll Magic
REM
REM  Double-click this file. It will:
REM    1. Use Python if you already have it, OR install it
REM       quietly for you (no python.org visit, no clicking).
REM    2. Build a standalone "dist\Payroll Magic.exe".
REM
REM  After it finishes, just double-click the .exe every week.
REM  Needs an internet connection the first time only.
REM ============================================================

cd /d "%~dp0"
echo(
echo  ==========================================================
echo   Building Payroll Magic - this is a one-time setup.
echo  ==========================================================
echo(

REM ---- 1. Find an existing Python ---------------------------
set "PYEXE="
where py >nul 2>nul && set "PYEXE=py"
if not defined PYEXE ( where python >nul 2>nul && (python --version >nul 2>nul && set "PYEXE=python") )

REM ---- 2. If none, install Python -------------------------
set "PYDIR=%LOCALAPPDATA%\Programs\PayrollMagicPython"
if not defined PYEXE (
  echo  No Python found. Installing it for you. This is one-time.
  echo(

  REM --- 2a. Try winget first (handles PATH + elevation cleanly) ---
  where winget >nul 2>nul
  if not errorlevel 1 (
    echo  Installing Python via winget ^(about 1-2 minutes^)...
    winget install -e --id Python.Python.3.12 --scope user --silent --accept-package-agreements --accept-source-agreements
    call :findpy
  )

  REM --- 2b. Fall back to the official installer ---
  if not defined PYEXE (
    set "PYVER=3.12.7"
    set "PYURL=https://www.python.org/ftp/python/!PYVER!/python-!PYVER!-amd64.exe"
    set "PYINST=%TEMP%\python-payrollmagic.exe"
    set "PYLOG=%TEMP%\python-payrollmagic-install.log"

    echo  Downloading Python !PYVER! ...
    powershell -NoProfile -Command "try { Invoke-WebRequest -Uri '!PYURL!' -OutFile '!PYINST!' -UseBasicParsing } catch { exit 1 }"
    if errorlevel 1 (
      echo(
      echo  ERROR: Could not download Python ^(no internet?^).
      echo  Connect to the internet and run this again.
      echo(
      pause & exit /b 1
    )

    REM Include_launcher=0 avoids the elevation prompt that aborts quiet installs.
    echo  Installing Python quietly ^(please wait, ~1-2 min^)...
    start /wait "" "!PYINST!" /quiet InstallAllUsers=0 PrependPath=1 Include_launcher=0 Include_tcltk=1 Include_pip=1 Include_test=0 TargetDir="!PYDIR!" /log "!PYLOG!"
    set "RC=!errorlevel!"
    echo  Installer finished ^(code !RC!^).

    call :findpy
    if not defined PYEXE ( timeout /t 6 /nobreak >nul & call :findpy )
    if not defined PYEXE ( timeout /t 10 /nobreak >nul & call :findpy )
  )

  if not defined PYEXE (
    echo(
    echo  ==========================================================
    echo   Python could not be installed automatically on this PC.
    echo   Installer result code: !RC!
    echo   A detailed log was saved here:
    echo      !PYLOG!
    echo(
    echo   Easiest fix: install Python once from
    echo      https://python.org/downloads
    echo   ^(tick "Add python.exe to PATH"^), then run this file again.
    echo  ==========================================================
    echo(
    pause & exit /b 1
  )
)

echo  Using Python: %PYEXE%
%PYEXE% --version >nul 2>nul || (
  echo(
  echo  Found Python but it would not run. Try installing from
  echo  https://python.org/downloads then run this file again.
  echo(
  pause & exit /b 1
)
echo(

REM ---- 3. Install PyInstaller -------------------------------
echo  [1/2] Preparing the builder ^(PyInstaller^)...
%PYEXE% -m pip install --upgrade pip >nul 2>nul
%PYEXE% -m pip install --upgrade pyinstaller || goto :err

REM ---- 4. Build the exe ------------------------------------
echo  [2/2] Building "Payroll Magic.exe" ...
%PYEXE% -m PyInstaller --onefile --windowed --name "Payroll Magic" payroll_magic.py || goto :err

echo(
echo  ==========================================================
echo   DONE!  Your app is here:
echo      %CD%\dist\Payroll Magic.exe
echo(
echo   Double-click that file to run Payroll Magic.
echo   ^(You can make a shortcut to it on your Desktop.^)
echo  ==========================================================
echo(
pause
exit /b 0

:err
echo(
echo  Build failed. Make sure you have internet and try again.
echo(
pause
exit /b 1

REM ---- helper: locate a Python interpreter, set PYEXE -------
:findpy
set "PYEXE="
if exist "!PYDIR!\python.exe" set PYEXE="!PYDIR!\python.exe"
if defined PYEXE goto :eof
for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python3*") do if exist "%%D\python.exe" set PYEXE="%%D\python.exe"
if defined PYEXE goto :eof
for /d %%D in ("%ProgramFiles%\Python3*") do if exist "%%D\python.exe" set PYEXE="%%D\python.exe"
if defined PYEXE goto :eof
if exist "%LOCALAPPDATA%\Programs\Python\Launcher\py.exe" set PYEXE="%LOCALAPPDATA%\Programs\Python\Launcher\py.exe"
if defined PYEXE goto :eof
where py >nul 2>nul && set "PYEXE=py"
if defined PYEXE goto :eof
where python >nul 2>nul && (python --version >nul 2>nul && set "PYEXE=python")
goto :eof
