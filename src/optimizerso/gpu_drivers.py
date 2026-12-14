"""Optimizacion de drivers, limpieza de DriverStore y ajuste GPU para cargas de IA."""

from __future__ import annotations

import re
from collections import defaultdict
from typing import Any

from optimizerso.backends.base import PlatformBackend
from optimizerso.models import DriverPackageInfo, TweakChange
from optimizerso.snapshot import SnapshotManager

GRAPHICS_DRIVERS_KEY = r"SYSTEM\CurrentControlSet\Control\GraphicsDrivers"
DISPLAY_CLASS_KEY = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"


def parse_version_tuple(version: str) -> tuple[int, ...]:
    """Convierte una cadena de version (ej. 31.0.15.5186) en tupla comparable."""
    nums = [int(x) for x in re.findall(r"\d+", version or "")]
    return tuple(nums) if nums else (0,)


class GpuDriverOptimizer:
    """Gestiona ajustes de drivers de GPU para IA y auditoria de DriverStore."""

    def __init__(
        self,
        backend: PlatformBackend,
        snapshot_manager: SnapshotManager,
    ) -> None:
        self.backend = backend
        self.snapshot_manager = snapshot_manager

    def inspect_gpu_tuning(self) -> dict[str, Any]:
        """Inspecciona el estado actual de HAGS, TDR y GPUs detectadas."""
        hw = self.backend.detect_hardware()
        hags = self.backend.read_registry_value("HKLM", GRAPHICS_DRIVERS_KEY, "HwSchMode")
        tdr_delay = self.backend.read_registry_value("HKLM", GRAPHICS_DRIVERS_KEY, "TdrDelay")
        tdr_ddi = self.backend.read_registry_value("HKLM", GRAPHICS_DRIVERS_KEY, "TdrDdiDelay")

        return {
            "gpus": [
                {
                    "name": g.name,
                    "vendor": g.vendor,
                    "vram_mb": g.vram_mb,
                    "driver_version": g.driver_version,
                }
                for g in hw.gpus
            ],
            "hags_mode": hags[0] if hags else None,
            "tdr_delay_sec": tdr_delay[0] if tdr_delay else 2,
            "tdr_ddi_delay_sec": tdr_ddi[0] if tdr_ddi else 5,
        }

    def apply_ai_gpu_profile(
        self,
        tdr_seconds: int = 30,
        enable_hags: bool = True,
        nvidia_persistence: bool = False,
        dry_run: bool = True,
    ) -> dict[str, Any]:
        """Aplica parametros de driver/GPU orientados a cargas de IA (LLM, CUDA, difusion).

        - Aumenta TdrDelay/TdrDdiDelay para evitar reinicios de driver en kernels largos.
        - Activa Hardware-Accelerated GPU Scheduling (HwSchMode=2) si se solicita.
        - Opcionalmente activa persistence mode en NVIDIA via nvidia-smi.
        """
        if tdr_seconds < 2 or tdr_seconds > 300:
            raise ValueError("tdr_seconds debe estar entre 2 y 300 segundos.")

        hw = self.backend.detect_hardware()
        changes: list[TweakChange] = []
        applied: list[dict[str, Any]] = []

        reg_targets: list[tuple[str, Any, str]] = [
            ("TdrDelay", tdr_seconds, "REG_DWORD"),
            ("TdrDdiDelay", tdr_seconds, "REG_DWORD"),
        ]
        if enable_hags:
            reg_targets.append(("HwSchMode", 2, "REG_DWORD"))

        for name, target_val, reg_type in reg_targets:
            prev = self.backend.read_registry_value("HKLM", GRAPHICS_DRIVERS_KEY, name)
            prev_val = prev[0] if prev else None
            ok = True
            if not dry_run:
                ok = self.backend.write_registry_value(
                    "HKLM", GRAPHICS_DRIVERS_KEY, name, target_val, reg_type
                )
            if ok:
                changes.append(
                    TweakChange(
                        kind="registry",
                        target=GRAPHICS_DRIVERS_KEY,
                        key=name,
                        previous_value=prev_val,
                        new_value=target_val,
                        metadata={"root": "HKLM", "reg_type": reg_type},
                    )
                )
            applied.append(
                {
                    "parameter": name,
                    "previous": prev_val,
                    "new": target_val,
                    "status": "dry-run" if dry_run else ("applied" if ok else "failed"),
                }
            )

        # Ajuste especifico NVIDIA via CLI oficial si hay GPU NVIDIA
        has_nvidia = any(g.vendor == "nvidia" for g in hw.gpus)
        if has_nvidia and nvidia_persistence:
            if dry_run:
                applied.append(
                    {
                        "parameter": "nvidia_persistence_mode",
                        "previous": "unknown",
                        "new": 1,
                        "status": "dry-run",
                    }
                )
            else:
                code, out, err = self.backend.run_gpu_cli(["-pm", "1"])
                if code == 0:
                    changes.append(
                        TweakChange(
                            kind="gpu_cli",
                            target="nvidia-smi",
                            key="persistence_mode",
                            previous_value=0,
                            new_value=1,
                            metadata={"restore_args": ["-pm", "0"]},
                        )
                    )
                applied.append(
                    {
                        "parameter": "nvidia_persistence_mode",
                        "previous": "unknown",
                        "new": 1,
                        "status": "applied" if code == 0 else f"skipped: {err or out}",
                    }
                )

        # Ajuste especifico AMD: desactivar ULPS en subclave 0000 si existe
        has_amd = any(g.vendor == "amd" for g in hw.gpus)
        if has_amd:
            subkey = rf"{DISPLAY_CLASS_KEY}\0000"
            prev_ulps = self.backend.read_registry_value("HKLM", subkey, "EnableUlps")
            if prev_ulps is not None:
                ok = True
                if not dry_run:
                    ok = self.backend.write_registry_value("HKLM", subkey, "EnableUlps", 0, "REG_DWORD")
                if ok:
                    changes.append(
                        TweakChange(
                            kind="registry",
                            target=subkey,
                            key="EnableUlps",
                            previous_value=prev_ulps[0],
                            new_value=0,
                            metadata={"root": "HKLM", "reg_type": "REG_DWORD"},
                        )
                    )
                applied.append(
                    {
                        "parameter": "AMD_EnableUlps",
                        "previous": prev_ulps[0],
                        "new": 0,
                        "status": "dry-run" if dry_run else ("applied" if ok else "failed"),
                    }
                )

        snapshot_id = None
        if changes and not dry_run:
            snap = self.snapshot_manager.create_snapshot(
                operation="gpu_ai_profile",
                os_kind=self.backend.os_kind.value,
                changes=changes,
            )
            snapshot_id = snap.snapshot_id

        return {
            "dry_run": dry_run,
            "snapshot_id": snapshot_id,
            "reboot_recommended": not dry_run and any(
                item["status"] == "applied" and item["parameter"] in {"TdrDelay", "HwSchMode"}
                for item in applied
            ),
            "changes": applied,
        }

    def audit_drivers(self, gpu_only: bool = True) -> dict[str, Any]:
        """Detecta paquetes de drivers duplicados/antiguos en el DriverStore."""
        packages = self.backend.list_driver_packages()
        if gpu_only:
            packages = [p for p in packages if p.is_gpu]

        grouped: dict[tuple[str, str], list[DriverPackageInfo]] = defaultdict(list)
        for pkg in packages:
            key = (pkg.provider.lower(), pkg.original_name.lower() or pkg.class_name.lower())
            grouped[key].append(pkg)

        keep: list[dict[str, str]] = []
        obsolete_candidates: list[dict[str, str]] = []

        for _, group in grouped.items():
            ordered = sorted(
                group,
                key=lambda p: parse_version_tuple(p.driver_version),
                reverse=True,
            )
            newest = ordered[0]
            keep.append(
                {
                    "published_name": newest.published_name,
                    "original_name": newest.original_name,
                    "provider": newest.provider,
                    "version": newest.driver_version,
                }
            )
            for old in ordered[1:]:
                obsolete_candidates.append(
                    {
                        "published_name": old.published_name,
                        "original_name": old.original_name,
                        "provider": old.provider,
                        "version": old.driver_version,
                    }
                )

        return {
            "total_inspected": len(packages),
            "keep": keep,
            "obsolete_candidates": obsolete_candidates,
        }

    def clean_old_gpu_drivers(self, dry_run: bool = True) -> dict[str, Any]:
        """Elimina versiones antiguas duplicadas de drivers de GPU del DriverStore."""
        audit = self.audit_drivers(gpu_only=True)
        removed: list[dict[str, str]] = []

        for cand in audit["obsolete_candidates"]:
            pub = cand["published_name"]
            if dry_run:
                removed.append({**cand, "status": "dry-run"})
            else:
                ok = self.backend.remove_driver_package(pub, force=False)
                removed.append({**cand, "status": "removed" if ok else "failed_or_in_use"})

        return {
            "dry_run": dry_run,
            "candidates_found": len(audit["obsolete_candidates"]),
            "results": removed,
        }
