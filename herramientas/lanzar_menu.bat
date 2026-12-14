@echo off
title OptimizerSO - Menu Interactivo
setlocal EnableDelayedExpansion
set "ROOT=%~dp0.."
set "PYTHONPATH=%ROOT%\src"

:menu
cls
echo ============================================================
echo                  OptimizerSO - Panel Rapido
echo ============================================================
echo   1. Ver informacion del sistema y GPU
echo   2. Simular limpieza de archivos desechables (sin borrar)
echo   3. Limpiar archivos desechables (sistema, navegador, shaders, IA)
echo   4. Auditar servicios y overlays sociales activos
echo   5. Desactivar overlays sociales y GameDVR
echo   6. Activar Modo Turbo temporal (60 min) [Requiere Admin]
echo   7. Desactivar Modo Turbo y restaurar sistema [Requiere Admin]
echo   8. Optimizar GPU/Drivers para IA (TdrDelay=30, HAGS) [Requiere Admin]
echo   9. Auditar drivers de GPU duplicados en DriverStore
echo  10. Listar snapshots guardados
echo  11. Buscar restos de aplicaciones desinstaladas (dry-run)
echo  12. Desactivar telemetria, metricas y permisos de seguimiento [Admin]
echo  13. Auditar apps preinstaladas innecesarias (bloatware)
echo   0. Salir
echo ============================================================
set /p "opt=Elige una opcion (0-13): "

if "%opt%"=="1" (
    python -m optimizerso info
    pause
    goto menu
)
if "%opt%"=="2" (
    python -m optimizerso clean --categories system,browser,shader_cache,ai_cache --risk moderate
    pause
    goto menu
)
if "%opt%"=="3" (
    python -m optimizerso clean --categories system,browser,shader_cache,ai_cache --risk moderate --apply
    pause
    goto menu
)
if "%opt%"=="4" (
    echo --- SERVICIOS ---
    python -m optimizerso services audit
    echo.
    echo --- OVERLAYS ---
    python -m optimizerso overlays audit
    pause
    goto menu
)
if "%opt%"=="5" (
    python -m optimizerso overlays optimize --apply
    pause
    goto menu
)
if "%opt%"=="6" (
    call "%~dp0modo_turbo_activar.bat"
    goto menu
)
if "%opt%"=="7" (
    call "%~dp0modo_turbo_desactivar.bat"
    goto menu
)
if "%opt%"=="8" (
    call "%~dp0optimizar_gpu_ia.bat"
    goto menu
)
if "%opt%"=="9" (
    python -m optimizerso gpu drivers-audit
    pause
    goto menu
)
if "%opt%"=="10" (
    python -m optimizerso snapshots list
    pause
    goto menu
)
if "%opt%"=="11" (
    python -m optimizerso orphans audit
    pause
    goto menu
)
if "%opt%"=="12" (
    call "%~dp0desactivar_telemetria.bat"
    goto menu
)
if "%opt%"=="13" (
    python -m optimizerso bloat audit
    pause
    goto menu
)
if "%opt%"=="0" (
    exit /b 0
)

echo Opcion no valida.
pause
goto menu
