# WASP implementation plan

## Definition of done

- [x] Preserve the original repository state before implementation.
- [x] Define a reproducible wildfire spread scenario format.
- [x] Implement a validated grid-based spread simulation with fuel, moisture, wind, elevation, and seeded stochastic transitions.
- [x] Provide command-line validation and simulation commands with machine-readable JSON output.
- [x] Provide an optional C++17 spread-probability reference kernel and a CTest self-test.
- [x] Add unit and CLI regression tests covering normal operation, invalid input, edge cases, reproducibility, and ensemble output.
- [x] Add repeated-run ensemble analysis and a per-cell empirical ignition-frequency grid.
- [x] Harden direct probability inputs, duplicate JSON keys, UTF-8 handling, file size, raster size, and oversized numeric values.
- [x] Add continuous integration for Python 3.10 through 3.13 and the C++17 build.
- [x] Document installation, usage, scenario fields, ensemble analysis, model assumptions, limitations, architecture, and troubleshooting.
- [x] Add a bounded one-factor-at-a-time sensitivity API and CLI with same-seed baselines, metric deltas, parameter-range validation, and regression tests.
- [x] Add a changelog, environment template, generated-file exclusions, security policy, and Dependabot configuration.
- [x] Build and install the Python 1.1.0 wheel in an isolated target and run the installed package smoke test.
- [x] Verify the 1.1.0 improvement through hosted GitHub Actions on Python 3.10, 3.11, 3.12, 3.13, and C++17 (run #15 passed).
- [ ] Create `backup-before-agent` and `v1.2.0` Git tags and a GitHub release when the connected GitHub interface exposes tag/release creation.

## Milestones

1. **Baseline and backup**: inspect repository, history, permissions, and branch rules; preserve the initial commit.
2. **Core simulator**: implement schema validation, spread probability factors, seeded simulation, and output metrics.
3. **Developer interface**: implement CLI, scenario example, Python packaging, and C++ reference kernel.
4. **Quality and automation**: add regression tests, CMake/CTest, CI, security guidance, and dependency-update configuration.
5. **Documentation and release**: complete project documentation and verify from a clean hosted checkout; publish tags/release when write support is available.
6. **Scenario uncertainty and input hardening**: add repeat-run ensemble statistics, empirical cell-frequency grids, parser safeguards, and bounded input sizes.
7. **Parameter sensitivity**: compare supported weather and model parameter values against a same-seed baseline, with bounded inputs, reproducible metrics, and CLI/API access.

## Decisions

- Python is the primary interface because it supports scenario ingestion, validation, simulation, ensemble analysis, and JSON output without third-party runtime dependencies.
- The C++17 target is a small reference implementation of the per-neighbour probability kernel, not a second full simulator. It preserves and tests the repository's existing CMake/C++ direction.
- The model uses an 8-neighbour raster, a one-step burning front, synchronous updates, and independent neighbour ignition attempts combined as `1 - product(1 - p)`.
- Randomness is controlled by an explicit integer seed. The single-run default seed is 42. Ensemble run `i` uses `seed + i`.
- Ensemble cell values are empirical ignition frequencies across the selected seed set, not calibrated real-world probabilities.
- Scenario JSON files are limited to 32 MiB and each raster layer is limited to 250,000 cells to bound processing and memory use.
- `spread_steps` means the latest step at which a new cell ignited; empty final rounds do not inflate the count.
- One-factor sensitivity runs change only the named parameter and reuse one random seed; they do not estimate parameter interactions or statistical confidence intervals.
- The simulator is a transparent educational scenario model. It is not validated for incident operations or life-safety decisions.
- No third-party runtime dependencies, credentials, paid infrastructure, visibility changes, or license changes are introduced.
