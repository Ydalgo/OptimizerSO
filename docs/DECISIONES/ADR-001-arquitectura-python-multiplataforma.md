# ADR-001: Arquitectura en Python 3.11+ con abstraccion multiplataforma y modificacion segura de drivers

## 1. Identificacion del componente

- **Nombre:** Arquitectura base de OptimizerSO y politica de optimizacion de drivers/GPU
- **Identificador:** ADR-001
- **Version:** 1.0
- **Fecha de creacion:** 2026-12-14
- **Ultima modificacion:** 2026-12-14
- **Estado:** Implementado
- **Ubicacion en el proyecto:** `src/optimizerso/backends/base.py`, `src/optimizerso/backends/windows.py`, `src/optimizerso/gpu_drivers.py`
- **Responsable:** Equipo OptimizerSO

## 2. Problema y necesidad

**¿Que problema queremos resolver?**
Crear un optimizador de sistema operativo que funcione primero en Windows, pueda extenderse a Linux en una fase futura, soporte limpieza segura, modo turbo reversible y optimice drivers (especialmente GPU para IA) sin comprometer la estabilidad del kernel.

**¿Por que es necesario?**
Elegir scripts `.bat`/`.ps1` puros dificultaria la portabilidad a Linux y las pruebas unitarias automatizadas. Por otro lado, alterar binarios `.sys` firmados de drivers viola la verificacion de firmas de Windows (DSE) y puede provocar pantallazos azules (BSOD).

**¿Que ocurriria si no existiese?**
El codigo quedaria acoplado a Windows, sin capacidad de rollback estructurado ni pruebas automatizadas seguras.

**Objetivo principal:**
Establecer una base en Python estandar con `PlatformBackend` intercambiable y optimizacion de drivers via parametros oficiales (registro WDDM/TDR/HAGS, `nvidia-smi`, `pnputil`).

**Objetivos secundarios:**
Cero dependencias externas obligatorias en tiempo de ejecucion y 100 % de trazabilidad por snapshots JSON.

## 3. Analisis de alternativas y decisiones

**Soluciones consideradas:**
- **PowerShell monolitico:** Rapido en Windows, pero nulo soporte multiplataforma y dificil de testear sin tocar el SO.
- **Rust / C++ nativo:** Alto rendimiento, pero mayor coste de compilacion cruzada y mantenimiento para llamadas que igualmente delegan en herramientas del SO (`powercfg`, `pnputil`, `nvidia-smi`).
- **Python 3.11+ (stdlib) + `PlatformBackend`:** Portabilidad inmediata, `winreg` y `ctypes` nativos en Windows, mocks triviales para `unittest` y ejecucion sin dependencias externas.

**Solucion elegida:**
Python 3.11+ con biblioteca estandar y patron `PlatformBackend`, modificando el comportamiento de drivers mediante parametros oficiales de registro, perfiles energeticos, `nvidia-smi` y limpieza de `DriverStore`.

**Justificacion de la elección:**
Equilibra velocidad de desarrollo, seguridad (snapshots + `dry-run`), portabilidad futura a Linux y facilidad de auditoria.

**Soluciones descartadas:**
Scripts PowerShell sin capa de abstraccion y parcheo binario de archivos `.sys` firmados.

**Consecuencias de la decision:**
Requiere Python 3.11+ en el equipo destino (o empaquetado futuro en `compilaciones/`).

## 4. Funcionamiento interno

**Descripcion general:**
La CLI invoca los gestores de dominio, que delegan todas las operaciones de SO en `PlatformBackend`. Cada escritura genera un `TweakChange` persistido en `SnapshotRecord`.

**Flujo de ejecucion:**
CLI -> Modulo de dominio -> Lectura estado previo -> Aplicacion via `PlatformBackend` -> Guardado de snapshot en `datos/snapshots/`.

**Entradas:** Argumentos CLI (`--categories`, `--risk`, `--tdr`, `--apply`).
**Procesamiento:** Validacion de rangos, filtrado por riesgo, captura de valores previos y ejecucion.
**Salidas:** Informes estructurados en texto o JSON y archivos de snapshot.
**Dependencias internas y externas:** Python stdlib (`winreg`, `ctypes`, `subprocess`, `pathlib`, `json`, `argparse`).

