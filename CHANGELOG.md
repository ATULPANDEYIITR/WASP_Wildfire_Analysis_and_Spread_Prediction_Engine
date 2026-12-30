# Changelog

## 1.2.0 - 2026-12-30

- Add one-factor-at-a-time sensitivity analysis for supported weather and model parameters.
- Compare each parameter value with a same-seed baseline and report burned-area and spread-metric deltas.
- Add a bounded sensitivity CLI workflow, public Python API, and regression coverage for validation and reproducibility.
- Bump the Python package and CMake project version to 1.2.0.

## 1.1.0 - 2026-12-22

- Add reproducible multi-run ensemble analysis and per-cell empirical ignition-frequency grids.
- Report distribution summaries for burned cells, burned fraction, estimated area, and last ignition step.
- Validate direct spread-probability inputs and correct the spread-step metric to exclude empty rounds.
- Reject duplicate JSON keys, invalid UTF-8, deeply nested input, oversized scenario files, and oversized rasters.
- Add ensemble CLI documentation, CI coverage, and regression tests.
- Bump the Python package and CMake project version to 1.1.0.

## 1.0.0 - 2026-12-22

- Replace initialization-only stubs with a validated, seeded wildfire grid simulation.
- Add JSON scenario validation and simulation CLI commands.
- Add fuel, moisture, wind-direction, terrain-gradient, and cell-distance spread factors.
- Add simulation summaries, ignition-step rasters, and estimated burned area.
- Add an optional C++17 spread-probability reference kernel.
- Add Python unit/CLI tests, CMake/CTest checks, and GitHub Actions CI.
- Add example data, package metadata, setup/usage documentation, and repository hygiene files.
