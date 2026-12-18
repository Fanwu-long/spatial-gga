"""Spatial-GGA: Real-Time 20 FPS Generalist Gaming Agent SDK."""
from __future__ import annotations

from spatial_gga.agent import Agent
from spatial_gga.protocol import Action, Observation, ToolSpec

__version__ = "1.0.0"

__all__ = [
    "Action",
    "Agent",
    "Observation",
    "ToolSpec",
    "__version__",
]
