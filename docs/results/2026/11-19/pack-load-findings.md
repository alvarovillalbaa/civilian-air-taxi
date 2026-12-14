# AE-02: fixed pack witnesses, circuit loss and load-order temperature

All1884stored witnesses from the compatible intervals of continuous-pack-v1
retain their original battery mass,geometry and source demand. Three authored
resistance cards give5652new cases. Under these new equations and thresholds,
24fixed witnesses pass all additional gates on the lowest-resistance card;
the other two cards have no joint passes. This is a conditional stress study,
not a recalibrated aircraft or a new battery-mass optimization.

The [protocol](../../../../successors/pack-load-history-v1/protocol.json),
[card](../../../../successors/pack-load-history-v1/inputs.json),
[materialized profiles](../../../../successors/pack-load-history-v1/profiles.json)
and [derivation](../../../../successors/pack-load-history-v1/reference.md)
were frozen before the first new circuit/thermal matrix. Every parent interval
is represented by its unchanged stored witness;the5028noninterval parent
conditions remain outside this fixed-witness question and are not promoted.
These are exposed synthetic source outputs,not new observations or a holdout.

## New boundary and all retained outcomes

The authored pack uses400Vconstant OCV,R=r/m,c=1000J/kg/K andG/m=0.5W/kg/K.
The r values20/40/80ohm*kg,minimum voltage280V and temperature cap330K are
sensitivity assumptions,not measured pack parameters or chemistry allowables.
The thermal conductance is not identified with the native installed cooler.
No extra cooling installation,mass or power is credited to the source aircraft.

The numerical source usableWh is assigned to an ideal chemical-energy budget
only for this counterfactual. Chemical draw includes terminal work andI^2Rheat.
A real terminal Wh/kg rating may already include internal losses;this mapping
does not identify or validate that decomposition. OCV,resistance and heat
capacity do not vary with inventory or temperature in this version.

| r ohm*kg | No stable branch | Voltage passes | Chemical-budget passes | Worst-peak passes | Joint passes | Listed pass, worst fails |
|---|---|---|---|---|---|---|
| 20 | 0 | 1884 | 910 | 28 | 24 | 110 |
| 40 | 1035 | 566 | 126 | 0 | 0 | 0 |
| 80 | 1884 | 0 | 0 | 0 | 0 | 0 |

Every row has1884scheduled witnesses. Pass counts for each gate include only
cases with an admitted algebraic current branch. No-branch rows retain unavailable
voltage,energy and temperature diagnostics;they are not zero-demand or cool
histories. Of2733admitted-branch cases,283fail voltage,1697fail chemical budget
and2705fail the all-order thermal cutoff;these failures can overlap.
All5652case outcomes and exact rational bounds remain in the
[complete table](pack-load-cases.csv),with a [summary](pack-load-summary.csv).

The selected low-current,high-voltage branch requiresU^2-4*r*(P/m)>0.
“Stable branch” here names the positive-incremental-power algebraic branch;
it does not prove stability of a pack,inverter or controller. If the condition
fails,the first active failing hold is retained and no full current/thermal
history is invented. Zero-duration energy-proxy holds impose no demand.

For admitted branches,full-request diagnostics continue even if voltage or
chemical budget fails. They are not delivered-power trajectories after cutoff.
The joint gate fails if any new gate fails. All24joint passes are on the20card,
across16source mission IDs. Failure of a stored witness does not prove that
every other mass in its parent interval fails. No parent interval,selection,
frontier,flight-feasibility status or historical result is rewritten.

## What an unfixed electrical-load order permits

The source provides a list of power-duration blocks,including transition energy
proxies and activated reserve. It does not authenticate their flight chronology.
The listed order is therefore a reference electrical load sequence. Permuting
fixed blocks does not recompute aircraft motion or establish a realizable route.

With constant coefficients,ambient-start temperature and nonnegative Joule
heat,adjacent exchange proves that ascending heat maximizes final temperature
and descending heat minimizes it. Starting at ambient also makes the ascending
full-order final temperature the attainable worst peak over every permutation.
The [written argument](../../../../successors/pack-load-history-v1/reference.md)
states those hypotheses explicitly. The minimum final temperature is not
claimed to minimize the peak.

For110cases on the20card,the listed peak meets330K while the worst-order peak
exceeds it. An example selected after capture is parent condition156,
missionw1-r20000-p85-v4,geometryg12. Its voltage and chemical-budget gates pass.
Its listed peak is enclosed by329.800434–329.800435K;its worst-order peak by
330.488814–330.488816K,outward rounded to six decimals. This is a model load-order
counterexample,not an observed temperature or a proposed flight sequence.

Nonambient initial states,entropic cooling,changing weather,temperature-dependent
resistance or altered power requests invalidate this particular peak proof.
No covariance or empirical uncertainty interval is inferred from permutations
or alternative cards of the same hypothetical asset.

## Numerical checks and remaining evidence

The primary uses exact square-root brackets,rational Taylor/geometric decay
bounds and carried outward temperature intervals. The independent implementation
imports no primary circuit/thermal code. It rebuilds all1884profiles with the
unchanged native evaluator,admits Decimal voltage proposals only after exact
quadratic signs,and uses alternating Taylor bounds and finer carried intervals.
Separate Decimal100histories lie inside the stored temperature enclosures.

All5652cases pass numerical verification,including2919typed no-branch outcomes.
The audit checks15340quadratic/Joule holds,46020thermal storage/rejection
identities and16398summary interval pairs. The width gates remain1e-5K,1e-6V
and0.01Wh. Both phases reproduce byte-for-byte in Python3.11and3.12,four exact
phase replays. Twenty-five focused controls pass per runtime;12specific complete
report corruptions are refused. Six new FND-01envelopes pass with18tamper refusals.
These checks qualify finite equations and coefficients,not physical confidence
or a formal proof-assistant theorem.

Native18-test suites pass in both runtimes. The original verifier audits103680
candidate evaluations,7488scheduled outcomes,accounting,frontiers,unsupported
regions and disjoint groups. The original candidate census was not regenerated
this turn. Its12existing FND envelopes/linked bundle and the parent continuous
pack table replay pass. All source protocols,earlier failures and first outcomes
remain unchanged,as recorded in the [verification receipt](pack-load-verification.json).

[PyBaMM's documented circuit](https://docs.pybamm.org/en/pybamm-v26.10.0.0/source/api/models/equivalent_circuit/thevenin.html)
and [thermal boundaries](https://docs.pybamm.org/en/pybamm-v26.10.0.0/source/examples/notebooks/models/thermal-models.html)
motivate separating voltage,terminal work and heat. They supply no fitted values
for this study,and PyBaMM was neither installed nor executed. No NASA-cell-to-pack
transfer,OCV/SOC calibration,polarization,reversible heat,cell hot spots,aging,
installed-cooler allocation,BMS cutoff or qualified aircraft load history follows.

Next evidence needs are traceable pack voltage/current/thermal data with rated
energy boundary,an identified cooling boundary and a justified mission chronology.
No new source export,fresh installation,hardware operation,publication or
recovered-laptop merge occurred. Storage Guard remains unsatisfied for large
operations;work used compact in-place evidence and existing stdlib runtimes.
Global feasibility remains insufficiently_modeled and the research goal active.
