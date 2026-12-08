from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import Mock, patch

from reliability_lab.lab import MonitorConfig, ReliabilityMonitor


class TransitionClockTests(unittest.TestCase):
    def test_deciding_failure_and_recovery_use_post_probe_time(self):
        clock = Mock(return_value=0.0)
        outcomes = iter(((False, 0.22), (True, 0.31)))

        def probe(_url, _timeout):
            outcome, finished_at = next(outcomes)
            clock.return_value = finished_at
            return outcome

        config = MonitorConfig(failures_to_degrade=1, successes_to_recover=1)
        monitor = ReliabilityMonitor("synthetic", config, probe)
        with patch("reliability_lab.lab.time.monotonic", clock):
            degraded = monitor.sample_once()
            healthy = monitor.sample_once()

        self.assertEqual((degraded.current, degraded.timestamp), ("DEGRADED", 0.22))
        self.assertEqual((healthy.current, healthy.timestamp), ("HEALTHY", 0.31))
        self.assertEqual(clock.call_count, 2)

    def test_threshold_still_controls_when_a_transition_exists(self):
        probe = Mock(side_effect=[False, False])
        monitor = ReliabilityMonitor("synthetic", probe=probe)
        with patch("reliability_lab.lab.time.monotonic", side_effect=[0.25, 0.40]):
            self.assertIsNone(monitor.sample_once())
            self.assertEqual(monitor.transitions, [])
            degraded = monitor.sample_once()

        self.assertEqual((degraded.current, degraded.timestamp), ("DEGRADED", 0.40))
        self.assertEqual(probe.call_count, 2)

    def test_explicit_zero_timestamp_bypasses_wall_clock(self):
        config = MonitorConfig(successes_to_recover=1)
        monitor = ReliabilityMonitor("synthetic", config, lambda _url, _timeout: True)
        with patch("reliability_lab.lab.time.monotonic") as clock:
            healthy = monitor.sample_once(now=0.0)
            clock.assert_not_called()

        self.assertEqual((healthy.current, healthy.timestamp), ("HEALTHY", 0.0))

    def test_saved_result_matches_runnable_demo(self):
        root = Path(__file__).resolve().parents[1]
        fixture = root / "docs/results/probe-completion-timing.json"
        actual = subprocess.check_output(
            [sys.executable, "scripts/compare_transition_timestamps.py"], cwd=root, timeout=10
        )
        self.assertEqual(actual, fixture.read_bytes())
