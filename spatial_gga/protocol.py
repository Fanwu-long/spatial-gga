"""Protocol data structures and base real-time environment for Spatial-GGA.

Mirrors the official Kaggle Generalist Gaming Agent (`gga.protocol` / `gga.game`)
interface so agents can be developed, verified, and benchmarked deterministically
offline:

    game.initialize({"minutes": m})
    tools = game.tools()
    obs = game.get_observation()
    res = game.handle_tool(tool, params)  # -> {"ok": bool, "error": str | None}
    game.is_terminal()
    game.stop()
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ToolSpec:
    """Specification of an allowed tool exposed by a game environment."""

    name: str
    parameters: dict = field(default_factory=dict)


@dataclass
class Observation:
    """Single real-time observation emitted at a 20 FPS decision boundary."""

    image: bytes
    info: dict
    elapsed_s: float
    program: dict | None = None
    last_action: dict | None = None


class Action:
    """Validated agent action compatible with `gga.protocol.Action`."""

    def __init__(self, tool: str = "skip", params: dict | None = None) -> None:
        self.tool = tool
        self.params = params or {}

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Action):
            return NotImplemented
        return self.tool == other.tool and self.params == other.params

    def __repr__(self) -> str:
        return f"Action({self.tool!r}, {self.params!r})"


def default_tools() -> list[ToolSpec]:
    """Return the standard 0-999 normalized grid + keyboard tool set."""
    return [
        ToolSpec("click", {"properties": {"x": {"maximum": 999}, "y": {"maximum": 999}}}),
        ToolSpec("move", {"properties": {"x": {"maximum": 999}, "y": {"maximum": 999}}}),
        ToolSpec("press_key", {"properties": {"key": {"type": "string"}}}),
        ToolSpec("sequence", {"properties": {"steps": {"type": "array"}}}),
        ToolSpec("skip"),
        ToolSpec("wait", {"properties": {"ms": {"type": "integer"}}}),
    ]


class BaseGame:
    """Minimal real-time game: fixed decision points, never waits for the agent."""

    dt = 0.2  # one decision point = 4 frames at 20 fps
    name = "base"
    width, height = 480, 360

    def __init__(self, seed: int = 0) -> None:
        self.seed = seed
        self.duration = 60.0
        self.t = 0.0
        self.done = False
        self.score = 0.0
        self.program: dict | None = None
        self.last_action: dict | None = None
        self.tool_specs = default_tools()

    # -- lifecycle -------------------------------------------------------
    def initialize(self, config: dict | None = None) -> None:
        cfg = config or {}
        self.duration = float(cfg.get("minutes", 1.0)) * 60.0
        self.reset()

    def reset(self) -> None:
        self.t = 0.0
        self.done = False
        self.score = 0.0

    def stop(self) -> None:
        self.done = True

    def tools(self) -> list[ToolSpec]:
        return self.tool_specs

    def is_terminal(self) -> bool:
        return self.done or self.t >= self.duration

    # -- interface -------------------------------------------------------
    def get_observation(self) -> Observation:
        return Observation(
            image=self.render_jpeg(),
            info={
                "description": self.description(),
                "controls": self.controls(),
                "width": self.width,
                "height": self.height,
            },
            elapsed_s=self.t,
            program=self.program,
            last_action=self.last_action,
        )

    def handle_tool(self, tool: str, params: dict) -> dict:
        ok, err = self.apply(tool, params or {})
        self.t += self.dt
        self.last_action = {"tool": tool, "ok": ok}
        return {"ok": ok, "error": err}

    # -- to override -----------------------------------------------------
    def description(self) -> str:
        return ""

    def controls(self) -> dict:
        return {}

    def apply(self, tool: str, params: dict) -> tuple[bool, str | None]:
        return True, None

    def render_jpeg(self) -> bytes:
        raise NotImplementedError
