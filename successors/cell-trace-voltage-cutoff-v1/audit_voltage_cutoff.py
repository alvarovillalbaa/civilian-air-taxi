"""Independently check first contacts, hold support and continuous mass bounds."""

import argparse
from bisect import bisect_left
from fractions import Fraction as Q
from functools import cache
from itertools import product
from math import isqrt
from pathlib import Path

from run_voltage_cutoff import (
    COMPARATORS, IDENTITY, MODEL, MODES, OWNER, admit, bind, encode, recorded, require, selected_traces, summaries,
)
from audit_predischarge import alternatives, check_alternatives, explicit_domains, first_at_surface, record


def contact_data(tape, offset):
    origin = tape[0][0]
    times, volts = zip(*((t - origin, v + offset) for t, v, _, _ in tape), strict=True)
    return times, volts


def literal_ceiling(trace, duration):
    times, volts = trace
    if duration > times[-1]:
        return None
    i = bisect_left(times, duration)
    if i == 0:
        return volts[0], True
    v = ((times[i] - duration) * volts[i - 1] + (duration - times[i - 1]) * volts[i]) / (times[i] - times[i-1])
    return min((v, True), min((x, False) for x in volts[:i]))


def permitted(bound, cutoff):
    return bound is not None and bound >= (cutoff, True)


def available_ceiling(ceiling, available, cells, temp, comparator):
    if comparator == "best_cell":
        return max((ceiling[MODEL, cell, temp, rate][1] for cell, rate in available), default=None)
    return max((min(ceiling[MODEL, cell, temp, rate][0] for cell in cells)
                for (rate,) in available), default=None)


def audit(inputs, marker, result):
    binding, previous, cuts, budgets = inputs
    config, windows, _, spec, files, (original, offset, shift, surface) = binding
    factor = Q(config["active_cell_mass_fraction"])
    scale, unit = config["root_mass_ticks_per_unit"], config["fraction_ticks_per_unit"]
    mass = Q(str(spec["models"][MODEL]["listed_mass_kg"]))
    tapes = selected_traces(spec, files)
    require(result["traces"] == len(tapes) == 36 and result["source_samples"] == sum(map(len, tapes.values()))
            and result["cell_model"] == MODEL and all(result[k] == v for k, v in marker.items())
            and tuple(map(Q, result["cutoff_V"])) == cuts and tuple(result["budgets_s"]) == budgets,
            "same source, method, cutoffs and budgets")
    lanes = {}
    for key, tape in tapes.items():
        lanes[key] = []
        for sign in (-1, 1):
            voltage, scan = record([p[:3] for p in tape], mass, original, sign*offset)
            thermal = first_at_surface(tape, surface, -sign*shift)
            lanes[key].append((contact_data(tape, sign*offset), voltage, thermal, scan))

    @cache
    def independent(durations, clock, budget, temp):
        horizon = sum(durations) + budget
        domains = list(explicit_domains(durations, clock, budget))
        powers, limits = {}, {}
        for key, choices in lanes.items():
            if key[2] != temp:
                continue
            vectors, boundaries = [], []
            for trace, stop, thermal, scan in choices:
                ceiling = literal_ceiling(trace, horizon)
                eligible = permitted(ceiling, original)
                require(eligible == (horizon <= stop), "direct 3 V stop and cutoff ceiling agree")
                values = (tuple(factor * min(scan(a, b) for a, b in domain) for domain in domains) if eligible else None)
                vectors.append(values)
                boundaries.append((ceiling if eligible else None, ceiling if eligible and horizon <= thermal else None))
            powers[key], limits[key] = vectors, boundaries
        return powers, limits

    nominal = brackets = ceilings = exclusions = 0
    for (data, masses, profile), earlier, row in zip(windows, previous["rows"], result["rows"], strict=True):
        require(all(data[k] == earlier[k] == row[k] for k in IDENTITY)
                and set(row["budgets"]) == set(map(str, budgets)), "same exact continuous structural window")
        dry = Q(data["dry_kg"])
        inner = tuple(map(Q, masses["inner_kg"]))
        low, high = [(Q(q) + dry) * scale**2 for q in masses["outer_kg"]]
        high_tick = isqrt(int(high))
        outer = isqrt(int(low)), high_tick + (high_tick**2 != high)
        segments = [tuple(Q(float.fromhex(x)) for x in rest) for _, *rest in profile["segments"]]
        curves, durations = zip(*((v[:3], v[3]) for v in segments if v[3] > 0), strict=True)
        tags = {f"{clock}/{t}/{mode}" for clock, t, mode in product(config["clock_arms"], spec["ambient_c"], MODES)}
        for budget in budgets:
            require(set(row["budgets"][str(budget)]) == tags, "registered clock, temperature and surface combinations")
            for clock, temp in product(config["clock_arms"], spec["ambient_c"]):
                powers, limits = independent(durations, clock, budget, temp)
                for index, mode in enumerate(MODES):
                    tag = f"{clock}/{temp}/{mode}"
                    panel = row["budgets"][str(budget)][tag]
                    require(set(panel) == set(COMPARATORS), "two comparator roles")
                    bases = {k: [lane[index] for lane in values] for k, values in limits.items()}
                    by_level = {}
                    for cut in cuts:
                        table = {k: [v if permitted(c, cut) else None for c, v in zip(cs, powers[k], strict=True)]
                                 for k, cs in bases.items()}
                        by_level[str(cut)] = alternatives(table, spec, MODEL, temp)
                    for j, comparator in enumerate(COMPARATORS):
                        row_card = panel[comparator]
                        end = available_ceiling(bases, by_level[str(original)][j], spec["cells"], temp, comparator)
                        require(encode(end) == encode(row_card["duration_ceiling_V_and_attained"])
                                and set(row_card["cutoffs"]) == set(by_level), "exact interval ceiling and endpoint inclusion")
                        old = earlier["budgets"][str(budget)][mode][f"{clock}/{temp}/{MODEL}"][comparator]
                        require(row_card["cutoffs"][str(original)] == old, "same original comparison")
                        nominal += 1
                        ceilings += 1
                        for cut in cuts[1:]:
                            card = row_card["cutoffs"][str(cut)]
                            exclusions += check_alternatives(card, by_level[str(cut)][j], unit, scale, dry, inner, outer, curves)
                            require(card["eligible"] <= old["eligible"] and card["bounds_bp"][0] <= old["bounds_bp"][1],
                                    "every voltage extension remains a subset of the original support")
                            brackets += 1
    require(nominal == ceilings == 8096 and brackets == 16192
            and encode(result["summary"]) == encode(summaries(result["rows"], cuts, budgets)), "complete audited comparisons")
    return {"status": "PASS", "matched_traces": len(tapes), "source_samples": result["source_samples"],
            "structural_windows": len(windows), "nominal_parity_checks": nominal, "duration_ceilings_checked": ceilings,
            "higher_cutoff_comparisons": brackets, "cubic_exclusions_checked": exclusions}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--producer-root", type=Path, default=OWNER.parent / "storage-density")
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    args = cli.parse_args()
    inputs, freeze = bind(args.producer_root)
    marker = admit(freeze, args.freeze_sha256)
    result = audit(inputs, marker, recorded(marker, args.study_sha256))
    print(encode(result | {"study_sha256": args.study_sha256}).decode(), end="")


if __name__ == "__main__":
    main()
