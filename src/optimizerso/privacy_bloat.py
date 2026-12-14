"""Desactivacion reversible de telemetria/metricas y eliminacion de bloatware AppX."""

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


@dataclass(frozen=True)
class PrivacyRule:
    """Regla de privacidad, telemetria o permisos de Windows."""

    id: str
    root: str
    subkey: str
    name: str
    target_value: int
    reg_type: str
    risk: RiskLevel
    description: str


@dataclass(frozen=True)
class BloatAppRule:
    """Aplicacion preinstalada de Windows candidata a desinstalacion segura."""

    package_name: str
    display_name: str
    risk: RiskLevel
    description: str


PRIVACY_RULES: list[PrivacyRule] = [
    PrivacyRule(
        id="telemetry_allow",
        root="HKLM",
        subkey=r"SOFTWARE\Policies\Microsoft\Windows\DataCollection",
        name="AllowTelemetry",
        target_value=0,
        reg_type="REG_DWORD",
        risk=RiskLevel.SAFE,
        description="Reduce telemetria y metricas de diagnostico al minimo permitido.",
    ),
    PrivacyRule(
        id="telemetry_limit_logs",
        root="HKLM",
        subkey=r"SOFTWARE\Policies\Microsoft\Windows\DataCollection",
        name="LimitDiagnosticLogCollection",
        target_value=1,
        reg_type="REG_DWORD",
        risk=RiskLevel.SAFE,
        description="Limita la recoleccion de volcados y logs de diagnostico.",
    ),
    PrivacyRule(
        id="advertising_id",
        root="HKCU",
        subkey=r"SOFTWARE\Microsoft\Windows\CurrentVersion\AdvertisingInfo",
        name="Enabled",
        target_value=0,
        reg_type="REG_DWORD",
        risk=RiskLevel.SAFE,
        description="Desactiva el ID de publicidad para seguimiento entre aplicaciones.",
    ),
    PrivacyRule(
        id="tailored_experiences",
        root="HKCU",
        subkey=r"SOFTWARE\Microsoft\Windows\CurrentVersion\Privacy",
        name="TailoredExperiencesWithDiagnosticDataEnabled",
        target_value=0,
        reg_type="REG_DWORD",
        risk=RiskLevel.SAFE,
        description="Impide usar datos de diagnostico para anuncios y consejos.",
    ),
    PrivacyRule(
        id="feedback_frequency",
        root="HKCU",
        subkey=r"SOFTWARE\Microsoft\Siuf\Rules",
        name="NumberOfSIUFInPeriod",
        target_value=0,
        reg_type="REG_DWORD",
        risk=RiskLevel.SAFE,
        description="Desactiva solicitudes de comentarios/metricas de Microsoft.",
    ),
    PrivacyRule(
        id="input_ink_telemetry",
        root="HKCU",
        subkey=r"SOFTWARE\Microsoft\InputPersonalization",
        name="RestrictImplicitInkCollection",
        target_value=1,
        reg_type="REG_DWORD",
        risk=RiskLevel.SAFE,
        description="Desactiva recoleccion implicita de escritura a mano.",
    ),
    PrivacyRule(
        id="input_text_telemetry",
        root="HKCU",
        subkey=r"SOFTWARE\Microsoft\InputPersonalization",
        name="RestrictImplicitTextCollection",
        target_value=1,
        reg_type="REG_DWORD",
        risk=RiskLevel.SAFE,
        description="Desactiva recoleccion implicita de texto teclado.",
    ),
    PrivacyRule(
        id="input_harvest_contacts",
        root="HKCU",
        subkey=r"SOFTWARE\Microsoft\InputPersonalization\TrainedDataStore",
        name="HarvestContacts",
        target_value=0,
        reg_type="REG_DWORD",
        risk=RiskLevel.SAFE,
        description="Evita recopilar contactos para personalizacion de entrada.",
    ),
    PrivacyRule(
        id="silent_app_installs",
        root="HKCU",
        subkey=r"SOFTWARE\Microsoft\Windows\CurrentVersion\ContentDeliveryManager",
        name="SilentInstalledAppsEnabled",
        target_value=0,
        reg_type="REG_DWORD",
        risk=RiskLevel.SAFE,
        description="Impide que Windows instale apps promocionales en silencio.",
    ),
    PrivacyRule(
        id="start_suggestions",
        root="HKCU",
        subkey=r"SOFTWARE\Microsoft\Windows\CurrentVersion\ContentDeliveryManager",
        name="SystemPaneSuggestionsEnabled",
        target_value=0,
        reg_type="REG_DWORD",
        risk=RiskLevel.SAFE,
        description="Desactiva sugerencias y publicidad en el Menu Inicio.",
    ),
    PrivacyRule(
        id="activity_feed",
        root="HKLM",
        subkey=r"SOFTWARE\Policies\Microsoft\Windows\System",
        name="EnableActivityFeed",
        target_value=0,
        reg_type="REG_DWORD",
        risk=RiskLevel.SAFE,
        description="Desactiva el historial de actividad de Windows.",
    ),
    PrivacyRule(
        id="publish_activities",
        root="HKLM",
        subkey=r"SOFTWARE\Policies\Microsoft\Windows\System",
        name="PublishUserActivities",
        target_value=0,
        reg_type="REG_DWORD",
        risk=RiskLevel.SAFE,
        description="Impide publicar actividades del usuario en la nube.",
    ),
    PrivacyRule(
        id="bing_search_start",
        root="HKCU",
        subkey=r"SOFTWARE\Policies\Microsoft\Windows\Explorer",
        name="DisableSearchBoxSuggestions",
        target_value=1,
        reg_type="REG_DWORD",
        risk=RiskLevel.SAFE,
        description="Desactiva sugerencias web de Bing en la busqueda del Menu Inicio.",
    ),
    PrivacyRule(
        id="background_uwp_apps",
        root="HKCU",
        subkey=r"SOFTWARE\Microsoft\Windows\CurrentVersion\BackgroundAccessApplications",
        name="GlobalUserDisabled",
        target_value=1,
        reg_type="REG_DWORD",
        risk=RiskLevel.MODERATE,
        description="Revoca permiso global a apps UWP/Store para ejecutarse en segundo plano.",
    ),
]


