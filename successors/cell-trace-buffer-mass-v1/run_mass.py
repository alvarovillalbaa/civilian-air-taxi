"""Quantify battery displacement at fixed total mass and installed buffer ratings."""

from collections import Counter
from fractions import Fraction as Q
from itertools import pairwise, product
from math import ceil, floor
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
sys.path.insert(0, str(HERE.with_name("cell-trace-buffer-resources-v1.0.1")))
import run_corrected as prior
from run_corrected import IDENTITY, MODEL, arguments, digest, encode, envelope, extremes, ideal, read, require, save

RECEIPT = OWNER / "docs/results/2026/11-28/cell-trace-buffer-resources-verification.json"
METHOD = ("README.md", "protocol.json", "run_mass.py", "audit_mass.py", "tests/test_mass.py")
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
CONTROL = "losses_limited_charge"
TICKS = 10000


def bind(producer):
    case = read(HERE / "protocol.json")
    require(digest(RECEIPT) == case["parent_receipt_sha256"], "pinned finite buffer receipt")
    receipt = read(RECEIPT)
    require(receipt["status"] == "PASS" and all(digest(OWNER / f) == value
            for f, value in receipt["files_sha256"].items()), "pinned finite buffer artifacts")
    inputs, method = prior.bind(producer)
    archived = prior.recorded(prior.admit(method, receipt["freeze_sha256"]), receipt["study_sha256"])
    require(case["replacement_bp"] == [0, 100, 200, 300, 400, 500] and len(archived["rows"]) == 253
            and inputs[0]["arms"][CONTROL] == [19, 19, 10], "registered mass allocation")
    freeze = {"study": case["study"], "parent_receipt_sha256": case["parent_receipt_sha256"],
              "parent_study_sha256": receipt["study_sha256"], "files_sha256": {p: digest(HERE / p) for p in METHOD}}
    return (case, inputs, archived), freeze


def prepare(watts, bp, kernel):
    demand = [(floor(p*bp/TICKS), ceil(p*bp/TICKS)) for p in watts]
    eta_c, eta_d, limit = kernel["arms"][CONTROL]
    return demand, floor(max(watts)*limit/100), eta_c, eta_d


def resource_bound(scenario, histories):
    demand = scenario[0]
    low = high = 0
    for path in histories:
        for slot in path:
            lo, hi = demand[slot[0]]
            p = slot[3]
            low, high = max(low, lo-p-1), max(high, hi-p)
    bounds = [extremes(path, *scenario) for path in histories]
    prefix_lo, prefix_hi, energy_lo, energy_hi = map(max, zip(*bounds, strict=True))
    return {"empty_prefix_deficit_J": [prefix_lo, prefix_hi], "drawdown_J": [energy_lo, energy_hi],
            "discharge_W": [low, high]}


def at_zero(archived):
    metrics = archived["arms"][CONTROL]
    require(metrics["status"] == "feasible", "verified zero-displacement resources")
    return {"empty_prefix_deficit_J": metrics["empty_prefix_deficit_J"], "drawdown_J": metrics["capacity_J"],
            "discharge_W": archived["discharge_W"]}


def budget(mass, bp, ratings):
    installed = mass*bp/TICKS
    return installed*ratings["usable_Wh_per_kg"]*3600, installed*ratings["output_W_per_kg"]


def fits(node, resources):
    energy, power = resources
    return node["empty_prefix_deficit_J"][1] == 0 and node["drawdown_J"][1] <= energy and node["discharge_W"][1] <= power


def excludes(node, resources):
    energy, power = resources
    return node["empty_prefix_deficit_J"][0] > 0 or node["drawdown_J"][0] > energy or node["discharge_W"][0] > power


def classify(knots, nodes, mass, ratings):
    limits = [budget(mass, bp, ratings) for bp in knots]
    seen = [bp for bp, node, resources in zip(knots, nodes, limits, strict=True) if fits(node, resources)]
    undecided = [[a, b] for (a, b), node, resources in zip(pairwise(knots), nodes[:-1], limits[1:], strict=True)
                 if not excludes(node, resources)]
    if seen:
        require(undecided and undecided[0][0] <= seen[0], "witness within possible intervals")
        return {"status": "feasible", "minimum_allocation_bp": [undecided[0][0], seen[0]],
                "possible_intervals_bp": undecided}
    return {"status": "indeterminate" if undecided else "excluded", "minimum_allocation_bp": None,
            "possible_intervals_bp": undecided}


