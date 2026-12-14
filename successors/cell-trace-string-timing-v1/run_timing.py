"""Enclose the first admissible disconnection time for fixed nominal packs."""

from bisect import bisect_right
from collections import Counter
from fractions import Fraction as Q
from itertools import product
from math import ceil, floor
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
sys.path.insert(0, str(HERE.with_name("cell-trace-common-series-v1")))
import run_common as prior
from run_common import TICKS, allocation, arguments, digest, encode, ideal, read, require, save
from run_resources import flow_bounds, measurements

RECEIPT = OWNER / "docs/results/2026/11-28/cell-trace-common-series-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
METHOD = ("README.md", "protocol.json", "run_timing.py", "audit_timing.py")
ZERO = (0, 0, 0, 0)


def bind(producer):
    plan = read(HERE / "protocol.json")
    require(plan["timing_step_s"] == 1 and plan["flow_units_per_SI"] == 1000,
            "registered one-second probes and millijoule bounds")
    require(digest(RECEIPT) == plan["parent_receipt_sha256"], "pinned common-series receipt")
    receipt = read(RECEIPT)
    require(receipt["status"] == "PASS" and all(digest(OWNER / p) == h for p, h in receipt["files_sha256"].items()),
            "unchanged first common-series study")
    inputs, inherited = prior.bind(producer)
    saved = prior.recorded(prior.admit(inherited, receipt["freeze_sha256"]), receipt["study_sha256"])
    marker = {"study": plan["study"], "parent_study_sha256": receipt["study_sha256"],
              "files_sha256": {name: digest(HERE / name) for name in METHOD}}
    return plan, inputs, saved, marker


def panels(plan, inputs, saved, counts):
    series = str(plan["fixed_series"])
    for (key, _, physics), (record, old) in zip(prior.contexts(inputs), saved["rows"], strict=True):
        require(key == record, "same frozen mission comparison")
        counts["registered"] += 1
        if physics is None:
            continue
        counts["eligible"] += 1
        design, outage = old["options"][series]["ratings"][plan["rating"]]
        if design["status"] != "feasible":
            continue
        counts["nominal_certified"] += 1
        if outage["status"] == "feasible":
            require(design["witness"] == outage["witness"] and design["from_offline_witness"], "matched early outage design")
            counts["initially_certified"] += 1
            continue
        counts["recomputed"] += 1
        yield key, physics, design["witness"], outage["status"]


def single(value):
    return value, min(0, value), max(0, value), max(0, -value)


def join(left, right):
    a, minimum, maximum, drop = left
    b, rmin, rmax, rdrop = right
    return a + b, min(minimum, a + rmin), max(maximum, a + rmax), max(drop, rdrop, maximum - a - rmin)


def append(left, right):
    a, b, p = left
    x, y, q = right
    return join(a, x), join(b, y), max(p, q)


EMPTY = ZERO, ZERO, Q(0)


class Path:
    def __init__(self, wave, offset, slots, full, reduced, cell, demand, charging, units):
        self.wave, self.offset, self.slots = wave, offset, slots
        self.full, self.reduced, self.cell = full, reduced, cell
        self.demand, self.charging, self.units = demand, charging, units
        self.ends = [b for _, _, b in slots]
        self.prefix = [EMPTY]
        self.suffix = [EMPTY]
        for j, a, b in slots:
            self.prefix.append(append(self.prefix[-1], self.one(j, a, b, full)))
        for j, a, b in reversed(slots):
            self.suffix.append(append(self.one(j, a, b, reduced), self.suffix[-1]))
        self.suffix.reverse()

    def one(self, j, a, b, cells):
        dt_lo, dt_hi, pmin, pmax, work = measurements(self.wave, self.offset, a, b)
        mass = self.cell * cells
        scale = mass * self.units
        slot = (j, dt_lo, dt_hi, floor(pmin * scale), ceil(pmax * scale), floor(work * scale), ceil(work * scale))
        lo, hi = flow_bounds(slot, self.demand[1], *self.charging)
        return single(lo), single(hi), max(Q(0), self.demand[0][j] - pmin * mass)

    def at(self, event):
        index = bisect_right(self.ends, event)
        if index == len(self.slots):
            return self.prefix[index]
        j, start, end = self.slots[index]
        if event == start:
            return append(self.prefix[index], self.suffix[index])
        before = append(self.prefix[index], self.one(j, start, event, self.full))
        after = append(self.one(j, event, end, self.reduced), self.suffix[index + 1])
        return append(before, after)


