"""Deterministic, grid-based wildfire spread simulation primitives.

This model is an educational scenario-analysis tool. It is not a fire-behaviour
forecast, an emergency-response system, or a substitute for authoritative
weather, fuel, terrain, and incident information.
"""

from __future__ import annotations

import math
import random
from collections.abc import Mapping
from dataclasses import dataclass
from statistics import fmean, median, pstdev
from typing import Any

MODEL_NAME = "WASP grid spread model"
MAX_GRID_CELLS = 250_000
MAX_ENSEMBLE_RUNS = 100
_NEIGHBOURS = (
    (-1, -1), (-1, 0), (-1, 1),
    (0, -1),            (0, 1),
    (1, -1),  (1, 0),   (1, 1),
)


class ScenarioError(ValueError):
    """Raised when a scenario contains invalid or inconsistent input data."""


def _number(value: Any, field: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ScenarioError(f"{field} must be a number")
    try:
        result = float(value)
    except (OverflowError, ValueError) as exc:
        raise ScenarioError(f"{field} must be finite") from exc
    if not math.isfinite(result):
        raise ScenarioError(f"{field} must be finite")
    return result


def _bounded_number(value: Any, field: str, low: float, high: float) -> float:
    result = _number(value, field)
    if not low <= result <= high:
        raise ScenarioError(f"{field} must be between {low:g} and {high:g}")
    return result


def _matrix(value: Any, field: str, *, bounded: bool) -> tuple[tuple[float, ...], ...]:
    if not isinstance(value, list) or not value:
        raise ScenarioError(f"grid.{field} must be a non-empty 2D array")
    if len(value) > MAX_GRID_CELLS:
        raise ScenarioError(f"grid.{field} exceeds the {MAX_GRID_CELLS:,}-cell safety limit")
    rows: list[tuple[float, ...]] = []
    width: int | None = None
    for row_index, row in enumerate(value):
        if not isinstance(row, list) or not row:
            raise ScenarioError(f"grid.{field}[{row_index}] must be a non-empty array")
        if width is None:
            width = len(row)
            if len(value) * width > MAX_GRID_CELLS:
                raise ScenarioError(f"grid.{field} exceeds the {MAX_GRID_CELLS:,}-cell safety limit")
        elif len(row) != width:
            raise ScenarioError(f"grid.{field} must be rectangular")
        parsed: list[float] = []
        for column_index, item in enumerate(row):
            label = f"grid.{field}[{row_index}][{column_index}]"
            parsed.append(_bounded_number(item, label, 0.0, 1.0) if bounded else _number(item, label))
        rows.append(tuple(parsed))
    return tuple(rows)


@dataclass(frozen=True)
class Grid:
    """Rectangular raster inputs. Fuel and moisture values use a 0..1 scale."""

    fuel_load: tuple[tuple[float, ...], ...]
    moisture: tuple[tuple[float, ...], ...]
    elevation_m: tuple[tuple[float, ...], ...]

    @property
    def rows(self) -> int:
        return len(self.fuel_load)

    @property
    def columns(self) -> int:
        return len(self.fuel_load[0])

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Grid:
        if not isinstance(data, Mapping):
            raise ScenarioError("grid must be an object")
        fuel = _matrix(data.get("fuel_load"), "fuel_load", bounded=True)
        moisture = _matrix(data.get("moisture"), "moisture", bounded=True)
        elevation = _matrix(data.get("elevation_m"), "elevation_m", bounded=False)
        dimensions = {(len(matrix), len(matrix[0])) for matrix in (fuel, moisture, elevation)}
        if len(dimensions) != 1:
            raise ScenarioError("fuel_load, moisture, and elevation_m must have identical dimensions")
        return cls(fuel_load=fuel, moisture=moisture, elevation_m=elevation)


@dataclass(frozen=True)
class Weather:
    """Wind speed and direction; direction is the bearing the wind blows toward."""

    wind_speed_kmh: float = 0.0
    wind_direction_deg: float = 0.0

    @classmethod
    def from_dict(cls, data: Mapping[str, Any] | None) -> Weather:
        if data is None:
            data = {}
        if not isinstance(data, Mapping):
            raise ScenarioError("weather must be an object")
        speed = _bounded_number(data.get("wind_speed_kmh", 0), "weather.wind_speed_kmh", 0, 100)
        direction = _bounded_number(data.get("wind_direction_deg", 0), "weather.wind_direction_deg", 0, 359.999999)
        return cls(wind_speed_kmh=speed, wind_direction_deg=direction)


@dataclass(frozen=True)
class ModelConfig:
    """Simulation controls and grid-cell geometry."""

    base_spread_probability: float = 0.35
    max_steps: int = 50
    cell_size_m: float = 30.0
    uphill_sensitivity: float = 1.0

    @classmethod
    def from_dict(cls, data: Mapping[str, Any] | None) -> ModelConfig:
        if data is None:
            data = {}
        if not isinstance(data, Mapping):
            raise ScenarioError("model must be an object")
        base = _bounded_number(data.get("base_spread_probability", 0.35), "model.base_spread_probability", 0, 1)
        if base <= 0:
            raise ScenarioError("model.base_spread_probability must be greater than 0")
        raw_steps = data.get("max_steps", 50)
        if isinstance(raw_steps, bool) or not isinstance(raw_steps, int) or not 1 <= raw_steps <= 10000:
            raise ScenarioError("model.max_steps must be an integer between 1 and 10000")
        cell_size = _number(data.get("cell_size_m", 30.0), "model.cell_size_m")
        if cell_size <= 0 or cell_size > 10000:
            raise ScenarioError("model.cell_size_m must be greater than 0 and at most 10000")
        uphill = _bounded_number(data.get("uphill_sensitivity", 1.0), "model.uphill_sensitivity", 0, 2)
        return cls(base, raw_steps, cell_size, uphill)


@dataclass(frozen=True)
class Scenario:
    grid: Grid
    ignitions: tuple[tuple[int, int], ...]
    weather: Weather
    model: ModelConfig

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Scenario:
        if not isinstance(data, Mapping):
            raise ScenarioError("scenario root must be a JSON object")
        grid = Grid.from_dict(data.get("grid"))
        raw_ignitions = data.get("ignitions")
        if not isinstance(raw_ignitions, list) or not raw_ignitions:
            raise ScenarioError("ignitions must contain at least one [row, column] coordinate")
        ignitions: list[tuple[int, int]] = []
        seen: set[tuple[int, int]] = set()
        for index, coordinate in enumerate(raw_ignitions):
            if (not isinstance(coordinate, list) or len(coordinate) != 2
                    or any(isinstance(v, bool) or not isinstance(v, int) for v in coordinate)):
                raise ScenarioError(f"ignitions[{index}] must be a pair of integer [row, column] values")
            row, column = coordinate
            if not (0 <= row < grid.rows and 0 <= column < grid.columns):
                raise ScenarioError(f"ignitions[{index}] coordinate is outside the grid")
            if (row, column) in seen:
                raise ScenarioError(f"ignitions[{index}] duplicates an earlier ignition coordinate")
            if grid.fuel_load[row][column] <= 0:
                raise ScenarioError(f"ignitions[{index}] points to a cell with zero fuel")
            seen.add((row, column))
            ignitions.append((row, column))
        return cls(
            grid=grid,
            ignitions=tuple(ignitions),
            weather=Weather.from_dict(data.get("weather")),
            model=ModelConfig.from_dict(data.get("model")),
        )


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def spread_probability(
    *,
    base_probability: float,
    fuel_load: float,
    moisture: float,
    wind_speed_kmh: float,
    wind_alignment: float,
    uphill_gradient: float,
    uphill_sensitivity: float,
    distance_factor: float,
) -> float:
    """Return a validated per-neighbour ignition probability in [0, 1]."""
    base_probability = _bounded_number(base_probability, "base_probability", 0.0, 1.0)
    if base_probability <= 0.0:
        raise ScenarioError("base_probability must be greater than 0")
    fuel_load = _bounded_number(fuel_load, "fuel_load", 0.0, 1.0)
    moisture = _bounded_number(moisture, "moisture", 0.0, 1.0)
    wind_speed_kmh = _bounded_number(wind_speed_kmh, "wind_speed_kmh", 0.0, 100.0)
    wind_alignment = _bounded_number(wind_alignment, "wind_alignment", -1.0, 1.0)
    uphill_gradient = _number(uphill_gradient, "uphill_gradient")
    uphill_sensitivity = _bounded_number(uphill_sensitivity, "uphill_sensitivity", 0.0, 2.0)
    distance_factor = _bounded_number(distance_factor, "distance_factor", 0.0, 1.0)
    if distance_factor <= 0.0:
        raise ScenarioError("distance_factor must be greater than 0")
    if fuel_load <= 0.0:
        return 0.0
    wind_exponent = _clamp(0.35 * (wind_speed_kmh / 20.0) * wind_alignment, -1.0, math.log(2.5))
    slope_exponent = _clamp(uphill_sensitivity * uphill_gradient, -0.5, 0.8)
    fuel_factor = 0.3 + 0.7 * fuel_load
    dryness_factor = 0.2 + 0.8 * (1.0 - moisture)
    probability = (
        base_probability * fuel_factor * dryness_factor
        * math.exp(wind_exponent) * math.exp(slope_exponent) * distance_factor
    )
    return _clamp(probability, 0.0, 1.0)


@dataclass(frozen=True)
class SimulationResult:
    seed: int
    rows: int
    columns: int
    cell_size_m: float
    ignition_step_grid: tuple[tuple[int, ...], ...]
    new_ignitions_by_step: tuple[int, ...]

    @property
    def burned_cells(self) -> int:
        return sum(value >= 0 for row in self.ignition_step_grid for value in row)

    @property
    def burned_fraction(self) -> float:
        return self.burned_cells / (self.rows * self.columns)

    @property
    def spread_steps(self) -> int:
        """Return the last step at which a new cell ignited (zero if none did)."""
        return max((value for row in self.ignition_step_grid for value in row), default=0)

    def to_dict(self) -> dict[str, Any]:
        return {
            "model": MODEL_NAME,
            "seed": self.seed,
            "grid": {"rows": self.rows, "columns": self.columns, "cell_size_m": self.cell_size_m},
            "summary": {
                "burned_cells": self.burned_cells,
                "total_cells": self.rows * self.columns,
                "burned_fraction": self.burned_fraction,
                "estimated_burned_area_m2": self.burned_cells * self.cell_size_m**2,
                "spread_steps": self.spread_steps,
            },
            "new_ignitions_by_step": list(self.new_ignitions_by_step),
            "ignition_step_grid": [list(row) for row in self.ignition_step_grid],
            "burned_grid": [[value >= 0 for value in row] for row in self.ignition_step_grid],
            "interpretation_note": (
                "Scenario output from a simplified stochastic model; not an operational forecast "
                "or a basis for emergency decisions."
            ),
        }


def simulate(scenario: Scenario, seed: int = 42) -> SimulationResult:
    """Run a synchronous, seeded 8-neighbour spread simulation."""
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ScenarioError("seed must be an integer")
    grid, weather, config = scenario.grid, scenario.weather, scenario.model
    ignition_steps = [[-1 for _ in range(grid.columns)] for _ in range(grid.rows)]
    active = list(scenario.ignitions)
    for row, column in active:
        ignition_steps[row][column] = 0
    counts = [len(active)]
    rng = random.Random(seed)

    for step in range(1, config.max_steps + 1):
        # For each candidate cell, multiply the independent non-ignition chances
        # contributed by all burning neighbours.
        survival: dict[tuple[int, int], float] = {}
        for source_row, source_column in sorted(active):
            source_elevation = grid.elevation_m[source_row][source_column]
            for row_delta, column_delta in _NEIGHBOURS:
                target_row = source_row + row_delta
                target_column = source_column + column_delta
                if not (0 <= target_row < grid.rows and 0 <= target_column < grid.columns):
                    continue
                if ignition_steps[target_row][target_column] >= 0:
                    continue
                target_fuel = grid.fuel_load[target_row][target_column]
                if target_fuel <= 0:
                    continue

                distance_cells = math.sqrt(row_delta**2 + column_delta**2)
                # Bearing is clockwise from north; grid rows increase southward.
                bearing = (math.degrees(math.atan2(column_delta, -row_delta)) + 360.0) % 360.0
                alignment = math.cos(math.radians(bearing - weather.wind_direction_deg))
                gradient = (
                    grid.elevation_m[target_row][target_column] - source_elevation
                ) / (config.cell_size_m * distance_cells)
                probability = spread_probability(
                    base_probability=config.base_spread_probability,
                    fuel_load=target_fuel,
                    moisture=grid.moisture[target_row][target_column],
                    wind_speed_kmh=weather.wind_speed_kmh,
                    wind_alignment=alignment,
                    uphill_gradient=gradient,
                    uphill_sensitivity=config.uphill_sensitivity,
                    distance_factor=1.0 / distance_cells,
                )
                key = (target_row, target_column)
                survival[key] = survival.get(key, 1.0) * (1.0 - probability)

        next_active: list[tuple[int, int]] = []
        for (row, column), no_ignition_probability in sorted(survival.items()):
            combined_probability = 1.0 - no_ignition_probability
            if rng.random() < combined_probability:
                ignition_steps[row][column] = step
                next_active.append((row, column))
        counts.append(len(next_active))
        if not next_active:
            break
        active = next_active

    return SimulationResult(
        seed=seed,
        rows=grid.rows,
        columns=grid.columns,
        cell_size_m=config.cell_size_m,
        ignition_step_grid=tuple(tuple(row) for row in ignition_steps),
        new_ignitions_by_step=tuple(counts),
    )



def simulate_ensemble(scenario: Scenario, runs: int = 25, seed: int = 42) -> dict[str, Any]:
    """Run reproducible scenarios and estimate per-cell ignition frequencies.

    Each run uses the consecutive seed ``seed + run_index``. The returned
    probability grid is the fraction of runs in which each cell ignited; it is
    an empirical scenario frequency, not a calibrated real-world probability.
    """
    if isinstance(runs, bool) or not isinstance(runs, int) or not 1 <= runs <= MAX_ENSEMBLE_RUNS:
        raise ScenarioError(f"runs must be an integer between 1 and {MAX_ENSEMBLE_RUNS}")
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ScenarioError("seed must be an integer")

    results = [simulate(scenario, seed=seed + index) for index in range(runs)]
    burned_cells = [result.burned_cells for result in results]
    burned_fractions = [result.burned_fraction for result in results]
    burned_areas = [result.burned_cells * result.cell_size_m**2 for result in results]
    spread_steps = [result.spread_steps for result in results]

    def distribution(values: list[float | int]) -> dict[str, float | int]:
        return {
            "mean": fmean(values),
            "median": median(values),
            "minimum": min(values),
            "maximum": max(values),
            "population_stddev": pstdev(values),
        }

    ignition_counts = [[0 for _ in range(scenario.grid.columns)] for _ in range(scenario.grid.rows)]
    for result in results:
        for row_index, row in enumerate(result.ignition_step_grid):
            for column_index, ignition_step in enumerate(row):
                if ignition_step >= 0:
                    ignition_counts[row_index][column_index] += 1

    return {
        "model": MODEL_NAME,
        "runs": runs,
        "seed_start": seed,
        "seed_end": seed + runs - 1,
        "grid": {
            "rows": scenario.grid.rows,
            "columns": scenario.grid.columns,
            "cell_size_m": scenario.model.cell_size_m,
        },
        "summary": {
            "burned_cells": distribution(burned_cells),
            "burned_fraction": distribution(burned_fractions),
            "estimated_burned_area_m2": distribution(burned_areas),
            "spread_steps": distribution(spread_steps),
        },
        "burn_probability_grid": [
            [count / runs for count in row] for row in ignition_counts
        ],
        "interpretation_note": (
            "Cell values are empirical ignition frequencies across the supplied seeded scenarios. "
            "They are not calibrated real-world probabilities or operational forecasts."
        ),
    }
