@echo off
title OptimizerSO - Limpieza de PC
net session >nul 2>&1
if %errorlevel% neq 0 (
    powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
    exit /b
)
setlocal
set "ROOT=%~dp0.."
set "PYTHONPATH=%ROOT%\src"
python -m optimizerso clean --categories system,browser,shader_cache,ai_cache --risk moderate --apply
echo.
pause
