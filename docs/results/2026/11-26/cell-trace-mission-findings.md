# Stanford cell traces leave a modeled air-taxi power shortfall

None of the 253 certified battery-mass windows from 69 synthetic
missions can supply the full load ledger in the fixed-rate trace
comparison. The largest fraction under the favorable specimen and
voltage offset is **45.88–45.89% at 25 °C** in listed order and
**42.99–43.00%** across every order of the same holds. With one rate
and one mass required to cover all six LG specimens at the lower
offset, the maxima are **43.33–43.34%** and **40.39–40.40%**.
[Frozen method](../../../../successors/cell-trace-mission-v1/README.md) ·
[EN-02 measurements](https://doi.org/10.17632/kxsbr4x3j2.2)

## Largest fractions in the mass windows

Each entry is an outward-rounded interval in percent. The favorable
arm chooses one specimen and one fixed rate at +25 mV. The six-cell
arm shares a mass and fixed rate across all six specimens at −25 mV.

| Chamber | Cell model | Favorable, listed | Favorable, every order | Six cells, listed | Six cells, every order |
| --- | --- | ---: | ---: | ---: | ---: |
| 5 °C | A123 ANR26650m1-b | 17.33–17.34 | 17.07–17.08 | — | — |
| 5 °C | Panasonic NCR18650B | 42.72–42.73 | 40.21–40.22 | 37.06–37.07 | 34.77–34.78 |
| 5 °C | LG INR21700-M50 | 45.05–45.06 | 42.25–42.26 | 41.29–41.30 | 38.34–38.35 |
| 25 °C | A123 ANR26650m1-b | 17.57–17.58 | 17.38–17.39 | — | — |
| 25 °C | Panasonic NCR18650B | 42.47–42.48 | 39.75–39.76 | 40.77–40.78 | 37.96–37.97 |
| 25 °C | LG INR21700-M50 | 45.88–45.89 | 42.99–43.00 | 43.33–43.34 | 40.39–40.40 |

The shortest ledger lasts 1,113.478 s including the modeled
reserve holds. The longest labeled 3C trace reaches 3.0 V after
1,066.603 s even at the favorable offset. Every retained positive
fraction therefore uses a labeled 1C trace. No A123 cohort covers
the entire ledger at one rate across all six specimens under the
pessimistic offset. The same duration condition excludes 30 of 253
Panasonic windows at 5 °C in the six-cell arm.

The primary result assigns 80% of installed battery mass to cells.
At the same total masses, assigning all of it to cells would still
bound the best fraction below **57.37%**, by linear rescaling in
active cell mass. The comparison leaves the 8 earlier compliance
exclusions and original scenarios outside these mass windows with
their existing evidence.

The results combine measured terminal curves with synthetic load
and mass constraints, assuming ideal delivery with an excess-power
sink. The fraction holds durations fixed and measures the shortfall
against that ledger. It leaves variable-current pack performance,
thermal integration and physical aircraft feasibility open.
[Exact study](../../../../successors/cell-trace-mission-v1/results/study.json) ·
[Verification](cell-trace-mission-verification.json)
