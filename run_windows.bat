@ECHO OFF
setlocal EnableExtensions
title ShockwaveTR 2.0

cd /d "%~dp0"

call :colors
call :banner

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
echo(

".venv\Scripts\python.exe" -m shockwavetr %*

echo(
echo ShockwaveTR has stopped.
pause
exit /b 0

:error
echo(
echo [ERROR] Installation or startup failed.
pause
exit /b 1

:colors
rem Colour needs Windows 10 or newer. Anything unexpected leaves the banner plain.
set "ESC="
set "C1="
set "C2="
set "C3="
set "C4="
set "CM="
set "CA="
set "CB="
set "RST="
if defined NO_COLOR goto :eof
ver | findstr /C:"Version 10.0" >nul || goto :eof
for /F "delims=#" %%E in ('"prompt #$E# & for %%E in (1) do rem"') do set "ESC=%%E"
if not defined ESC goto :eof
if not "%ESC:~1%"=="" set "ESC=" & goto :eof
set "C1=%ESC%[38;5;198m"
set "C2=%ESC%[38;5;171m"
set "C3=%ESC%[38;5;135m"
set "C4=%ESC%[38;5;99m"
set "CM=%ESC%[38;5;245m"
set "CA=%ESC%[38;5;141m"
set "CB=%ESC%[1;97m"
set "RST=%ESC%[0m"
goto :eof

:banner
rem Only the pipe and the less-than sign are special in the art, so each gets a caret in front.
echo(
echo(%C1%       ______ ______  _______ ___      _____ _   ______   _________%RST%
echo(%C2%      / __/ // / __ \/ ___/ //_/ ^| /^| / / _ ^| ^| / / __/__/_  __/ _ \%RST%
echo(%C3%     _\ \/ _  / /_/ / /__/ ,^<  ^| ^|/ ^|/ / __ ^| ^|/ / _//___// / / , _/%RST%
echo(%C4%    /___/_//_/\____/\___/_/^|_^| ^|__/^|__/_/ ^|_^|___/___/    /_/ /_/^|_^|%RST%
echo(
echo(%CM%            PUBLIC INFORMATION     NETWORK ANALYSIS     OSINT%RST%
echo(
echo(%CA%                           @CODE BY PATPURALU%RST%
echo(
echo(%CB%                            WINDOWS LAUNCHER%RST%
echo(
goto :eof
