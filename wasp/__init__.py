"""WASP: Wildfire Analysis and Spread Prediction Engine."""

from .model import (
    MODEL_NAME,
    Grid,
    ModelConfig,
    Scenario,
    ScenarioError,
    SimulationResult,
    Weather,
    simulate,
    simulate_ensemble,
    spread_probability,
)

__all__ = [
    "MODEL_NAME", "Grid", "ModelConfig", "Scenario", "ScenarioError",
    "SimulationResult", "Weather", "simulate", "simulate_ensemble", "spread_probability",
]

__version__ = "1.1.0"
