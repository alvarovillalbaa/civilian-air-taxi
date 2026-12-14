# Measured cell traces against authored air-taxi loads

Intersect the primary static-compliance mass windows with the
specific terminal power observed on the EN-02 Stanford curves.
Use the same three cell models, two chamber settings, two fixed
rates and six specimens per model. The producer owns the pinned
trace extract, voltage requirements and ±25 mV sensitivity. AE-02
owns the unchanged hypothetical power ledger and mass intervals.
[EN-02 study](../../../storage-density/successors/stanford-power-floor-v1/README.md) ·
[AE-02 mass windows](../arm-compliance-v1/README.md) ·
[Original measurements](https://doi.org/10.17632/kxsbr4x3j2.2)

Start the discharge and the synthetic ledger together. The diagnostic
uses ideal delivery of terminal output and allows excess output to be
shunted so the measured fixed-current trace can be maintained.
Four fifths of installed battery mass are assigned to cells using the
listed model mass. Keep the cell-rate choice fixed for the whole ledger.
The trace must reach the end of the ledger through 3.0 V under the
chosen modeled voltage offset. No terminal output is assumed beyond
the observed record or after the first voltage touch. A zero-duration
ledger entry uses no service.

Compare the native listed order with all permutations of its nonempty
holds as an order sensitivity. For each hold and order, use the minimum
cell terminal power per listed cell mass on that interval. For every
order it suffices to examine start times given by all subset sums of
the other hold durations. Take the minimum over the corresponding
intervals. With positive voltage and current, their affine product has
no interior minimum below both endpoints. Evaluate every enclosed
sample and both interpolated endpoints.

At the pessimistic endpoint, one mass and one rate must work for all
six specimens at minus 25 mV. The optimistic endpoint may choose any
one specimen and one rate at plus 25 mV. The same offsets apply
throughout any trace. Endpoint tests cover all intervening constant
offsets by monotonicity. The two populations are descriptive extremal
comparators over the archived specimens and the chosen perturbation.

Let s be the square root of gross aircraft mass, d the dry mass,
and c_j the usable specific power for hold j multiplied by the cell
mass fraction. Define F(s) as the maximum over holds of
`(a_j*s^3 + b_j*s^2 + k_j)/(c_j*(s^2-d))`.
The supported demand fraction at fixed s is the smaller of 1 and
1/F(s). The native power-per-mass functions are convex on s greater
than sqrt(d). An exact evaluation at a rational mass witness inside the
inherited inner interval gives a sufficient fraction. For an upper
bound, exact tangent lines lower-bound F throughout the inherited
outer interval. Their maximum is piecewise affine, so its minimum
is attained at an endpoint or a line crossing. A float search locates
a witness. All recorded bounds use rational arithmetic and outward
rounding to 0.01 percentage points.

The fraction scales all modeled loads while preserving hold durations.
It is a power shortfall diagnostic at a fixed synthetic design, and
does not imply a shorter route would be flown at that fraction.
Experimental cell temperatures are independent chamber scenarios.
The counterfactual ideal-shunt ledger tests observed fixed-rate
trajectories. Constant-power delivery, alternating rates, current sharing,
calendar or cycle aging, pack cooling and aircraft integration remain
unverified. The original synthetic exclusions stay authoritative for
the original model. No cross-repository software imports are required.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run.py replay --producer-root /path/to/storage-density --freeze-sha256 <pin>
python3.12 -B audit.py --producer-root /path/to/storage-density --freeze-sha256 <pin>
```

[Findings](../../docs/results/2026/11-26/cell-trace-mission-findings.md) ·
[Verification](../../docs/results/2026/11-26/cell-trace-mission-verification.json)
