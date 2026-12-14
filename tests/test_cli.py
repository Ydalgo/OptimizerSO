"""Pruebas de integracion de la CLI con backend simulado."""

from __future__ import annotations

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from optimizerso.cli import run_cli
from optimizerso.snapshot import SnapshotManager
from tests.fake_backend import FakePlatformBackend


class TestCli(unittest.TestCase):
    def test_info_and_turbo_json_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            be = FakePlatformBackend()
            sm = SnapshotManager(base_dir=Path(tmp))

            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = run_cli(["--json", "info"], backend=be, snapshot_manager=sm)
            self.assertEqual(rc, 0)
            payload = json.loads(buf.getvalue())
            self.assertEqual(payload["os_kind"], "windows")
            self.assertEqual(payload["gpus"][0]["vendor"], "nvidia")

            buf2 = io.StringIO()
            with redirect_stdout(buf2):
                rc2 = run_cli(["--json", "gpu", "drivers-audit"], backend=be, snapshot_manager=sm)
            self.assertEqual(rc2, 0)
            drv_payload = json.loads(buf2.getvalue())
            self.assertEqual(len(drv_payload["obsolete_candidates"]), 1)

    def test_human_output_without_json_flag(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            be = FakePlatformBackend()
            sm = SnapshotManager(base_dir=Path(tmp))

            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = run_cli(["info"], backend=be, snapshot_manager=sm)
            self.assertEqual(rc, 0)
            text = buf.getvalue()
            self.assertIn("INFORMACION DEL EQUIPO", text)
            self.assertIn("NVIDIA GeForce RTX 4090", text)
            self.assertNotIn('"os_kind"', text)


if __name__ == "__main__":
    unittest.main()
