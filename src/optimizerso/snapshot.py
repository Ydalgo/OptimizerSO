"""Gestion de snapshots y reversibilidad (rollback) de cambios del sistema."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import TYPE_CHECKING, Any

from optimizerso.models import SnapshotRecord, TweakChange

if TYPE_CHECKING:
    from optimizerso.backends.base import PlatformBackend


def default_data_dir() -> Path:
    """Devuelve el directorio local de datos (datos/) respecto a la raiz del repo."""
    # src/optimizerso/snapshot.py -> raiz del proyecto
    repo_root = Path(__file__).resolve().parents[2]
    if (repo_root / "src" / "optimizerso").exists():
        return repo_root / "datos"
    return Path.cwd() / "datos"


class SnapshotManager:
    """Crea, lista y revierte snapshots de configuracion del sistema."""

    def __init__(self, base_dir: Path | None = None) -> None:
        self.base_dir = base_dir or default_data_dir()
        self.snapshots_dir = self.base_dir / "snapshots"
        self.snapshots_dir.mkdir(parents=True, exist_ok=True)

    def create_snapshot(
        self,
        operation: str,
        os_kind: str,
        changes: list[TweakChange] | None = None,
    ) -> SnapshotRecord:
        """Guarda un nuevo snapshot en disco y devuelve su registro."""
        now = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        short_id = uuid.uuid4().hex[:8]
        snapshot_id = f"{now}_{operation}_{short_id}"
        record = SnapshotRecord(
            snapshot_id=snapshot_id,
            created_at=datetime.now(timezone.utc).isoformat(),
            operation=operation,
            os_kind=os_kind,
            changes=changes or [],
            rolled_back=False,
        )
        self.save_snapshot(record)
        return record

    def save_snapshot(self, record: SnapshotRecord) -> Path:
        """Persiste un SnapshotRecord en formato JSON."""
        path = self.snapshots_dir / f"{record.snapshot_id}.json"
        path.write_text(
            json.dumps(record.to_dict(), indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        return path

    def load_snapshot(self, snapshot_id: str) -> SnapshotRecord:
        """Carga un snapshot por su identificador."""
        path = self.snapshots_dir / f"{snapshot_id}.json"
        if not path.exists():
            raise FileNotFoundError(f"Snapshot no encontrado: {snapshot_id}")
        raw = json.loads(path.read_text(encoding="utf-8"))
        changes = [TweakChange(**item) for item in raw.get("changes", [])]
        return SnapshotRecord(
            snapshot_id=raw["snapshot_id"],
            created_at=raw["created_at"],
            operation=raw["operation"],
            os_kind=raw["os_kind"],
            changes=changes,
            rolled_back=raw.get("rolled_back", False),
        )

    def list_snapshots(self) -> list[SnapshotRecord]:
        """Lista todos los snapshots ordenados del mas reciente al mas antiguo."""
        records: list[SnapshotRecord] = []
        for path in sorted(self.snapshots_dir.glob("*.json"), reverse=True):
            try:
                records.append(self.load_snapshot(path.stem))
            except (json.JSONDecodeError, KeyError):
                continue
        return records

    def rollback(
        self,
        snapshot_id: str,
        backend: PlatformBackend,
        dry_run: bool = False,
    ) -> list[dict[str, Any]]:
        """Revierte en orden inverso todos los cambios de un snapshot."""
        record = self.load_snapshot(snapshot_id)
        results: list[dict[str, Any]] = []

        for change in reversed(record.changes):
            status = "dry-run" if dry_run else "reverted"
            detail = ""
            ok = True

            if not dry_run:
                if change.kind == "registry":
                    root = change.metadata.get("root", "HKLM")
                    val_type = change.metadata.get("reg_type", "REG_DWORD")
                    if change.previous_value is None:
                        ok = backend.delete_registry_value(root, change.target, change.key)
                        detail = "Valor eliminado (no existia previamente)"
                    else:
                        ok = backend.write_registry_value(
                            root, change.target, change.key, change.previous_value, val_type
                        )
                        detail = f"Restaurado a {change.previous_value}"
                elif change.kind == "service":
                    prev_startup = str(change.previous_value or "manual")
                    ok = backend.set_service_startup(change.target, prev_startup)
                    prev_state = change.metadata.get("previous_state")
                    if ok and prev_state == "RUNNING":
                        backend.control_service(change.target, "start")
                    detail = f"Startup restaurado a {prev_startup}"
                elif change.kind == "power_plan":
                    if change.previous_value:
                        ok = backend.set_power_plan(str(change.previous_value))
                        detail = f"Plan de energia restaurado a {change.previous_value}"
                elif change.kind == "gpu_cli":
                    restore_args = change.metadata.get("restore_args")
                    if restore_args:
                        code, _, err = backend.run_gpu_cli(restore_args)
                        ok = code == 0
                        detail = err if not ok else "Parametro GPU restaurado"
                    else:
                        detail = "Sin accion CLI de restauracion requerida"
                else:
                    ok = False
                    detail = f"Tipo de cambio desconocido: {change.kind}"

                if not ok:
                    status = "failed"

            results.append(
                {
                    "kind": change.kind,
                    "target": change.target,
                    "key": change.key,
                    "restored_to": change.previous_value,
                    "status": status,
                    "detail": detail,
                }
            )

        if not dry_run and all(r["status"] != "failed" for r in results):
            record.rolled_back = True
            self.save_snapshot(record)

        return results
