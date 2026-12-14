"""Independently check duration, lower witnesses and upper cubic exclusions."""

import argparse
from bisect import bisect_left, bisect_right
from collections import defaultdict
import csv
from decimal import Decimal
from fractions import Fraction as Q
import gzip
from itertools import permutations, product
import json
from math import isqrt
from pathlib import Path

from run import HERE, admit, digest, marker, read, require, verify


def record(trace, mass, cutoff, offset):
    t0 = trace[0][0]
    t, v, i = zip(*((t-t0, v+offset, a) for t, v, a in trace))
    powers = tuple(volts*amps/mass for volts, amps in zip(v, i, strict=True))
    after = next((n for n, volts in enumerate(v) if volts <= cutoff), None)
    stop = t[-1] if after is None else Q(0)
    if after:
        before = after - 1
        stop = (t[before]*(cutoff-v[after])-t[after]*(cutoff-v[before]))/(v[before]-v[after])

    def at(x):
        j = bisect_left(t, x)
        if t[j] == x:
            return powers[j]
        a, b = t[j] - x, x - t[j-1]
        return (a*v[j-1]+b*v[j]) * (a*i[j-1]+b*i[j]) / ((a+b)**2 * mass)

    def scan(start, end):
        a, b = bisect_right(t, start), bisect_left(t, end)
        ends = min(at(start), at(end))
        return min(ends, min(powers[a:b])) if a < b else ends

    return stop, scan


def build_phase_minima(plan, waves, durations, clock):
    placements = [set() for _ in durations]
    paths = permutations(range(len(durations))) if clock == "every_order" else [range(len(durations))]
    for path in paths:
        start = Q(0)
        for i in path:
            placements[i].add(start)
            start += durations[i]
    horizon = sum(durations)
    domain = []
    for dt, phases in zip(durations, placements, strict=True):
        disjoint = []
        for t in sorted(phases):
            if disjoint and t <= disjoint[-1][1]:
                a, _ = disjoint.pop()
                disjoint.append((a, t+dt))
            else:
                disjoint.append((t, t+dt))
        domain.append(disjoint)
    factor = Q(plan["active_cell_mass_fraction"])
    return {key: tuple(None if stop < horizon else
                       tuple(factor * min(scan(a, b) for a, b in phase) for phase in domain)
                       for stop, scan in row) for key, row in waves.items()}


def excluded(fraction, dry, curves, caps, lo, hi):
    """Prove no mass strictly exceeds the fraction by direct cubic signs."""
    for (a, b, c), cap in zip(curves, caps, strict=True):
        cubic, squared, offset = fraction*a, fraction*b - cap, fraction*c + cap*dry

        def value(x):
            return (cubic*x+squared)*x*x+offset

        if cubic:
            vertex = max(lo, min(hi, -2*squared/(3*cubic)))
        else:
            vertex = lo if squared >= 0 else hi
        if value(vertex) >= 0:
            return True
        for edge in (lo, hi):
            if value(edge) <= 0:
                continue
            fail, pass_ = edge, vertex
            for _ in range(38):
                middle = (fail + pass_) / 2
                if value(middle) > 0:
                    fail = middle
                else:
                    pass_ = middle
            if edge == lo:
                lo = fail
            else:
                hi = fail
    return False


def check_alternatives(row, choices, unit, scale, dry, inner, outer, curves):
    lower, upper = row["bounds_bp"]
    require(0 <= lower <= upper <= unit, "ordered fraction bounds")
    require(row["eligible"] == len(choices), "voltage-supported fixed-rate alternatives")
    if not choices:
        require(lower == upper == 0 and row["root_mass_witness"] is None and row["trace_choice"] is None,
                "no extrapolation from an unsupported trace")
        return 0
    s = Q(row["root_mass_witness"], scale)
    m = s*s - dry
    require(inner[0] <= m <= inner[1], "witness inside original inner mass interval")
    winner = tuple(row["trace_choice"])
    require(all(Q(lower, unit)*(a*s**3 + b*s**2 + c) <= p*m
                for (a,b,c), p in zip(curves, choices[winner], strict=True)), "recomputed lower power witness")
    if upper < unit:
        lo = Q(outer[0], scale)
        hi = Q(outer[1], scale)
        for cert in choices.values():
            require(excluded(Q(upper, unit), dry, curves, cert, lo, hi), "direct cubic upper exclusion")
        return len(choices)
    return 0


