"""Backend simulado en memoria para pruebas seguras sin modificar el SO anfitrion."""

from __future__ import annotations

from typing import Any

from optimizerso.backends.base import PlatformBackend
from optimizerso.models import DriverPackageInfo, GpuInfo, HardwareProfile, OSKind


class FakePlatformBackend(PlatformBackend):
    """Implementacion en memoria de PlatformBackend para testing."""

    os_kind = OSKind.WINDOWS

    def __init__(self) -> None:
        self.admin = True
        self.active_power_plan = "381b4222-f694-41f0-9685-ff5bb260df2e (Balanced)"
        self.registry: dict[tuple[str, str, str], tuple[Any, str]] = {}
        self.services: dict[str, dict[str, str]] = {
            "DiagTrack": {"state": "RUNNING", "startup": "auto"},
            "dmwappushservice": {"state": "STOPPED", "startup": "manual"},
            "SysMain": {"state": "RUNNING", "startup": "auto"},
            "esrv_svc": {"state": "RUNNING", "startup": "auto"},
            "Fax": {"state": "STOPPED", "startup": "manual"},
        }
        self.drivers: list[DriverPackageInfo] = [
            DriverPackageInfo(
                published_name="oem10.inf",
                original_name="nv_dispig.inf",
                provider="NVIDIA",
                class_name="Display adapters",
                driver_version="31.0.15.5186",
                is_gpu=True,
            ),
            DriverPackageInfo(
                published_name="oem14.inf",
                original_name="nv_dispig.inf",
                provider="NVIDIA",
                class_name="Display adapters",
                driver_version="32.0.15.6636",
                is_gpu=True,
            ),
        ]
        self.removed_drivers: list[str] = []
        self.gpu_cli_calls: list[list[str]] = []
        self.trimmed = False
        self.processes: list[dict[str, Any]] = [
            {"name": "steam.exe", "pid": 1001, "memory_mb": 120.0},
            {"name": "GameOverlayUI.exe", "pid": 1002, "memory_mb": 85.5},
            {"name": "EpicWebHelper.exe", "pid": 1003, "memory_mb": 210.0},
            {"name": "steamwebhelper.exe", "pid": 1004, "memory_mb": 450.0},
        ]
        self.terminated_processes: list[str] = []

    def is_admin(self) -> bool:
        return self.admin

    def detect_hardware(self) -> HardwareProfile:
        return HardwareProfile(
            os_kind=OSKind.WINDOWS,
            os_version="Windows-11-Test",
            architecture="AMD64",
            cpu_name="Test CPU",
            cpu_cores=8,
            ram_total_mb=32768,
            ram_available_mb=16384,
            is_admin=self.admin,
            gpus=[
                GpuInfo(
                    name="NVIDIA GeForce RTX 4090",
                    vendor="nvidia",
                    vram_mb=24576,
                    driver_version="566.36",
                )
            ],
            active_power_plan=self.active_power_plan,
        )

    def get_active_power_plan(self) -> str:
        return self.active_power_plan

    def set_power_plan(self, identifier: str) -> bool:
        self.active_power_plan = identifier
        return True

    def get_service_status(self, name: str) -> dict[str, str]:
        return dict(self.services.get(name, {"state": "UNKNOWN", "startup": "unknown"}))

    def set_service_startup(self, name: str, mode: str) -> bool:
        if name not in self.services:
            return False
        self.services[name]["startup"] = mode
        return True

    def control_service(self, name: str, action: str) -> bool:
        if name not in self.services:
            return False
        self.services[name]["state"] = "STOPPED" if action == "stop" else "RUNNING"
        return True

    def read_registry_value(self, root: str, subkey: str, name: str) -> tuple[Any, str] | None:
        return self.registry.get((root.upper(), subkey, name))

    def write_registry_value(
        self, root: str, subkey: str, name: str, value: Any, reg_type: str = "REG_DWORD"
    ) -> bool:
        self.registry[(root.upper(), subkey, name)] = (value, reg_type)
        return True

    def delete_registry_value(self, root: str, subkey: str, name: str) -> bool:
        self.registry.pop((root.upper(), subkey, name), None)
        return True

    def trim_memory(self) -> dict[str, Any]:
        self.trimmed = True
        return {"before_available_mb": 16384, "after_available_mb": 17000, "reclaimed_mb": 616}

    def list_driver_packages(self) -> list[DriverPackageInfo]:
        return list(self.drivers)

    def remove_driver_package(self, published_name: str, force: bool = False) -> bool:
        self.removed_drivers.append(published_name)
        self.drivers = [d for d in self.drivers if d.published_name != published_name]
        return True

    def run_gpu_cli(self, args: list[str]) -> tuple[int, str, str]:
        self.gpu_cli_calls.append(args)
        return 0, "Enabled persistence mode", ""

    def list_processes(self) -> list[dict[str, Any]]:
        return list(self.processes)

    def terminate_process(self, process_name: str) -> bool:
        self.terminated_processes.append(process_name)
        self.processes = [
            p for p in self.processes if p["name"].lower() != process_name.lower()
        ]
        return True

    def list_installed_apps(self) -> list[dict[str, str]]:
        return [
            {
                "name": "Valve Steam",
                "publisher": "Valve Corporation",
                "install_location": r"C:\Program Files (x86)\Steam",
            },
            {
                "name": "7-Zip 24.08",
                "publisher": "Igor Pavlov",
                "install_location": r"C:\Program Files\7-Zip",
            },
        ]

    def list_appx_packages(self) -> list[dict[str, str]]:
        if not hasattr(self, "appx_packages"):
            self.appx_packages = [
                {
                    "name": "Microsoft.BingNews",
                    "full_name": "Microsoft.BingNews_4.55.62231.0_x64__8wekyb3d8bbwe",
                    "non_removable": "False",
                },
                {
                    "name": "Microsoft.Copilot",
                    "full_name": "Microsoft.Copilot_1.0.0.0_x64__8wekyb3d8bbwe",
                    "non_removable": "False",
                },
                {
                    "name": "Microsoft.WindowsStore",
                    "full_name": "Microsoft.WindowsStore_22401.0_x64__8wekyb3d8bbwe",
                    "non_removable": "False",
                },
            ]
        return list(self.appx_packages)

    def remove_appx_package(self, package_full_name: str, deprovision: bool = False) -> bool:
        pkgs = self.list_appx_packages()
        self.appx_packages = [p for p in pkgs if p["full_name"] != package_full_name]
        return len(self.appx_packages) < len(pkgs)

    def shutdown_wsl(self) -> bool:
        self.wsl_shutdown_called = True
        return True
