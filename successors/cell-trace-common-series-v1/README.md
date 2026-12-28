# Common series counts with a disconnected string

The [whole-string study](../cell-trace-pack-topology-v1/README.md)
established the series ranges from the measured LG M50 voltage curves.
This successor tests all nine common series counts in the authored
600–850 V band and the inherited voltage-cover pair in the 600–800 V
band. Each case retains the intermediate load target, ambient
condition, trace selection, mission order constraints and both buffer
ratings. Parallel count and buffer mass may vary by case. The same
series count is evaluated across the cohort.

With `s` cells in series and `p` installed strings, the active cell count
is `s*(p-d)` for `d` unavailable strings. Available buffer mass is the
smaller of 5% of the pack allocation and the mass remaining after
charging all `s*p` cells and their proportional inactive mass to the
pack. For a fixed topology, a smaller buffer cannot serve a case that
fails with its largest possible buffer. For a fixed series count,
smaller parallel counts below the one that uses the full buffer
allowance are dominated by that count. Use the lossless prefix and
continuous discharge inequalities to prune counts, then certify stock
and capacity at the surviving integer counts. A topology that serves
the disconnected-string case also serves the nominal case because
its source increases and its allowed buffer mass stays fixed.

The string is disconnected before the recorded discharge begins.
The battery terminal voltage and trace of each live cell are
unchanged under this authored sensitivity. The study supplies a
model comparison of source availability. Fault detection, switching
transients, current sharing, hardware protection, wiring losses and
pack thermal response require separate evidence.
[Measured fixed-current data](https://doi.org/10.17632/kxsbr4x3j2.2)

```sh
python3.12 -B run_common.py replay --freeze-sha256 <freeze> --study-sha256 <study>
python3.12 -B audit_common.py --freeze-sha256 <freeze> --study-sha256 <study>
```
