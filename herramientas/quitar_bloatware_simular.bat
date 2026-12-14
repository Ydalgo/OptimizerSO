@echo off
title OptimizerSO - Auditar Apps Preinstaladas (Bloatware)
setlocal
set "ROOT=%~dp0.."
set "PYTHONPATH=%ROOT%\src"
python -m optimizerso bloat audit
echo.
pause
