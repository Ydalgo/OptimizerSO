@echo off
title OptimizerSO - Desinstalar Apps Preinstaladas Seguras
setlocal
set "ROOT=%~dp0.."
set "PYTHONPATH=%ROOT%\src"
python -m optimizerso bloat remove --risk safe --apply
echo.
pause
