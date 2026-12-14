# Fixed battery witnesses: circuit loss and load-order heating

This extends the [source model](../../docs/references/model.md) and
[continuous-pack study](../continuous-pack-v1/README.md) at every unchanged
stored witness mass. It never resizes the aircraft or reselects a design.
All inputs remain hypothetical. The materialized source entries are interval
power requests,including energy proxies and activated reserve blocks;their
listed order is not an authenticated flight chronology.

[PyBaMM26.10.0 Thevenin documentation](https://docs.pybamm.org/en/pybamm-v26.10.0.0/source/api/models/equivalent_circuit/thevenin.html)
describes OCV,resistance/RC components,power-driven current and lumped thermal
models. Its [thermal reference](https://docs.pybamm.org/en/pybamm-v26.10.0.0/source/examples/notebooks/models/thermal-models.html)
also describes heat sources beyond Ohmic loss. Both were read2026-11-19;
they motivate separate terminal work and heat,not our parameter values.
No PyBaMM code,fit or simulation is imported. Our constant-OCV resistor and
single temperature omit polarization,reversible heat,temperature-dependent
resistance,ageing and electrochemical dynamics.

## Fixed-power branch and chemical bookkeeping

For massm,constant OCVU andR=r/m,let p=P/m andi=I/m. The stable low-current
branch satisfies p=(U-r*i)*i. Its discriminantD=U^2-4*r*p must be positive.
Then V=(U+sqrt(D))/2 andi=p/V. AtD<=0 no strict stable branch exists.
The report retains the first active failing hold and withholds a full history.
Zero-duration blocks draw no energy and impose no electrical peak demand.

On an admitted branch,U*I=P+I^2*R. Chemical draw is integral(U*I dt),terminal
work integral(P dt),and Joule heat integral(I^2*R dt). All three are invariant
to permuting these fixed holds because U,R and durations are unchanged.
The numerical source usableWh becomes an ideal-OCV chemical budget only in
this declared counterfactual. A measured terminal Wh/kg rating could already
include loss;adding I^2R to such a rating without identification can double
count it. No real rated-energy decomposition is claimed here.

The voltage280V and temperature330K cutoffs are authored hypotheses,not
chemistry allowables or source acceptance limits. The new conductance is not
allocated from the native installed cooler. No cooling mass,installation or
power is silently added to the source aircraft inventory.

If voltage or chemical budget fails,the continued full-request thermal
calculation is diagnostic only. It is not a delivered trajectory after a real
cutoff. A joint pass requires every new gate,while global aircraft feasibility
stays insufficiently_modeled. LosslessR=0 is an exposed arithmetic control,
not an extra registered resistance card or a physical battery.

## Exact held-temperature map

For C=m*c,G=m*g,constant ambientTa and theta=T-Ta:

```
c*theta' = r*i^2-g*theta
theta_next = exp(-g*dt/c)*theta + (1-exp(-g*dt/c))*r*i^2/g.
```

Each hold is monotone toward its equilibrium,so continuous extrema occur at
hold boundaries. Initialtheta=0 means the initial pack is at ambient. This
is a uniform-temperature RC proxy;it does not establish cell hot spots.
The heat is nonnegative and increases withp on the selected branch.

For two holds a,b with thermal equilibriaqa/g,qb/g and decay factorsEa,Eb,
their final-temperature difference is

```
theta_ab-theta_ba = (qb-qa)/g*(1-Ea)*(1-Eb).
```

Thus adjacent exchanges show ascending heat maximizes final temperature and
descending heat minimizes it over every permutation,even with unequal durations.
Sorting terminal P is equivalent here because Joule heat is monotone inP.

There is a stronger peak result under the registered initial condition. Any
permutation peak occurs at an endpoint of some prefix. Prepend its omitted
holds before that prefix. Nonnegative heat keeps the added initialtheta>=0,
and the positive thermal map cannot lower the original prefix's finaltheta.
This complete permutation ends at a temperature at least as high as that peak.
Its final temperature cannot exceed the ascending full permutation's final
temperature. Ascending heat starting fromtheta=0 heats monotonically and
attains its own peak at the end. Therefore its final value is the exact worst
peak over all permutations of these electrical holds.

This is not a claim that all permutations are flight paths. It is a conservative
load-order envelope conditional on fixed nonnegative heat,ambient,c,g and
initial ambient state. Entropic cooling,time-varying coefficients,preheated
states or power reoptimization invalidate these hypotheses. The descending
final-temperature minimum is not asserted to minimize peak temperature.

## Numerical certificate and worked control

The primary uses exact dyadic square-root brackets and rational Taylor/geometric
decay bounds,carrying outward temperature intervals at every hold. Compact
integer summaries encode bounds,not midpoint temperatures. The independent
implementation constructs terminal-voltage brackets from a Decimal proposal
but admits them only after exact quadratic sign checks. It uses independent
alternating Taylor bounds,finer carried intervals and Decimal100histories.
Agreement qualifies finite equations and coefficients,not physical uncertainty.

For example,U=10V,r=1ohm*kg andp=16W/kg give V=8V,i=2A/kg and4W/kg of
Joule heat. Chemical power20W/kg equals terminal16plus heat4. At c=100J/kg/K,
g=1W/kg/K,the100smap is theta_next=exp(-1)*theta+4*(1-exp(-1)). These are
transparent T2controls,not a registered aircraft or measured cell.

All1884source fixed witnesses and all3resistance cards remain in the matrix.
The5028noninterval source conditions are not promoted. No continuous new mass
window,updated historical optimum,new physical observation,component-transfer
qualification,flight schedule,served-power control or operating authority follows.
