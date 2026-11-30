@echo off
REM Windows installer. Needs Python 3.10-3.12 (python.org) and FFmpeg (winget install Gyan.FFmpeg)
cd /d "%~dp0"
where ffmpeg >nul 2>nul || (echo Please install FFmpeg first:  winget install Gyan.FFmpeg & pause & exit /b 1)
python -m venv .venv
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m atelier check
echo.
echo Installed. Start the studio with start.bat
pause
