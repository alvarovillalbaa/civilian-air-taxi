# When one parallel string can stop contributing in the trace model

With the registered 201-series LG M50 pack designs, the modeled
intermediate load remains covered in **2,134 of 2,495 nominally
certified cases** if a single parallel string stops contributing at
the start. Coverage rises to **2,472** when disconnection occurs
at five minutes. The remaining **23** still fail at 15 minutes.
[Measured LG M50 discharges](https://doi.org/10.17632/kxsbr4x3j2.2) ·
[Original fixed-design comparison](cell-trace-common-series-findings.md)

| Disconnection time from modeled mission start | Cases certified out of 2,495 |
| ---: | ---: |
| 0 s | 2,134 |
| 10 s | 2,179 |
| 30 s | 2,226 |
| 60 s | 2,295 |
| 120 s | 2,372 |
| 300 s | 2,472 |
| 900 s | 2,472 |
| 1,200 s | 2,495 |

The 1,200-second row counts cases that finish before that time as
nominal. There are 2,544 duration-eligible cases in the full ledger.
The 49 without a certified nominal design are outside this timing
comparison. Each of the 2,495 cases uses its registered nominal
parallel count and buffer mass at 50 Wh/kg and 2,000 W/kg.

All 23 late cases use the 25 °C best-cell electrical comparator
with zero prior discharge. Each exceeds buffer capacity at its
last excluded event time. The earliest late threshold lies in
**981.2–981.4 s**. The latest is **1,163.6–1,163.7 s**, in the
modeled reserves. The latter threshold's upper endpoint is about
1.54 s before that case's 1,165.24 s horizon. Across all 361
recomputed cases, the last excluded time is attributed to an
empty-buffer prefix deficit in 193, usable buffer capacity in
158, and output-converter power in 10.
[First timing results](../../../../successors/cell-trace-string-timing-v1/results/study.json) ·
[Refinement](../../../../successors/cell-trace-string-timing-v1.1/results/study.json)

Moving the event later increases available power pointwise in the
model. This gives a continuous-time interpretation to the bounds.
A certificate excludes all event times through the lower endpoint
and certifies all times from the upper endpoint. The first study
accomplished one-second enclosures in 343 cases. After reviewing
those results, a one-second stock mesh and a tenth-second event grid
reduced the 18 wider brackets to 0.1 s in 14 cases and 0.2 s in four.
The independent audits reintegrated both endpoints of all 361
brackets and all 18 refinements. Both studies replay byte for byte
using the pinned, separate EN-02 trace artifacts.
[Verification](cell-trace-string-timing-verification.json)

The isolated string retains its installed mass. Live strings follow
the same recorded fixed-current trajectories, and the buffer retains
its authored 95% charge and discharge efficiencies, charging limit
and initially empty state. The timing bounds quantify the model's
availability sensitivity. Protection transients, pack current sharing,
thermal response, physical loss-of-string behavior and aircraft
contingency operation remain open.

## Replay from the owner repository

```sh
python3.12 -B tools/verify_string_timing_export.py \
  --replay-python "$(command -v python3.11)" \
  --freeze-sha256 6a39b2882940d31bde6ebf706e8631900d78725fbf493b722575f796dac737b5 \
  --study-sha256 522c3ff74be4d90aba224c25a6eeb14840d0f73ac65a5ab0a347b365ebcd3633
```

Add `--refine-freeze-sha256
3edb4e6e1a603f3b5220bfe759c6e82af2eb892070d625aba5f5e5c1996360f6`
and `--refine-study-sha256
d90db5ff9e9cf64781c4c491a92e5cc4e947f3aebb6b97b742e5bf9a9620236e` to
replay and audit the refinement with both parent pins.
