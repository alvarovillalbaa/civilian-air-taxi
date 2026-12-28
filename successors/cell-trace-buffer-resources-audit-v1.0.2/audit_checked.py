"""Check the original resource certificates with lower-to-upper deficit bounds."""

import argparse
from collections import Counter
from fractions import Fraction as Q
from itertools import product
from math import floor
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ORIGINAL = HERE.with_name("cell-trace-buffer-resources-v1.0.1")
sys.path.insert(0, str(ORIGINAL))
import run_corrected as calculation
from run_corrected import IDENTITY, MODEL, digest, encode, read, require, save, summarize
from audit_resources import WITNESSES, bounds, displacement, flow_enclosure, source_table
from audit_energy_buffer import itineraries

METHOD = ("README.md", "protocol.json", "audit_checked.py", "tests/test_bound_order.py")
FREEZE = HERE / "freeze.json"


def shortfall_bounds(changes):
    """The upper-flow history minimizes both stock shortfalls."""
    lower_flow, upper_flow = zip(*changes, strict=True)
    return displacement(upper_flow), displacement(lower_flow)


def reconstruct(data, profile, design, expected, shift, label, plan, binding, records, counts):
    config, _, _, spec, _, _ = binding
    segments = [(name, *(Q.from_float(float.fromhex(v)) for v in raw)) for name, *raw in profile["segments"]]
    active_segments = [segment for segment in segments if segment[-1]]
    labels, a, b, c, durations = zip(*active_segments, strict=True)
    paths = itineraries(labels, durations, plan["grid_s"])
    temp, mode, comparator = label.split("/")
    d = design["budgets"]["0"][f"both/{temp}/{mode}"][comparator]["3"]
    root = Q(d["root_mass_witness"], config["root_mass_ticks_per_unit"])
    active = (root*root-Q(data["dry_kg"]))*Q(config["active_cell_mass_fraction"])
    demand = [x*root**3+y*root**2+z for x, y, z in zip(a, b, c, strict=True)]
    rate = d["trace_choice"][-1]
    if comparator == "all_cells":
        selected = [records[(MODEL, cell, int(temp), rate), -1] for cell in spec["cells"]]
    else:
        selected = [records[(MODEL, d["trace_choice"][0], int(temp), rate), 1]]
    evidence = []
    for (scan, source), (holds, cells) in product(selected, paths):
        cheapest = [(j, scan(a+shift, b+shift)*active) for a, b, j in holds]
        slots = [(j, b-a, *(v*active for v in source(a+shift, b+shift))) for a, b, j in cells]
        evidence.append((cheapest, slots))
        counts["independent_specimen_orders"] += 1
    for target in expected["targets"].values():
        loads = [w*Q(target["load_bp"], 10000) for w in demand]
        needed = max(Q(0), *(loads[j]-p for extrema, _ in evidence for j, p in extrema))
        quoted = target["discharge_W"]
        require(quoted[0] <= needed <= quoted[1], "independently enclosed converter rating")
        for arm, (c, d, ratio) in plan["arms"].items():
            cap = None if ratio is None else floor(max(demand)*ratio/100)
            ref_prefix = [0, 0]
            ref_deficit = [0, 0]
            for _, cells in evidence:
                changes = [flow_enclosure(p-loads[j], q-loads[j], e-dt*loads[j], dt, Q(c, 20), Q(d, 20), cap)
                           for j, dt, p, q, e in cells]
                for k, (prefix, drawdown) in enumerate(shortfall_bounds(changes)):
                    ref_prefix[k] = max(ref_prefix[k], prefix)
                    ref_deficit[k] = max(ref_deficit[k], drawdown)
                counts["independent_flow_cells"] += len(changes)
            card = target["arms"][arm]
            lo, hi = card["empty_prefix_deficit_J"]
            require(lo*1000 <= ref_prefix[0] <= ref_prefix[1] <= hi*1000, "independently enclosed empty prefix")
            if card["capacity_J"] is not None:
                lo, hi = card["capacity_J"]
                require(lo*1000 <= ref_deficit[0] <= ref_deficit[1] <= hi*1000, "independently enclosed storage capacity")
            counts["independent_resource_certificates"] += 1


