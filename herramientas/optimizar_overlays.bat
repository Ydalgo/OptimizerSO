@echo off
title OptimizerSO - Desactivar Overlays Sociales
setlocal
set "ROOT=%~dp0.."
set "PYTHONPATH=%ROOT%\src"
python -m optimizerso overlays optimize --apply
echo.
pause
