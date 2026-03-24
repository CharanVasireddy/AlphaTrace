@echo off
setlocal
cd /d "%~dp0"

echo Starting Alpha-Beta Tutor backend...
python -m agent.web_app --reload %*

echo.
echo Frontend:
echo   cd app ^&^& npm install ^&^& npm run dev

endlocal
