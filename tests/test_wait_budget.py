from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import Mock, call, patch

from reliability_lab.lab import MonitorConfig, ReliabilityMonitor


class WaitBudgetTests(unittest.TestCase):
    def setUp(self):
        self.now = 0.0
        self.sleep = Mock(side_effect=self.advance)
        monotonic_patch = patch("reliability_lab.lab.time.monotonic", lambda: self.now)
        sleep_patch = patch("reliability_lab.lab.time.sleep", self.sleep)
        monotonic_patch.start()
        sleep_patch.start()
        self.addCleanup(monotonic_patch.stop)
        self.addCleanup(sleep_patch.stop)

    def advance(self, duration):
        self.now += duration

    def test_probe_timeout_is_clipped_and_exact_deadline_succeeds(self):
        def probe(_url, timeout):
            self.assertEqual(timeout, 0.125)
            self.advance(0.125)
            return True

        monitor = ReliabilityMonitor(
            "synthetic", MonitorConfig(successes_to_recover=1), probe
        )
        transition = monitor.wait_for("HEALTHY", timeout_seconds=0.125)
        self.assertEqual((transition.current, transition.timestamp), ("HEALTHY", 0.125))
        self.sleep.assert_not_called()

    def test_default_sample_uses_configured_probe_timeout(self):
        probe = Mock(return_value=True)
        config = MonitorConfig(timeout_ms=40, successes_to_recover=1)
        monitor = ReliabilityMonitor("synthetic", config, probe)
        transition = monitor.sample_once(now=0.0)
        self.assertEqual((transition.current, transition.timestamp), ("HEALTHY", 0.0))
        probe.assert_called_once_with("synthetic", 0.04)

    def test_late_completion_times_out_and_preserves_monitor_transition(self):
        def late_probe(_url, timeout):
            self.assertEqual(timeout, 0.125)
            self.advance(0.1875)
            return True

        monitor = ReliabilityMonitor(
            "synthetic", MonitorConfig(successes_to_recover=1), late_probe
        )
        with self.assertRaises(TimeoutError):
            monitor.wait_for("HEALTHY", timeout_seconds=0.125)
        self.assertEqual(monitor.state, "HEALTHY")
        self.assertEqual(len(monitor.transitions), 1)
        self.assertEqual(monitor.transitions[0].timestamp, 0.1875)
        self.sleep.assert_not_called()

    def test_sleep_is_clipped_and_no_new_probe_starts_at_deadline(self):
        def fail_after_62_ms(_url, _timeout):
            self.advance(0.0625)
            return False

        probe = Mock(side_effect=fail_after_62_ms)
        monitor = ReliabilityMonitor("synthetic", MonitorConfig(poll_interval_ms=200), probe)
        with self.assertRaises(TimeoutError):
            monitor.wait_for("HEALTHY", timeout_seconds=0.125)
        probe.assert_called_once_with("synthetic", 0.125)
        self.sleep.assert_called_once_with(0.0625)
        self.assertEqual(self.now, 0.125)

    def test_later_probe_receives_fresh_remaining_budget(self):
        def probe_after_62_ms(_url, _timeout):
            self.advance(0.0625)
            return True

        probe = Mock(side_effect=probe_after_62_ms)
        monitor = ReliabilityMonitor("synthetic", MonitorConfig(poll_interval_ms=125), probe)
        transition = monitor.wait_for("HEALTHY", timeout_seconds=0.375)
        self.assertEqual(transition.timestamp, 0.25)
        self.assertEqual(probe.call_args_list, [call("synthetic", 0.25), call("synthetic", 0.1875)])
        self.sleep.assert_called_once_with(0.125)

    def test_zero_wait_skips_probe_and_sleep(self):
        probe = Mock(return_value=True)
        monitor = ReliabilityMonitor("synthetic", probe=probe)
        with self.assertRaises(TimeoutError):
            monitor.wait_for("HEALTHY", timeout_seconds=0)
        probe.assert_not_called()
        self.sleep.assert_not_called()


class WaitBudgetDemoTests(unittest.TestCase):
    def test_saved_result_matches_runnable_demo(self):
        root = Path(__file__).resolve().parents[1]
        fixture = root / "docs/results/probe-wait-budget.json"
        actual = subprocess.check_output(
            [sys.executable, "scripts/replay_wait_budget.py"], cwd=root, timeout=10
        )
        self.assertEqual(actual, fixture.read_bytes())
