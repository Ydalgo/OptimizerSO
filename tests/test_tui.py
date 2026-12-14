"""Pruebas de flujos interactivos del menu TUI por secciones."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from optimizerso.snapshot import SnapshotManager
from optimizerso.tui import InteractiveMenu
from tests.fake_backend import FakePlatformBackend


class TestInteractiveMenu(unittest.TestCase):
    def test_bloat_submenu_lists_and_uninstalls_selected_app(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            be = FakePlatformBackend()
            sm = SnapshotManager(base_dir=Path(tmp))

            # Flujo: 4 (Bloatware) -> 1 (Detectar) -> ENTER -> 2 (Por numero) -> "1" -> "s" -> ENTER -> 0 -> 0
            inputs = iter(["4", "1", "", "2", "1", "s", "", "0", "0"])
            outputs: list[str] = []

            menu = InteractiveMenu(
                be,
                sm,
                input_fn=lambda _prompt: next(inputs, "0"),
                output_fn=outputs.append,
            )
            rc = menu.run()
            self.assertEqual(rc, 0)

            remaining = {p["name"] for p in be.list_appx_packages()}
            self.assertNotIn("Microsoft.BingNews", remaining)
            self.assertIn("Microsoft.Copilot", remaining)
            self.assertIn("Microsoft.WindowsStore", remaining)

            joined = "\n".join(outputs)
            self.assertIn("APPS PREINSTALADAS INNECESARIAS", joined)
            self.assertIn("removed", joined)


if __name__ == "__main__":
    unittest.main()
