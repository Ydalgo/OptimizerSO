"""Gestor de Modo Turbo temporal con restauracion automatica por snapshot."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from optimizerso.backends.base import PlatformBackend
from optimizerso.models import RiskLevel, TurboStatus, TweakChange
from optimizerso.overlays import OverlayOptimizer
from optimizerso.services import default_windows_services
from optimizerso.snapshot import SnapshotManager

MMCSS_KEY = r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile"
POWER_THROTTLE_KEY = r"SYSTEM\CurrentControlSet\Control\Power\PowerThrottling"


class TurboManager:
    """Activa un perfil temporal de maximo rendimiento y lo revierte limpiamente."""

    def __init__(
        self,
        backend: PlatformBackend,
        snapshot_manager: SnapshotManager,
    ) -> None:
        self.backend = backend
        self.snapshot_manager = snapshot_manager
        self.session_file: Path = snapshot_manager.base_dir / "turbo_session.json"

    def status(self) -> TurboStatus:
        """Devuelve el estado actual del modo turbo."""
        if not self.session_file.exists():
            return TurboStatus(active=False)
        try:
            raw = json.loads(self.session_file.read_text(encoding="utf-8"))
            return TurboStatus(**raw)
        except (json.JSONDecodeError, TypeError):
            return TurboStatus(active=False)

    def activate(
        self,
        duration_minutes: int | None = 60,
        dry_run: bool = True,
    ) -> TurboStatus:
        """Activa el modo turbo temporal guardando un snapshot completo."""
        current = self.status()
        if current.active:
            return current

        now = datetime.now(timezone.utc)
        expires = (now + timedelta(minutes=duration_minutes)).isoformat() if duration_minutes else ""
        session_id = uuid.uuid4().hex[:10]

        prev_plan = self.backend.get_active_power_plan()
        changes: list[TweakChange] = []
        paused_services: list[str] = []
        applied_tweaks: list[str] = []

        # 1. Plan de energia Ultimate / High Performance
        if prev_plan:
            changes.append(
                TweakChange(
                    kind="power_plan",
                    target="powercfg",
                    key="active_scheme",
                    previous_value=prev_plan,
                    new_value="ultimate",
                )
            )
        if not dry_run:
            if self.backend.set_power_plan("ultimate"):
                applied_tweaks.append("power_plan=ultimate/high")
        else:
            applied_tweaks.append("power_plan=ultimate/high (dry-run)")

        # 2. Desactivar Power Throttling y ajustar MMCSS SystemResponsiveness
        reg_tweaks = [
            ("HKLM", POWER_THROTTLE_KEY, "PowerThrottlingOff", 1, "REG_DWORD"),
            ("HKLM", MMCSS_KEY, "SystemResponsiveness", 0, "REG_DWORD"),
            ("HKLM", MMCSS_KEY, "NetworkThrottlingIndex", 0xFFFFFFFF, "REG_DWORD"),
        ]
        for root, subkey, name, val, reg_type in reg_tweaks:
            prev = self.backend.read_registry_value(root, subkey, name)
            prev_val = prev[0] if prev else None
            changes.append(
                TweakChange(
                    kind="registry",
                    target=subkey,
                    key=name,
                    previous_value=prev_val,
                    new_value=val,
                    metadata={"root": root, "reg_type": reg_type},
                )
            )
            if not dry_run:
                if self.backend.write_registry_value(root, subkey, name, val, reg_type):
                    applied_tweaks.append(f"{name}={val}")
            else:
                applied_tweaks.append(f"{name}={val} (dry-run)")

        # 3. Pausar servicios no esenciales marcados para modo turbo
        for rule in default_windows_services():
            if not rule.stop_in_turbo:
                continue
            st = self.backend.get_service_status(rule.name)
            if st.get("state") == "RUNNING":
                changes.append(
                    TweakChange(
                        kind="service",
                        target=rule.name,
                        key="state",
                        previous_value=st.get("startup", "manual"),
                        new_value="stopped_temp",
                        metadata={"previous_state": "RUNNING"},
                    )
                )
                if not dry_run:
                    if self.backend.control_service(rule.name, "stop"):
                        paused_services.append(rule.name)
                else:
                    paused_services.append(f"{rule.name} (dry-run)")

        # 4. Cerrar overlays sociales seguros (Steam/Epic/GameBar) sin tocar el launcher principal
        overlay_opt = OverlayOptimizer(self.backend, self.snapshot_manager)
        ov_res = overlay_opt.optimize(
            stop_processes=True,
            disable_gamedvr=False,
            max_risk=RiskLevel.SAFE,
            dry_run=dry_run,
        )
        for p_act in ov_res.get("process_actions", []):
            if p_act["status"] in {"terminated", "dry-run"}:
                suffix = " (dry-run)" if dry_run else ""
                applied_tweaks.append(f"overlay_stopped={p_act['process_name']}{suffix}")

        # 5. Liberar memoria inactiva
        if not dry_run:
            mem = self.backend.trim_memory()
            applied_tweaks.append(f"memory_trim_reclaimed_mb={mem.get('reclaimed_mb', 0)}")
        else:
            applied_tweaks.append("memory_trim (dry-run)")

        if dry_run:
            return TurboStatus(
                active=False,
                session_id=f"dryrun_{session_id}",
                started_at=now.isoformat(),
                expires_at=expires,
                snapshot_id="",
                previous_power_plan=prev_plan,
                paused_services=paused_services,
                applied_tweaks=applied_tweaks,
            )

        snap = self.snapshot_manager.create_snapshot(
            operation="turbo_mode",
            os_kind=self.backend.os_kind.value,
            changes=changes,
        )
        status = TurboStatus(
            active=True,
            session_id=session_id,
            started_at=now.isoformat(),
            expires_at=expires,
            snapshot_id=snap.snapshot_id,
            previous_power_plan=prev_plan,
            paused_services=paused_services,
            applied_tweaks=applied_tweaks,
        )
        self.session_file.parent.mkdir(parents=True, exist_ok=True)
        self.session_file.write_text(
            json.dumps(status.to_dict(), indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        return status

    def deactivate(self, dry_run: bool = True) -> dict[str, Any]:
        """Desactiva el modo turbo revirtiendo el snapshot asociado."""
        current = self.status()
        if not current.active:
            return {"active": False, "message": "El modo turbo no esta activo.", "reverted": []}

        results = self.snapshot_manager.rollback(
            current.snapshot_id, self.backend, dry_run=dry_run
        )
        if not dry_run and self.session_file.exists():
            self.session_file.unlink()

        return {
            "active": dry_run,
            "snapshot_id": current.snapshot_id,
            "dry_run": dry_run,
            "reverted": results,
        }
