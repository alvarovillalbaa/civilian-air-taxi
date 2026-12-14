"""Selected continuum certificates, independently checked without search code."""
import argparse
from collections import Counter
from decimal import Decimal as D, localcontext
from fractions import Fraction as F
from functools import lru_cache
import re
import json
import record

GRID = 2**36
LINE = 2**48
POINT = 2**40


def hexadecimal(token):
    match = re.fullmatch(r'(-?)0x([01])\.([0-9a-f]{1,13})p([+-][0-9]{1,4})', token)
    assert match
    sign, head, digits, exponent = match.groups()
    assert (head == '0' and digits == '0' and exponent == '+0') or len(digits) == 13
    power = int(exponent)-4*len(digits)
    assert -1100 <= power <= 1023
    result = F(int(head+digits, 16))*F(2)**power
    return -result if sign else result


def add(a, b):
    return [a[0]+b[0], a[1]+b[1]]


def multiply(a, b):
    values = [a[i]*b[j] for i in [0, 1] for j in [0, 1]]
    return [min(values), max(values)]


def times(a, value):
    return multiply(a, [value, value])


def round_interval(a, bits=80):
    scale = 2**bits
    return [F((a[0]*scale).__floor__(), scale), F((a[1]*scale).__ceil__(), scale)]


def square_root(value, bits=96):
    assert value >= 0
    with localcontext() as context:
        context.prec = 120
        proposal = (D(value.numerator)/D(value.denominator)).sqrt()
        n = int(proposal*(2**bits))
    scale = 2**bits
    while F(n, scale)**2 > value:
        n -= 1
    while F(n+1, scale)**2 <= value:
        n += 1
    assert F(n, scale)**2 <= value < F(n+1, scale)**2
    return [F(n, scale), F(n, scale) if F(n, scale)**2 == value else F(n+1, scale)]


@lru_cache(maxsize=4096)
def exponential(value):
    assert 0 <= value <= 6
    term = total = F(1)
    for n in range(1, 81):
        term *= -value/n
        total += term
    lower = total+term*(-value/81)
    assert 0 < lower <= total <= 1
    return [lower, total]


def data(raw):
    result = {name: hexadecimal(raw[name]) for name in ['dry_kg', 'usable_Wh_kg', 'ambient_K']}
    result['segments'] = [(row[0], *[hexadecimal(v) for v in row[1:]]) for row in raw['segments'] if hexadecimal(row[-1]) > 0]
    result['native_inner'] = [n*16 for n in raw['native_inner_s_2pow32']]
    result['native_outer'] = [n*16 for n in raw['native_outer_s_2pow32']]
    return result


def source():
    parent = record.load(record.OWNER/'successors/continuous-pack-v1/results/study.json')
    previous = record.load(record.OWNER/'successors/pack-load-history-v1/profiles.json')['profiles']
    stored = record.load(record.HERE/'profiles.json')
    wanted = [(i, row) for i, row in enumerate(parent['rows']) if row['status'] == 'INTERVAL']
    assert len(wanted) == len(previous) == len(stored['profiles']) == 1884
    maximum_error = D(0)
    with localcontext() as context:
        context.prec = 100
        for raw, (index, row), old in zip(stored['profiles'], wanted, previous, strict=True):
            assert raw['parent_index'] == old['parent_index'] == index
            assert raw['source_row_sha256'] == old['source_row_sha256'] == record.digest(row)
            assert raw['mission_id'] == old['mission_id'] == row['mission_id']
            assert raw['geometry_id'] == old['geometry_id'] == row['geometry_id']
            assert raw['native_inner_s_2pow32'] == row['inner_s'] and raw['native_outer_s_2pow32'] == row['outer_s']
            assert hexadecimal(raw['dry_kg']) == F(row['coefficients'][0])
            assert hexadecimal(raw['usable_Wh_kg']) == F(row['coefficients'][1])
            assert hexadecimal(raw['ambient_K']) == F(old['ambient_K'])
            assert hexadecimal(raw['old_witness_battery_kg']) == F(old['mass_kg'])
            caps = parent['cap_sets'][row['cap_set']]['caps']
            powers = {tuple(F(x) for x in cap[1:4]) for cap in caps if ':' in cap[0]}
            gross = F(row['coefficients'][0])+F(old['mass_kg'])
            x = D(gross.numerator)/D(gross.denominator)
            assert len(raw['segments']) == len(old['segments']) == 6
            for current, former in zip(raw['segments'], old['segments'], strict=True):
                name, a, b, c, dt = current[0], *[hexadecimal(v) for v in current[1:]]
                assert name == former[0] and dt == F(former[2])
                if dt > 0:
                    assert (a, b, c) in powers
                decimals = [D(v.numerator)/D(v.denominator) for v in [a, b, c]]
                power = decimals[0]*x*x.sqrt()+decimals[1]*x+decimals[2]
                expected = D.from_float(former[1]) if type(former[1]) is float else D(former[1])
                maximum_error = max(maximum_error, abs(power-expected)/(1+abs(expected)))
    assert maximum_error < D('2e-12')
    return stored['profiles'], {'profiles': 1884, 'source_conditions': 6912, 'active_coefficients_match_parent_power_caps': True,
                                'all_six_labels_and_durations_match_native_profiles': True,
                                'Decimal_precision': 100, 'maximum_native_power_relative_error': str(maximum_error)}