BROWSER_RAM_AI_RULES: list[PrivacyRule] = [
    PrivacyRule(
        id="edge_startup_boost",
        root="HKLM",
        subkey=r"SOFTWARE\Policies\Microsoft\Edge",
        name="StartupBoostEnabled",
        target_value=0,
        reg_type="REG_DWORD",
        risk=RiskLevel.MODERATE,
        description="Desactiva la precarga en memoria de Microsoft Edge al iniciar Windows.",
    ),
    PrivacyRule(
        id="edge_background_mode",
        root="HKLM",
        subkey=r"SOFTWARE\Policies\Microsoft\Edge",
        name="BackgroundModeEnabled",
        target_value=0,
        reg_type="REG_DWORD",
        risk=RiskLevel.MODERATE,
        description="Cierra Microsoft Edge por completo al cerrar la ventana (libera RAM).",
    ),
    PrivacyRule(
        id="edge_copilot_sidebar",
        root="HKLM",
        subkey=r"SOFTWARE\Policies\Microsoft\Edge",
        name="HubsSidebarEnabled",
        target_value=0,
        reg_type="REG_DWORD",
        risk=RiskLevel.MODERATE,
        description="Desactiva la barra lateral y Copilot integrado en Edge.",
    ),
    PrivacyRule(
        id="edge_copilot_context",
        root="HKLM",
        subkey=r"SOFTWARE\Policies\Microsoft\Edge",
        name="CopilotCDPPageContext",
        target_value=0,
        reg_type="REG_DWORD",
        risk=RiskLevel.MODERATE,
        description="Impide compartir contexto de pestanas con Copilot.",
    ),
    PrivacyRule(
        id="edge_ai_compose",
        root="HKLM",
        subkey=r"SOFTWARE\Policies\Microsoft\Edge",
        name="ComposeInlineEnabled",
        target_value=0,
        reg_type="REG_DWORD",
        risk=RiskLevel.MODERATE,
        description="Desactiva el asistente de escritura IA integrado en Edge.",
    ),
    PrivacyRule(
        id="edge_local_ai_model",
        root="HKLM",
        subkey=r"SOFTWARE\Policies\Microsoft\Edge",
        name="GenAILocalFoundationalModelSettings",
        target_value=1,
        reg_type="REG_DWORD",
        risk=RiskLevel.MODERATE,
        description="Impide descargar/cargar modelos locales de IA del navegador en RAM/VRAM.",
    ),
    PrivacyRule(
        id="chrome_background_mode",
        root="HKLM",
        subkey=r"SOFTWARE\Policies\Google\Chrome",
        name="BackgroundModeEnabled",
        target_value=0,
        reg_type="REG_DWORD",
        risk=RiskLevel.MODERATE,
        description="Cierra Google Chrome por completo al cerrar la ventana.",
    ),
    PrivacyRule(
        id="chrome_local_ai_model",
        root="HKLM",
        subkey=r"SOFTWARE\Policies\Google\Chrome",
        name="GenAILocalFoundationalModelSettings",
        target_value=1,
        reg_type="REG_DWORD",
        risk=RiskLevel.MODERATE,
        description="Impide a Chrome cargar modelos locales de IA (Gemini Nano) en RAM/VRAM.",
    ),
    PrivacyRule(
        id="chrome_ai_write",
        root="HKLM",
        subkey=r"SOFTWARE\Policies\Google\Chrome",
        name="HelpMeWriteSettings",
        target_value=2,
        reg_type="REG_DWORD",
        risk=RiskLevel.MODERATE,
        description="Desactiva la funcion de escritura con IA en Chrome.",
    ),
    PrivacyRule(
        id="chrome_ai_themes",
        root="HKLM",
        subkey=r"SOFTWARE\Policies\Google\Chrome",
        name="CreateThemesSettings",
        target_value=2,
        reg_type="REG_DWORD",
        risk=RiskLevel.MODERATE,
        description="Desactiva la generacion de temas con IA en Chrome.",
    ),
]


