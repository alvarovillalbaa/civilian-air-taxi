"""Enclose pointwise and cumulative load support for frozen battery witnesses."""

import argparse
from bisect import bisect_right
from fractions import Fraction as Q
from functools import cache
from itertools import accumulate, pairwise, permutations, product
from math import ceil, floor
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
sys.path.insert(0, str(HERE.with_name("cell-trace-partial-order-v1")))
import run_partial_order as parent
from run_partial_order import COMPARATORS, IDENTITY, MODEL, MODES, digest, encode, read, require, save

RECEIPT = OWNER / "docs/results/2026/11-28/cell-trace-partial-order-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
METHOD = ("README.md", "protocol.json", "run_energy_buffer.py", "audit_energy_buffer.py",
          "tests/test_energy_buffer.py")


def bind(producer):
    plan = read(HERE / "protocol.json")
    require(digest(RECEIPT) == plan["parent_receipt_sha256"], "pinned partial order receipt")
    receipt = read(RECEIPT)
    require(receipt["status"] == "PASS" and all(digest(OWNER / file) == sha
            for file, sha in receipt["files_sha256"].items()), "pinned partial order evidence")
    predecessor, seal = parent.bind(producer)
    archive = parent.recorded(parent.admit(seal, receipt["freeze_sha256"]), receipt["study_sha256"])
    binding = predecessor[0][0]
    require(len(archive["rows"]) == len(binding[1]) == 253
            and plan["chronology"] == "both" and tuple(plan["prior_discharge_s"]) == (0, 300)
            and plan["cutoff_V"] == binding[-1][0] == 3, "registered cohort and source gates")
    method = {"study": plan["study"], "parent_receipt_sha256": plan["parent_receipt_sha256"],
              "parent_study_sha256": receipt["study_sha256"], "files_sha256": {p: digest(HERE / p) for p in METHOD}}
    return (plan, binding, archive), method


def integral(dt, v0, v1, i0, i1):
    return dt * (2*v0*i0 + v0*i1 + v1*i0 + 2*v1*i1) / 6


class Source:
    def __init__(self, wave, thermal_stop):
        self.wave = wave
        self.thermal_stop = thermal_stop
        self.prefix = tuple(accumulate(
            (integral(b-a, v0, v1, i0, i1)
             for (a, b), (v0, v1), (i0, i1) in zip(pairwise(wave.times), pairwise(wave.voltage),
                                                     pairwise(wave.current_per_kg), strict=True)),
            initial=Q(0),
        ))

    @cache
    def work(self, t):
        w = self.wave
        j = bisect_right(w.times, t) - 1
        if t == w.times[j]:
            return self.prefix[j]
        dt = t - w.times[j]
        f = dt / (w.times[j+1] - w.times[j])
        v0, v1 = w.voltage[j:j+2]
        i0, i1 = w.current_per_kg[j:j+2]
        return self.prefix[j] + integral(dt, v0, v0+f*(v1-v0), i0, i0+f*(i1-i0))

    @cache
    def minimum(self, a, b):
        return self.wave.interval_minimum(a, b)


@cache
def layouts(names, durations, grid):
    require(names[:2] == ("hover", "climb") and names[-2:] == parent.RESERVES, "frozen hold labels")
    orders = []
    for nominal, reserve in product(permutations(range(2, len(names)-2)), permutations(range(len(names)-2, len(names)))):
        order = (0, 1, *nominal, *reserve)
        boundaries = tuple(accumulate((durations[j] for j in order), initial=Q(0)))
        intervals = []
        for j, (a, b) in zip(order, pairwise(boundaries), strict=True):
            nodes = (a, *map(Q, range(grid*(floor(a/grid)+1), ceil(b), grid)), b)
            intervals.append((j, tuple(pairwise(nodes))))
        orders.append(tuple(intervals))
    return tuple(orders)


def certificate(source, offset, active_mass, watts, order):
    """Return exact power, two continuous buffer bounds, and total-only cap."""
    start = source.work(offset)
    stop = order[-1][1][-1][1]
    demand = Q(0)
    first_watt = watts[order[0][0]]
    upper = min(Q(1), active_mass*source.wave.power(offset)/first_watt)
    lower = pointwise = Q(1)
    for index, intervals in order:
        p = watts[index]
        pointwise = min(pointwise, active_mass*source.minimum(offset+intervals[0][0], offset+intervals[-1][1])/p)
        for a, b in intervals:
            available = active_mass*(source.work(offset+a)-start)
            minimum = active_mass*source.minimum(offset+a, offset+b)
            lower = min(lower, available/demand if demand else minimum/p)
            demand += (b-a)*p
            lower = min(lower, (available+minimum*(b-a))/demand)
            upper = min(upper, active_mass*(source.work(offset+b)-start)/demand)
    total = min(Q(1), active_mass*(source.work(offset+stop)-start)/demand)
    return pointwise, max(pointwise, lower), upper, total


def bracket(lo, hi, unit):
    require(0 <= lo <= hi <= 1, "ordered fraction bounds")
    return [floor(lo*unit), ceil(hi*unit)]


