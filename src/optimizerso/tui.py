"""Menu interactivo en lenguaje natural con submenus completos para OptimizerSO."""

from __future__ import annotations

import os
import subprocess
import sys
from typing import Callable

from optimizerso import human_fmt
from optimizerso.backends.base import PlatformBackend
from optimizerso.cleaner import JunkCleaner
from optimizerso.gpu_drivers import GpuDriverOptimizer
from optimizerso.memory import MemoryOptimizer
from optimizerso.models import RiskLevel
from optimizerso.orphans import OrphanScanner
from optimizerso.overlays import OverlayOptimizer
from optimizerso.privacy_bloat import PrivacyBloatOptimizer
from optimizerso.services import ServiceOptimizer
from optimizerso.snapshot import SnapshotManager
from optimizerso.turbo import TurboManager


class InteractiveMenu:
    """Interfaz interactiva por secciones con simulacion y aplicacion directa."""

    def __init__(
        self,
        backend: PlatformBackend,
        snapshot_manager: SnapshotManager,
        input_fn: Callable[[str], str] = input,
        output_fn: Callable[[str], None] = print,
    ) -> None:
        self.backend = backend
        self.sm = snapshot_manager
        self.ask = input_fn
        self.say = output_fn

    def _pause(self) -> None:
        self.ask("\nPulsa ENTER para continuar...")

    def _confirm(self, prompt: str) -> bool:
        ans = self.ask(f"{prompt} (s/N): ").strip().lower()
        return ans in {"s", "si", "y", "yes"}

    def _parse_indices(self, raw: str, max_len: int) -> list[int]:
        indices: list[int] = []
        for part in raw.replace(" ", "").split(","):
            if not part.isdigit():
                continue
            idx = int(part) - 1
            if 0 <= idx < max_len and idx not in indices:
                indices.append(idx)
        return indices

    def _elevate_to_admin(self) -> bool:
        if os.name != "nt":
            self.say("Ejecuta el programa con sudo en Linux/macOS para privilegios elevados.")
            return False
        try:
            subprocess.Popen(
                [
                    "powershell",
                    "-NoProfile",
                    "-Command",
                    f"Start-Process -FilePath '{sys.executable}' -ArgumentList '-m optimizerso menu' -Verb RunAs",
                ],
                shell=False,
            )
            self.say("Se ha solicitado abrir una nueva ventana como Administrador.")
            return True
        except OSError as exc:
            self.say(f"No se pudo elevar permisos automaticamente: {exc}")
            return False

    def run(self) -> int:
        while True:
            is_admin = self.backend.is_admin()
            self.say("\n" + "=" * 62)
            self.say("               OptimizerSO - Menu Principal")
            self.say(f"  Permisos: {'ADMINISTRADOR' if is_admin else 'Usuario normal (algunas acciones requieren Admin)'}")
            self.say("=" * 62)
            self.say("  1. Ver estado del equipo, GPU y ajustes de IA")
            self.say("  2. Limpieza de archivos desechables (Temp, Updates, Shaders, IA)")
            self.say("  3. Restos de aplicaciones desinstaladas (AppData / ProgramData)")
            self.say("  4. Apps preinstaladas innecesarias (desinstalar bloatware)")
            self.say("  5. Servicios de Windows y Overlays sociales (Steam/Epic/GameBar)")
            self.say("  6. Privacidad, telemetria y permisos de Windows")
            self.say("  7. Modo Turbo temporal y optimizacion GPU / Drivers IA")
            self.say("  8. Snapshots y restauracion de cambios (Rollback)")
            self.say("  9. Memoria RAM (ver top consumidores y liberar memoria)")
            if not is_admin:
                self.say("  A. Reiniciar este menu como Administrador")
            self.say("  0. Salir")
            self.say("=" * 62)

            opt = self.ask("Elige una opcion: ").strip().lower()
            if opt == "0":
                self.say("Hasta pronto.")
                return 0
            if opt == "a" and not is_admin:
                if self._elevate_to_admin():
                    return 0
                self._pause()
                continue
            if opt == "1":
                hw = self.backend.detect_hardware().to_dict()
                hw["gpu_tuning"] = GpuDriverOptimizer(self.backend, self.sm).inspect_gpu_tuning()
                self.say("")
                self.say(human_fmt.format_info(hw))
                self._pause()
            elif opt == "2":
                self._menu_clean()
            elif opt == "3":
                self._menu_orphans()
            elif opt == "4":
                self._menu_bloat()
            elif opt == "5":
                self._menu_services_and_overlays()
            elif opt == "6":
                self._menu_privacy()
            elif opt == "7":
                self._menu_turbo_and_gpu()
            elif opt == "8":
                self._menu_snapshots()
            elif opt == "9":
                self._menu_ram()
            else:
                self.say("Opcion no valida.")

    def _menu_clean(self) -> None:
        cleaner = JunkCleaner()
        while True:
            self.say("\n--- LIMPIEZA DE ARCHIVOS DESECHABLES ---")
            self.say("  1. Simular limpieza completa (sistema, navegadores, shaders, IA)")
            self.say("  2. Limpiar SOLO temporales y navegadores (nivel seguro)")
            self.say("  3. Limpiar TODO (sistema, Updates, navegadores, shaders y caches IA)")
            self.say("  4. Elegir categorias concretas para limpiar")
            self.say("  0. Volver al menu principal")
            opt = self.ask("Elige una opcion: ").strip()

            if opt == "0":
                return
            if opt == "1":
                rep = cleaner.run(
                    categories=["system", "browser", "shader_cache", "ai_cache"],
                    max_risk=RiskLevel.MODERATE,
                    dry_run=True,
                )
                data = rep.to_dict()
                data["human_reclaimable"] = human_fmt.fmt_bytes(rep.total_bytes_reclaimable)
                self.say("\n" + human_fmt.format_clean(data))
                self._pause()
            elif opt == "2":
                if self._confirm("Se eliminaran archivos temporales y caches de navegadores. ¿Continuar?"):
                    rep = cleaner.run(
                        categories=["system", "browser"], max_risk=RiskLevel.SAFE, dry_run=False
                    )
                    data = rep.to_dict()
                    data["human_reclaimable"] = human_fmt.fmt_bytes(rep.total_bytes_reclaimable)
                    data["human_freed"] = human_fmt.fmt_bytes(rep.total_bytes_freed)
                    self.say("\n" + human_fmt.format_clean(data))
                    self._pause()
            elif opt == "3":
                if self._confirm("Se eliminaran temporales, caches de Windows Update, shaders y pip/uv. ¿Continuar?"):
                    rep = cleaner.run(
                        categories=["system", "browser", "shader_cache", "ai_cache"],
                        max_risk=RiskLevel.MODERATE,
                        dry_run=False,
                    )
                    data = rep.to_dict()
                    data["human_reclaimable"] = human_fmt.fmt_bytes(rep.total_bytes_reclaimable)
                    data["human_freed"] = human_fmt.fmt_bytes(rep.total_bytes_freed)
                    self.say("\n" + human_fmt.format_clean(data))
                    self._pause()
            elif opt == "4":
                self.say("Categorias disponibles: system, browser, shader_cache, ai_cache")
                cats_raw = self.ask("Escribe las categorias separadas por coma: ").strip()
                cats = [c.strip() for c in cats_raw.split(",") if c.strip()]
                if not cats:
                    continue
                dry = not self._confirm("¿Aplicar borrado real? (N = solo simular)")
                rep = cleaner.run(categories=cats, max_risk=RiskLevel.MODERATE, dry_run=dry)
                data = rep.to_dict()
                data["human_reclaimable"] = human_fmt.fmt_bytes(rep.total_bytes_reclaimable)
                data["human_freed"] = human_fmt.fmt_bytes(rep.total_bytes_freed)
                self.say("\n" + human_fmt.format_clean(data))
                self._pause()

    def _menu_orphans(self) -> None:
        scanner = OrphanScanner(self.backend)
        last_candidates: list[dict] = []
        while True:
            self.say("\n--- RESTOS DE APLICACIONES DESINSTALADAS ---")
            self.say("  1. Escanear carpetas huerfanas (AppData / ProgramData)")
            self.say("  2. Eliminar carpetas concretas por numero")
            self.say("  3. Eliminar TODAS las carpetas detectadas")
            self.say("  0. Volver al menu principal")
            opt = self.ask("Elige una opcion: ").strip()

            if opt == "0":
                return
            if opt == "1":
                res = scanner.scan(min_age_days=7)
                last_candidates = res.get("candidates", [])
                self.say(
                    f"\nCarpetas candidatas: {res['candidates_count']} | "
                    f"Recuperable: {res['total_mb_reclaimable']} MB"
                )
                for idx, c in enumerate(last_candidates, 1):
                    self.say(
                        f"  [{idx}] {c['name']} | {c['size_mb']} MB ({c['files']} archivos) | "
                        f"Ult. modif: {c['last_modified']} | {c['path']}"
                    )
                self._pause()
            elif opt in {"2", "3"}:
                if not last_candidates:
                    res = scanner.scan(min_age_days=7)
                    last_candidates = res.get("candidates", [])
                if not last_candidates:
                    self.say("No hay carpetas huerfanas detectadas.")
                    self._pause()
                    continue
                if opt == "2":
                    for idx, c in enumerate(last_candidates, 1):
                        self.say(f"  [{idx}] {c['name']} ({c['size_mb']} MB)")
                    raw = self.ask("Indica los numeros a borrar (ej. 1,3): ").strip()
                    idxs = self._parse_indices(raw, len(last_candidates))
                    if not idxs:
                        self.say("No se selecciono ningun elemento valido.")
                        continue
                    targets = [last_candidates[i]["path"] for i in idxs]
                    if self._confirm(f"¿Eliminar permanentemente {len(targets)} carpeta(s)?"):
                        out = scanner.clean(targets=targets, dry_run=False)
                        self.say("\n" + human_fmt.format_orphans(out, "clean"))
                        last_candidates = []
                        self._pause()
                else:
                    if self._confirm(
                        f"¿Eliminar TODAS las {len(last_candidates)} carpetas detectadas?"
                    ):
                        out = scanner.clean(allow_all=True, dry_run=False)
                        self.say("\n" + human_fmt.format_orphans(out, "clean"))
                        last_candidates = []
                        self._pause()

    def _menu_bloat(self) -> None:
        bloat = PrivacyBloatOptimizer(self.backend, self.sm)
        last_apps: list[dict] = []
        while True:
            self.say("\n--- APPS PREINSTALADAS INNECESARIAS (BLOATWARE) ---")
            self.say("  1. Detectar apps preinstaladas presentes")
            self.say("  2. Desinstalar apps concretas por numero")
            self.say("  3. Desinstalar todas las seguras [safe]")
            self.say("  4. Desinstalar todas las detectadas [safe + moderate]")
            self.say("  0. Volver al menu principal")
            opt = self.ask("Elige una opcion: ").strip()

            if opt == "0":
                return
            if opt == "1":
                last_apps = bloat.audit_bloat_apps(max_risk=RiskLevel.MODERATE)
                self.say(f"\nApps detectadas ({len(last_apps)}):")
                for idx, a in enumerate(last_apps, 1):
                    self.say(
                        f"  [{idx}] {a['display_name']} [{a['risk']}] ({a['package_name']}) - {a['description']}"
                    )
                if not last_apps:
                    self.say("No hay bloatware detectado de la lista curada.")
                self._pause()
            elif opt == "2":
                if not last_apps:
                    last_apps = bloat.audit_bloat_apps(max_risk=RiskLevel.MODERATE)
                if not last_apps:
                    self.say("No hay apps para desinstalar.")
                    self._pause()
                    continue
                for idx, a in enumerate(last_apps, 1):
                    self.say(f"  [{idx}] {a['display_name']} [{a['risk']}]")
                raw = self.ask("Indica los numeros a desinstalar (ej. 1,2,4): ").strip()
                idxs = self._parse_indices(raw, len(last_apps))
                if not idxs:
                    self.say("No se selecciono ningun numero valido.")
                    continue
                targets = [last_apps[i]["package_name"] for i in idxs]
                if self._confirm(f"¿Desinstalar {len(targets)} app(s) seleccionada(s)?"):
                    res = bloat.remove_bloat_apps(targets=targets, dry_run=False)
                    self.say("\n" + human_fmt.format_bloat(res, "remove"))
                    last_apps = []
                    self._pause()
            elif opt == "3":
                if self._confirm("¿Desinstalar todas las apps preinstaladas de nivel seguro [safe]?"):
                    res = bloat.remove_bloat_apps(max_risk=RiskLevel.SAFE, dry_run=False)
                    self.say("\n" + human_fmt.format_bloat(res, "remove"))
                    last_apps = []
                    self._pause()
            elif opt == "4":
                if self._confirm("¿Desinstalar TODAS las apps detectadas [safe + moderate]?"):
                    res = bloat.remove_bloat_apps(max_risk=RiskLevel.MODERATE, dry_run=False)
                    self.say("\n" + human_fmt.format_bloat(res, "remove"))
                    last_apps = []
                    self._pause()

    def _menu_services_and_overlays(self) -> None:
        srv = ServiceOptimizer(self.backend, self.sm)
        ov = OverlayOptimizer(self.backend, self.sm)
        while True:
            self.say("\n--- SERVICIOS Y OVERLAYS SOCIALES ---")
            self.say("  1. Auditar servicios de Windows")
            self.say("  2. Optimizar servicios seguros [safe] (desactiva arranque automatico)")
            self.say("  3. Optimizar servicios + SysMain/WSearch/Xbox [moderate]")
            self.say("  4. Auditar overlays sociales activos (Steam, Epic, GameBar, NVIDIA)")
            self.say("  5. Cerrar overlays seguros y desactivar GameDVR")
            self.say("  6. Cerrar overlays (incl. steamwebhelper y NVIDIA) y desactivar GameDVR")
            self.say("  0. Volver al menu principal")
            opt = self.ask("Elige una opcion: ").strip()

            if opt == "0":
                return
            if opt == "1":
                self.say("\n" + human_fmt.format_services_audit({"services": srv.audit(RiskLevel.MODERATE)}))
                self._pause()
            elif opt in {"2", "3"}:
                risk = RiskLevel.SAFE if opt == "2" else RiskLevel.MODERATE
                if self._confirm(f"¿Optimizar servicios (nivel {risk.value}) guardando snapshot previo?"):
                    snap_id, res = srv.optimize(max_risk=risk, dry_run=False)
                    self.say(
                        "\n"
                        + human_fmt.format_services_optimize(
                            {"snapshot_id": snap_id, "results": [r.__dict__ for r in res]}
                        )
                    )
                    self._pause()
            elif opt == "4":
                self.say("\n" + human_fmt.format_overlays(ov.audit(), "audit"))
                self._pause()
            elif opt in {"5", "6"}:
                risk = RiskLevel.SAFE if opt == "5" else RiskLevel.MODERATE
                if self._confirm(f"¿Desactivar GameDVR y cerrar overlays (nivel {risk.value})?"):
                    res = ov.optimize(
                        stop_processes=True, disable_gamedvr=True, max_risk=risk, dry_run=False
                    )
                    self.say("\n" + human_fmt.format_overlays(res, "optimize"))
                    self._pause()

    def _menu_privacy(self) -> None:
        priv = PrivacyBloatOptimizer(self.backend, self.sm)
        while True:
            self.say("\n--- PRIVACIDAD, TELEMETRIA Y PERMISOS ---")
            self.say("  1. Auditar estado actual de telemetria y permisos")
            self.say("  2. Desactivar telemetria y metricas [safe] (reversible)")
            self.say("  3. Desactivar telemetria + apps UWP en 2o plano [moderate] (reversible)")
            self.say("  0. Volver al menu principal")
            opt = self.ask("Elige una opcion: ").strip()

            if opt == "0":
                return
            if opt == "1":
                self.say(
                    "\n" + human_fmt.format_privacy({"privacy": priv.audit_privacy(RiskLevel.MODERATE)}, "audit")
                )
                self._pause()
            elif opt in {"2", "3"}:
                risk = RiskLevel.SAFE if opt == "2" else RiskLevel.MODERATE
                if self._confirm(f"¿Aplicar endurecimiento de privacidad ({risk.value}) con snapshot?"):
                    res = priv.apply_privacy(max_risk=risk, dry_run=False)
                    self.say("\n" + human_fmt.format_privacy(res, "apply"))
                    self._pause()

    def _menu_turbo_and_gpu(self) -> None:
        turbo = TurboManager(self.backend, self.sm)
        gpu = GpuDriverOptimizer(self.backend, self.sm)
        while True:
            self.say("\n--- MODO TURBO Y OPTIMIZACION GPU / DRIVERS IA ---")
            self.say("  1. Ver estado del Modo Turbo y parametros GPU/TDR/HAGS")
            self.say("  2. Activar Modo Turbo temporal (elige duracion)")
            self.say("  3. Desactivar Modo Turbo y restaurar sistema")
            self.say("  4. Optimizar GPU/Drivers para IA (TdrDelay=30s, HAGS=On)")
            self.say("  5. Auditar y limpiar drivers de GPU antiguos duplicados (DriverStore)")
            self.say("  0. Volver al menu principal")
            opt = self.ask("Elige una opcion: ").strip()

            if opt == "0":
                return
            if opt == "1":
                self.say("\n" + human_fmt.format_turbo(turbo.status().to_dict(), "status"))
                self.say("")
                self.say(human_fmt.format_gpu(gpu.inspect_gpu_tuning(), "inspect"))
                self._pause()
            elif opt == "2":
                mins_raw = self.ask("Duracion estimada en minutos [60]: ").strip()
                mins = int(mins_raw) if mins_raw.isdigit() else 60
                if self._confirm(f"¿Activar Modo Turbo durante {mins} minutos?"):
                    st = turbo.activate(duration_minutes=mins, dry_run=False)
                    self.say("\n" + human_fmt.format_turbo(st.to_dict(), "on"))
                    self._pause()
            elif opt == "3":
                if self._confirm("¿Desactivar Modo Turbo y revertir cambios?"):
                    res = turbo.deactivate(dry_run=False)
                    self.say("\n" + human_fmt.format_turbo(res, "off"))
                    self._pause()
            elif opt == "4":
                tdr_raw = self.ask("Segundos para TdrDelay [30]: ").strip()
                tdr = int(tdr_raw) if tdr_raw.isdigit() else 30
                nv_pm = self._confirm("¿Intentar activar persistence mode en NVIDIA (si aplica)?")
                if self._confirm(f"¿Aplicar perfil GPU IA (TdrDelay={tdr}s, HAGS=On)?"):
                    res = gpu.apply_ai_gpu_profile(
                        tdr_seconds=tdr, enable_hags=True, nvidia_persistence=nv_pm, dry_run=False
                    )
                    self.say("\n" + human_fmt.format_gpu(res, "ai-tune"))
                    self._pause()
            elif opt == "5":
                audit = gpu.audit_drivers(gpu_only=True)
                self.say("\n" + human_fmt.format_gpu(audit, "drivers-audit"))
                if audit.get("obsolete_candidates") and self._confirm(
                    "¿Eliminar los paquetes antiguos duplicados listados?"
                ):
                    clean_res = gpu.clean_old_gpu_drivers(dry_run=False)
                    self.say("\n" + human_fmt.format_gpu(clean_res, "drivers-clean"))
                self._pause()

    def _menu_snapshots(self) -> None:
        while True:
            snaps = self.sm.list_snapshots()
            self.say("\n--- SNAPSHOTS Y RESTAURACION (ROLLBACK) ---")
            if not snaps:
                self.say("No hay snapshots guardados todavia.")
                self._pause()
                return
            for idx, s in enumerate(snaps, 1):
                estado = "Revertido" if s.rolled_back else "Activo"
                self.say(
                    f"  [{idx}] {s.snapshot_id} | {s.operation} | {len(s.changes)} cambio(s) | {estado}"
                )
            self.say("  0. Volver al menu principal")
            raw = self.ask("Elige el numero del snapshot a revertir (0 para volver): ").strip()
            if raw == "0":
                return
            idxs = self._parse_indices(raw, len(snaps))
            if not idxs:
                self.say("Numero no valido.")
                continue
            target = snaps[idxs[0]]
            if self._confirm(f"¿Revertir snapshot {target.snapshot_id} ({target.operation})?"):
                res = self.sm.rollback(target.snapshot_id, self.backend, dry_run=False)
                self.say(
                    "\n"
                    + human_fmt.format_snapshots(
                        {"snapshot_id": target.snapshot_id, "results": res}, "rollback"
                    )
                )
                self._pause()

    def _menu_ram(self) -> None:
        mem = MemoryOptimizer(self.backend)
        priv = PrivacyBloatOptimizer(self.backend, self.sm)
        while True:
            self.say("\n--- MEMORIA RAM: DIAGNOSTICO Y LIBERACION ---")
            self.say("  1. Ver uso de RAM y los 12 mayores consumidores actuales")
            self.say("  2. Liberar RAM segura (recortar memoria + procesos prescindibles [safe])")
            self.say("  3. Liberar RAM profunda (incl. WebView2/steamwebhelper + SysMain + esrv_svc)")
            self.say("  4. Solo recortar memoria de trabajo (sin cerrar ningun proceso)")
            self.say("  5. Apagar WSL2 (wsl --shutdown) para liberar RAM de vmmem")
            self.say("  6. Desactivar Startup Boost, 2o plano y modos IA de Edge/Chrome (con snapshot)")
            self.say("  0. Volver al menu principal")
            opt = self.ask("Elige una opcion: ").strip()

            if opt == "0":
                return
            if opt == "1":
                self.say("\n" + human_fmt.format_ram(mem.inspect(top_n=12), "inspect"))
                self._pause()
            elif opt == "2":
                if self._confirm("¿Recortar memoria y cerrar procesos secundarios seguros (Widgets, PhoneLink, Overlays)?"):
                    res = mem.optimize(
                        stop_hogs=True, max_risk=RiskLevel.SAFE, stop_sysmain=True, dry_run=False
                    )
                    self.say("\n" + human_fmt.format_ram(res, "optimize"))
                    self._pause()
            elif opt == "3":
                if self._confirm("¿Liberacion profunda (cierra tambien WebView2/steamwebhelper y detiene SysMain/esrv_svc)?"):
                    res = mem.optimize(
                        stop_hogs=True, max_risk=RiskLevel.MODERATE, stop_sysmain=True, dry_run=False
                    )
                    self.say("\n" + human_fmt.format_ram(res, "optimize"))
                    self._pause()
            elif opt == "4":
                res = mem.optimize(
                    stop_hogs=False, max_risk=RiskLevel.SAFE, stop_sysmain=False, dry_run=False
                )
                self.say("\n" + human_fmt.format_ram(res, "optimize"))
                self._pause()
            elif opt == "5":
                if self._confirm("¿Apagar instancias WSL2 (wsl --shutdown) para liberar RAM de vmmem?"):
                    res = mem.optimize(
                        stop_hogs=False,
                        max_risk=RiskLevel.SAFE,
                        stop_sysmain=False,
                        shutdown_wsl=True,
                        dry_run=False,
                    )
                    self.say("\n" + human_fmt.format_ram(res, "optimize"))
                    self._pause()
            elif opt == "6":
                if self._confirm("¿Desactivar Startup Boost, 2o plano y modos IA de Edge/Chrome (requiere Admin)?"):
                    res = priv.apply_browser_ram_and_ai_tweaks(dry_run=False)
                    self.say("\n" + human_fmt.format_privacy(res, "apply"))
                    self._pause()
