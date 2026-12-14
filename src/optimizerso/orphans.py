"""Detector y limpiador seguro de restos de aplicaciones desinstaladas."""

from __future__ import annotations

import os
import re
import shutil
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from optimizerso.backends.base import PlatformBackend

PROTECTED_VENDORS_AND_AI: set[str] = {
    # Sistema operativo y carpetas internas
    "microsoft",
    "windows",
    "windowsapps",
    "connecteddevicesplatform",
    "d3dscache",
    "fontconfig",
    "squirrel",
    "temp",
    "cache",
    "crashdumps",
    "elevateddiagnostics",
    "iconcache",
    "packages",
    "programs",
    "toastnotifications",
    "updater",
    "virtualstore",
    "system",
    "common files",
    "package cache",
    "application data",
    "history",
    "peerdistrep",
    "publishers",
    "assembly",
    "com",
    "speech",
    # Hardware y drivers
    "nvidia",
    "intel",
    "amd",
    "radeon",
    "realtek",
    "asus",
    "lenovo",
    "dell",
    "hp",
    "logitech",
    # IA, desarrollo y runtimes
    "python",
    "pip",
    "uv",
    "anaconda",
    "conda",
    "huggingface",
    "ollama",
    "torch",
    "pytorch",
    "cuda",
    "cudnn",
    "lm studio",
    "lmstudio",
    "vllm",
    "comfyui",
    "automatic1111",
    "git",
    "github",
    "vscode",
    "visual studio",
    "antigravity",
    "gemini",
    "nodejs",
    "npm",
    "rust",
    "cargo",
    "docker",
    # Navegadores y utilidades comunes
    "google",
    "mozilla",
    "brave",
    "bravesoftware",
    "7-zip",
}


def default_orphan_scan_roots() -> list[Path]:
    """Devuelve las raices estandar donde las apps dejan restos en Windows."""
    raw = [
        os.path.expandvars(r"%LOCALAPPDATA%"),
        os.path.expandvars(r"%APPDATA%"),
        os.path.expandvars(r"%ProgramData%"),
    ]
    roots: list[Path] = []
    seen: set[str] = set()
    for r in raw:
        if not r or "%" in r:
            continue
        norm = os.path.normcase(os.path.abspath(r))
        if norm not in seen:
            seen.add(norm)
            roots.append(Path(r))
    return roots


def _tokens(text: str) -> list[str]:
    return [t for t in re.findall(r"[a-z0-9]+", text.lower()) if len(t) >= 4]


def _dir_stats(path: Path) -> tuple[int, int, float]:
    """Devuelve (total_bytes, file_count, latest_mtime) de forma segura."""
    total_bytes = 0
    file_count = 0
    try:
        latest_mtime = path.stat().st_mtime
    except OSError:
        latest_mtime = 0.0

    stack = [path]
    while stack:
        cur = stack.pop()
        try:
            with os.scandir(cur) as it:
                for entry in it:
                    try:
                        if entry.is_symlink():
                            continue
                        if entry.is_dir(follow_symlinks=False):
                            stack.append(Path(entry.path))
                        elif entry.is_file(follow_symlinks=False):
                            st = entry.stat(follow_symlinks=False)
                            total_bytes += st.st_size
                            file_count += 1
                            if st.st_mtime > latest_mtime:
                                latest_mtime = st.st_mtime
                    except OSError:
                        continue
        except OSError:
            continue

    return total_bytes, file_count, latest_mtime