def summarize(rows, offsets):
    summary = {}
    for offset in map(str, offsets):
        panels = summary[offset] = {}
        for tag in rows[0]["offsets"][offset]:
            cards = [(r["parent_index"], r["offsets"][offset][tag]) for r in rows]
            usable = [(i, c) for i, c in cards if c["status"] == "eligible"]
            panel = panels[tag] = {
                "eligible": len(usable),
                "no_parent_design": sum(c["status"] == "no_parent_design" for _, c in cards),
                "failed_horizon": sum(c["status"] == "failed_horizon" for _, c in cards),
                "strict_causal_gain": sum(c["buffer_bp"][0] > c["power_bp"][1] for _, c in usable),
                "full_supported_with_buffer": sum(c["buffer_bp"][0] == 10000 for _, c in usable),
                "full_energy_but_timing_excludes_full": sum(c["total_bp"][0] == 10000 > c["buffer_bp"][1]
                                                            for _, c in usable),
            }
            for field in ("power_bp", "buffer_bp", "total_bp"):
                panel[field] = None
                if usable:
                    winner = max(usable, key=lambda row: (row[1][field][0], -row[0]))
                    panel[field] = {"maximum_bp": [winner[1][field][0], max(c[field][1] for _, c in usable)],
                                    "lower_witness_parent_index": winner[0]}
    return summary


def compute(inputs, marker):
    plan, binding, archive = inputs
    config, windows, _, spec, files, (cutoff, bias, thermal_bias, surface) = binding
    sources = {}
    mass = Q(str(spec["models"][MODEL]["listed_mass_kg"]))
    for key, trace in parent.selected_traces(spec | {"label_rates_c": [1, 2, 3]}, files).items():
        for sign in (-1, 1):
            wave = parent.rates.Waveform([row[:3] for row in trace], mass, sign*bias, cutoff)
            sources[key, sign] = Source(wave, parent.rates.surface_limit(trace, surface, -sign*thermal_bias))
    require(len(sources) == 72, "complete inherited source roster")
    unit = config["fraction_ticks_per_unit"]
    rows = []
    for (data, _, profile), old in zip(windows, archive["rows"], strict=True):
        require(all(data[k] == old[k] for k in IDENTITY), "same structural window")
        names, curves, lengths = parent.layout(profile)
        orders = layouts(names, lengths, plan["proof_grid_s"])
        require(len(orders) == old["order_counts"]["both"], "complete registered order count")
        row = {k: old[k] for k in IDENTITY} | {"offsets": {}}
        for offset in plan["prior_discharge_s"]:
            row["offsets"][str(offset)] = panels = {}
            for temperature, mode, comparator in product(plan["temperature_C"], MODES, COMPARATORS):
                tag = f"{temperature}/{mode}/{comparator}"
                design = old["budgets"]["0"][f"both/{temperature}/{mode}"][comparator][str(cutoff)]
                if not design["eligible"]:
                    panels[tag] = {"status": "no_parent_design"}
                    continue
                choice = design["trace_choice"]
                cells, sign = (spec["cells"], -1) if comparator == "all_cells" else ([choice[0]], 1)
                selected = [sources[(MODEL, c, temperature, choice[-1]), sign] for c in cells]
                end = offset + sum(lengths)
                voltage_fail = [c for c, s in zip(cells, selected, strict=True) if end > s.wave.limit]
                surface_fail = [c for c, s in zip(cells, selected, strict=True)
                                if mode != "electrical" and end > s.thermal_stop]
                if voltage_fail or surface_fail:
                    require(offset > 0, "original witness must clear its complete horizon")
                    panels[tag] = {"status": "failed_horizon", "voltage_or_recording_cells": voltage_fail,
                                   "surface_cells": surface_fail}
                    continue
                root = Q(design["root_mass_witness"], config["root_mass_ticks_per_unit"])
                active = (root**2-Q(data["dry_kg"]))*Q(config["active_cell_mass_fraction"])
                watts = tuple((a*root+b)*root**2+c for a, b, c in curves)
                exact = tuple(certificate(s, offset, active, watts, order) for s, order in product(selected, orders))
                power, lower, upper, total = map(min, zip(*exact, strict=True))
                card = {"status": "eligible", "power_bp": bracket(power, power, unit),
                        "buffer_bp": bracket(lower, upper, unit), "total_bp": bracket(total, total, unit)}
                require(power <= lower <= upper <= total and (offset or card["power_bp"][0] == design["bounds_bp"][0]),
                        "nested proof and archived power witness")
                panels[tag] = card
        rows.append(row)
    return marker | {"rows": rows, "summary": summarize(rows, plan["prior_discharge_s"])}


def admit(method, pin):
    require(digest(FREEZE) == pin and read(FREEZE) == method, "externally pinned energy-buffer method")
    return {"study": method["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    path = OUT / "study.json"
    require(read(OUT / "first-attempt.json") == marker and digest(path) == pin, "externally pinned energy-buffer outcome")
    return read(path)


def arguments(actions=False):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--producer-root", type=Path, default=OWNER.parent / "storage-density")
    cli.add_argument("--freeze-sha256", required=not actions)
    cli.add_argument("--study-sha256", required=not actions)
    if actions:
        cli.add_argument("action", choices=("seal", "capture", "replay"))
    return cli.parse_args()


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
        expected = recorded(marker, args.study_sha256)
        require(encode(expected) == encode(compute(inputs, marker)), "byte-identical energy-buffer replay")
    print(digest(OUT / "study.json"))


if __name__ == "__main__":
    main()
