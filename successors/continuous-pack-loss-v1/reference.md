# Continuous mass with resistive loss and heating

Last updated: 2026-11-21

The parent [continuous sizing model](../continuous-pack-v1/reference.md) fixes
dry structure, propulsion, cooling and every mission. The
[fixed-load model](../pack-load-history-v1/reference.md) adds an authored
constant-OCV resistor and ambient-start lumped temperature. Here battery mass
alone varies. All physical unknowns remain; this is a mathematical extension
of exposed hypothetical coefficients, not a measured battery model.

## Specific demand and convexity

Let d>0 be fixed dry mass, m>0 battery mass and s=sqrt(d+m). Each active held
power is P(s)=a*s^3+b*s^2+c, with nonnegative coefficients. Its demand per
battery mass is

```
p(s) = P(s)/(s^2-d)
     = a*s+b+(a*d*s+b*d+c)/(s^2-d).
```

This function is convex on s>sqrt(d). For k=sqrt(d), s/(s^2-d) is half the
sum of 1/(s-k) and 1/(s+k); both are convex there. Also 1/(s^2-d) has positive
second derivative 2*(3*s^2+d)/(s^2-d)^3. Nonnegative sums preserve convexity.
The exact first derivative used by the primary implementation is

```
p' = (a*s^4-3*a*d*s^2-2*(b*d+c)*s)/(s^2-d)^2.
```

U=400V and r=20/40/80 ohm*kg remain the parent's authored cards. With R=r/m,
strict low-current-branch stability requires D=U^2-4*r*p>0. Requiring terminal
voltage at least Vmin=280V is equivalent to p<=Vmin*(U-Vmin)/r. Because
Vmin>U/2, this voltage constraint is strictly inside the stable branch.
It becomes the exact cubic inequality

```
a*s^3+(b-p_limit)*s^2+c+p_limit*d <= 0.
```

The a=0 case is a direct quadratic lower bound. The a>0 case reuses the
unchanged parent's exact cubic root signs. Inner root endpoints guarantee
the voltage constraint; outer endpoints contain every solution. They are
intersected with the original native inner/outer bounds. An empty outer
intersection excludes every mass for that dry concept. A subgrid tangency
retains an unresolved outer interval rather than inventing positive width.

## Chemical energy and worst-order temperature

Chemical power per battery mass on this branch is

```
f(p) = U*(U-sqrt(U^2-4*r*p))/(2*r)
q(p) = f(p)-p.
```

Here f'(p)=U/sqrt(D)>=1 and f''(p)>0, so both f and nonnegative Joule heat q
are nondecreasing convex. Consequently the chemical draw per kg,
sum(dt*f(p))/3600, is convex in s. Its budget is the source numerical usable
Wh/kg only in the same explicit counterfactual as the fixed-load parent.
There is no new interpretation of a measured terminal-energy rating.

For any fixed hold permutation, the final excess temperature is a sum of q
with nonnegative weights determined solely by dt,c and g. It is convex in s.
The parent's ambient-start exchange/prefix proof makes the ascending-power
permutation's final value the exact maximum peak over all permutations.
Thus this worst peak is the pointwise maximum of finitely many convex
functions and is itself convex. This does not make those permutations flight
paths. At a power crossing, a chosen ascending order is one active convex
branch; its derivative supplies a valid supporting line even when the
maximum is nondifferentiable.

Both normalized margins (chemical/budget minus one and theta/headroom minus
one) have convex sublevel sets. Their intersection with the native/voltage
interval is therefore an interval, possibly empty or a singleton. Since
m=s^2-d increases strictly, its image is also an interval of battery masses.
Two sufficient endpoints certify every intermediate mass. A collection of
necessary supporting half-lines can exclude the entire interval.

## Outward certificates and stopping

For a differentiable convex branch with value enclosure[L,H] and derivative
enclosure[l,h] at x, choose a stored dyadic slope a. On a fixed base interval,
let R=max(abs(endpoint-x)) and e=max(abs(a-l),abs(a-h)). Then

```
g(s) >= L+a*(s-x)-e*R.
```

Rounding its intercept down retains a global affine minorant. A feasible
point must satisfy every such line<=0. Necessary lower bounds are rounded
down and upper bounds up on the registered s grid. Only the active left and
right lines need be retained; if they are disjoint, no hidden grid point or
continuous mass can repair the declared constraints. A positive constant
line is also a complete exclusion proof.

Primary search uses midpoint supporting cuts, then both boundary gaps around
sufficient inner endpoints. The search cap is not a scientific classifier:
valid partial intervals or unresolved outer sets remain when it stops.
`INTERVAL_CERTIFIED` means both outer-to-inner battery-mass gaps are at most
1e-4kg. It is not a global design optimum, exact root, physical mass tolerance
or full aircraft feasibility. Original 5028 noninterval source cases remain
excluded by their parent evidence; no discarded condition becomes a pass.

## Sources and proof limits

The [PyBaMM26.10.0 Thevenin reference](https://docs.pybamm.org/en/pybamm-v26.10.0.0/source/api/models/equivalent_circuit/thevenin.html)
was read2026-11-21. Its resistor/RC/thermal and power-driven components give
context, not our parameter values, calibration or validation. No PyBaMM code
is installed or executed. Polarization, entropy, ageing, inventory-dependent
OCV and temperature-dependent resistance remain omitted.

[Boyd and Vandenberghe, Convex Optimization](https://web.stanford.edu/~boyd/cvxbook/bv_cvxbook.pdf),
sections3.1.3 and3.2.1/3.2.3/3.2.4 (printed pages69–70,79–81,83–84), were read
for first-order global underestimators, weighted sums, maxima and composition.
The pack-specific application above is a local derivation, with no novelty
or formal-proof-checker claim. Independent arithmetic shares that written
derivation and the declared binary coefficients. It does not establish
independence from the physical model or authenticate a flight chronology.
