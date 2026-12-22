import unittest

from wasp import Scenario, ScenarioError, simulate, spread_probability


def small_scenario(**overrides):
    data = {
        "grid": {
            "fuel_load": [[1, 1, 1], [1, 1, 1], [1, 1, 1]],
            "moisture": [[0, 0, 0], [0, 0, 0], [0, 0, 0]],
            "elevation_m": [[0, 0, 0], [0, 0, 0], [0, 0, 0]],
        },
        "ignitions": [[1, 1]],
        "weather": {"wind_speed_kmh": 0, "wind_direction_deg": 0},
        "model": {"base_spread_probability": 1, "max_steps": 5, "cell_size_m": 30},
    }
    data.update(overrides)
    return data


class ScenarioValidationTests(unittest.TestCase):
    def test_valid_scenario_parses(self):
        scenario = Scenario.from_dict(small_scenario())
        self.assertEqual((scenario.grid.rows, scenario.grid.columns), (3, 3))

    def test_non_rectangular_grid_is_rejected(self):
        data = small_scenario()
        data["grid"]["fuel_load"] = [[1, 1], [1]]
        with self.assertRaisesRegex(ScenarioError, "rectangular"):
            Scenario.from_dict(data)

    def test_mismatched_grid_dimensions_are_rejected(self):
        data = small_scenario()
        data["grid"]["moisture"] = [[0, 0], [0, 0]]
        with self.assertRaisesRegex(ScenarioError, "identical dimensions"):
            Scenario.from_dict(data)

    def test_out_of_range_fuel_is_rejected(self):
        data = small_scenario()
        data["grid"]["fuel_load"][0][0] = 1.1
        with self.assertRaisesRegex(ScenarioError, "between 0 and 1"):
            Scenario.from_dict(data)

    def test_nan_is_rejected(self):
        data = small_scenario()
        data["grid"]["moisture"][0][0] = float("nan")
        with self.assertRaisesRegex(ScenarioError, "finite"):
            Scenario.from_dict(data)

    def test_boolean_is_not_accepted_as_a_number(self):
        data = small_scenario()
        data["weather"]["wind_speed_kmh"] = True
        with self.assertRaisesRegex(ScenarioError, "must be a number"):
            Scenario.from_dict(data)

    def test_ignition_outside_grid_is_rejected(self):
        data = small_scenario()
        data["ignitions"] = [[3, 0]]
        with self.assertRaisesRegex(ScenarioError, "outside the grid"):
            Scenario.from_dict(data)

    def test_duplicate_ignitions_are_rejected(self):
        data = small_scenario()
        data["ignitions"] = [[1, 1], [1, 1]]
        with self.assertRaisesRegex(ScenarioError, "duplicates"):
            Scenario.from_dict(data)

    def test_zero_fuel_ignition_is_rejected(self):
        data = small_scenario()
        data["grid"]["fuel_load"][1][1] = 0
        with self.assertRaisesRegex(ScenarioError, "zero fuel"):
            Scenario.from_dict(data)

    def test_max_steps_must_be_bounded_integer(self):
        data = small_scenario()
        data["model"]["max_steps"] = 1.5
        with self.assertRaisesRegex(ScenarioError, "integer"):
            Scenario.from_dict(data)

    def test_wind_speed_limit_is_enforced(self):
        data = small_scenario()
        data["weather"]["wind_speed_kmh"] = 101
        with self.assertRaisesRegex(ScenarioError, "between 0 and 100"):
            Scenario.from_dict(data)


