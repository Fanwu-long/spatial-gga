"""Build a self-contained Kaggle submission notebook from `spatial_gga/agent.py`.

Writes `submission.ipynb` and `kernel-metadata.json` into the target output
directory (default: `notebooks/`). The notebook embeds `spatial_gga/agent.py`
directly so offline Kaggle Code reruns require no external network access.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parent
DEFAULT_OUTPUT_DIR = Path("notebooks")

HEADER = """# Spatial-GGA Agent Submission

One `Agent` plays all 32 games. The game never waits for us: the fast loop answers
with a held `sequence` program (or `skip`) and never blocks.

**To submit:** Save & Run All (writes the placeholder `submission.parquet`), wait
for COMPLETE, then submit that version. The rerun starts this notebook again and
plays every game against the agent; the server must be up within 15 minutes and
one decision may take at most 90 seconds.
"""

SETUP = '''import sys, pathlib
print("python", sys.version.split()[0])
for base in ["/kaggle/input", "/kaggle/working"]:
    p = pathlib.Path(base)
    print(base, "exists:", p.exists(), "entries:", len(list(p.iterdir())) if p.exists() else 0)
'''

RUN = '''import pathlib
from kaggle_evaluation.gga.gga_inference_server import GGAInferenceServer

pathlib.Path("/kaggle/working/agent.py").write_text("from __main__ import Agent\\n")
print("agent.py written, starting inference server")
GGAInferenceServer().run()
'''


def _code_cell(src: str) -> dict:
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": src.splitlines(keepends=True),
    }


def _md_cell(src: str) -> dict:
    return {
        "cell_type": "markdown",
        "metadata": {},
        "source": src.splitlines(keepends=True),
    }


def build_notebook(
    user: str = "CHANGE_ME",
    output_dir: Path | None = None,
    kernel_slug: str = "gga-agent-v0",
) -> tuple[Path, Path]:
    """Generate `submission.ipynb` and `kernel-metadata.json` in `output_dir`."""
    out_dir = Path(output_dir) if output_dir is not None else DEFAULT_OUTPUT_DIR
    agent_src = (PACKAGE_DIR / "agent.py").read_text(encoding="utf-8")

    nb = {
        "cells": [
            _md_cell(HEADER),
            _code_cell(SETUP),
            _md_cell("## Agent (embedded from `spatial_gga/agent.py`)\n"),
            _code_cell(agent_src),
            _md_cell("## Submit\n"),
            _code_cell(RUN),
        ],
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python", "version": "3.11"},
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }

    out_dir.mkdir(parents=True, exist_ok=True)
    nb_path = out_dir / "submission.ipynb"
    meta_path = out_dir / "kernel-metadata.json"

    nb_path.write_text(json.dumps(nb, indent=1, ensure_ascii=False), encoding="utf-8")
    meta = {
        "id": f"{user}/{kernel_slug}",
        "title": kernel_slug,
        "code_file": "submission.ipynb",
        "language": "python",
        "kernel_type": "notebook",
        "is_private": True,
        "enable_gpu": True,
        "enable_internet": False,
        "dataset_sources": [],
        "competition_sources": ["generalist-gaming-agent"],
        "kernel_sources": [],
    }
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return nb_path, meta_path


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Build self-contained Kaggle submission notebook.")
    ap.add_argument("--user", default="CHANGE_ME", help="Kaggle username")
    ap.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR, help="Output directory")
    ap.add_argument("--kernel-slug", default="gga-agent-v0", help="Kaggle kernel slug/title")
    args = ap.parse_args(argv)

    nb_path, meta_path = build_notebook(
        user=args.user,
        output_dir=args.output_dir,
        kernel_slug=args.kernel_slug,
    )
    print("wrote", nb_path)
    print("wrote", meta_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
