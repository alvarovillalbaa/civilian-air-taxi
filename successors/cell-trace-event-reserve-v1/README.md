# Buffer energy available at string disconnection

This checkpoint study follows the 193 nominal 201-series witnesses
certified for immediate string loss with 10% opening buffer stock
and excluded with empty opening stock. It uses the same fixed
designs, admissible hold orders and measured LG M50 traces.
[Predecessor](../cell-trace-buffer-precharge-v1/README.md) ·
[Cell discharge data](https://pubmed.ncbi.nlm.nih.gov/33732821/)

At a registered checkpoint, one battery string drops out and a
fraction of the buffer's stored energy becomes unavailable for the
remainder of the mission. Subsequent charging still uses the installed
capacity. The model treats this as a one-time withdrawal from auxiliary
stock, with no change to the charge or output ratings. The retention
fraction applies to stock at the event, including any charging and
discharging between mission start and the event.

For each registered trace and hold order, let `A` be the maximum
reachable buffer stock with the intact source up to the event.
Let `B` be the minimum opening stock for the suffix run on the
reduced source. The minimum retained fraction is `B/A` when `B`
is positive and zero when `B` is zero. A larger state weakly
improves stock at every subsequent step under maximal admissible
charging and required discharging. The prefix and suffix must also
satisfy the local power and installed-capacity constraints. Those
constraints follow from the intact-stock feasibility certificate if
the event withdrawal does not increase the input power deficit.

The runner splits a cell at an interior event time and composes
signed stock bounds using the inherited conversion and rounding.
At a fixed-sign cell, stock is monotone. Where net power can change
sign, the cell bounds derive from pointwise constant flow envelopes.
The ratio lies between `B_low/A_high` and `B_high/A_low`. The case
threshold is the maximum across matched paths. Dividing the worst
requirement by the smallest stock across different paths would give
a looser bound. The all-checkpoints result also takes the maximum
across the six registered times. The independent audit reconstructs
the input integrals, forward clipped stock and backward requirements.

The result describes one bounded sensitivity of source availability.
The six times do not establish coverage between checkpoints. Real
switching, thermal response, current redistribution and the joint
failure behavior of installed equipment need separate evidence.
