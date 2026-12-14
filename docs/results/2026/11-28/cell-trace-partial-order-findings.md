# Partial chronology recovers most of the modeled power gap

At 25 °C, a 3.0 V cutoff and no earlier discharge, fixing only
the position of the reserve holds raises the best-cell electrical
fraction from **73.00–73.01% to 79.13–79.14%**. Requiring the
nominal hover and climb first recovers **83.88–83.89%**. Applying
both requirements reaches the same maximum and certifies a gain
over arbitrary order in all 253 windows. The fully listed order
reaches **84.64–84.65%**. [Stanford cell data](https://data.mendeley.com/datasets/kxsbr4x3j2/2)

| Order constraint, 25 °C and 3.0 V | Best-cell electrical maximum | All-six electrical maximum | Best-cell joint 5 K maximum |
|---|---:|---:|---:|
| Every permutation | 73.00–73.01% | 40.39–40.40% | 42.92–42.93% |
| Reserves last | 79.13–79.14% | 42.13–42.14% | 44.66–44.67% |
| Nominal hover and climb first | 83.88–83.89% | 43.33–43.34% | 45.84–45.85% |
| Both restrictions | 83.88–83.89% | 43.33–43.34% | 45.84–45.85% |
| Fully listed | 84.64–84.65% | 43.33–43.34% | 45.84–45.85% |

For the best-cell electrical arm at those settings, applying
both requirements matches the listed-order bracket in 204
windows. The other 49 still have a certified gap. In the
window that attains the maximum, the same mass and measured
2C trace are selected under both comparisons. The remaining
freedom lets reserve cruise occur after reserve hover. Reserve
cruise can then reach the end of the ledger,
where its limiting power fraction is smaller.

At 3.2 V and 25 °C, the two restrictions match the listed
best-cell electrical bracket for each of the 253 windows. The
maximum is **45.88–45.89%**, up from 42.99–43.00% with every
permutation.
At 5 °C, 3.2 V and up to 300 s of prior discharge, the all-six
electrical arm still has zero duration-eligible windows. The
same voltage and temperature limits apply at the same end time
under every order restriction.

Of the 253 windows, 187 use five active holds and 66 use six.
Applying both requirements leaves two possible orders for each
five-hold ledger and four for each six-hold ledger. Exact subset
enumeration and a separate full-permutation audit agree on all
placements. The audit checks 36,432 power brackets and 84,918
continuous exclusions of larger fractions.

The preserved mass and load curves are modeled. The measured
fixed-rate traces supply available cell power under the inherited
voltage and temperature sensitivity. Each case keeps a single
installed mass and one rate across its admissible orders. The
results describe order sensitivity of this ledger. Flight dynamics,
variable-rate cells, installed cooling and operational reserves
remain outside the evidence. [Method](../../../../successors/cell-trace-partial-order-v1/README.md) ·
[Exact results](../../../../successors/cell-trace-partial-order-v1/results/study.json) ·
[Verification](cell-trace-partial-order-verification.json)
