# WASP: Wildfire Analysis and Spread Prediction Engine

WASP is a reproducible, grid-based wildfire spread **scenario simulator**. It models the stochastic movement of a fire front across raster cells using fuel availability, fuel moisture, wind direction and speed, terrain elevation, and cell geometry. The primary implementation is Python and has no third-party runtime dependencies. An optional C++17 reference kernel is included for the per-neighbour spread-probability calculation.

> **Important limitation:** WASP is an educational and research prototyping tool. Its simplified probability model is not a validated fire-behaviour forecast, operational decision-support system, evacuation tool, or substitute for incident command, local authorities, validated fire models, or authoritative weather and geospatial data. Never use its output to make emergency, safety, land-management, or resource-deployment decisions.

## Features

- Validates rectangular raster inputs and ignition coordinates before simulation.
- Models fuel load, moisture, wind speed/direction, elevation gradient, and orthogonal/diagonal distance.
- Uses synchronous 8-neighbour spread and a one-step burning front.
- Uses explicit random seeds for reproducible stochastic scenarios.
- Offers repeated-run ensemble analysis with per-cell empirical ignition frequencies and burned-area distributions.
- Offers one-factor-at-a-time sensitivity analysis for supported weather and model parameters, with same-seed baseline comparisons and metric deltas.
- Validates direct model inputs, rejects duplicate JSON keys, and bounds scenario file size and raster dimensions.
- Produces burned-cell counts, burned fraction, estimated area, last ignition step, and per-cell ignition steps.
- Offers `validate`, `run`, `ensemble`, and `sensitivity` commands with JSON output.
- Includes a small C++17 reference probability kernel and CTest self-test.

## Requirements

- Python 3.10 or later.
- CMake 3.20 or later and a C++17 compiler only when building the optional C++ kernel.
- No Python runtime packages are required.

## Quick start

Run from the repository root:

```bash
python main.py validate examples/basic_scenario.json
python main.py run examples/basic_scenario.json --seed 42 --output results/run-42.json
python main.py ensemble examples/basic_scenario.json --runs 25 --seed 42 --output results/ensemble-42.json
python main.py sensitivity examples/basic_scenario.json --parameter model.base_spread_probability --values 0.2,0.35,0.5 --seed 42 --output results/sensitivity.json
```

To print the simulation JSON directly to the terminal:

```bash
python main.py run examples/basic_scenario.json --seed 42
```

The same commands can be run as a module:

```bash
python -m wasp.cli validate examples/basic_scenario.json
python -m wasp.cli run examples/basic_scenario.json --seed 42
python -m wasp.cli ensemble examples/basic_scenario.json --runs 25 --seed 42
python -m wasp.cli sensitivity examples/basic_scenario.json --parameter model.base_spread_probability --values 0.2,0.35,0.5 --seed 42
```

Install as a local command-line package (optional):

```bash
python -m pip install .
wasp validate examples/basic_scenario.json
wasp run examples/basic_scenario.json --seed 42 --output results/run.json
wasp ensemble examples/basic_scenario.json --runs 25 --seed 42 --output results/ensemble.json
wasp sensitivity examples/basic_scenario.json --parameter model.base_spread_probability --values 0.2,0.35,0.5 --seed 42 --output results/sensitivity.json
```

## Scenario format

A scenario is a UTF-8 JSON object. The complete working example is `examples/basic_scenario.json`.

```json
{
  "grid": {
    "fuel_load": [[0.8, 0.6], [0.7, 0.9]],
    "moisture": [[0.2, 0.3], [0.25, 0.15]],
    "elevation_m": [[100, 101], [102, 104]]
  },
  "ignitions": [[0, 0]],
  "weather": {
    "wind_speed_kmh": 15,
    "wind_direction_deg": 90
  },
  "model": {
    "base_spread_probability": 0.35,
    "max_steps": 20,
    "cell_size_m": 30,
    "uphill_sensitivity": 1.0
  }
}
```

