# WASP progress

## Current development milestone: parameter sensitivity (2026-12-30)

- Created the dedicated branch `feature/parameter-sensitivity-analysis` from the verified `main` head `53e1b7dd3dee0cc4d4868642200ce4ca3efa7c3f`; the default branch has not been changed.
- Added `wasp/analysis.py` with one-factor-at-a-time sensitivity evaluation for six explicitly supported weather/model parameters.
- Added same-seed baseline comparisons and deltas for burned cells, burned fraction, estimated burned area, and spread steps.
- Added a public `analyze_sensitivity` Python API and a `wasp sensitivity` CLI command with a 25-value limit, range checks, duplicate rejection, and fixed-seed execution.
- Added `tests/test_analysis.py` and CLI regression cases for reproducibility, boundaries, unsupported parameters, integer-only inputs, output structure, and file writing.
- Bumped Python and CMake package metadata to 1.2.0 and updated README, PLAN, and CHANGELOG.
- The feature branch contains 17 implementation commits ahead of `main`, with 12 changed files; this progress update is the next documentation commit.
- Hosted GitHub Actions run #20 passed on implementation/CI commit `de085b3bf4e770c0b277d0b9a1eeb5c71cee6648`: Python 3.10, 3.11, 3.12, 3.13, and C++17 all succeeded.
- All five Python/C++ jobs passed. Python checks included Ruff, compilation, 55 unit/CLI tests, scenario validation, single-run simulation, ensemble execution, and the new sensitivity CLI smoke test; C++ build and CTest passed.
- The first pull-request run identified Ruff PYI041 on one numeric annotation. The annotation was corrected in commit `3658fd861e4e065c1ec22a225fee0d3e79d50201`; the corrected implementation and subsequent CI smoke test passed.
- Verification was performed on GitHub-hosted runners from a clean checkout. No local test execution is claimed for this session.

## Completed

- Verified repository metadata and authenticated GitHub identity; administrator, pull, and push permissions are available on default branch `main`.
- Recorded the original baseline commit `59008d5ed3d79492d4802709d9667ce3f01dbc32`.
- Created and verified `backup-before-agent` at the original baseline commit. It remains unchanged.
- Inspected the original tracked files, commit history, branch protection, rulesets, issues, pull requests, releases, and Actions history.
- Confirmed the starting Python and C++ programs were initialization-only stubs, with no tests or CI.
- Implemented the Python wildfire grid simulator, JSON CLI, sample scenario, Python packaging, C++17 probability reference kernel, unit/CLI tests, CMake/CTest, and GitHub Actions CI.
- Added repeat-run ensemble analysis with consecutive reproducible seeds, distribution summaries, and a per-cell empirical ignition-frequency raster.
- Corrected `spread_steps` to report the last actual cell ignition step rather than counting an empty final round.
- Added direct probability-factor validation, duplicate JSON-key rejection, invalid UTF-8 handling, a 32 MiB scenario-file limit, a 250,000-cell raster limit, and clean handling of oversized integers.
- Added a security policy and weekly Dependabot configuration for pip and GitHub Actions.
- Updated README, PLAN, CHANGELOG, package metadata, and CMake version to 1.1.0.
- Built the `wasp_wildfire_engine-1.1.0` wheel and installed it into an isolated target; verified the installed version and public ensemble API.
- Ran a 100-seed ensemble smoke test and verified the resulting probability grid contains values in [0, 1].
- Credential-pattern scan over the repository source returned no matches.

## Baseline

- Original tracked files: 5.
- Existing automated tests: none.
- Existing CI workflows/runs: none.
- Existing issues, pull requests, and releases: none.
- Existing simulation behavior: both entry points only printed initialization messages.

## Current local verification

- Python compilation passed.
- 42 Python unit and CLI tests passed.
- Example scenario validation and single-run simulation passed.
- 25-run and 100-run ensemble simulations generated valid JSON and valid per-cell empirical frequencies.
- Python 1.1.0 wheel built and installed successfully in an isolated target.
- C++17 configured and built with warnings treated as errors; CTest passed.
- Credential-pattern scan returned no matches.
- Local `git clone` could not resolve GitHub due unavailable DNS; a fresh GitHub Actions checkout passed through hosted CI run #15.

## Hosted verification history

- Previous stable revision `68e6ddf17f0081f015519248bbbd8b181a0b2210` passed GitHub Actions run #8 (Python 3.10, 3.11, 3.12, 3.13, and C++17).
- The 1.1.0 implementation passed GitHub Actions run #15 (ID `51087156656`) on commit `340da4ff78cbfc99340aadf65093cd9aa76fc277`.
- All five jobs passed: Python 3.10, 3.11, 3.12, 3.13, and C++17.
- Python jobs installed the package and Ruff, passed lint and compilation, ran all 42 tests, validated and simulated the example, and ran the example ensemble.
- CI includes lint, compilation, all Python tests, example validation, single-run simulation, ensemble simulation, C++ build, and CTest.

## Pending

- Verify the hosted CI run for the current 1.1.0 commit and fix any genuine failures.
- Create the `backup-before-agent` tag, `v1.1.0` tag, and GitHub release when a tag/release write operation is available through the connected GitHub interface.

## Limitations

- The connected GitHub toolset provides branch and file writes but no Git tag or release creation operation. The original state is preserved by the verified `backup-before-agent` branch, but no tag or release is claimed. The Releases API currently returns an empty list.
- A local fresh `git clone` attempt could not resolve `github.com` because the execution container has no external DNS/network access. GitHub Actions performs a fresh hosted checkout and is the clean-checkout verification path.
- Deployment is not applicable to this dependency-free command-line simulator. No web service or hosting configuration exists, so there is no live URL.
- WASP remains an educational scenario model, not a calibrated wildfire forecast or operational emergency decision system.
