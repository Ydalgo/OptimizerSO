"""Interfaz abstracta de backend por sistema operativo."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from optimizerso.models import DriverPackageInfo, HardwareProfile, OSKind


class PlatformBackend(ABC):
    """Contrato comun que deben implementar WindowsBackend y futuros backends (Linux)."""

    os_kind: OSKind = OSKind.UNSUPPORTED

    @abstractmethod
    def is_admin(self) -> bool:
        """Indica si el proceso tiene privilegios elevados (Admin/root)."""

    @abstractmethod
    def detect_hardware(self) -> HardwareProfile:
        """Detecta CPU, RAM, sistema operativo y GPUs instaladas."""

    @abstractmethod
    def get_active_power_plan(self) -> str:
        """Devuelve el GUID o nombre del plan de energia activo."""

    @abstractmethod
    def set_power_plan(self, identifier: str) -> bool:
        """Activa un plan de energia por GUID o alias (high, ultimate, balanced)."""

    @abstractmethod
    def get_service_status(self, name: str) -> dict[str, str]:
        """Consulta estado (RUNNING/STOPPED) y tipo de inicio de un servicio."""

    @abstractmethod
    def set_service_startup(self, name: str, mode: str) -> bool:
        """Cambia el tipo de inicio de un servicio (auto, manual, disabled)."""

    @abstractmethod
    def control_service(self, name: str, action: str) -> bool:
        """Inicia o detiene un servicio (start, stop)."""

    @abstractmethod
    def read_registry_value(self, root: str, subkey: str, name: str) -> tuple[Any, str] | None:
        """Lee un valor de configuracion/registro devolviendo (valor, tipo) o None."""

    @abstractmethod
    def write_registry_value(
        self, root: str, subkey: str, name: str, value: Any, reg_type: str = "REG_DWORD"
    ) -> bool:
        """Escribe un valor de configuracion/registro."""

    @abstractmethod
    def delete_registry_value(self, root: str, subkey: str, name: str) -> bool:
        """Elimina un valor de configuracion/registro si existe."""

    @abstractmethod
    def trim_memory(self) -> dict[str, Any]:
        """Libera memoria de trabajo/cache inactiva cuando el SO lo permite."""

    @abstractmethod
    def list_driver_packages(self) -> list[DriverPackageInfo]:
        """Lista paquetes de drivers registrados en el sistema."""

    @abstractmethod
    def remove_driver_package(self, published_name: str, force: bool = False) -> bool:
        """Elimina un paquete de driver obsoleto del almacen del sistema."""

    @abstractmethod
    def run_gpu_cli(self, args: list[str]) -> tuple[int, str, str]:
        """Ejecuta la utilidad CLI oficial de GPU (ej. nvidia-smi) de forma segura."""

    @abstractmethod
    def list_processes(self) -> list[dict[str, Any]]:
        """Lista procesos en ejecucion con nombre, pid y memoria aproximada en MB."""

    @abstractmethod
    def terminate_process(self, process_name: str) -> bool:
        """Finaliza un proceso auxiliar por nombre de ejecutable."""

    @abstractmethod
    def list_installed_apps(self) -> list[dict[str, str]]:
        """Lista aplicaciones instaladas (nombre, fabricante, ruta de instalacion)."""

    @abstractmethod
    def list_appx_packages(self) -> list[dict[str, str]]:
        """Lista paquetes UWP/AppX instalados en el usuario."""

    @abstractmethod
    def remove_appx_package(self, package_full_name: str, deprovision: bool = False) -> bool:
        """Desinstala un paquete UWP/AppX (y opcionalmente lo desaprovisiona)."""

    @abstractmethod
    def shutdown_wsl(self) -> bool:
        """Apaga instancias WSL2 inactivas para liberar RAM reservada (vmmem)."""
