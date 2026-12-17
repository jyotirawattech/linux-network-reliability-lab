"""Compare indefinite and finite atomic markers on the same synthetic deliveries."""

import json

from .delivery_experiment import Fault, Policy, simulate


def run_demo() -> dict[str, object]:
    ttl_ms = 5
    cases = (
        ("retry_before_expiry", (0, 4)),
        ("retry_at_expiry", (0, 5)),
        ("retry_after_expiry", (0, 6)),
        ("suppression_does_not_refresh_expiry", (0, 4, 5)),
    )
    results = []
    for name, arrivals_ms in cases:
        faults = (Fault.ACK_LOST,) * (len(arrivals_ms) - 1) + (Fault.CLEAN,)
        indefinite = simulate(Policy.ATOMIC_MARKER, faults)
        finite = simulate(
            Policy.ATOMIC_MARKER, faults,
            arrivals_ms=arrivals_ms, marker_ttl_ms=ttl_ms,
        )
        results.append({
            "case": name,
            "arrivals_ms": arrivals_ms,
            "faults": [fault.value for fault in faults],
            "indefinite_marker": indefinite,
            "finite_retention": finite,
            "additional_effects": finite["effects"] - indefinite["effects"],
        })
    return {
        "marker_ttl_ms": ttl_ms,
        "time_basis": "Synthetic attempt timestamps with immediate effect and marker commit",
        "cases": results,
        "paired_benchmark": "not_run",
    }


if __name__ == "__main__":
    print(json.dumps(run_demo(), indent=2))