class OrphanScanner:
    """Cruza apps instaladas en Uninstall contra AppData y ProgramData."""

    def __init__(
        self,
        backend: PlatformBackend,
        scan_roots: list[Path] | None = None,
        extra_protected: set[str] | None = None,
    ) -> None:
        self.backend = backend
        self.scan_roots = scan_roots if scan_roots is not None else default_orphan_scan_roots()
        self.protected = set(PROTECTED_VENDORS_AND_AI)
        if extra_protected:
            self.protected.update(p.lower() for p in extra_protected)

    def _is_protected(self, folder_name: str) -> bool:
        low = folder_name.lower().strip()
        if low in self.protected or low.startswith("."):
            return True
        return any(prot in low for prot in self.protected if len(prot) >= 5)

    def _build_installed_index(self) -> tuple[str, set[str]]:
        apps = self.backend.list_installed_apps()
        running = self.backend.list_processes()

        chunks: list[str] = []
        tokens: set[str] = set()
        for app in apps:
            for field in (app.get("name", ""), app.get("publisher", ""), app.get("install_location", "")):
                if field:
                    chunks.append(field.lower())
                    tokens.update(_tokens(field))
        for proc in running:
            pname = str(proc.get("name", "")).lower().removesuffix(".exe")
            if pname:
                chunks.append(pname)
                tokens.update(_tokens(pname))

        return "\n".join(chunks), tokens

    def _matches_installed(
        self, folder_name: str, corpus: str, installed_tokens: set[str]
    ) -> bool:
        low = folder_name.lower()
        if len(low) >= 4 and low in corpus:
            return True
        ftoks = _tokens(folder_name)
        return any(tok in installed_tokens for tok in ftoks)

    def scan(self, min_age_days: int = 7) -> dict[str, Any]:
        """Lista carpetas candidatas a restos de apps desinstaladas (solo lectura)."""
        corpus, installed_tokens = self._build_installed_index()
        now = time.time()
        min_age_sec = max(0, min_age_days) * 86400
        candidates: list[dict[str, Any]] = []
        total_bytes = 0

        for root in self.scan_roots:
            if not root.exists() or not root.is_dir():
                continue
            try:
                children = list(root.iterdir())
            except OSError:
                continue

            for child in children:
                if not child.is_dir() or child.is_symlink():
                    continue
                if self._is_protected(child.name):
                    continue
                if self._matches_installed(child.name, corpus, installed_tokens):
                    continue

                size_bytes, file_count, latest_mtime = _dir_stats(child)
                if min_age_sec > 0 and latest_mtime > 0 and (now - latest_mtime) < min_age_sec:
                    continue

                total_bytes += size_bytes
                last_mod = (
                    datetime.fromtimestamp(latest_mtime, tz=timezone.utc).strftime("%Y-%m-%d")
                    if latest_mtime > 0
                    else "unknown"
                )
                candidates.append(
                    {
                        "name": child.name,
                        "path": str(child),
                        "size_bytes": size_bytes,
                        "size_mb": round(size_bytes / (1024 * 1024), 2),
                        "files": file_count,
                        "last_modified": last_mod,
                    }
                )

        candidates.sort(key=lambda c: c["size_bytes"], reverse=True)
        return {
            "dry_run": True,
            "min_age_days": min_age_days,
            "candidates_count": len(candidates),
            "total_bytes_reclaimable": total_bytes,
            "total_mb_reclaimable": round(total_bytes / (1024 * 1024), 2),
            "candidates": candidates,
        }

    def clean(
        self,
        targets: list[str] | None = None,
        allow_all: bool = False,
        min_age_days: int = 7,
        dry_run: bool = True,
    ) -> dict[str, Any]:
        """Elimina restos seleccionados o todos los detectados si allow_all=True y dry_run=False."""
        scan_res = self.scan(min_age_days=min_age_days)
        candidates = scan_res["candidates"]
        target_set = {t.lower() for t in targets} if targets else None

        selected = [
            c
            for c in candidates
            if target_set is None
            or c["name"].lower() in target_set
            or c["path"].lower() in target_set
        ]

        if not dry_run and not target_set and not allow_all:
            return {
                "dry_run": False,
                "error": "Debes indicar --target <nombre> o --all-orphans junto con --apply.",
                "deleted": [],
            }

        results: list[dict[str, Any]] = []
        freed_bytes = 0

        for cand in selected:
            if dry_run:
                results.append({**cand, "status": "dry-run"})
                continue
            try:
                shutil.rmtree(cand["path"])
                freed_bytes += cand["size_bytes"]
                results.append({**cand, "status": "deleted"})
            except OSError as exc:
                results.append({**cand, "status": f"failed: {exc}"})

        return {
            "dry_run": dry_run,
            "selected_count": len(selected),
            "total_mb_freed": round(freed_bytes / (1024 * 1024), 2),
            "results": results,
        }
