"""Unified command-line interface for the Spatial-GGA SDK.

Usage:
    spatial-gga bench [--games collector reactor] [--episodes 5] [--minutes 0.5] [--json]
    spatial-gga play [--game collector] [--minutes 1.0] [--seed 0] [--json]
    spatial-gga check-specs [--specs-dir experiments] [--repo-root .] [--json]
    spatial-gga build-notebook [--user <kaggle-username>] [--output-dir notebooks]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from spatial_gga import __version__
from spatial_gga.benchmark import format_table, run_benchmark
from spatial_gga.packager import DEFAULT_OUTPUT_DIR, build_notebook
from spatial_gga.simulator import GAMES, play_episode
from spatial_gga.spec_gate import check_directory, default_repo_root


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="spatial-gga",
        description="Spatial-GGA: Real-time 20 FPS Generalist Gaming Agent SDK.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    # bench
    p_bench = sub.add_parser("bench", help="Run multi-episode latency & score benchmark.")
    p_bench.add_argument("--games", nargs="+", default=["collector", "reactor"], choices=sorted(GAMES))
    p_bench.add_argument("--episodes", type=int, default=5)
    p_bench.add_argument("--minutes", type=float, default=0.5)
    p_bench.add_argument("--seed-start", type=int, default=0)
    p_bench.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON only.")

    # play
    p_play = sub.add_parser("play", help="Play a single offline mock game episode.")
    p_play.add_argument("--game", default="collector", choices=sorted(GAMES))
    p_play.add_argument("--minutes", type=float, default=1.0)
    p_play.add_argument("--seed", type=int, default=0)
    p_play.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON only.")

    # check-specs
    p_specs = sub.add_parser("check-specs", help="Validate spec-driven experiment ledger.")
    p_specs.add_argument("--specs-dir", type=Path, default=Path("experiments"))
    p_specs.add_argument("--repo-root", type=Path, default=default_repo_root())
    p_specs.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON only.")

    # build-notebook
    p_nb = sub.add_parser("build-notebook", help="Package self-contained Kaggle submission notebook.")
    p_nb.add_argument("--user", default="CHANGE_ME", help="Kaggle username")
    p_nb.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    p_nb.add_argument("--kernel-slug", default="gga-agent-v0")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "bench":
        results = run_benchmark(
            games=args.games,
            episodes=args.episodes,
            minutes=args.minutes,
            seed_start=args.seed_start,
        )
        payload = {"benchmark": results}
        if args.as_json:
            print(json.dumps(payload, indent=2))
        else:
            print(format_table(results))
            print()
            print(json.dumps(payload, indent=2))
        return 0

    if args.command == "play":
        summary = play_episode(
            game_name=args.game,
            minutes=args.minutes,
            seed=args.seed,
            verbose=not args.as_json,
        )
        if args.as_json:
            print(json.dumps(summary, indent=2))
        else:
            print(
                f"\n[{summary['game']}] steps={summary['steps']} game_time={summary['game_time_s']:.1f}s "
                f"score={summary['score']:.2f} wall={summary['wall_s']:.2f}s tools={summary['tools']}"
            )
        return 0

    if args.command == "check-specs":
        specs_dir = args.specs_dir if args.specs_dir.is_absolute() else args.repo_root / args.specs_dir
        ok, results = check_directory(specs_dir, args.repo_root)
        if args.as_json:
            print(json.dumps({"ok": ok, "specs": results}, indent=2, ensure_ascii=False))
        else:
            for r in results:
                tag = "PASS" if r["ok"] else "FAIL"
                print(
                    f"[{tag}] {r.get('id', r['file']):<32} "
                    f"status={r.get('status')} decision={r.get('decision')}"
                )
                for err in r["errors"]:
                    print(f"       error: {err}")
        return 0 if ok else 2

    if args.command == "build-notebook":
        nb_path, meta_path = build_notebook(
            user=args.user,
            output_dir=args.output_dir,
            kernel_slug=args.kernel_slug,
        )
        print("wrote", nb_path)
        print("wrote", meta_path)
        return 0

    parser.error(f"unknown command: {args.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
