# Estrategia y Resultados de Pruebas

## 1. Principios de prueba

- **Cero impacto al anfitrion:** Todas las pruebas automatizadas utilizan `FakePlatformBackend` (`tests/fake_backend.py`) y directorios temporales (`tempfile.TemporaryDirectory`) para validar registro, servicios, drivers, limpieza y rollback sin alterar el sistema real.
- **Sin dependencias externas:** Se utiliza `unittest` de la biblioteca estandar de Python.

## 2. Comando oficial de ejecucion

```powershell
$env:PYTHONPATH = "src"
python -m unittest discover -s tests -p "test_*.py" -v
```

## 3. Cobertura actual y resultados verificados

Ejecucion verificada sobre el estado actual del repositorio (2026-12-14):

| Archivo de prueba | Casos cubiertos | Resultado |
| :--- | :--- | :--- |
| `tests/test_cleaner.py` | `dry-run` vs `--apply`, filtro por `RiskLevel`, bloqueo de rutas protegidas | 3/3 OK |
| `tests/test_snapshot_and_turbo.py` | Activacion de Modo Turbo y rollback exacto (energia, registro, servicios) | 1/1 OK |
| `tests/test_services_and_gpu.py` | Optimizacion y rollback de servicios; perfil GPU IA (`TdrDelay`, `HwSchMode`, `nvidia-smi`) y limpieza de drivers duplicados | 2/2 OK |
| `tests/test_cli.py` | Salida JSON y salida en lenguaje natural (`info`, `gpu drivers-audit`) via `run_cli` | 2/2 OK |
| `tests/test_overlays.py` | Auditoria de overlays sociales, cierre seguro y rollback de GameDVR | 1/1 OK |
| `tests/test_orphans.py` | Cruce de registro Uninstall vs AppData/ProgramData, exclusiones y borrado selectivo | 1/1 OK |
| `tests/test_privacy_and_bloat.py` | Endurecimiento de privacidad/telemetria, politicas IA de navegadores con rollback y bloat AppX | 3/3 OK |
| `tests/test_tui.py` | Flujo interactivo completo por submenus (deteccion y desinstalacion selectiva) | 1/1 OK |
| `tests/test_memory.py` | Diagnostico de top consumidores RAM, cierre seguro, esrv_svc, wsl --shutdown y trim | 1/1 OK |

**Total:** 16 pruebas ejecutadas, 16 superadas (`OK`).

Ademas se verifico la ejecucion en modo solo lectura sobre Windows 11 real con `python -m optimizerso --json info`, confirmando deteccion de CPU, RAM, plan de energia activo, GPU Intel Iris Xe y valores actuales de `TdrDelay`/`HwSchMode`.
