import json
import unittest
from copy import deepcopy
from pathlib import Path

from backend.expert_system.contracts import ScenarioIn
from backend.models import Process, StepOverride
from backend.optimization.comparison import compare_scenarios
from backend.optimization.effect_estimator import estimate_effect
from backend.optimization.optimizer import optimize_scenario


ROOT = Path(__file__).resolve().parents[3]


def load_json(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def candidate(step_id, processing, waiting):
    return {
        "step_id": step_id,
        "technology": "rules_api",
        "rationale": "The input can be validated by fixed rules.",
        "processing_min": processing,
        "processing_assumption": "Automatic validation removes copying.",
        "waiting_min": waiting,
        "waiting_assumption": "A dedicated queue is tested in this scenario.",
    }


class OptimizationTests(unittest.TestCase):
    def setUp(self):
        self.as_is = load_json("data/processes/P001.json")
        self.scenario = load_json("docs/scenario_P001_to_be.json")

    def test_selects_best_candidate_per_step_and_keeps_process_order(self):
        options = [
            candidate("s3", 5, 6),
            candidate("s1", 5, 0),
            candidate("s1", 4, 8),
            candidate("s1", 4, 7),
            candidate("s1", 3, 18),
            candidate("s1", 9, 0),
        ]
        original_options = deepcopy(options)
        original_process = deepcopy(self.as_is)
        result = optimize_scenario(self.as_is, iter(options), scenario_id="selected")

        self.assertEqual(result["step_overrides"], [options[3], options[0]])
        self.assertEqual(compare_scenarios(self.as_is, result)["delta"]["active_saved_per_case_min"], 11)
        self.assertEqual(self.as_is, original_process)
        self.assertEqual(options, original_options)
        result["step_overrides"][0]["processing_min"] = 0
        self.assertEqual(options, original_options)

    def test_optimizer_accepts_shared_process_and_override_models(self):
        process = Process.model_validate(self.as_is)
        candidates = [
            StepOverride.model_validate(item) for item in self.scenario["step_overrides"]
        ]
        scenario = ScenarioIn.model_validate(
            optimize_scenario(process, iter(candidates), scenario_id="typed")
        )
        result = compare_scenarios(process, scenario)
        self.assertEqual(result["to_be"]["cycle_minutes"], 248)
        self.assertAlmostEqual(result["delta"]["gross_labor_saving_rub_per_month"], 520_000)
        self.assertEqual(process.steps[0].processing_min, 8)

    def test_first_candidate_wins_exact_tie(self):
        first = candidate("s1", 5, 8)
        second = {**first, "technology": "rpa", "rationale": "Use the existing desktop form."}
        result = optimize_scenario(self.as_is, [first, second], scenario_id="tie")
        self.assertEqual(result["step_overrides"], [first])

    def test_public_example_can_be_optimized_from_explicit_candidates(self):
        options = list(reversed(self.scenario["step_overrides"]))
        scenario = optimize_scenario(self.as_is, options, scenario_id="public_example")
        result = compare_scenarios(self.as_is, scenario)
        self.assertEqual([item["step_id"] for item in scenario["step_overrides"]], ["s1", "s2", "s3", "s5", "s6"])
        self.assertEqual(result["to_be"]["active_minutes"], 42)
        self.assertEqual(result["to_be"]["waiting_minutes"], 206)
        self.assertAlmostEqual(result["delta"]["gross_labor_saving_rub_per_month"], 520_000)

    def test_optimized_process_can_keep_original_settings(self):
        process = load_json("data/processes/P003.json")
        original = process["steps"][0]
        options = [
            candidate("s1", original["processing_min"], original["waiting_min"]),
            candidate("s1", 0.3, 1),
        ]
        scenario = optimize_scenario(process, options, scenario_id="unchanged")
        self.assertEqual(scenario["step_overrides"], [])
        self.assertIn("Исходные параметры сохранены", scenario["note"])
        result = compare_scenarios(process, scenario)
        self.assertEqual(result["as_is"], result["to_be"])
        self.assertEqual(result["delta"]["gross_labor_saving_rub_per_month"], 0)

    def test_candidate_cannot_bypass_human_policy_or_waiting_assumption(self):
        no_human_control = candidate("s2", 4, 4)
        manual_automation = candidate("s5", 4, 4)
        missing_waiting_assumption = candidate("s1", 4, 4)
        del missing_waiting_assumption["waiting_assumption"]
        cases = [
            (no_human_control, "human_control"),
            (manual_automation, "manual_only"),
            (missing_waiting_assumption, "waiting_assumption"),
        ]
        for option, message in cases:
            with self.subTest(message=message):
                with self.assertRaisesRegex(ValueError, message):
                    optimize_scenario(self.as_is, [option], scenario_id="invalid")

    def test_report_connects_each_step_to_its_assumptions(self):
        self.scenario["comparison_context"] = {"monthly_volume": 2000, "hourly_cost_rub": 1500}
        report = estimate_effect(self.as_is, self.scenario)
        self.assertEqual([step["step_id"] for step in report["steps"]], [f"s{i}" for i in range(1, 7)])
        document_review = report["steps"][1]
        self.assertEqual(document_review["human_control"], self.scenario["step_overrides"][1]["human_control"])
        self.assertEqual(document_review["delta"]["active_saved_per_case_min"], 10)
        approval = report["steps"][4]
        self.assertEqual(approval["delta"]["waiting_saved_per_case_min"], 10)
        self.assertEqual(approval["delta"]["gross_labor_saving_rub_per_month"], 0)
        self.assertEqual(approval["waiting_assumption"], self.scenario["step_overrides"][4]["waiting_assumption"])
        total_step_saving = sum(step["delta"]["gross_labor_saving_rub_per_month"] for step in report["steps"])
        self.assertAlmostEqual(total_step_saving, report["delta"]["gross_labor_saving_rub_per_month"])
        self.assertAlmostEqual(total_step_saving, 1_300_000)

    def test_report_explains_unchanged_steps(self):
        scenario = optimize_scenario(self.as_is, [], scenario_id="no_candidates")
        report = estimate_effect(self.as_is, scenario)
        self.assertEqual(len(report["steps"]), len(self.as_is["steps"]))
        self.assertEqual(report["steps"][0]["technology"], "none")
        self.assertEqual(report["steps"][4]["technology"], "manual")
        self.assertEqual(report["steps"][4]["as_is"], report["steps"][4]["to_be"])
        self.assertTrue(report["steps"][4]["rationale"])


if __name__ == "__main__":
    unittest.main()
