# Modulos del Nucleo: Limpieza, Servicios, Modo Turbo, Drivers/GPU y Snapshots

## 1. Identificacion del componente

- **Nombre:** Modulos de dominio de OptimizerSO
- **Identificador:** MOD-CORE-01
- **Version:** 0.1.0
- **Fecha de creacion:** 2026-12-14
- **Ultima modificacion:** 2026-12-14
- **Estado:** Implementado
- **Ubicacion en el proyecto:** `src/optimizerso/cleaner.py`, `src/optimizerso/services.py`, `src/optimizerso/turbo.py`, `src/optimizerso/gpu_drivers.py`, `src/optimizerso/overlays.py`, `src/optimizerso/orphans.py`, `src/optimizerso/privacy_bloat.py`, `src/optimizerso/memory.py`, `src/optimizerso/snapshot.py`
- **Responsable:** Equipo OptimizerSO

## 2. Problema y necesidad

**¿Que problema queremos resolver?**
Agrupar de forma ordenada y segura las cuatro capacidades operativas pedidas para el PC: limpieza de archivos desechables, desactivacion reversible de servicios, modo turbo temporal y optimizacion de drivers/GPU para IA.

**¿Por que es necesario?**
Separar cada responsabilidad evita mezclar logica de archivos con registro o servicios, permitiendo probar cada modulo de manera aislada.

**¿Que ocurriria si no existiese?**
Un script monolitico dificil de mantener y propenso a errores irreversibles.

**Objetivo principal:**
Proveer modulos atomicos, auditables y reversibles.

**Objetivos secundarios:**
Permitir ejecucion por CLI y reutilizacion futura desde una GUI o API.

## 3. Analisis de alternativas y decisiones

**Soluciones consideradas:** Un unico modulo `optimizer.py` frente a modulos separados por dominio.
**Solución elegida:** Modulos separados por dominio compartiendo `models.py`, `snapshot.py` y `PlatformBackend`.
**Justificacion de la eleccion:** Facilita el mantenimiento, las pruebas unitarias y la evolucion independiente.
**Soluciones descartadas:** Script unico monolitico.
**Consecuencias de la decision:** Requiere mantener coherencia en los contratos de `PlatformBackend` y `SnapshotManager`.

## 4. Funcionamiento interno

**Descripcion general:**
- `JunkCleaner`: Escanea objetivos filtrados por categoria, riesgo y antiguedad minima (`min_age_hours`).
- `ServiceOptimizer`: Audita y ajusta servicios (`DiagTrack`, `SysMain`, `WSearch`, etc.) guardando estado previo.
- `TurboManager`: Activa plan de energia maximo, desactiva `PowerThrottlingOff`, ajusta `SystemResponsiveness=0`, pausa servicios temporales y recorta memoria de trabajo, persistiendo `datos/turbo_session.json`.
- `GpuDriverOptimizer`: Configura `TdrDelay`, `TdrDdiDelay`, `HwSchMode`, `nvidia-smi -pm 1`, `EnableUlps` (AMD) y audita/limpia paquetes antiguos en `DriverStore`.

**Flujo de ejecucion:**
`cli.py` instancia `WindowsBackend` y `SnapshotManager`, invoca el metodo del modulo (`dry_run=True` salvo `--apply`) y devuelve el resultado.

**Entradas:** Listas de categorias, `RiskLevel`, `tdr_seconds`, `duration_minutes`, `dry_run`.
**Procesamiento:** Validacion -> Lectura previa -> Aplicacion -> Snapshot.
**Salidas:** `CleanupReport`, `ServiceActionResult`, `TurboStatus`, diccionarios de estado GPU/drivers.
**Dependencias internas y externas:** `optimizerso.models`, `optimizerso.snapshot`, `optimizerso.backends.base`.

**Diagrama de funcionamiento:**
```mermaid
flowchart TD
    Turbo[TurboManager.activate] --> Plan[Plan Ultimate/High]
    Turbo --> Reg[PowerThrottlingOff=1 / MMCSS=0]
    Turbo --> Srv[Pausar servicios stop_in_turbo]
    Turbo --> Mem[trim_memory]
    Turbo --> Snap[SnapshotManager]
```

## 5. Algoritmos y logica de decision

