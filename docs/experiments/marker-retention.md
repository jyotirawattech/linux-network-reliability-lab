# When does a retained marker stop suppressing a replay?

The delivery model now accepts a fixed retention window for its atomic
effect-and-marker policy. Replay the same message with a marker that never
expires and one that expires after five modeled milliseconds.

```sh
PYTHONPATH=src python3 -m reliability_lab.retention_experiment
```

The [saved result](../results/marker-retention.json) records the same fault
sequence under both policies for each case. An effect completed at time zero
creates a marker valid through times strictly less than 5 ms. The first
acknowledgement is lost in each case. The final attempt settles the message.

| Replay time in modeled ms | Indefinite marker effects | Five-ms marker effects |
| --- | ---: | ---: |
| 4 | 1 | 1 |
| 5 | 1 | 2 |
| 6 | 1 | 2 |
| 4, then 5, with another lost ack at 4 | 1 | 2 |

The retry at 5 ms is the first one that can apply the effect again. Suppressing
the retry at 4 ms leaves the original expiry unchanged. If an expired marker
allows another effect, that effect creates a new retention window.

The baseline is the [existing indefinitely retained marker](https://github.com/jyotirawattech/linux-network-reliability-lab/blob/4743c4a6a23c60b4f0f957d9324b869a53c84394/src/reliability_lab/delivery_experiment.py).
Both versions preserve the effect-and-marker ordering and stop at settlement.
For `k` supplied outcomes and `t ≤ k` attempted deliveries, both validate and
replay in Θ(k + 1) time under a fixed-width timestamp cost model, keep Θ(1)
working state outside the input and trace, and return Θ(t + 1) trace storage.
The finite policy validates timestamps and checks eligibility on each attempt
that could produce an effect. Its input includes `k` timestamps. It produces
one additional effect in each fixture that reaches the expiry boundary.

The timestamps are supplied labels for a sequential model. The replay assumes
the effect and marker commit at the attempt timestamp. It does not run a broker,
expire stored records, simulate concurrent attempts or measure the cost of
retention. No wall-clock benchmark was run. The result shows the correctness
cost of a fixed window when a retry can arrive at or after its end.
