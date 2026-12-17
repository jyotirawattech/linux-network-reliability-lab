from pathlib import Path
import subprocess
import sys
import unittest

from reliability_lab.delivery_experiment import Fault, Policy, simulate


class MarkerRetentionTests(unittest.TestCase):
    def test_before_at_and_after_expiry(self):
        faults = (Fault.ACK_LOST, Fault.CLEAN)
        baseline = simulate(Policy.ATOMIC_MARKER, faults)
        self.assertEqual(baseline["effects"], 1)
        for retry_at, expected_effects in ((4, 1), (5, 2), (6, 2)):
            with self.subTest(retry_at=retry_at):
                timed = simulate(
                    Policy.ATOMIC_MARKER, faults,
                    arrivals_ms=(0, retry_at), marker_ttl_ms=5,
                )
                self.assertEqual(timed["attempts"], 2)
                self.assertEqual(timed["effects"], expected_effects)
                self.assertEqual(timed["suppressed_effects"], 2 - expected_effects)
                self.assertEqual(timed["duplicate_effects"], expected_effects - 1)
                self.assertTrue(timed["settled"])

    def test_suppression_does_not_refresh_and_repeat_creates_new_marker(self):
        result = simulate(
            Policy.ATOMIC_MARKER,
            (Fault.ACK_LOST, Fault.ACK_LOST, Fault.ACK_LOST, Fault.CLEAN),
            arrivals_ms=(0, 4, 5, 9), marker_ttl_ms=5,
        )
        self.assertEqual((result["attempts"], result["effects"]), (4, 2))
        self.assertEqual([attempt["events"][0] for attempt in result["trace"]], [
            "effect_applied", "effect_suppressed", "effect_applied", "effect_suppressed",
        ])
        self.assertTrue(result["settled"])

    def test_pre_effect_crash_does_not_create_marker(self):
        result = simulate(
            Policy.ATOMIC_MARKER, (Fault.BEFORE_EFFECT, Fault.CLEAN),
            arrivals_ms=(0, 0), marker_ttl_ms=5,
        )
        self.assertEqual(result["trace"][0]["events"], ["crash_before_effect"])
        self.assertEqual(result["effects"], 1)
        self.assertEqual(result["suppressed_effects"], 0)
        self.assertTrue(result["settled"])

    def test_no_supplied_attempts_leaves_message_unsettled(self):
        self.assertEqual(
            simulate(Policy.ATOMIC_MARKER, (), arrivals_ms=(), marker_ttl_ms=5),
            simulate(Policy.ATOMIC_MARKER, ()),
        )

    def test_rejects_bad_retention_inputs(self):
        invalid = (
            {"arrivals_ms": (0, 1)},
            {"marker_ttl_ms": 5},
            {"arrivals_ms": [0, 1], "marker_ttl_ms": 5},
            {"arrivals_ms": (0,), "marker_ttl_ms": 5},
            {"arrivals_ms": (0, -1), "marker_ttl_ms": 5},
            {"arrivals_ms": (2, 1), "marker_ttl_ms": 5},
            {"arrivals_ms": (0, True), "marker_ttl_ms": 5},
            {"arrivals_ms": (0, 1.5), "marker_ttl_ms": 5},
            {"arrivals_ms": (0, 1), "marker_ttl_ms": 0},
            {"arrivals_ms": (0, 1), "marker_ttl_ms": True},
        )
        faults = (Fault.ACK_LOST, Fault.CLEAN)
        for kwargs in invalid:
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                simulate(Policy.ATOMIC_MARKER, faults, **kwargs)
        with self.assertRaises(ValueError):
            simulate(Policy.ACK_LAST, faults, arrivals_ms=(0, 1), marker_ttl_ms=5)

    def test_saved_demo_matches_runnable_output(self):
        root = Path(__file__).resolve().parents[1]
        actual = subprocess.check_output(
            [sys.executable, "-m", "reliability_lab.retention_experiment"],
            cwd=root, timeout=10,
        )
        self.assertEqual(actual, (root / "docs/results/marker-retention.json").read_bytes())
