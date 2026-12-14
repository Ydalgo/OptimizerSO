"""Formateadores en lenguaje natural en espanol para salida humana y menus."""

from __future__ import annotations

from typing import Any


def fmt_bytes(num: int | float) -> str:
    """Convierte bytes en una unidad legible (B, KB, MB, GB, TB)."""
    val = float(num)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if val < 1024.0:
            return f"{val:.2f} {unit}"
        val /= 1024.0
    return f"{val:.2f} PB"


def format_info(data: dict[str, Any]) -> str:
    lines = [
        "=== INFORMACION DEL EQUIPO ===",
        f"Sistema operativo : {data.get('os_version', '-')}",
        f"Arquitectura      : {data.get('architecture', '-')}",
        f"Procesador        : {data.get('cpu_name', '-')} ({data.get('cpu_cores', 0)} nucleos)",
        f"Memoria RAM       : {data.get('ram_available_mb', 0)} MB libres de {data.get('ram_total_mb', 0)} MB totales",
        f"Administrador     : {'Si' if data.get('is_admin') else 'No (algunas opciones pediran elevar permisos)'}",
        f"Plan de energia   : {data.get('active_power_plan') or 'Desconocido'}",
    ]
    gpus = data.get("gpus") or []
    lines.append("")
    lines.append("=== TARJETAS GRAFICAS (GPU) ===")
    if not gpus:
        lines.append("No se detectaron GPUs.")
    else:
        for g in gpus:
            vram = f"{g.get('vram_mb')} MB VRAM" if g.get("vram_mb") else "VRAM compartida/no reportada"
            lines.append(
                f"- {g.get('name')} ({g.get('vendor', '').upper()}) | {vram} | Driver: {g.get('driver_version') or '-'}"
            )
    tuning = data.get("gpu_tuning") or {}
    hags = tuning.get("hags_mode")
    hags_txt = "Activado (2)" if hags == 2 else ("Desactivado" if hags in (0, 1) else "Por defecto de Windows")
    lines.append(
        f"Ajustes IA/GPU    : HAGS={hags_txt}, TdrDelay={tuning.get('tdr_delay_sec', 2)}s, TdrDdiDelay={tuning.get('tdr_ddi_delay_sec', 5)}s"
    )
    return "\n".join(lines)


def format_clean(data: dict[str, Any]) -> str:
    dry = data.get("dry_run", True)
    lines = [
        "=== LIMPIEZA DE ARCHIVOS DESECHABLES ===",
        f"Modo: {'Simulacion (no se ha borrado nada)' if dry else 'Limpieza aplicada'}",
        f"Archivos encontrados : {data.get('total_files_found', 0)}",
        f"Espacio recuperable  : {data.get('human_reclaimable', fmt_bytes(data.get('total_bytes_reclaimable', 0)))}",
    ]
    if not dry:
        lines.append(f"Archivos eliminados  : {data.get('total_files_deleted', 0)}")
        lines.append(f"Espacio liberado     : {data.get('human_freed', fmt_bytes(data.get('total_bytes_freed', 0)))}")

    lines.append("")
    lines.append("Desglose por categoria:")
    for item in data.get("items", []):
        size_txt = fmt_bytes(item.get("bytes_reclaimable", 0))
        extra = ""
        if not dry:
            extra = f" | borrados: {item.get('files_deleted', 0)} ({fmt_bytes(item.get('bytes_freed', 0))})"
        lines.append(
            f"- {item.get('name')} [{item.get('risk')}]: {item.get('files_found', 0)} archivos ({size_txt}){extra}"
        )
        for err in item.get("errors", []):
            lines.append(f"    Aviso: {err}")
    return "\n".join(lines)


def format_services_audit(data: dict[str, Any]) -> str:
    lines = ["=== AUDITORIA DE SERVICIOS ==="]
    for s in data.get("services", []):
        lines.append(
            f"- {s['name']} ({s['display_name']}) | Estado: {s['current_state']} | "
            f"Inicio: {s['current_startup']} -> Recomendado: {s['recommended_startup']} [{s['risk']}]"
        )
    return "\n".join(lines)