def voltage_bounds(values, resistance, p):
    """Direct rational surplus roots on a finer grid; no inherited solver."""
    U, V = F(p['cards']['OCV_V']), F(p['cards']['V_min_V'])
    limit = V*(U-V)/resistance
    lower, upper = values['native_outer']
    d = values['dry_kg']
    for _, a, b, c, _ in values['segments']:
        if a == 0:
            if b >= limit:
                return [1, 0]
            roots = square_root((limit*d+c)/(limit-b), 36)
            lower = max(lower, int(roots[0]*GRID))
        else:
            peak = 2*(limit-b)/(3*a)
            if peak <= 0:
                return [1, 0]

            def surplus(s):
                return limit*(s*s-d)-(a*s**3+b*s*s+c)

            maximum = surplus(peak)
            if maximum < 0:
                return [1, 0]
            if maximum == 0:
                lower, upper = max(lower, (peak*GRID).__floor__()), min(upper, (peak*GRID).__ceil__())
                continue
            middle = (peak*GRID).__floor__()
            if surplus(F(middle, GRID)) < 0:
                middle += 1
            if surplus(F(middle, GRID)) < 0:
                lower, upper = max(lower, (peak*GRID).__floor__()), min(upper, (peak*GRID).__ceil__())
                continue
            l, h = 0, middle
            while h-l > 1:
                j = (l+h)//2
                if surplus(F(j, GRID)) >= 0:
                    h = j
                else:
                    l = j
            low = l if surplus(F(h, GRID)) != 0 else h
            l, h = middle, max(2*middle, GRID)
            for _ in range(64):
                if surplus(F(h, GRID)) <= 0:
                    break
                h *= 2
            else:
                raise AssertionError('audit voltage bracket budget')
            while h-l > 1:
                j = (l+h)//2
                if surplus(F(j, GRID)) >= 0:
                    l = j
                else:
                    h = j
            high = l if surplus(F(l, GRID)) == 0 else h
            lower, upper = max(lower, low), min(upper, high)
    return [lower, upper]


def demand(values, s):
    d = values['dry_kg']
    denominator = s*s-d
    assert denominator > 0
    out = []
    for _, a, b, c, dt in values['segments']:
        numerator = a*s*s*s+b*s*s+c
        first = 3*a*s*s+2*b*s
        out.append((numerator/denominator, (first*denominator-numerator*2*s)/denominator**2, dt))
    return out


def point(values, resistance, at, p):
    U = F(p['cards']['OCV_V'])
    c, g = F(p['cards']['c_J_kgK']), F(p['cards']['g_W_kgK'])
    holds = []
    chemical = [F(0), F(0)]
    derivative = [F(0), F(0)]
    for power, dp, dt in demand(values, F(at, GRID)):
        discriminant = U*U-4*resistance*power
        assert discriminant > 0
        root = square_root(discriminant)
        # p/V is algebraically separate from the primary U*(U-sqrtD)/(2r).
        voltage = [(U+root[0])/2, (U+root[1])/2]
        f = [U*power/voltage[1], U*power/voltage[0]]
        fd = multiply([U*dp, U*dp], [1/root[1], 1/root[0]])
        heat = [f[0]-power, f[1]-power]
        heat[0] = max(F(0), heat[0])
        hd = [fd[0]-dp, fd[1]-dp]
        chemical = add(chemical, times(f, dt/3600))
        derivative = add(derivative, times(fd, dt/3600))
        holds.append((power, heat, hd, dt))
    order = sorted(range(len(holds)), key=lambda j: holds[j][0])
    suffix = [F(1), F(1)]
    theta, theta_d = [F(0), F(0)], [F(0), F(0)]
    for j in reversed(order):
        _, heat, hd, dt = holds[j]
        decay = exponential(g*dt/c)
        weight = times(multiply([1-decay[1], 1-decay[0]], suffix), 1/g)
        theta = round_interval(add(theta, multiply(weight, heat)))
        theta_d = round_interval(add(theta_d, multiply(weight, hd)))
        suffix = round_interval(multiply(suffix, decay))
    headroom = F(p['cards']['T_max_K'])-values['ambient_K']
    margins = {'chemical': [x/values['usable_Wh_kg']-1 for x in chemical], 'thermal': [x/headroom-1 for x in theta]}
    derivatives = {'chemical': times(derivative, 1/values['usable_Wh_kg']), 'thermal': times(theta_d, 1/headroom)}
    return margins, derivatives


