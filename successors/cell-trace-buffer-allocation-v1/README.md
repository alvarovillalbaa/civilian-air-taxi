# Continuous feasibility within the buffer mass intervals

The [fixed-mass study](../cell-trace-buffer-mass-v1/README.md) retained
2,142 target and rating comparisons with possible intervals between its
mass knots. This successor consumes all of them. Mission loads, specimen
assignment, rated mass, prior discharge, buffer efficiency and charge
limits are inherited.

Let `x` be the battery mass fraction assigned to the buffer, `S` the
minimum source power for a given hold across admissible orders and known
specimens, `D` that hold's target power, and `R` the rated output power
per kg times the original pack mass. Discharge fits at every instant
exactly when `D - S <= (R - S)x` for every hold. Intersect these rational
inequalities with the parent intervals. The ideal study also bounds the
maximum lossless causal load fraction. If its upper fraction is `U<1`,
a fixed target `f` requires `x <= 1-f/U`. This bound uses an upper bound
of the actual fraction wherever clipping at one is inactive.

At each surviving interval's left endpoint, bound stock deficit and
drawdown using the preceding measured-flow method. A positive lower
prefix deficit excludes every larger allocation. A lower drawdown
above the largest available capacity on the interval excludes the
whole interval. A witness must satisfy the upper drawdown bound and
a certified nonnegative prefix, with exact discharge fit. Otherwise
bisect left to right. An unresolved leaf spans at most one basis point
of original battery mass. The certified minimum-allocation bracket,
when available, incorporates possible earlier leaves.

The proof preserves the [measured fixed-current source](https://doi.org/10.17632/kxsbr4x3j2.2).
It holds for the inherited mass scaling and authored ratings. It
leaves pack topology, physical thermal feedback and current sharing
outside the computation.

```sh
python3.12 -B run_allocation.py replay --freeze-sha256 <freeze> --study-sha256 <study>
python3.12 -B audit_allocation.py --freeze-sha256 <freeze> --study-sha256 <study>
```
