import json
from pathlib import Path
import subprocess
import sys
import unittest

from reliability_lab.deadline_admission import run_demo
from reliability_lab.queue_admission import simulate


class DeadlineAdmissionTests(unittest.TestCase):
    def test_demo_reports_on_time_and_total_completions(self):
        demo = run_demo()
        self.assertEqual(demo["completion_budget_ms"], 20)
        self.assertEqual(demo["paired_benchmark"], "not_run")
        for name, counts, finishes in (
            ("capacity_only", (5, 3, 2, 1), [10, 20, 30, None, 40, 50]),
            ("deadline_gate", (4, 4, 0, 2), [10, 20, None, None, 30, 40]),
        ):
            with self.subTest(policy=name):
                report = demo[name]
                self.assertEqual(report["waiting_capacity"], 2)
                self.assertEqual(
                    tuple(report[k] for k in ("completed", "on_time", "late", "rejected")),
                    counts,
                )
                self.assertEqual([r["finish_ms"] for r in report["timeline"]], finishes)

    def test_finishing_at_budget_limit_is_allowed(self):
        result = simulate(((4, 3), (4, 3), (4, 1)), completion_budget_ms=6)
        self.assertEqual([r["finish_ms"] for r in result["timeline"]], [7, 10, None])
        self.assertEqual(result["completed"], 2)
        self.assertEqual(result["peak_in_system"], 2)

    def test_capacity_and_budget_both_bound_admission_across_idle_gaps(self):
        result = simulate(
            ((0, 3), (0, 3), (9, 4), (9, 2)),
            waiting_capacity=0,
            completion_budget_ms=3,
        )
        self.assertEqual([r["finish_ms"] for r in result["timeline"]], [3, None, None, 11])
        self.assertEqual([r["start_ms"] for r in result["timeline"]], [0, None, None, 9])
        self.assertEqual(result["peak_in_system"], 1)

    def test_zero_budget_rejects_even_the_first_job(self):
        result = simulate(((0, 1), (2, 1)), completion_budget_ms=0)
        self.assertEqual(result["rejected"], 2)
        self.assertEqual(result["peak_in_system"], 0)
        self.assertIsNone(result["max_start_wait_ms"])

    def test_invalid_budget_is_rejected(self):
        for budget in (-1, False, 1.5, "2"):
            with self.subTest(budget=budget), self.assertRaises(ValueError):
                simulate((), completion_budget_ms=budget)

    def test_none_budget_preserves_existing_schedule(self):
        arrivals = ((0, 2), (0, 3), (6, 1))
        self.assertEqual(
            simulate(arrivals, waiting_capacity=1, completion_budget_ms=None),
            simulate(arrivals, waiting_capacity=1),
        )

    def test_demo_cli_matches_model(self):
        root = Path(__file__).resolve().parents[1]
        result = subprocess.check_output(
            [sys.executable, "-m", "reliability_lab.deadline_admission"],
            cwd=root, timeout=10,
        )
        self.assertEqual(json.loads(result), run_demo())
        self.assertEqual(result, (root / "docs/results/deadline-admission.json").read_bytes())
