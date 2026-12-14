# Continuous battery mass under the native AE-02 equations

The authoritative equations are the unchanged `src/civilian_air_taxi/model.py`,
the main mission file and catalog. This successor changes only battery mass to
a continuous coordinate. Power rating, cooling mass, rotor geometry, materials,
mission, reserve and all other assumptions stay fixed. No component is resized
in response to the new battery mass. All inputs remain hypothetical.

Let `d>0` be the sum of nonbattery inventory, `b>=0` battery mass, and `x=d+b`
gross mass in kg. In the native model every nonzero-duration segment power is
`a*x^(3/2)+c*x+e`, with nonnegative coefficients. Summing durations gives required
energy `E(x)=alpha*x^(3/2)+beta*x+gamma` in Wh, with `alpha>0`. Available energy
is `u*b`, where `u=pack_Wh_kg*0.8*pack_health`. The energy surplus

`F(x)=u*(x-d)-alpha*x^(3/2)-beta*x-gamma`

is strictly concave. It is negative at zero battery and at sufficiently large
mass. If `u<=beta`, no battery mass can meet energy. Otherwise its stationary
point is `sqrt(x*)=2*(u-beta)/(3*alpha)`. A negative maximum gives an empty set;
a zero maximum gives one tangent point; a positive maximum gives a closed,
bounded interval. A large enough battery therefore fails even the energy screen
in this fixed-geometry model. This is an algebraic result, not a measured limit.

Put `s=sqrt(x)`. The surplus is a cubic. After collecting binary coefficients,
integer polynomial signs can certify brackets without floating-point sign tests.
Every finite endpoint is enclosed on a grid `s=n/2^32`. Report inner and outer
intervals; do not call an unresolved intersection feasible. Zero battery remains
excluded by the original API and is never a witness.

Minimizing `E(x)/(x-d)` gives the critical specific energy. Its unique positive
stationary root satisfies

`alpha*s^3-3*alpha*d*s-2*beta*d-2*gamma=0`.

At that root, `u_critical=beta+(3/2)*alpha*s`. In the hover-only control
`beta=gamma=0`, critical gross mass is `3*d` and battery mass is `2*d`.
These thresholds ignore the other constraints and are necessary energy conditions.

Stress, deflection, cruise lift and the 4,000 kg gross-mass limit are upper bounds
in gross mass. Peak power and steady cooling impose upper bounds on every active
segment's monotone power. Footprint and unsupported mission fields are fixed
exclusions. Intersecting these bounds with the energy interval therefore resolves
all native full-model screens for this one continuous coordinate. It does not
resolve the native unknown constraints or optimize other design coordinates.

The certificates cover the real extension of collected coefficients. Native
binary operations can differ at a boundary: all old grid points are checked
against the unchanged evaluator, interior witnesses must pass it, and numeric
reconstruction error is measured. No bit-exact claim about every floating-point
API input or metrology uncertainty interval is made.

For context, NASA's [NDARC Theory Appendix 3, Release 1.7 (December 2012)](https://rotorcraft.arc.nasa.gov/Publications/files/NASA%20TP-2009-215402-app3.pdf)
describes momentum-based inflow in section 11-4 and separates induced and profile
power in section 11-5. The inspected sections support the distinction between
ideal induced power and a complete rotor model. This study retains the native
aggregate figure of merit and translation/transition proxies; it neither runs
NDARC nor adds its rotor-interference, profile-power or flight-dynamics models.
