"""Gestion reversible de servicios innecesarios del sistema operativo."""

from __future__ import annotations

from optimizerso.backends.base import PlatformBackend
from optimizerso.models import RiskLevel, ServiceActionResult, ServiceRule, TweakChange
from optimizerso.snapshot import SnapshotManager

RISK_ORDER = {
    RiskLevel.SAFE: 0,
    RiskLevel.MODERATE: 1,
    RiskLevel.AGGRESSIVE: 2,
}


def default_windows_services() -> list[ServiceRule]:
    """Catalogo curado de servicios optimizables en Windows."""
    return [
        ServiceRule(
            name="DiagTrack",
            display_name="Telemetria y experiencias de usuario conectadas",
            category="telemetry",
            recommended_startup="disabled",
            risk=RiskLevel.SAFE,
            stop_in_turbo=True,
            description="Reduce envio de telemetria y actividad en segundo plano.",
        ),
        ServiceRule(
            name="dmwappushservice",
            display_name="Servicio de enrutamiento de mensajes WAP Push",
            category="telemetry",
            recommended_startup="disabled",
            risk=RiskLevel.SAFE,
            stop_in_turbo=True,
            description="Servicio auxiliar de telemetria.",
        ),
        ServiceRule(
            name="MapsBroker",
            display_name="Administrador de mapas descargados",
            category="bloat",
            recommended_startup="disabled",
            risk=RiskLevel.SAFE,
            stop_in_turbo=True,
            description="Solo necesario si usas la app Mapas sin conexion.",
        ),
        ServiceRule(
            name="Fax",
            display_name="Servicio de Fax",
            category="bloat",
            recommended_startup="disabled",
            risk=RiskLevel.SAFE,
            stop_in_turbo=False,
            description="Obsoleto en equipos sin modem de fax.",
        ),
        ServiceRule(
            name="RemoteRegistry",
            display_name="Registro remoto",
            category="bloat",
            recommended_startup="disabled",
            risk=RiskLevel.SAFE,
            stop_in_turbo=False,
            description="Desactivarlo mejora seguridad y superficie de ataque.",
        ),
        ServiceRule(
            name="RetailDemo",
            display_name="Servicio de demostracion comercial",
            category="bloat",
            recommended_startup="disabled",
            risk=RiskLevel.SAFE,
            stop_in_turbo=False,
            description="Innecesario en PCs personales o estaciones de trabajo.",
        ),
        ServiceRule(
            name="SysMain",
            display_name="SysMain (Superfetch)",
            category="ai_free",
            recommended_startup="manual",
            risk=RiskLevel.MODERATE,
            stop_in_turbo=True,
            description="Libera RAM y ancho de banda de disco para carga de modelos IA.",
        ),
        ServiceRule(
            name="WSearch",
            display_name="Windows Search (Indexacion)",
            category="ai_free",
            recommended_startup="manual",
            risk=RiskLevel.MODERATE,
            stop_in_turbo=True,
            description="Evita picos de CPU/disco durante inferencia o entrenamiento.",
        ),
        ServiceRule(
            name="XblAuthManager",
            display_name="Administrador de autenticacion de Xbox Live",
            category="xbox",
            recommended_startup="manual",
            risk=RiskLevel.MODERATE,
            stop_in_turbo=True,
            description="Solo necesario para juegos de Xbox/Microsoft Store.",
        ),
        ServiceRule(
            name="XblGameSave",
            display_name="Partidas guardadas de Xbox Live",
            category="xbox",
            recommended_startup="manual",
            risk=RiskLevel.MODERATE,
            stop_in_turbo=True,
            description="Solo necesario para sincronizacion de partidas Xbox.",
        ),
        ServiceRule(
            name="Spooler",
            display_name="Cola de impresion",
            category="printing",
            recommended_startup="manual",
            risk=RiskLevel.MODERATE,
            stop_in_turbo=True,
            description="Pausable en modo turbo si no se esta imprimiendo.",
        ),
        ServiceRule(
            name="esrv_svc",
            display_name="Intel Energy Server Service (Telemetria)",
            category="telemetry",
            recommended_startup="manual",
            risk=RiskLevel.MODERATE,
            stop_in_turbo=True,
            description="Telemetria de energia Intel que consume ~200-330 MB de RAM en 2o plano.",
        ),
    ]