def verify_case(row, raw, resistance, p):
    values = data(raw)
    fine = voltage_bounds(values, resistance, p)
    domain = row['voltage']
    outer = domain['outer_s'][:]
    if fine[0] > fine[1]:
        assert row['status'] == 'EMPTY_VOLTAGE' and outer[0] > outer[1]
        assert not row['supports'] and not row['inner_points'] and row['queries'] == 0
        return {'supports': 0, 'inner_points': 0, 'voltage_empty': 1}
    assert outer[0] <= fine[0] <= fine[1] <= outer[1]
    U, V = F(p['cards']['OCV_V']), F(p['cards']['V_min_V'])
    limit = V*(U-V)/resistance
    for n in domain['inner_s'] if domain['inner_s'][0] <= domain['inner_s'][1] else []:
        assert all(power <= limit for power, _, _ in demand(values, F(n, GRID)))
    stable = all(power < U*U/(4*resistance) for n in outer for power, _, _ in demand(values, F(n, GRID)))
    if not stable:
        assert row['status'] == 'UNRESOLVED_STABILITY_EDGE' and row['outer_s'] == outer
        assert not row['supports'] and not row['inner_points'] and row['queries'] == 0
        return {'supports': 0, 'inner_points': 0, 'voltage_empty': 0}
    assert 0 <= row['queries'] <= p['maximum_queries_per_case'] and re.fullmatch('[0-9a-f]{64}', row['query_tape_sha256'])
    base = outer[:]
    assert len(row['supports']) <= 2
    for proof in row['supports']:
        assert set(proof) == {'at_s', 'gate', 'slope', 'intercept'} and proof['gate'] in ['chemical', 'thermal']
        assert base[0] <= proof['at_s'] <= base[1]
        margins, derivatives = point(values, resistance, proof['at_s'], p)
        slope, intercept = F(proof['slope'], LINE), F(proof['intercept'], LINE)
        x = F(proof['at_s'], GRID)
        radius = max(abs(F(n, GRID)-x) for n in base)
        error = max(abs(slope-v) for v in derivatives[proof['gate']])
        assert intercept <= margins[proof['gate']][0]-slope*x-error*radius
        if slope > 0:
            outer[1] = min(outer[1], (-intercept/slope*GRID).__ceil__())
        elif slope < 0:
            outer[0] = max(outer[0], (-intercept/slope*GRID).__floor__())
        elif intercept > 0:
            outer = [1, 0]
    assert row['outer_s'] == outer
    if outer[0] > outer[1]:
        assert row['status'] == 'EMPTY_CONVEX' and not row['inner_points']
        return {'supports': len(row['supports']), 'inner_points': 0, 'voltage_empty': 0}
    inner = []
    for item in row['inner_points']:
        n = item['at_s']
        assert domain['inner_s'][0] <= n <= domain['inner_s'][1] and outer[0] <= n <= outer[1]
        margins, _ = point(values, resistance, n, p)
        for name, interval in margins.items():
            stored = [F(v, POINT) for v in item['margins'][name]]
            assert stored[0] <= interval[0] <= interval[1] <= stored[1] <= 0
        inner.append(n)
    if not inner:
        assert row['status'] == 'UNRESOLVED'
    else:
        assert inner == sorted(set(inner)) and len(inner) <= 2
        gaps = [F(inner[0]**2-outer[0]**2, GRID**2), F(outer[1]**2-inner[-1]**2, GRID**2)]
        assert all(v >= 0 for v in gaps) and list(map(F, row['boundary_gaps_kg'])) == gaps
        done = len(inner) == 2 and max(gaps) <= F(p['boundary_gap_kg'])
        assert row['status'] == ('INTERVAL_CERTIFIED' if done else 'INTERVAL_PARTIAL')
    return {'supports': len(row['supports']), 'inner_points': len(inner), 'voltage_empty': 0}


