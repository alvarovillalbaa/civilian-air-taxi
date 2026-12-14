# Whole battery strings and battery-side voltage

This is a successor to the [continuous allocation study](../cell-trace-buffer-allocation-v1/README.md)
and consumes the versioned LG M50 traces owned by EN-02. The fixed-current
source, the fixed vehicle mass, the demand, and both inherited ratings and
targets apply. The 600–800 and 600–850 V input intervals are authored
sensitivity assumptions. They apply at the modeled battery terminals from
the first discharge sample through mission end, including any prior discharge.

A common positive integer series count `S` and parallel count `P` apply
to the required specimens and permitted orders. The voltage screen uses
`S` times the cell voltage. Let `N=S*P` and let `m` be the installed
battery mass per cell including the inherited proportional inactive mass.
For a pack allocation `M`, the largest available buffer mass is
`min(0.05*M, M-N*m)`. Unallocated mass stays in the vehicle ledger.
At the same cell count, a smaller buffer cannot improve any of the resource
checks. Within each series count, smaller parallel counts than the one
that fits at 5% buffer mass are dominated by that complete-string count.
At every retained count the power source is exactly `N` times the measured
cell-power source. Charge input, directional losses and duration gates are
inherited.

The search first removes cases excluded by the continuous predecessor,
which allows source mass at least as large as the integer design at the
same buffer mass. It intersects the integer cell-count domain with two
linear output inequalities per hold and the inherited lossless energy
condition, then enumerates products of the admitted series and parallel
counts. For a range of ordered cell counts, its largest source is available
at the largest count, while the largest buffer fits at the smallest count.
These endpoints enclose the best possible prefix and capacity for that
range. A failing bound excludes the range. A witness works for an entire
declared voltage band. An ambiguous single count remains indeterminate.

The [EN-02 source measurements](https://doi.org/10.17632/kxsbr4x3j2.2) are
fixed-current cell experiments. Sharing within strings, busbar and wiring
loss, balancing, fault isolation, converter behavior and installed thermal
behavior are outside this model. Its integer witnesses apply to the
authored voltage bands and proportional packaging mass.

```sh
python3.12 -B run_topology.py replay --freeze-sha256 <freeze> --study-sha256 <study>
python3.12 -B audit_topology.py --freeze-sha256 <freeze> --study-sha256 <study>
```
