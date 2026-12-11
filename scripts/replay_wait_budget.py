"""Replay the imported monitor's wait budget with no sockets or real sleeping.

Select a source revision with PYTHONPATH. The same script executes wait_for on
both revisions; it records outcomes rather than reimplementing the wait loop.
"""

import json
from unittest.mock import patch

from reliability_lab.lab import MonitorConfig, ReliabilityMonitor


def milliseconds(seconds: float) -> float:
    return round(seconds * 1000, 3)


def replay_case(name: str, probe_duration_ms: float, probe_result: bool) -> dict:
    clock_seconds = 0.0
    forwarded_timeouts = []
    slept_seconds = []

    def probe(_url: str, timeout_seconds: float) -> bool:
        nonlocal clock_seconds
        forwarded_timeouts.append(timeout_seconds)
        # Deliberately ignore the forwarded timeout: it is not an interruption.
        clock_seconds += probe_duration_ms / 1000
        return probe_result

    def sleep(seconds: float) -> None:
        nonlocal clock_seconds
        assert seconds >= 0
        slept_seconds.append(seconds)
        clock_seconds += seconds

    def transition_record(event) -> dict:
        return {
            "previous": event.previous,
            "current": event.current,
            "observed_at_ms": milliseconds(event.timestamp),
            "reason": event.reason,
        }

    monitor = ReliabilityMonitor(
        "synthetic",
        MonitorConfig(poll_interval_ms=200, timeout_ms=250,
                      failures_to_degrade=1, successes_to_recover=1),
        probe,
    )
    reported_transition = None
    with patch("reliability_lab.lab.time.monotonic", lambda: clock_seconds), patch(
        "reliability_lab.lab.time.sleep", sleep
    ):
        try:
            event = monitor.wait_for("HEALTHY", timeout_seconds=.125)
        except TimeoutError:
            outcome = "timed_out"
        else:
            outcome = "returned_transition"
            reported_transition = transition_record(event)

    return {
        "case": name,
        "wait_budget_ms": 125,
        "configured_probe_timeout_ms": 250,
        "configured_poll_interval_ms": 200,
        "injected_probe_duration_ms": probe_duration_ms,
        "injected_probe_result": probe_result,
        "forwarded_probe_timeouts_ms": [milliseconds(value) for value in forwarded_timeouts],
        "slept_ms": [milliseconds(value) for value in slept_seconds],
        "elapsed_fake_ms": milliseconds(clock_seconds),
        "wait_outcome": outcome,
        "reported_transition": reported_transition,
        "monitor_state": monitor.state,
        "monitor_transitions": [transition_record(event) for event in monitor.transitions],
    }


def run_demo() -> dict:
    return {
        "clock": "synthetic_monotonic",
        "execution": "actual imported ReliabilityMonitor.wait_for; source selected by PYTHONPATH",
        "cases": [
            replay_case("late_healthy_probe", 187.5, True),
            replay_case("no_success_before_poll", 62.5, False),
        ],
        "paired_benchmark": "not_run",
        "limits": (
            "Injected synchronous probes ignore their passed timeout. A clipped probe budget "
            "does not forcibly interrupt a probe; fake elapsed time is not wall-clock performance."
        ),
    }


if __name__ == "__main__":
    print(json.dumps(run_demo(), indent=2))
