"""Verify the civil arm geometry and every interval without the clipping code."""

from collections import Counter, defaultdict
from decimal import Decimal as D, localcontext
from fractions import Fraction as Q
from hashlib import sha256
from itertools import product
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
LOSS = OWNER / "successors/continuous-pack-loss-v1"
PI = D("3.141592653589793238462643383279502884197169399375105820974944592307816")


def check(condition, message):
    if not condition:
        raise ValueError(message)


def data(path):
    return json.loads(path.read_bytes())


def exact_hex(text):
    mantissa, exponent = text.split("p")
    leading, trailing = mantissa.removeprefix("0x").split(".")
    return Q(int(leading + trailing, 16), 16 ** len(trailing)) * Q(2) ** int(exponent)


def sine(x):
    term = result = x
    for n in range(1, 36):
        term *= -x * x / (2 * n * (2 * n + 1))
        result += term
    return result


def native_error(b, d, mission, design, architecture, material, protocol):
    with localcontext() as ctx:
        ctx.prec = 64
        rotor_count = D(architecture["lift_rotors"])
        arm = (D(str(design["rotor_radius_m"])) + D("0.2")) / sine(PI / rotor_count)
        outer = D(protocol["outer_diameter_m"])
        hole = outer - 2 * D(str(design["wall_m"]))
        moment = PI * (outer ** 4 - hole ** 4) / 64
        force_per_kg = D(protocol["gravity_m_s2"]) * D(str(mission["load_factor"])) / rotor_count
        bending = force_per_kg * arm ** 3 / (3 * D(str(material["modulus_Pa"])) * moment)
        measured = (D(b.numerator) / D(b.denominator), D(d.numerator) / D(d.denominator))
        return max(abs(x / y - 1) for x, y in zip(measured, (bending, arm / 20), strict=True))


def as_interval(value):
    return None if value is None else tuple(map(Q, value))


