"""Independent Decimal ledgers, cardinality, frontier and constraint audits."""

from collections import Counter
from decimal import Decimal as D, localcontext
import json
import math
from study import ROOT, ARMS, ABLATIONS, check_freeze, read


def verify(stage="main"):
    check_freeze(stage)
    c, m, s = read("architectures/catalog.json"), read(f"missions/{stage}.json"), read(f"results/{stage}/study.json.gz")
    assert len(s["candidates"]) == len(c["designs"]) * len(m) * len(ABLATIONS)
    assert len(s["outcomes"]) == len(m) * len(ARMS) * 13
    assert len({(r["mission_id"], r["design_id"], r["ablation"]) for r in s["candidates"]}) == len(s["candidates"])
    assert len({(r["mission_id"], r["arm"], r["case"]) for r in s["outcomes"]}) == len(s["outcomes"])
    maximum = 0
    with localcontext() as ctx:
        ctx.prec = 40
        for r in s["candidates"] + [o["result"] for o in s["outcomes"] if o["result"]]:
            mass = sum(D(str(v)) for v in r["inventory_kg"].values())
            energy = sum(D(str(v["power_W"])) * D(str(v["duration_s"])) / 3600 for v in r["segments"])
            for value, expected in [(r["mass_kg"], mass), (r["required_Wh"], energy)]:
                residual = abs(float(D(str(value)) - expected)) / max(1, float(abs(expected)))
                maximum = max(maximum, residual)
                assert residual < 1e-12
            assert r["global_feasibility"] == "insufficiently_modeled" and "fatigue" in r["unknown_constraints"]
            assert (r["screen_status"] == "pass") == (not r["violations"] and not r["unsupported"])
            assert r["checks"]["energy"] == (r["required_Wh"] <= r["usable_Wh"])
    for f in s["frontiers"]:
        rows = [r for r in s["candidates"] if r["mission_id"] == f["mission_id"] and r["ablation"] == "full"]
        valid = [r for r in rows if r["screen_status"] == "pass"]
        for r in valid:
            dominated = any(all(q[k] <= r[k] for k in ["mass_kg", "required_Wh", "footprint_m"]) and
                            any(q[k] < r[k] for k in ["mass_kg", "required_Wh", "footprint_m"]) for q in valid)
            assert (r["design_id"] in f["design_ids"]) == (not dominated)
    for o in s["outcomes"]:
        if o["case"] in ("lost-channel", "shifted-CG", "adverse-wind") and o["status"] != "unattempted":
            assert o["status"] == "unsupported"
    pilot, main = read("missions/pilot.json"), read("missions/main.json")
    assert not {x["world_id"] for x in pilot} & {x["world_id"] for x in main}
    assert not {x["headwind_m_s"] for x in pilot} & {x["headwind_m_s"] for x in main}
    return {"stage": stage, "candidate_evaluations": len(s["candidates"]), "scheduled_outcomes": len(s["outcomes"]),
            "maximum_normalized_decimal_residual": maximum, "independent_accounting": "PASS",
            "frontier_audit": "PASS", "unsupported_region_audit": "PASS", "disjoint_groups_and_weather": True}


if __name__ == "__main__": print(json.dumps(verify(), indent=2))
