"""One continuous coordinate of the unchanged AE-02 algebraic concept model."""

from fractions import Fraction as Q
from functools import lru_cache
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from civilian_air_taxi.model import G, beam, evaluate  # noqa: E402

SCALE = 2 ** 32


def polynomial(coefficients):
    """Integer numerator of p(n/SCALE), coefficients in ascending order."""
    rational = [Q(v) for v in coefficients]
    common = math.lcm(*(v.denominator for v in rational))
    integers = [v.numerator * (common // v.denominator) for v in rational]
    return lambda n: sum(v * n ** i * SCALE ** (3 - i)
                         for i, v in enumerate(integers))


def bisect_sign(function, low, high, increasing=True):
    """Single sign-changing branch, using only integer signs."""
    if function(low) == 0:
        return [low, low]
    if function(high) == 0:
        return [high, high]
    while high - low > 1:
        mid = (low + high) // 2
        value = function(mid)
        if value == 0:
            return [mid, mid]
        if (value < 0) == increasing:
            low = mid
        else:
            high = mid
    return [low, high]


def positive_root(function, low=0):
    """The caller proves one positive crossing with negative sign at zero."""
    if function(low) >= 0:
        raise ArithmeticError("root bracket lacks a strict negative lower sign")
    high = max(SCALE, 2 * low)
    for _ in range(64):
        if function(high) >= 0:
            return bisect_sign(function, low, high)
        high *= 2
    raise ArithmeticError("positive root exceeds registered bracket budget")


def energy_interval(dry, usable, alpha, beta, gamma):
    d, u, a, b, c = map(Q, (dry, usable, alpha, beta, gamma))
    if d <= 0 or u <= 0 or a <= 0 or b < 0 or c < 0:
        raise ValueError("positive dry/usable/alpha and nonnegative beta/gamma required")
    if u <= b:
        return {"status": "EMPTY", "reason": "usable_not_above_linear_demand"}
    peak = 2 * (u - b) / (3 * a)
    maximum = (u - b) * peak ** 2 - a * peak ** 3 - u * d - c
    if maximum < 0:
        return {"status": "EMPTY", "reason": "negative_global_surplus_maximum"}
    if maximum == 0:
        return {"status": "TANGENT", "point_s": [peak.numerator, peak.denominator]}
    f = polynomial([-u * d - c, 0, u - b, -a])
    middle = (peak * SCALE).numerator // (peak * SCALE).denominator
    if f(middle) < 0:
        middle += 1
    if f(middle) < 0:
        return {"status": "UNRESOLVED", "reason": "positive_interval_narrower_than_s_grid"}
    high = max(2 * middle, SCALE)
    for _ in range(64):
        if f(high) <= 0:
            break
        high *= 2
    else:
        raise ArithmeticError("upper energy root exceeds registered bracket budget")
    return {"status": "INTERVAL", "roots": [bisect_sign(f, 0, middle),
                                                bisect_sign(f, middle, high, False)]}


def critical_energy(dry, alpha, beta, gamma):
    d, a, b, c = map(Q, (dry, alpha, beta, gamma))
    low = math.isqrt((d * SCALE ** 2).numerator // (d * SCALE ** 2).denominator)
    roots = positive_root(polynomial([-2 * b * d - 2 * c, -3 * a * d, 0, a]), low)
    return {"root_s": roots,
            "usable_Wh_kg": [float(b + 3 * a * Q(n, SCALE) / 2) for n in roots]}


@lru_cache(maxsize=None)
def cap_root(cubic, quadratic, constant, limit):
    if cubic < 0 or quadratic < 0 or not cubic + quadratic > 0:
        raise ValueError("nonmonotone cap")
    if constant >= limit:
        return (0, 0)
    result = positive_root(polynomial([Q(constant) - Q(limit), 0, quadratic, cubic]))
    return tuple(result)


def collect(m, a, design, material):
    sample = evaluate(m, a, design, material)
    dry = math.fsum(v for k, v in sample["inventory_kg"].items() if k != "battery")
    n, radius = a["lift_rotors"], design["rotor_radius_m"]
    h = G ** 1.5 / math.sqrt(2 * m["density_kg_m3"] * n * math.pi * radius ** 2) / .72 / .92
    climb = G * m["altitude_m"] / m["climb_s"] / .92
    speed = m["airspeed_m_s"]
    ground = speed - m["headwind_m_s"]
    if ground <= 10 or m["headwind_m_s"] > 15 or abs(m["cg_offset_m"]) > .05 or m["lost_channel"]:
        raise ValueError("this registered study excludes unsupported mission contexts")
    if a["lift_mechanism"] == "rotor":
        cruise = (.8 * h, 0, .5 * m["density_kg_m3"] * a["drag_area_m2"] * speed ** 3 / .8)
    else:
        cruise = (0, G * speed / a["lift_drag"] / .8 / .92, 0)
    segments = [("hover", (h, 0, 0), m["hover_s"]),
                ("climb", (h, climb, 0), m["climb_s"]),
                ("cruise", cruise, m["distance_m"] / ground),
                ("transition", (h * m["transition_scale"], 0, 0), a["transition_s"]),
                ("reserve_cruise", cruise, m["reserve_s"] + m["alternate_m"] / ground),
                ("reserve_hover", (h, 0, 0), 60)]
    coefficients = [math.fsum(power[i] * seconds / 3600 for _, power, seconds in segments)
                    for i in range(3)]
    usable = m["pack_Wh_kg"] * .8 * m["pack_health"]
    length = sample["arm_length_m"]
    allowable = material["allowable_Pa"] * material["joint_factor"] * m["allowable_scale"]
    unit = beam(G * m["load_factor"] / n, length, .24, design["wall_m"],
                material["modulus_Pa"], allowable)
    caps = [["gross_mass", 0, 1, 0, 4000],
            ["stress", 0, unit["stress_Pa"], 0, allowable],
            ["deflection", 0, unit["deflection_m"], 0, length / 20]]
    if a["lift_mechanism"] == "wing":
        caps.append(["cruise_lift", 0, G, 0,
                     .5 * m["density_kg_m3"] * speed ** 2 * a["wing_area_m2"] * 1.2])
    cooling = sample["inventory_kg"]["cooling"] * 1000 * max(0, 330 - m["ambient_K"]) / 30 * m["cooling_scale"]
    budget = min(design["power_W"], cooling / .08)
    limiting = "rated_power" if design["power_W"] <= cooling / .08 else "cooling"
    seen = set()
    for name, power, seconds in segments:
        if seconds and power not in seen:
            caps.append([limiting + ":" + name, *power, budget])
            seen.add(power)
    return {"coefficients": [dry, usable, *coefficients], "caps": caps,
            "fixed_exclusions": [] if sample["checks"]["footprint"] else ["footprint"]}


def solve(collected):
    d, u, a, b, c = collected["coefficients"]
    energy = energy_interval(d, u, a, b, c)
    cap_roots = [list(cap_root(*cap[1:])) for cap in collected["caps"]]
    answer = {"energy": energy, "cap_roots": cap_roots,
              "critical": critical_energy(d, a, b, c)}
    if collected["fixed_exclusions"] or energy["status"] == "EMPTY":
        answer["status"] = "EMPTY"
    elif energy["status"] != "INTERVAL":
        answer["status"] = energy["status"]
    else:
        lower, upper = energy["roots"]
        inner = [lower[1], min([upper[0]] + [r[0] for r in cap_roots])]
        outer = [lower[0], min([upper[1]] + [r[1] for r in cap_roots])]
        answer.update(inner_s=inner, outer_s=outer)
        if inner[0] < inner[1]:
            answer["status"] = "INTERVAL"
            middle = Q(inner[0] + inner[1], 2 * SCALE)
            answer["witness_battery_kg"] = float(middle ** 2 - Q(d))
        elif outer[0] > outer[1]:
            answer["status"] = "EMPTY"
        else:
            answer["status"] = "UNRESOLVED"
    return answer
