"""Interfaz de linea de comandos (CLI) para OptimizerSO."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any, Callable

from optimizerso import __version__, human_fmt
from optimizerso.backends import get_backend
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
from optimizerso.tui import InteractiveMenu
from optimizerso.turbo import TurboManager


def _print_output(
    data: Any,
    as_json: bool,
    human_formatter: Callable[[Any], str] | None = None,
) -> None:
    if as_json:
        print(json.dumps(data, indent=2, ensure_ascii=False))
        return
    if human_formatter is not None:
        print(human_formatter(data))
        return
    print(data)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="optimizerso",
        description="OptimizerSO: optimizacion de SO, limpieza, modo turbo y ajuste GPU/IA.",
    )
    parser.add_argument("--version", action="version", version=f"OptimizerSO {__version__}")
    parser.add_argument("--json", action="store_true", help="Imprime salida en formato JSON.")

    sub = parser.add_subparsers(dest="command", required=False)

    # menu
    sub.add_parser("menu", help="Abre el menu interactivo completo por secciones.")

    # info
    sub.add_parser("info", help="Muestra perfil de hardware, GPUs y estado del sistema.")

    # clean
    p_clean = sub.add_parser("clean", help="Escanea o limpia archivos desechables y caches.")
    p_clean.add_argument(
        "--categories",
        default="all",
        help="Categorias separadas por coma: system,browser,shader_cache,ai_cache,all",
    )
    p_clean.add_argument(
        "--risk",
        choices=["safe", "moderate", "aggressive"],
        default="safe",
        help="Nivel maximo de riesgo permitido (por defecto: safe).",
    )
    p_clean.add_argument(
        "--apply",
        action="store_true",
        help="Aplica la eliminacion real (sin este flag solo simula en dry-run).",
    )

    # services
    p_srv = sub.add_parser("services", help="Audita u optimiza servicios del sistema.")
    srv_sub = p_srv.add_subparsers(dest="services_cmd", required=True)
    p_srv_audit = srv_sub.add_parser("audit", help="Lista estado actual vs recomendado.")
    p_srv_audit.add_argument("--risk", choices=["safe", "moderate", "aggressive"], default="moderate")

    p_srv_opt = srv_sub.add_parser("optimize", help="Optimiza servicios creando snapshot.")
    p_srv_opt.add_argument("--categories", default="all")
    p_srv_opt.add_argument("--risk", choices=["safe", "moderate", "aggressive"], default="safe")
    p_srv_opt.add_argument("--apply", action="store_true", help="Aplica cambios reales.")

    # turbo
    p_turbo = sub.add_parser("turbo", help="Gestiona el Modo Turbo temporal.")
    turbo_sub = p_turbo.add_subparsers(dest="turbo_cmd", required=True)
    turbo_sub.add_parser("status", help="Consulta si el modo turbo esta activo.")
    p_t_on = turbo_sub.add_parser("on", help="Activa el modo turbo temporal.")
    p_t_on.add_argument("--minutes", type=int, default=60, help="Duracion estimada en minutos.")
    p_t_on.add_argument("--apply", action="store_true", help="Aplica el modo turbo real.")
    p_t_off = turbo_sub.add_parser("off", help="Desactiva el modo turbo y revierte cambios.")
    p_t_off.add_argument("--apply", action="store_true", help="Revierte cambios reales.")

    # gpu
    p_gpu = sub.add_parser("gpu", help="Optimizacion de drivers, GPU y perfil para IA.")
    gpu_sub = p_gpu.add_subparsers(dest="gpu_cmd", required=True)
    gpu_sub.add_parser("inspect", help="Inspecciona GPUs, HAGS y valores TDR.")
    p_gpu_ai = gpu_sub.add_parser("ai-tune", help="Aplica perfil GPU/driver para cargas IA.")
    p_gpu_ai.add_argument("--tdr", type=int, default=30, help="Segundos TdrDelay (2-300).")
    p_gpu_ai.add_argument("--no-hags", action="store_true", help="No activar HAGS.")
    p_gpu_ai.add_argument("--nvidia-pm", action="store_true", help="Activar persistence mode NVIDIA.")
    p_gpu_ai.add_argument("--apply", action="store_true", help="Aplica cambios reales.")
    gpu_sub.add_parser("drivers-audit", help="Detecta drivers de GPU duplicados en DriverStore.")
    p_drv_clean = gpu_sub.add_parser("drivers-clean", help="Elimina versiones antiguas de drivers GPU.")
    p_drv_clean.add_argument("--apply", action="store_true", help="Elimina paquetes reales.")

    # snapshots
    p_snap = sub.add_parser("snapshots", help="Lista o revierte snapshots guardados.")
    snap_sub = p_snap.add_subparsers(dest="snap_cmd", required=True)
    snap_sub.add_parser("list", help="Lista snapshots disponibles.")
    p_snap_rb = snap_sub.add_parser("rollback", help="Revierte un snapshot por ID.")
    p_snap_rb.add_argument("snapshot_id", help="Identificador del snapshot.")
    p_snap_rb.add_argument("--apply", action="store_true", help="Ejecuta el rollback real.")

    # overlays
    p_ov = sub.add_parser("overlays", help="Audita y desactiva overlays sociales (Steam/Epic/GameBar).")
    ov_sub = p_ov.add_subparsers(dest="ov_cmd", required=True)
    ov_sub.add_parser("audit", help="Lista overlays activos y su consumo de RAM.")
    p_ov_opt = ov_sub.add_parser("optimize", help="Desactiva GameDVR y cierra overlays auxiliares.")
    p_ov_opt.add_argument("--risk", choices=["safe", "moderate"], default="safe")
    p_ov_opt.add_argument("--no-kill", action="store_true", help="No cerrar procesos activos.")
    p_ov_opt.add_argument("--no-gamedvr", action="store_true", help="No modificar registro GameDVR.")
    p_ov_opt.add_argument("--apply", action="store_true", help="Aplica cambios reales.")

    # orphans
    p_orp = sub.add_parser("orphans", help="Detecta y limpia restos de apps desinstaladas.")
    orp_sub = p_orp.add_subparsers(dest="orp_cmd", required=True)
    p_orp_audit = orp_sub.add_parser("audit", help="Lista restos en simulacion (ruta, tamano, fecha).")
    p_orp_audit.add_argument("--min-age-days", type=int, default=7, help="Antiguedad minima en dias.")
    p_orp_clean = orp_sub.add_parser("clean", help="Elimina restos seleccionados o todos.")
    p_orp_clean.add_argument("--target", action="append", help="Nombre o ruta exacta a borrar (repetible).")
    p_orp_clean.add_argument("--all-orphans", action="store_true", help="Permite borrar todos los listados.")
    p_orp_clean.add_argument("--min-age-days", type=int, default=7)
    p_orp_clean.add_argument("--apply", action="store_true", help="Aplica el borrado real.")

    # privacy
    p_priv = sub.add_parser("privacy", help="Desactiva metricas, telemetria y permisos de seguimiento.")
    priv_sub = p_priv.add_subparsers(dest="priv_cmd", required=True)
    p_priv_audit = priv_sub.add_parser("audit", help="Audita claves de telemetria y privacidad.")
    p_priv_audit.add_argument("--risk", choices=["safe", "moderate"], default="moderate")
    p_priv_apply = priv_sub.add_parser("apply", help="Aplica endurecimiento de privacidad con snapshot.")
    p_priv_apply.add_argument("--risk", choices=["safe", "moderate"], default="safe")
    p_priv_apply.add_argument("--apply", action="store_true", help="Aplica cambios reales.")
    p_priv_br = priv_sub.add_parser("browsers", help="Desactiva Startup Boost, 2o plano y modos IA de Edge/Chrome.")
    p_priv_br.add_argument("--apply", action="store_true", help="Aplica cambios reales.")

    # bloat
    p_bloat = sub.add_parser("bloat", help="Lista o desinstala apps preinstaladas innecesarias.")
    bloat_sub = p_bloat.add_subparsers(dest="bloat_cmd", required=True)
    p_bloat_audit = bloat_sub.add_parser("audit", help="Lista bloatware UWP/AppX instalado.")
    p_bloat_audit.add_argument("--risk", choices=["safe", "moderate"], default="moderate")
    p_bloat_rm = bloat_sub.add_parser("remove", help="Desinstala bloatware seleccionado o por riesgo.")
    p_bloat_rm.add_argument("--target", action="append", help="Nombre de paquete o app (repetible).")
    p_bloat_rm.add_argument("--risk", choices=["safe", "moderate"], default="safe")
    p_bloat_rm.add_argument("--deprovision", action="store_true", help="Evita reinstalacion en nuevos usuarios.")
    p_bloat_rm.add_argument("--apply", action="store_true", help="Desinstala realmente.")

    # ram
    p_ram = sub.add_parser("ram", help="Analiza consumidores de RAM y libera memoria.")
    ram_sub = p_ram.add_subparsers(dest="ram_cmd", required=True)
    p_ram_insp = ram_sub.add_parser("inspect", help="Muestra uso de RAM y top procesos.")
    p_ram_insp.add_argument("--top", type=int, default=12)
    p_ram_opt = ram_sub.add_parser("optimize", help="Recorta working sets y cierra procesos prescindibles.")
    p_ram_opt.add_argument("--risk", choices=["safe", "moderate"], default="safe")
    p_ram_opt.add_argument("--no-hogs", action="store_true", help="No cerrar procesos secundarios.")
    p_ram_opt.add_argument("--no-sysmain", action="store_true", help="No detener SysMain.")
    p_ram_opt.add_argument("--wsl", action="store_true", help="Ejecuta wsl --shutdown para liberar RAM de vmmem.")
    p_ram_opt.add_argument("--apply", action="store_true", help="Aplica la liberacion real.")

    return parser


def run_cli(
    argv: list[str] | None = None,
    backend: PlatformBackend | None = None,
    snapshot_manager: SnapshotManager | None = None,
) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    be = backend or get_backend()
    sm = snapshot_manager or SnapshotManager()

    if args.command in (None, "menu"):
        return InteractiveMenu(be, sm).run()

    if args.command == "info":
        hw = be.detect_hardware().to_dict()
        gpu_opt = GpuDriverOptimizer(be, sm)
        hw["gpu_tuning"] = gpu_opt.inspect_gpu_tuning()
        _print_output(hw, args.json, human_fmt.format_info)
        return 0

    if args.command == "clean":
        cats = [c.strip() for c in args.categories.split(",") if c.strip()]
        cleaner = JunkCleaner()
        report = cleaner.run(
            categories=cats,
            max_risk=RiskLevel(args.risk),
            dry_run=not args.apply,
        )
        data = report.to_dict()
        data["human_reclaimable"] = human_fmt.fmt_bytes(report.total_bytes_reclaimable)
        data["human_freed"] = human_fmt.fmt_bytes(report.total_bytes_freed)
        _print_output(data, args.json, human_fmt.format_clean)
        return 0

    if args.command == "services":
        srv = ServiceOptimizer(be, sm)
        if args.services_cmd == "audit":
            res = srv.audit(max_risk=RiskLevel(args.risk))
            _print_output({"services": res}, args.json, human_fmt.format_services_audit)
            return 0
        if args.services_cmd == "optimize":
            cats = [c.strip() for c in args.categories.split(",") if c.strip()]
            snap_id, res = srv.optimize(
                categories=cats,
                max_risk=RiskLevel(args.risk),
                dry_run=not args.apply,
            )
            _print_output(
                {"snapshot_id": snap_id, "results": [r.__dict__ for r in res]},
                args.json,
                human_fmt.format_services_optimize,
            )
            return 0

    if args.command == "turbo":
        turbo = TurboManager(be, sm)
        if args.turbo_cmd == "status":
            _print_output(
                turbo.status().to_dict(), args.json, lambda d: human_fmt.format_turbo(d, "status")
            )
            return 0
        if args.turbo_cmd == "on":
            st = turbo.activate(duration_minutes=args.minutes, dry_run=not args.apply)
            _print_output(st.to_dict(), args.json, lambda d: human_fmt.format_turbo(d, "on"))
            return 0
        if args.turbo_cmd == "off":
            res = turbo.deactivate(dry_run=not args.apply)
            _print_output(res, args.json, lambda d: human_fmt.format_turbo(d, "off"))
            return 0

    if args.command == "gpu":
        gpu_opt = GpuDriverOptimizer(be, sm)
        if args.gpu_cmd == "inspect":
            _print_output(
                gpu_opt.inspect_gpu_tuning(),
                args.json,
                lambda d: human_fmt.format_gpu(d, "inspect"),
            )
            return 0
        if args.gpu_cmd == "ai-tune":
            res = gpu_opt.apply_ai_gpu_profile(
                tdr_seconds=args.tdr,
                enable_hags=not args.no_hags,
                nvidia_persistence=args.nvidia_pm,
                dry_run=not args.apply,
            )
            _print_output(res, args.json, lambda d: human_fmt.format_gpu(d, "ai-tune"))
            return 0
        if args.gpu_cmd == "drivers-audit":
            _print_output(
                gpu_opt.audit_drivers(gpu_only=True),
                args.json,
                lambda d: human_fmt.format_gpu(d, "drivers-audit"),
            )
            return 0
        if args.gpu_cmd == "drivers-clean":
            _print_output(
                gpu_opt.clean_old_gpu_drivers(dry_run=not args.apply),
                args.json,
                lambda d: human_fmt.format_gpu(d, "drivers-clean"),
            )
            return 0

    if args.command == "snapshots":
        if args.snap_cmd == "list":
            snaps = [
                {
                    "snapshot_id": s.snapshot_id,
                    "created_at": s.created_at,
                    "operation": s.operation,
                    "changes": len(s.changes),
                    "rolled_back": s.rolled_back,
                }
                for s in sm.list_snapshots()
            ]
            _print_output(
                {"snapshots": snaps},
                args.json,
                lambda d: human_fmt.format_snapshots(d, "list"),
            )
            return 0
        if args.snap_cmd == "rollback":
            res = sm.rollback(args.snapshot_id, be, dry_run=not args.apply)
            _print_output(
                {"snapshot_id": args.snapshot_id, "results": res},
                args.json,
                lambda d: human_fmt.format_snapshots(d, "rollback"),
            )
            return 0

    if args.command == "overlays":
        ov_opt = OverlayOptimizer(be, sm)
        if args.ov_cmd == "audit":
            _print_output(
                ov_opt.audit(), args.json, lambda d: human_fmt.format_overlays(d, "audit")
            )
            return 0
        if args.ov_cmd == "optimize":
            res = ov_opt.optimize(
                stop_processes=not args.no_kill,
                disable_gamedvr=not args.no_gamedvr,
                max_risk=RiskLevel(args.risk),
                dry_run=not args.apply,
            )
            _print_output(res, args.json, lambda d: human_fmt.format_overlays(d, "optimize"))
            return 0

    if args.command == "orphans":
        scanner = OrphanScanner(be)
        if args.orp_cmd == "audit":
            _print_output(
                scanner.scan(min_age_days=args.min_age_days),
                args.json,
                lambda d: human_fmt.format_orphans(d, "audit"),
            )
            return 0
        if args.orp_cmd == "clean":
            res = scanner.clean(
                targets=args.target,
                allow_all=args.all_orphans,
                min_age_days=args.min_age_days,
                dry_run=not args.apply,
            )
            _print_output(res, args.json, lambda d: human_fmt.format_orphans(d, "clean"))
            return 0

    if args.command == "privacy":
        priv = PrivacyBloatOptimizer(be, sm)
        if args.priv_cmd == "audit":
            _print_output(
                {"privacy": priv.audit_privacy(max_risk=RiskLevel(args.risk))},
                args.json,
                lambda d: human_fmt.format_privacy(d, "audit"),
            )
            return 0
        if args.priv_cmd == "apply":
            _print_output(
                priv.apply_privacy(max_risk=RiskLevel(args.risk), dry_run=not args.apply),
                args.json,
                lambda d: human_fmt.format_privacy(d, "apply"),
            )
            return 0
        if args.priv_cmd == "browsers":
            _print_output(
                priv.apply_browser_ram_and_ai_tweaks(dry_run=not args.apply),
                args.json,
                lambda d: human_fmt.format_privacy(d, "apply"),
            )
            return 0

    if args.command == "bloat":
        bloat = PrivacyBloatOptimizer(be, sm)
        if args.bloat_cmd == "audit":
            _print_output(
                {"bloat_apps": bloat.audit_bloat_apps(max_risk=RiskLevel(args.risk))},
                args.json,
                lambda d: human_fmt.format_bloat(d, "audit"),
            )
            return 0
        if args.bloat_cmd == "remove":
            _print_output(
                bloat.remove_bloat_apps(
                    targets=args.target,
                    max_risk=RiskLevel(args.risk),
                    deprovision=args.deprovision,
                    dry_run=not args.apply,
                ),
                args.json,
                lambda d: human_fmt.format_bloat(d, "remove"),
            )
            return 0

    if args.command == "ram":
        mem = MemoryOptimizer(be)
        if args.ram_cmd == "inspect":
            _print_output(
                mem.inspect(top_n=args.top),
                args.json,
                lambda d: human_fmt.format_ram(d, "inspect"),
            )
            return 0
        if args.ram_cmd == "optimize":
            res = mem.optimize(
                stop_hogs=not args.no_hogs,
                max_risk=RiskLevel(args.risk),
                stop_sysmain=not args.no_sysmain,
                shutdown_wsl=args.wsl,
                dry_run=not args.apply,
            )
            _print_output(res, args.json, lambda d: human_fmt.format_ram(d, "optimize"))
            return 0

    return 1


def main() -> None:
    sys.exit(run_cli())


if __name__ == "__main__":
    main()
