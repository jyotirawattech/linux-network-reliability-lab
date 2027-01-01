"""Compare capacity-only FIFO with admission based on predicted finish time."""

import json

from .queue_admission import simulate


def _score(result: dict[str, object], budget_ms: int) -> dict[str, object]:
    on_time = sum(
        row["finish_ms"] - row["arrival_ms"] <= budget_ms
        for row in result["timeline"]
        if row["finish_ms"] is not None
    )
    return {**result, "on_time": on_time, "late": result["completed"] - on_time}


def run_demo() -> dict[str, object]:
    arrivals = ((0, 10),) * 4 + ((20, 10),) * 2
    budget_ms = 20
    capacity_only = simulate(arrivals, waiting_capacity=2)
    deadline_gate = simulate(arrivals, waiting_capacity=2, completion_budget_ms=budget_ms)
    return {
        "time_basis": "Synthetic single-worker schedule in modeled milliseconds",
        "completion_budget_ms": budget_ms,
        "capacity_only": _score(capacity_only, budget_ms),
        "deadline_gate": _score(deadline_gate, budget_ms),
        "paired_benchmark": "not_run",
    }


if __name__ == "__main__":
    print(json.dumps(run_demo(), indent=2))
