from pathlib import Path
import subprocess
import sys
import unittest

from reliability_lab.lab import MonitorConfig
from reliability_lab.policy_experiment import Observation, replay_policy
from reliability_lab.timeline import render_timeline


ROOT = Path(__file__).resolve().parents[1]


def observed(samples, threshold=2):
    report = replay_policy(
        [Observation(*sample) for sample in samples],
        MonitorConfig(failures_to_degrade=threshold, successes_to_recover=threshold),
    )
    return render_timeline(report)


class TimelineTests(unittest.TestCase):
    def test_irregular_times_keep_reported_delays(self):
        actual = observed([(7, False, True), (90, False, True),
                           (110, True, False), (350, True, False)])
        self.assertEqual(actual.splitlines()[2:6], [
            "7 | model | outage 1 starts",
            "90 | monitor | HEALTHY -> DEGRADED",
            "110 | model | outage 1 availability label returns",
            "350 | monitor | DEGRADED -> HEALTHY",
        ])
        self.assertIn("detection detected (83 ms) | recovery recovered (240 ms)", actual)

    def test_model_boundary_precedes_monitor_and_preserves_zero_delay(self):
        actual = observed([(10, False, True), (20, True, False)], threshold=1)
        self.assertEqual(actual.splitlines()[2:6], [
            "10 | model | outage 1 starts",
            "10 | monitor | HEALTHY -> DEGRADED",
            "20 | model | outage 1 availability label returns",
            "20 | monitor | DEGRADED -> HEALTHY",
        ])
        self.assertIn("detection detected (0 ms) | recovery recovered (0 ms)", actual)

    def test_late_transition_stays_visible_without_outage_attribution(self):
        actual = observed([(0, False, True), (50, False, False),
                           (100, True, False), (150, True, False)])
        self.assertIn("50 | model | outage 1 availability label returns\n"
                      "50 | monitor | HEALTHY -> DEGRADED", actual)
        self.assertIn("150 | monitor | DEGRADED -> HEALTHY", actual)
        self.assertIn("detection not_detected | recovery not_needed", actual)

    def test_missing_restoration_and_empty_timeline(self):
        ongoing = observed([(0, False, True), (50, False, True)])
        self.assertIn("detection detected (50 ms) | recovery restoration_not_observed", ongoing)
        self.assertNotIn("availability label returns", ongoing)
        empty = observed([(15, True, False)])
        self.assertIn("No timed events.\n\nOutage attribution\nNo labelled outages.", empty)

    def test_worked_cli_is_reproducible(self):
        actual = subprocess.run(
            [sys.executable, "-m", "reliability_lab.timeline", "--case", "sustained_outage",
             "--threshold", "2"],
            cwd=ROOT, check=True, capture_output=True, timeout=10,
        )
        self.assertEqual(actual.stdout, (ROOT / "docs/results/failure-timeline.txt").read_bytes())
        self.assertEqual(actual.stderr, b"")

    def test_bad_cli_threshold(self):
        actual = subprocess.run(
            [sys.executable, "-m", "reliability_lab.timeline", "--threshold", "0"],
            cwd=ROOT, capture_output=True, timeout=10,
        )
        self.assertEqual(actual.returncode, 2)
        self.assertIn(b"invalid choice", actual.stderr)
