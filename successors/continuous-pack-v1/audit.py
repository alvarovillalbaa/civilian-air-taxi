"""Independent primitive Decimal reconstruction and direct rational certificates.

This module does not import solver. The physical derivation is shared, while
arithmetic, root-sign reconstruction and source re-evaluation are separate.
"""

from collections import Counter
from decimal import Decimal as D, localcontext
from fractions import Fraction as Q
from functools import lru_cache
import hashlib
import json
import math
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "src"))
from civilian_air_taxi.model import evaluate  # noqa: E402

S = 2 ** 32


def dec(value):
    return D.from_float(value) if isinstance(value, float) else D(value)


@lru_cache(maxsize=None)
def sine(angle):
    term = total = angle
    for k in range(1, 100):
        term *= -angle * angle / ((2 * k) * (2 * k + 1))
        total += term
        if abs(term) < D('1e-85'):
            return total
    raise ArithmeticError("Decimal sine series budget")


def primitive(mission, architecture, design, material):
    m = {k: dec(v) for k, v in mission.items() if type(v) in (int, float)}
    a = {k: dec(v) for k, v in architecture.items() if type(v) in (int, float)}
    d = {k: dec(v) for k, v in design.items() if type(v) in (int, float)}
    mat = {k: dec(v) for k, v in material.items() if type(v) in (int, float)}
    g, pi = dec(9.80665), dec(math.pi)
    length = (d['rotor_radius_m'] + dec(.2)) / sine(pi / a['lift_rotors'])
    outer, inner = dec(.24), dec(.24) - 2 * d['wall_m']
    area = pi * (outer * outer - inner * inner) / 4
    inertia = pi * (outer ** 4 - inner ** 4) / 64
    cooling_mass = 20 + d['power_W'] * dec(.08) / 1000 * dec(1.2)
    dry = (m['occupancy'] * (m['passenger_kg'] + m['checked_bag_kg']) + m['pilot_kg']
           + (35 if m['pilot_kg'] else 90) + 450 + d['power_W'] / m['power_W_kg']
           + a['lift_rotors'] * (12 + 3 * d['rotor_radius_m'] ** 2) + a['wing_tilt_kg']
           + area * length * a['lift_rotors'] * mat['density_kg_m3']
           + mat['joint_kg'] + mat['access_kg'] + cooling_mass + 45)
    h = g * g.sqrt() / ((2 * m['density_kg_m3'] * a['lift_rotors'] * pi * d['rotor_radius_m'] ** 2).sqrt()
                       * dec(.72) * dec(.92))
    climb = g * m['altitude_m'] / (m['climb_s'] * dec(.92))
    ground = m['airspeed_m_s'] - m['headwind_m_s']
    if architecture['lift_mechanism'] == 'rotor':
        cruise = (dec(.8) * h, D(0), m['density_kg_m3'] * a['drag_area_m2'] * m['airspeed_m_s'] ** 3 / (2 * dec(.8)))
    else:
        cruise = (D(0), g * m['airspeed_m_s'] / (a['lift_drag'] * dec(.8) * dec(.92)), D(0))
    segments = [('hover', (h, D(0), D(0)), m['hover_s']),
                ('climb', (h, climb, D(0)), m['climb_s']),
                ('cruise', cruise, m['distance_m'] / ground),
                ('transition', (h * m['transition_scale'], D(0), D(0)), a['transition_s']),
                ('reserve_cruise', cruise, m['reserve_s'] + m['alternate_m'] / ground),
                ('reserve_hover', (h, D(0), D(0)), D(60))]
    energy = [sum(power[i] * seconds / 3600 for _, power, seconds in segments) for i in range(3)]
    force = g * m['load_factor'] / a['lift_rotors']
    stress = force * length * outer / (2 * inertia)
    deflection = force * length ** 3 / (3 * mat['modulus_Pa'] * inertia)
    caps = [['gross_mass', D(0), D(1), D(0), D(4000)],
            ['stress', D(0), stress, D(0), mat['allowable_Pa'] * mat['joint_factor'] * m['allowable_scale']],
            ['deflection', D(0), deflection, D(0), length / 20]]
    if architecture['lift_mechanism'] == 'wing':
        caps.append(['cruise_lift', D(0), g, D(0), m['density_kg_m3'] * m['airspeed_m_s'] ** 2 * a['wing_area_m2'] * dec(1.2) / 2])
    cooling = cooling_mass * 1000 * max(D(0), 330 - m['ambient_K']) * m['cooling_scale'] / 30
    budget = min(d['power_W'], cooling / dec(.08))
    prefix = 'rated_power' if d['power_W'] <= cooling / dec(.08) else 'cooling'
    seen = set()
    for name, power, seconds in segments:
        if seconds and power not in seen:
            caps.append([prefix + ':' + name, *power, budget]); seen.add(power)
    return [dry, m['pack_Wh_kg'] * dec(.8) * m['pack_health'], *energy], caps, segments