def verify(report, p, pin):
    raw_profiles, source_check = source()
    assert report['status'] == 'PASS' and report['version'] == record.VERSION and report['freeze_sha256'] == pin
    assert report['source_profiles_sha256'] == record.sha(record.HERE/'profiles.json')
    assert report['parent_continuous_study_sha256'] == record.sha(record.OWNER/'successors/continuous-pack-v1/results/study.json')
    assert report['cards'] == p['cards'] and report['limits'] == p['limits']
    assert (report['s_scale'], report['support_scale'], report['point_margin_scale']) == (GRID, LINE, POINT)
    assert report['new_measurements'] == report['new_independent_specimens'] == 0
    assert report['global_feasibility'] == 'insufficiently_modeled' and report['operating_authority'] == 'none'
    assert all(report[name] is False for name in ['physical_validation', 'served_power_trajectory', 'native_model_replaced'])
    assert set(report) == {'version', 'status', 'freeze_sha256', 'source_profiles_sha256', 'parent_continuous_study_sha256',
                           'cards', 'cases', 'counts', 'limits', 's_scale', 'support_scale', 'point_margin_scale', 'new_measurements',
                           'new_independent_specimens', 'physical_validation', 'global_feasibility', 'served_power_trajectory',
                           'native_model_replaced', 'operating_authority'}
    cases = report['cases']
    assert len(cases) == 5652
    checked = Counter()
    statuses = Counter()
    by_card = {r: Counter() for r in p['cards']['r_ohm_kg']}
    missions = {r: set() for r in p['cards']['r_ohm_kg']}
    queries = 0
    for index, raw in enumerate(raw_profiles):
        for j, resistance in enumerate(p['cards']['r_ohm_kg']):
            row = cases[index*3+j]
            assert (row['source_profile_index'], row['parent_index'], row['mission_id'], row['geometry_id'], row['r_ohm_kg']) == (
                index, raw['parent_index'], raw['mission_id'], raw['geometry_id'], resistance)
            fields = {'source_profile_index', 'parent_index', 'mission_id', 'geometry_id', 'r_ohm_kg', 'voltage', 'supports',
                      'inner_points', 'outer_s', 'queries', 'query_tape_sha256', 'status'}
            if row['inner_points']:
                fields.add('boundary_gaps_kg')
            assert set(row) == fields
            checked.update(verify_case(row, raw, F(resistance), p))
            statuses[row['status']] += 1
            by_card[resistance][row['status']] += 1
            queries += row['queries']
            if row['inner_points']:
                missions[resistance].add(row['mission_id'])
    expected = {'conditions_retained': 6912, 'source_intervals': 1884, 'old_noninterval_outcomes_retained': 5028,
                'coupled_cases': 5652, 'status_counts': dict(sorted(statuses.items())),
                'status_counts_by_resistance': {r: dict(sorted(c.items())) for r, c in by_card.items()},
                'missions_with_sufficient_mass': {r: sorted(v) for r, v in missions.items()},
                'selected_supports': checked['supports'], 'sufficient_inner_points': checked['inner_points'], 'discovery_queries': queries}
    assert report['counts'] == expected
    return {'status': 'PASS', 'counts': expected, 'source_check': source_check,
            'selected_supports_independently_checked': checked['supports'], 'sufficient_inner_points_checked': checked['inner_points'],
            'independent_finer_voltage_empty_cases': checked['voltage_empty'],
            'primary_optimizer_or_kernel_imported': False, 'written_convex_derivation_and_binary_coefficients_shared': True,
            'optimization_query_history_independently_reexecuted': False,
            'physical_validation': False, 'global_feasibility': 'insufficiently_modeled'}


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument('action', choices=['capture', 'replay'])
    cli.add_argument('--freeze-sha256', required=True)
    cli.add_argument('--study-sha256', required=True)
    cli.add_argument('--audit-sha256')
    args = cli.parse_args()
    p = record.checked(args.freeze_sha256)
    source_path = record.HERE/'results/study.json'
    assert record.sha(source_path) == args.study_sha256
    result = verify(record.load(source_path), p, args.freeze_sha256)
    result.update(study_sha256=args.study_sha256, freeze_sha256=args.freeze_sha256)
    target = record.HERE/'results/audit.json'
    if args.action == 'capture':
        record.write(target, result)
    else:
        assert record.sha(target) == args.audit_sha256 and record.load(target) == result
    print(json.dumps({'status': 'PASS', 'counts': result['counts'], 'audit_sha256': record.sha(target)}))


if __name__ == '__main__':
    main()
