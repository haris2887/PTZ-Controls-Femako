@echo off
:: Femako PTZ Controller - Touch Portal Plugin
:: Explicitly uses Python 3.11 to ensure compatibility

cd /d "%~dp0"

:: Try py launcher with 3.11 first (preferred)
where py >nul 2>&1
if %ERRORLEVEL% == 0 (
    py -3.11 femako_ptz.py
    goto end
)

:: Fall back to python if py launcher not available
python femako_ptz.py

:end
