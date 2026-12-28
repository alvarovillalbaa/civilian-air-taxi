"""Enclose finite storage and converter requirements for measured trace replays."""

from bisect import bisect_left, bisect_right
from collections import Counter
from fractions import Fraction as Q
from functools import cache
from itertools import product
from math import ceil, floor
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
sys.path.insert(0, str(HERE.with_name("cell-trace-energy-buffer-v1")))
import run_energy_buffer as ideal
from run_energy_buffer import IDENTITY, MODEL, arguments, digest, encode, read, require, save

RECEIPT = OWNER / "docs/results/2026/11-28/cell-trace-energy-buffer-verification.json"
METHOD = ("README.md", "protocol.json", "run_resources.py", "audit_resources.py", "tests/test_resources.py")
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
US = 10**6


def bind(producer):
    plan = read(HERE / "protocol.json")
    require(digest(RECEIPT) == plan["parent_receipt_sha256"], "pinned ideal buffer receipt")
    receipt = read(RECEIPT)
    require(receipt["status"] == "PASS" and all(digest(OWNER / f) == h
            for f, h in receipt["files_sha256"].items()), "pinned ideal buffer artifacts")
    inputs, parent_method = ideal.bind(producer)
    study = ideal.recorded(ideal.admit(parent_method, receipt["freeze_sha256"]), receipt["study_sha256"])
    require(len(study["rows"]) == len(inputs[1][1]) == 253
            and plan["recovered_gain_percent"] == [50, 90]
            and plan["arms"] == {"ideal": [20, 20, None], "losses": [19, 19, None],
                                "losses_limited_charge": [19, 19, 10]}, "registered resource sensitivity")
    method = {"study": plan["study"], "parent_receipt_sha256": plan["parent_receipt_sha256"],
              "parent_study_sha256": receipt["study_sha256"], "files_sha256": {p: digest(HERE / p) for p in METHOD}}
    return (plan, inputs, study), method


@cache
def measurements(source, offset, start, end):
    a, b = offset+start, offset+end
    wave = source.wave
    i, j = bisect_right(wave.times, a)-1, bisect_left(wave.times, b)+1
    # The bracketing native nodes also enclose affine channels inside the interval.
    high = max(wave.voltage[i:j]) * max(wave.current_per_kg[i:j])
    elapsed = (end-start)*US
    return floor(elapsed), ceil(elapsed), source.minimum(a, b), high, source.work(b)-source.work(a)


def envelope(source, offset, active, order):
    out = []
    for hold, slots in order:
        for a, b in slots:
            dt_lo, dt_hi, p_lo, p_hi, work = measurements(source, offset, a, b)
            out.append((hold, dt_lo, dt_hi, floor(active*p_lo), ceil(active*p_hi),
                        floor(active*work), ceil(active*work)))
    return out


