"""Reconstruct installed-rating decisions and exact selected mass certificates."""

from collections import Counter
from fractions import Fraction as Q
from itertools import pairwise, product
from math import floor

from run_mass import IDENTITY, MODEL, admit, arguments, bind, encode, recorded, require, summarize
from audit_resources import bounds, displacement, flow_enclosure, source_table
from audit_energy_buffer import itineraries


def allocation(knots, observations, mass, rating):
    first = None
    possible = []
    for i, bp in enumerate(knots):
        node = observations[i]
        kg = mass*Q(bp, 10000)
        e = 3600*rating["usable_Wh_per_kg"]
        p = rating["output_W_per_kg"]
        prefix, energy, power = (node[key] for key in ("empty_prefix_deficit_J", "drawdown_J", "discharge_W"))
        if first is None and prefix[1] <= 0 and kg >= max(Q(energy[1], e), Q(power[1], p)):
            first = bp
        if i+1 < len(knots):
            right = knots[i+1]
            needed = max(Q(energy[0], e), Q(power[0], p))
            if prefix[0] <= 0 and 10000*needed <= right*mass:
                possible.append([bp, right])
    if first is not None:
        return {"status": "feasible", "minimum_allocation_bp": [possible[0][0], first], "possible_intervals_bp": possible}
    return {"status": "indeterminate" if possible else "excluded", "minimum_allocation_bp": None,
            "possible_intervals_bp": possible}


def reconstruct(case, kernel, profile, design, pack, root, comparisons, model, records, counts):
    segments = [(name, *(Q.from_float(float.fromhex(x)) for x in row)) for name, *row in profile["segments"]]
    labels, a, b, c, dt = zip(*(s for s in segments if s[-1]), strict=True)
    paths = itineraries(labels, dt, kernel["grid_s"])
    demand = [x*root**3+y*root**2+z for x, y, z in zip(a, b, c, strict=True)]
    eta_c, eta_d, limit = (Q(19, 20), Q(19, 20), floor(max(demand)/10))
    offset, temp, kind = comparisons
    choice = design["trace_choice"]
    cells = model["cells"] if kind == "all_cells" else [choice[0]]
    sign = -1 if kind == "all_cells" else 1
    data = [records[(MODEL, cell, int(temp), choice[-1]), sign] for cell in cells]
    evidence = []
    for (scan, source), (holds, cells) in product(data, paths):
        min_power = [(j, scan(offset+a, offset+b)) for a, b, j in holds]
        native = [(j, b-a, source(offset+a, offset+b)) for a, b, j in cells]
        evidence.append((min_power, native))
    for target in case["targets"].values():
        load = [w*Q(target["load_bp"], 10000) for w in demand]
        for k, bp in enumerate(model["replacement_bp"]):
            if bp not in model["independent_knots_bp"]:
                continue
            active = pack*model["active_fraction"]*Q(10000-bp, 10000)
            peak = max(Q(0), *(load[j]-p*active for mins, _ in evidence for j, p in mins))
            prefix = [0, 0]
            storage = [0, 0]
            for _, path in evidence:
                changes = [flow_enclosure(p*active-load[j], q*active-load[j], e*active-span*load[j],
                                          span, eta_c, eta_d, limit) for j, span, (p, q, e) in path]
                lower_flow, upper_flow = zip(*changes, strict=True)
                for n, history in enumerate((upper_flow, lower_flow)):
                    shortfall, drawdown = displacement(history)
                    prefix[n] = max(prefix[n], shortfall)
                    storage[n] = max(storage[n], drawdown)
                counts["independent_flow_cells"] += len(changes)
            node = target["knots"][k]
            require(node["discharge_W"][0] <= peak <= node["discharge_W"][1], "independent displaced discharge bound")
            for key, reference in (("empty_prefix_deficit_J", prefix), ("drawdown_J", storage)):
                lo, hi = node[key]
                require(lo*1000 <= reference[0] <= reference[1] <= hi*1000,
                        "independent displaced energy bound")
            counts["independent_resource_certificates"] += 1


def audit(inputs, marker, result, census=True):
    case, (kernel, (_, binding, designs), _), archived = inputs
    config, windows, _, spec, _, _ = binding
    traces = source_table(binding)
    counts = Counter()
    require(all(result[k] == v for k, v in marker.items()), "registered study identity")
    for (data, _, profile), design, old, row in zip(windows, designs["rows"], archived["rows"],
                                                   result["rows"], strict=True):
        require(all(data[k] == design[k] == old[k] == row[k] for k in IDENTITY), "matching window")
        require(row["offsets"].keys() == old["offsets"].keys(), "retained offsets")
        counts["windows"] += 1
        for shift, panels in old["offsets"].items():
            require(row["offsets"][shift].keys() == panels.keys(), "retained comparisons")
            for label, original in panels.items():
                card = row["offsets"][shift][label]
                counts["panels"] += 1
                if original["status"] != "eligible":
                    require(card == original, "retained exclusions")
                    continue
                require(card["status"] == "eligible" and card["targets"].keys() == original["targets"].keys(),
                        "retained gain targets")
                counts["eligible"] += 1
                temp, mode, kind = label.split("/")
                selection = design["budgets"]["0"][f"both/{temp}/{mode}"][kind]["3"]
                root = Q(selection["root_mass_witness"], config["root_mass_ticks_per_unit"])
                mass = root**2-Q(data["dry_kg"])
                require(mass == Q(card["original_pack_kg"]) and mass > 0, "fixed pack mass")
                knots = case["replacement_bp"]
                for target, start in original["targets"].items():
                    stored = card["targets"][target]
                    require(stored["load_bp"] == start["load_bp"] and len(stored["knots"]) == len(knots),
                            "all declared mass knots")
                    anchor = start["arms"]["losses_limited_charge"]
                    require(stored["knots"][0] == {"empty_prefix_deficit_J": anchor["empty_prefix_deficit_J"],
                            "drawdown_J": anchor["capacity_J"], "discharge_W": start["discharge_W"]},
                            "archived no-displacement resource anchor")
                    for key in ("empty_prefix_deficit_J", "drawdown_J", "discharge_W"):
                        values = [entry[key] for entry in stored["knots"]]
                        require(all(map(bounds, values)) and all(left[0] <= right[1] for left, right in pairwise(values)),
                                "interval order and nondecreasing resource need")
                    expected = {name: allocation(knots, stored["knots"], mass, ratings)
                                for name, ratings in case["installed_ratings"].items()}
                    require(stored["ratings"] == expected, "independent installed-rating classification")
                    counts["rating_certificates"] += len(expected)
                    counts["resource_certificates"] += len(stored["knots"])
                if data["parent_index"] in case["independent_windows"]:
                    model = {"cells": spec["cells"], "active_fraction": Q(config["active_cell_mass_fraction"]),
                             "replacement_bp": knots, "independent_knots_bp": case["independent_knots_bp"]}
                    reconstruct(card, kernel, profile, selection, mass, root, (int(shift), temp, kind),
                                model, traces, counts)
    if census:
        require(counts["eligible"] == 2544 and counts["windows"] == 253, "complete archived census")
    require(result["summary"] == summarize(result["rows"], case), "recomputed summary")
    return {"status": "PASS", "study": marker["study"], "counts": dict(counts)}


if __name__ == "__main__":
    args = arguments()
    inputs, method = bind(args.producer_root)
    marker = admit(method, args.freeze_sha256)
    outcome = recorded(marker, args.study_sha256)
    report = audit(inputs, marker, outcome) | {"freeze_sha256": args.freeze_sha256, "study_sha256": args.study_sha256}
    print(encode(report).decode(), end="")
