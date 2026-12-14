# The buffer competes with the battery for installed mass

With vehicle mass held fixed, the previous **90.60%** load target
is excluded throughout the 0–5% pack-mass allocation range for both
tested buffer ratings. In that window, moving 1% of the original
1,924.94 kg battery allocation to the buffer causes an empty-buffer
prefix deficit of **0.14949–0.14957 kWh**. Less than 1% allocates
under 19.25 kg. Even at 2,000 W/kg that mass gives under 38.50 kW
of converter output, below the **71.021 kW** lower requirement at
zero displacement. Larger allocations only reduce source power.
[Measured cell data](https://data.mendeley.com/datasets/kxsbr4x3j2/2)

The two targets recover 50% or 90% of the previous modeled gap
between direct battery delivery and an ideal buffer. Each uses
the original trace, rate, order constraints and full-demand
ledger at 5 °C or 25 °C and 0 or 300 s of prior discharge.
All results use 95% efficiency in each direction and the inherited
recharge limit. Ratings are per kilogram of installed buffer mass.

| Recovered gain target | Buffer rating | Witness found | Continuous exclusion | Indeterminate |
|---|---|---:|---:|---:|
| 50% | 20 Wh/kg, 1,000 W/kg | 2,256 | 138 | 150 |
| 50% | 50 Wh/kg, 2,000 W/kg | 2,495 | 6 | 43 |
| 90% | 20 Wh/kg, 1,000 W/kg | 0 | 2,544 | 0 |
| 90% | 50 Wh/kg, 2,000 W/kg | 0 | 595 | 1,949 |

The denominator is 2,544 duration-eligible comparisons. The
1,504 inherited exclusions retain their original reasons.
At the higher gain target, a displacement of 1% causes a
certified prefix deficit in 1,870 comparisons. At 2%, all
2,544 have a certified prefix deficit, even with unlimited
buffer capacity and discharge output under the inherited losses
and recharge limit. The proof for each excluded allocation
interval uses the resource need at its left endpoint and the
largest available installed rating at its right endpoint.
Indeterminate intervals can contain feasible allocations
between tested knots.

At 25 °C with zero prior discharge, the highest certified
intermediate target is **86.87%** of modeled full demand.
The 50 Wh/kg, 2,000 W/kg rating achieves it with a 2% allocation
of 38.50 kg. A 4% allocation of 77.00 kg achieves it at
20 Wh/kg and 1,000 W/kg. The respective minimum-mass brackets
are 1–2% and 2–4% of the original pack allocation.

The assumed mass scaling holds the per-cell current and trace
shape fixed. Installed converter losses beyond the authored
efficiencies, string topology, thermal feedback and variable
current remain unverified. [Method](../../../../successors/cell-trace-buffer-mass-v1/README.md) ·
[Exact results](../../../../successors/cell-trace-buffer-mass-v1/results/study.json) ·
[Verification](cell-trace-buffer-mass-verification.json)
