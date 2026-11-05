"""Closed inventories and low-order load cases, with explicit unsupported physics."""

import math

G = 9.80665
UNKNOWN = ["fatigue", "damage_tolerance", "aeroelasticity", "acoustics",
           "crashworthiness", "faulted_flight", "certification_basis"]


def positive(value, name, zero=False):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(name + " must be a finite number")
    if not math.isfinite(value) or value < 0 or (value == 0 and not zero):
        raise ValueError(name + " outside domain")


def motor(rating_W, throttle, efficiency, specific_power_W_kg, base_kg=0):
    """Electrical rating convention follows the pinned OpenConcept public example."""
    for name, value in [("rating", rating_W), ("specific_power", specific_power_W_kg)]:
        positive(value, name)
    if not 0 <= throttle <= 1 or not 0 < efficiency <= 1:
        raise ValueError("motor domain")
    load = rating_W * throttle
    return {"electrical_W": load, "shaft_W": load * efficiency,
            "heat_W": load * (1 - efficiency), "mass_kg": rating_W / specific_power_W_kg + base_kg}


def hover(thrust_N, density_kg_m3, area_m2, figure_of_merit, efficiency):
    for name, value in locals().copy().items():
        positive(value, name)
    if figure_of_merit > 1 or efficiency > 1:
        raise ValueError("efficiency outside (0,1]")
    return thrust_N ** 1.5 / math.sqrt(2 * density_kg_m3 * area_m2) / figure_of_merit / efficiency


def beam(force_N, length_m, outer_m, wall_m, modulus_Pa, allowable_Pa):
    """Cantilever with tip force; outer_m is diameter, deflection along local z."""
    for name, value in locals().copy().items():
        positive(value, name)
    if 2 * wall_m >= outer_m:
        raise ValueError("non-hollow beam")
    inner = outer_m - 2 * wall_m
    area = math.pi / 4 * (outer_m ** 2 - inner ** 2)
    inertia = math.pi / 64 * (outer_m ** 4 - inner ** 4)
    stress = force_N * length_m * outer_m / (2 * inertia)
    return {"area_m2": area, "inertia_m4": inertia, "stress_Pa": stress,
            "deflection_m": force_N * length_m ** 3 / (3 * modulus_Pa * inertia),
            "stress_margin": allowable_Pa / stress - 1}


def wing_cruise(weight_N, speed_m_s, lift_drag, prop_efficiency, electrical_efficiency):
    for name, value in locals().copy().items():
        positive(value, name)
    if prop_efficiency > 1 or electrical_efficiency > 1:
        raise ValueError("cruise efficiency")
    return weight_N * speed_m_s / lift_drag / prop_efficiency / electrical_efficiency


def validate(m, a, d, mat):
    if m.get("schema") != "ae02-mission-v1" or a.get("schema") != "ae02-architecture-v1":
        raise ValueError("unknown schema")
    if a["id"] not in ("multicopter", "lift-cruise", "tilt"):
        raise ValueError("unknown architecture")
    if d["architecture"] != a["id"] or d["material"] != mat["id"]:
        raise ValueError("design/card binding mismatch")
    if a["lift_mechanism"] not in ("rotor", "wing") or not isinstance(a["lift_rotors"], int) or a["lift_rotors"] < 3:
        raise ValueError("lift mechanism/geometry domain")
    for key in ["lift_drag", "drag_area_m2"]:
        positive(a[key], key)
    for key in ["span_m", "wing_tilt_kg", "wing_area_m2", "transition_s"]:
        positive(a[key], key, zero=True)
    if not isinstance(m["lost_channel"], bool):
        raise ValueError("lost channel must be boolean")
    if mat.get("evidence") != "hypothetical" or mat.get("schema") != "ae02-material-v1":
        raise ValueError("unsupported material evidence/schema")
    fields = ["distance_m", "airspeed_m_s", "density_kg_m3", "ambient_K", "hover_s",
              "climb_s", "altitude_m", "reserve_s", "alternate_m", "passenger_kg",
              "checked_bag_kg", "pack_Wh_kg", "power_W_kg", "load_factor", "allowable_scale",
              "cooling_scale", "transition_scale", "pack_health", "footprint_limit_m"]
    for key in fields:
        positive(m[key], key)
    for key in ["headwind_m_s", "pilot_kg", "cg_offset_m"]:
        positive(abs(m[key]), key, zero=True)
    if m["pilot_kg"] < 0 or m["headwind_m_s"] < 0 or m["pack_health"] > 1:
        raise ValueError("mission domain")
    if m["occupancy"] not in (1, 2, 3, 4) or isinstance(m["occupancy"], bool):
        raise ValueError("occupancy")
    for key in ["battery_kg", "power_W", "rotor_radius_m", "wall_m"]:
        positive(d[key], key)
    for key in ["density_kg_m3", "modulus_Pa", "allowable_Pa", "joint_factor", "access_kg"]:
        positive(mat[key], key)
    if not 0 < mat["joint_factor"] <= 1:
        raise ValueError("joint knockdown")


