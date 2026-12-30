# Civilian air-taxi concept workbench

<!-- project-family:start -->
> **Project family:** [Engineering Research](https://github.com/alvarovillalbaa#engineering-research) · **Area:** Aerospace
<!-- project-family:end -->

Use the [source register](SOURCES.md) for new work. Run `python3 -B successors/source-layout-v2/study.py replay` to check the [version 2 study](successors/source-layout-v2/README.md). Before running historical commands below, [stage the published layout](docs/runbooks/frozen-replay.md). Commands that need Git use the pinned revision in the guide.

## Field studies

- [AE-02 · When does an urban air taxi lose service?](studies/AE-02/README.md)

Last updated: 2026-12-03

AE-02 is an offline concept-comparison SDK for three hypothetical eVTOL
architectures and a separate lighter-than-air lower-bound screen. It produces
mass/energy inventories, local structural margins, violated/unknown constraints,
frontiers and sensitivity results. No candidate has global flight feasibility.

For the full modeled mission, the first 300 seconds set the
retention requirement in all 193 precharge-dependent cases.
Retaining 90% covers any disconnection time. For 95 cases,
at least one disconnection time from 900 seconds to mission
completion still requires some retained stock.
[Findings](docs/results/2026/12-03/cell-trace-event-mission-findings.md) ·
[Verification](docs/results/2026/12-03/cell-trace-event-mission-verification.json)

Across all disconnection times from zero to 300 seconds,
75% retained buffer stock covers 3 of 193 cases, compared
with 107 at the six fixed checkpoints. All 193 still pass
at 90% retention. The 90-second hover boundary exceeds the
checkpoint requirement in 192 cases.
[Findings](docs/results/2026/12-03/cell-trace-event-window-findings.md) ·
[Verification](docs/results/2026/12-03/cell-trace-event-window-verification.json)

When 75% of available buffer stock survives the modeled string-loss
event, coverage among the 193 precharge-dependent cases goes from
190 at mission start to 107 at 60 seconds and 193 at 300 seconds.
At 90% retention all 193 pass at all six tested checkpoints.
[Study](successors/cell-trace-event-reserve-v1/README.md) ·
[Findings](docs/results/2026/12-03/cell-trace-event-reserve-findings.md) ·
[Verification](docs/results/2026/12-03/cell-trace-event-reserve-verification.json)

With the same fixed 201-series nominal designs, starting the
buffer at 10% of usable capacity raises coverage after an
immediate string loss from 2,134 to 2,327 of 2,495 cases.
A full buffer gives the same timing brackets.
[Study](successors/cell-trace-buffer-precharge-v1/README.md) ·
[Findings](docs/results/2026/12-02/cell-trace-buffer-precharge-findings.md) ·
[Verification](docs/results/2026/12-02/cell-trace-buffer-precharge-verification.json)

At the fixed 201-series nominal designs, a disconnected string
leaves modeled demand covered in 2,134 cases at the start and
2,472 at five minutes. The other 23 still fail at 15 minutes.
All 361 newly computed thresholds are enclosed within one second.
[Findings](docs/results/2026/11-28/cell-trace-string-timing-findings.md) ·
[Verification](docs/results/2026/11-28/cell-trace-string-timing-verification.json)

In the authored 600–850 V band, all nine common LG M50 series
counts retain 2,495 nominal cases at the higher buffer rating.
With one string disconnected, a fixed count of 201 preserves
2,134 cases and the three counts 202, 203 and 204 cover 2,472.
[Study](successors/cell-trace-common-series-v1/README.md) ·
[Findings](docs/results/2026/11-28/cell-trace-common-series-findings.md) ·
[Verification](docs/results/2026/11-28/cell-trace-common-series-verification.json)

The whole-string study preserves all 2,372 and 2,495 intermediate
LG M50 witnesses under the two ratings. A common series count
passes the voltage screen across all 2,544 eligible cases in
the authored 600–850 V band, with counts from 200 through 208.
The 600–800 V band requires varied series counts.
[Study](successors/cell-trace-pack-topology-v1/README.md) ·
[Findings](docs/results/2026/11-28/cell-trace-pack-topology-findings.md) ·
[Verification](docs/results/2026/11-28/cell-trace-pack-topology-verification.json)

The continuous LG M50 allocation study resolves all 2,142
previously open comparisons. It adds 116 witnesses at the
intermediate load target and excludes the higher target throughout
the 0–5% range for both tested ratings.
[Study](successors/cell-trace-buffer-allocation-v1/README.md) ·
[Findings](docs/results/2026/11-28/cell-trace-buffer-allocation-findings.md) ·
[Verification](docs/results/2026/11-28/cell-trace-buffer-allocation-verification.json)

At fixed vehicle mass, moving 2% of the LG M50 pack allocation
to a buffer causes an early energy shortfall in all 2,544
eligible comparisons at the higher gain target. A 38.50 kg
buffer reaches the intermediate target of 86.87% at the
authored 50 Wh/kg and 2,000 W/kg ratings.
[Study](successors/cell-trace-buffer-mass-v1/README.md) ·
[Findings](docs/results/2026/11-28/cell-trace-buffer-mass-findings.md) ·
[Verification](docs/results/2026/11-28/cell-trace-buffer-mass-verification.json)

For the highest tested LG M50 target, 90.60% of the modeled demand
requires about 1.43 kWh of usable buffer storage and 71.02 kW
of discharge power at 25 °C, with 95% efficiency each way and
recharge capped at 10% of peak unscaled load.
[Study](successors/cell-trace-buffer-resources-v1.0.1/README.md) ·
[Findings](docs/results/2026/11-28/cell-trace-buffer-resources-findings.md) ·
[Verification](docs/results/2026/11-28/cell-trace-buffer-resources-verification.json)

At 25 °C and a 3.0 V cutoff, an initially empty ideal buffer
raises the highest modeled LG M50 electrical fraction from
83.88–83.89% to 91.54–91.56%. In 45 best-cell windows, total
energy reaches full demand but an earlier ledger prefix excludes it.
[Study](successors/cell-trace-energy-buffer-v1/README.md) ·
[Findings](docs/results/2026/11-28/cell-trace-energy-buffer-findings.md) ·
[Verification](docs/results/2026/11-28/cell-trace-energy-buffer-verification.json)

At 25 °C and a 3.0 V cutoff, putting the reserves last and fixing
hover and climb first raises the greatest modeled electrical
fraction from 73.00–73.01% under any permutation to 83.88–83.89%.
This chronology retains the existing time-to-cutoff constraints.
[Study](successors/cell-trace-partial-order-v1/README.md) ·
[Findings](docs/results/2026/11-28/cell-trace-partial-order-findings.md) ·
[Verification](docs/results/2026/11-28/cell-trace-partial-order-verification.json)

Raising the LG M50 cutoff from 3.0 to 3.2 V lowers the best
fraction across every order at 25 °C from 73.00–73.01% to
42.99–43.00%. At 5 °C with up to 300 s of prior discharge,
all 232 previously eligible all-six windows lose duration.
[Study](successors/cell-trace-voltage-cutoff-v1.0.1/README.md) ·
[Findings](docs/results/2026/11-28/cell-trace-voltage-cutoff-findings.md) ·
[Verification](docs/results/2026/11-28/cell-trace-voltage-cutoff-verification.json)

With up to 300 s of earlier fixed-rate discharge, the best electrical
fraction across every order falls from 73.00–73.01% to 65.86–65.87%.
The all-six electrical fraction crosses below 40% between the 60 s
and 120 s budgets. The joint 5 K surface-rise screen has no all-six
trace set that covers the modeled ledger.
[Study](successors/cell-trace-predischarge-v1/README.md) ·
[Findings](docs/results/2026/11-27/cell-trace-predischarge-findings.md) ·
[Verification](docs/results/2026/11-27/cell-trace-predischarge-verification.json)

With the extra measured 2C rate, the best electrical fixed-rate
trace covers up to 84.65% of the modeled load in listed order and
73.01% across every order. With a 5 K surface-rise allowance the
maxima fall to 45.85% and 42.93%. The all-six thermal sensitivity
has no trace set that lasts through the ledger.
[Study](successors/cell-trace-mission-2c-v1/README.md) ·
[Findings](docs/results/2026/11-27/cell-trace-mission-2c-findings.md) ·
[Verification](docs/results/2026/11-27/cell-trace-mission-2c-verification.json)

The [cell trace study](successors/cell-trace-mission-v1/README.md)
joins the 253 static-compliance mass windows to measured EN-02
fixed-current curves. The most favorable result reaches at most
45.89% of the modeled load in listed order and 43.00% across all
ledger orders.
[Findings](docs/results/2026/11-26/cell-trace-mission-findings.md) ·
[Verification](docs/results/2026/11-26/cell-trace-mission-verification.json)

The [arm-compliance study](successors/arm-compliance-v1/README.md)
adds static shear and root rotation to the flexural screen. At the
registered stiffness ratios, 239 of 261 inherited battery windows
are preserved, 14 narrow and 8 disappear. The same 69 synthetic
missions retain a window. The softest case retains 17 missions.
[Findings](docs/results/2026/11-25/arm-compliance-findings.md) ·
[Verification](docs/results/2026/11-25/arm-compliance-verification.json)

The [continuous pack-loss study](successors/continuous-pack-loss-v1/README.md)
now certifies261battery-mass windows and5,391continuous exclusions across all
5,652coupled cases. The lowest resistance card has windows for69of144synthetic
missions,including237source cases whose old fixed witness failed. The
[findings](docs/results/2026/11-21/pack-loss-findings.md) retain every earlier
outcome and distinguish these conditional windows from physical battery,
installed-cooling,flight-chronology or aircraft validation.

The [fixed pack-load study](successors/pack-load-history-v1/README.md) now tests
all1884continuous-pack witnesses at their unchanged mass against authored
resistive-circuit and lumped-temperature assumptions. Its
[findings](docs/results/2026/11-19/pack-load-findings.md) retain5652cases,including
2919no-branch outcomes. Only24fixed witnesses pass all added gates on the lowest
resistance card;the other cards have none. An exact conditional load-order
argument finds110listed-temperature passes that fail the worst-order bound.
This does not validate a pack,flight chronology,installed cooling or delivered
trajectory;the chemical-energy mapping is explicitly counterfactual.

The [continuous battery study](successors/continuous-pack-v1/README.md) resolves
6,912 conditions under the same full-model equations and fixed dry concepts.
Its [findings](docs/results/2026/11-18/continuous-pack-findings.md) retain 1,884
compatible intervals, including 614 missed by the old three-mass grid. The same
144 missions have 92 with a continuous model pass versus 59 on the old grid;
52 still have none. These are synthetic model screens, with no global optimum
or physical aircraft validation. Historical results and source remain unchanged.
Reproduce the descriptive table with `python3 -B tools/analyze_continuous_pack.py --check`.

New work can use [matched concept comparisons](successors/matched-concepts-v1/README.md)
to reject negative installed components and rankings across unequal missions or
ablations. Valid concept calculations and original frozen studies remain unchanged.

Python 3.11+; standard library only. From the repository root:

```sh
PYTHONPATH=src python3.12 -m civilian_air_taxi evaluate examples/mission.json architectures/catalog.json d000
PYTHONPATH=src python3.12 -m civilian_air_taxi lta --payload-kg 500 --distance-m 20000
PYTHONPATH=src python3.12 -m unittest discover -s tests/unit
PYTHONPATH=src python3.12 scripts/study.py replay pilot
PYTHONPATH=src python3.12 scripts/study.py replay main
PYTHONPATH=src python3.12 scripts/analyze.py main --check
PYTHONPATH=src python3.12 scripts/export.py --check
PYTHONPATH=src python3.12 scripts/verify.py
```

Read [model](docs/references/model.md), [requirement dossier](docs/references/requirements.md),
[source spec](docs/provenance/AE-02-civilian-air-taxi.md), [thesis](reports/thesis.md),
[acceptance](docs/references/acceptance.md) and [release status](docs/release-status.json).
Inputs and code are digest-bound in immutable pilot/main freezes. Main uses
disjoint parameter worlds and weather; no empirical data or fitted surrogate.
Replay recalculates every candidate and outcome. All rejected candidates remain.

FND-01 validation is separate, using an existing compatible environment and a
pinned `research-contracts` checkout read-only:

```sh
PYTHONPATH=src python scripts/check_contracts.py --contracts-repo /path/to/research-contracts
```

The SDK itself requires no sibling repository or service. The FND-01 validator
has its own dependencies, which this work does not install. No dependency,
CI/CD, deployment, physical operation or operating-limit changes are included.
Code/fixtures are private research artifacts; no public redistribution license
is assigned. Third-party references retain their own rights.

[References](REFERENCES.md) · [Sources](SOURCES.md) · [Evidence limits](GAPS.md)
