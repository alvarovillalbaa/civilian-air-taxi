"""Nonnegative inventories and matched-task comparisons for the AE-02 model."""

from collections import Counter
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path

from civilian_air_taxi import model as legacy

VERSION = "ae02-matched-concepts/1.0.0"
LEGACY_SHA256 = "f3bd6485fcdc88430fe4e47ad0281fac6b7251d963c3d184138f124781e485b1"
IMPLEMENTATION_SHA256 = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
ABLATIONS = {"full", "no-thermal", "no-maintenance", "no-redundancy", "no-coupling"}
INVENTORY = {"payload", "pilot", "avionics", "cabin_gear", "battery", "powertrain", "rotors",
             "wing_tilt", "beams", "joints", "maintenance", "cooling", "redundancy"}
SEGMENTS = {"hover": False, "climb": False, "cruise": False, "transition_proxy": False,
            "reserve_cruise": True, "reserve_hover": True}


def digest(value):
    try:
        raw = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise ValueError("finite unambiguous JSON records required") from exc
    return hashlib.sha256(raw.encode()).hexdigest()


def number(value, name):
    if (isinstance(value, bool) or not isinstance(value, (float, int))
            or not 0 <= value <= 1e12 or not math.isfinite(value)):
        raise ValueError(name + " must be nonnegative and inside finite numeric support")


def source_binding():
    actual = hashlib.sha256(Path(legacy.__file__).read_bytes()).hexdigest()
    if actual != LEGACY_SHA256:
        raise ValueError("unsupported legacy source; use an explicit successor")
    return {"model_version": VERSION, "legacy_model_sha256": actual,
            "implementation_sha256": IMPLEMENTATION_SHA256}


def audit_ledgers(row):
    """Recheck physical bookkeeping at evaluation and imported-result admission."""
    inventory = row.get("inventory_kg")
    if not isinstance(inventory, dict) or set(inventory) != INVENTORY:
        raise ValueError("complete installed-component inventory required")
    for name, value in inventory.items():
        number(value, "inventory." + name)
    for name in ("mass_kg", "required_Wh", "mission_Wh", "reserve_Wh", "usable_Wh", "footprint_m", "peak_W"):
        number(row.get(name), name)
    if not math.isclose(math.fsum(inventory.values()), row["mass_kg"], rel_tol=1e-12, abs_tol=1e-9):
        raise ValueError("installed mass does not close")
    segments = row.get("segments")
    if not isinstance(segments, list) or len(segments) != len(SEGMENTS):
        raise ValueError("complete mission/reserve segment ledger required")
    seen, energy, mission_energy = set(), [], []
    for segment in segments:
        if not isinstance(segment, dict) or set(segment) != {"name", "power_W", "duration_s", "reserve", "energy_Wh"}:
            raise ValueError("unsupported energy segment")
        name = segment["name"]
        if not isinstance(name, str) or name not in SEGMENTS or name in seen:
            raise ValueError("missing/duplicate energy segment")
        if type(segment["reserve"]) is not bool or segment["reserve"] != SEGMENTS[name]:
            raise ValueError("mission/reserve segment boundary mismatch")
        for field in ("power_W", "duration_s", "energy_Wh"):
            number(segment[field], "segment." + field)
        expected = segment["power_W"]*segment["duration_s"]/3600
        if not math.isclose(expected, segment["energy_Wh"], rel_tol=1e-12, abs_tol=1e-8):
            raise ValueError("segment energy does not close")
        seen.add(name)
        energy.append(segment["energy_Wh"])
        if not segment["reserve"]:
            mission_energy.append(segment["energy_Wh"])
    if (not math.isclose(math.fsum(energy), row["required_Wh"], rel_tol=1e-12, abs_tol=1e-8)
            or not math.isclose(math.fsum(mission_energy), row["mission_Wh"], rel_tol=1e-12, abs_tol=1e-8)
            or not math.isclose(row["required_Wh"]-row["mission_Wh"], row["reserve_Wh"], rel_tol=1e-12, abs_tol=1e-8)):
        raise ValueError("mission/reserve energy totals do not close")


