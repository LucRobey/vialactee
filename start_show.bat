@echo off
rem Starts Light Guard and the app, and starts Light Guard again if it stops by itself.
rem Options are for the app: start_show.bat --song "Palladium.mp3" --loop
cd /d "%~dp0"
:again
python -m light_guard --app %*
if %errorlevel% equ 0 goto end
if %errorlevel% equ 2 goto person
echo Light Guard stopped by itself. It starts again.
ping -n 2 127.0.0.1 >nul
goto again
:person
echo Light Guard cannot start before this is repaired.
pause
:end
