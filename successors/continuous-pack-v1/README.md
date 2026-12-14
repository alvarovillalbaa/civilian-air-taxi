# Continuous battery sizing v1

This successor resolves one coordinate of the native AE-02 concept model:
battery mass with fixed architecture, material, power rating, rotor geometry
and wall thickness. It reuses all 144 exposed main missions and 48 dry concepts.
The [protocol](protocol.json) fixes 6,912 conditions and 20,736 original grid
points before capture. The [derivation](reference.md) explains energy-root
brackets, critical usable specific energy and the other monotone constraints.

The primary solver uses integer signs; the separate audit reconstructs primitive
equations with Decimal80 and root certificates with direct rational arithmetic.
It does not import the solver. Both share the written physical derivation.
All continuous interior witnesses must also pass the unchanged native evaluator.
This is numerical/model evidence, not independent physical validation.

From the repository root, in an existing Python 3.11+ runtime:

```sh
python3 -B -m unittest discover -s successors/continuous-pack-v1/tests
python3 -B successors/continuous-pack-v1/study.py replay-study
python3 -B successors/continuous-pack-v1/study.py replay-audit
```

`freeze`, `capture` and `audit` write first artifacts exclusively; they are not
replay commands. The [freeze](freeze.json) binds the new computation and original
source/input boundary. The [primary study](results/study.json) and
[independent audit](results/audit.json) retain all conditions. A future scientific
change requires a new version and deviation, preserving first outcomes.

Intervals describe the real extension of collected binary coefficients, not
bit-exact API classification at every rounded boundary. Native point agreement
and interior witnesses are reported separately. No historical optimization or
selection is overwritten, and no global objective optimum is claimed.

Every candidate still has global feasibility `insufficiently_modeled`. Unknown
transition, fatigue, fault behavior, full load paths, aerodynamic interactions
and physical pack/structure/thermal calibration remain unresolved. Battery
specific energy, constant efficiency and all structural values remain invented
sensitivity assumptions. No newly held-out observation or aircraft operation is
introduced. Current-source export/fresh installation remain storage-gated.