**Nombre del algoritmo:** Filtrado de riesgo/edad en limpieza y ordenacion semantica de versiones de drivers.
**Objetivo:** Evitar borrado de archivos en uso o drivers activos.
**Principio de funcionamiento:** Ver detalle completo en [limpieza_segura_y_versionado_drivers.md](../ALGORITMOS/limpieza_segura_y_versionado_drivers.md).
**Variables y parametros:** `max_risk`, `min_age_hours`, `driver_version`.
**Criterios de evaluacion:** Solo se actua si `risk <= max_risk` y `edad >= min_age_hours`.
**Ponderaciones:** `SAFE=0`, `MODERATE=1`, `AGGRESSIVE=2`.
**Reglas de decision:** En drivers GPU, siempre se conserva la version mas alta de cada grupo `(provider, original_name)`.
**Orden de ejecucion:** Filtrado -> Simulacion (`dry_run`) -> Aplicacion -> Registro de snapshot.
**Ejemplo practico:** `oem10.inf (31.0.15.5186)` vs `oem14.inf (32.0.15.6636)` -> conserva `oem14.inf`, marca `oem10.inf` como candidato obsoleto.
**Casos especiales:** Si un servicio no existe en el sistema (`UNKNOWN`), se omite sin error.
**Limitaciones conocidas:** `EmptyWorkingSet` reduce el working set de procesos activos pero Windows puede volver a paginar segun demanda.

## 6. Eleccion tecnologica

**Lenguaje de programacion:** Python 3.12 (compatible >=3.11).
**Tecnologias y bibliotecas:** `dataclasses`, `pathlib`, `json`, `datetime`, `re`, `ctypes`, `winreg`.
**Alternativas tecnologicas:** C#, PowerShell.
**Justificacion tecnica:** Portabilidad y cero dependencias externas.
**Motivo de utilizar una tecnologia diferente en esta seccion:** No aplica.

## 7. Seguridad, rendimiento y mantenimiento

**Seguridad:** Proteccion de rutas criticas (`System32`, `WinSxS`, `Program Files`), validacion de `oemN.inf` y confirmacion explicita `--apply`.
**Rendimiento:** E/S local acotada a directorios objetivo; subprocesos con timeouts de 15-30 s.
**Escalabilidad:** Nuevos objetivos de limpieza o reglas de servicio se anaden de forma declarativa en `CleanupTarget` / `ServiceRule`.
**Mantenimiento:** Alta modularidad.
**Deuda tecnica conocida:** Expiracion automatica de `TurboManager` basada en marca temporal requiere invocacion manual de `turbo off` o tarea programada futura.

## 8. Integracion y pruebas

**Integracion con otros componentes:** Probados de extremo a extremo a traves de `cli.py` y `FakePlatformBackend`.
**Casos de prueba implementados:** `test_cleaner.py`, `test_snapshot_and_turbo.py`, `test_services_and_gpu.py`, `test_cli.py`.
**Resultados obtenidos:** 7 pruebas ejecutadas, 7 superadas.
**Condiciones de error contempladas:** Errores de permisos (`OSError`), servicios ausentes, ausencia de `nvidia-smi`.
**Pendiente de verificar:** Ejecucion real con privilegios de Administrador en maquinas con GPU NVIDIA y AMD dedicadas.

## 9. Historial de cambios y evolucion

| Version | Fecha | Cambio realizado | Motivo | Impacto |
| :--- | :--- | :--- | :--- | :--- |
| 0.1.0 | 2026-12-14 | Implementacion inicial de modulos | Primera version Windows | Funcionalidad completa v1 |

## 10. Referencias y trazabilidad

- **Decisiones relacionadas (ADR):** [ADR-001](../DECISIONES/ADR-001-arquitectura-python-multiplataforma.md)
- **Modulos relacionados:** `cleaner.py`, `services.py`, `turbo.py`, `gpu_drivers.py`, `snapshot.py`
- **Algoritmos relacionados:** [limpieza_segura_y_versionado_drivers.md](../ALGORITMOS/limpieza_segura_y_versionado_drivers.md)
- **Tests relacionados:** [estrategia_pruebas.md](../PRUEBAS/estrategia_pruebas.md)
- **Ideas relacionadas:** [IDEA-001](../IDEAS/PLANIFICADAS/IDEA-001-soporte-linux-fase2.md)
