# Probe phase coverage

A 70 ms outage can produce two failed probes on one sampling alignment and
only one on another. Start with a fixed 50 ms polling interval and a monitor
that enters `DEGRADED` after two consecutive failures.

```sh
PYTHONPATH=src python3 -m reliability_lab.phase_coverage
```

The command reproduces the [saved synthetic result](../results/probe-phase-coverage.json).
Each listed phase is a possible integer-millisecond wait from outage start
to the next sample. The JSON gives the modeled detection time for each such
phase. A null means the monitor never entered `DEGRADED` during the window.

| Poll interval | Baseline at phase zero | Detected phases | Detection after outage start among detected phases |
| --- | --- | --- | --- |
| 50 ms | Detected at 50 ms | 20 of 50 | 50–69 ms |
| 25 ms | Detected at 25 ms | 25 of 25 | 25–49 ms |

With 50 ms polling, the **single-alignment baseline** places its first probe
at outage start and detects the outage. A sweep holds the outage and alarm
threshold fixed while varying that first wait. The sweep reveals 30 alignments with no
detection. At 25 ms polling, all modeled alignments detect
the outage. That interval also doubles the scheduled probe rate from 20 to
40 sample starts per second.

## Why the phases differ

The outage occupies `[0, D)`. A probe starting exactly at `D` sees the
restored service. For a fixed interval `P`, the first failed sample is at
the phase `p` if `p < D`. With a threshold of `K` failures, the first
possible detection is at `p + (K - 1)P`. That time must be strictly less
than `D`.

The experiment feeds these sample starts through the lab's actual
`ReliabilityMonitor` using a synthetic probe. Each phase starts from a
fresh monitor warmed to `HEALTHY`. It stops on the first detection or
when the next sample would start at or after restoration.

A single phase takes one warmup and up to `K` outage samples, with constant
auxiliary space. Across the sweep, each integer sample start from zero
through `min(D, P × K) - 1` belongs to exactly one phase and occurs before
that phase stops. The sweep therefore performs `min(D, P × K)` outage samples
plus `P` warmups and stores Θ(P) results and working data. This additional
work reveals coverage across alignments.

## What the model covers

The counts enumerate discrete alignments. The model makes no assumption
about how often those alignments occur in a real service. Probes complete
instantaneously in the model, with no jitter, timeout, missed sample,
overlapping incident, or transient false probe result. A shorter configured
interval does not establish real capacity or guarantee these delays. The
run opens no network sockets and measures no wall-clock time.
