@ECHO OFF
title ShockwaveTR 2.0

cd /d "%~dp0"

echo.
echo ==========================================
echo          SHOCKWAVETR 2.0
echo          WINDOWS LAUNCHER
echo ==========================================
echo.

where python >nul 2>nul

if errorlevel 1 (
    echo [ERROR] Python was not found.
    echo Install Python 3.9 or newer and enable PATH.
    pause
    exit /b 1
)

python -c "import sys; sys.exit(sys.version_info < (3, 9))"

if errorlevel 1 (
    echo [ERROR] Python 3.9 or newer is required.
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo [1/3] Creating virtual environment...
    python -m venv .venv

    if errorlevel 1 goto error
) else (
    echo [1/3] Virtual environment already exists.
)

fc /b requirements.txt ".venv\.requirements.stamp" >nul 2>nul

if errorlevel 1 (
    echo [2/3] Installing requirements...
    ".venv\Scripts\python.exe" -m pip install --quiet -r requirements.txt

    if errorlevel 1 goto error

    copy /y requirements.txt ".venv\.requirements.stamp" >nul
) else (
    echo [2/3] Requirements are up to date.
)

if not exist ".env" (
    copy ".env.example" ".env" >nul
    echo       Created a local .env file ^(optional settings^).
)

echo [3/3] Starting ShockwaveTR...
echo.

".venv\Scripts\python.exe" -m shockwavetr %*

echo.
echo ShockwaveTR has stopped.
pause
exit /b 0

:error
echo.
echo [ERROR] Installation or startup failed.
pause
exit /b 1
