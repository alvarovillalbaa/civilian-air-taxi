# Model and interface

Last updated: 2026-11-05

AE-02 selects eVTOL for the detailed concept screen because the source names
eVTOL. This research choice resolves R1 without interpreting the ambiguous
word airship as eVTOL. A separate buoyancy lower bound retains the lighter-than-air
alternative; its envelope, mooring and wind-load problem needs a separate study.

`evaluate(mission, architecture, design, material, ablation='full')` accepts
SI-valued versioned JSON dictionaries. The CLI rejects unknown schemas, invalid
domains and nonfinite mission numbers. Catalog cards are hypothetical; their
values are sensitivity assumptions, with no empirical allowables or calibration.

Installed mass is a closed inventory: payload, pilot, avionics, cabin/gear,
battery, powertrain, rotors, wing/tilt system, ideal tube arms, joints, cooling,
maintenance access and redundancy allowance. Autonomous scenarios add 55 kg of
avionics and retain an assurance unknown. Each comparison uses four occupants
and the identical mission, payload, reserve, ambient and wind samples.

Hover uses ideal actuator-disk induced power divided by hypothetical figure of
merit 0.72 and electrical efficiency 0.92. Wing cruise uses weight times airspeed
divided by L/D, propeller and electrical efficiency. Rotor translation uses a
declared 0.8-hover-plus-parasite proxy. Transition is an energy penalty, never a
flight-dynamics model. Climb adds potential energy; descent gets no regeneration
credit. Nominal route excludes climb distance (conservative extra segment).
Reserve is 300 s cruise plus 5 km alternate plus 60 s hover, explicitly a research
scenario. It is not an EASA reserve determination. Stored energy is pack mass
times hypothetical Wh/kg, 0.8 usable fraction and health fraction.

Arms are ideal cantilevers under a 2.5g per-rotor tip load. Positive local beam
margins do not cover cabin/wing load paths, fatigue, joints, damage tolerance or
aeroelasticity. Joint knockdowns, joint mass and inspection access are explicit
illustrative provisions. All material density/modulus/strength inputs are authored
ranges. Circular rotor rings have 0.4 m adjacent disk separation; a separate wing
span check and CL<=1.2 screen are applied. Wing/rotor interference remains unknown.
Cooling is a steady rejection proxy at 330 K with ambient-dependent capacity;
it establishes no component temperature history or thermal safety.

`screen_status` is pass/fail/unsupported for these modeled constraints only.
`global_feasibility` always remains `insufficiently_modeled`. Unknown constraints
are attached to every result. Adverse wind outside the <=15 m/s domain, shifted
CG and lost propulsion channels return unsupported, including their costs and
denominators. Footprint is the ring diameter or wing span, not a vertiport design.

The finite grid includes three architectures, two materials, three pack masses,
two power ratings, two rotor radii and two walls. Every candidate and each of four
ablations is executed under the same missions. Mass-only and energy-only optimize
their named quantities; joint minimizes mass/3000 + energy/200000 + footprint/20.
These are stated stakeholder weights, not a universal ranking. Sequential first
fixes the lightest dry geometry/material/architecture then sizes battery/power.
The Pareto set minimizes modeled mass, required energy and footprint. All frontiers
retain unknowns and exclude modeled failures. Uncertainty re-evaluates selected
designs without re-optimizing them. Robust means passing the declared corners,
never a claim of flight feasibility.

Public numerical anchor: OpenConcept SimpleMotor's pinned nondefault example is
recomputed using the same electrical-rating convention. This is an independent
standard-library reimplementation of that analytical component case, not execution
of OpenMDAO/OpenConcept or reproduction of a complete aircraft example.
