# Continuous battery sizing under the AE-02 model

Recorded: 2026-11-18. Version: `ae02/continuous-pack/1.0.0`.

Replacing only the three battery masses with a continuous coordinate finds
compatible intervals in 1,884 of 6,912 fixed mission/dry-concept conditions;
5,028 are empty. The original 600/1,000/1,400 kg grid misses 614 of those
intervals. Every new interior witness passes the unchanged native evaluator.
These are all-screen model passes; every candidate's global aircraft feasibility
remains `insufficiently_modeled`.

The [protocol](../../../../successors/continuous-pack-v1/protocol.json) fixed all
144 existing main missions and 48 architecture/material/power/radius/wall tuples
before capture. Reserve, dry geometry, rating, cooling, maintenance, redundancy
and structural load coupling stay fixed. Only the battery coordinate changes.
No old outcome or selection is replaced, and no global objective is optimized.

| Original route | Missions with an old-grid pass | Missions with a continuous model pass | Scheduled missions |
| --- | ---: | ---: | ---: |
| 20 km | 48 | 48 | 48 |
| 50 km | 11 | 44 | 48 |
| 100 km | 0 | 0 | 48 |
| Total | 59 | 92 | 144 |

Thus 33 of the same exposed 50 km missions gain a model-compatible candidate;
52 missions still have none. For `w1-r50000-p0-v12`, fixed tilt/composite geometry
`g42` has an enclosed inner battery interval of approximately
660.947690–765.629562 kg. The independently rechecked 713.047063 kg witness passes;
all three old grid masses fail. The upper endpoint is the native cruise-lift
screen. This does not establish wing/rotor interference, transition or trim.

The [derivation](../../../../successors/continuous-pack-v1/reference.md) writes
required energy as `alpha*x^(3/2)+beta*x+gamma`, where `x` is gross mass.
Usable energy grows linearly with battery mass. Their difference is strictly
concave, so simply adding battery cannot eliminate every energy failure.
1,032 conditions have no energy-compatible mass at all; another 3,996 lose their
energy interval after the other screens are imposed. Among the 1,884 compatible
intervals, the upper limiting constraints are cruise lift (1,089), transition
rating (266), gross mass (237), climb rating (129), stress (96) and deflection
(67). The narrowest certified inner interval is about 0.13835 kg wide; a coarse
mass grid can miss even a mathematically nonempty interval.

Energy-only critical usable specific energies span approximately
58.7223–354.3585 Wh/kg across the fixed concepts and routes. These thresholds
exclude other constraints and are not measured pack ratings. Energy-only upper
battery endpoints lie far beyond the permitted gross-mass domain; they illustrate
the algebraic feedback and are not admissible aircraft proposals.

The [primary capture](../../../../successors/continuous-pack-v1/results/study.json)
uses exact integer polynomial signs on a dyadic grid in square-root gross mass.
The [separate audit](../../../../successors/continuous-pack-v1/results/audit.json)
passes 315,228 Decimal80 comparisons, 114,144 grouped rational certificate checks,
all 20,736 old grid points and all 1,884 interior witnesses. The field named
`exact_rational_predicates` counts predefined groups of certificate checks;
it is not a count of independent physical proofs or individual machine assertions.
Root brackets meet the unchanged 0.00001 kg endpoint-width gate. Maximum native
and Decimal reconstruction differences are below 8e-16 relatively.

Sixteen authored numerical controls pass on each Python 3.11/3.12 runtime.
Both frozen phases replay byte-for-byte on both runtimes. The independent code
does not import the new solver; it shares the written physical derivation and
native input/constants. The certificates concern a real extension of collected
binary coefficients, not every rounded API boundary or physical uncertainty.
The [descriptive readback](continuous-pack-analysis.json), [route table](continuous-pack-by-route.csv)
and [FND receipt](continuous-pack-fnd.json) retain aggregates, representative
witnesses and four payload-checked envelopes. Twelve in-memory envelope forgeries
are rejected. FND checks interchange integrity, not empirical validity.

All original frozen studies remain preserved. Native tests/replay, accounting,
frontier and export checks passed before the extension; the [verification](continuous-pack-verification.json)
records final source preservation and operating checks. This study uses no new
cell or aircraft measurements and no untouched holdout. The contextual
[source review](continuous-pack-source-review.json) does not supply calibration.

Storage Guard remains at 13.9 GiB free against 34.0 GiB required; no installation,
current-source export or fresh-install claim follows. Next scientific work needs
traceable pack power/energy/thermal behavior, aerodynamic and transition models,
load paths and fatigue/fault evidence. No hardware, passenger demonstration,
certification, operating authority, publication or recovered-laptop merge occurred.
