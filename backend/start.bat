@echo off
REM SecuraEmbed – Backend Startup Script (Windows)
REM Run from: mini_project\backend\

echo ============================================
echo  SecuraEmbed Backend Starting...
echo ============================================

if exist "venv\Scripts\uvicorn.exe" (
    call venv\Scripts\activate.bat
    goto :start_server
)

REM --- Find Python ---
set "PYTHON_EXE="

REM Try common install locations
for %%P in (
    "C:\Python314\python.exe"
    "C:\Python313\python.exe"
    "C:\Python312\python.exe"
    "C:\Python311\python.exe"
    "C:\Python310\python.exe"
    "%LOCALAPPDATA%\Programs\Python\Python314\python.exe"
    "%LOCALAPPDATA%\Programs\Python\Python313\python.exe"
    "%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
    "%LOCALAPPDATA%\Programs\Python\Python311\python.exe"
    "C:\Program Files\Python314\python.exe"
    "C:\Program Files\Python313\python.exe"
    "C:\Program Files\Python312\python.exe"
    "C:\Program Files\Python311\python.exe"
) do (
    if exist %%P set "PYTHON_EXE=%%~P"
)

if "%PYTHON_EXE%"=="" (
    for /f "delims=" %%i in ('where python 2^>nul') do (
        REM Skip the 0-byte Microsoft Store stub
        for %%s in ("%%i") do if %%~zs GTR 0 set "PYTHON_EXE=%%i"
    )
)

if "%PYTHON_EXE%"=="" (
    echo ERROR: Python not found!
    echo.
    echo Please install Python 3.11 or higher from https://www.python.org/downloads/
    echo (Or run D:\python-3.14.4-amd64.exe^)
    echo Make sure to tick "Add Python to PATH" during installation.
    echo Then re-run this script.
    pause
    exit /b 1
)

echo Using Python: "%PYTHON_EXE%"
"%PYTHON_EXE%" --version

REM Create venv if missing
if not exist "venv" (
    echo Creating virtual environment...
    "%PYTHON_EXE%" -m venv venv
)

REM Activate venv
call venv\Scripts\activate.bat

REM Install dependencies
echo Installing dependencies (first run may take a few minutes)...
pip install -r requirements.txt

REM Copy .env if not exists
if not exist ".env" (
    echo.
    echo Copying .env.example to .env...
    copy .env.example .env
    echo.
    echo *** IMPORTANT: Open backend\.env and set your DB_PASSWORD ***
    echo *** If MySQL password is blank in XAMPP, leave DB_PASSWORD= empty ***
    echo.
    pause
)

:start_server
REM Start FastAPI server
echo.
echo ============================================
echo  Backend running at http://127.0.0.1:8000
echo  API Docs:          http://127.0.0.1:8000/docs
echo ============================================
echo.
uvicorn main:app --host 127.0.0.1 --port 8000 --reload