def energy_ticks(watts, lo, hi, upper):
    """Bound constant flow times an enclosed duration, with signed rounding."""
    span = hi if (watts >= 0) == upper else lo
    if upper:
        return -(-watts*span//US)
    return watts*span//US


def stock_ticks(joules, charge, discharge, upper):
    numerator, denominator = (joules*charge, 20) if joules >= 0 else (joules*20, discharge)
    if upper:
        return -(-numerator//denominator)
    return numerator//denominator


def flow_bounds(slot, demand, charge_cap, charge, discharge):
    k, dt_lo, dt_hi, p_lo, p_hi, e_lo, e_hi = slot
    d_lo, d_hi = demand[k]
    net_lo, net_hi = p_lo-d_hi, p_hi-d_lo
    if net_hi <= 0 or (net_lo >= 0 and (charge_cap is None or net_hi <= charge_cap)):
        lo = e_lo-energy_ticks(d_hi, dt_lo, dt_hi, True)
        hi = e_hi-energy_ticks(d_lo, dt_lo, dt_hi, False)
    else:
        # Covers the saturated case and the intervals crossing a flow breakpoint.
        if charge_cap is not None:
            net_lo, net_hi = min(net_lo, charge_cap), min(net_hi, charge_cap)
        lo = energy_ticks(net_lo, dt_lo, dt_hi, False)
        hi = energy_ticks(net_hi, dt_lo, dt_hi, True)
    return stock_ticks(lo, charge, discharge, False), stock_ticks(hi, charge, discharge, True)


def extremes(slots, demand, charge_cap, charge, discharge):
    lower = upper = peak_lo = peak_hi = capacity_lo = capacity_hi = deficit_lo = deficit_hi = 0
    for slot in slots:
        lo, hi = flow_bounds(slot, demand, charge_cap, charge, discharge)
        lower += lo
        upper += hi
        peak_lo = max(peak_lo, lower)
        peak_hi = max(peak_hi, upper)
        capacity_lo = max(capacity_lo, peak_hi-upper)
        capacity_hi = max(capacity_hi, peak_lo-lower)
        deficit_lo = max(deficit_lo, -upper)
        deficit_hi = max(deficit_hi, -lower)
    return deficit_lo, deficit_hi, capacity_lo, capacity_hi


def targets(archived, plan):
    begin, end = archived["power_bp"][1], archived["buffer_bp"][0]
    require(begin < end, "certified anchor separation")
    return {str(percent): begin+(end-begin)*percent//100 for percent in plan["recovered_gain_percent"]}


def summarize(rows):
    summary = {}
    for shift, panels in rows[0]["offsets"].items():
        arms = summary[shift] = {}
        for label in panels:
            cohort = [row["offsets"][shift][label] for row in rows]
            usable = [c for c in cohort if c["status"] == "eligible"]
            panel = arms[label] = {"counts": dict(Counter(c["status"] for c in cohort)), "targets": {}}
            if usable:
                for target, controls in usable[0]["targets"].items():
                    cards = [c["targets"][target] for c in usable]
                    sub = panel["targets"][target] = {"load_bp_range": [min(c["load_bp"] for c in cards),
                                                                        max(c["load_bp"] for c in cards)]}
                    for control in controls["arms"]:
                        scenarios = [c["arms"][control] for c in cards]
                        passed = [(card, s) for card, s in zip(cards, scenarios, strict=True) if s["status"] == "feasible"]
                        info = sub[control] = {"counts": dict(Counter(s["status"] for s in scenarios))}
                        if passed:
                            best, _ = max(passed, key=lambda match: match[0]["load_bp"])
                            info["maximum_feasible_target_bp"] = best["load_bp"]
                            info["maximum_capacity_J"] = [max(s["capacity_J"][i] for _, s in passed) for i in (0, 1)]
                            info["maximum_discharge_W"] = [max(c["discharge_W"][i] for c, _ in passed) for i in (0, 1)]
    return summary


def compute(inputs, marker):
    plan, (_, binding, designs), archived = inputs
    config, windows, _, spec, files, (cutoff, bias, thermal_bias, surface) = binding
    mass = Q(str(spec["models"][MODEL]["listed_mass_kg"]))
    sources = {}
    for key, trace in ideal.parent.selected_traces(spec | {"label_rates_c": [1, 2, 3]}, files).items():
        for sign in (-1, 1):
            wave = ideal.parent.rates.Waveform([t[:3] for t in trace], mass, sign*bias, cutoff)
            sources[key, sign] = ideal.Source(wave, ideal.parent.rates.surface_limit(trace, surface, -sign*thermal_bias))
    rows = []
    for (data, _, profile), design, reference in zip(windows, designs["rows"], archived["rows"], strict=True):
        require(all(data[k] == design[k] == reference[k] for k in IDENTITY), "retained window identity")
        names, curves, lengths = ideal.parent.layout(profile)
        orders = ideal.layouts(names, lengths, plan["grid_s"])
        row = {k: data[k] for k in IDENTITY} | {"offsets": {}}
        for shift, panels in reference["offsets"].items():
            offset = int(shift)
            row["offsets"][shift] = cards = {}
            for label, old in panels.items():
                if old["status"] != "eligible":
                    cards[label] = old
                    continue
                temp, mode, kind = label.split("/")
                d = design["budgets"]["0"][f"both/{temp}/{mode}"][kind]["3"]
                choice = d["trace_choice"]
                cells, sign = (spec["cells"], -1) if kind == "all_cells" else ([choice[0]], 1)
                traces = [sources[(MODEL, cell, int(temp), choice[-1]), sign] for cell in cells]
                finish = offset+sum(lengths)
                require(all(finish <= s.wave.limit and (mode == "electrical" or finish <= s.thermal_stop)
                            for s in traces), "inherited contact gates")
                root = Q(d["root_mass_witness"], config["root_mass_ticks_per_unit"])
                active = (root**2-Q(data["dry_kg"]))*Q(config["active_cell_mass_fraction"])
                watts = tuple((a*root+b)*root**2+c for a, b, c in curves)
                histories = [envelope(s, offset, active, order) for s, order in product(traces, orders)]
                minimums = [min(slot[3] for path in histories for slot in path if slot[0] == k)
                            for k in range(len(watts))]
                cards[label] = {"status": "eligible", "targets": results}
                for target, bp in targets(old, plan).items():
                    demand = [(floor(p*bp/10000), ceil(p*bp/10000)) for p in watts]
                    # Power minima were rounded down once. Each actual minimum is less than one watt higher.
                    discharge_lo = max(0, *(lo-p-1 for (lo, _), p in zip(demand, minimums, strict=True)))
                    discharge_hi = max(0, *(hi-p for (_, hi), p in zip(demand, minimums, strict=True)))
                    results[target] = {"load_bp": bp, "discharge_W": [discharge_lo, discharge_hi], "arms": arms}
                    for tag, (eta_c, eta_d, cap_percent) in plan["arms"].items():
                        cap = None if cap_percent is None else floor(max(watts)*cap_percent/100)
                        bounds = [extremes(path, demand, cap, eta_c, eta_d) for path in histories]
                        prefix_lo, prefix_hi, cap_lo, cap_hi = map(max, zip(*bounds, strict=True))
                        status = "prefix_failure" if prefix_lo > 0 else "indeterminate"
                        if prefix_hi == 0 or tag == "ideal":
                            require(not prefix_lo, "inherited ideal causal proof")
                            status = "feasible"
                        arms[tag] = {"status": status, "empty_prefix_deficit_J": [prefix_lo, prefix_hi],
                                     "capacity_J": [cap_lo, cap_hi] if status == "feasible" else None}
        rows.append(row)
    return marker | {"rows": rows, "summary": summarize(rows)}


def admit(method, pin):
    require(digest(FREEZE) == pin and read(FREEZE) == method, "externally pinned buffer resource method")
    return {"study": method["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    path = OUT / "study.json"
    require(read(OUT / "first-attempt.json") == marker and digest(path) == pin, "externally pinned buffer resource outcome")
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
                "byte-identical buffer resource replay")
    print(digest(OUT / "study.json"))


if __name__ == "__main__":
    main()
