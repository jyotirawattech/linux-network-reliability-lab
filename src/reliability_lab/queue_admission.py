"""Replay FIFO admission policies on synthetic single-worker arrivals."""

from collections import deque
import json


def simulate(
    arrivals: tuple[tuple[int, int], ...],
    *,
    waiting_capacity: int | None = None,
    completion_budget_ms: int | None = None,
) -> dict[str, object]:
    """Model FIFO, optionally admitting only work that can finish within its budget."""
    if not isinstance(arrivals, tuple):
        raise ValueError("arrivals must be a tuple of (arrival_ms, service_ms) pairs")
    if waiting_capacity is not None and (
        type(waiting_capacity) is not int or waiting_capacity < 0
    ):
        raise ValueError("waiting capacity must be a non-negative integer or None")
    if completion_budget_ms is not None and (
        type(completion_budget_ms) is not int or completion_budget_ms < 0
    ):
        raise ValueError("completion budget must be a non-negative integer or None")

    pending_finishes: deque[int] = deque()
    timeline: list[dict[str, int | None]] = []
    previous_arrival_ms = 0
    rejected = peak_in_system = max_wait_ms = 0

    for request, pair in enumerate(arrivals, start=1):
        if not isinstance(pair, tuple) or len(pair) != 2:
            raise ValueError("each arrival must be an (arrival_ms, service_ms) tuple")
        arrival_ms, service_ms = pair
        if type(arrival_ms) is not int or arrival_ms < previous_arrival_ms:
            raise ValueError("arrival times must be non-negative integers in input order")
        if type(service_ms) is not int or service_ms <= 0:
            raise ValueError("service times must be positive integers")
        previous_arrival_ms = arrival_ms

        while pending_finishes and pending_finishes[0] <= arrival_ms:
            pending_finishes.popleft()

        start_ms = finish_ms = wait_ms = None
        # The oldest unfinished job is active. All remaining jobs are waiting.
        if waiting_capacity is not None and len(pending_finishes) > waiting_capacity:
            rejected += 1
        else:
            proposed_start = pending_finishes[-1] if pending_finishes else arrival_ms
            proposed_finish = proposed_start + service_ms
            if (
                completion_budget_ms is not None
                and proposed_finish - arrival_ms > completion_budget_ms
            ):
                rejected += 1
            else:
                start_ms = proposed_start
                finish_ms = proposed_finish
                wait_ms = start_ms - arrival_ms
                pending_finishes.append(finish_ms)
                peak_in_system = max(peak_in_system, len(pending_finishes))
                max_wait_ms = max(max_wait_ms, wait_ms)
        timeline.append({
            "request": request,
            "arrival_ms": arrival_ms,
            "service_ms": service_ms,
            "start_ms": start_ms,
            "finish_ms": finish_ms,
            "wait_ms": wait_ms,
        })

    completed = len(arrivals) - rejected
    return {
        "waiting_capacity": waiting_capacity,
        "completed": completed,
        "rejected": rejected,
        "max_start_wait_ms": max_wait_ms if completed else None,
        "peak_in_system": peak_in_system,
        "timeline": timeline,
    }


def run_demo() -> dict[str, object]:
    arrivals = ((0, 10),) * 8
    return {
        "time_basis": "Synthetic single-worker schedule in modeled milliseconds",
        "arrivals_ms": [arrival_ms for arrival_ms, _ in arrivals],
        "service_ms": 10,
        "unlimited_fifo": simulate(arrivals),
        "two_seat_fifo": simulate(arrivals, waiting_capacity=2),
        "paired_benchmark": "not_run",
    }


if __name__ == "__main__":
    print(json.dumps(run_demo(), indent=2))
