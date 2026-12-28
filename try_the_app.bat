@echo off
rem Opens the whole app on simulated lamps, with the sound that this computer plays. See tools\try_app.py.
cd /d "%~dp0"
set "PYTHON=python"
if exist ".venv\Scripts\python.exe" set "PYTHON=.venv\Scripts\python.exe"
rem A copy of the project in .claude\worktrees uses the Python of the main folder.
if exist "..\..\..\.venv\Scripts\python.exe" set "PYTHON=..\..\..\.venv\Scripts\python.exe"
"%PYTHON%" tools\try_app.py %*
pause
