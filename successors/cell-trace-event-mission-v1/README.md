# Continuous buffer-stock retention through mission completion

The [previous proof](../cell-trace-event-window-v1/README.md)
covered every disconnection time in the first 300 s for the
193 fixed designs that require initial buffer stock. This successor
extends the same one-string disconnection and fractional stock
withdrawal through the end of each original mission ledger.
The installed buffer, 10% opening stock, load sequence family and
discharge traces stay fixed.

Reuse the audited 0–300 s enclosure. Certify the closed intervals
300–600 s, 600–900 s and 900 s to mission completion separately.
At completion the required suffix stock is zero. Within each
interval use both endpoint stock enclosures and the signed flow
limits to bracket the ratio of required suffix stock to intact
stock available immediately before the event. The upper proof
covers all times. Attaining probes supply lower bounds and
subdivision refines intervals that are too wide.

The cumulative enclosure takes the maximum of the earlier
intervals' lower endpoints and of their upper endpoints. A late
lower witness above the verified early upper endpoint proves a
strict increase. A late upper endpoint below the early lower
endpoint confines the global maximum to the first 300 s. Any
remaining overlap is kept.

The independent audit rebuilds the full stock walks, verifies
the completion endpoint, reconstructs the late interval partitions
and checks the strict affine exclusion on each leaf. It binds the
early proof to the same cases and recomputes the cumulative
classifications. These results concern modeled electrical support
in the retained ledgers. Physical protection, thermal response
and aircraft qualification require independent evidence.