def panel(case, kernel, archived, watts, pack_mass, histories_at):
    knots = case["replacement_bp"]
    settings = {k: prepare(watts, a["load_bp"], kernel) for k, a in archived["targets"].items()}
    nodes = {k: [at_zero(a)] for k, a in archived["targets"].items()}
    for bp in knots[1:]:
        histories = histories_at(bp)
        for target, setting in settings.items():
            nodes[target].append(resource_bound(setting, histories))
    return {"status": "eligible", "original_pack_kg": pack_mass,
            "targets": {target: {"load_bp": archived["targets"][target]["load_bp"], "knots": bounds,
                                  "ratings": {name: classify(knots, bounds, pack_mass, rating)
                                              for name, rating in case["installed_ratings"].items()}}
                        for target, bounds in nodes.items()}}


def summarize(rows, case):
    summary = {}
    for offset, panels in rows[0]["offsets"].items():
        summary[offset] = by_panel = {}
        for label in panels:
            cohort = [r["offsets"][offset][label] for r in rows]
            usable = [c for c in cohort if c["status"] == "eligible"]
            by_panel[label] = group = {"status_counts": dict(Counter(c["status"] for c in cohort))}
            if not usable:
                continue
            for target in usable[0]["targets"]:
                entries = [c["targets"][target] for c in usable]
                group[target] = result = {"ratings": {}, "knots": {}}
                for k, bp in enumerate(case["replacement_bp"]):
                    prefix = [c["knots"][k]["empty_prefix_deficit_J"] for c in entries]
                    result["knots"][str(bp)] = {"prefix_pass": sum(hi == 0 for lo, hi in prefix),
                                               "prefix_fail": sum(lo > 0 for lo, hi in prefix),
                                               "prefix_indeterminate": sum(lo == 0 < hi for lo, hi in prefix)}
                for rating in case["installed_ratings"]:
                    outcomes = [c["ratings"][rating] for c in entries]
                    feasible = [c["load_bp"] for c in entries if c["ratings"][rating]["status"] == "feasible"]
                    result["ratings"][rating] = {"counts": dict(Counter(o["status"] for o in outcomes)),
                                                  "maximum_certified_load_bp": max(feasible, default=None)}
    return summary


def compute(inputs, marker):
    case, (kernel, (_, binding, designs), _), archived = inputs
    config, windows, _, spec, files, (cutoff, bias, thermal_bias, surface) = binding
    cell_mass = Q(str(spec["models"][MODEL]["listed_mass_kg"]))
    sources = {}
    for key, trace in ideal.parent.selected_traces(spec | {"label_rates_c": [1, 2, 3]}, files).items():
        for sign in (-1, 1):
            wave = ideal.parent.rates.Waveform([r[:3] for r in trace], cell_mass, sign*bias, cutoff)
            sources[key, sign] = ideal.Source(wave, ideal.parent.rates.surface_limit(trace, surface, -sign*thermal_bias))
    rows = []
    for (data, _, profile), design, ref in zip(windows, designs["rows"], archived["rows"], strict=True):
        require(all(data[k] == design[k] == ref[k] for k in IDENTITY), "retained window identity")
        names, curves, lengths = ideal.parent.layout(profile)
        orders = ideal.layouts(names, lengths, kernel["grid_s"])
        row = {k: data[k] for k in IDENTITY} | {"offsets": {}}
        for shift, panels in ref["offsets"].items():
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
                selected = [sources[(MODEL, cell, int(temp), choice[-1]), sign] for cell in cells]
                finish = offset+sum(lengths)
                require(all(finish <= s.wave.limit and (mode == "electrical" or finish <= s.thermal_stop)
                            for s in selected), "retained trace duration")
                root = Q(d["root_mass_witness"], config["root_mass_ticks_per_unit"])
                pack = root**2-Q(data["dry_kg"])
                active = pack*Q(config["active_cell_mass_fraction"])
                watts = tuple((a*root+b)*root**2+c for a, b, c in curves)

                def histories_at(bp):
                    remaining = active*(TICKS-bp)/TICKS
                    return [envelope(s, offset, remaining, order) for s, order in product(selected, orders)]

                cards[label] = panel(case, kernel, old, watts, pack, histories_at)
        rows.append(row)
    return marker | {"rows": rows, "summary": summarize(rows, case)}


def admit(freeze, pin):
    require(digest(FREEZE) == pin and read(FREEZE) == freeze, "externally pinned buffer mass method")
    return {"study": freeze["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    path = OUT / "study.json"
    require(read(OUT / "first-attempt.json") == marker and digest(path) == pin, "externally pinned buffer mass outcome")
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
        require(encode(recorded(marker, args.study_sha256)) == encode(compute(inputs, marker)), "byte-identical mass replay")
    print(digest(OUT / "study.json"))


if __name__ == "__main__":
    main()
