# LG M50 power and energy timing

This successor holds fixed each selected LG M50 replay design from the
[partial-order study](../cell-trace-partial-order-v1/README.md). It covers all 253
static-compliance mass windows at 5 °C and 25 °C, with the inherited 3.0 V
cutoff, electrical and 5 K cases, and best-cell and all-six comparisons.
The ledger starts with hover then climb and ends with both reserve holds.
Every order allowed by those constraints is included.

Mission start is tested at exactly 0 and 300 s of prior fixed-rate discharge.
The source must still cover the complete horizon under the inherited first
voltage and optional surface-contact rule. The buffer starts empty even at
300 s. Mass, current-rate label, and, where applicable, specimen remain fixed.

For positive elapsed time, let `E(t)` be usable source work and `D(t)` be full
ledger work since mission start. An ideal lossless buffer with unrestricted
power and capacity can serve a uniform fraction `f` exactly when every prefix
satisfies `E(t) >= f D(t)`. The work calculation integrates the product of
affinely interpolated voltage and current. Each 10 s grid cell is split at
every hold boundary. On a resulting interval `[a,b]`, the minimum source power
`p` gives a sufficient line `E(a) + p(t-a)`. Demand work is affine there, so
the ratio of this line to demand work has its minimum at an endpoint or at
the limit from zero. Exact prefix ratios at grid nodes and the initial power
ratio provide a necessary bound. Across all specimens and orders, retain the
worst bound. Whole-ledger work by itself gives a separate necessary ceiling.
All reported fractions are capped at one and enclosed in integer basis points.

The replay source is the [Catenaro and Onori fixed-current dataset](https://doi.org/10.17632/kxsbr4x3j2.2).
The hypothetical buffer carries no mass, voltage constraints, or efficiency
loss. Pack transients, thermal response to variable demand, buffer sizing and
aircraft feasibility require separate evidence.

Run with CPython 3.12. The seal and first capture use exclusive files. Replay
and the independent audit take the two pins from the owning verification receipt.

```sh
python3.12 -B run_energy_buffer.py replay --freeze-sha256 <freeze> --study-sha256 <study>
python3.12 -B audit_energy_buffer.py --freeze-sha256 <freeze> --study-sha256 <study>
```
