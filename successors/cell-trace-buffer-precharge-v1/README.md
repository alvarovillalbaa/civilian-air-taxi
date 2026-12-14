# Opening buffer energy and the single-string availability margin

The [timing study](../cell-trace-string-timing-v1/README.md)
starts the buffer empty. This successor starts the same installed
buffer with a fraction of its usable capacity supplied before the
modeled mission by an external source. It reads the same measured
LG M50 discharge records through their EN-02 producer binding.
[Catenaro and Onori, galvanostatic discharge data](https://pmc.ncbi.nlm.nih.gov/articles/PMC7941039/)

For any one trace and allowed hold order, let `S(t)` denote the
cumulative signed stock change before applying capacity clipping.
Deficits divide by the discharge efficiency. Surpluses multiply
by the charge efficiency after the charge-power ceiling. If the
opening stock is `x` and capacity is `C`, the maximum reachable
stock at each time is the smaller of `x+S(t)` and
`C+S(t)-max(S(u) for u between 0 and t)`.

The greatest deficit from the opening sets the required opening
energy. The greatest drawdown from any earlier interval sets a
separate capacity requirement. The instantaneous power shortfall
sets the required output rating independently of opening stock.
These three bounds together characterize service for each trace.
Taking their maxima over the admitted traces and hold orders
gives the robust bounds for each fixed design.

The integration splits the inherited mesh at the event and keeps
outward-rounded bounds. A later loss leaves more available power
throughout the tape. A larger opening stock can be curtailed
at the capacity ceiling. These orderings make the reported
boundary an enclosure of the continuous event time. The audit
integrates in independent coordinates and checks the signed
flows and boundary endpoints. The 2,134 inherited cases that
serve from time zero with an empty buffer also serve in all
registered opening-stock arms.

The bound applies to the fixed nominal witness for each modeled
case and the same measured live-cell curves. A full buffer may
still be too small to carry a later drawdown or deliver its
required power. External charging losses, current redistribution
and transient and thermal effects require separate evidence.
