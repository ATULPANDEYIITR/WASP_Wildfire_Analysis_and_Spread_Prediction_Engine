"""Command-line interface for WASP."""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from collections.abc import Sequence
from pathlib import Path

from .analysis import SENSITIVITY_PARAMETERS, analyze_sensitivity
from .model import Scenario, ScenarioError, simulate, simulate_ensemble

MAX_SCENARIO_BYTES = 32 * 1024 * 1024


def _reject_duplicate_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
    """Reject duplicate keys instead of silently accepting the last value."""
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ScenarioError(f"duplicate JSON object key: {key}")
        result[key] = value
    return result


def _load_scenario(path: Path) -> Scenario:
    try:
        if path.stat().st_size > MAX_SCENARIO_BYTES:
            raise ScenarioError(f"scenario file exceeds the {MAX_SCENARIO_BYTES // (1024 * 1024)} MiB size limit")
        with path.open("r", encoding="utf-8") as stream:
            raw = json.load(stream, object_pairs_hook=_reject_duplicate_keys)
    except FileNotFoundError as exc:
        raise ScenarioError(f"input file not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ScenarioError(f"invalid JSON in {path} at line {exc.lineno}, column {exc.colno}: {exc.msg}") from exc
    except UnicodeDecodeError as exc:
        raise ScenarioError(f"scenario file is not valid UTF-8: {path}") from exc
    except RecursionError as exc:
        raise ScenarioError(f"scenario JSON nesting is too deep: {path}") from exc
    except OSError as exc:
        raise ScenarioError(f"could not read {path}: {exc}") from exc
    return Scenario.from_dict(raw)


def _write_json_atomic(path: Path, payload: dict) -> None:
    parent = path.parent
    parent.mkdir(parents=True, exist_ok=True)
    temporary_name: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="", dir=parent,
            prefix=f".{path.name}.", suffix=".tmp", delete=False,
        ) as stream:
            temporary_name = stream.name
            json.dump(payload, stream, indent=2, ensure_ascii=False, allow_nan=False)
            stream.write("\n")
        os.replace(temporary_name, path)
    except OSError:
        if temporary_name:
            try:
                os.unlink(temporary_name)
            except OSError:
                pass
        raise


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="wasp",
        description="Run a seeded, grid-based wildfire spread scenario (research/demo use only).",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    validate = commands.add_parser("validate", help="validate a scenario JSON file")
    validate.add_argument("input", type=Path, help="path to scenario JSON")
    run = commands.add_parser("run", help="simulate wildfire spread")
    run.add_argument("input", type=Path, help="path to scenario JSON")
    run.add_argument("--seed", type=int, default=42, help="integer random seed (default: 42)")
    run.add_argument("--output", type=Path, help="write result JSON to this path; stdout when omitted")
    ensemble = commands.add_parser("ensemble", help="run repeated scenarios and estimate cell ignition frequencies")
    ensemble.add_argument("input", type=Path, help="path to scenario JSON")
    ensemble.add_argument("--runs", type=int, default=25, help="number of seeded runs (1..100; default: 25)")
    ensemble.add_argument("--seed", type=int, default=42, help="first random seed (default: 42)")
    ensemble.add_argument("--output", type=Path, help="write result JSON to this path; stdout when omitted")
    return parser


def run_cli(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        scenario = _load_scenario(args.input)
        if args.command == "validate":
            response = {
                "valid": True,
                "rows": scenario.grid.rows,
                "columns": scenario.grid.columns,
                "ignition_points": len(scenario.ignitions),
            }
        elif args.command == "run":
            response = simulate(scenario, seed=args.seed).to_dict()
        else:
            response = simulate_ensemble(scenario, runs=args.runs, seed=args.seed)
        if args.command in {"run", "ensemble"} and args.output is not None:
            try:
                _write_json_atomic(args.output, response)
            except OSError as exc:
                raise ScenarioError(f"could not write {args.output}: {exc}") from exc
            print(f"Wrote simulation output to {args.output}")
        else:
            print(json.dumps(response, indent=2, ensure_ascii=False, allow_nan=False))
        return 0
    except ScenarioError as exc:
        print(f"wasp: error: {exc}", file=sys.stderr)
        return 2


def main() -> None:
    raise SystemExit(run_cli())


if __name__ == "__main__":
    main()
