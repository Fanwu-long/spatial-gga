"""Unit tests for the Spatial-GGA spec-driven experiment gate."""
from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest

from spatial_gga import spec_gate

ROOT = Path(__file__).resolve().parents[1]


class TestSpecGate(unittest.TestCase):
    def test_repo_specs_valid(self) -> None:
        ok, results = spec_gate.check_directory(ROOT / "experiments", ROOT)
        self.assertTrue(ok, results)
        self.assertGreaterEqual(len(results), 1)
        self.assertEqual(results[0]["decision"], "accepted")

    def test_rejects_missing_artifact_and_pending_completed(self) -> None:
        bad_spec = {
            "id": "E99_invalid",
            "date": "2026-12-18",
            "status": "completed",
            "decision": "pending",
            "hypothesis": "A falsifiable hypothesis for testing validation failure.",
            "single_change": "Invalid test fixture",
            "invariants": ["20 FPS clock"],
            "split": "mock",
            "acceptance_gate": "pass",
            "metrics": {},
            "artifacts": ["spatial_gga/nonexistent_file.py"],
        }
        errs = spec_gate.validate_spec(bad_spec, ROOT)
        self.assertTrue(any("missing declared artifact" in e for e in errs), errs)
        self.assertTrue(any("explicit decision" in e for e in errs), errs)

    def test_rejects_duplicate_experiment_ids(self) -> None:
        valid = json.loads((ROOT / "experiments" / "E01_v0_reactive_patrol.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            (tmp_dir / "a.json").write_text(json.dumps(valid), encoding="utf-8")
            (tmp_dir / "b.json").write_text(json.dumps(valid), encoding="utf-8")
            ok, results = spec_gate.check_directory(tmp_dir, ROOT)
            self.assertFalse(ok)
            self.assertTrue(any("duplicate experiment id" in e for r in results for e in r["errors"]))


if __name__ == "__main__":
    unittest.main()