def audit(inputs, marker, result):
    plan, (_, binding, designs), archive = inputs
    require(all(result[k] == v for k, v in marker.items()), "same frozen identity")
    records = source_table(binding)
    counts = Counter()
    for (data, _, profile), design, old, actual in zip(binding[1], designs["rows"], archive["rows"],
                                                      result["rows"], strict=True):
        require(all(data[key] == old[key] == actual[key] for key in IDENTITY), "identical cohort order")
        require(actual["offsets"].keys() == old["offsets"].keys(), "identical offsets")
        counts["windows"] += 1
        for shift, panels in old["offsets"].items():
            require(actual["offsets"][shift].keys() == panels.keys(), "identical cohort categories")
            for label, parent in panels.items():
                case = actual["offsets"][shift][label]
                counts["panels"] += 1
                require(case["status"] == parent["status"], "preserved horizon status")
                if parent["status"] != "eligible":
                    require(case == parent, "retained refusal details")
                    continue
                counts["eligible"] += 1
                for percent in plan["recovered_gain_percent"]:
                    lo, hi = parent["power_bp"][1], parent["buffer_bp"][0]
                    target = case["targets"][str(percent)]
                    require(target["load_bp"] == floor((hi*percent+lo*(100-percent))/Q(100)), "frozen target")
                    power = target["discharge_W"]
                    require(bounds(power) and power[1]-power[0] <= 2, "discharge-power rounding")
                    require(target["arms"].keys() == plan["arms"].keys(), "all declared arms")
                    previous = 0
                    for arm in ("ideal", "losses", "losses_limited_charge"):
                        outcome = target["arms"][arm]
                        prefix, capacity = outcome["empty_prefix_deficit_J"], outcome["capacity_J"]
                        expected = "prefix_failure" if prefix[0] else "indeterminate"
                        if arm == "ideal" or not prefix[1]:
                            expected = "feasible"
                        require(bounds(prefix) and previous <= prefix[1] and outcome["status"] == expected,
                                "prefix classification and nested arms")
                        if expected == "feasible":
                            require(prefix[0] == 0 and bounds(capacity), "valid finite capacity")
                        else:
                            require(capacity is None, "capacity withheld when empty prefix is unresolved")
                        previous = prefix[0]
                        counts["resource_certificates"] += 1
                if data["parent_index"] in WITNESSES:
                    reconstruct(data, profile, design, case, int(shift), label, plan, binding, records, counts)
    require(counts["eligible"] == 2544 and counts["windows"] == 253, "complete frozen census")
    require(result["summary"] == summarize(result["rows"]), "matches aggregation")
    return {"study": marker["study"], "status": "PASS", "counts": dict(counts)}



def bind(producer):
    plan = read(HERE / "protocol.json")
    failure = ORIGINAL / "results/audit-failure.json"
    rejected = read(failure)
    require(digest(failure) == plan["audit_failure_sha256"] and
            rejected["status"] == "FAILED_AUDIT_BOUND_ORDER" and
            rejected["study_sha256"] == plan["study_sha256"], "retained audit rejection")
    inputs, method = calculation.bind(producer)
    marker = calculation.admit(method, plan["calculation_freeze_sha256"])
    captured = calculation.recorded(marker, plan["study_sha256"])
    frozen = plan | {"files_sha256": {p: digest(HERE / p) for p in METHOD}}
    return inputs, marker, captured, frozen


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "check"))
    cli.add_argument("--producer-root", type=Path, default=HERE.parents[2] / "storage-density")
    cli.add_argument("--audit-sha256")
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    data, marker, outcome, frozen = bind(args.producer_root)
    if args.action == "seal":
        save(FREEZE, encode(frozen))
        print(digest(FREEZE))
    else:
        require(digest(FREEZE) == args.audit_sha256 and read(FREEZE) == frozen,
                "externally pinned ordered-deficit audit")
        require(args.freeze_sha256 == frozen["calculation_freeze_sha256"] and
                args.study_sha256 == frozen["study_sha256"], "externally pinned corrected buffer resource outcome")
        doc = audit(data, marker, outcome) | {"audit_revision": frozen["audit_revision"],
                "audit_sha256": args.audit_sha256, "freeze_sha256": args.freeze_sha256,
                "study_sha256": args.study_sha256}
        print(encode(doc).decode(), end="")
