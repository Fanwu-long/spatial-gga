# Spatial-GGA

**English** | [简体中文](README_zh.md) | [**Interactive Video Showcase (中文 / EN)**](https://fanwu-long.github.io/spatial-gga/)

A 20 FPS non-blocking browser game agent and deterministic offline evaluation harness built for the Kaggle **Generalist Gaming Agent (GGA)** benchmark.

The agent plays unseen browser games continuously from raw JPEG screen frames using normalized `0–999` mouse/keyboard actions under a strict **200 ms** real-time step deadline, achieving **`0.048 ms` P95 latency (`>4,000×` margin)** with automatic game-reset detection and frame-stall recovery.

![Collector Score](https://img.shields.io/badge/collector_avg-1.00-2ea043)
![P95 Latency](https://img.shields.io/badge/P95_latency-0.048_ms-1f6feb)
![Tests](https://img.shields.io/badge/tests-15%20passing-6e7681)

![Spatial-GGA Live 20 FPS Simulator Playback](docs/assets/gga_live_gameplay.gif)

---

## What It Solves

In real-time browser game evaluation, the environment runs at **20 FPS** with a decision window every 4 frames (**200 ms**) and never pauses while the agent thinks. Heavy VLM loops (~1–3s/step) drop physics frames, while simple scripts freeze on start menus or cross-game transitions.

`spatial-gga` addresses this with three components:
1. **Non-Blocking Action Scheduler** ([`agent.py`](spatial_gga/agent.py)): Queues atomic action `sequence` blocks and emits `skip` while sequences execute, sustaining **736–827 turns/s** at **`0.048 ms` P95 latency**.
2. **Reset & Frame-Stall Recovery**: Detects cross-game rollbacks (`obs.elapsed_s`) and static screens via perceptual frame differencing, triggering menu-opener clicks and systematic `0–999` spatial patrol sweeps.
3. **Offline Protocol Twin & Packager** ([`protocol.py`](spatial_gga/protocol.py), [`simulator.py`](spatial_gga/simulator.py), [`packager.py`](spatial_gga/packager.py)): Provides deterministic `collector` and `reactor` visual simulators, throughput/latency benchmarking, spec-gate verification, and one-command Kaggle notebook packaging.

---

## System Architecture

![Spatial-GGA SDK & Benchmark Architecture](docs/assets/architecture_gga_pipeline.png)

---

## Local Benchmark Results (`spatial-gga bench`)

| Simulator | Episodes | Total Turns | Avg Score | Throughput (turns/s) | Mean Step (ms) | P95 Step Latency (ms) |
|---|---:|---:|---:|---:|---:|---:|
| `collector` | 5 | 755 | **`1.00`** | `736.17` | `0.035` | **`0.048`** |
| `reactor` | 5 | 755 | **`0.46`** | `826.64` | `0.032` | **`0.049`** |

![Simulator Frames and Latency Distribution](docs/assets/gga_gameplay_and_latency.png)

---

## Quickstart

```bash
pip install -e .
spatial-gga bench                           # 5-episode score & P95 latency benchmark
spatial-gga play --game collector --minutes 0.5
spatial-gga check-specs                     # validate experiment ledger
python -m unittest discover -s tests -v     # 15/15 unit tests
spatial-gga build-notebook --user <kaggle-username>
```

<details>
<summary>Package Layout & Python API</summary>

<br/>

```text
spatial-gga/
├── spatial_gga/
│   ├── agent.py          # Self-contained 20 FPS non-blocking reactive agent
│   ├── protocol.py       # Offline twin of Kaggle GGA protocol & BaseGame
│   ├── simulator.py      # Deterministic visual environments (collector, reactor)
│   ├── benchmark.py      # Multi-episode throughput & P95 latency harness
│   ├── packager.py       # Offline Kaggle notebook & kernel-metadata builder
│   ├── spec_gate.py      # Experiment ledger & artifact validator
│   └── cli.py            # CLI: bench | play | check-specs | build-notebook
├── experiments/          # Experiment ledger (E01)
└── tests/                # 15 unit & contract tests
```

```python
from spatial_gga import Agent
from spatial_gga.simulator import CollectorGame

game = CollectorGame(seed=0)
game.initialize({"minutes": 0.5})
agent = Agent()

while not game.is_terminal():
    obs = game.get_observation()
    action = agent.step(obs, game.tools())
    game.handle_tool(action.tool, action.params)
```

</details>