**Diagrama de funcionamiento:**
```mermaid
flowchart LR
    A[Usuario / CLI] --> B[Modulo Dominio]
    B --> C[PlatformBackend]
    C --> D[WindowsBackend]
    B --> E[SnapshotManager]
```

## 5. Algoritmos y logica de decision

**Nombre del algoritmo:** Control de reversibilidad por snapshot inverso.
**Objetivo:** Garantizar que cualquier cambio en registro, servicios, energia o GPU CLI pueda deshacerse exactamente.
**Principio de funcionamiento:** Cada cambio almacena `previous_value` (o `None` si no existia). El rollback recorre `reversed(changes)`.
**Variables y parametros:** `kind`, `target`, `key`, `previous_value`, `new_value`, `metadata`.
**Criterios de evaluacion:** Si `previous_value is None` en registro, el rollback elimina la clave creada; si tenia valor, la restaura.
**Ponderaciones:** No aplica (logica determinista).
**Reglas de decision:** Solo se marca `rolled_back = True` si todos los pasos del rollback tienen exito.
**Orden de ejecucion:** Inverso al orden de aplicacion (`reversed(record.changes)`).
**Ejemplo practico:** `TdrDelay` no existia (`None`) -> se escribe `30` -> rollback ejecuta `delete_registry_value`.
**Casos especiales:** Servicios que estaban `RUNNING` antes del modo turbo se vuelven a iniciar con `sc start`.
**Limitaciones conocidas:** Cambios que requieren reinicio de Windows (como `HwSchMode` o `TdrDelay`) solo surten efecto tras reiniciar.

## 6. Eleccion tecnologica

**Lenguaje de programacion:** Python 3.12 (compatible >=3.11).
**Tecnologias y bibliotecas:** Biblioteca estandar exclusivamente.
**Alternativas tecnologicas:** PowerShell, Go, Rust.
**Justificacion tecnica:** Cero friccion de instalacion y pruebas con `unittest` en 60 ms.
**Motivo de utilizar una tecnología diferente en esta sección:** No aplica; todo el nucleo usa Python estandar.

## 7. Seguridad, rendimiento y mantenimiento

**Seguridad:** `subprocess.run(..., shell=False)`, validacion regex `^oem\d+\.inf$` al borrar drivers, rutas protegidas bloqueadas en `JunkCleaner` y `dry_run=True` por defecto.
**Rendimiento:** Deteccion y auditoria en milisegundos; escaneo de limpieza lineal O(N) sobre archivos de rutas objetivo.
**Escalabilidad:** Anadir Linux solo requiere implementar `LinuxBackend(PlatformBackend)`.
**Mantenimiento:** Modulos desacoplados con dataclasses tipadas.
**Deuda técnica conocida:** `LinuxBackend` permanece como stub para la Fase 2.

## 8. Integracion y pruebas

**Integracion con otros componentes:** Conectado con `cli.py`, `snapshot.py` y todos los modulos de dominio.
**Casos de prueba implementados:** 7 pruebas unitarias y de integracion en `tests/` usando `FakePlatformBackend`.
**Resultados obtenidos:** 7/7 pruebas OK en 0.060 s.
**Condiciones de error contempladas:** Falta de privilegios Admin, ausencia de `nvidia-smi`, claves inexistentes.
**Pendiente de verificar:** Pruebas de integracion con hardware NVIDIA/AMD real y `LinuxBackend` en Fase 2.

## 9. Historial de cambios y evolucion

| Version | Fecha | Cambio realizado | Motivo | Impacto |
| :--- | :--- | :--- | :--- | :--- |
| 1.0 | 2026-12-14 | Decision inicial y arquitectura v0.1.0 | Lanzar Fase 1 Windows | Base extensible |

## 10. Referencias y trazabilidad

- **Decisiones relacionadas (ADR):** ADR-001
- **Modulos relacionados:** [Modulos del sistema](../MODULOS/README.md)
- **Algoritmos relacionados:** [Limpieza segura y versionado de drivers](../ALGORITMOS/limpieza_segura_y_versionado_drivers.md)
- **Tests relacionados:** [Estrategia de pruebas](../PRUEBAS/estrategia_pruebas.md)
- **Ideas relacionadas:** [IDEA-001 Soporte Linux Fase 2](../IDEAS/PLANIFICADAS/IDEA-001-soporte-linux-fase2.md)