def energy_certificate(coefficients, interval):
    d, u, a, b, c = map(Q, coefficients)
    def surplus(n):
        s = Q(n, S)
        return u * (s * s - d) - a * s ** 3 - b * s * s - c
    peak = 2 * (u - b) / (3 * a)
    maximum = u * (peak * peak - d) - a * peak ** 3 - b * peak * peak - c
    if interval['status'] == 'EMPTY':
        assert u <= b or maximum < 0
        return 1
    if interval['status'] == 'TANGENT':
        assert maximum == 0 and Q(*interval['point_s']) == peak
        return 2
    assert interval['status'] == 'INTERVAL' and u > b and maximum > 0
    low, high = interval['roots']
    assert low[1] - low[0] in (0, 1) and high[1] - high[0] in (0, 1)
    assert surplus(low[0]) <= 0 <= surplus(low[1])
    assert surplus(high[0]) >= 0 >= surplus(high[1])
    assert Q(low[1], S) <= peak <= Q(high[0], S)
    for left, right in (low, high):
        assert Q(right * right - left * left, S * S) <= Q(1, 100000)
    return 10


def audit():
    start = time.monotonic()
    raw = (HERE / 'results/study.json').read_bytes()
    data = json.loads(raw)
    catalog = json.loads((ROOT / 'architectures/catalog.json').read_text())
    missions = {m['id']: m for m in json.loads((ROOT / 'missions/main.json').read_text())}
    architectures = {a['id']: a for a in catalog['architectures']}
    materials = {m['id']: m for m in catalog['materials']}
    geometry = {g['id']: g for g in data['geometries']}
    designs = {d['id']: d for d in catalog['designs']}
    assert data['scale'] == S and len(data['rows']) == 6912
    assert {(r['mission_id'], r['geometry_id']) for r in data['rows']} == {(m, g) for m in missions for g in geometry}
    decimal_count = rational_count = grid_count = witness_count = 0
    maximum = D(0)
    statuses, energy_statuses = Counter(), Counter()
    legacy_missions, continuous_missions = set(), set()
    def compare(executed, reference):
        nonlocal decimal_count, maximum
        error = abs(dec(executed) - reference) / max(D(1), abs(reference))
        maximum = max(maximum, error); decimal_count += 1
        assert error <= D('5e-12'), (executed, str(reference), str(error))
    with localcontext() as context:
        context.prec = 80
        for cap_set in data['cap_sets']:
            assert not cap_set['fixed_exclusions']
            for cap, root in zip(cap_set['caps'], cap_set['roots'], strict=True):
                _, a, b, c, limit = cap
                a, b, c, limit = map(Q, (a, b, c, limit))
                assert a >= 0 and b >= 0 and a + b > 0 and c < limit
                left, right = (Q(n, S) for n in root)
                assert a * left ** 3 + b * left ** 2 + c <= limit
                assert a * right ** 3 + b * right ** 2 + c >= limit
                assert root[1] - root[0] in (0, 1)
                assert right ** 2 - left ** 2 <= Q(1, 100000)
                rational_count += 6
        for row in data['rows']:
            mission = missions[row['mission_id']]; entry = geometry[row['geometry_id']]
            design = entry['base_design']; arch = architectures[design['architecture']]; mat = materials[design['material']]
            coefficients, caps, segments = primitive(mission, arch, design, mat)
            for executed, reference in zip(row['coefficients'], coefficients, strict=True): compare(executed, reference)
            cap_set = data['cap_sets'][row['cap_set']]
            assert len(caps) == len(cap_set['caps'])
            for supplied, expected in zip(cap_set['caps'], caps, strict=True):
                assert supplied[0] == expected[0]
                for x, y in zip(supplied[1:], expected[1:], strict=True): compare(x, y)
            rational_count += energy_certificate(row['coefficients'], row['energy'])
            dry, usable, alpha, beta, gamma = map(Q, row['coefficients'])
            critical = row['critical']; lo, hi = (Q(n, S) for n in critical['root_s'])
            def stationarity(s): return alpha * s ** 3 - 3 * alpha * dry * s - 2 * beta * dry - 2 * gamma
            assert stationarity(lo) <= 0 <= stationarity(hi) and lo * lo > dry
            assert critical['root_s'][1] - critical['root_s'][0] in (0, 1)
            assert hi * hi - lo * lo <= Q(1, 100000)
            for n, endpoint in zip(critical['root_s'], critical['usable_Wh_kg'], strict=True):
                compare(endpoint, dec(float(beta + 3 * alpha * Q(n, S) / 2)))
            rational_count += 5
            if row['energy']['status'] == 'INTERVAL':
                first, last = row['energy']['roots']
                inside = [first[1], min([last[0]] + [r[0] for r in cap_set['roots']])]
                outside = [first[0], min([last[1]] + [r[1] for r in cap_set['roots']])]
                assert row['inner_s'] == inside and row['outer_s'] == outside
                expected_status = 'INTERVAL' if inside[0] < inside[1] else 'EMPTY' if outside[0] > outside[1] else 'UNRESOLVED'
                assert row['status'] == expected_status; rational_count += 3
            else:
                assert row['status'] == row['energy']['status']
            native_grid = []
            for ident in entry['design_ids']:
                point = designs[ident]; native = evaluate(mission, arch, point, mat)
                gross = coefficients[0] + dec(point['battery_kg'])
                power = [a * gross * gross.sqrt() + b * gross + c for _, (a, b, c), seconds in segments if seconds]
                energy = sum((a * gross * gross.sqrt() + b * gross + c) * seconds / 3600
                             for _, (a, b, c), seconds in segments)
                compare(native['mass_kg'], gross); compare(native['required_Wh'], energy); compare(native['peak_W'], max(power))
                native_grid.append(native['screen_status']); grid_count += 1
            assert native_grid == row['legacy_grid_status']
            if 'pass' in native_grid: legacy_missions.add(mission['id'])
            if row['status'] == 'INTERVAL':
                exact_gross = Q(sum(row['inner_s']), 2 * S) ** 2
                compare(row['witness_battery_kg'], dec(float(exact_gross - dry)))
                native = evaluate(mission, arch, dict(design, battery_kg=row['witness_battery_kg']), mat)
                assert native['screen_status'] == 'pass' and native['global_feasibility'] == 'insufficiently_modeled'
                witness_count += 1; continuous_missions.add(mission['id'])
            statuses[row['status']] += 1; energy_statuses[row['energy']['status']] += 1
            if time.monotonic() - start > 180: raise TimeoutError('independent phase 180 s budget')
    summary = data['summary']
    assert dict(statuses) == summary['status_counts'] and dict(energy_statuses) == summary['energy_only_counts']
    assert grid_count == summary['old_grid_points'] == 20736 and witness_count == summary['native_witnesses']
    assert sorted(legacy_missions) == summary['legacy_pass_missions']
    assert sorted(continuous_missions) == summary['continuous_pass_missions']
    assert sorted(continuous_missions - legacy_missions) == summary['new_continuous_pass_missions']
    return {'status': 'PASS', 'study_sha256': hashlib.sha256(raw).hexdigest(), 'conditions': len(data['rows']),
            'Decimal80_comparisons': decimal_count, 'exact_rational_predicates': rational_count,
            'native_grid_points': grid_count, 'native_continuous_witnesses': witness_count,
            'maximum_Decimal_relative_reconstruction_error': str(maximum),
            'physical_validation': False, 'shared_written_physics_derivation': True,
            'solver_imported': False, 'root_certificates_scope': 'Real extension of collected native binary coefficients'}
