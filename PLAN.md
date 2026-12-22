# WASP implementation plan

## Definition of done

- [x] Preserve the original repository state before implementation.
- [x] Define a reproducible wildfire spread scenario format.
- [x] Implement a validated grid-based spread simulation with fuel, moisture, wind, elevation, and seeded stochastic transitions.
- [x] Provide command-line validation and simulation commands with machine-readable JSON output.
- [x] Provide an optional C++17 spread-probability reference kernel and a CTest smoke test.
- [x] Add unit and CLI regression tests covering normal operation, invalid input, edge cases, and reproducibility.
- [x] Add continuous integration for supported Python versions and the C++17 build.
- [x] Document installation, usage, scenario fields, model assumptions, limitations, architecture, and troubleshooting.
- [x] Add a changelog, environment template, and generated-file exclusions.
- [x] Verify a fresh checkout using the documented commands and confirm hosted CI completes successfully (GitHub Actions run #7 passed on a clean runner).
- [ ] Create a release tag after hosted CI is green (tag creation is not exposed by the connected GitHub interface).

## Milestones

1. **Baseline and backup**: inspect repository, history, permissions, and branch rules; preserve the initial commit.
2. **Core simulator**: implement schema validation, spread probability factors, seeded simulation, and output metrics.
3. **Developer interface**: implement CLI, scenario example, Python packaging, and C++ reference kernel.
4. **Quality and automation**: add regression tests, CMake/CTest, and GitHub Actions CI.
5. **Documentation and release**: complete project documentation, verify from a clean checkout, then tag a verified release.

## Decisions

- Python is the primary interface because it supports scenario ingestion, validation, simulation, and JSON output without runtime dependencies.
- The C++17 target is a small reference implementation of the per-neighbour probability kernel, not a second full simulator. It exists to preserve and test the repository's existing CMake/C++ direction.
- The model uses an 8-neighbour raster, one-step burning front, synchronous updates, and independent neighbour ignition attempts combined as `1 - product(1 - p)`.
- Randomness is controlled by an explicit integer seed. Default seed is 42.
- The simulator is a transparent educational scenario model. It is not validated for incident operations or life-safety decisions.
- No third-party runtime dependencies, credentials, external services, or paid infrastructure are introduced.