def evaluate(mission, architecture, design, material, ablation="full"):
    """Retain the original equations after auditing their complete mass inputs."""
    if not all(isinstance(record, dict) for record in (mission, architecture, design, material)):
        raise ValueError("mission and component cards must be objects")
    if not isinstance(ablation, str) or ablation not in ABLATIONS:
        raise ValueError("unsupported ablation")
    inputs = deepcopy({"mission": mission, "architecture": architecture,
                       "design": design, "material": material, "ablation": ablation})
    input_hashes = {name: digest(record) for name, record in inputs.items()}
    producer = source_binding()
    try:
        for record in (mission, architecture, design, material):
            if not isinstance(record["id"], str) or not record["id"].strip():
                raise ValueError("nonempty mission/component/design identities required")
        # This installed component was omitted from v1's material validation.
        number(material["joint_kg"], "joint_kg")
        # v1's abs() conversion otherwise hides boolean types on these inputs.
        for name in ("headwind_m_s", "pilot_kg", "cg_offset_m"):
            value = mission[name]
            if (isinstance(value, bool) or not isinstance(value, (float, int))
                    or not -1e12 <= value <= 1e12 or not math.isfinite(value)):
                raise ValueError("unsupported mission quantity: " + name)
        old = legacy.evaluate(mission, architecture, design, material, ablation)
    except (KeyError, TypeError, OverflowError, ZeroDivisionError) as exc:
        raise ValueError("incomplete or numerically unsupported concept input") from exc
    audit_ledgers(old)
    # A label alone cannot identify the transport task. Every supplied mission
    # assumption and the ablation/model boundary remain part of the context.
    context = {"mission": deepcopy(mission), "ablation": ablation, "producer": producer}
    result = {**deepcopy(old), "schema": "ae02-matched-result-v1", "model_version": VERSION,
              "input_sha256": input_hashes, "producer": producer,
              "legacy_result_sha256": digest(old),
              "comparison_context": context, "comparison_context_sha256": digest(context),
              "inventory_audit": "complete nonnegative inventory, mass sum and mission/reserve energy ledgers close",
              "physical_validation": False}
    result["result_sha256"] = digest(result)
    return result


def validate_rows(rows):
    if not isinstance(rows, list):
        raise ValueError("explicit result list required")
    producer = source_binding()
    contexts, identifiers = set(), set()
    for row in rows:
        if (not isinstance(row, dict) or row.get("schema") != "ae02-matched-result-v1"
                or row.get("model_version") != VERSION or row.get("producer") != producer):
            raise ValueError("source-bound successor results required")
        if row.get("result_sha256") != digest({k: v for k, v in row.items() if k != "result_sha256"}):
            raise ValueError("result changed after evaluation")
        context = row.get("comparison_context")
        input_hashes = row.get("input_sha256")
        if (not isinstance(context, dict) or set(context) != {"mission", "ablation", "producer"}
                or not isinstance(input_hashes, dict)
                or set(input_hashes) != {"mission", "architecture", "design", "material", "ablation"}
                or any(not isinstance(v, str) or len(v) != 64 or any(c not in "0123456789abcdef" for c in v)
                       for v in input_hashes.values())
                or context["producer"] != producer or context["ablation"] != row.get("ablation")
                or not isinstance(context["ablation"], str)
                or context["ablation"] not in ABLATIONS
                or not isinstance(context["mission"], dict)
                or context["mission"].get("id") != row.get("mission_id")
                or row.get("comparison_context_sha256") != digest(context)
                or input_hashes.get("mission") != digest(context["mission"])
                or input_hashes.get("ablation") != digest(context["ablation"])):
            raise ValueError("inconsistent comparison context")
        identifier = row.get("design_id")
        if not isinstance(identifier, str) or not identifier or identifier in identifiers:
            raise ValueError("distinct nonempty design IDs required")
        if row.get("screen_status") not in ("pass", "fail", "unsupported"):
            raise ValueError("unknown model screen status")
        if row.get("global_feasibility") != "insufficiently_modeled" or row.get("physical_validation") is not False:
            raise ValueError("global or physical feasibility cannot be promoted")
        audit_ledgers(row)
        identifiers.add(identifier)
        contexts.add(row["comparison_context_sha256"])
    if len(contexts) > 1:
        raise ValueError("different mission assumptions, ablations or model boundaries cannot share a ranking")
    return next(iter(contexts), None)


def compare(rows, objective="joint"):
    """Rank only matched modeled-pass rows; retain every attempted denominator."""
    if objective not in ("mass", "energy", "joint"):
        raise ValueError("unsupported objective")
    context = validate_rows(rows)
    result = {"schema": "ae02-matched-comparison-v1", "model_version": VERSION,
              "objective": objective, "comparison_context_sha256": context,
              "scheduled_rows": len(rows), "status_counts": dict(Counter(r["screen_status"] for r in rows)),
              "input_result_sha256": [r["result_sha256"] for r in rows],
              "selected_design_id": legacy.select(rows, objective),
              "pareto_design_ids": legacy.pareto(rows),
              "global_feasibility": "insufficiently_modeled", "physical_validation": False,
              "claim_limit": "Matched hypothetical model comparison; unknown aircraft constraints remain unknown."}
    result["comparison_sha256"] = digest(result)
    return result