def format_services_optimize(data: dict[str, Any]) -> str:
    lines = ["=== OPTIMIZACION DE SERVICIOS ==="]
    if data.get("snapshot_id"):
        lines.append(f"Snapshot guardado para revertir: {data['snapshot_id']}")
    for r in data.get("results", []):
        prefix = "MODIFICADO" if r.get("changed") else "SIN CAMBIOS"
        lines.append(
            f"- {r['name']}: {prefix} ({r['previous_startup']} -> {r['new_startup']}) | {r.get('message', '')}"
        )
    return "\n".join(lines)


def format_turbo(data: dict[str, Any], action: str) -> str:
    if action == "off":
        lines = ["=== MODO TURBO DESACTIVADO ==="]
        if data.get("message"):
            lines.append(data["message"])
            return "\n".join(lines)
        lines.append(f"Snapshot revertido: {data.get('snapshot_id', '-')}")
        for item in data.get("reverted", []):
            lines.append(
                f"- {item.get('kind')} ({item.get('target')} / {item.get('key')}): {item.get('status')} -> {item.get('detail', '')}"
            )
        return "\n".join(lines)

    active = data.get("active", False)
    lines = ["=== ESTADO DEL MODO TURBO ==="]
    lines.append(f"Estado          : {'ACTIVO' if active else 'INACTIVO / SIMULACION'}")
    if data.get("snapshot_id"):
        lines.append(f"Snapshot ID     : {data['snapshot_id']}")
    if data.get("previous_power_plan"):
        lines.append(f"Plan anterior   : {data['previous_power_plan']}")
    if data.get("expires_at"):
        lines.append(f"Expiracion est. : {data['expires_at']}")
    paused = data.get("paused_services") or []
    lines.append(f"Servicios pausados: {', '.join(paused) if paused else 'Ninguno'}")
    tweaks = data.get("applied_tweaks") or []
    if tweaks:
        lines.append("Ajustes aplicados:")
        for t in tweaks:
            lines.append(f"  - {t}")
    return "\n".join(lines)


def format_gpu(data: dict[str, Any], cmd: str) -> str:
    if cmd == "inspect":
        return format_info({"gpus": data.get("gpus", []), "gpu_tuning": data, "os_version": "-", "architecture": "-", "cpu_name": "-", "cpu_cores": 0, "ram_available_mb": 0, "ram_total_mb": 0, "is_admin": False})

    if cmd == "ai-tune":
        dry = data.get("dry_run", True)
        lines = [
            "=== PERFIL GPU PARA INTELIGENCIA ARTIFICIAL ===",
            f"Modo: {'Simulacion (dry-run)' if dry else 'Aplicado'}",
        ]
        if data.get("snapshot_id"):
            lines.append(f"Snapshot guardado: {data['snapshot_id']}")
        for c in data.get("changes", []):
            lines.append(f"- {c['parameter']}: {c['previous']} -> {c['new']} ({c['status']})")
        if data.get("reboot_recommended"):
            lines.append("Nota: Se recomienda reiniciar Windows para que TdrDelay y HAGS surtan efecto.")
        return "\n".join(lines)

    if cmd == "drivers-audit":
        lines = [
            "=== AUDITORIA DE DRIVERS GPU (DriverStore) ===",
            f"Paquetes GPU inspeccionados: {data.get('total_inspected', 0)}",
            "",
            "Drivers actuales a conservar:",
        ]
        for k in data.get("keep", []):
            lines.append(f"- {k['provider']} ({k['published_name']}) | Version {k['version']}")
        lines.append("")
        obs = data.get("obsolete_candidates", [])
        lines.append(f"Drivers antiguos duplicados ({len(obs)}):")
        if not obs:
            lines.append("- Ninguno. No hay paquetes antiguos duplicados.")
        else:
            for o in obs:
                lines.append(f"- {o['provider']} ({o['published_name']}) | Version antigua {o['version']}")
        return "\n".join(lines)

    lines = [
        "=== LIMPIEZA DE DRIVERS GPU ANTIGUOS ===",
        f"Modo: {'Simulacion (dry-run)' if data.get('dry_run', True) else 'Aplicado'}",
        f"Candidatos encontrados: {data.get('candidates_found', 0)}",
    ]
    for r in data.get("results", []):
        lines.append(f"- {r['published_name']} ({r['provider']} {r['version']}): {r['status']}")
    return "\n".join(lines)


