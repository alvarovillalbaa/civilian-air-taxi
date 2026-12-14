# Usable energy and peak power of the modeled LG M50 buffer

This successor consumes the [ideal-buffer study](../cell-trace-energy-buffer-v1/README.md).
It retains the same 253 windows, cell choices, installed battery mass, measured
traces, electrical and 5 K gates, and all admissible orders at 0 and 300 s of
prior discharge. For each eligible panel it attempts to recover 50% and 90% of
the gap from the pointwise upper fraction to the ideal causal lower fraction,
rounded down to a basis point. Those targets differ by panel.

At every instant the cell source serves the load directly first. Let `x`
be source power minus the target load. The uncapped buffer accumulation rate
is `eta_c * min(max(x,0), charge_cap) - max(-x,0) / eta_d`. The charge limit
is on input power and discharge rating is measured at the load. Cases use
unity efficiency, 95% efficiency in each direction, and the same losses with
charge power capped at 10% of the peak power of the full ledger, rounded
down to a whole watt. The buffer
starts empty, can curtail excess recharge and can store any amount during
the hypothetical sizing calculation.

For the cumulative unconstrained balance `G(t)`, feasibility from empty
requires `G(t) >= 0` for every prefix. The minimum usable storage is the
largest drop of `G` from any earlier time. A store of capacity `C` follows
`G(t) - max(0, max_{s<=t} G(s) - C)` under greedy charging and curtailment.
Once the empty-prefix condition holds, this stock stays nonnegative exactly
when every earlier-to-later drop is at most `C`. The discharge converter
must also cover the largest instantaneous deficit at the load. Each
specimen and order starts empty and the greatest requirement controls.

On every 10 s grid cell split at hold changes, bound the power using the
measured affine voltage and current. When the transformation is affine
over the entire power interval, integrate the exact measured source work.
A saturated charge cell uses its constant charging rate. Across changes
in sign or clipping, use constant lower and upper flows. The affine
and saturated cells have monotone stock paths, whose extrema occur at
their endpoints. Cells using constant bounds are ordered pointwise.
Rounding outward gives a sufficient and a necessary prefix and drawdown
bound. The ideal arm inherits a prefix proof from the parent at these
lower target fractions. An optimistic negative prefix certifies failure
even with unlimited storage. Intermediate cases retain indeterminate status.

The [Catenaro and Onori traces](https://doi.org/10.17632/kxsbr4x3j2.2) describe
fixed-current cells. The assumed efficiencies and charge cap are sensitivity
inputs. Equipment mass, pack impedance and current-sharing transients
remain outside this calculation.

```sh
python3.12 -B run_resources.py replay --freeze-sha256 <freeze> --study-sha256 <study>
python3.12 -B audit_resources.py --freeze-sha256 <freeze> --study-sha256 <study>
```
