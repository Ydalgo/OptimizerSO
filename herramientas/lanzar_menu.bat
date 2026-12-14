@echo off
title OptimizerSO - Menu Interactivo
setlocal
set "ROOT=%~dp0.."
set "PYTHONPATH=%ROOT%\src"
python -m optimizerso menu
