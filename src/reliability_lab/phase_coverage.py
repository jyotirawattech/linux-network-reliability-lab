"""Replay one synthetic outage at every integer-millisecond probe phase."""

from __future__ import annotations

import json

from .lab import MonitorConfig, ReliabilityMonitor


def _bounded_integer(value: int, name: str, minimum: int, maximum: int) -> None:
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError(f"{name} must be an integer from {minimum} to {maximum}")


def _first_detection_ms(phase_ms: int, outage_ms: int, config: MonitorConfig) -> int | None:
    interval_ms = config.poll_interval_ms
    at_ms = phase_ms - interval_ms

    def probe(_url: str, _timeout_seconds: float) -> bool:
        return not 0 <= at_ms < outage_ms

    monitor = ReliabilityMonitor("synthetic://probe-phase", config, probe=probe)
    monitor.sample_once(now=at_ms / 1000)
    for at_ms in range(phase_ms, outage_ms, interval_ms):
        transition = monitor.sample_once(now=at_ms / 1000)
        if transition is not None and transition.current == "DEGRADED":
            return at_ms
    return None


def sweep_phases(
    *, interval_ms: int, outage_ms: int, failures_to_degrade: int
) -> dict[str, object]:
    """Report detection sample times for one outage occupying [0, outage_ms).

    List index is the delay from the outage start to the first scheduled sample.
    Each phase starts HEALTHY using one pre-outage success. A phase with no
    detection before restoration has a None entry. Times use integer modeled
    sample starts with instantaneous probe results.
    """
    _bounded_integer(interval_ms, "interval_ms", 1, 1_000)
    _bounded_integer(outage_ms, "outage_ms", 0, 10_000)
    _bounded_integer(failures_to_degrade, "failures_to_degrade", 1, 100)

    config = MonitorConfig(
        poll_interval_ms=interval_ms,
        failures_to_degrade=failures_to_degrade,
        successes_to_recover=1,
    )
    phase_detection_ms = [
        _first_detection_ms(phase_ms, outage_ms, config)
        for phase_ms in range(interval_ms)
    ]
    detected = [time_ms for time_ms in phase_detection_ms if time_ms is not None]
    return {
        "interval_ms": interval_ms,
        "outage_ms": outage_ms,
        "failures_to_degrade": failures_to_degrade,
        "phase_count": interval_ms,
        "detected_phase_count": len(detected),
        "undetected_phase_count": interval_ms - len(detected),
        "phase_zero_detection_ms": phase_detection_ms[0],
        "earliest_detection_ms": min(detected, default=None),
        "latest_detection_ms": max(detected, default=None),
        "phase_detection_ms": phase_detection_ms,
    }


def run_demo() -> dict[str, object]:
    return {
        "evidence_type": "deterministic_synthetic_sample_time_model",
        "baseline": "single alignment at phase zero",
        "benchmark": {"paired_wall_clock": "not_run", "measured_speedup": None},
        "cases": [
            sweep_phases(interval_ms=interval_ms, outage_ms=70, failures_to_degrade=2)
            for interval_ms in (50, 25)
        ],
    }


if __name__ == "__main__":
    print(json.dumps(run_demo(), indent=2))
