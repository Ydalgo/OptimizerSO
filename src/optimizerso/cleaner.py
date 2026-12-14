"""Motor de limpieza segura de archivos desechables, caches y residuos de IA."""

from __future__ import annotations

import os
import time
from pathlib import Path

from optimizerso.models import CleanupItemResult, CleanupReport, CleanupTarget, RiskLevel

PROTECTED_PATH_PARTS = (
    "\\windows\\system32",
    "\\windows\\syswow64",
    "\\windows\\winsxs",
    "\\program files",
)

RISK_ORDER = {
    RiskLevel.SAFE: 0,
    RiskLevel.MODERATE: 1,
    RiskLevel.AGGRESSIVE: 2,
}


def _expand(raw_path: str) -> str:
    return os.path.expandvars(os.path.expanduser(raw_path))


def discover_all_user_temp_paths(users_root: Path | None = None) -> list[str]:
    """Descubre iterativamente AppData\\Local\\Temp de todos los perfiles de usuario."""
    root = users_root or Path(os.environ.get("SystemDrive", "C:") + "\\Users")
    excluded = {"public", "default", "default user", "all users"}
    found: list[str] = []
    seen: set[str] = set()

    local_temp = _expand(r"%LOCALAPPDATA%\Temp")
    if local_temp:
        seen.add(os.path.normcase(os.path.abspath(local_temp)))
        found.append(local_temp)

    if root.exists() and root.is_dir():
        try:
            for user_dir in sorted(root.iterdir()):
                if not user_dir.is_dir() or user_dir.is_symlink():
                    continue
                if user_dir.name.lower() in excluded:
                    continue
                temp_dir = user_dir / "AppData" / "Local" / "Temp"
                norm = os.path.normcase(os.path.abspath(str(temp_dir)))
                if norm not in seen:
                    seen.add(norm)
                    found.append(str(temp_dir))
        except OSError:
            pass

    return found


def default_windows_targets() -> list[CleanupTarget]:
    """Devuelve la lista curada de objetivos de limpieza para Windows."""
    return [
        CleanupTarget(
            id="win_user_temp",
            name="Temporales de todos los usuarios",
            category="system",
            paths=discover_all_user_temp_paths(),
            risk=RiskLevel.SAFE,
            min_age_hours=1,
            description="Archivos temporales de aplicaciones de cada perfil en C:\\Users.",
        ),
        CleanupTarget(
            id="win_system_temp",
            name="Temporales del sistema",
            category="system",
            paths=[r"%WINDIR%\Temp"],
            risk=RiskLevel.SAFE,
            min_age_hours=1,
            description="Archivos temporales globales de Windows.",
        ),
        CleanupTarget(
            id="win_wer_reports",
            name="Informes de errores de Windows (WER)",
            category="system",
            paths=[
                r"%LOCALAPPDATA%\Microsoft\Windows\WER",
                r"%ProgramData%\Microsoft\Windows\WER\ReportQueue",
            ],
            risk=RiskLevel.SAFE,
            min_age_hours=1,
            description="Volcados y reportes antiguos de errores.",
        ),
        CleanupTarget(
            id="win_prefetch",
            name="Cache Prefetch de Windows",
            category="system",
            paths=[r"%WINDIR%\Prefetch"],
            risk=RiskLevel.MODERATE,
            min_age_hours=24,
            extensions=[".pf"],
            description="Archivos de precarga antiguos (se regeneran segun uso).",
        ),
        CleanupTarget(
            id="win_update_cache",
            name="Cache de descargas de Windows Update",
            category="system",
            paths=[r"%WINDIR%\SoftwareDistribution\Download"],
            risk=RiskLevel.MODERATE,
            min_age_hours=24,
            description="Instaladores ya aplicados de Windows Update (requiere Admin).",
        ),
        CleanupTarget(
            id="win_delivery_opt",
            name="Cache de Optimizacion de Entrega (Windows Update P2P)",
            category="system",
            paths=[
                r"%WINDIR%\ServiceProfiles\NetworkService\AppData\Local\Microsoft\Windows\DeliveryOptimization\Cache",
                r"%WINDIR%\SoftwareDistribution\DeliveryOptimization",
            ],
            risk=RiskLevel.MODERATE,
            min_age_hours=24,
            description="Archivos cacheados de distribucion de actualizaciones (requiere Admin).",
        ),
        CleanupTarget(
            id="win_logs",
            name="Registros antiguos de Windows Update y CBS/DISM",
            category="system",
            paths=[
                r"%WINDIR%\Logs\CBS",
                r"%WINDIR%\Logs\DISM",
            ],
            risk=RiskLevel.MODERATE,
            min_age_hours=48,
            extensions=[".log", ".cab"],
            description="Logs historicos de mantenimiento del sistema (requiere Admin).",
        ),
        CleanupTarget(
            id="browser_caches",
            name="Caches de navegadores (Chrome/Edge/Brave)",
            category="browser",
            paths=[
                r"%LOCALAPPDATA%\Google\Chrome\User Data\Default\Cache",
                r"%LOCALAPPDATA%\Microsoft\Edge\User Data\Default\Cache",
                r"%LOCALAPPDATA%\BraveSoftware\Brave-Browser\User Data\Default\Cache",
            ],
            risk=RiskLevel.SAFE,
            min_age_hours=1,
            description="Cache web temporal de navegadores Chromium.",
        ),
        CleanupTarget(
            id="gpu_shader_caches",
            name="Caches de shaders DirectX / NVIDIA",
            category="shader_cache",
            paths=[
                r"%LOCALAPPDATA%\D3DSCache",
                r"%LOCALAPPDATA%\NVIDIA\DXCache",
                r"%LOCALAPPDATA%\NVIDIA\GLCache",
            ],
            risk=RiskLevel.MODERATE,
            min_age_hours=24,
            description="Shaders compilados antiguos; util al actualizar drivers de GPU.",
        ),
        CleanupTarget(
            id="ai_pkg_caches",
            name="Caches de paquetes Python/IA (pip, uv, locks HuggingFace)",
            category="ai_cache",
            paths=[
                r"%LOCALAPPDATA%\pip\cache",
                r"%LOCALAPPDATA%\uv\cache",
                r"%USERPROFILE%\.cache\huggingface\hub\.locks",
            ],
            risk=RiskLevel.MODERATE,
            min_age_hours=12,
            description="Ruedas pip/uv cacheadas y bloqueos temporales sin tocar modelos.",
        ),
    ]