def audit(plan, pin, producer):
    verify(plan, pin)
    cohort, source, spec, tape = admit(plan, producer)
    result = HERE / "results/study.json"
    value = read(result)
    require(value["study"] == plan["study"] and value["freeze_sha256"] == pin, "pinned result")
    require((HERE / "results/first-attempt.json").read_bytes() == marker(plan, pin), "first attempt")
    samples = defaultdict(list)
    with gzip.open(tape, "rt", encoding="ascii") as stream:
        for item in csv.DictReader(stream):
            chemistry, label, rate, temp = item["workbook"].split("_")
            key = (chemistry, int(label[1:]), int(temp[:2]), int(rate[:-1]))
            samples[key].append(tuple(Q(Decimal(item[f]))*sign for f, sign in
                                      (("step_s", 1), ("voltage_v", 1), ("current_a", -1))))
    require(sum(map(len, samples.values())) == source["source"]["samples"], "complete raw samples")
    half = Q(str(source["primary"]["voltage_offset_halfwidth_V"]))
    cutoff = Q(str(source["primary"]["cutoff_V"]))
    waves = {k: tuple(record(v, Q(str(spec["models"][k[0]]["listed_mass_kg"])), cutoff, sign*half)
                      for sign in (-1, 1)) for k, v in samples.items()}
    cache = {}
    upper_checks = lower_checks = 0
    unit, scale = plan["fraction_ticks_per_unit"], plan["root_mass_ticks_per_unit"]
    for (row, mass, profile), stored in zip(cohort, value["rows"], strict=True):
        require(all(row[k] == stored[k] for k in ("parent_index", "mission_id", "geometry_id", "architecture")),
                "same study row")
        dry = Q(row["dry_kg"])
        inner = tuple(map(Q, mass["inner_kg"]))
        roots = [(Q(x)+dry)*scale**2 for x in mass["outer_kg"]]
        outer = (isqrt(int(roots[0])), isqrt(int(roots[1])) + 1)
        curves, durations = zip(*((tuple(Q(float.fromhex(x)) for x in a), Q(float.fromhex(dt)))
                                  for _, *a, dt in profile["segments"] if float.fromhex(dt) > 0))
        require(len(stored["arms"]) == len(plan["clock_arms"])*len(spec["models"])*len(spec["ambient_c"]), "all arms")
        for clock, model, temp in product(plan["clock_arms"], spec["models"], spec["ambient_c"]):
            cache_key = durations, clock
            if cache_key not in cache:
                cache[cache_key] = build_phase_minima(plan, waves, durations, clock)
            entries = cache[cache_key]
            common, best = {}, {}
            for rate in spec["label_rates_c"]:
                all_cells = []
                for cell in spec["cells"]:
                    lo, hi = entries[model, cell, temp, rate]
                    if hi is not None:
                        best[cell, rate] = hi
                    if lo is not None:
                        all_cells.append(lo)
                if len(all_cells) == len(spec["cells"]):
                    common[rate,] = tuple(min(column) for column in zip(*all_cells, strict=True))
            for comparator, choices in (("all_cells", common), ("best_cell", best)):
                claim = stored["arms"][f"{clock}/{temp}/{model}"][comparator]
                upper_checks += check_alternatives(claim, choices, unit, scale, dry, inner, outer, curves)
                lower_checks += bool(choices)
    require(len(cache) == value["distinct_phase_ledger_order_arms"], "complete clock cohort")
    return {"status": "PASS", "checked_windows": len(cohort), "lower_witnesses": lower_checks,
            "upper_fixed_rate_exclusions": upper_checks, "study_sha256": digest(result)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--producer-root", required=True, type=Path)
    parser.add_argument("--freeze-sha256", required=True)
    args = parser.parse_args()
    print(json.dumps(audit(read(HERE / "protocol.json"), args.freeze_sha256, args.producer_root)))
