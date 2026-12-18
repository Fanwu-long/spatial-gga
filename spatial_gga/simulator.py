"""Deterministic visual mock games implementing the real-time GGA protocol.

Two lightweight games exercise the full agent contract offline (new-game
detection, held-key sequence programs, skip continuations, clicks, and
perceptual stall detection):
  - `CollectorGame` (`collector`): arrow-key movement, dot collection, moving hazard.
  - `ReactorGame` (`reactor`): visual panel highlight and directional key reaction.
"""
from __future__ import annotations

import collections
import io
import random
import time
from typing import Any

from PIL import Image, ImageDraw

from spatial_gga.protocol import BaseGame

COLORS = {
    "bg": (18, 20, 32),
    "dot": (255, 214, 64),
    "hazard": (240, 64, 64),
    "player": (84, 200, 255),
    "panel": (56, 60, 78),
    "lit": (120, 255, 160),
    "text": (230, 230, 240),
}


def _encode(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=80)
    return buf.getvalue()


def _toast(draw: ImageDraw.ImageDraw, game: BaseGame, extra: str = "") -> None:
    # Coarse clock on purpose: a frame that changes every tick would defeat the
    # agent's stuck-frame detection (real games also freeze on menus).
    draw.text(
        (10, 8),
        f"{game.name}  t={game.t // 10 * 10:3.0f}s  score={game.score:.1f} {extra}",
        fill=COLORS["text"],
    )


class CollectorGame(BaseGame):
    """Move with arrow keys, collect yellow dots, avoid the patrolling red hazard."""

    name = "collector"

    def __init__(self, seed: int = 0) -> None:
        super().__init__(seed)
        self.rng = random.Random(seed)
        self.held: set[str] = set()

    def description(self) -> str:
        return "Collect the yellow dots. Avoid the red hazard."

    def controls(self) -> dict:
        return {
            "ArrowUp": "move up",
            "ArrowDown": "move down",
            "ArrowLeft": "move left",
            "ArrowRight": "move right",
            "Space": "dash",
        }

    def reset(self) -> None:
        super().reset()
        self.px, self.py = self.width // 2, self.height // 2
        self.dots = [
            [
                self.rng.randrange(30, self.width - 30),
                self.rng.randrange(self.height // 2 - 50, self.height // 2 + 50),
            ]
            for _ in range(8)
        ]
        self.hx, self.hy = 40, 40
        self.hdir = 1
        self.held = set()

    def apply(self, tool: str, params: dict) -> tuple[bool, str | None]:
        if tool == "skip":
            return True, None
        if tool == "press_key":
            self._tick({str(params.get("key", ""))})
            return True, None
        if tool == "sequence":
            keys = set()
            for step in params.get("steps", []):
                keys.update(step.get("keys", []))
            self.held = keys
            self._tick(keys)
            return True, None
        return False, f"tool {tool} not used by this game"

    def _tick(self, keys: set[str]) -> None:
        speed = 6 if "Space" in keys else 12
        if "ArrowLeft" in keys:
            self.px -= speed
        if "ArrowRight" in keys:
            self.px += speed
        if "ArrowUp" in keys:
            self.py -= speed
        if "ArrowDown" in keys:
            self.py += speed
        self.px = max(10, min(self.width - 10, self.px))
        self.py = max(30, min(self.height - 10, self.py))

        for dot in list(self.dots):
            if abs(dot[0] - self.px) <= 12 and abs(dot[1] - self.py) <= 12:
                self.score += 1
                self.dots.remove(dot)
                self.dots.append(
                    [
                        self.rng.randrange(30, self.width - 30),
                        self.rng.randrange(self.height // 2 - 50, self.height // 2 + 50),
                    ]
                )

        self.hx += 8 * self.hdir
        if self.hx >= self.width - 20 or self.hx <= 20:
            self.hdir *= -1
        if abs(self.hx - self.px) <= 12 and abs(self.hy - self.py) <= 12:
            self.score = max(0.0, self.score - 1)
            self.px, self.py = self.width // 2, self.height // 2

    def render_jpeg(self) -> bytes:
        img = Image.new("RGB", (self.width, self.height), COLORS["bg"])
        d = ImageDraw.Draw(img)
        for x, y in self.dots:
            d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=COLORS["dot"])
        d.rectangle([self.hx - 8, self.hy - 8, self.hx + 8, self.hy + 8], fill=COLORS["hazard"])
        d.rectangle([self.px - 7, self.py - 7, self.px + 7, self.py + 7], fill=COLORS["player"])
        _toast(d, self)
        return _encode(img)


class ReactorGame(BaseGame):
    """Press the arrow key corresponding to the highlighted visual panel."""

    KEYS = ["ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight"]
    name = "reactor"

    def __init__(self, seed: int = 0) -> None:
        super().__init__(seed)
        self.rng = random.Random(seed)
        self.target = self.KEYS[0]

    def description(self) -> str:
        return "Press the arrow key shown by the bright panel."

    def controls(self) -> dict:
        return {k: f"press {k}" for k in self.KEYS}

    def reset(self) -> None:
        super().reset()
        self.target = self.rng.choice(self.KEYS)

    def apply(self, tool: str, params: dict) -> tuple[bool, str | None]:
        if tool == "skip":
            return True, None
        if tool == "press_key":
            key = str(params.get("key", ""))
            if key not in self.KEYS:
                return True, None
            self.score += 1 if key == self.target else -0.1
            self.target = self.rng.choice(self.KEYS)
            return True, None
        return False, f"tool {tool} not used by this game"

    def render_jpeg(self) -> bytes:
        img = Image.new("RGB", (self.width, self.height), COLORS["bg"])
        d = ImageDraw.Draw(img)
        for i, key in enumerate(self.KEYS):
            x = 30 + i * 110
            fill = COLORS["lit"] if key == self.target else COLORS["panel"]
            d.rectangle([x, 110, x + 90, 230], fill=fill)
            d.text((x + 30, 240), key.replace("Arrow", ""), fill=COLORS["text"])
        _toast(d, self)
        return _encode(img)


GAMES: dict[str, type[BaseGame]] = {
    "collector": CollectorGame,
    "reactor": ReactorGame,
}


def play_episode(
    game_name: str,
    minutes: float = 1.0,
    seed: int = 0,
    agent: Any | None = None,
    verbose: bool = False,
) -> dict[str, Any]:
    """Run a single offline episode and return summary telemetry."""
    if agent is None:
        from spatial_gga.agent import Agent

        agent = Agent()

    game = GAMES[game_name](seed=seed)
    game.initialize({"minutes": minutes})
    tools = game.tools()

    tools_used: collections.Counter[str] = collections.Counter()
    t0 = time.perf_counter()
    steps = 0
    while not game.is_terminal():
        obs = game.get_observation()
        action = agent.step(obs, tools)
        game.handle_tool(action.tool, action.params)
        tools_used[action.tool] += 1
        steps += 1
        if verbose and steps % 50 == 0:
            print(f"  t={obs.elapsed_s:5.1f}s score={game.score:6.1f} last={action.tool}")

    wall_s = time.perf_counter() - t0
    return {
        "game": game_name,
        "seed": seed,
        "steps": steps,
        "game_time_s": round(game.t, 2),
        "score": round(float(game.score), 3),
        "wall_s": round(wall_s, 3),
        "tools": dict(tools_used),
    }
