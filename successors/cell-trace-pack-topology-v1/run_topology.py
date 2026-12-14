"""Check whole strings and terminal voltage under the inherited mass constraint."""

from bisect import bisect_left
from collections import Counter
from fractions import Fraction as Q
from functools import cache
from itertools import product
from math import ceil, floor
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
sys.path.insert(0, str(HERE.with_name("cell-trace-buffer-allocation-v1")))
import run_allocation as allocation
from run_allocation import IDENTITY, MODEL, TICKS, arguments, digest, encode, ideal, prepare, read, require, save
from run_mass import extremes
from run_resources import measurements

RECEIPT = OWNER / "docs/results/2026/11-28/cell-trace-buffer-allocation-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
METHOD = ("README.md", "protocol.json", "run_topology.py", "audit_topology.py", "tests/test_topology.py")
MAX_BUFFER = Q(1, 20)
MICRO = 10**6


def bind(producer):
    plan = read(HERE / "protocol.json")
    require(digest(RECEIPT) == plan["parent_receipt_sha256"], "pinned allocation receipt")
    receipt = read(RECEIPT)
    require(receipt["status"] == "PASS" and all(digest(OWNER / p) == h
            for p, h in receipt["files_sha256"].items()), "pinned continuous allocation artifacts")
    inputs, method = allocation.bind(producer)
    archive = allocation.recorded(allocation.admit(method, receipt["freeze_sha256"]), receipt["study_sha256"])
    fixes = {tuple(c["key"]): c for c in archive["rows"]}
    require(len(fixes) == 2142 and all(c["status"] in ("excluded", "feasible") for c in fixes.values()),
            "complete continuous decisions")
    require(plan["input_windows_V"] == {"600-800": [600, 800], "600-850": [600, 850]}, "registered voltage bands")
    return (plan, inputs, fixes), {"study": plan["study"], "parent_receipt_sha256": plan["parent_receipt_sha256"],
            "parent_study_sha256": receipt["study_sha256"], "files_sha256": {p: digest(HERE / p) for p in METHOD}}


def panels(inputs):
    _, (_, (mass_plan, (kernel, (_, binding, designs), energy), _), archive), fixes = inputs
    config, windows, _, spec, _, _ = binding
    active = Q(config["active_cell_mass_fraction"])
    mass = Q(str(spec["models"][MODEL]["listed_mass_kg"]))
    for (data, _, profile), design, limits, row in zip(windows, designs["rows"], energy["rows"],
                                                       archive["rows"], strict=True):
        require(all(data[k] == design[k] == limits[k] == row[k] for k in IDENTITY), "matched pack and demand window")
        names, curves, durations = ideal.parent.layout(profile)
        for shift, modes in row["offsets"].items():
            offset = int(shift)
            for label, card in modes.items():
                identity = (data["parent_index"], offset, label)
                if card["status"] != "eligible":
                    yield identity, card, None
                    continue
                temp, mode, kind = label.split("/")
                selection = design["budgets"]["0"][f"both/{temp}/{mode}"][kind]["3"]
                root = Q(selection["root_mass_witness"], config["root_mass_ticks_per_unit"])
                pack = root**2-Q(data["dry_kg"])
                require(pack == Q(card["original_pack_kg"]), "same pack mass")
                cell, rate = selection["trace_choice"][0], selection["trace_choice"][-1]
                cells, sign = (spec["cells"], -1) if kind == "all_cells" else ([cell], 1)
                sources = tuple(((MODEL, c, int(temp), rate), sign) for c in cells)
                ceiling = limits["offsets"][shift][label]["buffer_bp"][1]
                watts = tuple((a*root+b)*root**2+c for a, b, c in curves)
                legal = {}
                for goal, target in card["targets"].items():
                    legal[goal] = {"load_bp": target["load_bp"], "ratings": {}}
                    for rating, past in target["ratings"].items():
                        status = past["status"]
                        witness = past
                        if status == "indeterminate":
                            witness = fixes[(*identity, goal, rating)]
                            status = witness["status"]
                        if status == "feasible":
                            legal[goal]["ratings"][rating] = Q(witness["minimum_allocation_bp"][1])
                physics = (names, durations, watts, sources, pack, mass, mass/active, ceiling, legal,
                           mass_plan["installed_ratings"], kernel)
                yield identity, card, physics


