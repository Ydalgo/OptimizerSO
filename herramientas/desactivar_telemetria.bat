@echo off
title OptimizerSO - Desactivar Telemetria y Metricas
net session >nul 2>&1
if %errorlevel% neq 0 (
    powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
    exit /b
)
setlocal
set "ROOT=%~dp0.."
set "PYTHONPATH=%ROOT%\src"
python -m optimizerso privacy apply --risk moderate --apply
echo.
pause
