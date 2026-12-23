from pathlib import Path
import subprocess
import sys
import unittest

from reliability_lab.queue_admission import run_demo, simulate


class QueueAdmissionTests(unittest.TestCase):
    def test_burst_reports_wait_among_admitted_and_counts_rejections(self):
        demo = run_demo()
        unlimited = demo["unlimited_fifo"]
        capped = demo["two_seat_fifo"]
        self.assertEqual(
            (unlimited["completed"], unlimited["rejected"],
             unlimited["max_start_wait_ms"], unlimited["peak_in_system"]),
            (8, 0, 70, 8),
        )
        self.assertEqual(
            (capped["completed"], capped["rejected"],
             capped["max_start_wait_ms"], capped["peak_in_system"]),
            (3, 5, 20, 3),
        )
        self.assertEqual([row["request"] for row in capped["timeline"]], list(range(1, 9)))
        self.assertEqual(
            [row["wait_ms"] for row in capped["timeline"]],
            [0, 10, 20, None, None, None, None, None],
        )

    def test_zero_waiting_places_reopens_at_exact_completion(self):
        result = simulate(((0, 10), (9, 10), (10, 10)), waiting_capacity=0)
        self.assertEqual(result["completed"], 2)
        self.assertEqual(result["rejected"], 1)
        self.assertEqual(
            [(row["start_ms"], row["finish_ms"]) for row in result["timeline"]],
            [(0, 10), (None, None), (10, 20)],
        )

    def test_variable_service_preserves_fifo_and_purges_completed_work(self):
        arrivals = ((0, 2), (0, 2), (0, 3), (1, 10), (7, 1), (7, 2))
        result = simulate(arrivals, waiting_capacity=2)
        self.assertEqual(
            [(row["start_ms"], row["finish_ms"]) for row in result["timeline"]],
            [(0, 2), (2, 4), (4, 7), (None, None), (7, 8), (8, 10)],
        )
        self.assertEqual(result["peak_in_system"], 3)

    def test_empty_schedule_has_no_observed_wait(self):
        self.assertEqual(
            simulate((), waiting_capacity=0),
            {"waiting_capacity": 0, "completed": 0, "rejected": 0,
             "max_start_wait_ms": None, "peak_in_system": 0, "timeline": []},
        )

    def test_rejects_invalid_capacity_or_arrivals(self):
        for capacity in (-1, False, 1.5, "2"):
            with self.subTest(capacity=capacity), self.assertRaises(ValueError):
                simulate((), waiting_capacity=capacity)
        invalid = (
            [], ([],), ((1,),), ((1, 2, 3),),
            ((-1, 1),), ((False, 1),), ((0.0, 1),),
            ((0, 0),), ((0, -2),), ((0, True),), ((0, 1.5),),
            ((2, 1), (1, 1)),
        )
        for arrivals in invalid:
            with self.subTest(arrivals=arrivals), self.assertRaises(ValueError):
                simulate(arrivals)

    def test_saved_demo_matches_cli_bytes(self):
        root = Path(__file__).resolve().parents[1]
        result = subprocess.check_output(
            [sys.executable, "-m", "reliability_lab.queue_admission"],
            cwd=root, timeout=10,
        )
        self.assertEqual(result, (root / "docs/results/queue-admission.json").read_bytes())