class JunkCleaner:
    """Escanea y limpia archivos desechables respetando riesgo, edad y dry-run."""

    def __init__(self, targets: list[CleanupTarget] | None = None) -> None:
        self.targets = targets if targets is not None else default_windows_targets()

    @staticmethod
    def is_protected_path(path: Path) -> bool:
        low = str(path.resolve()).lower()
        return any(part in low for part in PROTECTED_PATH_PARTS)

    def _matches_filters(
        self,
        target: CleanupTarget,
        categories: set[str] | None,
        max_risk: RiskLevel,
    ) -> bool:
        if RISK_ORDER[target.risk] > RISK_ORDER[max_risk]:
            return False
        if categories and "all" not in categories and target.category not in categories:
            return False
        return True

    def run(
        self,
        categories: list[str] | None = None,
        max_risk: RiskLevel = RiskLevel.SAFE,
        dry_run: bool = True,
    ) -> CleanupReport:
        """Ejecuta escaneo (dry_run=True) o limpieza real (dry_run=False)."""
        cat_set = {c.lower() for c in categories} if categories else None
        now = time.time()
        items: list[CleanupItemResult] = []
        total_found = 0
        total_deleted = 0
        total_reclaimable = 0
        total_freed = 0

        for target in self.targets:
            if not self._matches_filters(target, cat_set, max_risk):
                continue

            files_found = 0
            files_deleted = 0
            bytes_reclaimable = 0
            bytes_freed = 0
            errors: list[str] = []
            min_age_sec = target.min_age_hours * 3600
            ext_filter = {e.lower() for e in target.extensions}

            for raw_path in target.paths:
                root = Path(_expand(raw_path))
                try:
                    if not root.exists() or not root.is_dir():
                        continue
                except OSError as exc:
                    errors.append(f"Sin acceso a {root}: {exc}")
                    continue
                if self.is_protected_path(root):
                    errors.append(f"Ruta protegida omitida: {root}")
                    continue

                try:
                    entries = list(root.rglob("*"))
                except OSError as exc:
                    errors.append(f"Error al recorrer {root}: {exc}")
                    continue

                for entry in entries:
                    if not entry.is_file():
                        continue
                    if ext_filter and entry.suffix.lower() not in ext_filter:
                        continue
                    try:
                        st = entry.stat()
                    except OSError:
                        continue

                    if min_age_sec > 0 and (now - st.st_mtime) < min_age_sec:
                        continue

                    size = st.st_size
                    files_found += 1
                    bytes_reclaimable += size

                    if not dry_run:
                        try:
                            entry.unlink()
                            files_deleted += 1
                            bytes_freed += size
                        except OSError as exc:
                            errors.append(f"{entry.name}: {exc}")

            items.append(
                CleanupItemResult(
                    target_id=target.id,
                    name=target.name,
                    category=target.category,
                    risk=target.risk.value,
                    files_found=files_found,
                    files_deleted=files_deleted,
                    bytes_reclaimable=bytes_reclaimable,
                    bytes_freed=bytes_freed,
                    errors=errors[:10],
                )
            )
            total_found += files_found
            total_deleted += files_deleted
            total_reclaimable += bytes_reclaimable
            total_freed += bytes_freed

        return CleanupReport(
            dry_run=dry_run,
            total_files_found=total_found,
            total_files_deleted=total_deleted,
            total_bytes_reclaimable=total_reclaimable,
            total_bytes_freed=total_freed,
            items=items,
        )
