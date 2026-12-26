@echo off
cd /d "%~dp0"
if exist .venv\Scripts\python.exe (
    .venv\Scripts\python.exe card_games.py
) else (
    py card_games.py
)
if errorlevel 1 (
    echo See README.md for Python and Pygame setup.
    pause
)