BLOAT_APP_RULES: list[BloatAppRule] = [
    BloatAppRule("Microsoft.549981C3F5F10", "Cortana", RiskLevel.SAFE, "Asistente Cortana obsoleto."),
    BloatAppRule("Microsoft.BingNews", "Microsoft News / Bing News", RiskLevel.SAFE, "Noticias preinstaladas."),
    BloatAppRule("Microsoft.BingWeather", "El Tiempo (Bing Weather)", RiskLevel.SAFE, "Widget/app de clima."),
    BloatAppRule("Microsoft.GetHelp", "Obtener ayuda", RiskLevel.SAFE, "App de soporte de Microsoft."),
    BloatAppRule("Microsoft.Getstarted", "Sugerencias / Primeros pasos", RiskLevel.SAFE, "Guia inicial de Windows."),
    BloatAppRule(
        "Microsoft.MicrosoftSolitaireCollection",
        "Solitaire Collection",
        RiskLevel.SAFE,
        "Juegos promocionales con anuncios.",
    ),
    BloatAppRule("Microsoft.People", "Contactos (People)", RiskLevel.SAFE, "App de contactos integrada."),
    BloatAppRule(
        "Microsoft.WindowsFeedbackHub",
        "Centro de opiniones",
        RiskLevel.SAFE,
        "App de envio de feedback y telemetria.",
    ),
    BloatAppRule(
        "Microsoft.MixedReality.Portal",
        "Portal de Realidad Mixta",
        RiskLevel.SAFE,
        "Innecesario sin visor WMR.",
    ),
    BloatAppRule("Microsoft.Microsoft3DViewer", "Visor 3D", RiskLevel.SAFE, "Visor 3D preinstalado."),
    BloatAppRule("Clipchamp.Clipchamp", "Clipchamp", RiskLevel.MODERATE, "Editor de video promocional."),
    BloatAppRule(
        "Microsoft.YourPhone",
        "Enlace movil (Phone Link)",
        RiskLevel.MODERATE,
        "Sincronizacion con telefono en segundo plano.",
    ),
    BloatAppRule(
        "Microsoft.XboxGamingOverlay",
        "Xbox Game Bar Overlay",
        RiskLevel.MODERATE,
        "Overlay de Xbox Game Bar.",
    ),
    BloatAppRule("Microsoft.Copilot", "Microsoft Copilot", RiskLevel.MODERATE, "App Copilot preinstalada."),
    BloatAppRule("Microsoft.Windows.DevHome", "Dev Home", RiskLevel.MODERATE, "Panel Dev Home preinstalado."),
]


