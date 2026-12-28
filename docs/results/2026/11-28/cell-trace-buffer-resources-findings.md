# Finite storage and discharge power for the modeled LG M50 buffer

At 25 °C and zero prior discharge, the largest tested target supplies
**90.60% of the modeled demand**. It requires **1.42969–1.42975 kWh**
of usable storage and **71.021–71.023 kW** of discharge power at the
load. This is the 90%-gain target for window 876, with an initially
empty buffer, 95% efficiency in each direction, and recharge input
capped at 10% of peak unscaled ledger power. The cutoff is 3.0 V.
[Measured cell data](https://data.mendeley.com/datasets/kxsbr4x3j2/2)

The targets recover either 50% or 90% of the gap between direct
delivery and the previously certified ideal buffer, separately for
each fixed mass and trace comparison. All **2,544 eligible comparisons**
reach both targets under all three controls. The 95% efficiencies
give a strictly higher storage bracket than unity efficiency in all
**5,088 matched comparisons**. At the tested 10% limit, recharge
clipping leaves every rounded storage bracket equal to its uncapped
95%-efficiency counterpart. The study retains 492 failed-horizon
panels and 1,012 panels with no parent design.

| Prior discharge and electrical comparison at 25 °C | Largest tested load target | Largest usable storage | Largest discharge power |
|---|---:|---:|---:|
| 0 s, best cell | 90.60% | 2.9037–2.9054 kWh | 84.552–84.554 kW |
| 0 s, all six cells | 46.02% | 0.7405–0.7406 kWh | 40.954–40.956 kW |
| 300 s, best cell | 33.57% | 0.7329–0.7330 kWh | 42.195–42.197 kW |
| 300 s, all six cells | 45.02% | 0.7118–0.7119 kWh | 40.989–40.991 kW |

Each column gives a separate maximum over eligible windows at the
90%-gain target, with both losses and limited recharge. At 0 s and
25 °C, window 970 requires the most storage and window 986 the most
discharge power in the best-cell comparison. The 300 s best-cell
comparison retains 21 eligible windows. The six-cell comparison
retains all 253, with a different inherited rate selection.

Stored energy follows the largest earlier-to-later drop of the
accumulated net flow, while discharge power follows the largest
instantaneous shortfall. The filter preserves the earlier voltage
and 5 K contact gates. The resource bounds apply to the
fixed-mass ledger and the declared loss assumptions. Buffer mass,
converter thermal behavior and measured variable-current packs remain
open. [Method](../../../../successors/cell-trace-buffer-resources-v1.0.1/README.md) ·
[Exact results](../../../../successors/cell-trace-buffer-resources-v1.0.1/results/study.json) ·
[Verification](cell-trace-buffer-resources-verification.json)

The original capture stopped while initializing its result record.
The corrected version preserves the failed attempt and adds a test
for the complete result structure. A further audit revision checks
the independent estimates in the proper lower-to-upper order using
the same captured results. The isolated replay matches the capture
byte for byte. The audit checks lineage and bounds for all 15,264
resource certificates and separately reconstructs 246 certificates
across four window identities. [Original failure](../../../../successors/cell-trace-buffer-resources-v1/results/capture-failure.json) ·
[Audit method](../../../../successors/cell-trace-buffer-resources-audit-v1.0.2/README.md)
