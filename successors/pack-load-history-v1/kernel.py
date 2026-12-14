"""Rational resistive-demand and carried thermal/order enclosures."""
from fractions import Fraction as Q
from functools import lru_cache
import math


def add(a, b):
    return [a[0]+b[0], a[1]+b[1]]


def sub(a, b):
    return [a[0]-b[1], a[1]-b[0]]


def mul(a, b):
    values = [x*y for x in a for y in b]
    return [min(values), max(values)]


def scale(a, x):
    return mul(a, [x, x])


def divide(a, b):
    if b[0] <= 0:
        raise ValueError('positive interval denominator')
    return mul(a, [1/b[1], 1/b[0]])


def integers(values, bits):
    s = 2**bits
    return [values[0].numerator*s//values[0].denominator, -((-values[1].numerator*s)//values[1].denominator)]


def rational(values, bits):
    return [Q(v, 2**bits) for v in values]


def sqrt_interval(value, bits):
    if value < 0:
        raise ValueError('negative square root')
    s = 2**bits; n = math.isqrt(value.numerator*s*s//value.denominator)
    lo = Q(n, s); hi = lo if lo*lo == value else Q(n+1, s)
    assert lo*lo <= value <= hi*hi
    return [lo, hi]


@lru_cache(maxsize=4096)
def decay(x):
    if not 0 <= x <= 6:
        raise ValueError('exponential support[0,6]')
    term = total = Q(1)
    for n in range(1, 65):
        term *= x/n; total += term
    upper = total+(term*x/65)/(1-x/66)
    return [1/upper, 1/total]


def hold(power_per_kg, resistance, U, protocol):
    p, r = power_per_kg, resistance
    if p < 0 or r < 0 or U <= 0:
        raise ValueError('nonnegative demand/resistance,positiveOCV')
    D = U*U-4*r*p
    if D <= 0:
        return None
    root = sqrt_interval(D, protocol['sqrt_bits'])
    voltage = scale(add([U, U], root), Q(1, 2))
    current = divide([p, p], voltage)
    heat = scale(mul(current, current), r); chemical = scale(current, U)
    residual = sub(sub(chemical, [p, p]), heat)
    if not residual[0] <= 0 <= residual[1]:
        raise ValueError('electrical work/Joule identity refused')
    return {'voltage': voltage, 'heat_W_kg': heat, 'chemical_W_kg': chemical}


def temperature_history(holds, order, ambient, c, g, protocol):
    theta = [Q(0), Q(0)]; peaks = [theta]
    for i in order:
        item = holds[i]; E = decay(g*item['duration_s']/c)
        equilibrium = scale(item['heat_W_kg'], 1/g)
        theta = add(mul(E, theta), mul(sub([Q(1), Q(1)], E), equilibrium))
        theta = rational(integers(theta, protocol['temperature_bits']), protocol['temperature_bits'])
        peaks.append(theta)
    final = add(theta, [ambient, ambient])
    peak = [ambient+max(v[0] for v in peaks), ambient+max(v[1] for v in peaks)]
    return peak, final


def upper_gate(values, limit):
    return 'PASS' if values[1] <= limit else 'FAIL' if values[0] > limit else 'UNRESOLVED'


def lower_gate(values, limit):
    return 'PASS' if values[0] >= limit else 'FAIL' if values[1] < limit else 'UNRESOLVED'


def case(profile, resistance, inputs, protocol):
    mass, ambient, budget = map(Q, (profile['mass_kg'], profile['ambient_K'], profile['available_Wh']))
    U = Q(inputs['open_circuit_V']); c = Q(inputs['heat_capacity_J_kgK']); g = Q(inputs['ambient_conductance_W_kgK'])
    if not (mass > 0 and ambient > 0 and budget > 0 and c > 0 and g > 0):
        raise ValueError('positive fixed profile/card required')
    holds = []
    for index, segment in enumerate(profile['segments']):
        _, power, seconds, _ = segment; dt = Q(seconds); p = Q(power)/mass
        if dt < 0 or p < 0:
            raise ValueError('nonnegative held input required')
        if dt == 0:
            continue
        result = hold(p, resistance, U, protocol)
        if result is None:
            return ['NO_STABLE_BRANCH', 'UNAVAILABLE', 'UNAVAILABLE', 'UNAVAILABLE', 'FAIL', index]+[None]*12
        holds.append(dict(result, duration_s=dt, power_per_kg=p))
    if not holds:
        raise ValueError('at least one active hold required')
    voltage = [min(h['voltage'][0] for h in holds), min(h['voltage'][1] for h in holds)]
    chemical = [Q(0), Q(0)]; joule = [Q(0), Q(0)]; terminal = Q(0)
    for h in holds:
        factor = mass*h['duration_s']/3600
        chemical = add(chemical, scale(h['chemical_W_kg'], factor)); joule = add(joule, scale(h['heat_W_kg'], factor))
        terminal += mass*h['power_per_kg']*h['duration_s']/3600
    balance = sub(sub(chemical, [terminal, terminal]), joule)
    if not balance[0] <= 0 <= balance[1]:
        raise ValueError('complete chemical/terminal/Joule identity refused')
    listed = list(range(len(holds))); ascending = sorted(listed, key=lambda i: holds[i]['power_per_kg'])
    listed_peak, listed_final = temperature_history(holds, listed, ambient, c, g, protocol)
    _, minimum_final = temperature_history(holds, list(reversed(ascending)), ambient, c, g, protocol)
    _, maximum_peak = temperature_history(holds, ascending, ambient, c, g, protocol)
    voltage_int = integers(voltage, protocol['voltage_bits']); chemical_int = integers(chemical, protocol['energy_Wh_bits'])
    temps = [integers(values, protocol['temperature_bits']) for values in (listed_peak, listed_final, minimum_final, maximum_peak)]
    voltage_q = rational(voltage_int, protocol['voltage_bits']); chemical_q = rational(chemical_int, protocol['energy_Wh_bits'])
    if voltage_q[1]-voltage_q[0] > Q(protocol['voltage_width_V_exact']) or chemical_q[1]-chemical_q[0] > Q(protocol['chemical_energy_width_Wh_exact']):
        raise ValueError('electrical enclosure width refused')
    if any(Q(t[1]-t[0], 2**protocol['temperature_bits']) > Q(protocol['temperature_width_K_exact']) for t in temps):
        raise ValueError('thermal enclosure width refused')
    gates = [lower_gate(voltage_q, Q(inputs['minimum_terminal_V'])), upper_gate(chemical_q, budget),
             upper_gate(rational(temps[-1], protocol['temperature_bits']), Q(inputs['temperature_cap_K']))]
    joint = 'FAIL' if 'FAIL' in gates else 'PASS' if gates == ['PASS']*3 else 'UNRESOLVED'
    return ['PASS', *gates, joint, None, *voltage_int, *chemical_int, *(v for pair in temps for v in pair)]
