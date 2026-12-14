# Buffer energy retention after a string loss

At **75% retention of the stock available at disconnection**, the
modeled load is covered in **190 of 193 cases at mission start**,
**107 at 60 seconds** and **193 at 300 seconds**. The 83 cases
that pass at the start and fail at 60 seconds all pass again at
300 seconds. A 90% retention fraction covers all 193 cases at
all six registered checkpoints.
[Frozen method](../../../../successors/cell-trace-event-reserve-v1/README.md) ·
[Case-level enclosures](../../../../successors/cell-trace-event-reserve-v1/results/study.json)

The cohort consists of the designs for which 10% opening buffer
stock made an immediate string loss feasible in the previous
study. Each design keeps its installed buffer and 201-series
pack. At the event, the study removes one string and a fraction
of the energy then stored in the buffer. The buffer can recharge
after the event. The electrical source calculation uses the same
LG M50 discharge traces through the pinned EN-02 artifact.
[Opening stock study](../12-02/cell-trace-buffer-precharge-findings.md) ·
[Measured cell discharges](https://pubmed.ncbi.nlm.nih.gov/33732821/)

| Disconnection time | 0% retained | 25% | 50% | 75% | 90% | 100% |
|---|---:|---:|---:|---:|---:|---:|
| 0 s | 0 | 88 | 158 | 190 | 193 | 193 |
| 10 s | 0 | 0 | 86 | 187 | 193 | 193 |
| 30 s | 0 | 0 | 0 | 166 | 193 | 193 |
| 60 s | 0 | 0 | 0 | 107 | 193 | 193 |
| 120 s | 0 | 0 | 0 | 192 | 193 | 193 |
| 300 s | 193 | 193 | 193 | 193 | 193 | 193 |
| All six checkpoints | 0 | 0 | 0 | 107 | 193 | 193 |

At 60 seconds, even the lowest arriving buffer stock across
registered paths exceeds opening stock in all 193 cases. The
minimum fraction that must survive the event still rises in
192 cases relative to disconnection at mission start. For
example, case `[5339, 0, "5/electrical/best_cell"]` has about
607.94 Wh before the 60-second event on the path with least
stock, up from 116.52 Wh at the start. Across its matched paths it
needs about 75.569% of stock at 60 seconds, up from 26.331% at
the start. The suffix after a later event has less time to build
reserve and can require more of the stock already accumulated.

The ratio is computed on each matched path before taking the
worst case. Over all six checkpoints, the largest minimum
retention fraction is within 89.14714% to 89.14721%, rounded
outward. Every individual enclosure is narrower than 0.000093
percentage points. The verification reconstructs 7,236 trace
and hold-order event ledgers across 1,158 case checkpoints.
[Verification receipt](cell-trace-event-reserve-verification.json)

The loss is an authored sensitivity. The six checkpoints and
the selected cohort bound the scope of the coverage counts.
Transient isolation, installed thermal behavior and actual
joint failures require physical evidence.

## Reproduce the verification

```sh
python3.12 -B tools/verify_event_reserve_export.py \
  --freeze-sha256 e5147b8a06ba4551684131447bcea420390a2ea861f11ae57166038b5284afd7 \
  --study-sha256 ea799a88d7ad46ae8420b7e1cc9e9919c18ea1797232713aa7b7dbe94f72dbde \
  --replay-python python3.11 --audit-python python3.12
```
