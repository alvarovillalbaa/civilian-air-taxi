"""Independent voltage sign brackets,thermal convolution and native profile audit."""
import argparse
from collections import Counter
from decimal import Decimal as D, localcontext
from fractions import Fraction as Q
from functools import lru_cache
import math
import sys
import time
import common


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def plus(a, b):
    return a[0]+b[0], a[1]+b[1]


def minus(a, b):
    return a[0]-b[1], a[1]-b[0]


def times(a, b):
    values = (a[0]*b[0], a[0]*b[1], a[1]*b[0], a[1]*b[1])
    return min(values), max(values)


def factor(a, x):
    return times(a, (x, x))


def rounded(values, bits):
    s = 2**bits
    return Q(values[0].numerator*s//values[0].denominator, s), Q(-((-values[1].numerator*s)//values[1].denominator), s)


def dec(q):
    return D(q.numerator)/D(q.denominator)


@lru_cache(maxsize=4096)
def exponential(x):
    need(0 <= x <= 6, 'independent exponential support')
    def polynomial(n):
        result = Q(0)
        for j in range(n, -1, -1):
            result = -x*result+Q(1, math.factorial(j))
        return result
    result = polynomial(81), polynomial(80)
    need(0 < result[0] <= result[1] <= 1, 'Lagrange exponential signs')
    return result


def circuit(p, r, U):
    discriminant = U*U-4*r*p
    if discriminant <= 0:
        return None
    with localcontext() as ctx:
        ctx.prec = 100
        proposal = (dec(U)+dec(discriminant).sqrt())/2
        if r == 0:
            lo = hi = U
        else:
            value = Q(proposal)*2**64; n = value.numerator//value.denominator
            lo = Q(n, 2**64); hi = lo if lo*(U-lo) == r*p else Q(n+1, 2**64)
            need(U/2 <= lo <= hi <= U and lo*(U-lo) >= r*p >= hi*(U-hi), 'exact high-voltage quadratic signs')
        current = p/hi, p/lo
        heat = times(current, (U-hi, U-lo))
        chemical = plus((p, p), heat)
        identity = minus(factor(current, U), chemical)
        need(identity[0] <= 0 <= identity[1], 'independent chemical/Joule identity')
        return {'voltage': (lo, hi), 'heat': heat, 'chemical': chemical,
                'decimal_heat': (dec(U)-proposal)*dec(p)/proposal}


def history(holds, order, c, g, ambient):
    theta = (Q(0), Q(0)); peak = theta; thermal_checks = 0
    with localcontext() as ctx:
        ctx.prec = 100
        numerical = D(0); numerical_peak = D(0)
        for i in order:
            h = holds[i]; dt = h['dt']; x = g*dt/c; E = exponential(x)
            eq = factor(h['heat'], 1/g); before = theta
            one_minus = 1-E[1], 1-E[0]
            after = plus(times(E, theta), times(one_minus, eq))
            integral = plus(factor(eq, dt), factor(times(minus(before, eq), one_minus), c/g))
            balance = minus(plus(factor(minus(after, before), c), factor(integral, g)), factor(h['heat'], dt))
            need(balance[0] <= 0 <= balance[1], 'thermal storage/rejection integral identity')
            thermal_checks += 1
            theta = rounded(after, 48)
            peak = max(peak[0], theta[0]), max(peak[1], theta[1])
            Epoint = (-dec(x)).exp(); eqpoint = h['decimal_heat']/dec(g)
            numerical = Epoint*numerical+(1-Epoint)*eqpoint; numerical_peak = max(numerical_peak, numerical)
        return {'final': plus(theta, (ambient, ambient)), 'peak': plus(peak, (ambient, ambient)),
                'decimal_final': Q(numerical+dec(ambient)), 'decimal_peak': Q(numerical_peak+dec(ambient)), 'thermal_checks': thermal_checks}


def source_profiles(profiles):
    sys.path.insert(0, str(common.OWNER/'src'))
    from civilian_air_taxi.model import evaluate
    parent = common.load(common.OWNER/'successors/continuous-pack-v1/results/study.json')
    catalog = common.load(common.OWNER/'architectures/catalog.json')
    missions = {m['id']: m for m in common.load(common.OWNER/'missions/main.json')}
    geometry = {g['id']: g['base_design'] for g in parent['geometries']}
    architectures = {a['id']: a for a in catalog['architectures']}; materials = {m['id']: m for m in catalog['materials']}
    entries = [(i, r) for i, r in enumerate(parent['rows']) if r['status'] == 'INTERVAL']
    need(len(parent['rows']) == 6912 and len(entries) == len(profiles['profiles']) == 1884, 'all fixed parent witnesses retained')
    need(profiles['source_parent_sha256'] == common.sha(common.OWNER/'successors/continuous-pack-v1/results/study.json'), 'parent artifact binding')
    for item, (index, row) in zip(profiles['profiles'], entries, strict=True):
        design = dict(geometry[row['geometry_id']]); design['battery_kg'] = row['witness_battery_kg']
        native = evaluate(missions[row['mission_id']], architectures[design['architecture']], design, materials[design['material']])
        need(native['screen_status'] == 'pass' and native['global_feasibility'] == 'insufficiently_modeled', 'native fixed witness')
        expected = {'parent_index': index, 'source_row_sha256': common.digest(row), 'mission_id': row['mission_id'],
                    'geometry_id': row['geometry_id'], 'mass_kg': design['battery_kg'], 'available_Wh': native['usable_Wh'],
                    'ambient_K': native['ambient_K'], 'segments': [[s['name'], s['power_W'], s['duration_s'], s['reserve']] for s in native['segments']]}
        need(item == expected, 'source demand/mass/context changed')
    need(profiles['source_counts'] == {'all_conditions': 6912, 'fixed_witnesses': 1884, 'noninterval_not_promoted': 5028}, 'source counts')
    need(profiles['selection_uses_all_parent_intervals'] and not profiles['new_design_or_mass_selection'] and not profiles['validated_flight_chronology'] and profiles['new_measurements'] == 0, 'source claim boundaries')


def upper(values, limit):
    return 'PASS' if values[1] <= limit else 'FAIL' if values[0] > limit else 'UNRESOLVED'


def lower(values, limit):
    return 'PASS' if values[0] >= limit else 'FAIL' if values[1] < limit else 'UNRESOLVED'


def contain(row, start, bits, reference, width, numerical=None):
    numbers = row[start:start+2]
    need(len(numbers) == 2 and all(type(n) is int for n in numbers), 'integer bound pair')
    values = Q(numbers[0], 2**bits), Q(numbers[1], 2**bits)
    need(0 <= values[1]-values[0] <= width, 'stored summary width')
    need(values[0] <= reference[0] <= reference[1] <= values[1], 'independent interval outside stored bounds')
    if numerical is not None:
        need(values[0] <= numerical <= values[1], 'Decimal100 control outside stored bounds')
    return values


def check_case(row, profile, r, inputs, protocol):
    need(len(row) == 18, 'row column count')
    mass, ambient, budget = map(Q, (profile['mass_kg'], profile['ambient_K'], profile['available_Wh']))
    U, c, g = map(Q, (inputs['open_circuit_V'], inputs['heat_capacity_J_kgK'], inputs['ambient_conductance_W_kgK']))
    need(mass > 0 and ambient > 0 and budget > 0 and c > 0 and g > 0 and r >= 0, 'order/circuit hypotheses')
    holds = []
    for index, (_, power, seconds, _) in enumerate(profile['segments']):
        dt, p = Q(seconds), Q(power)/mass
        need(dt >= 0 and p >= 0, 'nonnegative forcing hypothesis')
        if dt == 0:
            continue
        h = circuit(p, r, U)
        if h is None:
            need(row == ['NO_STABLE_BRANCH', 'UNAVAILABLE', 'UNAVAILABLE', 'UNAVAILABLE', 'FAIL', index]+[None]*12,
                 'no-branch row unavailable semantics')
            return {'active_holds': 0, 'thermal_checks': 0, 'summary_pairs': 0, 'no_branch': 1}
        holds.append(dict(h, dt=dt, p=p))
    need(holds and row[0] == 'PASS' and row[5] is None, 'stable branch row identity')
    voltage = min(h['voltage'][0] for h in holds), min(h['voltage'][1] for h in holds)
    chemical = (Q(0), Q(0)); terminal = Q(0); losses = (Q(0), Q(0))
    for h in holds:
        amount = mass*h['dt']/3600
        chemical = plus(chemical, factor(h['chemical'], amount)); losses = plus(losses, factor(h['heat'], amount))
        terminal += h['p']*amount
    residual = minus(minus(chemical, (terminal, terminal)), losses)
    need(residual[0] <= 0 <= residual[1], 'full requested chemical/terminal/Joule equality')
    listed = list(range(len(holds))); ascending = sorted(listed, key=lambda i: holds[i]['p'])
    a = history(holds, listed, c, g, ambient); b = history(holds, list(reversed(ascending)), c, g, ambient); d = history(holds, ascending, c, g, ambient)
    v = contain(row, 6, protocol['voltage_bits'], voltage, Q(protocol['voltage_width_V_exact']))
    e = contain(row, 8, protocol['energy_Wh_bits'], chemical, Q(protocol['chemical_energy_width_Wh_exact']))
    for start, field, numerical in ((10, a['peak'], a['decimal_peak']), (12, a['final'], a['decimal_final']),
                                    (14, b['final'], b['decimal_final']), (16, d['final'], d['decimal_final'])):
        contain(row, start, protocol['temperature_bits'], field, Q(protocol['temperature_width_K_exact']), numerical)
    # In this nonnegative/ambient-start model,the ascending history heats monotonically.
    need(d['final'][1] >= d['peak'][0] and d['peak'][1] >= d['final'][0], 'ascending peak/final consistency')
    T = Q(row[16], 2**protocol['temperature_bits']), Q(row[17], 2**protocol['temperature_bits'])
    gates = [lower(v, Q(inputs['minimum_terminal_V'])), upper(e, budget), upper(T, Q(inputs['temperature_cap_K']))]
    joint = 'FAIL' if 'FAIL' in gates else 'PASS' if gates == ['PASS']*3 else 'UNRESOLVED'
    need(row[1:5] == gates+[joint], 'gate verdict changed')
    return {'active_holds': len(holds), 'thermal_checks': a['thermal_checks']+b['thermal_checks']+d['thermal_checks'],
            'summary_pairs': 6, 'no_branch': 0}


def verify(report, protocol, inputs, profiles, freeze, study_sha):
    began = time.monotonic(); source_profiles(profiles)
    fixed = {'version': common.VERSION, 'status': 'PASS', 'freeze_sha256': freeze,
             'profiles_sha256': common.sha(common.HERE/'profiles.json'), 'source_binding_sha256': common.sha(common.HERE/'source-binding.json'),
             'source_counts': profiles['source_counts'], 'columns': protocol['output_columns'], 'errors': [],
             'case_count': 5652, 'new_measurements': 0, 'new_untouched_holdout': False, 'physical_calibration': False,
             'physical_validation': False, 'global_feasibility': 'insufficiently_modeled', 'flight_chronology_validated': False,
             'served_power_trajectory': False, 'new_mass_or_design_selection': False,
             'order_peak_certificate_conditional_on_written_hypotheses': True, 'operating_authority': 'none'}
    need(set(report) == set(fixed)|{'rows', 'card_summary'}, 'report fields')
    for key, value in fixed.items():
        need(type(report[key]) is type(value) and report[key] == value, 'report metadata: '+key)
    cards = list(map(Q, inputs['resistance_times_mass_ohm_kg']))
    need(len(cards) == protocol['resistance_cards'] == 3 and len(report['rows']) == protocol['scheduled_cases'] == 5652, 'complete matrix')
    counters = {'fixed_source_witnesses_rebuilt': len(profiles['profiles']), 'cases_checked': 0, 'quadratic_and_Joule_hold_checks': 0,
                'thermal_storage_rejection_hold_checks': 0, 'summary_interval_pairs': 0, 'no_stable_branch_cases': 0}
    for i, profile in enumerate(profiles['profiles']):
        for j, r in enumerate(cards):
            checks = check_case(report['rows'][len(cards)*i+j], profile, r, inputs, protocol)
            counters['cases_checked'] += 1; counters['quadratic_and_Joule_hold_checks'] += checks['active_holds']
            counters['thermal_storage_rejection_hold_checks'] += checks['thermal_checks']
            counters['summary_interval_pairs'] += checks['summary_pairs']; counters['no_stable_branch_cases'] += checks['no_branch']
        need(time.monotonic()-began <= protocol['phase_wall_seconds'], '180s independent phase cap')
    summary = []
    for j, r in enumerate(inputs['resistance_times_mass_ohm_kg']):
        rows = report['rows'][j::len(cards)]
        summary.append({'r_ohm_kg': r, 'power_branch': dict(Counter(a[0] for a in rows)), 'voltage': dict(Counter(a[1] for a in rows)),
                        'chemical_budget': dict(Counter(a[2] for a in rows)), 'all_order_temperature': dict(Counter(a[3] for a in rows)),
                        'joint': dict(Counter(a[4] for a in rows))})
    need(report['card_summary'] == summary, 'card counts changed')
    return {'version': common.VERSION, 'status': 'PASS', 'freeze_sha256': freeze, 'study_sha256': study_sha,
            'counts': counters, 'card_summary': summary, 'primary_circuit_or_thermal_modules_imported': False,
            'native_source_evaluator_shared_only_for_input_reconstruction': True, 'shared_written_equations_and_order_proof': True,
            'formal_proof_assistant': False, 'physical_validation': False, 'global_feasibility': 'insufficiently_modeled',
            'served_power_trajectory': False, 'operating_authority': 'none'}


def main():
    parser = argparse.ArgumentParser(); parser.add_argument('mode', choices=('capture', 'replay'))
    parser.add_argument('--freeze-sha256', required=True); parser.add_argument('--study-sha256', required=True); parser.add_argument('--audit-sha256')
    args = parser.parse_args(); protocol = common.checked(args.freeze_sha256); path = common.HERE/'results/audit.json'
    study = common.HERE/'results/study.json'; need(common.sha(study) == args.study_sha256, 'external study binding')
    need(args.mode != 'capture' or not path.exists(), 'preserve first audit')
    if args.mode == 'replay':
        need(common.sha(path) == args.audit_sha256, 'external audit binding')
    result = verify(common.load(study), protocol, common.load(common.HERE/'inputs.json'), common.load(common.HERE/'profiles.json'), args.freeze_sha256, args.study_sha256)
    if args.mode == 'capture':
        common.write(path, result)
    else:
        need(common.encoded(result) == path.read_bytes(), 'exact independent replay mismatch')
    print({'mode': args.mode, 'status': result['status'], 'counts': result['counts'], 'sha256': common.sha(path)})


if __name__ == '__main__':
    main()
