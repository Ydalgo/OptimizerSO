"""Pruebas del optimizador de memoria RAM."""

from __future__ import annotations

import unittest

from optimizerso.memory import MemoryOptimizer
from optimizerso.models import RiskLevel
from tests.fake_backend import FakePlatformBackend


class TestMemoryOptimizer(unittest.TestCase):
    def test_inspect_and_optimize_ram(self) -> None:
        be = FakePlatformBackend()
        be.processes.append({"name": "WidgetService.exe", "pid": 2001, "memory_mb": 310.0})

        mem = MemoryOptimizer(be)
        info = mem.inspect(top_n=5)
        self.assertEqual(info["ram_used_pct"], 50.0)
        self.assertTrue(any(h["process_name"] == "WidgetService.exe" for h in info["detected_hogs"]))

        res = mem.optimize(
            stop_hogs=True, max_risk=RiskLevel.SAFE, stop_sysmain=True, dry_run=False
        )
        self.assertTrue(be.trimmed)
        self.assertIn("WidgetService.exe", be.terminated_processes)
        self.assertIn("SysMain", res["stopped_services"])
        self.assertNotIn("steamwebhelper.exe", be.terminated_processes)


if __name__ == "__main__":
    unittest.main()
