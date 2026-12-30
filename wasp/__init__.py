"""WASP: Wildfire Analysis and Spread Prediction Engine."""

from .analysis import analyze_sensitivity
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
    "SimulationResult", "Weather", "analyze_sensitivity", "simulate", "simulate_ensemble", "spread_probability",
]

__version__ = "1.1.0"
