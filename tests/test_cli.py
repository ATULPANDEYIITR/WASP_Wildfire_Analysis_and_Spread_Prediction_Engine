import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from wasp.cli import MAX_SCENARIO_BYTES, run_cli

EXAMPLE = Path(__file__).parents[1] / "examples" / "basic_scenario.json"


class CliTests(unittest.TestCase):
    def test_validate_command(self):
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            code = run_cli(["validate", str(EXAMPLE)])
        self.assertEqual(code, 0)
        self.assertTrue(json.loads(stdout.getvalue())["valid"])

    def test_run_command_emits_parseable_json(self):
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            code = run_cli(["run", str(EXAMPLE), "--seed", "17"])
        self.assertEqual(code, 0)
        result = json.loads(stdout.getvalue())
        self.assertEqual(result["seed"], 17)
        self.assertIn("burned_grid", result)

    def test_output_file_is_written(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "nested" / "result.json"
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                code = run_cli(["run", str(EXAMPLE), "--output", str(output)])
            self.assertEqual(code, 0)
            self.assertTrue(output.exists())
            self.assertIn("summary", json.loads(output.read_text(encoding="utf-8")))

    def test_missing_input_returns_error(self):
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            code = run_cli(["validate", "does-not-exist.json"])
        self.assertEqual(code, 2)
        self.assertIn("input file not found", stderr.getvalue())

    def test_invalid_json_returns_error(self):
        with tempfile.TemporaryDirectory() as directory:
            invalid = Path(directory) / "invalid.json"
            invalid.write_text("{not-json", encoding="utf-8")
            stderr = io.StringIO()
            with contextlib.redirect_stderr(stderr):
                code = run_cli(["validate", str(invalid)])
        self.assertEqual(code, 2)
        self.assertIn("invalid JSON", stderr.getvalue())


    def test_duplicate_json_keys_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            invalid = Path(directory) / "duplicate.json"
            invalid.write_text('{"grid": {}, "grid": {}}', encoding="utf-8")
            stderr = io.StringIO()
            with contextlib.redirect_stderr(stderr):
                code = run_cli(["validate", str(invalid)])
        self.assertEqual(code, 2)
        self.assertIn("duplicate JSON object key", stderr.getvalue())

    def test_non_utf8_scenario_file_returns_error(self):
        with tempfile.TemporaryDirectory() as directory:
            invalid = Path(directory) / "non-utf8.json"
            invalid.write_bytes(b"\xff\xfe\x00")
            stderr = io.StringIO()
            with contextlib.redirect_stderr(stderr):
                code = run_cli(["validate", str(invalid)])
        self.assertEqual(code, 2)
        self.assertIn("not valid UTF-8", stderr.getvalue())

    def test_oversized_scenario_file_is_rejected_before_parsing(self):
        with tempfile.TemporaryDirectory() as directory:
            oversized = Path(directory) / "oversized.json"
            with oversized.open("wb") as stream:
                stream.truncate(MAX_SCENARIO_BYTES + 1)
            stderr = io.StringIO()
            with contextlib.redirect_stderr(stderr):
                code = run_cli(["validate", str(oversized)])
        self.assertEqual(code, 2)
        self.assertIn("32 MiB size limit", stderr.getvalue())

    def test_deeply_nested_non_object_json_returns_validation_error(self):
        with tempfile.TemporaryDirectory() as directory:
            nested = Path(directory) / "nested.json"
            nested.write_text("[" * 1200 + "]" * 1200, encoding="utf-8")
            stderr = io.StringIO()
            with contextlib.redirect_stderr(stderr):
                code = run_cli(["validate", str(nested)])
        self.assertEqual(code, 2)
        self.assertTrue(
            any(
                message in stderr.getvalue()
                for message in (
                    "scenario JSON nesting is too deep",
                    "scenario root must be a JSON object",
                )
            )
        )

    def test_ensemble_command_emits_reproducible_summary(self):
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            code = run_cli(["ensemble", str(EXAMPLE), "--runs", "3", "--seed", "12"])
        self.assertEqual(code, 0)
        result = json.loads(stdout.getvalue())
        self.assertEqual(result["runs"], 3)
        self.assertEqual((result["seed_start"], result["seed_end"]), (12, 14))
        self.assertEqual(len(result["burn_probability_grid"]), 5)

    def test_ensemble_output_file_is_written(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "nested" / "ensemble.json"
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                code = run_cli(["ensemble", str(EXAMPLE), "--runs", "2", "--output", str(output)])
            self.assertEqual(code, 0)
            payload = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(payload["runs"], 2)

    def test_ensemble_command_rejects_run_count_above_limit(self):
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            code = run_cli(["ensemble", str(EXAMPLE), "--runs", "101"])
        self.assertEqual(code, 2)
        self.assertIn("runs must be an integer", stderr.getvalue())

    def test_sensitivity_command_emits_comparable_results(self):
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            code = run_cli([
                "sensitivity", str(EXAMPLE),
                "--parameter", "model.base_spread_probability",
                "--values", "0.2,0.35,0.5",
                "--seed", "17",
            ])
        self.assertEqual(code, 0)
        result = json.loads(stdout.getvalue())
        self.assertEqual(result["analysis"], "one_factor_at_a_time_sensitivity")
        self.assertEqual(result["seed"], 17)
        self.assertEqual(
            [item["value"] for item in result["observations"]],
            [0.2, 0.35, 0.5],
        )

    def test_sensitivity_output_file_is_written(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "nested" / "sensitivity.json"
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                code = run_cli([
                    "sensitivity", str(EXAMPLE),
                    "--parameter", "weather.wind_speed_kmh",
                    "--values", "0,20",
                    "--output", str(output),
                ])
            self.assertEqual(code, 0)
            self.assertEqual(len(json.loads(output.read_text(encoding="utf-8"))["observations"]), 2)

if __name__ == "__main__":
    unittest.main()
