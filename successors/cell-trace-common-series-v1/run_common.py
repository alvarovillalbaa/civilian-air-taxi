"""Check common series counts at nominal and one-string availability."""

from collections import Counter
from fractions import Fraction as Q
from itertools import product
from math import ceil, floor
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
sys.path.insert(0, str(HERE.with_name("cell-trace-pack-topology-v1")))
import run_topology as parent
from run_topology import MAX_BUFFER, TICKS, allocation, arguments, buffer_mass, cell_quanta, digest, encode, extremes, ideal, prepare, read, require, save, scale_tape, stock_search

RECEIPT = OWNER / "docs/results/2026/11-28/cell-trace-pack-topology-verification.json"
METHOD = ("README.md", "protocol.json", "run_common.py", "audit_common.py", "tests/test_common.py")
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"


def bind(producer):
    plan = read(HERE / "protocol.json")
    require(digest(RECEIPT) == plan["parent_receipt_sha256"], "pinned pack topology receipt")
    receipt = read(RECEIPT)
    require(receipt["status"] == "PASS" and all(digest(OWNER / p) == h
            for p, h in receipt["files_sha256"].items()), "pinned whole-string evidence")
    inputs, method = parent.bind(producer)
    topology = parent.recorded(parent.admit(method, receipt["freeze_sha256"]), receipt["study_sha256"])
    voltage = receipt["primary"]["common_voltage_series"]
    require(plan["candidates"] == {"600-800": voltage["600-800"]["voltage_only_cover_series"],
                                   "600-850": voltage["600-850"]["common_series"]}
            and plan["target"] == "50" and plan["disconnected_strings"] == [0, 1], "registered common-series study")
    return (plan, inputs, topology), {"study": plan["study"], "parent_receipt_sha256": plan["parent_receipt_sha256"],
            "parent_study_sha256": receipt["study_sha256"], "files_sha256": {name: digest(HERE / name) for name in METHOD}}


def contexts(inputs):
    _, parent_inputs, topology = inputs
    for (identity, card, physics), (key, old) in zip(parent.panels(parent_inputs), topology["rows"], strict=True):
        require(list(identity) == key and card["status"] == old["status"], "same whole-string comparison")
        yield key, old, physics


def parallel_span(series, offline, pack, per_cell, rating, loads, per_cell_power, ideal_upper, bp):
    available_mass = pack-offline*series*per_cell
    high = floor(available_mass/per_cell)
    low = 1
    if ideal_upper < TICKS:
        low = max(low, ceil(pack*bp/(per_cell*ideal_upper)))
    for demand, supply in zip(loads, per_cell_power, strict=True):
        low = max(low, ceil((demand-rating*pack*MAX_BUFFER)/supply))
        slope = rating*per_cell-supply
        budget = rating*available_mass-demand
        if slope > 0:
            high = min(high, floor(budget/slope))
        elif slope < 0:
            low = max(low, ceil(budget/slope))
        elif budget < 0:
            return None
    left = max(offline+1, offline+ceil(Q(low,series)), floor(pack*(1-MAX_BUFFER)/(series*per_cell)))
    right = offline+high//series
    return [left, right] if left <= right else None


def solve(series, offline, pack, per_cell, ratings, span, prefer, observe):
    if span is None:
        return {"status": "integer_or_power_exclusion"}
    counts = [series*(p-offline) for p in range(span[0], span[1]+1)]
    def capacity(n):
        return ratings["usable_Wh_per_kg"]*3600*buffer_mass(pack, per_cell, n+series*offline)
    result = stock_search(counts, capacity, prefer-series*offline, observe)
    winner = result["winner_cells"]
    witness = None
    if winner is not None:
        installed = winner//series+offline
        witness = {"parallel": installed, "buffer_kg": buffer_mass(pack, per_cell, installed*series)}
    return result | {"parallel_span": span, "witness": witness}


