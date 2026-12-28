# Refine the wider disconnection-time brackets

The [first timing study](../cell-trace-string-timing-v1/README.md)
enclosed 343 of 361 new thresholds within one second. Reopen the
18 wider brackets. Use a one-second integration mesh to tighten
the stock bounds, and test event times at tenths of a second
inside each inherited bracket. This refinement uses the same fixed
designs and was registered after examining the first timing result.
The earlier feasibility and exclusion certificates remain available
as the outer brackets. The model still describes source availability
with unchanged live-cell traces.

Run `run_refinement.py seal`, `capture`, `replay` or `audit`, using
`--producer-root` and the recorded SHA-256 pins for the chosen action.
