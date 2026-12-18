"""Unit tests for the Spatial-GGA multi-episode benchmark harness."""
from __future__ import annotations

import unittest

from spatial_gga.benchmark import evaluate_game, format_table, run_benchmark


class TestBenchmark(unittest.TestCase):
    def test_evaluate_game_collector_deterministic_metrics(self) -> None:
        res = evaluate_game("collector", episodes=2, minutes=0.1, seed_start=0)
        self.assertEqual(res["game"], "collector")
        self.assertEqual(res["episodes"], 2)
        self.assertGreater(res["total_turns"], 0)
        self.assertGreater(res["turns_per_s"], 0.0)
        self.assertLess(res["p95_step_latency_ms"], 50.0)
        self.assertLessEqual(res["min_score"], res["avg_score"])
        self.assertLessEqual(res["avg_score"], res["max_score"])

    def test_run_benchmark_and_format_table(self) -> None:
        results = run_benchmark(games=["collector", "reactor"], episodes=1, minutes=0.05)
        self.assertEqual([r["game"] for r in results], ["collector", "reactor"])
        table = format_table(results)
        self.assertIn("collector", table)
        self.assertIn("reactor", table)
        self.assertIn("P95 ms", table)


if __name__ == "__main__":
    unittest.main()
