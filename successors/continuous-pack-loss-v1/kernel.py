"""Convex continuum certificates for the registered constant-coefficient pack."""
from fractions import Fraction as Q
import hashlib
import record

GRID = 2**36
SUPPORT = 2**48
MARGIN = 2**40
BASE = record.module('_cpl_old_interval_math', record.OWNER/'successors/pack-load-history-v1/kernel.py')
PARENT = record.inherited()


def exact(token):
    value = float.fromhex(token)
    return Q(*value.as_integer_ratio())


def profile(raw):
    result = {key: exact(raw[key]) for key in ['dry_kg', 'usable_Wh_kg', 'ambient_K']}
    result['segments'] = [(name, *map(exact, values)) for name, *values in raw['segments'] if exact(values[-1]) > 0]
    result['native_inner'] = [n*16 for n in raw['native_inner_s_2pow32']]
    result['native_outer'] = [n*16 for n in raw['native_outer_s_2pow32']]
    assert result['dry_kg'] > 0 and result['usable_Wh_kg'] > 0 and result['ambient_K'] < 330
    assert result['segments'] and all(all(v >= 0 for v in row[1:]) for row in result['segments'])
    return result


def powers(data, s):
    d = data['dry_kg']
    assert s*s > d
    out = []
    for name, a, b, c, dt in data['segments']:
        numerator = a*s**3+b*s*s+c
        denominator = s*s-d
        p = numerator/denominator
        derivative = (a*s**4-3*a*d*s*s-2*(b*d+c)*s)/denominator**2
        out.append((name, p, derivative, dt))
    return out


def voltage(data, r, p):
    U, minimum = Q(p['cards']['OCV_V']), Q(p['cards']['V_min_V'])
    assert r > 0 and U/2 < minimum < U
    limit = minimum*(U-minimum)/r
    inner, outer = data['native_inner'][:], data['native_outer'][:]
    for _, a, b, c, _ in data['segments']:
        if a == 0:
            if limit <= b:
                return {'inner_s': [1, 0], 'outer_s': [1, 0]}
            root = BASE.sqrt_interval(data['dry_kg']+(b*data['dry_kg']+c)/(limit-b), 32)
            lo = [int(root[0]*GRID), int(root[1]*GRID)]
            inner[0], outer[0] = max(inner[0], lo[1]), max(outer[0], lo[0])
        else:
            solved = PARENT.energy_interval(data['dry_kg'], limit, a, b, c)
            if solved['status'] == 'EMPTY':
                return {'inner_s': [1, 0], 'outer_s': [1, 0]}
            if solved['status'] in ['TANGENT', 'UNRESOLVED']:
                peak = Q(*solved['point_s']) if solved['status'] == 'TANGENT' else 2*(limit-b)/(3*a)
                at = peak*GRID
                low, high = at.__floor__(), at.__ceil__()
                inner[0], inner[1] = max(inner[0], high), min(inner[1], low)
                outer[0], outer[1] = max(outer[0], low), min(outer[1], high)
            else:
                assert solved['status'] == 'INTERVAL'
                low, high = [[n*16 for n in pair] for pair in solved['roots']]
                inner[0], inner[1] = max(inner[0], low[1]), min(inner[1], high[0])
                outer[0], outer[1] = max(outer[0], low[0]), min(outer[1], high[1])
    return {'inner_s': inner, 'outer_s': outer}


def quantize(interval, bits):
    return BASE.rational(BASE.integers(interval, bits), bits)


def point(data, resistance, at, p):
    U = Q(p['cards']['OCV_V'])
    c, g = Q(p['cards']['c_J_kgK']), Q(p['cards']['g_W_kgK'])
    s = Q(at, GRID)
    holds = []
    chemical = [Q(0), Q(0)]
    chemical_d = [Q(0), Q(0)]
    for _, power, derivative, dt in powers(data, s):
        discriminant = U*U-4*resistance*power
        assert discriminant > 0, 'point outside strict stable branch'
        root = BASE.sqrt_interval(discriminant, p['sqrt_bits'])
        f = BASE.scale(BASE.sub([U, U], root), U/(2*resistance))
        fd = BASE.divide([U*derivative, U*derivative], root)
        heat = BASE.sub(f, [power, power])
        heat[0] = max(Q(0), heat[0])
        hd = BASE.sub(fd, [derivative, derivative])
        chemical = BASE.add(chemical, BASE.scale(f, dt/3600))
        chemical_d = BASE.add(chemical_d, BASE.scale(fd, dt/3600))
        holds.append((power, heat, hd, dt))
    order = sorted(range(len(holds)), key=lambda j: holds[j][0])
    theta, theta_d = [Q(0), Q(0)], [Q(0), Q(0)]
    for j in order:
        _, heat, hd, dt = holds[j]
        decay = BASE.decay(g*dt/c)
        weight = BASE.scale(BASE.sub([Q(1), Q(1)], decay), 1/g)
        theta = quantize(BASE.add(BASE.mul(decay, theta), BASE.mul(weight, heat)), p['carried_bits'])
        theta_d = quantize(BASE.add(BASE.mul(decay, theta_d), BASE.mul(weight, hd)), p['carried_bits'])
    margin = {'chemical': BASE.sub(BASE.scale(chemical, 1/data['usable_Wh_kg']), [Q(1), Q(1)]),
              'thermal': BASE.sub(BASE.scale(theta, 1/(Q(p['cards']['T_max_K'])-data['ambient_K'])), [Q(1), Q(1)])}
    derivatives = {'chemical': BASE.scale(chemical_d, 1/data['usable_Wh_kg']),
                   'thermal': BASE.scale(theta_d, 1/(Q(p['cards']['T_max_K'])-data['ambient_K']))}
    return margin, derivatives