class PrivacyBloatOptimizer:
    """Gestiona privacidad/telemetria reversible y desinstalacion de bloatware UWP."""

    def __init__(
        self,
        backend: PlatformBackend,
        snapshot_manager: SnapshotManager,
    ) -> None:
        self.backend = backend
        self.snapshot_manager = snapshot_manager

    def audit_privacy(self, max_risk: RiskLevel = RiskLevel.MODERATE) -> list[dict[str, Any]]:
        """Inspecciona el estado actual de las claves de privacidad y telemetria."""
        items: list[dict[str, Any]] = []
        for rule in PRIVACY_RULES:
            if RISK_ORDER[rule.risk] > RISK_ORDER[max_risk]:
                continue
            cur = self.backend.read_registry_value(rule.root, rule.subkey, rule.name)
            cur_val = cur[0] if cur else None
            items.append(
                {
                    "id": rule.id,
                    "risk": rule.risk.value,
                    "current_value": cur_val,
                    "recommended_value": rule.target_value,
                    "already_hardened": cur_val == rule.target_value,
                    "description": rule.description,
                }
            )
        return items

    def apply_privacy(
        self,
        max_risk: RiskLevel = RiskLevel.SAFE,
        dry_run: bool = True,
    ) -> dict[str, Any]:
        """Desactiva telemetria, metricas y permisos de seguimiento con snapshot previo."""
        return self._apply_rules(
            PRIVACY_RULES,
            operation="privacy_hardening",
            max_risk=max_risk,
            dry_run=dry_run,
        )

    def apply_browser_ram_and_ai_tweaks(self, dry_run: bool = True) -> dict[str, Any]:
        """Desactiva Startup Boost, ejecucion en 2o plano y modos IA de Edge/Chrome."""
        return self._apply_rules(
            BROWSER_RAM_AI_RULES,
            operation="browser_ram_ai_hardening",
            max_risk=RiskLevel.MODERATE,
            dry_run=dry_run,
        )

    def _apply_rules(
        self,
        rules: list[PrivacyRule],
        operation: str,
        max_risk: RiskLevel = RiskLevel.SAFE,
        dry_run: bool = True,
    ) -> dict[str, Any]:
        changes: list[TweakChange] = []
        results: list[dict[str, Any]] = []

        for rule in rules:
            if RISK_ORDER[rule.risk] > RISK_ORDER[max_risk]:
                continue
            cur = self.backend.read_registry_value(rule.root, rule.subkey, rule.name)
            prev_val = cur[0] if cur else None
            if prev_val == rule.target_value:
                results.append(
                    {
                        "id": rule.id,
                        "status": "already_hardened",
                        "previous": prev_val,
                        "new": rule.target_value,
                    }
                )
                continue

            ok = True
            if not dry_run:
                ok = self.backend.write_registry_value(
                    rule.root, rule.subkey, rule.name, rule.target_value, rule.reg_type
                )
            if ok:
                changes.append(
                    TweakChange(
                        kind="registry",
                        target=rule.subkey,
                        key=rule.name,
                        previous_value=prev_val,
                        new_value=rule.target_value,
                        metadata={"root": rule.root, "reg_type": rule.reg_type},
                    )
                )
            results.append(
                {
                    "id": rule.id,
                    "status": "dry-run" if dry_run else ("applied" if ok else "failed"),
                    "previous": prev_val,
                    "new": rule.target_value,
                }
            )

        snapshot_id = None
        if changes and not dry_run:
            snap = self.snapshot_manager.create_snapshot(
                operation=operation,
                os_kind=self.backend.os_kind.value,
                changes=changes,
            )
            snapshot_id = snap.snapshot_id

        return {
            "dry_run": dry_run,
            "snapshot_id": snapshot_id,
            "results": results,
        }

    def audit_bloat_apps(self, max_risk: RiskLevel = RiskLevel.MODERATE) -> list[dict[str, Any]]:
        """Lista apps preinstaladas de Windows presentes en el equipo."""
        installed = {
            pkg["name"].lower(): pkg for pkg in self.backend.list_appx_packages()
        }
        found: list[dict[str, Any]] = []
        for rule in BLOAT_APP_RULES:
            if RISK_ORDER[rule.risk] > RISK_ORDER[max_risk]:
                continue
            pkg = installed.get(rule.package_name.lower())
            if not pkg:
                continue
            found.append(
                {
                    "package_name": rule.package_name,
                    "full_name": pkg.get("full_name", ""),
                    "display_name": rule.display_name,
                    "risk": rule.risk.value,
                    "description": rule.description,
                }
            )
        return found

    def remove_bloat_apps(
        self,
        targets: list[str] | None = None,
        max_risk: RiskLevel = RiskLevel.SAFE,
        deprovision: bool = False,
        dry_run: bool = True,
    ) -> dict[str, Any]:
        """Desinstala apps preinstaladas seleccionadas o hasta max_risk."""
        installed_bloat = self.audit_bloat_apps(max_risk=RiskLevel.MODERATE)
        target_set = {t.lower() for t in targets} if targets else None
        results: list[dict[str, Any]] = []

        for app in installed_bloat:
            app_risk = RiskLevel(app["risk"])
            if target_set is not None:
                if (
                    app["package_name"].lower() not in target_set
                    and app["display_name"].lower() not in target_set
                ):
                    continue
            elif RISK_ORDER[app_risk] > RISK_ORDER[max_risk]:
                continue

            if dry_run:
                results.append({**app, "status": "dry-run"})
                continue

            ok = self.backend.remove_appx_package(app["full_name"], deprovision=deprovision)
            results.append({**app, "status": "removed" if ok else "failed"})

        return {
            "dry_run": dry_run,
            "count": len(results),
            "results": results,
        }
