"""Stub de backend para Linux (planificado para Fase 2)."""

from __future__ import annotations

from typing import Any

from optimizerso.backends.base import PlatformBackend
from optimizerso.models import DriverPackageInfo, HardwareProfile, OSKind


class LinuxBackend(PlatformBackend):
    """Backend futuro para distribuciones Linux (systemd, sysfs, nvidia-smi/rocm)."""

    os_kind = OSKind.LINUX

    def is_admin(self) -> bool:
        import os

        return getattr(os, "geteuid", lambda: 1)() == 0

    def detect_hardware(self) -> HardwareProfile:
        raise NotImplementedError(
            "LinuxBackend esta planificado para la Fase 2. Consulta docs/IDEAS/PLANIFICADAS/."
        )

    def get_active_power_plan(self) -> str:
        raise NotImplementedError("LinuxBackend planificado para Fase 2.")

    def set_power_plan(self, identifier: str) -> bool:
        raise NotImplementedError("LinuxBackend planificado para Fase 2.")

    def get_service_status(self, name: str) -> dict[str, str]:
        raise NotImplementedError("LinuxBackend planificado para Fase 2.")

    def set_service_startup(self, name: str, mode: str) -> bool:
        raise NotImplementedError("LinuxBackend planificado para Fase 2.")

    def control_service(self, name: str, action: str) -> bool:
        raise NotImplementedError("LinuxBackend planificado para Fase 2.")

    def read_registry_value(self, root: str, subkey: str, name: str) -> tuple[Any, str] | None:
        return None

    def write_registry_value(
        self, root: str, subkey: str, name: str, value: Any, reg_type: str = "REG_DWORD"
    ) -> bool:
        raise NotImplementedError("LinuxBackend planificado para Fase 2.")

    def delete_registry_value(self, root: str, subkey: str, name: str) -> bool:
        raise NotImplementedError("LinuxBackend planificado para Fase 2.")

    def trim_memory(self) -> dict[str, Any]:
        raise NotImplementedError("LinuxBackend planificado para Fase 2.")

    def list_driver_packages(self) -> list[DriverPackageInfo]:
        raise NotImplementedError("LinuxBackend planificado para Fase 2.")

    def remove_driver_package(self, published_name: str, force: bool = False) -> bool:
        raise NotImplementedError("LinuxBackend planificado para Fase 2.")

    def run_gpu_cli(self, args: list[str]) -> tuple[int, str, str]:
        raise NotImplementedError("LinuxBackend planificado para Fase 2.")

    def list_processes(self) -> list[dict[str, Any]]:
        raise NotImplementedError("LinuxBackend planificado para Fase 2.")

    def terminate_process(self, process_name: str) -> bool:
        raise NotImplementedError("LinuxBackend planificado para Fase 2.")

    def list_installed_apps(self) -> list[dict[str, str]]:
        raise NotImplementedError("LinuxBackend planificado para Fase 2.")

    def list_appx_packages(self) -> list[dict[str, str]]:
        return []

    def remove_appx_package(self, package_full_name: str, deprovision: bool = False) -> bool:
        raise NotImplementedError("LinuxBackend planificado para Fase 2.")

    def shutdown_wsl(self) -> bool:
        return False
