"""Compute measured-cell support under precedence-constrained ledger orders."""

import argparse
from fractions import Fraction as Q
from functools import cache
from itertools import product
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PREVIOUS = HERE.with_name("cell-trace-voltage-cutoff-v1.0.1")
sys.path.insert(0, str(PREVIOUS))
import run_cutoff_serialized as parent
from run_cutoff_serialized import digest, encode, read, require, save
from run_voltage_cutoff import COMPARATORS, IDENTITY, MODEL, MODES, VoltagePrefix, rates, selected_traces, survives

METHOD = ("README.md", "protocol.json", "run_partial_order.py", "audit_partial_order.py", "tests/test_partial_order.py")
RECEIPT = OWNER / "docs/results/2026/11-28/cell-trace-voltage-cutoff-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
ARMS = ("reserve_last", "launch_first", "both")
RESERVES = ("reserve_cruise", "reserve_hover")
NOMINAL = ("hover", "climb", "cruise", "transition_proxy")


def bind(producer):
    plan = read(HERE / "protocol.json")
    require(digest(RECEIPT) == plan["parent_receipt_sha256"], "pinned voltage cutoff receipt")
    receipt = read(RECEIPT)
    require(receipt["status"] == "PASS" and all(digest(OWNER / f) == h for f, h in receipt["files_sha256"].items()),
            "exact predecessor evidence and method")
    inputs, old_freeze = parent.bind(producer)
    archived = parent.recorded(parent.admit(old_freeze, receipt["freeze_sha256"]), receipt["study_sha256"])
    require(tuple(plan["constraints"]) == ARMS and plan["controlled_arms"] == ["every_order", "listed"]
            and len(archived["rows"]) == len(inputs[0][1]) == 253, "registered nested order comparisons")
    freeze = {"study": plan["study"], "parent_receipt_sha256": plan["parent_receipt_sha256"],
              "parent_study_sha256": receipt["study_sha256"], "files_sha256": {p: digest(HERE / p) for p in METHOD}}
    return (inputs, archived), freeze


def precedence(names, rule):
    require(names in (NOMINAL + RESERVES, NOMINAL[:-1] + RESERVES) and rule in ARMS, "registered active holds")
    masks = [0] * len(names)
    if rule in ("reserve_last", "both"):
        nominal_mask = (1 << (len(names) - 2)) - 1
        masks[-2:] = [nominal_mask, nominal_mask]
    if rule in ("launch_first", "both"):
        masks[1] |= 1
        for i in range(2, len(names)):
            masks[i] |= 3
    return masks


def union(intervals):
    merged = []
    for a, b in sorted(intervals):
        if merged and a <= merged[-1][-1]:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    return merged


@cache
def support(names, durations, rule):
    masks = precedence(names, rule)
    size = 1 << len(names)
    reachable = [0] * size
    elapsed = [Q(0)] * size
    reachable[0] = 1
    starts = [set() for _ in names]
    for state in range(1, size):
        bit = state & -state
        elapsed[state] = elapsed[state ^ bit] + durations[bit.bit_length() - 1]
    for state, count in enumerate(reachable):
        if count:
            for i, parent_mask in enumerate(masks):
                bit = 1 << i
                if not state & bit and state & parent_mask == parent_mask:
                    starts[i].add(elapsed[state])
                    reachable[state | bit] += count
    require(reachable[-1] > 0, "each chronology has a complete order")
    return reachable[-1], tuple(tuple(sorted(x)) for x in starts)


def layout(profile):
    present = [(k, *(Q(float.fromhex(v)) for v in row)) for k, *row in profile["segments"]]
    names, a, b, c, dt = zip(*(r for r in present if r[-1] > 0), strict=True)
    return names, tuple(zip(a, b, c, strict=True)), dt


def summarize(rows, cuts, budgets):
    answer = {}
    for budget in map(str, budgets):
        for rule, temp, mode, cmp, cutoff in product(ARMS, (5, 25), MODES, COMPARATORS, map(str, cuts)):
            name = f"{rule}/{temp}/{mode}"
            baseline = f"every_order/{temp}/{mode}"
            listed = f"listed/{temp}/{mode}"
            cards = [row["budgets"][budget][name][cmp][cutoff] for row in rows]
            old = [row["controls"][budget][baseline][cmp][cutoff] for row in rows]
            fixed = [row["controls"][budget][listed][cmp][cutoff] for row in rows]
            bounds = [card["bounds_bp"] for card in cards]
            answer.setdefault(budget, {}).setdefault(cutoff, {}).setdefault(name, {})[cmp] = {
                "maximum_fraction_bp": [max(x[i] for x in bounds) for i in (0, 1)],
                "duration_eligible_windows": sum(c["eligible"] > 0 for c in cards),
                "strict_gain_over_every_order": sum(c["bounds_bp"][0] > e["bounds_bp"][1]
                                                    for c, e in zip(cards, old, strict=True)),
                "strict_gap_to_listed": sum(c["bounds_bp"][1] < e["bounds_bp"][0]
                                             for c, e in zip(cards, fixed, strict=True)),
                "equal_bracket_to_listed": sum(c["bounds_bp"] == e["bounds_bp"] for c, e in zip(cards, fixed, strict=True)),
            }
    return answer