def evaluate(mission, architecture, design, material, ablation="full"):
    """Return modeled constraints plus unknowns; never return global feasibility."""
    m, a, d, mat = mission, architecture, design, material
    validate(m, a, d, mat)
    if ablation not in ("full", "no-thermal", "no-maintenance", "no-redundancy", "no-coupling"):
        raise ValueError("unknown ablation")
    n = a["lift_rotors"]
    radius = d["rotor_radius_m"]
    # Ring arrangement: adjacent disk edges are separated by 0.4 m.
    arm_length = (radius + .2) / math.sin(math.pi / n)
    footprint = max(2 * (arm_length + radius), a["span_m"])
    geometry = beam(1, arm_length, .24, d["wall_m"], mat["modulus_Pa"], mat["allowable_Pa"])
    cool_mass = 20 + d["power_W"] * .08 / 1000 * 1.2
    inv = {"payload": m["occupancy"] * (m["passenger_kg"] + m["checked_bag_kg"]),
           "pilot": m["pilot_kg"], "avionics": 35 if m["pilot_kg"] else 90,
           "cabin_gear": 450, "battery": d["battery_kg"],
           "powertrain": motor(d["power_W"], 1, .92, m["power_W_kg"])["mass_kg"],
           "rotors": n * (12 + 3 * radius ** 2), "wing_tilt": a["wing_tilt_kg"],
           "beams": geometry["area_m2"] * arm_length * n * mat["density_kg_m3"],
           "joints": mat["joint_kg"], "maintenance": mat["access_kg"] if ablation != "no-maintenance" else 0,
           "cooling": cool_mass if ablation != "no-thermal" else 0,
           "redundancy": 45 if ablation != "no-redundancy" else 0}
    mass = math.fsum(inv.values())
    load_mass = 1800 if ablation == "no-coupling" else mass
    load = load_mass * G * m["load_factor"] / n
    structure = beam(load, arm_length, .24, d["wall_m"], mat["modulus_Pa"],
                     mat["allowable_Pa"] * mat["joint_factor"] * m["allowable_scale"])
    ph = hover(mass * G, m["density_kg_m3"], n * math.pi * radius ** 2, .72, .92)
    speed = m["airspeed_m_s"]
    if a["lift_mechanism"] == "rotor":
        pc = .8 * ph + .5 * m["density_kg_m3"] * a["drag_area_m2"] * speed ** 3 / .8
    else:
        pc = wing_cruise(mass * G, speed, a["lift_drag"], .8, .92)
    ground_speed = speed - m["headwind_m_s"]
    unknown = UNKNOWN + (["transition"] if a["id"] != "multicopter" else ["forward_rotor_map"])
    if not m["pilot_kg"]:
        unknown = unknown + ["autonomy_assurance"]
    unsupported = []
    if ground_speed <= 10 or m["headwind_m_s"] > 15:
        unsupported.append("wind_outside_domain")
    if abs(m["cg_offset_m"]) > .05:
        unsupported.append("shifted_CG_trim_unmodeled")
    if m.get("lost_channel", False):
        unsupported.append("lost_channel_flight_unmodeled")
    duration = m["distance_m"] / ground_speed if ground_speed > 0 else 0
    segments = [{"name": "hover", "power_W": ph, "duration_s": m["hover_s"], "reserve": False},
                {"name": "climb", "power_W": ph + mass * G * m["altitude_m"] / m["climb_s"] / .92,
                 "duration_s": m["climb_s"], "reserve": False},
                {"name": "cruise", "power_W": pc, "duration_s": duration, "reserve": False},
                {"name": "transition_proxy", "power_W": ph * m["transition_scale"],
                 "duration_s": a["transition_s"], "reserve": False},
                {"name": "reserve_cruise", "power_W": pc,
                 "duration_s": m["reserve_s"] + m["alternate_m"] / ground_speed if ground_speed > 0 else 0,
                 "reserve": True},
                {"name": "reserve_hover", "power_W": ph, "duration_s": 60, "reserve": True}]
    for s in segments:
        s["energy_Wh"] = s["power_W"] * s["duration_s"] / 3600
    energy = math.fsum(s["energy_Wh"] for s in segments)
    mission_energy = math.fsum(s["energy_Wh"] for s in segments if not s["reserve"])
    peak = max(s["power_W"] for s in segments if s["duration_s"])
    usable = d["battery_kg"] * m["pack_Wh_kg"] * .8 * m["pack_health"]
    cooling_available = cool_mass * 1000 * max(0, 330 - m["ambient_K"]) / 30 * m["cooling_scale"]
    checks = {"energy": usable >= energy, "peak_power": peak <= d["power_W"],
              "mass": mass <= 4000, "stress": structure["stress_margin"] >= 0,
              "deflection": structure["deflection_m"] <= arm_length / 20,
              "footprint": footprint <= m["footprint_limit_m"],
              "cooling": ablation == "no-thermal" or cooling_available >= peak * .08,
              "cruise_lift": a["lift_mechanism"] == "rotor" or
                  mass * G <= .5 * m["density_kg_m3"] * speed ** 2 * a["wing_area_m2"] * 1.2}
    failed = [k for k, v in checks.items() if not v]
    return {"schema": "ae02-result-v1", "mission_id": m["id"], "design_id": d["id"],
            "architecture": a["id"], "material": mat["id"], "ablation": ablation,
            "screen_status": "unsupported" if unsupported else "fail" if failed else "pass",
            "global_feasibility": "insufficiently_modeled", "unknown_constraints": unknown,
            "unsupported": unsupported, "violations": failed, "checks": checks,
            "mass_kg": mass, "inventory_kg": inv, "required_Wh": energy,
            "mission_Wh": mission_energy, "reserve_Wh": energy - mission_energy,
            "usable_Wh": usable, "peak_W": peak, "footprint_m": footprint,
            "structure": structure, "load_N": load, "arm_length_m": arm_length,
            "ambient_K": m["ambient_K"], "segments": segments,
            "Wh_per_occupied_passenger_km": mission_energy / (m["occupancy"] * m["distance_m"] / 1000),
            "evidence_class": "synthetic_fixture"}