class ServiceOptimizer:
    """Audita y optimiza servicios del sistema con snapshot previo."""

    def __init__(
        self,
        backend: PlatformBackend,
        snapshot_manager: SnapshotManager,
        rules: list[ServiceRule] | None = None,
    ) -> None:
        self.backend = backend
        self.snapshot_manager = snapshot_manager
        self.rules = rules if rules is not None else default_windows_services()

    def audit(self, max_risk: RiskLevel = RiskLevel.MODERATE) -> list[dict[str, str]]:
        """Inspecciona el estado actual frente al recomendado sin aplicar cambios."""
        report: list[dict[str, str]] = []
        for rule in self.rules:
            if RISK_ORDER[rule.risk] > RISK_ORDER[max_risk]:
                continue
            status = self.backend.get_service_status(rule.name)
            report.append(
                {
                    "name": rule.name,
                    "display_name": rule.display_name,
                    "category": rule.category,
                    "risk": rule.risk.value,
                    "current_state": status.get("state", "UNKNOWN"),
                    "current_startup": status.get("startup", "unknown"),
                    "recommended_startup": rule.recommended_startup,
                }
            )
        return report

    def optimize(
        self,
        categories: list[str] | None = None,
        max_risk: RiskLevel = RiskLevel.SAFE,
        dry_run: bool = True,
    ) -> tuple[str | None, list[ServiceActionResult]]:
        """Aplica optimizaciones de servicios creando snapshot previo si dry_run=False."""
        cat_set = {c.lower() for c in categories} if categories else None
        results: list[ServiceActionResult] = []
        changes: list[TweakChange] = []

        for rule in self.rules:
            if RISK_ORDER[rule.risk] > RISK_ORDER[max_risk]:
                continue
            if cat_set and "all" not in cat_set and rule.category not in cat_set:
                continue

            current = self.backend.get_service_status(rule.name)
            prev_startup = current.get("startup", "unknown")
            prev_state = current.get("state", "UNKNOWN")

            if prev_startup == "unknown" and prev_state == "UNKNOWN":
                results.append(
                    ServiceActionResult(
                        name=rule.name,
                        previous_startup=prev_startup,
                        new_startup=prev_startup,
                        previous_state=prev_state,
                        new_state=prev_state,
                        changed=False,
                        dry_run=dry_run,
                        message="Servicio no presente en este equipo.",
                    )
                )
                continue

            needs_change = prev_startup != rule.recommended_startup or (
                rule.recommended_startup == "disabled" and prev_state == "RUNNING"
            )
            if not needs_change:
                results.append(
                    ServiceActionResult(
                        name=rule.name,
                        previous_startup=prev_startup,
                        new_startup=prev_startup,
                        previous_state=prev_state,
                        new_state=prev_state,
                        changed=False,
                        dry_run=dry_run,
                        message="Ya optimizado.",
                    )
                )
                continue

            if dry_run:
                results.append(
                    ServiceActionResult(
                        name=rule.name,
                        previous_startup=prev_startup,
                        new_startup=rule.recommended_startup,
                        previous_state=prev_state,
                        new_state="STOPPED" if rule.recommended_startup == "disabled" else prev_state,
                        changed=True,
                        dry_run=True,
                        message="Simulacion (dry-run).",
                    )
                )
                continue

            ok_cfg = self.backend.set_service_startup(rule.name, rule.recommended_startup)
            new_state = prev_state
            if ok_cfg and rule.recommended_startup == "disabled" and prev_state == "RUNNING":
                if self.backend.control_service(rule.name, "stop"):
                    new_state = "STOPPED"

            if ok_cfg:
                changes.append(
                    TweakChange(
                        kind="service",
                        target=rule.name,
                        key="startup",
                        previous_value=prev_startup,
                        new_value=rule.recommended_startup,
                        metadata={"previous_state": prev_state},
                    )
                )

            results.append(
                ServiceActionResult(
                    name=rule.name,
                    previous_startup=prev_startup,
                    new_startup=rule.recommended_startup if ok_cfg else prev_startup,
                    previous_state=prev_state,
                    new_state=new_state,
                    changed=ok_cfg,
                    dry_run=False,
                    message="Aplicado" if ok_cfg else "Error al modificar (requiere Admin)",
                )
            )

        snapshot_id = None
        if changes and not dry_run:
            snap = self.snapshot_manager.create_snapshot(
                operation="services_optimize",
                os_kind=self.backend.os_kind.value,
                changes=changes,
            )
            snapshot_id = snap.snapshot_id

        return snapshot_id, results
