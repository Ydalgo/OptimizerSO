"""Deteccion y desactivacion de capas sociales y overlays en segundo plano."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from optimizerso.backends.base import PlatformBackend
from optimizerso.models import RiskLevel, TweakChange
from optimizerso.snapshot import SnapshotManager

RISK_ORDER = {
    RiskLevel.SAFE: 0,
    RiskLevel.MODERATE: 1,
    RiskLevel.AGGRESSIVE: 2,
}

GAMEDVR_KEY = r"SOFTWARE\Microsoft\Windows\CurrentVersion\GameDVR"
GAMECONFIG_KEY = r"System\GameConfigStore"
GAMEBAR_KEY = r"SOFTWARE\Microsoft\GameBar"


@dataclass(frozen=True)
class OverlayProcessRule:
    """Regla para un proceso auxiliar de overlay o capa social."""

    process_name: str
    platform: str
    risk: RiskLevel
    description: str


OVERLAY_PROCESS_RULES: list[OverlayProcessRule] = [
    OverlayProcessRule(
        process_name="GameOverlayUI.exe",
        platform="Steam",
        risk=RiskLevel.SAFE,
        description="Overlay social/chat de Steam dentro del juego (no cierra Steam ni el juego).",
    ),
    OverlayProcessRule(
        process_name="steamwebhelper.exe",
        platform="Steam",
        risk=RiskLevel.MODERATE,
        description="Procesos Chromium de tienda/amigos de Steam; consume mucha RAM en segundo plano.",
    ),
    OverlayProcessRule(
        process_name="EpicWebHelper.exe",
        platform="Epic Games",
        risk=RiskLevel.SAFE,
        description="Subproceso web/social de Epic Games Launcher.",
    ),
    OverlayProcessRule(
        process_name="EOSOverlayRenderer-Win64-Shipping.exe",
        platform="Epic Online Services",
        risk=RiskLevel.SAFE,
        description="Capa social/logros de Epic Online Services (64-bit).",
    ),
    OverlayProcessRule(
        process_name="EOSOverlayRenderer-Win32-Shipping.exe",
        platform="Epic Online Services",
        risk=RiskLevel.SAFE,
        description="Capa social/logros de Epic Online Services (32-bit).",
    ),
    OverlayProcessRule(
        process_name="GameBar.exe",
        platform="Xbox Game Bar",
        risk=RiskLevel.SAFE,
        description="Interfaz social y widgets de Xbox Game Bar.",
    ),
    OverlayProcessRule(
        process_name="GameBarPresenceWriter.exe",
        platform="Xbox Game Bar",
        risk=RiskLevel.SAFE,
        description="Servicio de presencia social de Xbox Game Bar.",
    ),
    OverlayProcessRule(
        process_name="NVIDIA Overlay.exe",
        platform="NVIDIA App",
        risk=RiskLevel.MODERATE,
        description="Overlay y captura en segundo plano de NVIDIA App / GeForce Experience.",
    ),
    OverlayProcessRule(
        process_name="nvsphelper64.exe",
        platform="NVIDIA App",
        risk=RiskLevel.MODERATE,
        description="Proceso auxiliar de ShadowPlay / overlay NVIDIA.",
    ),
]


class OverlayOptimizer:
    """Audita y reduce capas sociales/overlays que consumen RAM, CPU y VRAM."""

    def __init__(
        self,
        backend: PlatformBackend,
        snapshot_manager: SnapshotManager,
        rules: list[OverlayProcessRule] | None = None,
    ) -> None:
        self.backend = backend
        self.snapshot_manager = snapshot_manager
        self.rules = rules if rules is not None else OVERLAY_PROCESS_RULES

    def audit(self) -> dict[str, Any]:
        """Inspecciona procesos de overlays activos y estado de Game Bar / GameDVR."""
        running = self.backend.list_processes()
        by_name: dict[str, list[dict[str, Any]]] = {}
        for proc in running:
            by_name.setdefault(str(proc.get("name", "")).lower(), []).append(proc)

        active_overlays: list[dict[str, Any]] = []
        total_ram_mb = 0.0

        for rule in self.rules:
            matches = by_name.get(rule.process_name.lower(), [])
            if not matches:
                continue
            mem = round(sum(float(m.get("memory_mb", 0.0)) for m in matches), 2)
            total_ram_mb += mem
            active_overlays.append(
                {
                    "process_name": rule.process_name,
                    "platform": rule.platform,
                    "risk": rule.risk.value,
                    "instances": len(matches),
                    "memory_mb": mem,
                    "description": rule.description,
                }
            )

        app_cap = self.backend.read_registry_value("HKCU", GAMEDVR_KEY, "AppCaptureEnabled")
        dvr_en = self.backend.read_registry_value("HKCU", GAMECONFIG_KEY, "GameDVR_Enabled")

        return {
            "active_overlays": active_overlays,
            "total_overlay_ram_mb": round(total_ram_mb, 2),
            "gamedvr_app_capture": app_cap[0] if app_cap else None,
            "gamedvr_enabled": dvr_en[0] if dvr_en else None,
        }

    def optimize(
        self,
        stop_processes: bool = True,
        disable_gamedvr: bool = True,
        max_risk: RiskLevel = RiskLevel.SAFE,
        dry_run: bool = True,
    ) -> dict[str, Any]:
        """Desactiva GameDVR/GameBar en registro (reversible) y cierra overlays auxiliares."""
        changes: list[TweakChange] = []
        registry_actions: list[dict[str, Any]] = []
        process_actions: list[dict[str, Any]] = []

        if disable_gamedvr:
            reg_targets = [
                ("HKCU", GAMEDVR_KEY, "AppCaptureEnabled", 0),
                ("HKCU", GAMECONFIG_KEY, "GameDVR_Enabled", 0),
                ("HKCU", GAMEBAR_KEY, "ShowStartupPanel", 0),
                ("HKCU", GAMEBAR_KEY, "UseNexusForGameBarEnabled", 0),
            ]
            for root, subkey, name, target_val in reg_targets:
                prev = self.backend.read_registry_value(root, subkey, name)
                prev_val = prev[0] if prev else None
                ok = True
                if not dry_run:
                    ok = self.backend.write_registry_value(
                        root, subkey, name, target_val, "REG_DWORD"
                    )
                if ok:
                    changes.append(
                        TweakChange(
                            kind="registry",
                            target=subkey,
                            key=name,
                            previous_value=prev_val,
                            new_value=target_val,
                            metadata={"root": root, "reg_type": "REG_DWORD"},
                        )
                    )
                registry_actions.append(
                    {
                        "key": name,
                        "previous": prev_val,
                        "new": target_val,
                        "status": "dry-run" if dry_run else ("applied" if ok else "failed"),
                    }
                )

        if stop_processes:
            running_names = {
                str(p.get("name", "")).lower() for p in self.backend.list_processes()
            }
            for rule in self.rules:
                if RISK_ORDER[rule.risk] > RISK_ORDER[max_risk]:
                    continue
                if rule.process_name.lower() not in running_names:
                    continue
                if dry_run:
                    process_actions.append(
                        {
                            "process_name": rule.process_name,
                            "platform": rule.platform,
                            "status": "dry-run",
                        }
                    )
                else:
                    ok = self.backend.terminate_process(rule.process_name)
                    process_actions.append(
                        {
                            "process_name": rule.process_name,
                            "platform": rule.platform,
                            "status": "terminated" if ok else "failed",
                        }
                    )

        snapshot_id = None
        if changes and not dry_run:
            snap = self.snapshot_manager.create_snapshot(
                operation="overlays_optimize",
                os_kind=self.backend.os_kind.value,
                changes=changes,
            )
            snapshot_id = snap.snapshot_id

        return {
            "dry_run": dry_run,
            "snapshot_id": snapshot_id,
            "registry_actions": registry_actions,
            "process_actions": process_actions,
        }