| Field | Meaning | Validation / default |
|---|---|---|
| `grid.fuel_load` | Relative fuel availability per cell | Required rectangular matrix; each value 0..1; 0 means non-burnable |
| `grid.moisture` | Relative fuel moisture per cell | Required matrix matching fuel dimensions; each value 0..1 |
| `grid.elevation_m` | Elevation in metres per cell | Required finite-number matrix matching the other matrices |
| `ignitions` | Initial `[row, column]` cells | Required non-empty list of unique in-grid integer coordinates on fuel cells |
| `weather.wind_speed_kmh` | Wind speed | 0..100 km/h; default 0 |
| `weather.wind_direction_deg` | Bearing toward which wind blows, clockwise from north | 0..less than 360 degrees; default 0 |
| `model.base_spread_probability` | Baseline per-neighbour chance before modifiers | Greater than 0 and at most 1; default 0.35 |
| `model.max_steps` | Maximum spread rounds | Integer 1..10000; default 50 |
| `model.cell_size_m` | Raster cell width/height | Greater than 0 and at most 10000 metres; default 30 |
| `model.uphill_sensitivity` | Strength of elevation-gradient adjustment | 0..2; default 1 |

All three raster matrices must be non-empty, rectangular, and exactly the same size. A scenario file is limited to 32 MiB and each raster is limited to 250,000 cells to bound input and simulation resource use. Values must be finite numbers; booleans are not accepted as numeric values. Duplicate JSON object keys and ignitions on zero-fuel cells are rejected.

## Model assumptions

1. Each raster cell represents a square area with the configured cell size.
2. A burning cell contributes spread attempts to its eight neighbouring cells for one simulation round, after which it is no longer an active source.
3. Updates are synchronous. Cells ignited in one round begin spreading in the next round.
4. Each neighbour's ignition probability is adjusted by target-cell fuel and moisture, wind alignment, elevation gradient, and travel distance. The probability is capped to the interval [0, 1].
5. When multiple burning neighbours can reach the same cell, independent attempts are combined as `1 - product(1 - p)`.
6. The Python standard-library random generator is initialized from the supplied integer seed. The default seed is 42.
7. A zero-fuel cell cannot ignite. The model does not represent suppression, spotting, crown-fire transitions, fuel types, barriers, changing weather, ember transport, or dynamic fire-atmosphere feedback.

The formula is intentionally transparent and simplified. Its coefficients are not empirically calibrated to a location or vegetation class. Results are conditional on the input grid and assumptions, not a claim about real-world fire spread.

## Ensemble analysis

Use `ensemble` to repeat a scenario with a sequence of deterministic seeds and inspect how sensitive the result is to the stochastic draws:

```bash
python main.py ensemble examples/basic_scenario.json --runs 100 --seed 42 --output results/ensemble.json
```

The command accepts 1 to 100 runs (default 25). Run `i` uses seed `seed + i`, starting at zero. The output contains mean, median, minimum, maximum, and population standard deviation for burned cells, burned fraction, estimated area, and last ignition step. `burn_probability_grid` reports the fraction of runs in which each cell ignited. These are empirical frequencies across the selected scenario runs, not calibrated real-world probabilities. Results depend on the scenario, model assumptions, run count, and seed range.

## Output

The `run` command returns or writes a JSON document containing:

- `summary.burned_cells` and `summary.total_cells`;
- `summary.burned_fraction` and `summary.estimated_burned_area_m2`;
- `summary.spread_steps`, defined as the latest step when any new cell ignited (zero when no cell spreads beyond the initial ignitions);
- `new_ignitions_by_step`, starting with the number of initial ignition cells at step zero;
- `ignition_step_grid`, where `-1` means the cell did not burn and `0` marks an initial ignition;
- `burned_grid`, a boolean raster suitable for downstream visualization.

The area is a geometric estimate (`burned cells × cell size²`) and does not account for geospatial projection distortion or sub-cell fire boundaries. Ensemble outputs provide distributions rather than a single cell-level ignition timeline.

## Parameter sensitivity analysis

Use `sensitivity` to evaluate how changing one supported parameter affects the same scenario while holding all other inputs and the random seed constant:

```bash
python main.py sensitivity examples/basic_scenario.json \
  --parameter model.base_spread_probability \
  --values 0.2,0.35,0.5 --seed 42 \
  --output results/sensitivity.json
```

