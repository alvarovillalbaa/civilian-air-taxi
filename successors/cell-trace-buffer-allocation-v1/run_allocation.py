"""Resolve previously indeterminate fixed-mass buffer allocations."""

from collections import Counter
from dataclasses import dataclass
from fractions import Fraction as Q
from itertools import product
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
sys.path.insert(0, str(HERE.with_name("cell-trace-buffer-mass-v1")))
import run_mass as base
from run_mass import IDENTITY, MODEL, TICKS, arguments, digest, encode, envelope, ideal, prepare, read, require, resource_bound, save

RECEIPT = OWNER / "docs/results/2026/11-28/cell-trace-buffer-mass-verification.json"
METHOD = ("README.md", "protocol.json", "run_allocation.py", "audit_allocation.py", "tests/test_allocation.py")
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
LIMIT = 500


def bind(producer):
    plan = read(HERE / "protocol.json")
    require(digest(RECEIPT) == plan["parent_receipt_sha256"], "pinned buffer mass receipt")
    receipt = read(RECEIPT)
    require(receipt["status"] == "PASS" and all(digest(OWNER / f) == h
            for f, h in receipt["files_sha256"].items()), "pinned allocation study artifacts")
    inputs, frozen = base.bind(producer)
    archived = base.recorded(base.admit(frozen, receipt["freeze_sha256"]), receipt["study_sha256"])
    require(plan["expected_indeterminate_comparisons"] == 2142
            and plan["minimum_interval_width_bp"] == 1, "registered allocation census")
    return (plan, inputs, archived), {"study": plan["study"], "parent_receipt_sha256": plan["parent_receipt_sha256"],
            "parent_study_sha256": receipt["study_sha256"], "files_sha256": {p: digest(HERE / p) for p in METHOD}}


@dataclass(frozen=True)
class Comparison:
    key: tuple
    names: tuple
    durations: tuple
    watts: tuple
    sources: tuple
    mass: Q
    active: Q
    load_bp: int
    ideal_upper_bp: int
    rating: dict
    parent_intervals: list


def comparisons(inputs):
    _, (mass_plan, (kernel, (_, binding, designs), ideal_study), _), archive = inputs
    config, windows, _, spec, _, _ = binding
    for (data, _, profile), design, earlier, row in zip(windows, designs["rows"], ideal_study["rows"],
                                                        archive["rows"], strict=True):
        require(all(data[k] == design[k] == earlier[k] == row[k] for k in IDENTITY), "aligned window identity")
        names, curves, durations = ideal.parent.layout(profile)
        for shift, panels in row["offsets"].items():
            for label, card in panels.items():
                if card["status"] != "eligible":
                    continue
                temp, mode, kind = label.split("/")
                selected = design["budgets"]["0"][f"both/{temp}/{mode}"][kind]["3"]
                root = Q(selected["root_mass_witness"], config["root_mass_ticks_per_unit"])
                pack = root**2-Q(data["dry_kg"])
                require(pack == Q(card["original_pack_kg"]), "same battery allocation")
                active = pack*Q(config["active_cell_mass_fraction"])
                watts = tuple((a*root+b)*root**2+c for a, b, c in curves)
                choice = selected["trace_choice"]
                cells, sign = (spec["cells"], -1) if kind == "all_cells" else ([choice[0]], 1)
                sources = tuple(((MODEL, cell, int(temp), choice[-1]), sign) for cell in cells)
                upper = earlier["offsets"][shift][label]["buffer_bp"][1]
                for target, target_card in card["targets"].items():
                    for name, decision in target_card["ratings"].items():
                        if decision["status"] == "indeterminate":
                            key = (data["parent_index"], int(shift), label, target, name)
                            yield Comparison(key, names, durations, watts, sources, pack, active,
                                             target_card["load_bp"], upper, mass_plan["installed_ratings"][name],
                                             decision["possible_intervals_bp"])


def source_waves(binding):
    _, _, _, spec, files, (cutoff, bias, thermal_bias, surface) = binding
    mass = Q(str(spec["models"][MODEL]["listed_mass_kg"]))
    result = {}
    for key, trace in ideal.parent.selected_traces(spec | {"label_rates_c": [1, 2, 3]}, files).items():
        for sign in (-1, 1):
            wave = ideal.parent.rates.Waveform([r[:3] for r in trace], mass, sign*bias, cutoff)
            result[key, sign] = ideal.Source(wave, ideal.parent.rates.surface_limit(trace, surface, -sign*thermal_bias))
    return result


def hold_minima(comparison, waves, orders):
    mins = [None for _ in comparison.names]
    offset = comparison.key[1]
    finish = offset+sum(comparison.durations)
    thermal = "/surface_5K/" in comparison.key[2]
    for key in comparison.sources:
        source = waves[key]
        require(finish <= source.wave.limit and (not thermal or finish <= source.thermal_stop), "same contact gates")
        for order in orders:
            for i, pieces in order:
                p = source.minimum(offset+pieces[0][0], offset+pieces[-1][1])
                mins[i] = p if mins[i] is None else min(mins[i], p)
    return tuple(value*comparison.active for value in mins)


