"""Continuous mass brackets for power available from fixed-current traces."""

from bisect import bisect_left, bisect_right
from fractions import Fraction as Q
from itertools import accumulate, combinations
from math import ceil, floor, isqrt


class Waveform:
    def __init__(self, trace, mass, offset, cutoff):
        start = trace[0][0]
        self.times = tuple(t - start for t, _, _ in trace)
        self.voltage = tuple(v + offset for _, v, _ in trace)
        self.current_per_kg = tuple(i / mass for _, _, i in trace)
        self.powers = tuple(v * i for v, i in zip(self.voltage, self.current_per_kg))
        self.block = 32
        self.minima = tuple(min(self.powers[i:i + self.block]) for i in range(0, len(trace), self.block))
        crossing = next((i for i, v in enumerate(self.voltage) if v <= cutoff), None)
        if crossing is None:
            self.limit = self.times[-1]
        elif crossing == 0:
            self.limit = Q(0)
        else:
            v0, v1 = self.voltage[crossing - 1:crossing + 1]
            t0, t1 = self.times[crossing - 1:crossing + 1]
            self.limit = t0 + (t1 - t0) * (cutoff - v0) / (v1 - v0)

    def power(self, time):
        i = bisect_left(self.times, time)
        if self.times[i] == time:
            return self.powers[i]
        w = (time - self.times[i - 1]) / (self.times[i] - self.times[i - 1])
        v = (1 - w) * self.voltage[i - 1] + w * self.voltage[i]
        a = (1 - w) * self.current_per_kg[i - 1] + w * self.current_per_kg[i]
        return v * a

    def interval_minimum(self, left, right):
        first, last = bisect_right(self.times, left), bisect_left(self.times, right)
        value = min(self.power(left), self.power(right))
        start, end = (first + self.block - 1) // self.block, last // self.block
        if start >= end:
            return min(value, *self.powers[first:last]) if first < last else value
        return min(value, *self.powers[first:start * self.block], *self.minima[start:end],
                   *self.powers[end * self.block:last])


def phase_support(durations, every_order):
    if not every_order:
        nodes = list(accumulate(durations, initial=Q(0)))
        return [[interval] for interval in zip(nodes, nodes[1:])]
    domains = []
    for index, duration in enumerate(durations):
        starts = {Q(0)}
        for other, elapsed in enumerate(durations):
            if other != index:
                starts |= {t + elapsed for t in starts}
        merged = []
        for start in sorted(starts):
            end = start + duration
            if merged and start <= merged[-1][1]:
                merged[-1][1] = end
            else:
                merged.append([start, end])
        domains.append(merged)
    return domains


def specific_caps(wave, horizon, domains):
    if horizon > wave.limit:
        return None
    return tuple(min(wave.interval_minimum(a, b) for a, b in phase) for phase in domains)


def root_ticks(value, scale):
    """Enclose the square root of a positive rational with scaled integers."""
    value *= scale**2
    below = isqrt(value.numerator // value.denominator)
    return below, below + (below**2 != value)


def witness(select, dry, curves, caps, scale):
    floating = [(float(a), float(b), float(c), float(cap)) for (a, b, c), cap in zip(curves, caps, strict=True)]
    dry = float(dry)

    def objective(tick):
        s = tick / scale
        return max(((a*s+b)*s*s+c)/cap for a, b, c, cap in floating) / (s*s-dry)

    lo, hi = select
    while hi - lo > 3:
        split = (hi - lo) // 3
        u, v = lo + split, hi - split
        if objective(u) <= objective(v):
            hi = v
        else:
            lo = u
    return min(range(lo, hi + 1), key=objective)


def bracket(dry, curves, caps, inside, outside, root_scale, fraction_scale):
    """Find an achievable fraction and upper-bound the continuous maximum."""
    x_tick = witness(inside, dry, curves, caps, root_scale)
    x = Q(x_tick, root_scale)
    mass = x*x - dry
    lines = []
    for (a, b, c), cap in zip(curves, caps, strict=True):
        p = ((a*x+b)*x*x+c) / cap
        slope = ((3*a*x*x+2*b*x) / cap * mass - 2*x*p) / mass**2
        lines.append((p / mass, slope))
    lo, hi = (Q(t - x_tick, root_scale) for t in outside)
    probes = [lo, hi]
    for (a, b), (c, d) in combinations(lines, 2):
        if b != d:
            y = (c - a) / (b - d)
            if lo < y < hi:
                probes.append(y)
    min_dual = min(max(a + y*b for a, b in lines) for y in probes)
    sufficient = min(Q(1), 1 / max(a for a, _ in lines))
    necessary = min(Q(1), 1/min_dual) if min_dual > 0 else Q(1)
    return floor(fraction_scale * sufficient), ceil(fraction_scale * necessary), x_tick
