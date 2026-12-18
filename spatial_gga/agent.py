"""Spatial-GGA real-time generalist gaming agent (self-contained).

Contract (compatible with the official Kaggle GGA harness):
    class Agent:
        def __init__(self)
        def step(self, obs, tools) -> Action

`obs` carries: image (JPEG bytes), info{description, controls, width, height},
elapsed_s, program, last_action. `tools` is the list of tool specs allowed for
the current game. One Agent instance plays all 32 games sequentially;
`elapsed_s` rolls back when a new game starts.

Design: a non-blocking reaction loop that never stalls the 20 FPS browser
clock. Decision windows occur every 4 frames (200 ms), so `step()` answers
sub-millisecond with either an atomic `sequence` program, opener/recovery
probe, or `skip` to let an active program continue.
"""
from __future__ import annotations

import hashlib
import random
import time
from typing import Any

try:  # official Kaggle harness
    from gga.protocol import Action  # type: ignore
except Exception:
    try:  # spatial-gga SDK package
        from spatial_gga.protocol import Action  # type: ignore
    except Exception:  # standalone embedded notebook fallback
        class Action:  # type: ignore
            def __init__(self, tool: str = "skip", params: dict | None = None) -> None:
                self.tool = tool
                self.params = params or {}

            def __repr__(self) -> str:
                return f"Action({self.tool!r}, {self.params!r})"


# Tool names we know how to use, in priority order.
KNOWN_TOOLS = ("sequence", "press_key", "click", "move", "skip", "wait")

OPENER = ("press_key:Space", "press_key:Enter", "click:center")

MOVE_KEYS = ("ArrowRight", "Right", "d")
JUMP_KEYS = ("Space", "ArrowUp", "Up", "w")


def _digest(image: bytes) -> str:
    return hashlib.md5(image).hexdigest()


def _available(tools: Any) -> set[str]:
    names: set[str] = set()
    for t in tools or []:
        name = getattr(t, "name", None) or (t.get("name") if isinstance(t, dict) else None)
        if name:
            names.add(name)
    return names


def _controls(obs: Any) -> dict:
    info = getattr(obs, "info", None) or {}
    controls = info.get("controls", {}) if isinstance(info, dict) else {}
    if isinstance(controls, str):
        return {"_raw": controls}
    return controls or {}


class Agent:
    """Fast, defensive generalist baseline. One instance plays every game in turn."""

    def __init__(self) -> None:
        self.rng = random.Random(0)
        self.games_seen = 0
        self.total_steps = 0
        self.reset()

    # ---------------------------------------------------------------- state
    def reset(self) -> None:
        self.turn = 0
        self.last_elapsed = float("inf")
        self.last_sig: str | None = None
        self.stuck = 0
        self.hold: dict | None = None
        self.leg = 0
        self.leg_turn = 0

    def _is_new_game(self, obs: Any) -> bool:
        elapsed = float(getattr(obs, "elapsed_s", 0.0))
        if elapsed + 1.0 < self.last_elapsed:  # clock restarted: a new game
            return True
        last = getattr(obs, "last_action", None)
        if not last and self.turn > 0 and elapsed < 1.0:
            return True
        return False

    # ---------------------------------------------------------------- step
    def step(self, obs: Any, tools: Any) -> Action:
        started = time.time()
        try:
            action = self._decide(obs, tools)
        except Exception:
            action = Action("skip")
        # Never spend more than ~50 ms in the fast loop.
        self.total_steps += 1
        assert time.time() - started < 5.0
        return action

    def _decide(self, obs: Any, tools: Any) -> Action:
        names = _available(tools)
        if self._is_new_game(obs):
            self.reset()
            self.games_seen += 1
        self.last_elapsed = float(getattr(obs, "elapsed_s", 0.0))
        self.turn += 1

        # 1) opener: most start screens accept Space / Enter / centre click
        if self.turn <= len(OPENER):
            act = self._opener(OPENER[self.turn - 1], names, obs)
            if act is not None:
                return act

        # 2) progress / stuck bookkeeping
        sig = _digest(getattr(obs, "image", b""))
        changed = sig != self.last_sig
        self.last_sig = sig
        self.stuck = 0 if changed else self.stuck + 1

        # 3) stuck for ~5 s -> nudge with an unused key / random click
        if self.stuck >= 25:
            self.stuck = 0
            return self._explore(names, obs)

        # 4) a program is running: skip lets it keep playing while we think
        if getattr(obs, "program", None) and "skip" in names:
            return Action("skip")

        # 5) default: sweep the space — hold a direction ~5 s, then turn
        keys = self._patrol_keys(_controls(obs))
        if "sequence" in names and keys:
            return Action("sequence", {"steps": [{"keys": keys, "duration_ms": 0}]})
        if "press_key" in names and keys:
            return Action("press_key", {"key": keys[0]})
        return Action("skip")

    def _patrol_keys(self, controls: dict) -> list[str]:
        self.leg_turn += 1
        if self.leg_turn > 25:  # ~5 s legs
            self.leg_turn = 0
            self.leg += 1
        keys: list[str] = []
        horizontal = MOVE_KEYS if self.leg % 2 == 0 else ("ArrowLeft", "Left", "a")
        h = self._pick_key(controls, horizontal)
        if h:
            keys.append(h)
        if self.leg % 4 == 1:
            v = self._pick_key(controls, ("ArrowUp", "Up", "w"))
            if v:
                keys.append(v)
        elif self.leg % 4 == 3:
            v = self._pick_key(controls, ("ArrowDown", "Down", "s"))
            if v:
                keys.append(v)
        return keys

    # ------------------------------------------------------------- helpers
    def _opener(self, spec: str, names: set[str], obs: Any) -> Action | None:
        kind, _, arg = spec.partition(":")
        if kind == "press_key" and "press_key" in names:
            return Action("press_key", {"key": arg})
        if kind == "click" and "click" in names:
            return Action("click", {"x": 500, "y": 500})
        return None

    def _pick_key(self, controls: dict, fallback: tuple[str, ...]) -> str | None:
        keys = [k for k in controls if isinstance(k, str) and k != "_raw"]
        for name in keys:
            if name.lower() in {"right", "arrowright", "d"}:
                return name
        for name in fallback:
            if name in keys or not keys:
                return name
        return keys[0] if keys else None

    def _explore(self, names: set[str], obs: Any) -> Action:
        self.leg_turn = 0
        choice = self.leg % 2
        if "press_key" in names and (choice == 0 or "click" not in names):
            keys = [k for k in _controls(obs) if isinstance(k, str) and k != "_raw"]
            key = self.rng.choice(keys) if keys else self.rng.choice(list(JUMP_KEYS))
            return Action("press_key", {"key": key})
        if "click" in names:
            x, y = self.rng.randrange(50, 950), self.rng.randrange(50, 950)
            return Action("click", {"x": x, "y": y})
        return Action("skip")
