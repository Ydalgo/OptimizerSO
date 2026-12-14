"""Backend de plataforma para Windows 10/11."""

from __future__ import annotations

import ctypes
import json
import os
import platform
import re
import shutil
import subprocess
from typing import Any

from optimizerso.backends.base import PlatformBackend
from optimizerso.models import DriverPackageInfo, GpuInfo, HardwareProfile, OSKind

POWER_PLAN_ALIASES: dict[str, str] = {
    "balanced": "381b4222-f694-41f0-9685-ff5bb260df2e",
    "high": "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c",
    "ultimate": "e9a42b02-d5df-448d-aa00-03f14749eb61",
}


class _MemoryStatusEx(ctypes.Structure):
    _fields_ = [
        ("dwLength", ctypes.c_ulong),
        ("dwMemoryLoad", ctypes.c_ulong),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


class WindowsBackend(PlatformBackend):
    """Implementacion real de PlatformBackend para sistemas Windows."""

    os_kind = OSKind.WINDOWS

    def _run(self, cmd: list[str], timeout: int = 20) -> tuple[int, str, str]:
        try:
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout,
                shell=False,
            )
            return proc.returncode, proc.stdout.strip(), proc.stderr.strip()
        except (OSError, subprocess.SubprocessError) as exc:
            return 1, "", str(exc)

    def is_admin(self) -> bool:
        try:
            return bool(ctypes.windll.shell32.IsUserAnAdmin())  # type: ignore[attr-defined]
        except Exception:
            return False

    def _get_memory_mb(self) -> tuple[int, int]:
        try:
            stat = _MemoryStatusEx()
            stat.dwLength = ctypes.sizeof(_MemoryStatusEx)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat))  # type: ignore[attr-defined]
            total_mb = int(stat.ullTotalPhys // (1024 * 1024))
            avail_mb = int(stat.ullAvailPhys // (1024 * 1024))
            return total_mb, avail_mb
        except Exception:
            return 0, 0

    def _get_cpu_name(self) -> str:
        val = self.read_registry_value(
            "HKLM", r"HARDWARE\DESCRIPTION\System\CentralProcessor\0", "ProcessorNameString"
        )
        if val and isinstance(val[0], str):
            return val[0].strip()
        return platform.processor() or "Unknown CPU"

    def _detect_gpus(self) -> list[GpuInfo]:
        gpus: list[GpuInfo] = []
        nvidia_vram_by_name: dict[str, tuple[int, str, str]] = {}

        code, out, _ = self.run_gpu_cli(
            [
                "--query-gpu=name,memory.total,driver_version,pci.bus_id",
                "--format=csv,noheader,nounits",
            ]
        )
        if code == 0 and out:
            for line in out.splitlines():
                parts = [p.strip() for p in line.split(",")]
                if len(parts) >= 4:
                    try:
                        vram = int(float(parts[1]))
                    except ValueError:
                        vram = 0
                    nvidia_vram_by_name[parts[0].lower()] = (vram, parts[2], parts[3])

        ps_cmd = [
            "powershell",
            "-NoProfile",
            "-Command",
            "Get-CimInstance Win32_VideoController | "
            "Select-Object Name,AdapterRAM,DriverVersion,PNPDeviceID | ConvertTo-Json -Compress",
        ]
        code, out, _ = self._run(ps_cmd, timeout=15)
        if code == 0 and out:
            try:
                raw = json.loads(out)
                items = raw if isinstance(raw, list) else [raw]
                for item in items:
                    name = str(item.get("Name") or "Unknown GPU")
                    low = name.lower()
                    if "nvidia" in low:
                        vendor = "nvidia"
                    elif "amd" in low or "radeon" in low:
                        vendor = "amd"
                    elif "intel" in low:
                        vendor = "intel"
                    else:
                        vendor = "unknown"

                    adapter_ram = item.get("AdapterRAM") or 0
                    vram_mb = int(adapter_ram) // (1024 * 1024) if adapter_ram else 0
                    driver_ver = str(item.get("DriverVersion") or "")
                    bus_info = ""

                    for nv_name, (nv_vram, nv_drv, nv_bus) in nvidia_vram_by_name.items():
                        if nv_name in low or low in nv_name:
                            vram_mb = nv_vram or vram_mb
                            driver_ver = nv_drv or driver_ver
                            bus_info = nv_bus
                            break

                    gpus.append(
                        GpuInfo(
                            name=name,
                            vendor=vendor,
                            vram_mb=vram_mb,
                            driver_version=driver_ver,
                            pnp_device_id=str(item.get("PNPDeviceID") or ""),
                            bus_info=bus_info,
                        )
                    )
            except json.JSONDecodeError:
                pass

        if not gpus and nvidia_vram_by_name:
            for nv_name, (nv_vram, nv_drv, nv_bus) in nvidia_vram_by_name.items():
                gpus.append(
                    GpuInfo(
                        name=nv_name.upper(),
                        vendor="nvidia",
                        vram_mb=nv_vram,
                        driver_version=nv_drv,
                        bus_info=nv_bus,
                    )
                )

        if not gpus:
            # Fallback rapido via registro (sin depender de WMI/CIM)
            class_base = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"
            for idx in ("0000", "0001", "0002"):
                sub = rf"{class_base}\{idx}"
                desc = self.read_registry_value("HKLM", sub, "DriverDesc")
                if not desc:
                    continue
                name = str(desc[0])
                low = name.lower()
                vendor = (
                    "nvidia" if "nvidia" in low
                    else "amd" if ("amd" in low or "radeon" in low)
                    else "intel" if "intel" in low
                    else "unknown"
                )
                drv = self.read_registry_value("HKLM", sub, "DriverVersion")
                gpus.append(
                    GpuInfo(
                        name=name,
                        vendor=vendor,
                        driver_version=str(drv[0]) if drv else "",
                    )
                )
        return gpus

    def detect_hardware(self) -> HardwareProfile:
        total_mb, avail_mb = self._get_memory_mb()
        return HardwareProfile(
            os_kind=OSKind.WINDOWS,
            os_version=platform.platform(),
            architecture=platform.machine(),
            cpu_name=self._get_cpu_name(),
            cpu_cores=os.cpu_count() or 1,
            ram_total_mb=total_mb,
            ram_available_mb=avail_mb,
            is_admin=self.is_admin(),
            gpus=self._detect_gpus(),
            active_power_plan=self.get_active_power_plan(),
        )

    def get_active_power_plan(self) -> str:
        code, out, _ = self._run(["powercfg", "/getactivescheme"])
        if code != 0 or not out:
            return ""
        match = re.search(r"([0-9a-fA-F-]{36})\s*\(([^)]+)\)", out)
        if match:
            return f"{match.group(1)} ({match.group(2)})"
        return out

    def set_power_plan(self, identifier: str) -> bool:
        guid = POWER_PLAN_ALIASES.get(identifier.lower(), identifier)
        # Extraer GUID si viene en formato "GUID (Nombre)"
        m = re.search(r"([0-9a-fA-F-]{36})", guid)
        if m:
            guid = m.group(1)

        code, _, _ = self._run(["powercfg", "/setactive", guid])
        if code == 0:
            return True

        # Si ultimate no existe aun, intentar duplicar esquema y reintentar o caer a high
        if identifier.lower() == "ultimate":
            self._run(["powercfg", "-duplicatescheme", POWER_PLAN_ALIASES["ultimate"]])
            code, _, _ = self._run(["powercfg", "/setactive", POWER_PLAN_ALIASES["ultimate"]])
            if code == 0:
                return True
            code, _, _ = self._run(["powercfg", "/setactive", POWER_PLAN_ALIASES["high"]])
            return code == 0
        return False

    def get_service_status(self, name: str) -> dict[str, str]:
        code_q, out_q, _ = self._run(["sc", "query", name])
        state = "UNKNOWN"
        if code_q == 0:
            if "RUNNING" in out_q:
                state = "RUNNING"
            elif "STOPPED" in out_q:
                state = "STOPPED"
            elif "PAUSED" in out_q:
                state = "PAUSED"

        code_c, out_c, _ = self._run(["sc", "qc", name])
        startup = "unknown"
        if code_c == 0:
            if "DISABLED" in out_c:
                startup = "disabled"
            elif "DEMAND_START" in out_c:
                startup = "manual"
            elif "AUTO_START" in out_c:
                startup = "auto"

        return {"name": name, "state": state, "startup": startup}

    def set_service_startup(self, name: str, mode: str) -> bool:
        mapping = {"auto": "auto", "manual": "demand", "disabled": "disabled"}
        sc_mode = mapping.get(mode.lower())
        if not sc_mode:
            return False
        code, _, _ = self._run(["sc", "config", name, "start=", sc_mode])
        return code == 0

    def control_service(self, name: str, action: str) -> bool:
        if action.lower() not in {"start", "stop"}:
            return False
        code, _, _ = self._run(["sc", action.lower(), name])
        return code == 0

    def _winreg_root(self, root: str) -> Any:
        import winreg

        roots = {
            "HKLM": winreg.HKEY_LOCAL_MACHINE,
            "HKCU": winreg.HKEY_CURRENT_USER,
            "HKCR": winreg.HKEY_CLASSES_ROOT,
        }
        return roots[root.upper()]

    def read_registry_value(self, root: str, subkey: str, name: str) -> tuple[Any, str] | None:
        import winreg

        try:
            hroot = self._winreg_root(root)
            with winreg.OpenKey(hroot, subkey, 0, winreg.KEY_READ) as key:
                val, reg_type = winreg.QueryValueEx(key, name)
                type_map = {
                    winreg.REG_DWORD: "REG_DWORD",
                    winreg.REG_SZ: "REG_SZ",
                    winreg.REG_EXPAND_SZ: "REG_EXPAND_SZ",
                    winreg.REG_QWORD: "REG_QWORD",
                }
                return val, type_map.get(reg_type, "REG_SZ")
        except OSError:
            return None

    def write_registry_value(
        self, root: str, subkey: str, name: str, value: Any, reg_type: str = "REG_DWORD"
    ) -> bool:
        import winreg

        type_map = {
            "REG_DWORD": winreg.REG_DWORD,
            "REG_SZ": winreg.REG_SZ,
            "REG_EXPAND_SZ": winreg.REG_EXPAND_SZ,
            "REG_QWORD": winreg.REG_QWORD,
        }
        try:
            hroot = self._winreg_root(root)
            with winreg.CreateKeyEx(hroot, subkey, 0, winreg.KEY_SET_VALUE) as key:
                winreg.SetValueEx(key, name, 0, type_map.get(reg_type, winreg.REG_DWORD), value)
            return True
        except OSError:
            return False

    def delete_registry_value(self, root: str, subkey: str, name: str) -> bool:
        import winreg

        try:
            hroot = self._winreg_root(root)
            with winreg.OpenKey(hroot, subkey, 0, winreg.KEY_SET_VALUE) as key:
                winreg.DeleteValue(key, name)
            return True
        except FileNotFoundError:
            return True
        except OSError:
            return False

    def trim_memory(self) -> dict[str, Any]:
        _, before_mb = self._get_memory_mb()
        trimmed_processes = 0
        try:
            ps_cmd = [
                "powershell",
                "-NoProfile",
                "-Command",
                "$sig='[DllImport(\"psapi.dll\")] public static extern bool EmptyWorkingSet(IntPtr hProcess);';"
                "$t=Add-Type -MemberDefinition $sig -Name 'MemTrim' -Namespace 'Win32' -PassThru;"
                "$c=0; Get-Process | ForEach-Object { try { if ($t::EmptyWorkingSet($_.Handle)) { $c++ } } catch {} }; $c",
            ]
            code, out, _ = self._run(ps_cmd, timeout=25)
            if code == 0 and out.isdigit():
                trimmed_processes = int(out)
        except Exception:
            pass
        _, after_mb = self._get_memory_mb()
        return {
            "before_available_mb": before_mb,
            "after_available_mb": after_mb,
            "reclaimed_mb": max(0, after_mb - before_mb),
            "trimmed_processes": trimmed_processes,
        }

    def list_driver_packages(self) -> list[DriverPackageInfo]:
        code, out, _ = self._run(["pnputil", "/enum-drivers"], timeout=30)
        if code != 0 or not out:
            return []

        packages: list[DriverPackageInfo] = []
        current: dict[str, str] = {}

        def flush_block() -> None:
            pub = current.get("published_name", "")
            if not pub:
                return
            cls = current.get("class_name", "")
            prov = current.get("provider", "")
            is_gpu = (
                "display" in cls.lower()
                or "nvidia" in prov.lower()
                or "amd" in prov.lower()
                or "radeon" in prov.lower()
            )
            packages.append(
                DriverPackageInfo(
                    published_name=pub,
                    original_name=current.get("original_name", ""),
                    provider=prov,
                    class_name=cls,
                    driver_version=current.get("driver_version", ""),
                    signer=current.get("signer", ""),
                    is_gpu=is_gpu,
                )
            )

        for raw_line in out.splitlines():
            line = raw_line.strip()
            if not line:
                flush_block()
                current = {}
                continue
            if ":" not in line:
                continue
            k, v = [p.strip() for p in line.split(":", 1)]
            kl = k.lower()
            if "published name" in kl or "nombre publicado" in kl:
                current["published_name"] = v
            elif "original name" in kl or "nombre original" in kl:
                current["original_name"] = v
            elif "provider name" in kl or "nombre del proveedor" in kl:
                current["provider"] = v
            elif "class name" in kl or "nombre de clase" in kl:
                current["class_name"] = v
            elif "driver version" in kl or "versión del controlador" in kl or "version del controlador" in kl:
                current["driver_version"] = v
            elif "signer name" in kl or "nombre del firmante" in kl:
                current["signer"] = v

        flush_block()
        return packages

    def remove_driver_package(self, published_name: str, force: bool = False) -> bool:
        if not re.fullmatch(r"oem\d+\.inf", published_name.lower()):
            return False
        cmd = ["pnputil", "/delete-driver", published_name]
        if force:
            cmd.append("/force")
        code, _, _ = self._run(cmd, timeout=30)
        return code == 0

    def _find_nvidia_smi(self) -> str | None:
        found = shutil.which("nvidia-smi")
        if found:
            return found
        candidates = [
            r"C:\Windows\System32\nvidia-smi.exe",
            r"C:\Program Files\NVIDIA Corporation\NVSMI\nvidia-smi.exe",
        ]
        for cand in candidates:
            if os.path.exists(cand):
                return cand
        return None

    def run_gpu_cli(self, args: list[str]) -> tuple[int, str, str]:
        exe = self._find_nvidia_smi()
        if not exe:
            return 1, "", "nvidia-smi no encontrado en el sistema"
        return self._run([exe, *args], timeout=15)

    def list_processes(self) -> list[dict[str, Any]]:
        import csv
        import io

        code, out, _ = self._run(["tasklist", "/FO", "CSV", "/NH"], timeout=15)
        if code != 0 or not out:
            return []

        processes: list[dict[str, Any]] = []
        reader = csv.reader(io.StringIO(out))
        for row in reader:
            if len(row) < 5:
                continue
            name = row[0].strip()
            try:
                pid = int(row[1].strip())
            except ValueError:
                pid = 0
            # Memoria viene en formato ej. "123.456 KB" o "123,456 K"
            digits = re.sub(r"[^\d]", "", row[4])
            mem_kb = int(digits) if digits else 0
            processes.append(
                {
                    "name": name,
                    "pid": pid,
                    "memory_mb": round(mem_kb / 1024.0, 2),
                }
            )
        return processes

    def terminate_process(self, process_name: str) -> bool:
        if not re.fullmatch(r"[A-Za-z0-9_.\-]+", process_name):
            return False
        code, _, _ = self._run(["taskkill", "/F", "/IM", process_name], timeout=15)
        return code == 0

    def list_installed_apps(self) -> list[dict[str, str]]:
        import winreg

        uninstall_paths = [
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
            (
                winreg.HKEY_LOCAL_MACHINE,
                r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall",
            ),
            (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
        ]
        apps: list[dict[str, str]] = []
        for root, subkey in uninstall_paths:
            try:
                with winreg.OpenKey(root, subkey, 0, winreg.KEY_READ) as key:
                    count, _, _ = winreg.QueryInfoKey(key)
                    for idx in range(count):
                        try:
                            child_name = winreg.EnumKey(key, idx)
                            with winreg.OpenKey(key, child_name, 0, winreg.KEY_READ) as app_key:
                                def _read_str(val_name: str) -> str:
                                    try:
                                        v, _ = winreg.QueryValueEx(app_key, val_name)
                                        return str(v).strip()
                                    except OSError:
                                        return ""

                                display = _read_str("DisplayName")
                                if not display:
                                    continue
                                apps.append(
                                    {
                                        "name": display,
                                        "publisher": _read_str("Publisher"),
                                        "install_location": _read_str("InstallLocation"),
                                    }
                                )
                        except OSError:
                            continue
            except OSError:
                continue
        return apps

    def list_appx_packages(self) -> list[dict[str, str]]:
        ps_cmd = [
            "powershell",
            "-NoProfile",
            "-Command",
            "Get-AppxPackage | Select-Object Name,PackageFullName,NonRemovable | ConvertTo-Json -Compress",
        ]
        code, out, _ = self._run(ps_cmd, timeout=25)
        if code != 0 or not out:
            return []
        try:
            raw = json.loads(out)
            items = raw if isinstance(raw, list) else [raw]
            return [
                {
                    "name": str(i.get("Name") or ""),
                    "full_name": str(i.get("PackageFullName") or ""),
                    "non_removable": str(bool(i.get("NonRemovable", False))),
                }
                for i in items
                if i.get("Name")
            ]
        except json.JSONDecodeError:
            return []

    def remove_appx_package(self, package_full_name: str, deprovision: bool = False) -> bool:
        if not re.fullmatch(r"[A-Za-z0-9._~\-]+", package_full_name):
            return False
        ps_cmd = [
            "powershell",
            "-NoProfile",
            "-Command",
            f"Remove-AppxPackage -Package '{package_full_name}' -ErrorAction Stop",
        ]
        code, _, _ = self._run(ps_cmd, timeout=30)
        if code == 0 and deprovision:
            family_prefix = package_full_name.split("_", 1)[0]
            self._run(
                [
                    "powershell",
                    "-NoProfile",
                    "-Command",
                    f"Get-AppxProvisionedPackage -Online | Where-Object {{ $_.DisplayName -eq '{family_prefix}' }} | Remove-AppxProvisionedPackage -Online -ErrorAction SilentlyContinue",
                ],
                timeout=30,
            )
        return code == 0

    def shutdown_wsl(self) -> bool:
        if not shutil.which("wsl"):
            return False
        code, _, _ = self._run(["wsl", "--shutdown"], timeout=20)
        return code == 0