The command reports the baseline scenario, one result per requested value, and deltas for burned cells, burned fraction, estimated burned area, and spread steps. The fixed seed makes each comparison reproducible; it does not turn the result into a statistical confidence interval.

Supported parameters are:

- `weather.wind_speed_kmh`: 0 to 100 km/h.
- `weather.wind_direction_deg`: 0 to less than 360 degrees.
- `model.base_spread_probability`: greater than 0 and at most 1.
- `model.max_steps`: integer from 1 to 10,000.
- `model.cell_size_m`: greater than 0 and at most 10,000 metres.
- `model.uphill_sensitivity`: 0 to 2.

Supply 1 to 25 unique numeric values. Each requested value adds one simulation in addition to the baseline. The analysis changes only the selected parameter, so it does not test interactions between multiple changing inputs. Results are conditional on the selected scenario, model assumptions, and seed; they are not calibrated real-world fire forecasts or operational guidance.

## C++ reference kernel

The C++ target implements the same per-neighbour probability factors as a small reference component. It is not a separate full raster simulator. Build and test it with:

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --parallel
ctest --test-dir build --output-on-failure
```

## Tests and quality checks

Install development checks, then run linting, compilation, and the test suite:

```bash
python -m pip install -e ".[dev]"
ruff check wasp tests main.py
python -m compileall -q wasp main.py
python -m unittest discover -s tests -v
```

GitHub Actions runs the Python checks on Python 3.10 through 3.13 and builds/tests the C++17 reference kernel on Ubuntu.

## Architecture

```text
main.py / wasp.cli
        |
        v
JSON scenario -> Scenario validation -> Grid / Weather / ModelConfig
                                      |
                          +-----------+-----------+
                          |                       |
                          v                       v
                wasp.model.simulate     wasp.model.simulate_ensemble
                          |                       |
                          v                       v
                SimulationResult       frequency grid + distributions
                          +-----------+-----------+
                                      |
                                      v
                                  JSON output

main.cpp -> include/wasp/spread_probability.hpp (optional C++17 reference)
```

- `wasp/model.py`: scenario schema validation, probability factors, single-run simulation, and repeat-run ensemble statistics.
- `wasp/analysis.py`: bounded one-factor-at-a-time sensitivity analysis with same-seed baseline deltas.
- `wasp/cli.py`: bounded file handling, duplicate-key detection, command parsing, validation, and atomic result writing.
- `tests/`: validation, deterministic simulation, model edge cases, and CLI coverage.
- `examples/`: example scenario inputs.
- `.github/workflows/ci.yml`: automated Python and C++ build/test checks.

## Configuration and environment

WASP does not require API keys, cloud services, a database, or environment variables. `.env.example` is included as a placeholder for future explicitly documented settings. Do not put credentials or private data into scenario files or source control.

## Deployment

WASP is a local command-line application. No web server, hosted service, or deployment target is configured or required. Run it on a machine where scenario inputs are stored and access-controlled appropriately.

## Troubleshooting

- **`input file not found`**: check the path and run the command from the repository root, or provide an absolute path.
- **`invalid JSON`**: validate commas, quotes, brackets, UTF-8 encoding, unique object keys, and numeric values in the scenario file.
- **scenario size or grid safety-limit error**: reduce the input file to 32 MiB or less and keep each raster at or below 250,000 cells.
- **ensemble run-count error**: set `--runs` to an integer between 1 and 100.
- **grid dimension errors**: `fuel_load`, `moisture`, and `elevation_m` must have identical row and column counts.
- **ignition validation errors**: coordinates are zero-based `[row, column]`, unique, within the grid, and must point to a cell with fuel greater than zero.
- **no spread beyond ignition cells**: inspect fuel values, moisture, wind, base probability, and the selected seed. Stochastic outcomes can differ between seeds.
- **CMake cannot find a compiler**: install a C++17-compatible compiler and CMake 3.20 or later; the Python simulator does not need CMake.

## Project status

See [PLAN.md](PLAN.md), [PROGRESS.md](PROGRESS.md), and [CHANGELOG.md](CHANGELOG.md) for milestones, implementation status, and release history.
