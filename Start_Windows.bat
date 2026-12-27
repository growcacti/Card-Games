@echo off
cd /d "%~dp0"
if exist .venv\Scripts\python.exe (
    .venv\Scripts\python.exe start_game.py %*
) else (
    py start_game.py %*
)
if errorlevel 1 (
    echo See the error window or last_error.txt, and README.md for setup.
    pause
)
