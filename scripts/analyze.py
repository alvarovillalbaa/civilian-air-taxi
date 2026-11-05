"""Descriptive frontiers and world-clustered sensitivity intervals, with nulls."""

import argparse
from collections import Counter, defaultdict
import csv
import io
import random
import statistics

from study import ARMS, ABLATIONS, ROOT, encoded, read, select, write


def interval(values):
    """Bootstrap whole synthetic worlds, never candidate or time-step rows."""
    if not values:
        return {"mean": None, "interval": None, "synthetic_worlds": 0}
    vals = list(values.values())
    rng = random.Random(2202)
    draws = sorted(statistics.mean(rng.choices(vals, k=len(vals))) for _ in range(2000))
    return {"mean": statistics.mean(vals), "interval": [draws[49], draws[1949]],
            "synthetic_worlds": len(vals), "semantics": "95% world-cluster bootstrap of authored parameter samples; no empirical confidence claim"}


def build(stage):
    s = read(f"results/{stage}/study.json.gz")
    missions = {m["id"]: m for m in read(f"missions/{stage}.json")}
    groups = defaultdict(list)
    for r in s["candidates"]:
        groups[(r["mission_id"], r["ablation"])].append(r)
    nominal = {mid: rows for (mid, abl), rows in groups.items() if abl == "full"}
    architecture_pairs = []
    for mid, rows in nominal.items():
        winners = {}
        for arch in ("multicopter", "lift-cruise", "tilt"):
            subset = [r for r in rows if r["architecture"] == arch]
            chosen = select(subset, "joint")
            winners[arch] = next((r for r in subset if r["design_id"] == chosen), None)
        for arch in ("lift-cruise", "tilt"):
            base, wing = winners["multicopter"], winners[arch]
            architecture_pairs.append({"mission_id": mid, "world_id": missions[mid]["world_id"],
                "route_m": missions[mid]["distance_m"], "architecture": arch,
                "status": "paired" if base and wing else "no_common_modeled_pass",
                "relative_energy_change": wing["required_Wh"] / base["required_Wh"] - 1 if base and wing else None})
    h1 = []
    for arch in ("lift-cruise", "tilt"):
        for route in (20000, 50000, 100000):
            eligible = [r for r in architecture_pairs if r["architecture"] == arch and r["route_m"] == route]
            grouped = defaultdict(list)
            for r in eligible:
                if r["relative_energy_change"] is not None: grouped[r["world_id"]].append(r["relative_energy_change"])
            effect = interval({w: statistics.mean(v) for w, v in grouped.items()})
            h1.append({"architecture": arch, "route_m": route, "scheduled_pairs": len(eligible),
                       "complete_pairs": sum(len(v) for v in grouped.values()), "effect": effect,
                       "conclusion": "conditional reduction exceeds 5% in complete modeled pairs" if effect["interval"] and effect["interval"][1] < -.05 else "insufficient for preregistered 5% reduction"})
    selections = {(r["mission_id"], r["arm"]): r["selected"] for r in s["selections"]}
    h2 = {"scheduled_missions": len(missions), "both_available": 0, "architecture_changed": 0,
          "missing_joint": 0, "missing_sequential": 0}
    c = read("architectures/catalog.json")
    designs = {d["id"]: d for d in c["designs"]}
    for mid in missions:
        j, q = selections[(mid, "joint")], selections[(mid, "sequential")]
        h2["missing_joint"] += j is None; h2["missing_sequential"] += q is None
        if j and q:
            h2["both_available"] += 1
            h2["architecture_changed"] += designs[j]["architecture"] != designs[q]["architecture"]
    h2["conclusion"] = "architecture change observed within this finite grid" if h2["architecture_changed"] else "no demonstrated architecture change; missing selections remain counted"
    ablations = []
    for ablation in ABLATIONS:
        winners = []
        for mid in missions:
            rows = groups[(mid, ablation)]
            chosen = select(rows, "joint")
            if chosen: winners.append(next(r for r in rows if r["design_id"] == chosen))
        ablations.append({"ablation": ablation, "scheduled": len(missions), "selected": len(winners),
            "architecture_counts": dict(Counter(r["architecture"] for r in winners)),
            "conditional_mass_mean_kg": statistics.mean(r["mass_kg"] for r in winners) if winners else None,
            "conditional_energy_mean_Wh": statistics.mean(r["required_Wh"] for r in winners) if winners else None,
            "warning": "conditional means may have different feasible membership; not paired causal effects"})
    # H3 holds architecture, geometry, power and battery constant between materials.
    contrasts = []
    for mid in missions:
        lookup = {(r["ablation"], r["design_id"]): r for abl in ("full", "no-maintenance") for r in groups[(mid, abl)]}
        for d in c["designs"]:
            if d["material"] != "metal": continue
            pair = next(q for q in c["designs"] if q["material"] == "composite" and all(q[k] == d[k] for k in
                        ["architecture", "battery_kg", "power_W", "rotor_radius_m", "wall_m"]))
            saving = {abl: lookup[(abl, d["id"])]["mass_kg"] - lookup[(abl, pair["id"])]["mass_kg"]
                      for abl in ("full", "no-maintenance")}
            contrasts.append({"mission_id": mid, "metal": d["id"], "composite": pair["id"],
                "nominal_saving_kg": saving["no-maintenance"], "access_included_saving_kg": saving["full"],
                "benefit_lost_kg": saving["no-maintenance"] - saving["full"]})
    outcomes = []
    for arm in ARMS:
        for case in sorted({r["case"] for r in s["outcomes"]}):
            records = [r for r in s["outcomes"] if r["arm"] == arm and r["case"] == case]
            outcomes.append({"arm": arm, "case": case, "scheduled": len(records),
                             "counts": dict(Counter(r["status"] for r in records))})
    supported_cases = {r["case"] for r in s["outcomes"]} - {"adverse-wind", "shifted-CG", "lost-channel"}
    robust = {arm: sum(all(r["status"] == "pass" for r in s["outcomes"] if r["mission_id"] == mid
                       and r["arm"] == arm and r["case"] in supported_cases) for mid in missions) for arm in ARMS}
    analysis = {"schema": "ae02-analysis-v1", "stage": stage,
        "scheduled_missions": len(missions), "synthetic_worlds": len({m["world_id"] for m in missions.values()}),
        "candidate_evaluations": len(s["candidates"]), "candidate_statuses": dict(Counter(r["screen_status"] for r in s["candidates"])),
        "scheduled_outcomes": len(s["outcomes"]), "outcome_statuses": dict(Counter(r["status"] for r in s["outcomes"])),
        "H1": h1, "architecture_pairs": architecture_pairs, "H2": h2,
        "H3": {"matched_contrasts": len(contrasts), "mean_saving_without_access_kg": statistics.mean(r["nominal_saving_kg"] for r in contrasts),
            "mean_saving_with_access_kg": statistics.mean(r["access_included_saving_kg"] for r in contrasts),
            "mean_benefit_lost_kg": statistics.mean(r["benefit_lost_kg"] for r in contrasts),
            "conclusion": "access provisions reduce nominal saving in this authored model; no empirical material inference"},
        "ablations": ablations, "outcomes_by_case": outcomes, "robust_screen_counts": robust,
        "globally_feasible_aircraft": 0, "physical_evidence": False}
    csvout = io.StringIO(newline="")
    writer = csv.writer(csvout, lineterminator="\n")
    writer.writerow(["mission_id", "design_id", "architecture", "material", "mass_kg", "required_Wh", "footprint_m", "screen_status"])
    frontier_rows = []
    for f in s["frontiers"]:
        for r in nominal[f["mission_id"]]:
            if r["design_id"] in f["design_ids"]:
                writer.writerow([r[k] for k in ["mission_id", "design_id", "architecture", "material", "mass_kg", "required_Wh", "footprint_m", "screen_status"]])
                frontier_rows.append(r)
    colors = {"multicopter": "#be4b45", "lift-cruise": "#007e87", "tilt": "#6a5acd"}
    dots = ''.join(f'<circle cx="{50+r["mass_kg"]/10:.3f}" cy="{450-r["required_Wh"]/1000:.3f}" r="2" fill="{colors[r["architecture"]]}"/>' for r in frontier_rows)
    svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 500"><rect width="600" height="500" fill="white"/><text x="20" y="20">AE-02 synthetic nominal Pareto points; unknowns retained</text><text x="180" y="490">Mass kg: x=(mass/10)+50</text><text x="10" y="45">Energy kWh: y=450-energy/1000</text>'+dots+'<text x="15" y="465">Red multicopter; teal lift+cruise; purple tilt</text></svg>\n'
    return {f"reports/{stage}/analysis.json": encoded(analysis),
            f"reports/{stage}/frontier.csv": csvout.getvalue().encode(),
            f"reports/{stage}/frontier.svg": svg.encode()}


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("stage", choices=["pilot", "main"]); p.add_argument("--check", action="store_true"); a = p.parse_args()
    for path, data in build(a.stage).items():
        dest = ROOT / path
        if a.check:
            if dest.read_bytes() != data: raise ValueError("analysis differs: " + path)
        else:
            dest.parent.mkdir(parents=True, exist_ok=True); dest.write_bytes(data)
    print("analysis", a.stage, "reproduced" if a.check else "written")
