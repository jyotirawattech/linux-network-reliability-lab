"""Compare two serial probe schedules using synthetic durations in milliseconds."""

from __future__ import annotations

import json


def compare_schedules(
    *, period_ms: int, durations_ms: list[int] | tuple[int, ...]
) -> dict[str, object]:
    """Model start times for fixed-delay and origin-anchored serial probes.

    The first probe starts at zero if a duration is provided. Fixed delay
    waits one period after each completion. The anchored schedule starts on
    the earliest later grid tick at or after completion. It counts skipped
    ticks only between reported starts.
    """
    if type(period_ms) is not int or not 1 <= period_ms <= 60_000:
        raise ValueError("period_ms must be an integer from 1 to 60000")
    if type(durations_ms) not in (list, tuple) or len(durations_ms) > 1_024:
        raise ValueError("durations_ms must be a list or tuple of at most 1024 durations")
    durations = list(durations_ms)
    for duration_ms in durations:
        if type(duration_ms) is not int or not 0 <= duration_ms <= 60_000:
            raise ValueError("each duration in durations_ms must be an integer from 0 to 60000")

    fixed_starts = [0] if durations else []
    anchored_starts = [0] if durations else []
    skipped_ticks = 0
    for index in range(len(durations) - 1):
        duration_ms = durations[index]
        fixed_starts.append(fixed_starts[-1] + duration_ms + period_ms)
        tick_gap = max(1, (duration_ms + period_ms - 1) // period_ms)
        anchored_starts.append(anchored_starts[-1] + tick_gap * period_ms)
        skipped_ticks += tick_gap - 1

    return {
        "period_ms": period_ms,
        "durations_ms": durations,
        "fixed_delay_start_ms": fixed_starts,
        "anchored_start_ms": anchored_starts,
        "anchored_skipped_ticks": skipped_ticks,
        "benchmark": "not_run",
    }


def run_demo() -> dict[str, object]:
    return compare_schedules(period_ms=50, durations_ms=[10, 10, 110, 10, 10, 10])


if __name__ == "__main__":
    print(json.dumps(run_demo(), indent=2))