def pareto(rows):
    """Nondominated modeled-pass concepts; unknown constraints remain attached."""
    valid = [r for r in rows if r["screen_status"] == "pass"]
    keys = ("mass_kg", "required_Wh", "footprint_m")
    return [r["design_id"] for r in valid if not any(
        all(q[k] <= r[k] for k in keys) and any(q[k] < r[k] for k in keys) for q in valid)]


def select(rows, objective):
    valid = [r for r in rows if r["screen_status"] == "pass"]
    if not valid:
        return None
    if objective in ("mass", "energy"):
        key = "mass_kg" if objective == "mass" else "required_Wh"
        return min(valid, key=lambda r: (r[key], r["design_id"]))["design_id"]
    if objective != "joint":
        raise ValueError("unknown objective")
    return min(valid, key=lambda r: (r["mass_kg"] / 3000 + r["required_Wh"] / 200000
                                    + r["footprint_m"] / 20, r["design_id"]))["design_id"]


def lighter_than_air(payload_kg, distance_m, headwind_m_s):
    """Optimistic buoyancy lower bound; excludes envelope/structure/propulsion mass."""
    for name, value in [("payload", payload_kg), ("distance", distance_m)]:
        positive(value, name)
    positive(headwind_m_s, "headwind", zero=True)
    volume = payload_kg / (1.225 - .169)
    diameter = (6 * volume / math.pi) ** (1 / 3)
    speed = 15 - headwind_m_s
    return {"schema": "ae02-lta-screen-v1", "minimum_gas_volume_m3": volume,
            "equivalent_sphere_diameter_m": diameter, "airspeed_assumption_m_s": 15,
            "duration_lower_bound_s": distance_m / speed if speed > 0 else None,
            "status": "insufficiently_modeled", "unknowns": ["envelope_mass", "mooring", "wind_loads",
                "gas_management", "ground_footprint", "airworthiness_basis"],
            "evidence": "hypothetical lower bound; no comparison of global feasibility"}
