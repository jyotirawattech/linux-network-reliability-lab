# Check deadlines before joining a FIFO queue

A request can fit in a queue and still finish after its deadline. This replay
asks whether rejecting those requests at admission can free time for later
requests that can still finish on time.

## Reproduce the replay

From the repository root, run:

```sh
PYTHONPATH=src python3 -m reliability_lab.deadline_admission
```

The [saved result](../results/deadline-admission.json) contains both timelines.
Four requests arrive at time 0 and two at time 20. Each needs 10 ms of service
from a single worker. Both policies use FIFO, two waiting places, and a
20 ms per-request completion budget. A completion exactly at the cutoff counts
as on time. Times are modeled in milliseconds.

| Policy | Completed | On time | Late | Rejected |
| --- | ---: | ---: | ---: | ---: |
| Capacity-only FIFO | 5 | 3 | 2 | 1 |
| FIFO with a deadline check at admission | 4 | 4 | 0 | 2 |

Capacity-only FIFO accepts the first three requests. The third holds the worker
until time 30, ten milliseconds past its own cutoff. That shifts the later
requests so one of them also finishes late. The deadline policy rejects the
third and fourth requests at admission and has a free worker at time 20.
On this trace, checking the deadline gives one more on-time completion and
one fewer completion overall.

## What the model assumes

Admission first checks the waiting capacity. When a deadline is configured,
it also checks whether the predicted finish fits within `arrival + budget`.
To predict the finish, add the service time to the last admitted job's finish
time, or to this request's arrival time if the worker is idle. Accepted jobs stay in arrival order.
Jobs that finish at the same time as an arrival free their slots first.

Both policies process each arrival once and each accepted completion at most
once. For `N` requests, they take `O(N)` scheduling work and retain `O(N)`
timeline entries. The live queue needs at most the capacity plus one active
job. The deadline policy adds one cutoff check to each request that fits.
The replay uses exact, known service times and models one worker with no
preemption or retries. Predictions can be wrong when service times vary.
Paired runtime and memory benchmarks were not run.
