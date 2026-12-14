# Continuous mass allocation resolves the remaining buffer cases

At fixed vehicle mass and within the declared 0–5% allocation
range, **none of the 2,544 eligible comparisons** can attain its
higher gain target with either authored rating. This closes all
1,949 higher-target comparisons left indeterminate by the mass
grid for the 50 Wh/kg, 2,000 W/kg rating. In 209 of those cases
the exact discharge constraint excludes every candidate allocation.
In 1,643 more the lossless prefix limit excludes the allocation that
discharge would need. The remaining 97 fail the empty-buffer condition
with the inherited losses and recharge limit.
[Measured LG M50 source](https://data.mendeley.com/datasets/kxsbr4x3j2/2)

The intermediate target gains **116 new witnesses** at 20 Wh/kg
and 1,000 W/kg. It assumes the same window-specific target, 95%
efficiency each way and limited recharge as the parent. At 25 °C
and zero prior discharge, the largest newly certified target in
this group is **46.13% of full modeled load**, in the best-cell
5 K comparison. Its minimum allocation is between **32.704 and
32.827 kg**. The earlier 86.87% intermediate-target witness remains
the largest load fraction across the combined evidence.

| Recovered gain target | Installed rating | Previously open | New witnesses | Newly excluded |
|---|---|---:|---:|---:|
| 50% | 20 Wh/kg, 1,000 W/kg | 150 | 116 | 34 |
| 50% | 50 Wh/kg, 2,000 W/kg | 43 | 0 | 43 |
| 90% | 50 Wh/kg, 2,000 W/kg | 1,949 | 0 | 1,949 |

Combining the archived and new outcomes, the intermediate target
has witnesses in 2,372 of 2,544 eligible comparisons at 20 Wh/kg
and 1,000 W/kg, and in 2,495 at 50 Wh/kg and 2,000 W/kg. The
remaining 172 and 49 comparisons, respectively, are excluded
throughout the allocation range. There are zero indeterminate
comparisons. For the 116 new witnesses the widest bracket on
minimum mass fraction spans 1.5625 basis points.

The method first intersects the exact continuous discharge
inequalities with an upper bound on mass from the lossless
prefix-energy condition. It then tests surviving intervals using
continuous stock and storage bounds. The fixed waveform, total
vehicle mass, load, temperature, prior discharge, and contact
gates all remain part of the model. Physical topology, current
sharing, variable-current and converter thermal behavior are unverified.
[Method](../../../../successors/cell-trace-buffer-allocation-v1/README.md) ·
[Exact results](../../../../successors/cell-trace-buffer-allocation-v1/results/study.json) ·
[Verification](cell-trace-buffer-allocation-verification.json)