def support(at, gate, value, derivative, domain):
    x = Q(at, GRID)
    slope_integer = (((derivative[0]+derivative[1])/2)*SUPPORT).__floor__()
    slope = Q(slope_integer, SUPPORT)
    error = max(abs(slope-derivative[0]), abs(slope-derivative[1]))
    radius = max(abs(Q(n, GRID)-x) for n in domain)
    intercept = ((value[0]-slope*x-error*radius)*SUPPORT).__floor__()
    return {'at_s': at, 'gate': gate, 'slope': slope_integer, 'intercept': intercept}


def cut(bounds, proof):
    a, b = proof['slope'], proof['intercept']
    low, high = bounds
    if a > 0:
        high = min(high, (Q(-b*GRID, a)).__ceil__())
    elif a < 0:
        low = max(low, (Q(-b*GRID, a)).__floor__())
    elif b > 0:
        return [1, 0]
    return [low, high]


def mass_gap(a, b):
    return Q(b*b-a*a, GRID*GRID)


def solve(data, resistance, p):
    domain = voltage(data, resistance, p)
    base = domain['outer_s']
    result = {'voltage': domain, 'supports': [], 'inner_points': [], 'outer_s': base[:], 'queries': 0,
              'query_tape_sha256': hashlib.sha256(b'').hexdigest()}
    if base[0] > base[1]:
        return dict(result, status='EMPTY_VOLTAGE')
    U = Q(p['cards']['OCV_V'])
    if any(power >= U*U/(4*resistance) for n in base for _, power, _, _ in powers(data, Q(n, GRID))):
        return dict(result, status='UNRESOLVED_STABILITY_EDGE')
    outer = base[:]
    inner = None
    active_left = active_right = constant = None
    tape = hashlib.sha256()
    points = {}
    for _ in range(p['maximum_queries_per_case']):
        if outer[0] > outer[1]:
            break
        if inner is None:
            at = (outer[0]+outer[1])//2
        else:
            left = mass_gap(outer[0], inner[0])
            right = mass_gap(inner[1], outer[1])
            if max(left, right) <= Q(p['boundary_gap_kg']) and inner[0] < inner[1]:
                break
            at = (outer[0]+inner[0])//2 if left >= right else (inner[1]+outer[1]+1)//2
        values, derivatives = point(data, resistance, at, p)
        integers = {gate: BASE.integers(v, 40) for gate, v in values.items()}
        tape.update(record.encoded([at, integers]))
        result['queries'] += 1
        for gate in ['chemical', 'thermal']:
            proof = support(at, gate, values[gate], derivatives[gate], base)
            clipped = cut(outer, proof)
            if proof['slope'] == 0 and proof['intercept'] > 0:
                constant = proof
                outer = clipped
                break
            if clipped[0] > outer[0]:
                active_left = proof
            if clipped[1] < outer[1]:
                active_right = proof
            outer = clipped
        if outer[0] > outer[1]:
            break
        if all(value[1] <= 0 for value in integers.values()) and domain['inner_s'][0] <= at <= domain['inner_s'][1]:
            if inner is None:
                inner = [at, at]
            else:
                inner = [min(at, inner[0]), max(at, inner[1])]
            points[at] = integers
        elif outer[0] == outer[1]:
            break
    result['supports'] = [constant] if constant is not None else [proof for proof in [active_left, active_right] if proof is not None]
    result['outer_s'] = outer
    result['query_tape_sha256'] = tape.hexdigest()
    if outer[0] > outer[1]:
        assert inner is None
        return dict(result, status='EMPTY_CONVEX')
    if inner is None:
        return dict(result, status='UNRESOLVED')
    result['inner_points'] = [{'at_s': at, 'margins': points[at]} for at in dict.fromkeys(inner)]
    gaps = [mass_gap(outer[0], inner[0]), mass_gap(inner[1], outer[1])]
    assert all(v >= 0 for v in gaps)
    result['boundary_gaps_kg'] = list(map(str, gaps))
    done = len(result['inner_points']) == 2 and max(gaps) <= Q(p['boundary_gap_kg'])
    return dict(result, status='INTERVAL_CERTIFIED' if done else 'INTERVAL_PARTIAL')
