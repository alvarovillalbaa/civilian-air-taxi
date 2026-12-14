"""First surface contact with the source's independent endpoint errors."""

from fractions import Fraction as Q
from itertools import pairwise


def surface_limit(trace, budget, shift):
    initial = trace[0][3]
    start = trace[0][0]
    rise = [Q(0), *(row[3] - initial + shift for row in trace[1:])]
    for j, (a,b) in enumerate(pairwise(rise)):
        if b >= budget:
            t0, t1 = trace[j][0], trace[j+1][0]
            return t0-start+(t1-t0)*(budget-a)/(b-a)
    return trace[-1][0]-start
