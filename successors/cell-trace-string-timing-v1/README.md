# Timing of a single-string disconnection in the trace model

Use the 201-series, 50 Wh/kg and 2,000 W/kg nominal witnesses from
the [common-series study](../cell-trace-common-series-v1/README.md).
Each witness fixes the installed count, buffer mass, initial empty
buffer, voltage screen, trace selection and load target. The 2,134
witnesses that pass with the string missing at the start also pass
at any later disconnection. For the other 361 nominal witnesses,
enclose the earliest admissible disconnection over the continuous
mission clock, using tests at one-second points and the exact end.

Before the event, all installed strings follow the registered cell
profile. After the event, one string contributes zero and retains
its mass. Each live cell follows the same fixed-current discharge
trace. The model permits surplus to be shunted. Moving the event
later raises available source pointwise, so feasible service persists
at later times. Certificate intervals use this ordering. At the event
take the post-disconnection power as the right limit. The exact end
is after the last modeled service instant.

Split the inherited ten-second stock cells at the event time. For
each trace and permitted hold order, compute a signed stock-enclosure
tape, with the model's charge and discharge efficiencies and charging
limit. Keep the total change, minimum and maximum prefix, and largest
drawdown for each prefix and suffix. To join two summaries, translate
the right prefixes by the left total and include the drawdown from the
largest left prefix to the smallest right prefix. Thus only the cell
containing the event needs resampling. Check the exact minimum power
on every interval for output-converter sufficiency. Unknown rounded
stock decisions remain open between the last proven failure and first
proven feasible time. Brackets are for this fixed nominal witness.

Disconnection time is a source-availability sensitivity. Current
redistribution, protection transients, temperature after isolation,
operational contingency controls and aircraft feasibility remain open.
[Measured LG M50 discharges](https://doi.org/10.17632/kxsbr4x3j2.2)

Run `run_timing.py seal`, `capture` or `replay`, using the required
`--producer-root` and recorded SHA-256 pins. `audit_timing.py` verifies
the bracket endpoints with source integration in separate coordinates.
