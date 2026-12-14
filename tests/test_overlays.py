"""Pruebas del optimizador de overlays y capas sociales."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from optimizerso.models import RiskLevel
from optimizerso.overlays import GAMEDVR_KEY, OverlayOptimizer
from optimizerso.snapshot import SnapshotManager
from tests.fake_backend import FakePlatformBackend


class TestOverlays(unittest.TestCase):
    def test_audit_and_optimize_overlays_with_rollback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            be = FakePlatformBackend()
            sm = SnapshotManager(base_dir=Path(tmp))
            ov = OverlayOptimizer(be, sm)

            audit = ov.audit()
            self.assertEqual(len(audit["active_overlays"]), 3)
            self.assertAlmostEqual(audit["total_overlay_ram_mb"], 745.5, places=1)

            # En riesgo SAFE cierra GameOverlayUI y EpicWebHelper, pero NO steamwebhelper ni steam.exe
            res = ov.optimize(
                stop_processes=True,
                disable_gamedvr=True,
                max_risk=RiskLevel.SAFE,
                dry_run=False,
            )
            self.assertIsNotNone(res["snapshot_id"])
            self.assertIn("GameOverlayUI.exe", be.terminated_processes)
            self.assertIn("EpicWebHelper.exe", be.terminated_processes)
            self.assertNotIn("steamwebhelper.exe", be.terminated_processes)
            self.assertNotIn("steam.exe", be.terminated_processes)
            self.assertEqual(
                be.read_registry_value("HKCU", GAMEDVR_KEY, "AppCaptureEnabled"),
                (0, "REG_DWORD"),
            )

            # Rollback restaura el registro GameDVR
            sm.rollback(res["snapshot_id"], be, dry_run=False)
            self.assertIsNone(be.read_registry_value("HKCU", GAMEDVR_KEY, "AppCaptureEnabled"))


if __name__ == "__main__":
    unittest.main()
