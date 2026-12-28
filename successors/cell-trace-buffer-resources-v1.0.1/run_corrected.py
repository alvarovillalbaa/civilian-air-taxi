"""Capture finite-buffer certificates with initialized result dictionaries."""

from fractions import Fraction as Q
from itertools import product
from math import ceil, floor
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ORIGINAL = HERE.with_name("cell-trace-buffer-resources-v1")
sys.path.insert(0, str(ORIGINAL))
import run_resources as base
from run_resources import IDENTITY, MODEL, arguments, digest, encode, envelope, extremes, ideal, read, require, save, summarize, targets

FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
METHOD = ("README.md", "protocol.json", "run_corrected.py", "audit_corrected.py", "tests/test_capture.py")


def bind(producer):
    plan = read(HERE / "protocol.json")
    inputs, original = base.bind(producer)
    pin = plan["original_freeze_sha256"]
    marker = base.admit(original, pin)
    attempt = ORIGINAL / "results/first-attempt.json"
    failure = ORIGINAL / "results/capture-failure.json"
    rejected = read(failure)
    require(digest(attempt) == plan["original_first_attempt_sha256"] and read(attempt) == marker
            and rejected["status"] == "FAILED_RESULT_INITIALIZATION" and rejected["freeze_sha256"] == pin
            and rejected["first_attempt_sha256"] == digest(attempt)
            and rejected["study_file_created"] is False and not (ORIGINAL / "results/study.json").is_file(),
            "preserved failed first capture")
    method = {"study": plan["study"], "original_freeze_sha256": pin, "failure_sha256": digest(failure),
              "files_sha256": {name: digest(HERE / name) for name in METHOD}}
    return inputs, method


def evaluate_panel(plan, old, watts, histories):
    minimums = [min(slot[3] for path in histories for slot in path if slot[0] == k) for k in range(len(watts))]
    results = {}
    for target, bp in targets(old, plan).items():
        demand = [(floor(p*bp/10000), ceil(p*bp/10000)) for p in watts]
        # Power minima were rounded down once. Each actual minimum is less than one watt higher.
        discharge_lo = max(0, *(lo-p-1 for (lo, _), p in zip(demand, minimums, strict=True)))
        discharge_hi = max(0, *(hi-p for (_, hi), p in zip(demand, minimums, strict=True)))
        arms = {}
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
        results[target] = {"load_bp": bp, "discharge_W": [discharge_lo, discharge_hi], "arms": arms}
    return {"status": "eligible", "targets": results}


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
                cards[label] = evaluate_panel(plan, old, watts, histories)
        rows.append(row)
    return marker | {"rows": rows, "summary": summarize(rows)}


def admit(method, pin):
    require(digest(FREEZE) == pin and read(FREEZE) == method, "externally pinned corrected buffer resource method")
    return {"study": method["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    path = OUT / "study.json"
    require(read(OUT / "first-attempt.json") == marker and digest(path) == pin,
            "externally pinned corrected buffer resource outcome")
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
                "byte-identical corrected buffer resource replay")
    print(digest(OUT / "study.json"))


if __name__ == "__main__":
    main()
