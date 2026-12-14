# Continuous pack mass with electrical loss and heating

Last updated: 2026-11-21

This successor resolves all 5,652 combinations of the 1,884 parent dry-concept
intervals and three authored resistance cards. There are 261 certified mass
windows on the 20 ohm*kg card, covering 69 of the 144 original synthetic
missions. The remaining 5,391 combinations have continuous exclusions; the
40/80 cards have no compatible mass under these hypotheses.

Read [protocol](protocol.json), [derivation](reference.md),
[study](results/study.json), [independent audit](results/audit.json),
[findings](../../docs/results/2026/11-21/pack-loss-findings.md) and
[verification](../../docs/results/2026/11-21/pack-loss-verification.json).
The new source profiles extend the collected binary64 coefficients in real
arithmetic. They reproduce native witness powers to within 2e-12 relative,
but are not bitwise old fixed-mass profiles or new independent specimens.
All prior outcomes remain unchanged.

Specific demand, chemical draw and the maximum thermal peak over all load
permutations have convex sublevel sets in sqrt(gross mass). Sufficient inner
endpoints and necessary supporting half-lines certify complete intervals.
Each boundary's outer-to-inner battery-mass gap is at most 1e-4kg. This is a
numerical proof width, not calibrated mass uncertainty or a global design
objective optimum. All 5,028 parent noninterval conditions remain excluded
by their earlier evidence.

The independent reader uses finer direct polynomial root signs, a different
square-root admission, alternating exponential bounds and reverse thermal
weights. It checks selected proof certificates rather than independently
rerunning the optimizer's query history. A separate presentation readback
checks every inherited native interval inclusion and all CSV fields. Both
readers share the written convex derivation and exact declared coefficients.

From the owner repository, with Python3.11+:

```sh
python3.11 -B -m unittest discover -s successors/continuous-pack-loss-v1/tests/unit
python3.11 -B tools/analyze_pack_loss.py --check
python3.12 -B tools/check_pack_loss.py negative --check
```

Exact study/audit replay pins are in
`docs/results/2026/11-21/pack-loss-pins.json`. FND validation uses the existing
compatible `research-contracts` environment read-only, without an install.

The chemical-energy mapping and constant OCV/resistance/thermal coefficients
remain authored counterfactuals. G=m*g is not an identified installed cooler;
changing mass does not establish the cooling area, mass or electrical resource
needed to realize it. Load permutations are not flight schedules. No physical
pack, aircraft feasibility, cutoff delivery, certification, hardware operation,
publication or recovered-laptop merge is established.
