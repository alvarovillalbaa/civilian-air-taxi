"""Measure cutoff sensitivity on the inherited LG M50 load ledger."""

import argparse
from bisect import bisect_left
from fractions import Fraction as Q
from functools import cache
from itertools import accumulate, product
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("cell-trace-predischarge-v1")
sys.path.insert(0, str(PARENT))
import run_predischarge as parent
from run_predischarge import COMPARATORS, IDENTITY, MODES, digest, encode, rates, read, require, save

RECEIPT = OWNER / "docs/results/2026/11-27/cell-trace-predischarge-verification.json"
BAND = "docs/results/2026/11-28/m50-temperature-cutoff-verification.json"
METHOD = ("README.md", "protocol.json", "run_voltage_cutoff.py", "audit_voltage_cutoff.py")
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
MODEL = "NMC"


def bind(producer):
    plan = read(HERE / "protocol.json")
    require(digest(RECEIPT) == plan["parent_receipt_sha256"]
            and digest(producer / BAND) == plan["producer_band_receipt_sha256"], "pinned consumer and producer receipts")
    receipt, band = read(RECEIPT), read(producer / BAND)
    for root, item in ((OWNER, receipt), (producer, band)):
        require(item["status"] == "PASS" and all(digest(root / p) == h for p, h in item["files_sha256"].items()),
                "bound evidence and method")
    source_plan = read(PARENT / "protocol.json")
    parent.verify(source_plan, receipt["freeze_sha256"])
    require((PARENT / "results/first-attempt.json").read_bytes() == parent.marker(source_plan, receipt["freeze_sha256"]),
            "exclusive accepted parent capture")
    binding, _ = parent.bind(source_plan, producer)
    prior = read(PARENT / "results/study.json")
    cuts = tuple(map(Q, plan["voltage_cutoffs_V"]))
    budgets = tuple(plan["earlier_fixed_rate_budgets_s"])
    require(cuts == (binding[-1][0], Q(31, 10), Q(16, 5))
            and (cuts[0], cuts[-1]) == tuple(Q(str(x)) for x in band["source"]["cutoff_band_V"])
            and budgets == (0, 300) and all(x in prior["prior_discharge_budgets_s"] for x in budgets)
            and len(binding[1]) == len(prior["rows"]) == 253 and len(binding[3]["cells"]) == 6,
            "inherited LG M50 scope and diagnostic range")
    freeze = {"study": plan["study"], "parent_receipt_sha256": plan["parent_receipt_sha256"],
              "producer_band_receipt_sha256": plan["producer_band_receipt_sha256"],
              "files_sha256": {p: digest(HERE / p) for p in METHOD}}
    return (binding, prior, cuts, budgets), freeze


class VoltagePrefix:
    def __init__(self, wave):
        self.times, self.voltage = wave.times, wave.voltage
        self.minima = tuple(accumulate(wave.voltage, min))

    def ceiling(self, horizon):
        if horizon > self.times[-1]:
            return None
        j = bisect_left(self.times, horizon)
        if j == 0:
            return self.voltage[0], True
        weight = (horizon - self.times[j-1]) / (self.times[j] - self.times[j-1])
        terminal = self.voltage[j-1] * (1-weight) + self.voltage[j] * weight
        minimum = self.minima[j-1]
        return min(terminal, minimum), terminal < minimum


def survives(ceiling, cutoff):
    return ceiling is not None and (cutoff < ceiling[0] or cutoff == ceiling[0] and ceiling[1])


def choice_ceilings(table, cells, temperature):
    common, individual = {}, {}
    for rate in (1, 2, 3):
        lower = []
        for cell in cells:
            adverse, favorable = table[MODEL, cell, temperature, rate]
            lower.append(adverse)
            if favorable is not None:
                individual[cell, rate] = favorable
        if all(c is not None for c in lower):
            common[rate,] = min(lower)
    return common, individual


def selected_traces(spec, inputs):
    return {key: tape for path, labels, count in inputs for key, tape in rates.traces_from(path, spec, labels, count).items()
            if key[0] == MODEL}


def summaries(rows, cuts, budgets):
    output = {}
    for budget in budgets:
        output[str(budget)] = by_cutoff = {}
        for cutoff in cuts:
            key = str(cutoff)
            by_cutoff[key] = by_tag = {}
            for tag in rows[0]["budgets"][str(budget)]:
                by_tag[tag] = {}
                for comparator in COMPARATORS:
                    cases = [row["budgets"][str(budget)][tag][comparator] for row in rows]
                    base = [c["cutoffs"][str(cuts[0])] for c in cases]
                    cards = [c["cutoffs"][key] for c in cases]
                    by_tag[tag][comparator] = {
                        "maximum_fraction_bp": [max(c["bounds_bp"][i] for c in cards) for i in (0, 1)],
                        "duration_eligible_windows": sum(c["eligible"] > 0 for c in cards),
                        "duration_lost_relative_to_3V": sum(a["eligible"] > 0 and b["eligible"] == 0
                                                           for a, b in zip(base, cards, strict=True)),
                        "strict_power_fraction_loss_with_duration": sum(b["eligible"] > 0 and b["bounds_bp"][1] < a["bounds_bp"][0]
                                                                      for a, b in zip(base, cards, strict=True)),
                    }
    return output