def power_interval(load, source, rating):
    lo, hi = Q(0), Q(LIMIT)
    for demand, available in zip(load, source, strict=True):
        constant = demand-available
        slope = rating-available
        if slope > 0:
            lo = max(lo, TICKS*constant/slope)
        elif slope < 0:
            hi = min(hi, TICKS*constant/slope)
        elif constant > 0:
            return None
    return [lo, hi] if lo <= hi else None


def ideal_limit(target, upper):
    return min(Q(LIMIT), Q(TICKS*(upper-target), upper)) if upper < TICKS else Q(LIMIT)


def clipped_intervals(parent, power, maximum):
    if power is None:
        return []
    return [(max(Q(a), power[0]), min(Q(b), power[1], maximum)) for a, b in parent
            if max(a, power[0]) <= min(b, power[1], maximum)]


def search(intervals, energy_per_bp, probe, resolution):
    pending = list(reversed(intervals))
    resolved = []
    unresolved = []
    witness = None
    while pending:
        a, b = pending.pop()
        lo = probe(a)
        if lo["empty_prefix_deficit_J"][0] > 0:
            resolved.append([a, b, "prefix"])
            continue
        if lo["drawdown_J"][0] > b*energy_per_bp:
            resolved.append([a, b, "capacity"])
            continue
        if lo["empty_prefix_deficit_J"][1] == 0 and lo["drawdown_J"][1] <= a*energy_per_bp:
            witness = a
            break
        if b-a <= resolution:
            hi = probe(b)
            unresolved.append([a, b])
            if hi["empty_prefix_deficit_J"][1] == 0 and hi["drawdown_J"][1] <= b*energy_per_bp:
                witness = b
                break
        else:
            mid = (a+b)/2
            pending.extend(((mid, b), (a, mid)))
    if witness is not None:
        lower = unresolved[0][0] if unresolved else witness
        return {"status": "feasible", "minimum_allocation_bp": [lower, witness],
                "unresolved": unresolved, "rejected": resolved}
    return {"status": "indeterminate" if unresolved else "excluded", "minimum_allocation_bp": None,
            "unresolved": unresolved, "rejected": resolved}


def evaluate(comparison, waves, kernel, resolution):
    load = tuple(w*comparison.load_bp/TICKS for w in comparison.watts)
    orders = ideal.layouts(comparison.names, comparison.durations, kernel["grid_s"])
    available = hold_minima(comparison, waves, orders)
    power = power_interval(load, available, comparison.mass*comparison.rating["output_W_per_kg"])
    limit = ideal_limit(comparison.load_bp, comparison.ideal_upper_bp)
    initial = clipped_intervals(comparison.parent_intervals, power, limit)
    probes = {}
    offset = comparison.key[1]
    setup = prepare(comparison.watts, comparison.load_bp, kernel)

    def probe(bp):
        if bp not in probes:
            mass = comparison.active*(TICKS-bp)/TICKS
            histories = [envelope(waves[key], offset, mass, order) for key, order in product(comparison.sources, orders)]
            probes[bp] = resource_bound(setup, histories)
        return probes[bp]

    energy_per_bp = comparison.mass*comparison.rating["usable_Wh_per_kg"]*3600/TICKS
    outcome = search(initial, energy_per_bp, probe, resolution)
    return {"key": list(comparison.key), "load_bp": comparison.load_bp, "power_bp": power,
            "ideal_mass_max_bp": limit, "initial_intervals": initial, "probes": sorted(probes.items())} | outcome


def summarize(rows):
    grouped = {}
    for row in rows:
        _, _, _, target, rating = row["key"]
        group = grouped.setdefault(target, {}).setdefault(rating, Counter())
        group[row["status"]] += 1
        group["probes"] += len(row["probes"])
        group["excluded_without_probes"] += row["status"] == "excluded" and not row["initial_intervals"]
    return grouped


def compute(inputs, marker):
    plan, (_, (kernel, (_, binding, _), _), _), _ = inputs
    waves = source_waves(binding)
    rows = [evaluate(c, waves, kernel, plan["minimum_interval_width_bp"]) for c in comparisons(inputs)]
    require(len(rows) == plan["expected_indeterminate_comparisons"], "all originally indeterminate comparisons")
    return marker | {"rows": rows, "summary": summarize(rows)}


def admit(method, pin):
    require(digest(FREEZE) == pin and read(FREEZE) == method, "externally pinned buffer allocation method")
    return {"study": method["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    path = OUT / "study.json"
    require(read(OUT / "first-attempt.json") == marker and digest(path) == pin, "externally pinned buffer allocation outcome")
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
        require(encode(recorded(marker, args.study_sha256)) == encode(compute(inputs, marker)),
                "byte-identical allocation replay")
    print(digest(OUT / "study.json"))


if __name__ == "__main__":
    main()
