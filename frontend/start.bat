@echo off
REM SecuraEmbed – Frontend Startup Script (Windows)
REM Run from: mini_project\frontend\

echo ============================================
echo  SecuraEmbed Frontend Starting...
echo ============================================

REM Install if node_modules missing
if not exist "node_modules" (
    echo Installing npm packages (first run takes ~1 min)...
    npm install
    if errorlevel 1 (
        echo npm install failed. Make sure Node.js is installed: https://nodejs.org
        pause
        exit /b 1
    )
)

echo.
echo ============================================
echo  Frontend running at http://localhost:5173
echo ============================================
echo.
npm run dev
