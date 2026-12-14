@echo off
title OptimizerSO - Buscar Restos de Apps Desinstaladas
setlocal
set "ROOT=%~dp0.."
set "PYTHONPATH=%ROOT%\src"
python -m optimizerso orphans audit
echo.
pause
