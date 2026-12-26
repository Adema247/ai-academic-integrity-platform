@echo off
chcp 65001 >nul
title Academic Integrity Platform
cd /d "%~dp0"

set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY ( where python >nul 2>nul && set "PY=python" )
if not defined PY goto nopython

if not exist ".venv\Scripts\python.exe" (
  echo [1/3] Creating Python environment...
  %PY% -m venv .venv || goto nopython
)
if not exist ".venv\installed-v1.flag" (
  echo [2/3] Installing libraries, first start only, 2-5 minutes...
  ".venv\Scripts\python.exe" -m pip install --upgrade pip >nul
  ".venv\Scripts\python.exe" -m pip install -r backend\requirements-local.txt || goto piperror
  echo ok> ".venv\installed-v1.flag"
)
echo [3/3] Starting http://localhost:8000 ...
".venv\Scripts\python.exe" run_local.py
pause
exit /b 0

:nopython
echo.
echo Python 3.12 or newer is not installed.
echo Install it from https://www.python.org/downloads/ and tick "Add python.exe to PATH",
echo then run start.bat again.
echo Python ne ustanovlen. Ustanovite ego s python.org, otmette "Add python.exe to PATH" i zapustite start.bat snova.
pause
exit /b 1

:piperror
echo.
echo Could not install the libraries. Check the internet connection and that Python is 3.12 or newer, then run start.bat again.
pause
exit /b 1
