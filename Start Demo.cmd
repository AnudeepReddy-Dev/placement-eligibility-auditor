@echo off
setlocal
cd /d "%~dp0"
where python.exe >nul 2>nul
if not errorlevel 1 (
    python.exe demo.py
    goto finish
)
set "WORKBENCH=%ProgramFiles%\MySQL\MySQL Workbench 8.0\swb\shell"
set "PYTHONHOME=%WORKBENCH%\lib\Python3.13"
if exist "%PYTHONHOME%\python.exe" (
    set "PATH=%WORKBENCH%\bin;%PYTHONHOME%\DLLs;%PATH%"
    "%PYTHONHOME%\python.exe" demo.py
    goto finish
)
echo Python was not found. See README.md for setup.
:finish
pause