def compute(inputs, marker):
    (binding, _, cuts, budgets), archived = inputs
    config, windows, _, spec, files, (original, offset, shift, surface) = binding
    spec = spec | {"label_rates_c": [1, 2, 3]}
    unit, scale = config["fraction_ticks_per_unit"], config["root_mass_ticks_per_unit"]
    factor = Q(config["active_cell_mass_fraction"])
    mass = Q(str(spec["models"][MODEL]["listed_mass_kg"]))
    tapes = selected_traces(spec, files)
    waves = {}
    for key, tape in tapes.items():
        lanes = []
        for sign in (-1, 1):
            wave = rates.Waveform([x[:3] for x in tape], mass, sign*offset, original)
            lanes.append((wave, VoltagePrefix(wave), rates.surface_limit(tape, surface, -sign*shift)))
        waves[key] = lanes

    @cache
    def capacities(names, durations, rule, budget, temp):
        _, starts = support(names, durations, rule)
        domains = [union((s, s + d + budget) for s in group) for d, group in zip(durations, starts, strict=True)]
        horizon = sum(durations) + budget
        observations = {}
        for key, lanes in waves.items():
            if key[2] == temp:
                observations[key] = [(prefix.ceiling(horizon), thermal, rates.specific_caps(w, horizon, domains))
                                     for w, prefix, thermal in lanes]
        return {mode: {str(cut): rates.prior.alternatives(
                    {key: [p if survives(v, cut) and (mode == "electrical" or thermal >= horizon) else None
                           for v, thermal, p in lanes]
                     for key, lanes in observations.items()}, spec, MODEL, temp, factor)
                for cut in cuts} for mode in MODES}

    rows = []
    for (data, limits, profile), old in zip(windows, archived["rows"], strict=True):
        identity = {k: data[k] for k in IDENTITY}
        require(all(old[k] == v for k, v in identity.items()), "same matched window")
        names, curves, durations = layout(profile)
        dry = Q(data["dry_kg"])
        inner, outer = rates.prior.mass_brackets(dry, limits, scale)
        controls = {b: {tag: {cmp: val["cutoffs"] for cmp, val in panel.items()} for tag, panel in cards.items()}
                    for b, cards in old["budgets"].items()}
        row = identity | {"order_counts": {rule: support(names, durations, rule)[0] for rule in ARMS},
                          "budgets": {str(b): {} for b in budgets}, "controls": controls}
        for budget, rule, temp in product(budgets, ARMS, spec["ambient_c"]):
            key = str(budget)
            for mode, levels in capacities(names, durations, rule, budget, temp).items():
                panels = {cmp: {} for cmp in COMPARATORS}
                reusable = {}
                for cut, pairs in levels.items():
                    for cmp, choices in zip(COMPARATORS, pairs, strict=True):
                        previous = controls[key][f"every_order/{temp}/{mode}"][cmp][cut]
                        listed = controls[key][f"listed/{temp}/{mode}"][cmp][cut]
                        reuse_key = tuple(choices.items())
                        if reuse_key not in reusable:
                            reusable[reuse_key] = rates.prior.envelope(choices, dry, curves, inner, outer, scale, unit)
                        card = reusable[reuse_key]
                        require(card["eligible"] == previous["eligible"] == listed["eligible"]
                                and previous["bounds_bp"][0] <= card["bounds_bp"][1]
                                and card["bounds_bp"][0] <= listed["bounds_bp"][1], "nested power and identical time support")
                        panels[cmp][cut] = card
                row["budgets"][key][f"{rule}/{temp}/{mode}"] = panels
        rows.append(row)
    return marker | {"cells": len(tapes), "cuts_V": cuts, "earlier_budgets_s": budgets,
                     "rows": rows, "summary": summarize(rows, cuts, budgets)}


def admit(freeze, pin):
    require(digest(FREEZE) == pin and read(FREEZE) == freeze, "externally pinned partial chronology method")
    return {"study": freeze["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    path = OUT / "study.json"
    require(read(OUT / "first-attempt.json") == marker and digest(path) == pin, "externally pinned partial chronology outcome")
    return read(path)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--producer-root", type=Path, default=OWNER.parent / "storage-density")
    cli.add_argument("action", choices=("seal", "capture", "replay"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    inputs, freeze = bind(args.producer_root)
    if args.action == "seal":
        save(FREEZE, encode(freeze))
        print(digest(FREEZE))
        return
    marker = admit(freeze, args.freeze_sha256)
    if args.action == "capture":
        OUT.mkdir()
        save(OUT / "first-attempt.json", encode(marker))
        save(OUT / "study.json", encode(compute(inputs, marker)))
    else:
        require(encode(recorded(marker, args.study_sha256)) == encode(compute(inputs, marker)), "byte-identical chronology replay")
    print(digest(OUT / "study.json"))


if __name__ == "__main__":
    main()
