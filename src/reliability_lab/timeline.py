"""Display modeled availability and monitor transitions on one sample timeline."""

from __future__ import annotations

import argparse
from heapq import merge

from .lab import MonitorConfig
from .policy_experiment import Observation, replay_policy, run_policy_comparison


def model_events(outages):
    for index, outage in enumerate(outages, start=1):
        yield outage["start_ms"], 0, f"outage {index} starts"
        if outage["restoration_ms"] is not None:
            yield outage["restoration_ms"], 0, f"outage {index} availability label returns"


def attribution(status, delay):
    return status if delay is None else f"{status} ({delay} ms)"


def render_timeline(report):
    """Render one trusted, ordered report from replay_policy as plain text."""
    outages = report["outages"]
    monitor = (
        (event["at_ms"], 1, f"{event['previous']} -> {event['current']}")
        for event in report["transitions"]
    )
    # The two streams are already ordered. Source 0 sorts before monitor at a tie.
    rows = [
        f"{time} | {('model', 'monitor')[source]} | {message}"
        for time, source, message in merge(model_events(outages), monitor)
    ]

    summary = []
    for index, outage in enumerate(outages, start=1):
        detection = attribution(outage["detection_status"], outage["detection_delay_ms"])
        recovery = attribution(outage["recovery_status"], outage["recovery_delay_ms"])
        summary.append(f"outage {index} | detection {detection} | recovery {recovery}")

    return "\n".join([
        "Synthetic sample timeline (ms)",
        "at_ms | source | event",
        *(rows or ["No timed events."]),
        "",
        "Outage attribution",
        *(summary or ["No labelled outages."]),
        "",
    ])


def main():
    comparison = run_policy_comparison()
    cases = {case["name"]: case["policies"] for case in comparison["cases"]}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=(*cases, "ongoing_outage"), default="sustained_outage")
    parser.add_argument("--threshold", type=int, choices=(1, 2, 3), default=2,
                        help="common failure and success threshold")
    args = parser.parse_args()

    if args.case == "ongoing_outage":
        report = replay_policy(
            [Observation(0, False, True), Observation(50, False, True)],
            MonitorConfig(failures_to_degrade=args.threshold, successes_to_recover=args.threshold),
        )
    else:
        report = next(policy for policy in cases[args.case]
                      if policy["failures_to_degrade"] == args.threshold)
    print(render_timeline(report), end="")


if __name__ == "__main__":
    main()
