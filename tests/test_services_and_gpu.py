"""Pruebas de ServiceOptimizer y GpuDriverOptimizer."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from optimizerso.gpu_drivers import GRAPHICS_DRIVERS_KEY, GpuDriverOptimizer
from optimizerso.models import RiskLevel
from optimizerso.services import ServiceOptimizer
from optimizerso.snapshot import SnapshotManager
from tests.fake_backend import FakePlatformBackend


class TestServicesAndGpu(unittest.TestCase):
    def test_service_optimize_and_rollback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            be = FakePlatformBackend()
            sm = SnapshotManager(base_dir=Path(tmp))
            srv = ServiceOptimizer(be, sm)

            snap_id, results = srv.optimize(
                categories=["telemetry"], max_risk=RiskLevel.SAFE, dry_run=False
            )
            self.assertIsNotNone(snap_id)
            self.assertEqual(be.services["DiagTrack"]["startup"], "disabled")
            self.assertEqual(be.services["DiagTrack"]["state"], "STOPPED")
            self.assertTrue(any(r.changed for r in results))

            # Rollback restaura startup y state
            sm.rollback(snap_id, be, dry_run=False)
            self.assertEqual(be.services["DiagTrack"]["startup"], "auto")
            self.assertEqual(be.services["DiagTrack"]["state"], "RUNNING")

    def test_gpu_ai_profile_and_driver_cleanup(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            be = FakePlatformBackend()
            sm = SnapshotManager(base_dir=Path(tmp))
            gpu = GpuDriverOptimizer(be, sm)

            res = gpu.apply_ai_gpu_profile(
                tdr_seconds=45, enable_hags=True, nvidia_persistence=True, dry_run=False
            )
            self.assertIsNotNone(res["snapshot_id"])
            self.assertEqual(
                be.read_registry_value("HKLM", GRAPHICS_DRIVERS_KEY, "TdrDelay"),
                (45, "REG_DWORD"),
            )
            self.assertEqual(
                be.read_registry_value("HKLM", GRAPHICS_DRIVERS_KEY, "HwSchMode"),
                (2, "REG_DWORD"),
            )
            self.assertIn(["-pm", "1"], be.gpu_cli_calls)

            # Auditoria de drivers detecta oem10.inf como antiguo frente a oem14.inf
            audit = gpu.audit_drivers(gpu_only=True)
            self.assertEqual(len(audit["keep"]), 1)
            self.assertEqual(audit["keep"][0]["published_name"], "oem14.inf")
            self.assertEqual(len(audit["obsolete_candidates"]), 1)
            self.assertEqual(audit["obsolete_candidates"][0]["published_name"], "oem10.inf")

            clean = gpu.clean_old_gpu_drivers(dry_run=False)
            self.assertEqual(clean["candidates_found"], 1)
            self.assertEqual(be.removed_drivers, ["oem10.inf"])


if __name__ == "__main__":
    unittest.main()
