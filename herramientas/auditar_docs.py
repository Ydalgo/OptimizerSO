"""Audita que docs/ cumpla ASCII puro en rutas y enlaces relativos validos."""

from __future__ import annotations

import re
import sys
from pathlib import Path

LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")


def audit_repo(root: Path) -> list[str]:
    errors: list[str] = []
    docs_dir = root / "docs"
    if not docs_dir.exists():
        return ["No existe el directorio docs/"]

    for item in docs_dir.rglob("*"):
        rel = item.relative_to(root).as_posix()
        if not all(ord(c) < 128 for c in rel):
            errors.append(f"Ruta no ASCII en docs/: {rel}")

    md_files = [root / "README.md", root / "AGENTS.md", *docs_dir.rglob("*.md")]
    for md in md_files:
        if not md.exists():
            continue
        text = md.read_text(encoding="utf-8")
        for match in LINK_RE.finditer(text):
            target = match.group(1).strip()
            if (
                target.startswith("http://")
                or target.startswith("https://")
                or target.startswith("#")
                or target.startswith("mailto:")
            ):
                continue
            clean_target = target.split("#", 1)[0]
            if not clean_target:
                continue
            resolved = (md.parent / clean_target).resolve()
            if not resolved.exists():
                errors.append(f"Enlace roto en {md.relative_to(root)}: {target}")

    return errors


if __name__ == "__main__":
    repo_root = Path(__file__).resolve().parents[1]
    issues = audit_repo(repo_root)
    if issues:
        for err in issues:
            print(f"ERROR: {err}", file=sys.stderr)
        sys.exit(1)
    print("Auditoria documental OK: 100% ASCII en rutas y enlaces relativos validos.")
