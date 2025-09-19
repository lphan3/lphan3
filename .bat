@echo off
:loop
start "" "C:\Path\To\check-in-GUI-v3.exe"
:: Wait for the process to close
timeout /t 3 >nul
goto loop
