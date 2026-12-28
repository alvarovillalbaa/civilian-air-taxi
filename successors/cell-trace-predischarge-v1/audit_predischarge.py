"""Audit extended hold placements and the continuous mass bounds."""

import argparse
from collections import Counter
from fractions import Fraction as Q
from functools import cache
from itertools import permutations, product
from math import isqrt
from pathlib import Path
import sys

from run_predischarge import (
    COMPARATORS, HERE, IDENTITY, MODES, PARENT, bind, digest, encode, marker, rates, read, require, verify,
)

sys.path.insert(0, str(rates.BASE))
from audit import check_alternatives, record
sys.path.pop(0)
sys.path.insert(0, str(PARENT))
from audit_rates import first_at_surface
sys.path.pop(0)


@cache
def hold_starts(durations, clock):
    starts = [set() for _ in durations]
    orders = permutations(range(len(durations))) if clock == "every_order" else [range(len(durations))]
    for order in orders:
        start = Q(0)
        for index in order:
            starts[index].add(start)
            start += durations[index]
    return tuple(tuple(sorted(phase)) for phase in starts)


def explicit_domains(durations, clock, budget):
    for duration, starts in zip(durations, hold_starts(durations, clock), strict=True):
        left, *rest = starts
        right = left + duration + budget
        intervals = []
        for start in rest:
            if start > right:
                intervals.append((left, right))
                left = start
            right = start + duration + budget
        yield intervals + [(left, right)]


def independent_records(spec, inputs, limits):
    cutoff, offset, shift, allowance = limits
    records = {}
    for path, rates_c, count in inputs:
        for key, trace in rates.traces_from(path, spec, rates_c, count).items():
            mass = Q(str(spec["models"][key[0]]["listed_mass_kg"]))
            records[key] = []
            for sign in (-1, 1):
                voltage, scan = record([sample[:3] for sample in trace], mass, cutoff, sign * offset)
                surface = first_at_surface(trace, allowance, -sign * shift)
                records[key].append((voltage, min(voltage, surface), scan))
    return records


def alternatives(tables, spec, model, temperature):
    common, individual = {}, {}
    for rate in (1, 2, 3):
        low = []
        for sample in spec["cells"]:
            damped, favorable = tables[model, sample, temperature, rate]
            low.append(damped)
            if favorable is not None:
                individual[sample, rate] = favorable
        if None not in low:
            common[rate,] = tuple(map(min, zip(*low, strict=True)))
    return common, individual


def check_totals(result, budgets, tags, unit):
    summary = result["summary"]
    require(set(summary) == {str(d) for d in budgets}, "complete budget summary")
    for budget, mode in product(budgets, MODES):
        published = summary[str(budget)][mode]
        require(set(published) == tags, "complete cohort summary")
        for tag, name in product(tags, COMPARATORS):
            cases = [(r["parent_index"], r["budgets"][str(budget)][mode][tag][name]) for r in result["rows"]]
            cards = [card for _, card in cases]
            ranges = [card["bounds_bp"] for card in cards]
            best_index, _ = max(cases, key=lambda item: item[1]["bounds_bp"])
            require(published[tag][name] == {
                "maximum_bracket_bp": [max(lo for lo, _ in ranges), max(hi for _, hi in ranges)],
                "best_witness_parent_index": best_index,
                "full_demand_passes": sum(lo == unit for lo, _ in ranges),
                "full_demand_excluded": sum(hi < unit for _, hi in ranges),
                "no_recorded_horizon": sum(card["eligible"] == 0 for card in cards),
                "positive_lower": sum(lo > 0 for lo, _ in ranges),
                "winning_rate_counts_on_positive_fraction": dict(Counter(
                    str(card["trace_choice"][-1]) for card in cards if card["bounds_bp"][0] > 0
                )),
            }, "summary agrees with each audited cohort")


