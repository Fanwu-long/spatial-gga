<div align="center">

# Spatial-GGA · Real-Time 20 FPS Generalist Gaming Agent SDK

**Vision-to-Action Browser Game Control Under Strict 200 ms Real-Time Deadlines**

[![Collector Benchmark](https://img.shields.io/badge/Collector_5--Ep_Avg-1.00-10b981?style=for-the-badge)](experiments/E01_v0_reactive_patrol.json)
[![P95 Latency](https://img.shields.io/badge/P95_Step_Latency-0.048_ms_(4000x_Margin)-38bdf8?style=for-the-badge)](spatial_gga/benchmark.py)
[![Test Suite](https://img.shields.io/badge/SDK_&_Spec_Tests-15_PASS-6366f1?style=for-the-badge)](tests/)
[![Workflow](https://img.shields.io/badge/Engineering-6--Step_Spec--Driven_Gate-f59e0b?style=for-the-badge)](WORKFLOW.md)

<br/>

<img src="docs/assets/gga_gameplay_and_latency.png" alt="Spatial-GGA Visual Mock Environments and Latency Profile" width="100%"/>

*Live frames captured from our offline `collector` & `reactor` visual simulators alongside the real step-latency histogram (`P95 < 0.05 ms` vs. the `200 ms` real-time 20 FPS decision deadline).*

</div>

---

## The Engineering Story

Inspired by generalist embodied agents (**Gato**, Reed et al., TMLR 2022; **SIMA**, Google DeepMind 2024; **Cradle**, Tan et al., 2024), the **Kaggle Generalist Gaming Agent (GGA)** benchmark challenges one agent to play **32 unseen browser games** continuously from raw JPEG screen observations and `0–999` grid mouse/keyboard actions.

> [!IMPORTANT]
> **The Core Systems Bottleneck:** The browser runs at **20 FPS** with a decision point every 4 frames (**200 ms**), and **the game never waits for the agent**. Slow VLM loops (~1–3s/step) drop physics frames, while naive reactive scripts freeze on menus or cross-game transitions.

The `spatial-gga` SDK solves this with three modular engineering primitives:
1. **Non-Blocking Reactive Core (`spatial_gga/agent.py`)**: Schedules atomic action `sequence` blocks and emits `skip` while sequences execute, achieving **736–827 turns/s** and **0.048 ms p95 latency**.
2. **Autonomous Reset & Frame-Stall Recovery**: Detects cross-game boundary rollbacks (`obs.elapsed_s`) and static-screen traps via perceptual frame differencing, triggering opener clicks and systematic spatial patrol sweeps.
3. **Deterministic Offline Verification & Packaging SDK (`spatial_gga/`)**: Mirrors the official hidden Kaggle protocol (`protocol.py`) with visual `collector` and `reactor` simulators (`simulator.py`), multi-episode telemetry (`benchmark.py`), self-contained Kaggle notebook packaging (`packager.py`), and spec-gated contract validation (`spec_gate.py`, `tests/`).

---

## Control Loop Architecture

```mermaid
flowchart LR
    OBS[JPEG Screen + Metadata<br/>20 FPS · 200ms Window] --> RST{Reset / Elapsed Rollback?}
    RST -- Yes --> OPN[Opener Routine<br/>Menu & Start Probe]
    RST -- No --> STL{Perceptual Frame Stall?}
    STL -- Yes --> REC[Stall Recovery Sweep<br/>0-999 Grid Exploration]
    STL -- No --> ACT[Non-Blocking Action Sequence<br/>or Skip Continuation]
    OPN --> OUT[Validated Action<br/>click / key / sequence / skip]
    REC --> OUT
    ACT --> OUT
```

---

## SDK Architecture

```text
spatial-gga/
├── pyproject.toml                       # Installable SDK package & `spatial-gga` CLI entry point
├── spatial_gga/
│   ├── __init__.py                      # Public exports: Agent, Action, Observation, ToolSpec
│   ├── agent.py                         # Self-contained 20 FPS non-blocking reactive agent
│   ├── protocol.py                      # Offline twin of the official GGA protocol & BaseGame
│   ├── simulator.py                     # Deterministic visual simulators (collector, reactor)
│   ├── benchmark.py                     # Multi-episode throughput & P95 latency harness
│   ├── packager.py                      # Offline Kaggle notebook & kernel-metadata builder
│   ├── spec_gate.py                     # Zero-dependency experiment spec & artifact validator
│   └── cli.py                           # Unified CLI (bench | play | check-specs | build-notebook)
├── experiments/
│   └── E01_v0_reactive_patrol.json      # Spec-gated baseline experiment ledger
├── docs/assets/
│   └── gga_gameplay_and_latency.png     # Simulator frames & latency distribution figure
└── tests/                               # Contract, benchmark, spec-gate, and CLI unit tests
```

---

## Observed Local Benchmark (`spatial-gga bench`)

| Mock Game | Episodes | Total Turns | Avg Score | Throughput (turns/s) | Mean Step (ms) | P95 Step Latency (ms) |
|---|---:|---:|---:|---:|---:|---:|
| `collector` | 5 | 755 | **1.00** | 736.17 | 0.035 | **0.048** |
| `reactor` | 5 | 755 | **0.46** | 826.64 | 0.032 | **0.049** |

---

## Quickstart & Verification

```bash
# 1. Install the SDK in editable mode
pip install -e .

# 2. Run multi-episode local benchmark (score + P95 latency)
spatial-gga bench

# 3. Play a single offline simulator episode
spatial-gga play --game collector --minutes 0.5

# 4. Validate the spec-driven experiment ledger
spatial-gga check-specs

# 5. Package a self-contained offline Kaggle submission notebook
spatial-gga build-notebook --user <kaggle-username>

# 6. Run the full unit test suite (15/15 PASS)
python -m unittest discover -s tests -v
```

### Python SDK Usage

```python
from spatial_gga import Agent, Action, Observation, ToolSpec
from spatial_gga.simulator import CollectorGame

game = CollectorGame(seed=0)
game.initialize({"minutes": 0.5})
agent = Agent()

while not game.is_terminal():
    obs: Observation = game.get_observation()
    action: Action = agent.step(obs, game.tools())
    game.handle_tool(action.tool, action.params)
```
