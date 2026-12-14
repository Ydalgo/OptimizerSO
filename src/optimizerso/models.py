"""Modelos de datos centrales para OptimizerSO."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any


class RiskLevel(str, Enum):
    """Nivel de riesgo de una accion de limpieza u optimizacion."""

    SAFE = "safe"
    MODERATE = "moderate"
    AGGRESSIVE = "aggressive"


class OSKind(str, Enum):
    """Sistema operativo soportado o planificado."""

    WINDOWS = "windows"
    LINUX = "linux"
    UNSUPPORTED = "unsupported"


@dataclass
class GpuInfo:
    """Informacion basica de una GPU detectada."""

    name: str
    vendor: str  # nvidia, amd, intel, unknown
    vram_mb: int = 0
    driver_version: str = ""
    pnp_device_id: str = ""
    bus_info: str = ""


@dataclass
class HardwareProfile:
    """Resumen del hardware y entorno del sistema operativo."""

    os_kind: OSKind
    os_version: str
    architecture: str
    cpu_name: str
    cpu_cores: int
    ram_total_mb: int
    ram_available_mb: int
    is_admin: bool
    gpus: list[GpuInfo] = field(default_factory=list)
    active_power_plan: str = ""

    def to_dict(self) -> dict[str, Any]:
        """Serializa el perfil a diccionario JSON-compatible."""
        data = asdict(self)
        data["os_kind"] = self.os_kind.value
        return data


@dataclass
class CleanupTarget:
    """Definicion de un directorio o patron de archivos desechables."""

    id: str
    name: str
    category: str  # system, browser, ai_cache, shader_cache, recycle_bin
    paths: list[str]
    risk: RiskLevel = RiskLevel.SAFE
    description: str = ""
    min_age_hours: int = 0
    extensions: list[str] = field(default_factory=list)


@dataclass
class CleanupItemResult:
    """Resultado de escaneo o limpieza para un objetivo concreto."""

    target_id: str
    name: str
    category: str
    risk: str
    files_found: int
    files_deleted: int
    bytes_reclaimable: int
    bytes_freed: int
    errors: list[str] = field(default_factory=list)


@dataclass
class CleanupReport:
    """Informe agregado de una ejecucion de limpieza."""

    dry_run: bool
    total_files_found: int
    total_files_deleted: int
    total_bytes_reclaimable: int
    total_bytes_freed: int
    items: list[CleanupItemResult] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Serializa el informe a diccionario."""
        return asdict(self)


@dataclass
class ServiceRule:
    """Regla de optimizacion para un servicio del sistema."""

    name: str
    display_name: str
    category: str  # telemetry, bloat, ai_free, printing, xbox
    recommended_startup: str  # disabled, manual, auto
    risk: RiskLevel = RiskLevel.SAFE
    stop_in_turbo: bool = False
    description: str = ""


@dataclass
class ServiceActionResult:
    """Resultado de modificar o consultar un servicio."""

    name: str
    previous_startup: str
    new_startup: str
    previous_state: str
    new_state: str
    changed: bool
    dry_run: bool
    message: str = ""


@dataclass
class DriverPackageInfo:
    """Informacion de un paquete de driver instalado en el almacen del SO."""

    published_name: str  # e.g. oem12.inf
    original_name: str
    provider: str
    class_name: str
    driver_date: str = ""
    driver_version: str = ""
    signer: str = ""
    is_gpu: bool = False
    in_use: bool = True


@dataclass
class TweakChange:
    """Cambio atomico reversible registrado para rollback."""

    kind: str  # registry, service, power_plan, gpu_cli
    target: str
    key: str
    previous_value: Any
    new_value: Any
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class SnapshotRecord:
    """Snapshot persistente de cambios realizados por OptimizerSO."""

    snapshot_id: str
    created_at: str
    operation: str
    os_kind: str
    changes: list[TweakChange] = field(default_factory=list)
    rolled_back: bool = False

    def to_dict(self) -> dict[str, Any]:
        """Serializa el snapshot a diccionario."""
        return asdict(self)


@dataclass
class TurboStatus:
    """Estado actual del Modo Turbo temporal."""

    active: bool
    session_id: str = ""
    started_at: str = ""
    expires_at: str = ""
    snapshot_id: str = ""
    previous_power_plan: str = ""
    paused_services: list[str] = field(default_factory=list)
    applied_tweaks: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Serializa el estado del modo turbo."""
        return asdict(self)
