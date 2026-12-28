# Shear and root compliance in the air-taxi mass screen

Intersect existing certified battery-mass intervals with a static tip
deflection limit that includes circular-tube shear and rotation at the arm
root. Use the exact recorded coefficients of the prior flexural screen.
The added terms are parameterized by effective shear stiffness and root
rotational stiffness relative to the flexural rigidity. They are authored
sensitivity inputs for the three civil air-taxi concepts.
[Shear correction reference](https://doi.org/10.1115/1.3625046)

For a fixed concept, all three deflections grow linearly with gross mass.
The new condition therefore clips the upper battery-mass bound. Sufficient
inner intervals and necessary outer intervals from the electrical and thermal
study propagate through that intersection. Keep point contact, definite loss
and unresolved edge cases distinct.

Systems, load paths and mass inventories are the inherited hypothetical
fixtures. Static cantilever compliance leaves dynamic modes, joint
nonlinearity, anisotropic stiffness matrices, local buckling, fatigue and
the mass required for a joint with a given stiffness open.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run.py replay --freeze-sha256 <recorded-pin>
python3.12 -B audit.py
```

[Protocol](protocol.json) ·
[Findings](../../docs/results/2026/11-25/arm-compliance-findings.md) ·
[Verification](../../docs/results/2026/11-25/arm-compliance-verification.json)
