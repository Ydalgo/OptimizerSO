@echo off
title OptimizerSO - Activar Modo Turbo
net session >nul 2>&1
if %errorlevel% neq 0 (
    powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
    exit /b
)
setlocal
set "ROOT=%~dp0.."
set "PYTHONPATH=%ROOT%\src"
python -m optimizerso turbo on --minutes 60 --apply
echo.
pause
