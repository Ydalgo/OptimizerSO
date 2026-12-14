"""Pruebas unitarias del motor de limpieza JunkCleaner."""

from __future__ import annotations

import os
import tempfile
import time
import unittest
from pathlib import Path

from optimizerso.cleaner import JunkCleaner, discover_all_user_temp_paths
from optimizerso.models import CleanupTarget, RiskLevel


class TestJunkCleaner(unittest.TestCase):
    def test_dry_run_does_not_delete_and_apply_deletes_old_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            old_file = root / "old.tmp"
            new_file = root / "new.tmp"
            old_file.write_bytes(b"a" * 1024)
            new_file.write_bytes(b"b" * 512)

            old_mtime = time.time() - (5 * 3600)
            os.utime(old_file, (old_mtime, old_mtime))

            target = CleanupTarget(
                id="test_temp",
                name="Temp de prueba",
                category="system",
                paths=[str(root)],
                risk=RiskLevel.SAFE,
                min_age_hours=2,
            )
            cleaner = JunkCleaner(targets=[target])

            dry = cleaner.run(categories=["system"], max_risk=RiskLevel.SAFE, dry_run=True)
            self.assertEqual(dry.total_files_found, 1)
            self.assertEqual(dry.total_files_deleted, 0)
            self.assertEqual(dry.total_bytes_reclaimable, 1024)
            self.assertTrue(old_file.exists())
            self.assertTrue(new_file.exists())

            real = cleaner.run(categories=["system"], max_risk=RiskLevel.SAFE, dry_run=False)
            self.assertEqual(real.total_files_deleted, 1)
            self.assertEqual(real.total_bytes_freed, 1024)
            self.assertFalse(old_file.exists())
            self.assertTrue(new_file.exists())

    def test_risk_filtering_skips_moderate_when_safe(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            f = root / "shader.bin"
            f.write_bytes(b"x" * 200)
            target = CleanupTarget(
                id="shaders",
                name="Shaders",
                category="shader_cache",
                paths=[str(root)],
                risk=RiskLevel.MODERATE,
                min_age_hours=0,
            )
            cleaner = JunkCleaner(targets=[target])
            rep_safe = cleaner.run(max_risk=RiskLevel.SAFE, dry_run=False)
            self.assertEqual(rep_safe.total_files_found, 0)
            self.assertTrue(f.exists())

            rep_mod = cleaner.run(max_risk=RiskLevel.MODERATE, dry_run=False)
            self.assertEqual(rep_mod.total_files_deleted, 1)
            self.assertFalse(f.exists())

    def test_protected_path_is_blocked(self) -> None:
        self.assertTrue(JunkCleaner.is_protected_path(Path(r"C:\Windows\System32\drivers")))
        self.assertFalse(JunkCleaner.is_protected_path(Path(r"C:\Users\demo\AppData\Local\Temp")))

    def test_discover_all_user_temp_paths_iterates_profiles(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            users = Path(tmp)
            (users / "Alice" / "AppData" / "Local" / "Temp").mkdir(parents=True)
            (users / "Bob" / "AppData" / "Local" / "Temp").mkdir(parents=True)
            (users / "Public" / "AppData" / "Local" / "Temp").mkdir(parents=True)

            paths = discover_all_user_temp_paths(users_root=users)
            joined = "|".join(paths).lower()
            self.assertIn("alice", joined)
            self.assertIn("bob", joined)
            self.assertNotIn("public", joined)


if __name__ == "__main__":
    unittest.main()
