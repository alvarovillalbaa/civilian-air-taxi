# Buffer reserve for any disconnection in the first 300 seconds

Retaining **75% of the stock available at disconnection** covers
only **3 of 193** modeled cases across the full 0–300 s window.
The six earlier checkpoints had certified **107** cases at
that retention. Retaining **90%** still covers all 193 cases
throughout the window.
[Earlier checkpoints](cell-trace-event-reserve-findings.md) ·
[Exact case results](../../../../successors/cell-trace-event-window-v1/results/study.json)

| Retained stock | Pass at all six checkpoints | Pass for all times in 0–300 s | Excluded over the continuous window |
|---|---:|---:|---:|
| 0%, 25% or 50% | 0 | 0 | 193 |
| 75% | 107 | 3 | 190 |
| 90% or 100% | 193 | 193 | 0 |

In **192 cases**, a disconnection at **90 seconds**, the end
of the modeled hover hold, requires a higher fraction than
the largest certified upper bound at the six checkpoints.
The largest such increase proven by the enclosures exceeds
5.049 percentage points. For the entire cohort the uniform
minimum retention remains enclosed by 89.14714% to 89.14721%,
rounded outward. That case has a lower witness at time zero.
The widest case enclosure spans less than 0.023 percentage
points.

The study keeps the same installed packs, 10% initial buffer
stock, mission loads and pinned EN-02 LG M50 discharge
traces. For each of 1,206 trace and hold-order combinations,
it bounds the ratio of required stock after the event to
available stock immediately beforehand. The bounds apply
between integration nodes. The independent audit verified
all 36,180 time intervals and all 193 lower witnesses.
It reproduced the evidence in a Gitless stage with networking
disabled. The native AE-02 tests, pilot and main replays,
independent accounting, analysis and FND-01 checks passed.
[Method](../../../../successors/cell-trace-event-window-v1/README.md) ·
[Verification](cell-trace-event-window-verification.json)

The comparison concerns modeled electrical support with a
one-time stock withdrawal and a single string loss. The
behavior of physical isolation hardware, installed battery
temperature and current redistribution remains unverified.
