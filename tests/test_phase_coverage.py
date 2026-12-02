import unittest
from unittest.mock import patch

from reliability_lab.phase_coverage import run_demo, sweep_phases


class PhaseCoverageTests(unittest.TestCase):
    def test_worked_result_exposes_single_alignment_bias(self):
        slow, fast = run_demo()["cases"]
        self.assertEqual(slow["phase_zero_detection_ms"], 50)
        self.assertEqual(slow["detected_phase_count"], 20)
        self.assertEqual(slow["undetected_phase_count"], 30)
        self.assertEqual(slow["phase_detection_ms"], list(range(50, 70)) + [None] * 30)
        self.assertEqual((slow["earliest_detection_ms"], slow["latest_detection_ms"]), (50, 69))
        self.assertEqual(fast["phase_zero_detection_ms"], 25)
        self.assertEqual(fast["detected_phase_count"], 25)
        self.assertEqual(fast["undetected_phase_count"], 0)
        self.assertEqual(fast["phase_detection_ms"], list(range(25, 50)))
        self.assertEqual((fast["earliest_detection_ms"], fast["latest_detection_ms"]), (25, 49))

    def test_sample_at_restoration_cannot_complete_failure_streak(self):
        result = sweep_phases(interval_ms=4, outage_ms=6, failures_to_degrade=2)
        self.assertEqual(result["phase_detection_ms"], [4, 5, None, None])

    def test_detected_at_zero_counts_as_a_detection(self):
        result = sweep_phases(interval_ms=4, outage_ms=1, failures_to_degrade=1)
        self.assertEqual(result["phase_detection_ms"], [0, None, None, None])
        self.assertEqual(result["detected_phase_count"], 1)
        self.assertEqual((result["earliest_detection_ms"], result["latest_detection_ms"]), (0, 0))

    def test_empty_window_and_unreachable_threshold(self):
        for outage_ms in (0, 4):
            with self.subTest(outage_ms=outage_ms):
                result = sweep_phases(interval_ms=4, outage_ms=outage_ms, failures_to_degrade=2)
                self.assertEqual(result["phase_detection_ms"], [None] * 4)
                self.assertEqual(result["detected_phase_count"], 0)
                self.assertEqual(result["undetected_phase_count"], 4)
                self.assertIsNone(result["phase_zero_detection_ms"])
                self.assertIsNone(result["earliest_detection_ms"])
                self.assertIsNone(result["latest_detection_ms"])

    def test_all_phases_match_small_arithmetic_oracle(self):
        for interval_ms in range(1, 8):
            for outage_ms in range(26):
                for failures_to_degrade in range(1, 6):
                    candidate_delays = range(
                        (failures_to_degrade - 1) * interval_ms,
                        failures_to_degrade * interval_ms,
                    )
                    expected = [delay if delay < outage_ms else None for delay in candidate_delays]
                    with self.subTest(
                        interval_ms=interval_ms, outage_ms=outage_ms,
                        failures_to_degrade=failures_to_degrade,
                    ):
                        result = sweep_phases(
                            interval_ms=interval_ms, outage_ms=outage_ms,
                            failures_to_degrade=failures_to_degrade,
                        )
                        self.assertEqual(result["phase_detection_ms"], expected)

    def test_input_bounds_and_types(self):
        defaults = {"interval_ms": 5, "outage_ms": 10, "failures_to_degrade": 2}
        maxima = {"interval_ms": 1_001, "outage_ms": 10_001, "failures_to_degrade": 101}
        for field, maximum in maxima.items():
            for value in (maximum, -1, True, False, 3.5, "3", None):
                with self.subTest(field=field, value=value), self.assertRaisesRegex(ValueError, field):
                    sweep_phases(**{**defaults, field: value})
        for field in ("interval_ms", "failures_to_degrade"):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, field):
                sweep_phases(**{**defaults, field: 0})
        edge = sweep_phases(interval_ms=1_000, outage_ms=10_000, failures_to_degrade=100)
        self.assertEqual(edge["phase_count"], 1_000)
        self.assertEqual(edge["detected_phase_count"], 0)

    def test_demo_is_repeatable_offline(self):
        with (
            patch("reliability_lab.lab.urlopen", side_effect=AssertionError("network probe called")),
            patch("socket.socket", side_effect=AssertionError("socket opened")),
        ):
            first = run_demo()
            self.assertEqual(first, run_demo())
        self.assertEqual(first["baseline"], "single alignment at phase zero")
        self.assertEqual(first["benchmark"], {"paired_wall_clock": "not_run", "measured_speedup": None})


if __name__ == "__main__":
    unittest.main()
