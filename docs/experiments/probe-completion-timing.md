# When the monitor knows a probe result

A probe can take time to return. The monitor used to stamp a transition
when the deciding probe started. That timestamp could precede the evidence
that caused the transition. The monitor now reads the monotonic clock once
the probe has returned. This also changes which timestamp the loopback
experiment uses for its detection and recovery delays.

```sh
PYTHONPATH=src python3 scripts/compare_transition_timestamps.py
```

The [saved result](../results/probe-completion-timing.json) uses the real
monitor and a fake monotonic clock. The passing and failing probes return
as specified in the fixture. One failure triggers degradation and one
success triggers recovery.

| Transition | Probe-start baseline | Outcome timestamp | Baseline undercount |
| --- | ---: | ---: | ---: |
| Degraded | 50 ms | 220 ms | 170 ms |
| Healthy | 280 ms | 310 ms | 30 ms |

Let `s` be the deciding probe's start and `d` its duration. The baseline
records `s`. With immediate processing in the fixture, the monitor records
`s + d`. The difference is `d`. When a probe has zero duration, the two
timestamps agree. The correction makes the recorded delay longer when a
probe takes time. The state machine itself makes the decision at the same
point after the probe returns.

Over `n` probes and `t` recorded transitions, both versions use one
monotonic clock read per probe in live mode, Θ(n) bookkeeping work,
and Θ(t + 1) state and transition storage, excluding the work of the
probe itself. Polling, timeouts and state thresholds stay the same.
An explicit `now` still supplies a timestamp for deterministic replay.

These are synthetic times, including the two supplied probe durations.
The demo does not measure scheduler overhead, notification delivery or
production latency. Existing result snapshots retain the timestamp
semantics of their original revision.
