@echo off
cd /d "%~dp0"
python --version >nul 2>nul
if errorlevel 1 goto usepy
python serve.py --open
goto end
:usepy
py -3 serve.py --open
:end
if errorlevel 1 pause
