# Whole LG M50 strings and battery-side voltage

The integer series and parallel search preserves all **2,372**
intermediate-target witnesses at 20 Wh/kg and 1,000 W/kg, and
all **2,495** at 50 Wh/kg and 2,000 W/kg. Both authored input
bands, 600–800 V and 600–850 V, give the same counts. The
remaining 172 and 49 comparisons are already excluded by the
continuous relaxation. That relaxation also excludes every
higher-target comparison, regardless of the voltage band.
[EN-02 cell measurements](https://data.mendeley.com/datasets/kxsbr4x3j2/2)

The highest witnessed load fraction is **86.87%** at 25 °C and
zero prior discharge. With the 50 Wh/kg and 2,000 W/kg rating,
window 876 admits **200 cells in series and 109 strings in
parallel**, giving 21,800 cells. The modeled terminal voltage
spans 625.53–779.33 V, with **37.88 kg** available for the
buffer. The 20 Wh/kg and 1,000 W/kg sensitivity admits a
194-series, 110-parallel topology with 77.70 kg available for
the buffer. Both are feasible witnesses for that fixed load
and mass. The search does not optimize installed buffer mass.

Every eligible comparison has at least one series count in each
band. The narrower band has no series count common to all
2,544 comparisons. Its largest minimum is 200 while its smallest
maximum is 196. Two series counts, 196 and 202, cover the measured
voltage intervals when the count may vary by comparison. In the
wider band **every count from 200 through 208** passes the voltage
screen for all comparisons. Common voltage admission alone leaves
the parallel count and buffer sizing to be established for any
fixed series architecture.

The search covers all non-dominated whole-string counts that
could satisfy the two fixed ratings and available mass. It uses
EN-02's listed cell mass and the earlier active fraction, along
with the fixed-current traces and fixed temperature and contact gates.
The input bands and packaging fraction are sensitivity assumptions.
Interconnect losses, equal current sharing, fault protection,
physical converter behavior and thermal heterogeneity remain
unverified. [Method](../../../../successors/cell-trace-pack-topology-v1/README.md) ·
[Exact results](../../../../successors/cell-trace-pack-topology-v1/results/study.json) ·
[Verification](cell-trace-pack-topology-verification.json)
