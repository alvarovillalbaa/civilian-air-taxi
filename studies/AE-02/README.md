# AE-02 · When does an urban air taxi lose service?

**No selected concept passed all five held-out stress cases.** Maximizing
worst-case training energy margin retained 18 of 45 scheduled service slots.
Choosing minimum nominal energy retained 15. The gain came entirely from one
20 km multicopter design decision, alongside a higher energy cost and a
missing 50 km selection.

## Matched outcomes

All three architectures use a pilot and four occupied passenger seats with
400 kg total passenger and luggage mass. Reserve includes 300 s cruise, a
5 km alternate and 60 s hover. The [native workbench](../../docs/references/model.md)
covers the architecture, mass, beam, steady cooling, cruise lift, power,
transition-energy and footprint calculations.

| Route and architecture | Nominal passes / 5 | Margin passes / 5 | Nominal mission Wh per passenger-km |
|---|---:|---:|---:|
| 20 km multicopter | 1 | 4 | 895 |
| 20 km lift plus cruise | 4 | 4 | 705 |
| 20 km tilt | 4 | 4 | 748 |
| 50 km multicopter | 0 | No selection | 834 |
| 50 km lift plus cruise | 3 | 3 | 429 |
| 50 km tilt | 3 | 3 | 425 |
| 100 km, each architecture | No selection | No selection | Unknown |

For the 20 km multicopter, the margin rule selects d047 instead of d026.
Mission use rises to 1,396 Wh per passenger-km and disk loading rises
from 219 to 310 N/m². The other four matched selections agree. Across
all scheduled slots the nominal rule had 15 failed and 15 missing. The
margin rule had seven failed and 20 missing. A paired analysis restricted
to the five common selections gives 18 versus 15 passes in 25 slots.
The absence of a 100 km design describes this finite catalog only.

## Experiment and boundaries

The training pass compares 48 designs per route and architecture under
nominal conditions, 6 m/s headwind and loss of one of eight parallel
strings at departure. The latter reduces available energy and electrical
power by one eighth while retaining installed mass. The margin rule requires
all three training passes. We retain every candidate's failure set and
lock selection before summer heat, diversion, compact site, degradation with
string loss and a combined challenge. The pilot covers 1,296 training
evaluations. Main replays those same cells before 90 scheduled challenges.
Independent Decimal calculations check mass, segment energy and induced
power. Energy per passenger-km excludes reserve, which is enforced separately.

The 295 Wh/kg pack and power split are hypothetical. Previous LG M50
buffer results are outside this model's evidence boundary.
Transition remains an energy penalty. No failed-rotor
dynamics, actual string protection, fatigue or flight clearance is established.
Disk loading is a candidate acoustic covariate and cannot predict sound level
or community response. [NASA's urban air mobility noise review](https://ntrs.nasa.gov/api/citations/20205007433/downloads/NASA-TP-2020-5007433.pdf#page=18)
discusses rotor interaction and wake effects missing here. A useful next test
is to compare measured transition-power, noise and component-temperature
histories for the two 20 km multicopter candidates at fixed service.

## Reproduction

From this directory, run `python3.12 -B run.py --verify`. The command recomputes
the pilot and main results, checks the registered invariants and compares all
bytes with [the first capture](../../docs/results/2026/12-28/ae-02-field-study-first-capture.json).
The local `result.json` link keeps the frozen runner compatible with the
original capture path. The [protocol](protocol.json) precedes that capture.
The result records SHA-256 digests of the local inputs, including the runner.
The calculations use the Python standard library offline. Each sensitivity case
is a point in the specified grid. Repeated conditions provide no additional
independent measurements.
