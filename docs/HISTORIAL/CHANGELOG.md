# Historial de Cambios (CHANGELOG)

## [0.1.0] - 2026-12-14

### Anadido
- Estructura inicial del repositorio conforme a `estandar-proyectos` y `estandar-documentacion`.
- Capa de abstraccion multiplataforma (`PlatformBackend`) con `WindowsBackend` funcional y `LinuxBackend` planificado (Fase 2).
- Gestor de snapshots y rollback inverso en `datos/snapshots/` (`SnapshotManager`).
- Motor de limpieza segura de archivos desechables, shaders y caches de IA (`JunkCleaner`).
- Gestor reversible de servicios de Windows (`ServiceOptimizer`).
- Modo Turbo temporal reversible (`TurboManager`).
- Optimizador de drivers y GPU orientado a cargas de IA (`GpuDriverOptimizer`: `TdrDelay`, `TdrDdiDelay`, `HwSchMode`, `nvidia-smi -pm 1`, `EnableUlps` AMD y auditoria/limpieza de `DriverStore`).
- CLI completa (`optimizerso`) con `--dry-run` por defecto, `--apply` y salida `--json`, mas lanzador `herramientas/optimizerso.bat`.
- Scripts `.bat` de ejecucion directa con doble clic en `herramientas/` (`lanzar_menu.bat`, `limpiar_pc_simular.bat`, `limpiar_pc_aplicar.bat`, `modo_turbo_activar.bat`, `modo_turbo_desactivar.bat`, `optimizar_gpu_ia.bat`, `optimizar_overlays.bat`), con autoelevacion UAC cuando requieren Administrador.
- Modulo `OverlayOptimizer` (`overlays.py`) e integracion con `TurboManager` para auditar/cerrar capas sociales y overlays (Steam, Epic Games, EOS, Xbox Game Bar, NVIDIA) y desactivar GameDVR de forma reversible.
- Modulo `OrphanScanner` (`orphans.py`), CLI `orphans audit`/`clean` y lanzador `buscar_restos_apps.bat` para detectar restos de aplicaciones desinstaladas excluyendo sistema e IA.
- Modulo `PrivacyBloatOptimizer` (`privacy_bloat.py`), comandos `privacy`/`bloat` y scripts `.bat` (`desactivar_telemetria.bat`, `quitar_bloatware_simular.bat`, `quitar_bloatware_aplicar.bat`).
- Formateador en lenguaje natural (`human_fmt.py`) para todos los comandos y menus interactivos cuando no se usa `--json`.
- Menu interactivo completo por secciones (`tui.py` / `optimizerso menu` / `lanzar_menu.bat`) con submenus accionables para limpiar, desinstalar por numero, aplicar Modo Turbo, GPU IA y revertir snapshots.
- Modulo `MemoryOptimizer` (`memory.py`), comandos `ram inspect`/`optimize`, opcion 9 en el menu TUI y lanzador `liberar_ram.bat`.
- Politicas reversibles de Edge/Chrome para desactivar Startup Boost, ejecucion en 2o plano y modos IA (`privacy browsers`), servicio `esrv_svc` en `services.py` y apagado opcional de WSL2 (`wsl --shutdown`).
- Suite de pruebas automatizadas (`tests/`) y script de auditoria documental (`herramientas/auditar_docs.py`).