def evaluate(plan, key, old, physics, waves):
    names, durations, watts, sources, pack, cell, per_cell, upper, targets, ratings, kernel = physics
    target = targets[plan["target"]]
    bp = target["load_bp"]
    offset = key[1]
    orders = ideal.layouts(names, durations, kernel["grid_s"])
    minima = [None]*len(names)
    for ref, path in product(sources, orders):
        for j, slots in path:
            p = cell*waves[ref].minimum(offset+slots[0][0], offset+slots[-1][1])
            minima[j] = p if minima[j] is None else min(minima[j], p)
    loads = [w*bp/TICKS for w in watts]
    setup = prepare(watts, bp, kernel)
    spans = old["series_span"]
    series_bands = {}
    for band, values in plan["candidates"].items():
        for s in values:
            if spans[band][0] <= s <= spans[band][1]:
                series_bands.setdefault(s, []).append(band)
    tape = None
    probes = {}

    def observe(n):
        nonlocal tape
        if n not in probes:
            if tape is None:
                tape = [[(j, *cell_quanta(waves[ref], offset, a, b, cell))
                         for j, slots in order for a, b in slots] for ref, order in product(sources, orders)]
            bounds = [extremes(scale_tape(one, n), *setup) for one in tape]
            probes[n] = list(map(max, zip(*bounds, strict=True)))
        return probes[n]

    options = {}
    for s, bands in sorted(series_bands.items()):
        cases = {}
        options[str(s)] = {"bands": bands, "ratings": cases}
        for name, density in ratings.items():
            if name not in target["ratings"]:
                cases[name] = [{"status": "continuous_exclusion"} for _ in (0,1)]
                continue
            prefer = pack*(1-target["ratings"][name]/TICKS)/per_cell
            survivor_span = parallel_span(s,1,pack,per_cell,density["output_W_per_kg"],loads,minima,upper,bp)
            offline = solve(s,1,pack,per_cell,density,survivor_span,prefer,observe)
            if offline["status"] == "feasible":
                nominal = {"status": "feasible", "from_offline_witness": True, "witness": offline["witness"]}
            else:
                span = parallel_span(s,0,pack,per_cell,density["output_W_per_kg"],loads,minima,upper,bp)
                nominal = solve(s,0,pack,per_cell,density,span,prefer,observe)
            cases[name] = [nominal,offline]
    return {"status": "eligible", "load_bp": bp, "options": options, "stock_probes": sorted(probes.items())}


def summary(plan, rows):
    result = {}
    for band, series in plan["candidates"].items():
        table = result[band] = {}
        for name in ("20Wh_1000W","50Wh_2000W"):
            group = table[name] = {str(s): [Counter(),Counter()] for s in series}
            covered = group["any_series"] = [Counter(),Counter()]
            for _, panel in rows:
                if panel["status"] != "eligible":
                    continue
                proper = []
                for s in map(str,series):
                    item = panel["options"].get(s)
                    accepted = item is not None and band in item["bands"]
                    decisions = [a["status"] for a in item["ratings"][name]] if accepted else ["voltage_exclusion"]*2
                    for counts, status in zip(group[s], decisions, strict=True):
                        counts[status] += 1
                    proper.append(decisions)
                for count, statuses in zip(covered, zip(*proper, strict=True), strict=True):
                    status = "feasible" if "feasible" in statuses else "indeterminate" if "indeterminate" in statuses else "excluded"
                    count[status] += 1
    return result


def binding_from(inputs):
    _, (_, (_, (_, (_, (_, binding, _), _), _), _), _), _ = inputs
    return binding


def compute(inputs, marker):
    plan = inputs[0]
    waves = allocation.source_waves(binding_from(inputs))
    rows = [(key, old if physics is None else evaluate(plan, key, old, physics, waves))
            for key, old, physics in contexts(inputs)]
    require(len(rows) == 4048 and sum(p["status"] == "eligible" for _, p in rows) == 2544, "complete shared-series cohort")
    return marker | {"rows": rows, "summary": summary(plan, rows)}


def admit(method, pin):
    require(digest(FREEZE) == pin and read(FREEZE) == method, "externally pinned common series method")
    return {"study": method["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    path = OUT / "study.json"
    require(read(OUT / "first-attempt.json") == marker and digest(path) == pin, "externally pinned common series outcome")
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
        require(encode(recorded(marker, args.study_sha256)) == encode(compute(inputs, marker)), "byte-identical common series replay")
    print(digest(OUT / "study.json"))


if __name__ == "__main__":
    main()
