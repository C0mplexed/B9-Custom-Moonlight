@echo off
cd /d "%~dp0"
wsl.exe -- bash ./build.sh
if errorlevel 1 echo Build failed. Check output\build.log or WSL installation.
pause
