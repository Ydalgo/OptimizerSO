# Arquitectura de OptimizerSO

## Vision general

OptimizerSO sigue una arquitectura modular por capas desacoplada del sistema operativo mediante la interfaz abstracta `PlatformBackend`. Esto permite ejecutar la primera version sobre Windows 10/11 (`WindowsBackend`) manteniendo la puerta abierta a Linux en la Fase 2 (`LinuxBackend`) sin reescribir la logica de negocio.

## Diagrama de componentes

```mermaid
flowchart TD
    CLI["CLI (optimizerso.cli)"] --> Cleaner["JunkCleaner (cleaner.py)"]
    CLI --> Services["ServiceOptimizer (services.py)"]
    CLI --> Turbo["TurboManager (turbo.py)"]
    CLI --> GPU["GpuDriverOptimizer (gpu_drivers.py)"]
    CLI --> Snap["SnapshotManager (snapshot.py)"]

    Services --> Snap
    Turbo --> Snap
    GPU --> Snap

    Services --> Backend["PlatformBackend (backends/base.py)"]
    Turbo --> Backend
    GPU --> Backend
    Snap --> Backend

    Backend --> Win["WindowsBackend (windows.py)"]
    Backend --> Lin["LinuxBackend Stub (linux.py)"]

    Snap --> Data["datos/snapshots/*.json"]
    Turbo --> Session["datos/turbo_session.json"]
```

## Capas y persistencia

1. **Interfaz (`src/optimizerso/cli.py`):** Parsing de argumentos, modo `dry-run` por defecto y salida humana o `--json`.
2. **Dominio (`cleaner.py`, `services.py`, `turbo.py`, `gpu_drivers.py`):** Reglas de limpieza, perfiles de servicios, sesion temporal turbo y ajustes GPU/IA.
3. **Trazabilidad y reversibilidad (`snapshot.py`):** Persistencia local en `datos/snapshots/` (excluida de Git) para revertir cualquier modificacion en orden inverso.
4. **Abstraccion de plataforma (`src/optimizerso/backends/`):** `WindowsBackend` encapsula `winreg`, `ctypes`, `powercfg`, `sc`, `pnputil` y `nvidia-smi`.
