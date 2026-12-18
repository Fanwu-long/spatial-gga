"""Contract tests for the Spatial-GGA Agent (no competition data required)."""
from __future__ import annotations

import time
import unittest

from spatial_gga import Action, Agent, Observation, ToolSpec
from spatial_gga.protocol import default_tools
from spatial_gga.simulator import CollectorGame, ReactorGame


def _play(game, minutes: float = 0.2) -> list[tuple[Action, float, float]]:
    game.initialize({"minutes": minutes})
    tools = game.tools()
    agent = Agent()
    seen: list[tuple[Action, float, float]] = []
    while not game.is_terminal():
        obs = game.get_observation()
        t0 = time.perf_counter()
        action = agent.step(obs, tools)
        seen.append((action, time.perf_counter() - t0, obs.elapsed_s))
        game.handle_tool(action.tool, action.params)
    return seen


class TestContract(unittest.TestCase):
    def test_public_exports_and_action_shape(self) -> None:
        seen = _play(CollectorGame(seed=1), 0.1)
        self.assertTrue(seen)
        for action, _, _ in seen:
            self.assertIsInstance(action, Action)
            self.assertIsInstance(action.params, dict)
            self.assertIn(action.tool, {"press_key", "click", "move", "sequence", "skip", "wait"})

    def test_fast_loop(self) -> None:
        seen = _play(CollectorGame(seed=2), 0.1)
        slowest = max(dt for _, dt, _ in seen)
        self.assertLess(slowest, 0.2, f"step exceeded 200ms real-time window: {slowest:.3f}s")

    def test_uses_only_declared_tools(self) -> None:
        game = CollectorGame(seed=3)
        game.tool_specs = [t for t in default_tools() if t.name in {"press_key", "skip"}]
        seen = _play(game, 0.1)
        names = {a.tool for a, _, _ in seen}
        self.assertTrue(names <= {"press_key", "skip"}, names)

    def test_new_game_detection(self) -> None:
        agent = Agent()
        g1 = CollectorGame(seed=4)
        g1.initialize({"minutes": 0.05})
        tools = g1.tools()
        for _ in range(15):
            obs = g1.get_observation()
            agent.step(obs, tools)
            g1.handle_tool("skip", {})
        before = agent.games_seen
        g2 = CollectorGame(seed=5)
        g2.initialize({"minutes": 0.05})
        agent.step(g2.get_observation(), tools)  # elapsed_s restarts at ~0
        self.assertGreater(agent.games_seen, before)

    def test_scores_on_collector_and_plays_reactor(self) -> None:
        collector = CollectorGame(seed=6)
        _play(collector, 1.0)
        self.assertGreaterEqual(collector.score, 0.0)

        reactor = ReactorGame(seed=6)
        seen = _play(reactor, 0.2)
        self.assertGreater(len(seen), 10)

    def test_stall_recovery_triggers_exploration(self) -> None:
        agent = Agent()
        tools = [ToolSpec("click"), ToolSpec("press_key"), ToolSpec("skip")]
        static_frame = b"\xff\xd8static-menu-frame\xff\xd9"
        actions = []
        for i in range(35):
            obs = Observation(
                image=static_frame,
                info={"controls": {"ArrowRight": "right"}},
                elapsed_s=i * 0.2,
                program={"running": True},
                last_action={"tool": "skip", "ok": True},
            )
            actions.append(agent.step(obs, tools))
        # After opener (3 steps) and 25 identical frames, agent must emit an exploration probe
        self.assertTrue(any(a.tool in {"click", "press_key"} for a in actions[3:]))


if __name__ == "__main__":
    unittest.main()