def format_overlays(data: dict[str, Any], cmd: str) -> str:
    if cmd == "audit":
        lines = ["=== AUDITORIA DE OVERLAYS Y CAPAS SOCIALES ==="]
        active = data.get("active_overlays") or []
        if not active:
            lines.append("No se detectaron procesos de overlays sociales activos ahora mismo.")
        else:
            lines.append(f"RAM total consumida por overlays: {data.get('total_overlay_ram_mb', 0)} MB")
            for o in active:
                lines.append(
                    f"- {o['process_name']} ({o['platform']}): {o['instances']} proceso(s), "
                    f"{o['memory_mb']} MB [{o['risk']}] - {o['description']}"
                )
        lines.append(
            f"GameDVR AppCaptureEnabled: {data.get('gamedvr_app_capture')} | GameDVR_Enabled: {data.get('gamedvr_enabled')}"
        )
        return "\n".join(lines)

    dry = data.get("dry_run", True)
    lines = [
        "=== OPTIMIZACION DE OVERLAYS Y GAMEDVR ===",
        f"Modo: {'Simulacion (dry-run)' if dry else 'Aplicado'}",
    ]
    if data.get("snapshot_id"):
        lines.append(f"Snapshot guardado: {data['snapshot_id']}")
    for r in data.get("registry_actions", []):
        lines.append(f"- Registro {r['key']}: {r['previous']} -> {r['new']} ({r['status']})")
    procs = data.get("process_actions") or []
    if not procs:
        lines.append("- No habia procesos de overlay activos para cerrar.")
    else:
        for p in procs:
            lines.append(f"- Proceso {p['process_name']} ({p['platform']}): {p['status']}")
    return "\n".join(lines)


def format_orphans(data: dict[str, Any], cmd: str) -> str:
    if cmd == "audit":
        cands = data.get("candidates", [])
        lines = [
            "=== DETECTOR DE RESTOS DE APPS DESINSTALADAS (SIMULACION) ===",
            f"Carpetas candidatas (>= {data.get('min_age_days', 7)} dias sin cambios): {data.get('candidates_count', 0)}",
            f"Espacio total recuperable: {data.get('total_mb_reclaimable', 0)} MB",
            "",
        ]
        if not cands:
            lines.append("No se encontraron carpetas huerfanas sospechosas.")
        else:
            for c in cands:
                lines.append(
                    f"- {c['name']} | {c['size_mb']} MB ({c['files']} archivos) | Ult. modif: {c['last_modified']} | Ruta: {c['path']}"
                )
        return "\n".join(lines)

    if data.get("error"):
        return f"Aviso: {data['error']}"
    lines = [
        "=== LIMPIEZA DE RESTOS DE APPS ===",
        f"Modo: {'Simulacion (dry-run)' if data.get('dry_run', True) else 'Aplicado'}",
        f"Elementos procesados: {data.get('selected_count', 0)} | Espacio liberado: {data.get('total_mb_freed', 0)} MB",
    ]
    for r in data.get("results", []):
        lines.append(f"- {r['name']} ({r['size_mb']} MB): {r['status']}")
    return "\n".join(lines)


def format_privacy(data: dict[str, Any], cmd: str) -> str:
    if cmd == "audit":
        lines = ["=== AUDITORIA DE TELEMETRIA, METRICAS Y PERMISOS ==="]
        for item in data.get("privacy", []):
            estado = "Ya desactivado" if item.get("already_hardened") else f"Activo (valor={item.get('current_value')})"
            lines.append(f"- {item['id']} [{item['risk']}]: {estado} | {item['description']}")
        return "\n".join(lines)

    dry = data.get("dry_run", True)
    lines = [
        "=== ENDURECIMIENTO DE PRIVACIDAD Y TELEMETRIA ===",
        f"Modo: {'Simulacion (dry-run)' if dry else 'Aplicado'}",
    ]
    if data.get("snapshot_id"):
        lines.append(f"Snapshot guardado para revertir: {data['snapshot_id']}")
    for r in data.get("results", []):
        lines.append(f"- {r['id']}: {r['status']} ({r['previous']} -> {r['new']})")
    return "\n".join(lines)


