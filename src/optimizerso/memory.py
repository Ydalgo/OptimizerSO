"""Analisis de consumo de RAM y liberacion segura de memoria en Windows."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Any

from optimizerso.backends.base import PlatformBackend
from optimizerso.models import RiskLevel


@dataclass(frozen=True)
class RamHogRule:
    """Proceso en segundo plano prescindible para bajar consumo de RAM."""

    process_name: str
    label: str
    risk: RiskLevel
    description: str


RAM_HOG_RULES: list[RamHogRule] = [
    RamHogRule(
        "WidgetService.exe",
        "Widgets de Windows 11",
        RiskLevel.SAFE,
        "Panel de noticias/clima en segundo plano.",
    ),
    RamHogRule(
        "Widgets.exe",
        "Interfaz Widgets Windows 11",
        RiskLevel.SAFE,
        "Proceso WebView2 de Widgets.",
    ),
    RamHogRule(
        "PhoneExperienceHost.exe",
        "Enlace movil (Phone Link)",
        RiskLevel.SAFE,
        "Sincronizacion con telefono en segundo plano.",
    ),
    RamHogRule(
        "GameBar.exe",
        "Xbox Game Bar",
        RiskLevel.SAFE,
        "Overlay de Xbox Game Bar.",
    ),
    RamHogRule(
        "GameBarPresenceWriter.exe",
        "Presencia Xbox Game Bar",
        RiskLevel.SAFE,
        "Servicio auxiliar de Game Bar.",
    ),
    RamHogRule(
        "GameOverlayUI.exe",
        "Overlay de Steam",
        RiskLevel.SAFE,
        "Capa social de Steam en segundo plano.",
    ),
    RamHogRule(
        "EpicWebHelper.exe",
        "Epic Games WebHelper",
        RiskLevel.SAFE,
        "Subproceso Chromium de Epic Games.",
    ),
    RamHogRule(
        "steamwebhelper.exe",
        "Steam WebHelper (Chromium)",
        RiskLevel.MODERATE,
        "Consume cientos de MB en tienda/amigos de Steam.",
    ),
    RamHogRule(
        "msedgewebview2.exe",
        "WebView2 en segundo plano",
        RiskLevel.MODERATE,
        "Instancias web embebidas de widgets/apps.",
    ),
]


class MemoryOptimizer:
    """Inspecciona los mayores consumidores de RAM y libera memoria de forma segura."""

    def __init__(self, backend: PlatformBackend) -> None:
        self.backend = backend

    def inspect(self, top_n: int = 12) -> dict[str, Any]:
        """Devuelve estado global de RAM y top procesos agrupados por ejecutable."""
        hw = self.backend.detect_hardware()
        total_mb = hw.ram_total_mb
        avail_mb = hw.ram_available_mb
        used_mb = max(0, total_mb - avail_mb)
        used_pct = round((used_mb / total_mb) * 100.0, 1) if total_mb > 0 else 0.0

        grouped_mb: dict[str, float] = defaultdict(float)
        grouped_count: dict[str, int] = defaultdict(int)
        for proc in self.backend.list_processes():
            name = str(proc.get("name") or "").strip()
            if not name:
                continue
            grouped_mb[name] += float(proc.get("memory_mb", 0.0))
            grouped_count[name] += 1

        top_consumers = sorted(
            [
                {
                    "name": name,
                    "instances": grouped_count[name],
                    "memory_mb": round(mb, 2),
                }
                for name, mb in grouped_mb.items()
            ],
            key=lambda x: x["memory_mb"],
            reverse=True,
        )[:top_n]

        hog_names = {r.process_name.lower(): r for r in RAM_HOG_RULES}
        detected_hogs: list[dict[str, Any]] = []
        for name, mb in grouped_mb.items():
            rule = hog_names.get(name.lower())
            if rule:
                detected_hogs.append(
                    {
                        "process_name": name,
                        "label": rule.label,
                        "risk": rule.risk.value,
                        "instances": grouped_count[name],
                        "memory_mb": round(mb, 2),
                    }
                )

        return {
            "ram_total_mb": total_mb,
            "ram_available_mb": avail_mb,
            "ram_used_mb": used_mb,
            "ram_used_pct": used_pct,
            "top_consumers": top_consumers,
            "detected_hogs": sorted(detected_hogs, key=lambda x: x["memory_mb"], reverse=True),
        }

    def optimize(
        self,
        stop_hogs: bool = True,
        max_risk: RiskLevel = RiskLevel.SAFE,
        stop_sysmain: bool = True,
        shutdown_wsl: bool = False,
        dry_run: bool = True,
    ) -> dict[str, Any]:
        """Libera memoria recortando working sets y opcionalmente cerrando procesos prescindibles."""
        risk_order = {RiskLevel.SAFE: 0, RiskLevel.MODERATE: 1, RiskLevel.AGGRESSIVE: 2}
        before = self.inspect(top_n=10)
        stopped_hogs: list[dict[str, Any]] = []
        stopped_services: list[str] = []
        wsl_shutdown_done = False

        if stop_hogs:
            running_map = {
                h["process_name"].lower(): h for h in before.get("detected_hogs", [])
            }
            for rule in RAM_HOG_RULES:
                if risk_order[rule.risk] > risk_order[max_risk]:
                    continue
                match = running_map.get(rule.process_name.lower())
                if not match:
                    continue
                if dry_run:
                    stopped_hogs.append(
                        {
                            "process_name": rule.process_name,
                            "label": rule.label,
                            "memory_mb": match["memory_mb"],
                            "status": "dry-run",
                        }
                    )
                else:
                    ok = self.backend.terminate_process(rule.process_name)
                    stopped_hogs.append(
                        {
                            "process_name": rule.process_name,
                            "label": rule.label,
                            "memory_mb": match["memory_mb"],
                            "status": "stopped" if ok else "failed",
                        }
                    )

        target_services: list[str] = []
        if stop_sysmain:
            target_services.append("SysMain")
        if max_risk != RiskLevel.SAFE:
            target_services.append("esrv_svc")

        for svc_name in target_services:
            st = self.backend.get_service_status(svc_name)
            if st.get("state") == "RUNNING":
                if dry_run:
                    stopped_services.append(f"{svc_name} (dry-run)")
                elif self.backend.control_service(svc_name, "stop"):
                    stopped_services.append(svc_name)

        if shutdown_wsl and not dry_run:
            wsl_shutdown_done = self.backend.shutdown_wsl()

        trim_res: dict[str, Any] = {"reclaimed_mb": 0, "trimmed_processes": 0}
        if not dry_run:
            trim_res = self.backend.trim_memory()

        after = self.inspect(top_n=5) if not dry_run else before
        return {
            "dry_run": dry_run,
            "before_available_mb": before["ram_available_mb"],
            "before_used_pct": before["ram_used_pct"],
            "after_available_mb": after["ram_available_mb"],
            "after_used_pct": after["ram_used_pct"],
            "reclaimed_mb": max(0, after["ram_available_mb"] - before["ram_available_mb"]),
            "trimmed_processes": trim_res.get("trimmed_processes", 0),
            "stopped_hogs": stopped_hogs,
            "stopped_services": stopped_services,
            "wsl_shutdown": wsl_shutdown_done,
        }
