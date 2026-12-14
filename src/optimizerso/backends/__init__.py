"""Seleccion del backend de plataforma segun el sistema operativo."""

from __future__ import annotations

import platform

from optimizerso.backends.base import PlatformBackend
from optimizerso.backends.linux import LinuxBackend
from optimizerso.backends.windows import WindowsBackend


def get_backend(os_override: str | None = None) -> PlatformBackend:
    """Devuelve la instancia de PlatformBackend adecuada para el SO."""
    sys_name = (os_override or platform.system()).lower()
    if sys_name.startswith("win"):
        return WindowsBackend()
    if sys_name.startswith("linux"):
        return LinuxBackend()
    raise RuntimeError(f"Sistema operativo no soportado actualmente: {sys_name}")


__all__ = ["PlatformBackend", "WindowsBackend", "LinuxBackend", "get_backend"]
