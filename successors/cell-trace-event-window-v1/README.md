# Continuous buffer retention through 300 seconds

The [six-checkpoint study](../cell-trace-event-reserve-v1/README.md)
reports the fraction of stock needed immediately after a modeled
string disconnection. This successor encloses the same ratio for
every real-valued event time from zero to 300 seconds, keeping the
193 designs, trace and hold-order combinations, and the 10% initial
stock fixed.

On a constant-load interval, bound the intact and reduced signed
stock flow by constant rates derived from the archived discharge
traces. For intact stock, propagate its lower bound forward from
the left endpoint with the lower rate and backward from the right
endpoint with the upper rate. Keep the stronger line and clip to
the physical stock range. For required stock after the event,
propagate both endpoints in the opposite directions to get the
smaller upper line clipped below at zero. These scalar comparison
bounds incorporate saturation and empty required stock. Each
unclipped line is affine in event time.

The ratio of the two resulting stock bounds cannot have a strict
interior maximum on a segment where both lines are fixed. Check
their breakpoints and split at midpoints as necessary. Record
all extra split times and a lower witness from a matched path
and event time. The audit evaluates the same cover using a
literal stock walk and checks that no simultaneous strict
linear inequalities can violate the reported upper bound.

With intact stock at the event, retaining all stock is feasible
throughout the window. Moving disconnection later weakly raises
source power at every moment compared with disconnection at
zero, which was certified with 10% initial stock. The first
disconnection study provides the fixed power and capacity
checks. The added uncertainty is a one-time withdrawal from
auxiliary stock. No physical outage or flight is represented.