class SimulationTests(unittest.TestCase):
    def test_full_probability_spreads_to_all_reachable_cells(self):
        scenario = Scenario.from_dict(small_scenario())
        result = simulate(scenario, seed=7)
        self.assertEqual(result.burned_cells, 9)
        self.assertEqual(result.ignition_step_grid[1][1], 0)

    def test_zero_fuel_cells_block_spread(self):
        data = small_scenario()
        data["grid"]["fuel_load"][0] = [0, 0, 0]
        result = simulate(Scenario.from_dict(data), seed=2)
        self.assertEqual(result.burned_cells, 6)
        self.assertEqual(result.ignition_step_grid[0], (-1, -1, -1))

    def test_seed_makes_results_reproducible(self):
        data = small_scenario()
        data["model"]["base_spread_probability"] = 0.35
        scenario = Scenario.from_dict(data)
        self.assertEqual(simulate(scenario, 123), simulate(scenario, 123))

    def test_different_seeds_can_change_stochastic_result(self):
        data = small_scenario()
        data["model"]["base_spread_probability"] = 0.25
        scenario = Scenario.from_dict(data)
        results = {tuple(tuple(row) for row in simulate(scenario, seed).ignition_step_grid) for seed in range(10)}
        self.assertGreater(len(results), 1)

    def test_one_step_limit_is_respected(self):
        data = small_scenario()
        data["model"]["max_steps"] = 1
        result = simulate(Scenario.from_dict(data), seed=0)
        self.assertTrue(all(value <= 1 for row in result.ignition_step_grid for value in row))
        self.assertEqual(result.spread_steps, 1)

    def test_seed_must_be_an_integer_not_boolean(self):
        scenario = Scenario.from_dict(small_scenario())
        with self.assertRaisesRegex(ScenarioError, "seed must be an integer"):
            simulate(scenario, True)

    def test_summary_area_uses_cell_size(self):
        data = small_scenario()
        data["model"]["cell_size_m"] = 10
        result = simulate(Scenario.from_dict(data), seed=1)
        self.assertEqual(result.to_dict()["summary"]["estimated_burned_area_m2"], 900)

    def test_spread_probability_is_bounded_and_zero_fuel_is_blocked_by_model(self):
        probability = spread_probability(
            base_probability=1, fuel_load=1, moisture=0, wind_speed_kmh=100,
            wind_alignment=1, uphill_gradient=100, uphill_sensitivity=2,
            distance_factor=1,
        )
        self.assertLessEqual(probability, 1)
        self.assertGreaterEqual(probability, 0)

    def test_wind_alignment_changes_spread_probability(self):
        common = {
            "base_probability":0.35, "fuel_load": 0.8, "moisture": 0.2,
            "wind_speed_kmh":30, "uphill_gradient": 0, "uphill_sensitivity": 1,
            "distance_factor":1,
        }
        downwind = spread_probability(**common, wind_alignment=1)
        upwind = spread_probability(**common, wind_alignment=-1)
        self.assertGreater(downwind, upwind)

    def test_wet_fuel_reduces_spread_probability(self):
        common = {
            "base_probability":0.35, "fuel_load": 0.8, "wind_speed_kmh": 0,
            "wind_alignment":0, "uphill_gradient": 0, "uphill_sensitivity": 1,
            "distance_factor":1,
        }
        dry = spread_probability(**common, moisture=0)
        wet = spread_probability(**common, moisture=1)
        self.assertGreater(dry, wet)

    def test_uphill_gradient_increases_spread_probability(self):
        common = {
            "base_probability":0.35, "fuel_load": 0.8, "moisture": 0.2,
            "wind_speed_kmh":0, "wind_alignment": 0, "uphill_sensitivity": 1,
            "distance_factor":1,
        }
        uphill = spread_probability(**common, uphill_gradient=0.2)
        level = spread_probability(**common, uphill_gradient=0)
        self.assertGreater(uphill, level)

    def test_zero_fuel_has_zero_spread_probability(self):
        probability = spread_probability(
            base_probability=0.35, fuel_load=0, moisture=0,
            wind_speed_kmh=100, wind_alignment=1, uphill_gradient=1,
            uphill_sensitivity=2, distance_factor=1,
        )
        self.assertEqual(probability, 0.0)


if __name__ == "__main__":
    unittest.main()
