"""Multi-episode local benchmark harness for Spatial-GGA on visual mock games."""
from __future__ import annotations

import argparse
import json
import math
import statistics
import time
from typing import Any

from spatial_gga.agent import Agent
from spatial_gga.simulator import GAMES


def _percentile(sorted_values: list[float], pct: float) -> float:
    if not sorted_values:
        return 0.0
    if len(sorted_values) == 1:
        return sorted_values[0]
    rank = (pct / 100.0) * (len(sorted_values) - 1)
    lo = math.floor(rank)
    hi = math.ceil(rank)
    if lo == hi:
        return sorted_values[lo]
    frac = rank - lo
    return sorted_values[lo] * (1.0 - frac) + sorted_values[hi] * frac


def evaluate_game(
    game_name: str,
    episodes: int = 5,
    minutes: float = 0.5,
    seed_start: int = 0,
    agent_factory: type[Agent] = Agent,
) -> dict[str, Any]:
    """Run multiple episodes on `game_name` and return score & latency telemetry."""
    game_cls = GAMES[game_name]
    scores: list[float] = []
    step_latencies_ms: list[float] = []
    total_turns = 0

    wall_start = time.perf_counter()
    for ep in range(episodes):
        game = game_cls(seed=seed_start + ep)
        game.initialize({"minutes": minutes})
        tools = game.tools()
        agent = agent_factory()

        while not game.is_terminal():
            obs = game.get_observation()
            t0 = time.perf_counter()
            action = agent.step(obs, tools)
            step_latencies_ms.append((time.perf_counter() - t0) * 1000.0)
            game.handle_tool(action.tool, action.params)
            total_turns += 1

        scores.append(float(game.score))
    total_wall_s = time.perf_counter() - wall_start

    sorted_lat = sorted(step_latencies_ms)
    return {
        "game": game_name,
        "episodes": episodes,
        "minutes_per_episode": minutes,
        "total_turns": total_turns,
        "avg_score": round(statistics.mean(scores), 3),
        "min_score": round(min(scores), 3),
        "max_score": round(max(scores), 3),
        "turns_per_s": round(total_turns / total_wall_s, 2) if total_wall_s > 0 else 0.0,
        "mean_step_ms": round(statistics.mean(step_latencies_ms), 3),
        "p95_step_latency_ms": round(_percentile(sorted_lat, 95.0), 3),
        "wall_s": round(total_wall_s, 3),
    }


def run_benchmark(
    games: list[str] | None = None,
    episodes: int = 5,
    minutes: float = 0.5,
    seed_start: int = 0,
) -> list[dict[str, Any]]:
    """Run `evaluate_game` across the requested mock environments."""
    selected = games or ["collector", "reactor"]
    return [
        evaluate_game(name, episodes=episodes, minutes=minutes, seed_start=seed_start)
        for name in selected
    ]


def format_table(results: list[dict[str, Any]]) -> str:
    """Format benchmark rows into an aligned ASCII summary table."""
    headers = [
        ("Game", "game", "<10"),
        ("Episodes", "episodes", ">8"),
        ("Turns", "total_turns", ">7"),
        ("Avg Score", "avg_score", ">10"),
        ("Turns/s", "turns_per_s", ">9"),
        ("Mean ms", "mean_step_ms", ">9"),
        ("P95 ms", "p95_step_latency_ms", ">9"),
    ]
    header_line = " | ".join(f"{label:{fmt}}" for label, _, fmt in headers)
    sep_line = "-+-".join("-" * len(f"{label:{fmt}}") for label, _, fmt in headers)
    lines = [header_line, sep_line]
    for row in results:
        lines.append(" | ".join(f"{row[key]:{fmt}}" for _, key, fmt in headers))
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Benchmark Agent on local visual mock games.")
    ap.add_argument("--games", nargs="+", default=["collector", "reactor"], choices=sorted(GAMES))
    ap.add_argument("--episodes", type=int, default=5)
    ap.add_argument("--minutes", type=float, default=0.5)
    ap.add_argument("--seed-start", type=int, default=0)
    ap.add_argument("--json", action="store_true", help="Emit JSON only.")
    args = ap.parse_args(argv)

    results = run_benchmark(
        games=args.games,
        episodes=args.episodes,
        minutes=args.minutes,
        seed_start=args.seed_start,
    )
    payload = {"benchmark": results}

    if args.json:
        print(json.dumps(payload, indent=2))
    else:
        print(format_table(results))
        print()
        print(json.dumps(payload, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
