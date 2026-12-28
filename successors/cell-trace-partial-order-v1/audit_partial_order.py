"""Audit legal hold placements and power bounds by explicit permutation."""

import argparse
from fractions import Fraction as Q
from functools import cache
from itertools import permutations, product
from math import isqrt
from pathlib import Path

from run_partial_order import (
    ARMS, COMPARATORS, IDENTITY, MODEL, MODES, OWNER, RESERVES,
    admit, bind, encode, recorded, require, selected_traces, summarize, support,
)
from audit_voltage_cutoff import contact_data, literal_ceiling, permitted
from audit_predischarge import alternatives, check_alternatives, first_at_surface, record


@cache
def enumerate_orders(names, durations, rule):
    found = [set() for _ in names]
    count = 0
    for order in permutations(range(len(names))):
        itinerary = tuple(names[i] for i in order)
        if rule in ("reserve_last", "both") and set(itinerary[-2:]) != set(RESERVES):
            continue
        if rule in ("launch_first", "both") and itinerary[:2] != ("hover", "climb"):
            continue
        count += 1
        start = Q(0)
        for index in order:
            found[index].add(start)
            start += durations[index]
    return count, tuple(tuple(sorted(x)) for x in found)


def explicit_domains(durations, starts, budget):
    result = []
    for duration, (first, *others) in zip(durations, starts, strict=True):
        left, right = first, first + duration + budget
        intervals = []
        for start in others:
            if right < start:
                intervals.append((left, right))
                left = start
            right = start + duration + budget
        result.append(intervals + [(left, right)])
    return result


def audit(inputs, marker, result):
    (binding, _, cuts, budgets), archived = inputs
    config, windows, _, spec, files, (original, offset, shift, surface) = binding
    require(result["cells"] == 36 and tuple(map(Q, result["cuts_V"])) == cuts and tuple(result["earlier_budgets_s"]) == budgets
            and all(result[k] == v for k, v in marker.items()), "study identity")
    factor = Q(config["active_cell_mass_fraction"])
    scale, unit = config["root_mass_ticks_per_unit"], config["fraction_ticks_per_unit"]
    mass = Q(str(spec["models"][MODEL]["listed_mass_kg"]))
    tapes = selected_traces(spec, files)
    require(len(tapes) == 36, "exact trace roster")
    traces = {}
    for key, tape in tapes.items():
        traces[key] = []
        for sign in (-1, 1):
            _, scan = record([r[:3] for r in tape], mass, original, sign*offset)
            traces[key].append((contact_data(tape, sign*offset), first_at_surface(tape, surface, -sign*shift), scan))

    @cache
    def evidence(names, durations, rule, budget, temp):
        count, starts = enumerate_orders(names, durations, rule)
        require((count, starts) == support(names, durations, rule), "complete topological support")
        domains = explicit_domains(durations, starts, budget)
        end = sum(durations) + budget
        tables = {}
        for key, lanes in traces.items():
            if key[2] != temp:
                continue
            boundaries = []
            for shifted, thermal, scan in lanes:
                limit = literal_ceiling(shifted, end)
                powers = tuple(factor * min(scan(a, b) for a, b in intervals) for intervals in domains) if permitted(limit, original) else None
                boundaries.append((limit, thermal, powers))
            tables[key] = boundaries
        return {
            (mode, str(cut)): alternatives(
                {key: [p if permitted(v, cut) and (mode == "electrical" or t >= end) else None for v, t, p in data]
                 for key, data in tables.items()}, spec, MODEL, temp)
            for mode, cut in product(MODES, cuts)
        }

    certified = exclusions = 0
    templates = set()
    for (data, limits, profile), old, row in zip(windows, archived["rows"], result["rows"], strict=True):
        require(all(data[k] == old[k] == row[k] for k in IDENTITY), "exact structural window identity")
        controls = {b: {tag: {cmp: val["cutoffs"] for cmp, val in panel.items()} for tag, panel in cards.items()}
                    for b, cards in old["budgets"].items()}
        require(controls == row["controls"], "immutable listed and every-order comparisons")
        parts = [(n, *(Q(float.fromhex(x)) for x in raw)) for n, *raw in profile["segments"]]
        parts = [p for p in parts if p[-1] > 0]
        names = tuple(p[0] for p in parts)
        curves = tuple(p[1:4] for p in parts)
        durations = tuple(p[4] for p in parts)
        templates.add((names, durations))
        require(row["order_counts"] == {rule: enumerate_orders(names, durations, rule)[0] for rule in ARMS},
                "complete counts of admitted orders")
        dry = Q(data["dry_kg"])
        inner = tuple(map(Q, limits["inner_kg"]))
        low, high = [(Q(x) + dry) * scale**2 for x in limits["outer_kg"]]
        hi = isqrt(int(high))
        outer = isqrt(int(low)), hi + (hi**2 != high)
        tags = {f"{rule}/{temp}/{mode}" for rule, temp, mode in product(ARMS, spec["ambient_c"], MODES)}
        require(set(row["budgets"]) == set(map(str, budgets)) and all(set(v) == tags for v in row["budgets"].values()),
                "full budget and order design")
        for budget, rule, temp in product(budgets, ARMS, spec["ambient_c"]):
            key = str(budget)
            for (mode, cut), pairs in evidence(names, durations, rule, budget, temp).items():
                group = row["budgets"][key][f"{rule}/{temp}/{mode}"]
                require(set(group) == set(COMPARATORS) and all(set(v) == set(map(str, cuts)) for v in group.values()),
                        "complete voltage and specimen roles")
                for cmp, choices in zip(COMPARATORS, pairs, strict=True):
                    saved = group[cmp][cut]
                    base = controls[key][f"every_order/{temp}/{mode}"][cmp][cut]
                    listed = controls[key][f"listed/{temp}/{mode}"][cmp][cut]
                    require(saved["eligible"] == base["eligible"] == listed["eligible"]
                            and saved["bounds_bp"][1] >= base["bounds_bp"][0]
                            and saved["bounds_bp"][0] <= listed["bounds_bp"][1], "nested chronology and unchanged durations")
                    exclusions += check_alternatives(saved, choices, unit, scale, dry, inner, outer, curves)
                    certified += 1
    require(certified == 36432 and encode(summarize(result["rows"], cuts, budgets)) == encode(result["summary"]),
            "complete independent comparison and summaries")
    return {"status": "PASS", "measured_traces": len(tapes), "structural_windows": len(windows),
            "unique_duration_templates": len(templates), "explicit_order_domains_checked": evidence.cache_info().currsize,
            "power_brackets_checked": certified, "cubic_exclusions_checked": exclusions}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--producer-root", type=Path, default=OWNER.parent / "storage-density")
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    args = cli.parse_args()
    inputs, freeze = bind(args.producer_root)
    marker = admit(freeze, args.freeze_sha256)
    report = audit(inputs, marker, recorded(marker, args.study_sha256))
    print(encode(report | {"study_sha256": args.study_sha256}).decode(), end="")


if __name__ == "__main__":
    main()