@cache
def voltage_prefix(source, end):
    wave = source.wave
    j = bisect_left(wave.times, end)
    if wave.times[j] == end:
        final = wave.voltage[j]
    else:
        weight = (end-wave.times[j-1])/(wave.times[j]-wave.times[j-1])
        final = wave.voltage[j-1]+weight*(wave.voltage[j]-wave.voltage[j-1])
    return min(final, *wave.voltage[:j]), max(final, *wave.voltage[:j])


def series_span(band, vmin, vmax):
    left, right = max(1, ceil(band[0]/vmin)), floor(band[1]/vmax)
    return [left, right] if left <= right else None


def buffer_mass(pack, per_cell, count):
    return min(pack*MAX_BUFFER, pack-count*per_cell)


def output_span(pack, per_cell, watts_per_kg, loads, source_W, ideal_upper, load_bp):
    left, right = 1, floor(pack/per_cell)
    if ideal_upper < TICKS:
        left = max(left, ceil(pack*load_bp/(per_cell*ideal_upper)))
    for demand, supply in zip(loads, source_W, strict=True):
        left = max(left, ceil((demand-watts_per_kg*pack*MAX_BUFFER)/supply))
        slope = watts_per_kg*per_cell-supply
        slack = watts_per_kg*pack-demand
        if slope > 0:
            right = min(right, floor(slack/slope))
        elif slope < 0:
            left = max(left, ceil(slack/slope))
        elif slack < 0:
            return None
    return [left, right] if left <= right else None


