"""Pruebas de PrivacyBloatOptimizer (telemetria, permisos y bloatware AppX)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from optimizerso.models import RiskLevel
from optimizerso.privacy_bloat import PrivacyBloatOptimizer
from optimizerso.snapshot import SnapshotManager
from tests.fake_backend import FakePlatformBackend


class TestPrivacyAndBloat(unittest.TestCase):
    def test_privacy_hardening_and_rollback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            be = FakePlatformBackend()
            sm = SnapshotManager(base_dir=Path(tmp))
            opt = PrivacyBloatOptimizer(be, sm)

            res = opt.apply_privacy(max_risk=RiskLevel.MODERATE, dry_run=False)
            self.assertIsNotNone(res["snapshot_id"])
            self.assertEqual(
                be.read_registry_value(
                    "HKLM", r"SOFTWARE\Policies\Microsoft\Windows\DataCollection", "AllowTelemetry"
                ),
                (0, "REG_DWORD"),
            )
            self.assertEqual(
                be.read_registry_value(
                    "HKCU",
                    r"SOFTWARE\Microsoft\Windows\CurrentVersion\BackgroundAccessApplications",
                    "GlobalUserDisabled",
                ),
                (1, "REG_DWORD"),
            )

            # Rollback revierte todas las claves creadas
            sm.rollback(res["snapshot_id"], be, dry_run=False)
            self.assertIsNone(
                be.read_registry_value(
                    "HKLM", r"SOFTWARE\Policies\Microsoft\Windows\DataCollection", "AllowTelemetry"
                )
            )

    def test_bloat_audit_and_safe_removal_keeps_store(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            be = FakePlatformBackend()
            sm = SnapshotManager(base_dir=Path(tmp))
            opt = PrivacyBloatOptimizer(be, sm)

            found = opt.audit_bloat_apps(max_risk=RiskLevel.MODERATE)
            names = {f["package_name"] for f in found}
            self.assertIn("Microsoft.BingNews", names)
            self.assertIn("Microsoft.Copilot", names)
            self.assertNotIn("Microsoft.WindowsStore", names)

            # SAFE solo desinstala BingNews, conserva Copilot (MODERATE) y WindowsStore
            rm = opt.remove_bloat_apps(max_risk=RiskLevel.SAFE, dry_run=False)
            self.assertEqual(rm["count"], 1)
            self.assertEqual(rm["results"][0]["package_name"], "Microsoft.BingNews")
            remaining = {p["name"] for p in be.list_appx_packages()}
            self.assertNotIn("Microsoft.BingNews", remaining)
            self.assertIn("Microsoft.Copilot", remaining)
            self.assertIn("Microsoft.WindowsStore", remaining)

    def test_browser_ram_and_ai_tweaks_with_rollback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            be = FakePlatformBackend()
            sm = SnapshotManager(base_dir=Path(tmp))
            opt = PrivacyBloatOptimizer(be, sm)

            res = opt.apply_browser_ram_and_ai_tweaks(dry_run=False)
            self.assertIsNotNone(res["snapshot_id"])
            self.assertEqual(
                be.read_registry_value(
                    "HKLM", r"SOFTWARE\Policies\Microsoft\Edge", "StartupBoostEnabled"
                ),
                (0, "REG_DWORD"),
            )
            self.assertEqual(
                be.read_registry_value(
                    "HKLM", r"SOFTWARE\Policies\Microsoft\Edge", "HubsSidebarEnabled"
                ),
                (0, "REG_DWORD"),
            )
            self.assertEqual(
                be.read_registry_value(
                    "HKLM", r"SOFTWARE\Policies\Google\Chrome", "GenAILocalFoundationalModelSettings"
                ),
                (1, "REG_DWORD"),
            )

            sm.rollback(res["snapshot_id"], be, dry_run=False)
            self.assertIsNone(
                be.read_registry_value(
                    "HKLM", r"SOFTWARE\Policies\Microsoft\Edge", "StartupBoostEnabled"
                )
            )


if __name__ == "__main__":
    unittest.main()
