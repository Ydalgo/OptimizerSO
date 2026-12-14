"""Pruebas de SnapshotManager y TurboManager (activacion y rollback completo)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from optimizerso.snapshot import SnapshotManager
from optimizerso.turbo import MMCSS_KEY, POWER_THROTTLE_KEY, TurboManager
from tests.fake_backend import FakePlatformBackend


class TestSnapshotAndTurbo(unittest.TestCase):
    def test_turbo_activate_and_deactivate_restores_exact_state(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            be = FakePlatformBackend()
            sm = SnapshotManager(base_dir=Path(tmp))
            turbo = TurboManager(be, sm)

            # Estado inicial
            be.registry[("HKLM", MMCSS_KEY, "SystemResponsiveness")] = (20, "REG_DWORD")
            orig_plan = be.get_active_power_plan()

            # Dry-run no cambia nada
            dry_st = turbo.activate(duration_minutes=30, dry_run=True)
            self.assertFalse(dry_st.active)
            self.assertEqual(be.get_active_power_plan(), orig_plan)
            self.assertFalse(be.trimmed)

            # Activacion real
            st = turbo.activate(duration_minutes=30, dry_run=False)
            self.assertTrue(st.active)
            self.assertTrue(st.snapshot_id)
            self.assertEqual(be.get_active_power_plan(), "ultimate")
            self.assertTrue(be.trimmed)
            self.assertEqual(be.services["DiagTrack"]["state"], "STOPPED")
            self.assertEqual(be.services["SysMain"]["state"], "STOPPED")
            self.assertEqual(
                be.read_registry_value("HKLM", MMCSS_KEY, "SystemResponsiveness"),
                (0, "REG_DWORD"),
            )
            self.assertEqual(
                be.read_registry_value("HKLM", POWER_THROTTLE_KEY, "PowerThrottlingOff"),
                (1, "REG_DWORD"),
            )

            # Desactivacion real: todo debe volver a su estado original
            res = turbo.deactivate(dry_run=False)
            self.assertFalse(res["active"])
            self.assertEqual(be.get_active_power_plan(), orig_plan)
            self.assertEqual(be.services["DiagTrack"]["state"], "RUNNING")
            self.assertEqual(be.services["SysMain"]["state"], "RUNNING")
            self.assertEqual(
                be.read_registry_value("HKLM", MMCSS_KEY, "SystemResponsiveness"),
                (20, "REG_DWORD"),
            )
            # PowerThrottlingOff no existia antes, debe eliminarse en rollback
            self.assertIsNone(
                be.read_registry_value("HKLM", POWER_THROTTLE_KEY, "PowerThrottlingOff")
            )
            self.assertFalse(turbo.status().active)


if __name__ == "__main__":
    unittest.main()