def format_bloat(data: dict[str, Any], cmd: str) -> str:
    if cmd == "audit":
        apps = data.get("bloat_apps", [])
        lines = [f"=== APPS PREINSTALADAS INNECESARIAS DETECTADAS ({len(apps)}) ==="]
        if not apps:
            lines.append("No se detecto ninguna app preinstalada de la lista de bloatware.")
        else:
            for a in apps:
                lines.append(f"- {a['display_name']} [{a['risk']}] ({a['package_name']}): {a['description']}")
        return "\n".join(lines)

    dry = data.get("dry_run", True)
    lines = [
        "=== DESINSTALACION DE APPS PREINSTALADAS ===",
        f"Modo: {'Simulacion (dry-run)' if dry else 'Aplicado'} | Total: {data.get('count', 0)}",
    ]
    for r in data.get("results", []):
        lines.append(f"- {r['display_name']} ({r['package_name']}): {r['status']}")
    return "\n".join(lines)


def format_snapshots(data: dict[str, Any], cmd: str) -> str:
    if cmd == "list":
        snaps = data.get("snapshots", [])
        lines = [f"=== SNAPSHOTS GUARDADOS ({len(snaps)}) ==="]
        if not snaps:
            lines.append("Todavia no hay snapshots registrados.")
        else:
            for s in snaps:
                rev = "Revertido" if s.get("rolled_back") else "Activo"
                lines.append(
                    f"- {s['snapshot_id']} | {s['operation']} | {s['changes']} cambio(s) | {rev}"
                )
        return "\n".join(lines)

    lines = [f"=== ROLLBACK DE SNAPSHOT: {data.get('snapshot_id', '-')} ==="]
    for r in data.get("results", []):
        lines.append(f"- {r['kind']} ({r['target']} / {r['key']}): {r['status']} - {r.get('detail', '')}")
    return "\n".join(lines)


def format_ram(data: dict[str, Any], cmd: str) -> str:
    if cmd == "inspect":
        lines = [
            "=== ESTADO DE MEMORIA RAM ===",
            f"Uso actual: {data.get('ram_used_mb', 0)} MB / {data.get('ram_total_mb', 0)} MB ({data.get('ram_used_pct', 0)}%)",
            f"RAM libre : {data.get('ram_available_mb', 0)} MB",
            "",
            "Mayores consumidores actuales:",
        ]
        for p in data.get("top_consumers", []):
            lines.append(f"- {p['name']} ({p['instances']} inst.): {p['memory_mb']} MB")
        hogs = data.get("detected_hogs") or []
        lines.append("")
        if not hogs:
            lines.append("No se detectaron procesos secundarios prescindibles de la lista.")
        else:
            lines.append("Procesos en segundo plano reducibles detectados:")
            for h in hogs:
                lines.append(
                    f"- {h['process_name']} ({h['label']}) [{h['risk']}]: {h['memory_mb']} MB"
                )
        return "\n".join(lines)

    dry = data.get("dry_run", True)
    lines = [
        "=== OPTIMIZACION DE MEMORIA RAM ===",
        f"Modo: {'Simulacion (dry-run)' if dry else 'Aplicado'}",
        f"RAM libre antes : {data.get('before_available_mb', 0)} MB (uso {data.get('before_used_pct', 0)}%)",
    ]
    if not dry:
        lines.append(
            f"RAM libre ahora : {data.get('after_available_mb', 0)} MB (uso {data.get('after_used_pct', 0)}%)"
        )
        lines.append(f"RAM recuperada  : {data.get('reclaimed_mb', 0)} MB (procesos recortados: {data.get('trimmed_processes', 0)})")
    hogs = data.get("stopped_hogs") or []
    if hogs:
        lines.append("Procesos secundarios cerrados/simulados:")
        for h in hogs:
            lines.append(f"- {h['process_name']} ({h['label']}, {h['memory_mb']} MB): {h['status']}")
    srvs = data.get("stopped_services") or []
    if srvs:
        lines.append(f"Servicios liberadores de RAM detenidos: {', '.join(srvs)}")
    if data.get("wsl_shutdown"):
        lines.append("WSL2 apagado correctamente (wsl --shutdown).")
    return "\n".join(lines)
