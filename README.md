# OptimizerSO

[![CI - Pruebas y Auditoria Documental](https://github.com/Ydalgo/OptimizerSO/actions/workflows/ci.yml/badge.svg)](https://github.com/Ydalgo/OptimizerSO/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.11%2B-blue)
![Platform](https://img.shields.io/badge/Platform-Windows%2010%2F11%20%7C%20Linux%20(Fase%202)-informational)
![License](https://img.shields.io/badge/License-MIT-green)

Optimizador de sistema operativo, limpieza de archivos desechables, modo turbo temporal y ajuste de drivers/GPU orientado a cargas de Inteligencia Artificial.

> **Version actual:** `0.1.0` (Fase 1: Windows 10/11). Fase 2 planificada: soporte Linux.

## Caracteristicas principales

- **Limpieza segura de archivos desechables (`clean`):** Temporales de usuario y sistema, WER, Prefetch, cache de Windows Update, navegadores, caches de shaders (DirectX/NVIDIA) y caches de paquetes Python/IA (`pip`, `uv`, bloqueos temporales de HuggingFace sin borrar modelos). Siempre en modo simulacion (`dry-run`) por defecto hasta pasar `--apply`.
- **Modo Turbo temporal (`turbo`):** Activa plan de energia maximo (`ultimate`/`high`), desactiva *Power Throttling*, ajusta `SystemResponsiveness` (MMCSS), pausa servicios no esenciales en segundo plano y libera memoria de trabajo, guardando un snapshot completo para revertir todo al instante con `turbo off --apply`.
- **Gestion reversible de servicios (`services`):** Auditoria y optimizacion de servicios de telemetria, bloatware o consumo en segundo plano (`DiagTrack`, `SysMain`, `WSearch`, etc.) con respaldo previo en `datos/snapshots/`.
- **Optimizacion de drivers y GPU para IA (`gpu`):** Ajuste de `TdrDelay`/`TdrDdiDelay` (evita reinicios del driver WDDM durante kernels largos de LLM/CUDA/difusion), activacion de HAGS (`HwSchMode=2`), modo persistencia NVIDIA (`nvidia-smi -pm 1`) cuando aplica, desactivacion de ULPS en AMD y auditoria/limpieza de paquetes antiguos duplicados en el `DriverStore` (`pnputil`).
- **Capas sociales y overlays en segundo plano (`overlays`):** Audita procesos sociales/overlay de Steam (`GameOverlayUI.exe`, `steamwebhelper.exe`), Epic Games (`EpicWebHelper.exe`, `EOSOverlayRenderer-*`), Xbox Game Bar (`GameBar.exe`, `GameBarPresenceWriter.exe`) y NVIDIA Overlay; desactiva GameDVR/Game Bar de forma reversible por snapshot y cierra overlays auxiliares sin tocar el launcher principal ni el juego.
- **Restos de aplicaciones desinstaladas (`orphans`):** Cruza los programas instalados en el registro (`Uninstall`) con `AppData\Local`, `AppData\Roaming` y `ProgramData`, excluyendo carpetas del sistema y de IA (`Microsoft`, `NVIDIA`, `Intel`, `AMD`, `Python`, `huggingface`, `ollama`, etc.), y muestra un listado en `dry-run` con ruta, tamano y fecha de modificacion antes de borrar con `--apply`.
- **Privacidad, telemetria y permisos (`privacy`):** Desactiva de forma reversible por snapshot metricas de diagnostico (`AllowTelemetry=0`), ID de publicidad, experiencias personalizadas, recoleccion de escritura/contactos, sugerencias del Menu Inicio, historial de actividad, busqueda Bing y ejecucion UWP en segundo plano.
- **Desinstalacion de apps preinstaladas (`bloat`):** Audita y desinstala bloatware UWP (Cortana, Bing News/Weather, GetHelp, Solitaire, Feedback Hub, Clipchamp, Copilot, etc.) protegiendo Microsoft Store, Terminal y Defender.
- **Diagnostico y liberacion de RAM (`ram`):** Agrupa los mayores consumidores de memoria por proceso, detecta procesos secundarios prescindibles (`Widgets`, `PhoneLink`, `WebView2`, overlays), detiene `SysMain` y recorta *working sets* para bajar el uso de RAM.
- **Snapshots y rollback (`snapshots`):** Todo cambio persistente genera un archivo JSON en `datos/snapshots/` para revertir en orden inverso.

## Uso con doble clic (sin abrir consola)

En la carpeta [herramientas/](herramientas/) tienes scripts `.bat` listos para ejecutar con doble clic (los que modifican sistema/registro solicitan permisos de Administrador automaticamente):

- [lanzar_menu.bat](herramientas/lanzar_menu.bat) — Menu interactivo con todas las opciones.
- [limpiar_pc_simular.bat](herramientas/limpiar_pc_simular.bat) — Simula la limpieza y muestra el espacio recuperable sin borrar nada.
- [limpiar_pc_aplicar.bat](herramientas/limpiar_pc_aplicar.bat) — Limpia temporales, navegadores, shaders y caches de paquetes IA.
- [optimizar_overlays.bat](herramientas/optimizar_overlays.bat) — Cierra overlays sociales (Steam/Epic/GameBar) y desactiva GameDVR.
- [modo_turbo_activar.bat](herramientas/modo_turbo_activar.bat) — Activa el Modo Turbo temporal (60 min).
- [modo_turbo_desactivar.bat](herramientas/modo_turbo_desactivar.bat) — Desactiva el Modo Turbo y restaura el snapshot previo.
- [optimizar_gpu_ia.bat](herramientas/optimizar_gpu_ia.bat) — Aplica perfil GPU para IA (`TdrDelay=30`, `HAGS`).
- [buscar_restos_apps.bat](herramientas/buscar_restos_apps.bat) — Escanea restos de apps desinstaladas en simulacion (`dry-run`).
- [desactivar_telemetria.bat](herramientas/desactivar_telemetria.bat) — Desactiva telemetria, metricas y permisos de seguimiento (reversible, UAC).
- [quitar_bloatware_simular.bat](herramientas/quitar_bloatware_simular.bat) — Lista apps preinstaladas innecesarias detectadas.
- [quitar_bloatware_aplicar.bat](herramientas/quitar_bloatware_aplicar.bat) — Desinstala bloatware seguro de Windows.
- [liberar_ram.bat](herramientas/liberar_ram.bat) — Recorta memoria RAM y cierra procesos secundarios prescindibles (UAC).

## Uso rapido por consola

```powershell
# Desde la raiz del repositorio (o usando herramientas\optimizerso.bat)
$env:PYTHONPATH = "src"

# 1. Ver hardware, GPUs y estado actual
python -m optimizerso info

# 2. Simular limpieza (sin borrar nada) y luego aplicar
python -m optimizerso clean --categories system,browser,shader_cache,ai_cache --risk moderate
python -m optimizerso clean --categories system,browser,shader_cache,ai_cache --risk moderate --apply

# 3. Auditar servicios y drivers de GPU duplicados
python -m optimizerso services audit
python -m optimizerso gpu drivers-audit

# 4. Ajustar GPU para cargas de IA (requiere terminal como Administrador)
python -m optimizerso gpu ai-tune --tdr 30 --apply

# 5. Modo Turbo temporal (activar y revertir)
python -m optimizerso turbo on --minutes 60 --apply
python -m optimizerso turbo off --apply
```

## Estructura del repositorio

- [src/optimizerso/](src/optimizerso/) — Codigo fuente principal.
- [tests/](tests/) — Suite de pruebas automatizadas.
- [herramientas/](herramientas/) — Lanzadores y auditoria documental.
- [docs/](docs/) — Documentacion tecnica, ADRs, modulos, algoritmos e ideas.
- [AGENTS.md](AGENTS.md) — Reglas tecnicas y comando oficial de pruebas.
