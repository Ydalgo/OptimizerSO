# Algoritmo de Filtrado Seguro de Limpieza y Versionado de Drivers

## 1. Identificacion del componente

- **Nombre:** Filtrado seguro de limpieza y deduplicacion de drivers GPU
- **Identificador:** ALG-001
- **Version:** 1.0
- **Fecha de creacion:** 2026-12-14
- **Ultima modificacion:** 2026-12-14
- **Estado:** Implementado
- **Ubicacion en el proyecto:** `src/optimizerso/cleaner.py`, `src/optimizerso/gpu_drivers.py`
- **Responsable:** Equipo OptimizerSO

## 2. Problema y necesidad

**¿Que problema queremos resolver?**
Evitar que la limpieza borre archivos temporales recien creados (en uso) o rutas criticas del sistema, y evitar que la limpieza de `DriverStore` elimine el driver de GPU activo.

**¿Por que es necesario?**
Un borrado ingenuo en `%TEMP%` puede romper instaladores en curso, y eliminar un paquete `.inf` incorrecto deja el sistema sin aceleracion grafica.

**¿Que ocurriria si no existiese?**
Corrupcion de instalaciones activas, perdida de modelos de IA o fallo de pantalla.

**Objetivo principal:**
Garantizar que solo se eliminen archivos desechables seguros/antiguos y paquetes de drivers estrictamente superados por una version mas nueva.

**Objetivos secundarios:**
Previsualizar exactamente los bytes recuperables en `dry-run`.

## 3. Analisis de alternativas y decisiones

**Soluciones consideradas:** Borrado por antiguedad fija vs. reglas por objetivo (`RiskLevel`, `min_age_hours`, `extensions`) + lista de rutas protegidas.
**Solucion elegida:** Reglas por objetivo con lista de bloqueo de rutas criticas y comparacion numerica de tuplas de version para drivers.
**Justificacion de la eleccion:** Alta precision con coste computacional minimo.
**Soluciones descartadas:** Borrado recursivo sin filtro de antiguedad o comparacion lexicografica de versiones (`"9.0" > "10.0"` seria un bug).
**Consecuencias de la decision:** Se conservan siempre archivos recientes menores a `min_age_hours`.

## 4. Funcionamiento interno

**Descripcion general:**
1. En `JunkCleaner`: comprueba `is_protected_path`, filtra por `RISK_ORDER`, `category`, `extensions` y `now - st_mtime >= min_age_hours * 3600`.
2. En `GpuDriverOptimizer`: agrupa los paquetes GPU por `(provider.lower(), original_name.lower())`, ordena cada grupo por `parse_version_tuple(driver_version)` descendente y marca `[1:]` como candidatos obsoletos.

**Flujo de ejecucion:**
Entrada de objetivos/paquetes -> Validacion de protecciones -> Evaluacion numerica -> Lista de accionables.

**Entradas:** `CleanupTarget`, `max_risk`, `DriverPackageInfo`.
**Procesamiento:** Evaluacion de predicados y ordenacion de tuplas de enteros.
**Salidas:** `CleanupReport` y `{"keep": [...], "obsolete_candidates": [...]}`.
**Dependencias internas y externas:** `pathlib`, `time`, `re`.

**Diagrama de funcionamiento:**
```mermaid
flowchart LR
    A[Paquetes DriverStore] --> B[Filtrar is_gpu]
    B --> C[Agrupar por provider y original_name]
    C --> D[Ordenar por tupla numerica desc]
    D --> E[Indice 0: Conservar]
    D --> F[Indice 1..N: Candidato obsoleto]
```

## 5. Algoritmos y logica de decision

