# Exact zero-retention decisions in the final reserve window

The [complete mission study](../cell-trace-event-mission-v1/README.md)
leaves five late zero-retention decisions open in the conservative
stock enclosures. Its calibrated domain, inputs and first outcomes
are retained. This successor answers only whether **every**
disconnection from 900 s through completion can start with zero
buffer stock. The case and path roster stays fixed.

The criterion is exact in the declared model. If the reduced source
power meets demand throughout every positive-duration remainder of
every hold, zero available energy is sufficient. With a strict
negative power margin inside a hold, an event can begin with zero
stock during a negative-flow interval. Continuity within the hold
then forces a positive energy deficit before stock can recover.
An isolated terminal instant has zero duration and is handled by
the adjacent hold's one-sided limit. The earlier capacity and
discharge-rating proofs remain applicable under the same fixed design.

The producer checks the exact minimum terminal power of the
piecewise-affine voltage and current product on each clipped hold.
The audit reconstructs the hold order and exact minimum separately
from the pinned traces. These are modeled reserve decisions for one
permanent string loss. The proof does not change any fractional
retention enclosure or establish physical current redistribution.
