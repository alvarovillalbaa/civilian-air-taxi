"""Postcapture description of pinned continuous-pack results; no new selection."""

import argparse
from collections import Counter, defaultdict
import csv
from fractions import Fraction as Q
import hashlib
import io
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'successors/continuous-pack-v1'
OUT = ROOT / 'docs/results/2026/11-18'
PINS = {'freeze.json': 'b3d67f7e292f4076e4b20def3b9539d84bd7717daeff0ce3b75f4bc24e8fc80b',
        'results/study.json': '8a5efb56e2f9d0f175126f4bf44c014bda303ee9e32308d6b92a4dba4ccd2a09',
        'results/audit.json': 'fe3d841e3de48e9b0f4d4aab000e1d1e7aac610a31725317c05bdc0b052b6e94'}


def analyze():
    for path, expected in PINS.items():
        assert hashlib.sha256((BASE / path).read_bytes()).hexdigest() == expected, path
    frozen = json.loads((BASE / 'freeze.json').read_text())
    for path, expected in frozen['files'].items():
        assert hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == expected, path
    study = json.loads((BASE / 'results/study.json').read_text())
    audit = json.loads((BASE / 'results/audit.json').read_text())
    assert audit['status'] == 'PASS' and audit['study_sha256'] == PINS['results/study.json']
    missions = {m['id']: m for m in json.loads((ROOT / 'missions/main.json').read_text())}
    geometry = {g['id']: g for g in study['geometries']}
    groups = defaultdict(Counter)
    upper_limits = Counter()
    widths, missed, examples, critical, upper_energy = [], [], [], [], []
    new_missions = set(study['summary']['new_continuous_pass_missions'])
    s = study['scale']
    def battery(n, dry): return float(Q(n, s) ** 2 - Q(dry))
    for row in study['rows']:
        m = missions[row['mission_id']]; g = geometry[row['geometry_id']]
        key = (g['base_design']['architecture'], m['distance_m'])
        group = groups[key]; group['conditions'] += 1
        group['energy_empty'] += row['energy']['status'] == 'EMPTY'
        group['all_screens_empty'] += row['status'] == 'EMPTY'
        old_pass = 'pass' in row['legacy_grid_status']
        group['old_grid_has_pass'] += old_pass
        critical.extend(row['critical']['usable_Wh_kg'])
        if row['energy']['status'] == 'INTERVAL':
            upper_energy.extend(battery(n, row['coefficients'][0]) for n in row['energy']['roots'][1])
        if row['status'] != 'INTERVAL': continue
        group['continuous_interval'] += 1
        dry = row['coefficients'][0]
        inside = [battery(n, dry) for n in row['inner_s']]
        outside = [battery(n, dry) for n in row['outer_s']]
        widths.append(inside[1] - inside[0])
        caps = study['cap_sets'][row['cap_set']]
        limits = [(cap[0], root) for cap, root in zip(caps['caps'], caps['roots'], strict=True)]
        limits.append(('energy', row['energy']['roots'][1]))
        minimum_high = min(root[1] for _, root in limits)
        names = sorted(name for name, root in limits if root[0] <= minimum_high)
        upper_limits[' + '.join(names)] += 1
        if not old_pass:
            missed.append(row); group['continuous_interval_missed_by_grid'] += 1
        if row['mission_id'] in new_missions:
            examples.append({'mission_id': row['mission_id'], 'geometry_id': row['geometry_id'],
                             'base_design': g['base_design'], 'inner_battery_kg': inside,
                             'outer_battery_kg': outside, 'native_passing_witness_battery_kg': row['witness_battery_kg'],
                             'upper_limit_labels': names, 'old_grid_status': row['legacy_grid_status']})
    descriptive = [{**dict(zip(('architecture', 'distance_m'), key)), **dict(value)} for key, value in sorted(groups.items())]
    columns = ['architecture', 'distance_m', 'conditions', 'energy_empty', 'all_screens_empty',
               'old_grid_has_pass', 'continuous_interval', 'continuous_interval_missed_by_grid']
    csv_output = io.StringIO(newline=''); writer = csv.DictWriter(csv_output, fieldnames=columns, lineterminator='\n')
    writer.writeheader()
    for row in descriptive: writer.writerow({k: row.get(k, 0) for k in columns})
    selected_examples = []
    for mission in sorted(new_missions)[:3]:
        selected_examples.append(min((e for e in examples if e['mission_id'] == mission),
                                     key=lambda e: (e['native_passing_witness_battery_kg'], e['geometry_id'])))
    summary = study['summary']
    result = {'version': study['version'], 'pins': PINS, 'status': 'PASS',
              'conditions': len(study['rows']), 'energy_only_counts': summary['energy_only_counts'],
              'all_modeled_screen_counts': summary['status_counts'],
              'continuous_intervals_missed_by_old_grid': len(missed),
              'legacy_pass_missions': len(summary['legacy_pass_missions']),
              'continuous_pass_missions': len(summary['continuous_pass_missions']),
              'new_continuous_pass_missions': len(new_missions),
              'missions_without_a_continuous_modeled_pass': len(missions) - len(summary['continuous_pass_missions']),
              'usable_specific_energy_critical_range_Wh_kg': [min(critical), max(critical)],
              'energy_only_upper_battery_endpoint_range_kg': [min(upper_energy), max(upper_energy)],
              'inner_feasible_battery_interval_width_range_kg': [min(widths), max(widths)],
              'upper_limit_counts_among_continuous_intervals': dict(sorted(upper_limits.items())),
              'by_architecture_route': descriptive, 'new_mission_examples': selected_examples,
              'Decimal80_comparisons': audit['Decimal80_comparisons'],
              'exact_rational_predicates': audit['exact_rational_predicates'],
              'maximum_native_relative_reconstruction_error': summary['maximum_native_relative_reconstruction_error'],
              'maximum_Decimal_relative_reconstruction_error': audit['maximum_Decimal_relative_reconstruction_error'],
              'native_grid_points_checked': audit['native_grid_points'],
              'native_interior_witnesses_checked': audit['native_continuous_witnesses'],
              'global_feasibility': 'insufficiently_modeled', 'physical_validation': False,
              'new_untouched_holdout': False, 'historical_results_changed': False,
              'interpretation': 'Continuous battery-coordinate model screens, not aircraft feasibility or a new global optimum.'}
    assert sum(row['conditions'] for row in descriptive) == 6912
    return result, csv_output.getvalue().encode()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--check', action='store_true'); args = parser.parse_args()
    data, table = analyze(); raw = (json.dumps(data, indent=2, sort_keys=True, allow_nan=False) + '\n').encode()
    for path, payload in [(OUT / 'continuous-pack-analysis.json', raw), (OUT / 'continuous-pack-by-route.csv', table)]:
        if args.check: assert path.read_bytes() == payload, str(path)
        else:
            with path.open('xb') as handle: handle.write(payload)
    print(json.dumps({k: data[k] for k in ('status', 'conditions', 'continuous_intervals_missed_by_old_grid',
                     'legacy_pass_missions', 'continuous_pass_missions', 'new_continuous_pass_missions')}, sort_keys=True))
