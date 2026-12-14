# Voltage cutoff changes which cell traces can cover the ledger

At 25 °C with no prior discharge, raising the LG M50 cutoff from
3.0 to 3.2 V lowers the greatest best-cell fraction across all
ledger orders from **73.00–73.01% to 42.99–43.00%**. Every one
of the 253 structural windows still has an eligible trace, and
232 have a certified decrease in load fraction. All 253 winners
at 3.2 V use 1C. At 3.0 V, 232 used 2C. The best fraction
supported by all six cells stays at 40.39–40.40% at 25 °C.
[Stanford cell data](https://data.mendeley.com/datasets/kxsbr4x3j2/2)

| Every-order case | 3.0 V | 3.1 V | 3.2 V |
|---|---:|---:|---:|
| 25 °C, no prior discharge, best-cell electrical maximum | 73.00–73.01% | 73.00–73.01% | 42.99–43.00% |
| 25 °C, no prior discharge, all-six electrical maximum | 40.39–40.40% | 40.39–40.40% | 40.39–40.40% |
| 25 °C, no prior discharge, best-cell joint 5 K maximum | 42.92–42.93% | 42.92–42.93% | 42.92–42.93% |
| 5 °C, up to 300 s prior discharge, all-six electrical windows with duration | 232 | 232 | 0 |
| 5 °C, up to 300 s prior discharge, best-cell joint 5 K windows with duration | 246 | 232 | 177 |

The leading no-prior 2C trace at 25 °C lasts 1,368 s at 3.0 V,
1,172 s at 3.1 V, and 963 s at 3.2 V in the favorable voltage
corner. Its ledger needs 1,113 s. Raising the threshold removes
that alternative while leaving slower rates. Power within each
surviving hold continues to come from the same measured curve.
The best joint electrical and 5 K screen at 25 °C already used
1C, and its maximum holds across the three cutoffs.

At 5 °C with up to 300 s of prior discharge, the largest
duration-only cutoff shared by all six specimens across any
window is **3.181606 V**. The limiting trace first touches it at
the required final time, so equality is included. At 3.2 V the
all-six comparison loses every previously eligible window in this
case, independently of the demanded power fraction.

The three cutoffs are diagnostic values within EN-02's measured-cell
energy comparison. AE-02 uses the original measured Stanford traces,
the earlier voltage and surface measurement offsets, and unchanged
modeled mass and loads. The first capture failed while serializing
rational voltage ceilings. The versioned correction records them
as exact fractions. The audit reconciles 8,096 nominal comparisons
and checks 16,192 comparisons at higher cutoffs. Actual variable
current, installed cooling, power electronics and flight remain
outside the modeled evidence. [EN-02 cutoff study](../../../../../storage-density/docs/results/2026/11-28/m50-temperature-cutoff-findings.md) ·
[First capture failure](../../../../successors/cell-trace-voltage-cutoff-v1/results/capture-failure.json)

[Method and correction](../../../../successors/cell-trace-voltage-cutoff-v1.0.1/README.md) ·
[Exact results](../../../../successors/cell-trace-voltage-cutoff-v1.0.1/results/study.json) ·
[Verification](cell-trace-voltage-cutoff-verification.json)
