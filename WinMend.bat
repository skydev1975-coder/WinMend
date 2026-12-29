@echo off
rem WinMend launcher - double-click this file to start WinMend.
rem Finds Python, installs the free add-ons once, then starts WinMend as administrator.
title WinMend
cd /d "%~dp0"

set "PY="
python -c "import sys" >nul 2>nul && set "PY=python"
if not defined PY py -3 -c "import sys" >nul 2>nul && set "PY=py -3"
if not defined PY (
  echo.
  echo  WinMend needs Python 3, which is free.
  echo  Opening the download page. Install it, tick "Add python.exe to PATH",
  echo  then double-click WinMend.bat again.
  echo.
  start https://www.python.org/downloads/windows/
  pause
  exit /b
)

if not exist "%LOCALAPPDATA%\WinMend\addons.ok" (
  echo.
  echo  First start: installing the free add-ons for the tray icon and Write watch...
  %PY% -m pip install --quiet --disable-pip-version-check --user -r "%~dp0requirements.txt"
  if not errorlevel 1 (
    mkdir "%LOCALAPPDATA%\WinMend" 2>nul
    echo ok> "%LOCALAPPDATA%\WinMend\addons.ok"
  )
)

rem Start without a black window if pythonw is there
set "PYW="
for /f "delims=" %%p in ('%PY% -c "import sys;print(sys.executable)"') do set "PYW=%%~dpppythonw.exe"
if exist "%PYW%" (
  start "" "%PYW%" "%~dp0WinMend.py" %*
) else (
  start "" %PY% "%~dp0WinMend.py" %*
)
