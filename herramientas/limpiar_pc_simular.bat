@echo off
title OptimizerSO - Simulacion de Limpieza
setlocal
set "ROOT=%~dp0.."
set "PYTHONPATH=%ROOT%\src"
python -m optimizerso clean --categories system,browser,shader_cache,ai_cache --risk moderate
echo.
pause
