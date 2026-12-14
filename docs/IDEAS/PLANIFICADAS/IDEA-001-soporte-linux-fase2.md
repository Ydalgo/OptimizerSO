# IDEA-001: Soporte completo para Linux (Fase 2)

## 1. Identificacion de la idea

- **Titulo:** Soporte completo de OptimizerSO para Linux (`LinuxBackend`)
- **Identificador:** IDEA-001
- **Fecha de propuesta:** 2026-12-14
- **Estado:** Planificada
- **Prioridad estimada:** Alta
- **Area del sistema afectada:** `src/optimizerso/backends/linux.py`, `src/optimizerso/cleaner.py`, `src/optimizerso/services.py`

## 2. Origen y motivacion

**¿De donde surge la idea?**
Requisito expreso del proyecto: lanzar una primera version funcional en Windows y extenderla en una fase futura a sistemas Linux.

**¿Que necesidad o mejora aborda?**
Permitir optimizar estaciones de trabajo Linux usadas para entrenamiento/inferencia de IA (PyTorch, vLLM, Ollama, CUDA/ROCm).

## 3. Descripcion de la propuesta

Implementar todos los metodos de `PlatformBackend` en `LinuxBackend`:
- Limpieza: `~/.cache/pip`, `~/.cache/uv`, `/var/tmp`, `journalctl --vacuum-time`, cache de `apt`/`pacman`.
- Servicios: gestion via `systemctl` (`status`, `disable`/`enable`, `stop`/`start`).
- Energia y Modo Turbo: `cpupower` / `powerprofilesctl` (`performance`), `sysctl` (`vm.swappiness`, `vm.drop_caches`), `nvidia-smi` / `rocm-smi`.
- GPU: persistencia NVIDIA, limites de potencia y ajuste de gobernadores CPU/GPU.

## 4. Beneficios esperados

- Misma CLI y flujo de snapshots/rollback tanto en Windows como en Linux.
- Optimizacion unificada para entornos locales de IA multi-SO.

## 5. Riesgos, coste y dependencias

- Complejidad media debido a diferencias entre distribuciones (Ubuntu/Debian, Arch, Fedora) y gestores de paquetes.
- Requiere privilegios `sudo`/root para `systemctl`, `sysctl` y `drop_caches`.

## 6. Alternativas o enfoques posibles

Soportar primero distribuciones basadas en `systemd` + `apt` (Ubuntu/Debian) como base de Fase 2 antes de cubrir otros gestores.

## 7. Criterio de activacion o cierre

- **Condiciones para pasar a planificacion / implementacion:** Estabilizar la v0.1.x en Windows y validar pruebas en entorno Linux real o contenedor `systemd`.
- **Referencias vinculadas:** [ADR-001](../../DECISIONES/ADR-001-arquitectura-python-multiplataforma.md), `src/optimizerso/backends/linux.py`.
