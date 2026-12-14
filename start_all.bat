@echo off
REM SecuraEmbed – Full Stack Startup (Windows)
REM Double-click this file to start the whole application

echo.
echo  =========================================
echo   SecuraEmbed - CCTV Security Monitor
echo  =========================================
echo.
echo  Starting Backend  (port 8000)...
echo  Starting Frontend (port 5173)...
echo.

REM Start backend in its own window
start "SecuraEmbed Backend" cmd /k "cd /d "%~dp0backend" && call start.bat"

REM Wait for backend to start before opening frontend
timeout /t 6 /nobreak >nul

REM Start frontend in its own window
start "SecuraEmbed Frontend" cmd /k "cd /d "%~dp0frontend" && call start.bat"

echo.
echo  Both windows have been opened.
echo.
echo  Backend API:  http://localhost:8000
echo  Frontend:     http://localhost:5173
echo  API Docs:     http://localhost:8000/docs
echo.
echo  Login: admin / Admin@SecuraEmbed1
echo.
pause