**Nombre del algoritmo:** `parse_version_tuple` + filtro multifactor `JunkCleaner`.
**Objetivo:** Ordenar versiones de drivers sin errores lexicograficos y filtrar archivos seguros.
**Principio de funcionamiento:** Extraer todos los bloques `\d+` de la cadena de version como `tuple[int, ...]`.
**Variables y parametros:** `RISK_ORDER = {SAFE: 0, MODERATE: 1, AGGRESSIVE: 2}`, `min_age_sec = min_age_hours * 3600`.
**Criterios de evaluacion:** `RISK_ORDER[target.risk] <= RISK_ORDER[max_risk]` y `(now - mtime) >= min_age_sec`.
**Ponderaciones:** Umbral de antiguedad de 1 h para temporales, 12 h para caches pip/uv/HF locks, 24 h para Prefetch/Update/Shaders.
**Reglas de decision:** Si `is_protected_path(root)` es verdadero, se aborta el escaneo de esa ruta.
**Orden de ejecucion:** Proteccion -> Riesgo -> Categoria -> Extension -> Antiguedad -> Accion.

**Ejemplo practico:**
- Entrada drivers: `oem10.inf` (`31.0.15.5186` -> `(31, 0, 15, 5186)`) y `oem14.inf` (`32.0.15.6636` -> `(32, 0, 15, 56636)`).
- Comparacion: `(32, 0, 15, 56636) > (31, 0, 15, 5186)`.
- Resultado: Se conserva `oem14.inf` y se propone eliminar `oem10.inf`.

**Casos especiales:** Si `driver_version` esta vacia o sin digitos, `parse_version_tuple` devuelve `(0,)` sin lanzar excepciones.
**Limitaciones conocidas:** Si dos drivers distintos comparten `original_name` pero corresponden a arquitecturas distintas, ambos suelen incluir sufijos distintos en `original_name`, aunque conviene revisar la salida de `drivers-audit` antes de usar `--apply`.

## 6. Eleccion tecnologica

**Lenguaje de programacion:** Python 3.12.
**Tecnologias y bibliotecas:** `re`, `collections.defaultdict`, `pathlib`.
**Alternativas tecnologicas:** `packaging.version` (requeriria dependencia externa).
**Justificacion tecnica:** `parse_version_tuple` maneja versiones de Windows de 4 segmentos sin dependencias externas.
**Motivo de utilizar una tecnologia diferente en esta seccion:** No aplica.

## 7. Seguridad, rendimiento y mantenimiento

**Seguridad:** Validacion estricta `^oem\d+\.inf$` antes de llamar a `pnputil /delete-driver`.
**Rendimiento:** O(N log N) sobre el numero de drivers instalados (tipicamente < 200).
**Escalabilidad:** Lineal respecto al numero de archivos en carpetas temporales.
**Mantenimiento:** Reglas declarativas faciles de ajustar.
**Deuda tecnica conocida:** Ninguna critica.

## 8. Integracion y pruebas

**Integracion con otros componentes:** Integrado en `cleaner.py` y `gpu_drivers.py`.
**Casos de prueba implementados:** `test_dry_run_does_not_delete_and_apply_deletes_old_files`, `test_risk_filtering_skips_moderate_when_safe`, `test_protected_path_is_blocked`, `test_gpu_ai_profile_and_driver_cleanup`.
**Resultados obtenidos:** 100 % superados.
**Condiciones de error contempladas:** Archivos bloqueados por otro proceso (`OSError`), rutas inexistentes.
**Pendiente de verificar:** Cadenas de version no numericas poco habituales.

## 9. Historial de cambios y evolucion

| Version | Fecha | Cambio realizado | Motivo | Impacto |
| :--- | :--- | :--- | :--- | :--- |
| 1.0 | 2026-12-14 | Implementacion inicial | Seguridad en limpieza y drivers | Cero borrados accidentales |

## 10. Referencias y trazabilidad

- **Decisiones relacionadas (ADR):** [ADR-001](../DECISIONES/ADR-001-arquitectura-python-multiplataforma.md)
- **Modulos relacionados:** [nucleo_y_modulos.md](../MODULOS/nucleo_y_modulos.md)
- **Algoritmos relacionados:** ALG-001
- **Tests relacionados:** [estrategia_pruebas.md](../PRUEBAS/estrategia_pruebas.md)
- **Ideas relacionadas:** [IDEA-001](../IDEAS/PLANIFICADAS/IDEA-001-soporte-linux-fase2.md)
