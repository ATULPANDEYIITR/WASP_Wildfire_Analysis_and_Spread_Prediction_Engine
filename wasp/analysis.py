"""One-factor-at-a-time sensitivity analysis for WASP scenarios.

Sensitivity results compare controlled parameter changes under one fixed random
seed. They are exploratory model diagnostics, not confidence intervals or
validated real-world fire forecasts.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import replace
from typing import Any

from .model import MODEL_NAME, Scenario, ScenarioError, SimulationResult, simulate

MAX_SENSITIVITY_VALUES = 25

# Each entry is (scenario section, field, lower bound, upper bound,
# lower bound is exclusive, upper bound is exclusive, must be an integer).
_PARAMETER_RULES: dict[str, tuple[str, str, float, float, bool, bool, bool]] = {
    "weather.wind_speed_kmh": ("weather", "wind_speed_kmh", 0.0, 100.0, False, False, False),
    "weather.wind_direction_deg": ("weather", "wind_direction_deg", 0.0, 360.0, False, True, False),
    "model.base_spread_probability": ("model", "base_spread_probability", 0.0, 1.0, True, False, False),
    "model.max_steps": ("model", "max_steps", 1.0, 10000.0, False, False, True),
    "model.cell_size_m": ("model", "cell_size_m", 0.0, 10000.0, True, False, False),
    "model.uphill_sensitivity": ("model", "uphill_sensitivity", 0.0, 2.0, False, False, False),
}

SENSITIVITY_PARAMETERS = tuple(sorted(_PARAMETER_RULES))


def _validated_values(parameter: str, values: Sequence[int | float]) -> list[int | float]:
    if parameter not in _PARAMETER_RULES:
        choices = ", ".join(sorted(_PARAMETER_RULES))
        raise ScenarioError(f"unsupported sensitivity parameter '{parameter}'; choose from: {choices}")
    if isinstance(values, (str, bytes)) or not isinstance(values, Sequence):
        raise ScenarioError("sensitivity values must be a sequence of numbers")
    if not 1 <= len(values) <= MAX_SENSITIVITY_VALUES:
        raise ScenarioError(
            f"sensitivity analysis requires between 1 and {MAX_SENSITIVITY_VALUES} values"
        )

    _, _, low, high, low_exclusive, high_exclusive, integer_only = _PARAMETER_RULES[parameter]
    validated: list[int | float] = []
    for index, value in enumerate(values):
        label = f"sensitivity values[{index}]"
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ScenarioError(f"{label} must be a number")
        try:
            number = float(value)
        except (OverflowError, ValueError) as exc:
            raise ScenarioError(f"{label} must be finite") from exc
        if not math.isfinite(number):
            raise ScenarioError(f"{label} must be finite")
        lower_ok = number > low if low_exclusive else number >= low
        upper_ok = number < high if high_exclusive else number <= high
        if not (lower_ok and upper_ok):
            left = "(" if low_exclusive else "["
            right = ")" if high_exclusive else "]"
            raise ScenarioError(f"{label} must be in the range {left}{low:g}, {high:g}{right}")
        if integer_only and (not isinstance(value, int) or isinstance(value, bool)):
            raise ScenarioError(f"{label} must be an integer")
        if value in validated:
            raise ScenarioError("sensitivity values must be unique")
        validated.append(value)
    return validated


def _with_parameter(
    scenario: Scenario,
    parameter: str,
    value: int | float,
) -> Scenario:
    section, field, *_ = _PARAMETER_RULES[parameter]
    if section == "weather":
        return replace(scenario, weather=replace(scenario.weather, **{field: value}))
    return replace(scenario, model=replace(scenario.model, **{field: value}))


def _summary(result: SimulationResult) -> dict[str, int | float]:
    return {
        "burned_cells": result.burned_cells,
        "burned_fraction": result.burned_fraction,
        "estimated_burned_area_m2": result.burned_cells * result.cell_size_m**2,
        "spread_steps": result.spread_steps,
    }


def analyze_sensitivity(
    scenario: Scenario,
    parameter: str,
    values: Sequence[int | float],
    seed: int = 42,
) -> dict[str, Any]:
    """Measure how one selected model parameter changes seeded simulation output.

    The baseline scenario and every requested value are simulated with the same
    random seed. At most 25 distinct parameter values are accepted to bound the
    total work. Only explicitly supported numeric parameters can be varied.
    """
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ScenarioError("seed must be an integer")
    checked_values = _validated_values(parameter, values)
    baseline_value = getattr(
        scenario.weather if _PARAMETER_RULES[parameter][0] == "weather" else scenario.model,
        _PARAMETER_RULES[parameter][1],
    )
    baseline = _summary(simulate(scenario, seed=seed))
    observations: list[dict[str, Any]] = []

    for value in checked_values:
        result = _summary(simulate(_with_parameter(scenario, parameter, value), seed=seed))
        observations.append({
            "value": value,
            "summary": result,
            "delta_vs_baseline": {
                key: result[key] - baseline[key]
                for key in baseline
            },
        })

    return {
        "model": MODEL_NAME,
        "analysis": "one_factor_at_a_time_sensitivity",
        "parameter": parameter,
        "seed": seed,
        "baseline": {"value": baseline_value, "summary": baseline},
        "observations": observations,
        "interpretation_note": (
            "Each observation changes one parameter while holding the other scenario inputs "
            "and random seed fixed. Results describe this model and scenario only; they are "
            "not confidence intervals, calibrated probabilities, or operational forecasts."
        ),
    }
