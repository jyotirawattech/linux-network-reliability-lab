# How much time can one monitor wait spend?

`ReliabilityMonitor.wait_for` now limits each requested probe timeout and poll
sleep to the time left in the caller's wait. A probe that finishes after the
deadline can still update the monitor's state and transition history. The
expired wait raises `TimeoutError`. A result observed exactly at the deadline
can succeed, and a new probe only starts while time remains.

From the repository root, replay the two cases using a synthetic clock:

```sh
PYTHONPATH=src python3 scripts/replay_wait_budget.py
```

The [saved replay](../results/probe-wait-budget.json) uses the actual monitor.
The script advances a fake clock for injected probes and sleeps and makes no
network requests. Both runs use the same script and inputs. The baseline is
the [previous fixed-timeout, full-delay wait](https://github.com/jyotirawattech/linux-network-reliability-lab/blob/8f3fa1d207c41b1db174aa7576e46dbab0f649d8/src/reliability_lab/lab.py#L253)
at revision `8f3fa1d`. To reproduce it, point `PYTHONPATH` to the `src`
directory of a checkout of that revision while invoking the same replay script.

| Synthetic case, 125 ms wait | Previous wait | Remaining-budget wait |
| --- | --- | --- |
| A healthy probe takes 187.5 ms and ignores the supplied timeout | Requests 250 ms and reports success at 187.5 ms | Requests 125 ms and reports timeout at 187.5 ms. Still records the healthy transition |
| A failed probe takes 62.5 ms and the configured pause is 200 ms | Sleeps 200 ms and reports timeout at 262.5 ms | Sleeps 62.5 ms and reports timeout at 125 ms |

In the first case, the requested probe timeout falls by 125 ms. The elapsed
model time stays at 187.5 ms because the probe ignores the cap. In the second
case, the requested sleep and modeled elapsed wait both fall by 137.5 ms.
These results describe the fixture's clock. No paired wall-clock benchmark ran.

For configured probe timeout `T`, poll pause `P` and remaining budget `R`,
the wait requests `min(T, R)` at probe start. It then reads the clock again
and requests `min(P, R)` using the updated remainder when another poll is
needed. With `n` probes and `t` recorded transitions, both versions use
Θ(n + 1) bookkeeping work and Θ(t + 1) state and transition storage. This
excludes the probe calls and requested delays. The new check adds a clock
read per attempted probe and can stop the wait after a late result.

The deadline governs whether the synchronous wait reports success. The
transport timeout is a request to the probe, which can return late. An HTTP
operation timeout can apply to a blocking operation within the call, and the
scheduler can overshoot a requested sleep. This change offers no hard
cancellation guarantee. It preserves the monitor's real sample history so the
next caller can see what happened.