def audit(plan, binding, parent, result, pin):
    config, windows, _, spec, inputs, limits = binding
    records = independent_records(spec, inputs, limits)
    factor = Q(config["active_cell_mass_fraction"])
    scale, unit = config["root_mass_ticks_per_unit"], config["fraction_ticks_per_unit"]
    cohorts = list(product(config["clock_arms"], spec["ambient_c"], spec["models"]))
    tags = {f"{clock}/{temp}/{model}" for clock, temp, model in cohorts}
    budgets = plan["prior_discharge_budgets_s"]
    require(result["study"] == plan["study"] and result["freeze_sha256"] == pin
            and result["prior_discharge_budgets_s"] == budgets, "registered study and budgets")

    @cache
    def screens(durations, clock, earlier):
        domains = list(explicit_domains(durations, clock, earlier))
        horizon = sum(durations) + earlier
        values = [{}, {}]
        for key, variants in records.items():
            electric, joint = [], []
            for electrical, combined, scan in variants:
                caps = (tuple(factor * min(scan(left, right) for left, right in intervals)
                              for intervals in domains) if electrical >= horizon else None)
                electric.append(caps)
                joint.append(caps if combined >= horizon else None)
            values[0][key], values[1][key] = electric, joint
        return values

    checks = Counter()
    effects = {}
    for (base, bounds, profile), reference, row in zip(windows, parent["rows"], result["rows"], strict=True):
        require(all(base[k] == reference[k] == row[k] for k in IDENTITY), "same structural mass window")
        by_budget = row["budgets"]
        require(set(by_budget) == {str(d) for d in budgets}, "all registered durations")
        dry = Q(base["dry_kg"])
        inner = tuple(map(Q, bounds["inner_kg"]))
        low_squared, high_squared = [(Q(x) + dry) * scale**2 for x in bounds["outer_kg"]]
        high_tick = isqrt(int(high_squared))
        outer = isqrt(int(low_squared)), high_tick + (high_tick**2 != high_squared)
        segments = [(name, *(Q(float.fromhex(value)) for value in rest)) for name, *rest in profile["segments"]]
        curves = tuple((a, b, c) for _, a, b, c, duration in segments if duration > 0)
        durations = tuple(duration for *_, duration in segments if duration > 0)
        for earlier in budgets:
            current = by_budget[str(earlier)]
            require(set(current) == set(MODES)
                    and all(set(current[mode]) == tags for mode in MODES), "all cohort and limit arms")
            for clock, temp, model in cohorts:
                tag = f"{clock}/{temp}/{model}"
                tables = screens(durations, clock, earlier) if earlier else (None, None)
                for mode, table in zip(MODES, tables, strict=True):
                    cards = current[mode][tag]
                    require(set(cards) == set(COMPARATORS), "both specimen comparators")
                    if not earlier:
                        require(cards == reference[mode][tag], "inherited zero-budget results")
                        checks["exact_zero_budget_controls"] += len(COMPARATORS)
                        continue
                    for name, options in zip(COMPARATORS, alternatives(table, spec, model, temp), strict=True):
                        card = cards[name]
                        checks["independent_cubic_exclusions"] += check_alternatives(
                            card, options, unit, scale, dry, inner, outer, curves)
                        checks["independent_shifted_comparisons"] += 1
                        checks["independent_positive_witnesses"] += card["bounds_bp"][0] > 0
                        before = by_budget["0"][mode][tag][name]
                        require(card["eligible"] <= before["eligible"]
                                and card["bounds_bp"][0] <= before["bounds_bp"][1],
                                "nested earlier-discharge support")
                        counts = effects.setdefault(f"{earlier}/{clock}/{mode}/{name}", Counter())
                        counts["cohort_windows"] += 1
                        counts["horizon_lost"] += before["eligible"] > 0 and card["eligible"] == 0
                        counts["strict_loss_with_surviving_horizon"] += (
                            card["eligible"] > 0 and card["bounds_bp"][1] < before["bounds_bp"][0])
    # Zero-duration numerical evidence comes from the pinned parent's independent audit.
    require(result["exact_zero_budget_controls"] == checks["exact_zero_budget_controls"]
            and result["distinct_duration_order_budgets"] == screens.cache_info().currsize
            + hold_starts.cache_info().currsize, "complete independent comparisons")
    check_totals(result, budgets, tags, unit)
    return {"status": "PASS", "distinct_measured_traces": len(records), "checked_mass_windows": len(windows),
            "effects_relative_to_zero": effects, **checks}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--producer-root", type=Path, required=True)
    parser.add_argument("--freeze-sha256", required=True)
    args = parser.parse_args()
    protocol = read(HERE / "protocol.json")
    verify(protocol, args.freeze_sha256)
    result_folder = HERE / "results"
    require((result_folder / "first-attempt.json").read_bytes() == marker(protocol, args.freeze_sha256),
            "exclusive first attempt")
    bindings, baseline = bind(protocol, args.producer_root)
    study = result_folder / "study.json"
    report = audit(protocol, bindings, baseline, read(study), args.freeze_sha256)
    print(encode(report | {"study_sha256": digest(study)}).decode(), end="")
