@echo off
echo Starting LiteGuard - Virus File Scanner...
python main.py
if %errorlevel% neq 0 (
    echo.
    echo Application exited with an error.
    pause
)