def main():
    plan = data(HERE / "protocol.json")
    for name, digest in plan["source_files_sha256"].items():
        check(sha256((OWNER / name).read_bytes()).hexdigest() == digest, f"input digest {name}")
    native = data(OWNER / "successors/continuous-pack-v1/results/study.json")
    catalog = data(OWNER / "architectures/catalog.json")
    missions = {r["id"]: r for r in data(OWNER / "missions/main.json")}
    architectures = {r["id"]: r for r in catalog["architectures"]}
    materials = {r["id"]: r for r in catalog["materials"]}
    designs = {r["id"]: r["base_design"] for r in native["geometries"]}
    coupled = data(LOSS / "results/study.json")
    profiles = data(LOSS / "profiles.json")["profiles"]
    output = data(HERE / "results/study.json")
    check(Counter(r["status"] for r in coupled["cases"]) == output["source_counts"], "complete exclusion categories")
    source = {(r["parent_index"], r["r_ohm_kg"]): r for r in coupled["cases"] if r["status"] == "INTERVAL_CERTIFIED"}
    check(len(source) == len(output["rows"]), "complete intersected cohort")
    check(output["source_native_noninterval_retained"] == sum(r["status"] != "INTERVAL" for r in native["rows"]),
          "previously excluded and unresolved native conditions")
    check(output["source_missions"] == len(missions), "native mission denominator")
    check(output["primary_arm"] == plan["primary_shear_ratio"] + ":" + plan["primary_root_ratio"], "primary grid arm")
    grid = list(product(plan["shear_ratio_kappaG_over_E"], plan["root_ratio_KthetaL_over_EI"]))
    counts = defaultdict(Counter)
    categories = defaultdict(lambda: defaultdict(Counter))
    missions_by_arm = defaultdict(set)
    losses = defaultdict(Q)
    all_cases = geometry_max_error = comparisons = 0
    for r in output["rows"]:
        key = r["parent_index"], r["r_ohm_kg"]
        parent = source.pop(key)
        profile = profiles[parent["source_profile_index"]]
        ref = native["rows"][key[0]]
        mid, gid = r["mission_id"], r["geometry_id"]
        check(mid == parent["mission_id"] == profile["mission_id"] == ref["mission_id"]
              and gid == parent["geometry_id"] == profile["geometry_id"] == ref["geometry_id"], "source row identity")
        design = designs[gid]
        architecture = architectures[design["architecture"]]
        material = materials[design["material"]]
        check((r["architecture"], r["material"]) == (architecture["id"], material["id"]), "concept identity")
        dry = exact_hex(profile["dry_kg"])
        check(Q(r["dry_kg"]) == dry, "dry mass")
        inner = tuple(Q(i["at_s"] ** 2, coupled["s_scale"] ** 2) - dry for i in parent["inner_points"])
        outer = tuple(Q(i ** 2, coupled["s_scale"] ** 2) - dry for i in parent["outer_s"])
        check((as_interval(r["baseline_inner_kg"]), as_interval(r["baseline_outer_kg"])) == (inner, outer),
              "exact inherited mass brackets")

        native_row = next(v for v in native["cap_sets"][ref["cap_set"]]["caps"] if v[0] == "deflection")
        check(native_row[1] == native_row[3] == 0, "linear source behavior")
        b, d = Q(native_row[2]), Q(native_row[4])
        err = native_error(b, d, missions[mid], design, architecture, material, plan)
        check(err <= D(plan["native_geometry_relative_tolerance"]), "independent circular geometry and load")
        geometry_max_error = max(geometry_max_error, err)
        check(Q(r["native_flexural_gross_cap_kg"]) * b == d and Q(r["effective_arm_length_m"]) == 20 * d,
              "native deflection limit")
        diameter = Q(plan["outer_diameter_m"])
        hole = diameter - 2 * Q(str(design["wall_m"]))
        area_over_pi = (diameter ** 2 - hole ** 2) / 4
        moment_over_pi = (diameter ** 4 - hole ** 4) / 64
        allowed = [(d - b * (dry + m)) / (b * (dry + m)) for m in (*outer, *inner)]
        bracket = r["extra_compliance_limit_over_flexural"]
        check(as_interval(bracket["preserve_all"]) == (max(Q(0), allowed[1]), allowed[3])
              and as_interval(bracket["retain_some"]) == (allowed[2], allowed[0]), "exact scalar tolerance brackets")
        caps = {}
        for q, j in grid:
            role = f"{q or 'rigid'}:{j or 'rigid'}"
            case = r["arms"].get(role)
            check(case is not None, "complete ratio grid")
            length = Q(r["effective_arm_length_m"])
            shear = Q(0) if q is None else 3 * moment_over_pi / (area_over_pi * length * length * Q(q))
            root = Q(0) if j is None else Q(3, Q(j))
            check((Q(case["shear_over_flexural"]), Q(case["root_over_flexural"])) == (shear, root),
                  "separate shear and root contributions")
            units = b + b * shear + b * root
            cap = Q(case["battery_cap_kg"])
            check((cap + dry) * units == d, "tip displacement at the battery cap")
            caps[q, j] = cap
            before_inner, before_outer = as_interval(case["inner_kg"]), as_interval(case["outer_kg"])
            oi0, oi1 = ((dry + m) * units <= d for m in outer)
            ii0, ii1 = ((dry + m) * units <= d for m in inner)
            if q is None and j is None:
                label = "BASELINE"
                check(ii0 and ii1 and (before_inner, before_outer) == (inner, outer), "baseline identity")
            else:
                check(before_inner == ((inner[0], inner[1] if ii1 else cap) if ii0 else None)
                      and before_outer == ((outer[0], outer[1] if oi1 else cap) if oi0 else None),
                      "closed intersection endpoints")
                label = ("PRESERVED" if oi1 else "TRUNCATED" if ii0 and not ii1 else
                         "NONEMPTY_EFFECT_UNRESOLVED" if ii1 else "EXISTENCE_UNRESOLVED" if oi0 else "EXCLUDED")
            check(case["status"] == label, "typed interval result")
            counts[role][label] += 1
            categories[role][architecture["id"] + "/" + material["id"]][label] += 1
            if before_inner is not None:
                missions_by_arm[role].add(mid)
                losses[role] = max(losses[role], inner[1] - before_inner[1])
            all_cases += 1

        shear_ratios, root_ratios = plan["shear_ratio_kappaG_over_E"], plan["root_ratio_KthetaL_over_EI"]
        for fixed, variables, axis in ((root_ratios, shear_ratios, 0), (shear_ratios, root_ratios, 1)):
            for ratio in fixed:
                keys = [(v, ratio) if axis == 0 else (ratio, v) for v in variables]
                for a, b in zip(keys, keys[1:]):
                    check(caps[a] >= caps[b], "monotonic in added compliance")
                    comparisons += 1
    check(not source and set(output["summaries"]) == set(counts), "complete audited grid")
    for role, summary in output["summaries"].items():
        check(summary["counts"] == counts[role]
              and summary["by_concept_and_material"] == categories[role]
              and summary["certified_mission_ids"] == sorted(missions_by_arm[role])
              and summary["certified_missions"] == len(missions_by_arm[role])
              and Q(summary["largest_surviving_inner_width_loss_kg"]) == losses[role], "grid aggregates")
    print(json.dumps({"status": "PASS", "geometry_checks": len(output["rows"]), "arm_checks": all_cases,
                      "monotonic_cap_comparisons": comparisons,
                      "maximum_native_geometry_relative_difference": str(geometry_max_error)}))


if __name__ == "__main__":
    main()