def compute(inputs, marker):
    binding, prior, cuts, budgets = inputs
    config, windows, _, spec, files, (original, offset, shift, surface) = binding
    spec = spec | {"label_rates_c": [1, 2, 3]}
    scale, unit = config["root_mass_ticks_per_unit"], config["fraction_ticks_per_unit"]
    factor = Q(config["active_cell_mass_fraction"])
    mass = Q(str(spec["models"][MODEL]["listed_mass_kg"]))
    tapes = selected_traces(spec, files)
    require(len(tapes) == 36, "36 matched LG M50 traces")
    waves = {}
    for key, tape in tapes.items():
        lanes = []
        for sign in (-1, 1):
            wave = rates.Waveform([p[:3] for p in tape], mass, sign*offset, original)
            lanes.append((wave, VoltagePrefix(wave), rates.surface_limit(tape, surface, -sign*shift)))
        waves[key] = lanes

    @cache
    def options(durations, clock, budget, temperature):
        domains = parent.expand(rates.phase_support(durations, clock == "every_order"), budget)
        horizon = sum(durations) + budget
        observed, electrical, joint = {}, {}, {}
        for key, lanes in waves.items():
            if key[2] != temperature:
                continue
            phase_power, ceilings, combined = [], [], []
            for wave, prefix, thermal in lanes:
                ceiling = prefix.ceiling(horizon)
                require(survives(ceiling, original) == (horizon <= wave.limit), "inherited first-hit boundary")
                caps = rates.specific_caps(wave, horizon, domains)
                phase_power.append(caps)
                valid = ceiling if caps is not None else None
                ceilings.append(valid)
                combined.append(valid if horizon <= thermal else None)
            observed[key] = phase_power
            electrical[key], joint[key] = ceilings, combined
        output = {}
        for mode, limits in zip(MODES, (electrical, joint), strict=True):
            ceilings = choice_ceilings(limits, spec["cells"], temperature)
            capacities = {k: [a if c is not None else None for a, c in zip(observed[k], u, strict=True)]
                          for k, u in limits.items()}
            choices = rates.prior.alternatives(capacities, spec, MODEL, temperature, factor)
            output[mode] = tuple(zip(ceilings, choices, strict=True))
        return output

    rows = []
    for (data, masses, profile), earlier in zip(windows, prior["rows"], strict=True):
        identity = {k: data[k] for k in IDENTITY}
        require(all(earlier[k] == v for k, v in identity.items()), "identical structural window and profile")
        dry = Q(data["dry_kg"])
        curves, durations = zip(*rates.prior.phases(profile), strict=True)
        inner, outer = rates.prior.mass_brackets(dry, masses, scale)
        cards = {}
        for budget in budgets:
            label = str(budget)
            cards[label] = {}
            for clock, temp in product(config["clock_arms"], spec["ambient_c"]):
                for mode, families in options(durations, clock, budget, temp).items():
                    tag = f"{clock}/{temp}/{mode}"
                    cards[label][tag] = {}
                    for comparator, (ceilings, available_power) in zip(COMPARATORS, families, strict=True):
                        require(set(ceilings) == set(available_power), "same nominal eligible options")
                        by_cutoff = {}
                        resolved = {}
                        for cutoff in cuts:
                            choices = tuple(k for k in available_power if survives(ceilings[k], cutoff))
                            if choices not in resolved:
                                resolved[choices] = rates.prior.envelope({k: available_power[k] for k in choices},
                                                                          dry, curves, inner, outer, scale, unit)
                            by_cutoff[str(cutoff)] = resolved[choices]
                        require(by_cutoff[str(original)] == earlier["budgets"][label][mode][f"{clock}/{temp}/{MODEL}"][comparator],
                                "exact baseline parity")
                        cards[label][tag][comparator] = {"duration_ceiling_V_and_attained": max(ceilings.values(), default=None),
                                                         "cutoffs": by_cutoff}
        rows.append(identity | {"budgets": cards})
    return marker | {"cell_model": MODEL, "source_samples": sum(map(len, tapes.values())), "traces": len(tapes),
                     "cutoff_V": cuts, "budgets_s": budgets, "rows": rows, "summary": summaries(rows, cuts, budgets)}


def admit(freeze, pin):
    require(digest(FREEZE) == pin and read(FREEZE) == freeze, "externally pinned voltage cutoff method")
    return {"study": freeze["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    path = OUT / "study.json"
    require(read(OUT / "first-attempt.json") == marker and digest(path) == pin, "externally pinned voltage cutoff outcome")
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
        expected = recorded(marker, args.study_sha256)
        require(encode(expected) == encode(compute(inputs, marker)), "byte-identical voltage cutoff replay")
    print(digest(OUT / "study.json"))


if __name__ == "__main__":
    main()
