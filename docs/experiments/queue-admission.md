# How does a fixed waiting room change a FIFO burst?

Replay eight requests that arrive at time zero. Each needs 10 modeled
milliseconds on the same single worker.

```sh
PYTHONPATH=src python3 -m reliability_lab.queue_admission
```

The [saved result](../results/queue-admission.json) compares unlimited FIFO
admission with a FIFO waiting room that holds two requests. The active
request uses the worker and occupies no waiting place.

| Policy | Eventually completed | Rejected | Largest start wait among admitted | Peak requests in the system |
| --- | ---: | ---: | ---: | ---: |
| Unlimited FIFO | 8 of 8 | 0 | 70 ms | 8 |
| FIFO with two waiting places | 3 of 8 | 5 | 20 ms | 3 |

The cap removes 50 modeled milliseconds from the largest observed wait among
admitted requests in this burst. Five arrivals receive no service. The three
admitted requests start at 0, 10, and 20 ms under both policies. This is an
admission and service trade-off. A request rejected here has no start wait to
include in the latency comparison.

The model admits arrivals in input order when timestamps tie. Completions at
the same timestamp are processed before the next arrival. Service durations
are positive integers. The worker completes every admitted request once, even
if its finish time follows the last arrival. The timeline uses one-based
request numbers and leaves start, finish, and wait unset for rejected
requests. An empty trace has no observed maximum wait.

For `n` arrivals, both policies perform Θ(n + 1) operations under a
unit-cost timestamp model. Every admitted finish timestamp enters the deque
once and is removed at most once. The simulation uses O(p + 1) working
storage for peak in-system count `p`, plus Θ(n + 1) for the returned timeline.
The cap bounds `p` by the waiting capacity plus the active worker. The
unlimited baseline can reach `p = n` in a burst. The fixture excludes retries,
preemption, deadlines, and real service variability. No wall-clock benchmark
was run.

Run the assertions with `make test`.
