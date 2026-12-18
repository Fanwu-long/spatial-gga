"""Unit tests for the unified `spatial-gga` CLI."""
from __future__ import annotations

import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest

from spatial_gga import cli


class TestCLI(unittest.TestCase):
    def _run_cli(self, argv: list[str]) -> tuple[int, str]:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = cli.main(argv)
        return rc, buf.getvalue()

    def test_check_specs_command(self) -> None:
        rc, out = self._run_cli(["check-specs", "--json"])
        self.assertEqual(rc, 0)
        payload = json.loads(out)
        self.assertTrue(payload["ok"])
        self.assertGreaterEqual(len(payload["specs"]), 1)

    def test_bench_command_json(self) -> None:
        rc, out = self._run_cli(
            ["bench", "--games", "collector", "--episodes", "1", "--minutes", "0.05", "--json"]
        )
        self.assertEqual(rc, 0)
        payload = json.loads(out)
        self.assertEqual(len(payload["benchmark"]), 1)
        self.assertEqual(payload["benchmark"][0]["game"], "collector")

    def test_play_command_json(self) -> None:
        rc, out = self._run_cli(["play", "--game", "reactor", "--minutes", "0.05", "--json"])
        self.assertEqual(rc, 0)
        summary = json.loads(out)
        self.assertEqual(summary["game"], "reactor")
        self.assertGreater(summary["steps"], 0)

    def test_build_notebook_command(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "notebooks"
            rc, _ = self._run_cli(["build-notebook", "--user", "testuser", "--output-dir", str(out_dir)])
            self.assertEqual(rc, 0)
            nb_path = out_dir / "submission.ipynb"
            meta_path = out_dir / "kernel-metadata.json"
            self.assertTrue(nb_path.exists())
            self.assertTrue(meta_path.exists())
            nb = json.loads(nb_path.read_text(encoding="utf-8"))
            self.assertEqual(nb["nbformat"], 4)
            self.assertTrue(any("class Agent" in "".join(c["source"]) for c in nb["cells"]))
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            self.assertEqual(meta["id"], "testuser/gga-agent-v0")
            self.assertFalse(meta["enable_internet"])


if __name__ == "__main__":
    unittest.main()
