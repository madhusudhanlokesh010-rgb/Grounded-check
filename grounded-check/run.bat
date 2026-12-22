@echo off
setlocal
cd /d "%~dp0"
chcp 65001 >nul
set PYTHONIOENCODING=utf-8

set "PY="
where py >nul 2>nul && set "PY=py"
if not defined PY where python >nul 2>nul && set "PY=python"
if not defined PY (
  echo Python 3 was not found on this computer.
  echo Install it from https://www.python.org/downloads/
  echo and tick "Add python.exe to PATH" in the installer.
  echo Then double-click run.bat again.
  echo.
  pause
  exit /b 1
)

echo ==================================================
echo   Grounded or not: example cases
echo ==================================================
echo.
%PY% checker.py
echo.
echo ==================================================
echo   Tests
echo ==================================================
echo.
%PY% -m unittest -v
echo.
echo Done. Press any key to close this window.
pause >nul