def topologies(series, counts, pack, per_cell):
    found = {}
    if series is None or counts is None:
        return found
    for s in range(series[0], series[1]+1):
        minimum = max(1, ceil(Q(counts[0], s)), floor(pack*(1-MAX_BUFFER)/(s*per_cell)))
        for p in range(minimum, counts[1]//s+1):
            found.setdefault(s*p, (s, p))
    return found


@cache
def cell_quanta(source, offset, a, b, cell_mass):
    dt_lo, dt_hi, low, high, work = measurements(source, offset, a, b)
    scale = cell_mass*MICRO
    return dt_lo, dt_hi, floor(scale*low), ceil(scale*high), floor(scale*work), ceil(scale*work)


def scale_tape(tape, cells):
    return [(j, a, b, lo*cells//MICRO, -(-hi*cells//MICRO), wlo*cells//MICRO, -(-whi*cells//MICRO))
            for j, a, b, lo, hi, wlo, whi in tape]


def stock_search(counts, capacity, prefer, observe):
    """Return a witness or a covering partition of the sorted count indices."""
    rejected, unknown = [], []
    closest = min(range(len(counts)), key=lambda i: (abs(counts[i]-prefer), counts[i]))
    to_try = [(0, closest-1), (closest+1, len(counts)-1), (closest, closest)]
    while to_try:
        lo, hi = to_try.pop()
        if lo > hi:
            continue
        maximum = counts[hi]
        prefix_lo, prefix_hi, need_lo, need_hi = observe(maximum)
        if prefix_lo > 0:
            rejected.append([lo, hi, "prefix"])
        elif need_lo > capacity(counts[lo]):
            rejected.append([lo, hi, "capacity"])
        elif prefix_hi == 0 and need_hi <= capacity(maximum):
            return {"status": "feasible", "winner_cells": maximum, "rejections": rejected, "unresolved_indices": unknown}
        elif lo == hi:
            unknown.append(lo)
        else:
            mid = (lo+hi)//2
            to_try.extend(((lo, mid), (mid+1, hi)))
    return {"status": "indeterminate" if unknown else "stock_excluded", "winner_cells": None,
            "rejections": rejected, "unresolved_indices": unknown}


def evaluate(identity, physics, bands, waves):
    names, durations, watts, sources, pack, cell, per_cell, ceiling, targets, ratings, kernel = physics
    offset = identity[1]
    finish = offset+sum(durations)
    require(all(finish <= waves[k].wave.limit and ("/surface_5K/" not in identity[2]
                or finish <= waves[k].thermal_stop) for k in sources), "same duration gates")
    lows, highs = zip(*(voltage_prefix(waves[k], finish) for k in sources), strict=True)
    vmin, vmax = min(lows), max(highs)
    series = {tag: series_span(band, vmin, vmax) for tag, band in bands.items()}
    orders = ideal.layouts(names, durations, kernel["grid_s"])
    minima = [None]*len(names)
    for key, path in product(sources, orders):
        for i, intervals in path:
            p = waves[key].minimum(offset+intervals[0][0], offset+intervals[-1][1])*cell
            minima[i] = p if minima[i] is None else min(minima[i], p)
    output = {}
    tapes = None
    for goal, item in targets.items():
        load_bp = item["load_bp"]
        loads = [w*load_bp/TICKS for w in watts]
        setup = prepare(watts, load_bp, kernel)
        goal_results = {}
        observations = {}
        output[goal] = {"load_bp": load_bp, "ratings": goal_results}

        def observe(n):
            nonlocal tapes
            if n not in observations:
                if tapes is None:
                    tapes = [[(j, *cell_quanta(waves[k], offset, a, b, cell))
                              for j, slots in order for a, b in slots] for k, order in product(sources, orders)]
                extrema = [extremes(scale_tape(tape, n), *setup) for tape in tapes]
                observations[n] = list(map(max, zip(*extrema, strict=True)))
            return observations[n]

        for name, rating in ratings.items():
            windows = {}
            goal_results[name] = windows
            if name not in item["ratings"]:
                windows.update((tag, {"status": "continuous_exclusion"}) for tag in bands)
                continue
            possible = output_span(pack, per_cell, rating["output_W_per_kg"], loads, minima, ceiling, load_bp)
            preferred = pack*(1-item["ratings"][name]/TICKS)/per_cell
            capacity = lambda n: buffer_mass(pack, per_cell, n)*rating["usable_Wh_per_kg"]*3600
            for tag, allowed in series.items():
                if allowed is None:
                    windows[tag] = {"status": "voltage_exclusion"}
                    continue
                found = topologies(allowed, possible, pack, per_cell)
                if not found:
                    windows[tag] = {"status": "integer_or_power_exclusion", "cell_span": possible}
                    continue
                counts = sorted(found)
                result = stock_search(counts, capacity, preferred, observe)
                winner = result["winner_cells"]
                solution = None
                if winner is not None:
                    s, p = found[winner]
                    solution = {"series": s, "parallel": p, "buffer_kg": buffer_mass(pack, per_cell, winner),
                                "battery_terminal_V": [s*vmin, s*vmax]}
                windows[tag] = result | {"cell_span": possible, "distinct_counts": len(counts), "witness": solution}
        output[goal]["stock_probes"] = sorted(observations.items())
    return {"status": "eligible", "series_span": series, "cell_voltage_V": [vmin, vmax], "targets": output}


def summarize(rows):
    counter = {}
    for identity, panel in rows:
        if panel["status"] != "eligible":
            continue
        for goal, target in panel["targets"].items():
            for rating, windows in target["ratings"].items():
                for band, case in windows.items():
                    group = counter.setdefault(goal, {}).setdefault(rating, {}).setdefault(band, Counter())
                    group[case["status"]] += 1
    return counter


def compute(inputs, marker):
    plan, (_, (_, (_, (_, binding, _), _), _), _), _ = inputs
    waves = allocation.source_waves(binding)
    rows = [(list(identity), card if physics is None else evaluate(identity, physics, plan["input_windows_V"], waves))
            for identity, card, physics in panels(inputs)]
    require(len(rows) == 4048 and sum(p["status"] == "eligible" for _, p in rows) == 2544, "complete archived cohort")
    return marker | {"rows": rows, "summary": summarize(rows)}


def admit(method, pin):
    require(digest(FREEZE) == pin and read(FREEZE) == method, "externally pinned pack topology method")
    return {"study": method["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    path = OUT / "study.json"
    require(read(OUT / "first-attempt.json") == marker and digest(path) == pin, "externally pinned pack topology outcome")
    return read(path)


def main():
    args = arguments(actions=True)
    inputs, method = bind(args.producer_root)
    if args.action == "seal":
        save(FREEZE, encode(method))
        print(digest(FREEZE))
        return
    marker = admit(method, args.freeze_sha256)
    if args.action == "capture":
        OUT.mkdir()
        save(OUT / "first-attempt.json", encode(marker))
        save(OUT / "study.json", encode(compute(inputs, marker)))
    else:
        require(encode(recorded(marker, args.study_sha256)) == encode(compute(inputs, marker)), "byte-identical topology replay")
    print(digest(OUT / "study.json"))


if __name__ == "__main__":
    main()
