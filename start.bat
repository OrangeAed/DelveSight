@echo off
cd /d "%~dp0"

if exist .venv\Scripts\python.exe goto install
echo Creating a virtual environment, first run only...
py -3 -m venv .venv 2>nul || python -m venv .venv
if exist .venv\Scripts\python.exe goto install
echo Could not find Python. Install Python 3.11 or newer from python.org, then run this again.
pause
exit /b 1

:install
.venv\Scripts\python -m pip install --quiet --disable-pip-version-check -r requirements.txt
if errorlevel 1 goto failed
.venv\Scripts\python -m battlefield %*
pause
exit /b 0

:failed
echo Could not install the packages. The first run needs an internet connection.
pause
exit /b 1
