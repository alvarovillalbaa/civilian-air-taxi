"""Exact static compliance clipping of certified battery-mass intervals."""

from fractions import Fraction as Q


def battery_interval(s_values, scale, dry):
    return tuple(Q(s, scale) ** 2 - dry for s in s_values)


def extra_shear(diameter, wall, length, ratio):
    if ratio is None:
        return Q(0)
    inner = diameter - 2 * wall
    return 3 * (diameter ** 2 + inner ** 2) / (16 * length ** 2 * ratio)


def thresholds(flex_gross, dry, inner, outer):
    def allowed(battery):
        return flex_gross / (dry + battery) - 1

    return {"preserve_all": (max(Q(0), allowed(outer[1])), allowed(inner[1])),
            "retain_some": (allowed(inner[0]), allowed(outer[0]))}


def clipped(bounds, cap):
    return (bounds[0], min(bounds[1], cap)) if bounds[0] <= cap else None


def limits(flex_gross, dry, inner, outer, extra):
    cap = flex_gross / (1 + extra) - dry
    if not extra:
        return {"status": "BASELINE", "battery_cap_kg": cap, "inner_kg": inner, "outer_kg": outer}
    lo, hi = clipped(inner, cap), clipped(outer, cap)
    if hi is None:
        status = "EXCLUDED"
    elif lo is None:
        status = "EXISTENCE_UNRESOLVED"
    elif cap >= outer[1]:
        status = "PRESERVED"
    elif cap < inner[1]:
        status = "TRUNCATED"
    else:
        status = "NONEMPTY_EFFECT_UNRESOLVED"
    return {"status": status, "battery_cap_kg": cap, "inner_kg": lo, "outer_kg": hi}
