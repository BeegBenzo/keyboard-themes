@echo off
cd /d "%~dp0"
py -3 -c "" >nul 2>&1 && (py -3 run.py & goto done)
python -c "" >nul 2>&1 && (python run.py & goto done)
echo.
echo You need Python first. It is free.
echo The Microsoft Store is opening: press Get on Python, then run start.bat again.
start "" "ms-windows-store://search/?query=Python 3"
:done
pause
