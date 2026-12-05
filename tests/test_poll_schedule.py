import unittest
from itertools import product

from reliability_lab.poll_schedule import compare_schedules, run_demo


class PollScheduleTests(unittest.TestCase):
    def test_demo_models_overrun_and_reuses_original_grid(self):
        result = run_demo()
        self.assertEqual(result["fixed_delay_start_ms"], [0, 60, 120, 280, 340, 400])
        self.assertEqual(result["anchored_start_ms"], [0, 50, 100, 250, 300, 350])
        self.assertEqual(result["anchored_skipped_ticks"], 2)
        self.assertEqual(result["benchmark"], "not_run")

    def test_completion_tick_is_eligible_and_zero_duration_still_advances(self):
        result = compare_schedules(period_ms=5, durations_ms=(0, 5, 10, 1))
        self.assertEqual(result["fixed_delay_start_ms"], [0, 5, 15, 30])
        self.assertEqual(result["anchored_start_ms"], [0, 5, 10, 20])
        self.assertEqual(result["anchored_skipped_ticks"], 1)

    def test_empty_trace_and_no_skips_after_final_probe(self):
        for durations, starts in (([], []), ([60_000], [0])):
            result = compare_schedules(period_ms=1, durations_ms=durations)
            self.assertEqual(result["fixed_delay_start_ms"], starts)
            self.assertEqual(result["anchored_start_ms"], starts)
            self.assertEqual(result["anchored_skipped_ticks"], 0)

    def test_matches_small_tick_by_tick_oracle(self):
        for period in range(1, 5):
            for durations in product(range(2 * period + 2), repeat=3):
                fixed = [0]
                anchored = [0]
                skipped = 0
                for duration in durations[:-1]:
                    fixed.append(fixed[-1] + duration + period)
                    completion = anchored[-1] + duration
                    tick = anchored[-1] + period
                    while tick < completion:
                        skipped += 1
                        tick += period
                    anchored.append(tick)
                result = compare_schedules(period_ms=period, durations_ms=durations)
                self.assertEqual(result["fixed_delay_start_ms"], fixed)
                self.assertEqual(result["anchored_start_ms"], anchored)
                self.assertEqual(result["anchored_skipped_ticks"], skipped)

    def test_accepts_maximum_trace_and_accumulates_large_skip_count(self):
        result = compare_schedules(period_ms=1, durations_ms=[60_000] * 1_024)
        self.assertEqual(len(result["anchored_start_ms"]), 1_024)
        self.assertEqual(result["anchored_start_ms"][-1], 60_000 * 1_023)
        self.assertEqual(result["anchored_skipped_ticks"], 59_999 * 1_023)
        self.assertEqual(result["fixed_delay_start_ms"][-1], 60_001 * 1_023)

    def test_invalid_period_or_duration_is_rejected(self):
        for invalid in (False, True, 0, -1, 60_001, 2.0, "2", None):
            with self.subTest(period=invalid), self.assertRaisesRegex(ValueError, "period_ms"):
                compare_schedules(period_ms=invalid, durations_ms=[0])
        for invalid in (None, "1", range(1), [0] * 1_025, [True], [-1], [60_001], [2.0], ["2"]):
            with self.subTest(durations=invalid), self.assertRaisesRegex(ValueError, "durations_ms"):
                compare_schedules(period_ms=1, durations_ms=invalid)
        with self.assertRaisesRegex(ValueError, "durations_ms"):
            compare_schedules(period_ms=1, durations_ms=[1, True])

    def test_report_snapshots_the_input(self):
        durations = [5, 6]
        result = compare_schedules(period_ms=60_000, durations_ms=durations)
        durations[0] = 0
        self.assertEqual(result["durations_ms"], [5, 6])


if __name__ == "__main__":
    unittest.main()
