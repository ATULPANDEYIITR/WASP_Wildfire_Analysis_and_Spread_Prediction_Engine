import unittest

from wasp.analysis import MAX_SENSITIVITY_VALUES, analyze_sensitivity
from wasp.model import Scenario, ScenarioError


def small_scenario():
    return {
        "grid": {
            "fuel_load": [[1.0, 0.8, 0.6], [0.9, 1.0, 0.7], [0.5, 0.8, 0.9]],
            "moisture": [[0.1, 0.2, 0.3], [0.2, 0.1, 0.25], [0.3, 0.2, 0.15]],
            "elevation_m": [[100, 101, 102], [101, 102, 103], [102, 103, 104]],
        },
        "ignitions": [[1, 1]],
        "weather": {"wind_speed_kmh": 12, "wind_direction_deg": 90},
        "model": {
            "base_spread_probability": 0.35,
            "max_steps": 8,
            "cell_size_m": 30,
            "uphill_sensitivity": 1.0,
        },
    }


class SensitivityAnalysisTests(unittest.TestCase):
    def setUp(self):
        self.scenario = Scenario.from_dict(small_scenario())

    def test_baseline_value_has_zero_delta(self):
        result = analyze_sensitivity(
            self.scenario, "model.base_spread_probability", [0.35], seed=17
        )
        observation = result["observations"][0]
        self.assertEqual(result["analysis"], "one_factor_at_a_time_sensitivity")
        self.assertEqual(result["baseline"]["value"], 0.35)
        self.assertEqual(observation["summary"], result["baseline"]["summary"])
        self.assertTrue(all(value == 0 for value in observation["delta_vs_baseline"].values()))

    def test_each_observation_reports_all_core_metrics_and_deltas(self):
        result = analyze_sensitivity(
            self.scenario, "weather.wind_speed_kmh", [0, 20, 40], seed=4
        )
        self.assertEqual([item["value"] for item in result["observations"]], [0, 20, 40])
        for item in result["observations"]:
            self.assertEqual(
                set(item["summary"]),
                {"burned_cells", "burned_fraction", "estimated_burned_area_m2", "spread_steps"},
            )
            self.assertEqual(set(item["delta_vs_baseline"]), set(item["summary"]))

    def test_analysis_is_reproducible(self):
        first = analyze_sensitivity(
            self.scenario, "model.uphill_sensitivity", [0, 0.5, 1.5], seed=99
        )
        second = analyze_sensitivity(
            self.scenario, "model.uphill_sensitivity", [0, 0.5, 1.5], seed=99
        )
        self.assertEqual(first, second)

    def test_original_scenario_is_not_mutated(self):
        original = self.scenario.weather.wind_speed_kmh
        analyze_sensitivity(self.scenario, "weather.wind_speed_kmh", [0, 30], seed=1)
        self.assertEqual(self.scenario.weather.wind_speed_kmh, original)

    def test_supports_integer_only_max_steps(self):
        result = analyze_sensitivity(self.scenario, "model.max_steps", [1, 4, 8], seed=2)
        self.assertEqual([item["value"] for item in result["observations"]], [1, 4, 8])

    def test_rejects_unknown_parameter(self):
        with self.assertRaisesRegex(ScenarioError, "unsupported sensitivity parameter"):
            analyze_sensitivity(self.scenario, "grid.fuel_load", [0.5])

    def test_rejects_non_sequence_and_empty_values(self):
        for values in ("1,2", [], ()):
            with self.subTest(values=values), self.assertRaises(ScenarioError):
                analyze_sensitivity(self.scenario, "model.max_steps", values)

    def test_rejects_more_than_the_value_limit(self):
        with self.assertRaisesRegex(ScenarioError, "between 1 and"):
            analyze_sensitivity(
                self.scenario,
                "model.max_steps",
                list(range(1, MAX_SENSITIVITY_VALUES + 2)),
            )

    def test_rejects_boolean_non_finite_duplicate_and_out_of_range_values(self):
        invalid_sets = (
            [True],
            [float("nan")],
            [10, 10.0],
            [-1],
            [101],
        )
        for values in invalid_sets:
            with self.subTest(values=values), self.assertRaises(ScenarioError):
                analyze_sensitivity(self.scenario, "weather.wind_speed_kmh", values)

    def test_rejects_non_integer_max_steps(self):
        with self.assertRaisesRegex(ScenarioError, "must be an integer"):
            analyze_sensitivity(self.scenario, "model.max_steps", [1.5])

    def test_rejects_invalid_seed(self):
        with self.assertRaisesRegex(ScenarioError, "seed must be an integer"):
            analyze_sensitivity(self.scenario, "model.max_steps", [3], seed=True)


if __name__ == "__main__":
    unittest.main()
