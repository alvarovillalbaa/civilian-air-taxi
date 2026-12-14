"""Bound modeled load under every duration of earlier fixed-rate discharge."""

import argparse
from fractions import Fraction as Q
from functools import cache
from itertools import product
import json
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("cell-trace-mission-2c-v1")
RECEIPT = OWNER / "docs/results/2026/11-27/cell-trace-mission-2c-verification.json"
METHOD = ("README.md", "protocol.json", "run_predischarge.py", "audit_predischarge.py", "tests/test_predischarge.py")
MODES = ("electrical", "surface_5K")
COMPARATORS = ("all_cells", "best_cell")
IDENTITY = ("parent_index", "mission_id", "geometry_id", "architecture")

sys.path.insert(0, str(PARENT))
import run_rates as rates
from run_rates import checked, digest, encode, read, require, save
sys.path.pop(0)


def bind(plan, producer):
    receipt = checked(RECEIPT, plan["parent_receipt_sha256"])
    require(receipt["status"] == "PASS", "admitted parent screen")
    for path, pin in receipt["files_sha256"].items():
        require(digest(OWNER / path) == pin, f"unchanged parent evidence {path}")
    parent = read(PARENT / "protocol.json")
    rates.verify(parent, receipt["freeze_sha256"])
    return rates.bind(parent, producer), read(PARENT / "results/study.json")


def expand(domains, budget):
    """Union over translations between zero and the earlier discharge budget."""
    result = []
    for phase in domains:
        merged = []
        for left, right in phase:
            if merged and left <= merged[-1][1]:
                merged[-1][1] = right + budget
            else:
                merged.append([left, right + budget])
        result.append(merged)
    return result


def waveforms(spec, inputs, limits):
    cutoff, offset, shift, budget = limits
    waves = {}
    for path, labels, sample_count in inputs:
        for key, tape in rates.traces_from(path, spec, labels, sample_count).items():
            mass = Q(str(spec["models"][key[0]]["listed_mass_kg"]))
            load = [point[:3] for point in tape]
            waves[key] = tuple(
                (rates.Waveform(load, mass, sign * offset, cutoff), rates.surface_limit(tape, budget, -sign * shift))
                for sign in (-1, 1)
            )
    return waves


def manifest(plan):
    return {
        "study": plan["study"],
        "before_first_prior_discharge_screen": True,
        "files_sha256": {file: digest(HERE / file) for file in METHOD},
    }


def verify(plan, pin):
    freeze = HERE / "freeze.json"
    require(digest(freeze) == pin and read(freeze) == manifest(plan), "external freeze pin and exact method")


def marker(plan, pin):
    return encode({"exclusive": True, "study": plan["study"], "freeze_sha256": pin})


def summarize(rows, budgets, unit):
    return {
        str(budget): {
            mode: rates.summary([row["budgets"][str(budget)] | {"parent_index": row["parent_index"]}
                                 for row in rows], mode, unit)
            for mode in MODES
        }
        for budget in budgets
    }


def solve(plan, binding, parent, pin):
    config, windows, _, spec, inputs, limits = binding
    waves = waveforms(spec, inputs, limits)
    spec = spec | {"label_rates_c": [1, 2, 3]}
    factor = Q(config["active_cell_mass_fraction"])
    unit, scale = config["fraction_ticks_per_unit"], config["root_mass_ticks_per_unit"]
    budgets = plan["prior_discharge_budgets_s"]

    @cache
    def placements(durations, clock):
        return rates.phase_support(durations, clock == "every_order")

    @cache
    def capacities(durations, clock, budget):
        domains = expand(placements(durations, clock), budget)
        horizon = sum(durations) + budget
        electrical, joint = {}, {}
        for key, variants in waves.items():
            observed = tuple(rates.specific_caps(wave, horizon, domains) for wave, _ in variants)
            electrical[key] = observed
            joint[key] = tuple(caps if horizon <= limit else None
                               for caps, (_, limit) in zip(observed, variants, strict=True))
        return electrical, joint

    rows = []
    controls = 0
    for (original, bounds, profile), archived in zip(windows, parent["rows"], strict=True):
        identity = {key: original[key] for key in IDENTITY}
        require(all(archived[key] == value for key, value in identity.items()), "same parent cohort row")
        dry = Q(original["dry_kg"])
        curves, durations = zip(*rates.prior.phases(profile), strict=True)
        inside, outside = rates.prior.mass_brackets(dry, bounds, scale)
        brackets = dry, curves, inside, outside, scale, unit
        results = {}
        for budget in budgets:
            modes = {mode: {} for mode in MODES}
            for clock, temp, model in product(config["clock_arms"], spec["ambient_c"], sorted(spec["models"])):
                tag = f"{clock}/{temp}/{model}"
                electrical, joint = capacities(durations, clock, budget)
                for mode, caps in zip(MODES, (electrical, joint), strict=True):
                    alternatives = rates.prior.alternatives(caps, spec, model, temp, factor)
                    modes[mode][tag] = {
                        name: rates.prior.envelope(choices, *brackets)
                        for name, choices in zip(COMPARATORS, alternatives, strict=True)
                    }
                    if budget == 0:
                        require(modes[mode][tag] == archived[mode][tag], "exact zero-budget parent comparison")
                        controls += len(COMPARATORS)
            results[str(budget)] = modes
        rows.append(identity | {"budgets": results})
    return {
        "study": plan["study"],
        "freeze_sha256": pin,
        "exact_zero_budget_controls": controls,
        "prior_discharge_budgets_s": budgets,
        "distinct_duration_order_budgets": capacities.cache_info().currsize,
        "rows": rows,
        "summary": summarize(rows, budgets, unit),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--producer-root", type=Path, required=True)
    args = parser.parse_args()
    plan = read(HERE / "protocol.json")
    binding, parent = bind(plan, args.producer_root)
    folder = HERE / "results"
    freeze = HERE / "freeze.json"
    if args.action == "seal":
        require(not folder.exists(), "unattempted version")
        save(freeze, encode(manifest(plan)))
        print(digest(freeze))
        return
    pin = args.freeze_sha256
    verify(plan, pin)
    first, study = folder / "first-attempt.json", folder / "study.json"
    if args.action == "capture":
        folder.mkdir()
        save(first, marker(plan, pin))
        save(study, encode(solve(plan, binding, parent, pin)))
    else:
        require(first.read_bytes() == marker(plan, pin), "exclusive first attempt")
        require(study.read_bytes() == encode(solve(plan, binding, parent, pin)), "byte-identical replay")
    print(json.dumps({"status": "PASS", "study_sha256": digest(study)}))


if __name__ == "__main__":
    main()
