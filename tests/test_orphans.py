"""Pruebas del detector de restos de aplicaciones desinstaladas."""

from __future__ import annotations

import os
import tempfile
import time
import unittest
from pathlib import Path

from optimizerso.orphans import OrphanScanner
from tests.fake_backend import FakePlatformBackend


class TestOrphans(unittest.TestCase):
    def test_scan_excludes_installed_and_protected_and_cleans_selected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # 1. Protegida (IA / Microsoft / NVIDIA) -> nunca debe salir
            (root / "huggingface").mkdir()
            (root / "huggingface" / "model.bin").write_bytes(b"m" * 100)
            (root / "Microsoft").mkdir()

            # 2. Instalada (coincide con Steam) -> no debe salir
            (root / "Steam").mkdir()
            (root / "Steam" / "app.dat").write_bytes(b"s" * 100)

            # 3. Huerfana antigua -> debe salir en scan
            orphan = root / "OldUninstalledApp"
            orphan.mkdir()
            old_file = orphan / "leftover.dat"
            old_file.write_bytes(b"x" * 2048)
            old_mtime = time.time() - (15 * 86400)
            os.utime(old_file, (old_mtime, old_mtime))
            os.utime(orphan, (old_mtime, old_mtime))

            be = FakePlatformBackend()
            scanner = OrphanScanner(be, scan_roots=[root])

            scan = scanner.scan(min_age_days=7)
            self.assertEqual(scan["candidates_count"], 1)
            self.assertEqual(scan["candidates"][0]["name"], "OldUninstalledApp")
            self.assertEqual(scan["candidates"][0]["size_bytes"], 2048)

            # Sin --target ni --all-orphans no borra nada aunque dry_run=False
            blocked = scanner.clean(min_age_days=7, dry_run=False)
            self.assertIn("error", blocked)
            self.assertTrue(orphan.exists())

            # Con target explicito y dry_run=False si borra
            cleaned = scanner.clean(targets=["OldUninstalledApp"], min_age_days=7, dry_run=False)
            self.assertEqual(cleaned["selected_count"], 1)
            self.assertEqual(cleaned["results"][0]["status"], "deleted")
            self.assertFalse(orphan.exists())


if __name__ == "__main__":
    unittest.main()
