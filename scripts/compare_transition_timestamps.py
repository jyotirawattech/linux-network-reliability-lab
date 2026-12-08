"""Replay two deciding probes on a fake clock through the real monitor."""

import json
from unittest.mock import patch

from reliability_lab.lab import MonitorConfig, ReliabilityMonitor


def run_demo() -> dict:
    clock_ms = 0
    response_ms = 0
    success = False

    def timed_probe(_url: str, _timeout: float) -> bool:
        nonlocal clock_ms
        clock_ms += response_ms
        return success

    monitor = ReliabilityMonitor(
        "synthetic", MonitorConfig(failures_to_degrade=1, successes_to_recover=1), timed_probe
    )
    transitions = []
    with patch("reliability_lab.lab.time.monotonic", lambda: clock_ms / 1000):
        for start_ms, response_ms, success in ((50, 170, False), (280, 30, True)):
            clock_ms = start_ms
            event = monitor.sample_once()
            assert event is not None
            completion_ms = round(event.timestamp * 1000)
            transitions.append({
                "state": event.current,
                "probe_start_baseline_ms": start_ms,
                "outcome_timestamp_ms": completion_ms,
                "baseline_undercount_ms": completion_ms - start_ms,
            })
    return {
        "clock": "synthetic_monotonic",
        "transitions": transitions,
        "paired_benchmark": "not_run",
    }


if __name__ == "__main__":
    print(json.dumps(run_demo(), indent=2))