def bracket(paths, horizon, capacity, power, units):
    examined = {}

    def probe(time):
        if time in examined:
            return examined[time]
        prefix_lo = prefix_hi = drop_lo = drop_hi = peak = 0
        for path in paths:
            lower, upper, demand = path.at(time)
            prefix_lo, prefix_hi = max(prefix_lo, -upper[1]), max(prefix_hi, -lower[1])
            drop_lo, drop_hi = max(drop_lo, upper[3]), max(drop_hi, lower[3])
            peak = max(peak, demand)
        # Both signed envelopes are additive interval bounds for every prefix and drawdown.
        fails = (["power"] if peak > power else []) + (["prefix"] if prefix_lo > 0 else []) + (["capacity"] if drop_lo > capacity * units else [])
        feasible = not fails and prefix_hi == 0 and drop_hi <= capacity * units
        result = {"s": time, "status": "excluded" if fails else "feasible" if feasible else "open", "exclusions": fails,
                  "prefix_mJ": [prefix_lo, prefix_hi], "drawdown_mJ": [drop_lo, drop_hi], "discharge_W": peak}
        examined[time] = result
        return result

    zero, end = probe(Q(0)), probe(horizon)
    require(end["status"] == "feasible", "fixed nominal witness passes the end-of-mission control")
    if zero["status"] == "feasible":
        return None, zero, len(examined)
    ticks = ceil(horizon)

    def at_tick(i):
        return probe(min(Q(i), horizon))

    low, high = 0, ticks
    while high - low > 1:
        guess = (low + high) // 2
        if at_tick(guess)["status"] == "feasible":
            high = guess
        else:
            low = guess
    first = at_tick(high)
    left, right = 0, high
    while right - left > 1:
        guess = (left + right) // 2
        if at_tick(guess)["status"] == "excluded":
            left = guess
        else:
            right = guess
    last = max((q for q in examined.values() if q["status"] == "excluded"), key=lambda q: q["s"], default=None)
    require(last is None or 0 <= last["s"] < first["s"], "pointwise source ordering across the time bracket")
    return last, first, len(examined)


def row(plan, key, physics, witness, origin, waves):
    names, durations, watts, sources, _, cell, _, _, targets, ratings, kernel = physics
    units, series, installed = plan["flow_units_per_SI"], plan["fixed_series"], witness["parallel"]
    rating = ratings[plan["rating"]]
    mass = Q(witness["buffer_kg"])
    loads = [w * targets["50"]["load_bp"] / TICKS for w in watts]
    demand = loads, [(floor(w * units), ceil(w * units)) for w in loads]
    c, d, cap_ratio = kernel["arms"]["losses_limited_charge"]
    charging = floor(max(watts) * cap_ratio / 100) * units, c, d
    paths = []
    for source, order in product(sources, ideal.layouts(names, durations, kernel["grid_s"])):
        slots = [(j, a, b) for j, intervals in order for a, b in intervals]
        paths.append(Path(waves[source], key[1], slots, series * installed, series * (installed - 1), cell, demand, charging, units))
    duration = sum(durations)
    lo, hi, count = bracket(paths, duration, rating["usable_Wh_per_kg"] * 3600 * mass, rating["output_W_per_kg"] * mass, units)
    return {"case": key, "previous_outage_status": origin, "parallel": installed, "buffer_kg": mass,
            "horizon_s": duration, "excluded": lo, "feasible": hi, "probes": count}


def summarize(plan, rows):
    times = [Q(r["feasible"]["s"]) for r in rows]
    limits = (0, 10, 30, 60, 120, 300)
    baseline = plan["expected"]["initially_certified"]
    return {"certified_at_or_before_s": {str(t): baseline + sum(x <= t for x in times) for t in limits},
            "maximum_upper_s": max(times),
            "width_at_most_one_second": sum(Q(r["feasible"]["s"]) - Q(r["excluded"]["s"] if r["excluded"] else 0) <= 1 for r in rows),
            "last_exclusion_reasons": Counter(reason for r in rows if r["excluded"] for reason in r["excluded"]["exclusions"])}


def compute(plan, inputs, prior_study, marker):
    waves = allocation.source_waves(prior.binding_from(inputs))
    counts = Counter()
    rows = [row(plan, key, physics, witness, origin, waves)
            for key, physics, witness, origin in panels(plan, inputs, prior_study, counts)]
    require(counts == plan["expected"], "full nominal and starting-outage population")
    return marker | {"cohort": counts, "rows": rows, "summary": summarize(plan, rows)}


def admit(method, pin):
    require(digest(FREEZE) == pin and read(FREEZE) == method, "externally pinned disconnection timing method")
    return {"study": method["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    path = OUT / "study.json"
    require(read(OUT / "first-attempt.json") == marker and digest(path) == pin, "externally pinned timing outcome")
    return read(path)


if __name__ == "__main__":
    args = arguments(actions=True)
    plan, inputs, prior_study, method = bind(args.producer_root)
    if args.action == "seal":
        save(FREEZE, encode(method))
        print(digest(FREEZE))
    else:
        marker = admit(method, args.freeze_sha256)
        if args.action == "capture":
            OUT.mkdir()
            save(OUT / "first-attempt.json", encode(marker))
            save(OUT / "study.json", encode(compute(plan, inputs, prior_study, marker)))
        else:
            require(encode(compute(plan, inputs, prior_study, marker)) == encode(recorded(marker, args.study_sha256)),
                    "byte-identical timing replay")
        print(digest(OUT / "study.json"))
