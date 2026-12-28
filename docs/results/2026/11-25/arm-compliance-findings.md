# Civil air-taxi mass windows with flexible arm roots

Adding static shear and root rotation to the tip-deflection screen
preserves 239 of the 261 inherited battery-mass windows, narrows 14,
and excludes 8 at the registered primary stiffness ratios. All 69
synthetic missions with a prior window retain at least one. The 22
changed windows are in the hypothetical metal multicopter group.

| Effective shear ratio | Root stiffness ratio | All mass retained | Narrower window | Excluded | Missions with a window |
|---:|---:|---:|---:|---:|---:|
| Rigid | Rigid | 261 | 0 | 0 | 69 |
| 0.10 | Rigid | 261 | 0 | 0 | 69 |
| Rigid | 12 | 239 | 16 | 6 | 69 |
| 0.10 | 12 | 239 | 14 | 8 | 69 |
| 0.10 | 6 | 190 | 0 | 71 | 69 |
| 0.05 | 3 | 14 | 10 | 237 | 17 |

The registered primary shear term adds 0.497–0.877% to the original
flexural deflection, and the root term adds 25%. Among the cases
retaining a window, the largest loss of certified width is 81.725 kg.
That case's lower endpoint remains 1,547.244 kg, while its upper
endpoint drops from 1,750.741 to 1,669.017 kg.

## Deflection and mass

For tip force `F`, length `L`, bending rigidity `EI`, effective shear
rigidity `κGA` and root rotational stiffness `Kθ`, the assumed linear
deflections are `FL³/(3EI)`, `FL/(κGA)` and `FL²/Kθ`.
The last term follows from root moment `FL`, a spring rotation of
`FL/Kθ` and a tip displacement of `L` times that rotation.
The normalized stiffnesses in the table are `κG/E` and `KθL/EI`.
The derivation treats the shear factor as part of the effective
stiffness. [Timoshenko shear coefficient reference](https://doi.org/10.1115/1.3625046)

Each deflection grows linearly with gross mass at fixed hardware
geometry. If the two added terms sum to fraction `f` of flexural
deflection, the old gross-mass deflection cap becomes its original
value divided by `1 + f`. The battery cap subtracts the same dry
mass. Exact intersection with the parent's sufficient and necessary
ranges establishes the retained windows and exclusions. The existing
outer bounds certify that **up to 23.17% additional compliance**
preserves all 261 windows across the cohort.

The study retains the 5,391 earlier electrical or thermal exclusions
and leaves the 5,028 native rows without intervals in their original
dispositions. The 16 stiffness arms reuse the same cases and masses.
The stiffness ratios are sensitivity assumptions. Effective shear
stiffness and joint rotation measurements, a joint design with traced
mass and damage tolerance, and validation under dynamic loads remain
open.

An independent reconstruction checks the circular geometry and
archived flexural coefficient for all 261 cases. It verifies all
4,176 interval intersections and 6,264 monotonic cap comparisons.
[Protocol](../../../../successors/arm-compliance-v1/protocol.json) ·
[Full results](../../../../successors/arm-compliance-v1/results/study.json) ·
[Verification](arm-compliance-verification.json)
