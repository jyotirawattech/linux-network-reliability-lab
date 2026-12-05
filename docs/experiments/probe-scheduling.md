# Serial probe scheduling

A slow probe can move later sample starts off their original schedule. This
experiment gives two serial schedulers the same probe durations and compares
where subsequent samples start.

```sh
PYTHONPATH=src python3 -m reliability_lab.poll_schedule
```

The [saved synthetic result](../results/probe-scheduling.json) uses a 50 ms
period and six probe durations of 10, 10, 110, 10, 10 and 10 ms.

| Policy | Modeled sample starts in ms |
| --- | --- |
| Fixed delay after completion | 0, 60, 120, 280, 340, 400 |
| Anchored ticks with skips | 0, 50, 100, 250, 300, 350 |

The **fixed-delay baseline** reflects the timing shape of
`ReliabilityMonitor.wait_for` while it keeps polling. It waits a full period
after each probe finishes. Under the **anchored policy**, starts lie on the
original 50 ms grid. The 110 ms probe starts at 100 ms and ends at 210 ms,
so the anchored scheduler skips the 150 and 200 ms ticks and starts its
next probe at 250 ms. Its last start in this fixture is 50 modeled ms
earlier than the baseline's.

## Scheduling rules

Both policies start the first probe at zero and keep at most one probe in
flight. Let `s` be the current start, `d` the supplied probe duration and
`P` the period. The fixed-delay baseline starts the next probe at
`s + d + P`. The anchored policy uses the first tick at or after
`s + d`, at least one period after `s`. A completion exactly on a tick
can use that tick. The skipped count covers only ticks strictly between successive starts in
the reported trace.

For `n` supplied durations each schedule takes Θ(n + 1) model work and
stores Θ(n) start times. The arithmetic advances directly to the next
eligible tick, even when one probe spans many periods.

## Trade-offs and scope

Fixed delay leaves a full period of idle time after each completion.
Anchored polling can leave less idle time, including zero at an exact
completion tick. It preserves alignment by giving up missed sample
opportunities during slow probes. The useful choice depends on whether
alignment or a minimum pause after each probe matters more.

This is a deterministic sample-time model with supplied durations. It assumes
continued polling through the fixture and has no scheduler jitter, timeout
or live observation. The command runs without network requests or sleep.
The demo models the scheduling rules with integer arithmetic.
