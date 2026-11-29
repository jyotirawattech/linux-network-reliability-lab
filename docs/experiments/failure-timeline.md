# Read a failure timeline

Use one chronological view to see when the synthetic model labels a service
unavailable and when the monitor changes state. Run from the repository root:

```sh
PYTHONPATH=src python3 -m reliability_lab.timeline --case sustained_outage --threshold 2
```

The 2/2 policy changes state after two consecutive failures or successes.
Its replay produced these rows:

```text
100 | model | outage 1 starts
150 | monitor | HEALTHY -> DEGRADED
300 | model | outage 1 availability label returns
350 | monitor | DEGRADED -> HEALTHY
```

The model returned to available at 300 ms. The monitor reported health at
350 ms, after the second success. The two delays in the
[saved output](../results/failure-timeline.txt) are both 50 ms in sample time.
They are neither elapsed command timings nor service repair measurements.

## Missing and late events

Try `--case one_sample_outage` at threshold 2. The model boundaries appear at
100 and 150 ms. The monitor stays healthy, so attribution reads
`not_detected` and `not_needed`.

Try `--case ongoing_outage` at threshold 2. The model starts unavailable at
0 ms and the monitor degrades at 50 ms. The trace ends without a return-to-
available label, so it reports `restoration_not_observed`.

Equal timestamps keep both rows, with the model row listed first for
readability. If a later failed probe changes monitor state on a sample
already labelled available, its transition remains visible. The underlying
replay still decides whether that transition was attributed to the outage.

## What the view changes

The baseline is the lab's
[raw policy comparison JSON](../results/detection-policy-example.json).
For the same case and policy, it takes both the outage records and the
monitor transitions to reconstruct the sequence. The text view brings
those two lists into one time-ordered display. The 2/2 sustained example
retains both boundaries, both state changes and their attribution. The raw
JSON still includes more detail, including probe inputs and all policies.

The formatter merges two already sorted streams. With `o` outage records
and `m` monitor transitions, it formats at most `2o + m` timed rows and
`o` attribution lines. Time and output storage are O(o + m) for the bounded
sample format. The demo selects from fixed synthetic cases and reuses the
existing monitor replay, which performs its own separate work. No wall-clock
benchmark or reader-speed measurement was run.

The formatter takes an ordered report from the lab's replay. It never opens
a socket, changes monitor policy or infers a timestamp from a missing event.
`make test` checks ties, zero and irregular delays, late transitions, missing
restoration, an invalid CLI threshold and exact reproduction of the saved output.
