# AGENTS.md - OptimizerSO

## Proyecto

- **Nombre:** OptimizerSO
- **Proposito:** Optimizador de sistema operativo (Windows en v1, Linux planificado en fase 2), limpieza de archivos desechables, gestion reversible de servicios, modo turbo temporal y optimizacion de drivers/GPU orientada a IA.
- **Codigo fuente:** `src/optimizerso/`
- **Pruebas:** `tests/`
- **Herramientas:** `herramientas/`
- **Recursos y perfiles:** `recursos/`
- **Documentacion:** `docs/`

## Comando oficial de pruebas

```powershell
$env:PYTHONPATH = "src"
python -m unittest discover -s tests -p "test_*.py" -v
```

## Reglas tecnicas del repositorio

1. **Seguridad y reversibilidad:** Toda modificacion de registro, servicios, energia o drivers debe generar previamente un snapshot en `datos/snapshots/` y soportar `--dry-run`.
2. **Sin dependencias externas obligatorias en el nucleo:** El nucleo en `src/optimizerso/` debe funcionar con la biblioteca estandar de Python 3.11+.
3. **Abstraccion multiplataforma:** Toda interaccion especifica de Windows reside en `src/optimizerso/backends/windows.py` implementando la interfaz `PlatformBackend` (`src/optimizerso/backends/base.py`).
4. **Pruebas seguras:** Los tests unitarios y de integracion deben usar mocks o directorios temporales y nunca modificar el registro, servicios ni archivos reales del sistema anfitrion.
5. **Documentacion:** Cualquier cambio en modulos, algoritmos o arquitectura requiere actualizar `docs/` segun `estandar-documentacion`.
