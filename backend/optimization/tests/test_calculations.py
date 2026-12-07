import json
import unittest
from copy import deepcopy
from pathlib import Path

from backend.expert_system.contracts import ScenarioIn
from backend.models import ComparisonResult, EffectResult, Process
from backend.optimization.calculator import calculate_metrics
from backend.optimization.comparison import compare_scenarios
from backend.optimization.effect_estimator import estimate_effect
from backend.optimization.scenario_manager import apply_scenario


ROOT = Path(__file__).resolve().parents[3]


def load_json(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def single_override(**fields):
    return {
        "scenario_id": "test",
        "process_id": "P001",
        "name": "Test scenario",
        "step_overrides": [
            {"step_id": "s1", "technology": "none", "rationale": "Test case", **fields}
        ],
    }


class CalculationTests(unittest.TestCase):
    def setUp(self):
        self.as_is = load_json("data/processes/P001.json")
        self.scenario = load_json("docs/scenario_P001_to_be.json")
        self.expected = load_json("data/tests/expected_public_metrics.json")

    def assert_metrics(self, actual, expected):
        self.assertEqual(actual.keys(), expected.keys())
        for field in expected:
            with self.subTest(field=field):
                self.assertAlmostEqual(actual[field], expected[field], delta=0.01)

    def test_public_as_is_metrics(self):
        for process_id in ("P001", "P002", "P003"):
            with self.subTest(process_id=process_id):
                process = load_json(f"data/processes/{process_id}.json")
                self.assert_metrics(calculate_metrics(process), self.expected[f"{process_id}_as_is"])

    def test_public_to_be_metrics_and_unchanged_graph(self):
        original_process = deepcopy(self.as_is)
        original_scenario = deepcopy(self.scenario)
        comparison = compare_scenarios(self.as_is, self.scenario)
        self.assert_metrics(comparison["as_is"], self.expected["P001_as_is"])
        self.assert_metrics(comparison["to_be"], self.expected["P001_to_be"])
        self.assert_metrics(comparison["delta"], self.expected["P001_delta"])

        to_be = apply_scenario(self.as_is, self.scenario)
        for before, after in zip(self.as_is["steps"], to_be["steps"], strict=True):
            for field in before.keys() - {"processing_min", "waiting_min"}:
                self.assertEqual(before[field], after[field])
        to_be["steps"][0]["next_steps"].clear()
        self.assertEqual(self.as_is, original_process)
        self.assertEqual(self.scenario, original_scenario)

    def test_volume_and_rate_override_apply_to_both_states(self):
        baseline = compare_scenarios(self.as_is, self.scenario)
        cases = [
            ({"monthly_volume": 2000}, 2, 2),
            ({"hourly_cost_rub": 1500}, 1, 1.25),
            ({"hourly_cost_rub": 0}, 1, 0),
        ]
        for context, hours_factor, rub_factor in cases:
            with self.subTest(context=context):
                result = compare_scenarios(self.as_is, {**self.scenario, "comparison_context": context})
                for state in ("as_is", "to_be"):
                    for field in ("active_minutes", "waiting_minutes", "cycle_minutes"):
                        self.assertEqual(result[state][field], baseline[state][field])
                    self.assertAlmostEqual(
                        result[state]["monthly_labor_hours"],
                        baseline[state]["monthly_labor_hours"] * hours_factor,
                    )
                    self.assertAlmostEqual(
                        result[state]["monthly_labor_cost_rub"],
                        baseline[state]["monthly_labor_cost_rub"] * rub_factor,
                    )
                self.assertAlmostEqual(
                    result["delta"]["gross_labor_saving_rub_per_month"],
                    baseline["delta"]["gross_labor_saving_rub_per_month"] * rub_factor,
                )
        self.assertEqual(compare_scenarios(self.as_is, self.scenario), baseline)
        self.assertEqual(self.as_is["monthly_volume"], 1000)
        self.assertEqual(self.as_is["hourly_cost_rub"], 1200)

    def test_shared_models_keep_the_json_comparison_contract(self):
        process = Process.model_validate(self.as_is)
        scenario = ScenarioIn.model_validate({
            **single_override(
                step_id="s2",
                technology="ocr_llm_human_review",
                processing_factor=0.5,
                processing_assumption="Pre-fill document fields",
                waiting_min=0,
                waiting_assumption="Reserve a review slot",
                human_control="Specialist confirms extracted fields",
            ),
            "comparison_context": {"hourly_cost_rub": 0},
        })
        result = estimate_effect(process, scenario)
        self.assertEqual(
            result,
            estimate_effect(self.as_is, scenario.model_dump(mode="json", exclude_none=True)),
        )
        self.assertEqual(calculate_metrics(process), calculate_metrics(self.as_is))
        report = EffectResult.model_validate(result)
        self.assertEqual(report.comparison_context.monthly_volume, process.monthly_volume)
        self.assertEqual(report.comparison_context.hourly_cost_rub, 0)
        self.assertEqual(report.steps[1].to_be.active_minutes, 9)
        self.assertEqual(report.steps[1].to_be.waiting_minutes, 0)
        self.assertEqual(process.steps[1].processing_min, 18)
        comparison = ComparisonResult.model_validate(compare_scenarios(process, scenario))
        self.assertEqual(comparison.delta.gross_labor_saving_rub_per_month, 0)

    def test_comparison_rejects_an_invalid_as_is_graph(self):
        self.as_is["steps"][0]["next_steps"] = ["missing"]
        process = Process.model_validate(self.as_is)
        with self.assertRaisesRegex(ValueError, "unknown step_id"):
            compare_scenarios(process, ScenarioIn.model_validate(self.scenario))

    def test_error_rate_does_not_increase_labor(self):
        baseline = calculate_metrics(self.as_is)
        self.as_is["steps"][0]["error_rate"] = 1
        self.as_is["steps"][1].pop("error_rate")
        self.assertEqual(calculate_metrics(self.as_is), baseline)

    def test_factors_are_applied_to_original_times_and_independently(self):
        scenario = single_override(
            step_id="s2",
            processing_factor=0.5,
            processing_assumption="Pre-fill document fields",
        )
        for _ in range(2):
            to_be = apply_scenario(self.as_is, scenario)
            self.assertEqual(to_be["steps"][1]["processing_min"], 9)
            self.assertEqual(to_be["steps"][1]["waiting_min"], 40)
        scenario["step_overrides"][0].update(
            waiting_factor=0, waiting_assumption="Reserve a review slot"
        )
        updated = apply_scenario(self.as_is, scenario)
        self.assertEqual(updated["steps"][1]["processing_min"], 9)
        self.assertEqual(updated["steps"][1]["waiting_min"], 0)

        reset = apply_scenario(self.as_is, {**scenario, "step_overrides": []})
        self.assertEqual(reset, self.as_is)
        self.assertEqual(reset["steps"][1]["processing_min"], 18)
        self.assertEqual(reset["steps"][1]["waiting_min"], 40)

    def test_zero_baseline_and_negative_savings(self):
        self.as_is["steps"] = [{**self.as_is["steps"][0], "next_steps": [], "processing_min": 0, "waiting_min": 0}]
        scenario = single_override(processing_min=2, processing_assumption="Additional check")
        result = compare_scenarios(self.as_is, scenario)["delta"]
        self.assertIsNone(result["active_reduction_percent"])
        self.assertIsNone(result["cycle_reduction_percent"])
        self.assertEqual(result["active_saved_per_case_min"], -2)
        self.assertEqual(result["cycle_saved_per_case_min"], -2)
        self.assertAlmostEqual(result["gross_labor_saving_rub_per_month"], -40_000)

    def test_worsening_can_have_negative_percentages(self):
        scenario = single_override(processing_min=16, processing_assumption="Additional check")
        result = compare_scenarios(self.as_is, scenario)["delta"]
        self.assertAlmostEqual(result["active_reduction_percent"], -8 / 68 * 100)
        self.assertAlmostEqual(result["cycle_reduction_percent"], -8 / 313 * 100)

    def test_invalid_times_and_competing_edits(self):
        cases = [
            (single_override(processing_min=2, processing_factor=0.5,
                             processing_assumption="New data entry"), "processing_min, processing_factor"),
            (single_override(waiting_min=2, waiting_factor=0.5,
                             waiting_assumption="New queue"), "waiting_min, waiting_factor"),
            (single_override(processing_min=-1, processing_assumption="Impossible"), "processing_min"),
            (single_override(waiting_min=2), "waiting_assumption"),
            (single_override(waiting_min=2, waiting_assumption=" "), "waiting_assumption"),
            (single_override(processing_factor=float("inf"),
                             processing_assumption="Impossible"), "finite"),
        ]
        for scenario, message in cases:
            with self.subTest(message=message):
                with self.assertRaisesRegex(ValueError, message):
                    apply_scenario(self.as_is, scenario)

    def test_process_reference_and_unique_known_steps(self):
        unknown = single_override(step_id="missing")
        duplicate = single_override()
        duplicate["step_overrides"] *= 2
        wrong_process = {**single_override(), "process_id": "P999"}
        for scenario, message in [(unknown, "Unknown step_id"), (duplicate, "Duplicate step_id"),
                                  (wrong_process, "process_id")]:
            with self.subTest(message=message):
                with self.assertRaisesRegex(ValueError, message):
                    compare_scenarios(self.as_is, scenario)

    def test_scenario_rejects_graph_changes(self):
        with self.assertRaisesRegex(ValueError, "next_steps"):
            apply_scenario(self.as_is, single_override(next_steps=[]))

    def test_manual_step_can_only_change_waiting_under_organizational_assumption(self):
        automated = single_override(step_id="s5", technology="rules_api")
        with self.assertRaisesRegex(ValueError, "manual_only"):
            apply_scenario(self.as_is, automated)
        reduced_work = single_override(step_id="s5", processing_min=5, processing_assumption="Fewer checks")
        with self.assertRaisesRegex(ValueError, "manual_only"):
            apply_scenario(self.as_is, reduced_work)

        scenario = single_override(
            step_id="s5", technology="manual", waiting_min=100,
            waiting_assumption="Reserve approval slots",
        )
        step = apply_scenario(self.as_is, scenario)["steps"][4]
        self.assertEqual(step["processing_min"], 10)
        self.assertEqual(step["waiting_min"], 100)

    def test_human_review_requires_named_control(self):
        scenario = single_override(step_id="s2", technology="ocr_llm_human_review")
        with self.assertRaisesRegex(ValueError, "human_control"):
            apply_scenario(self.as_is, scenario)
        scenario["step_overrides"][0]["human_control"] = "Specialist confirms extracted fields"
        self.assertEqual(apply_scenario(self.as_is, scenario), self.as_is)


if __name__ == "__main__":
    unittest.main()
