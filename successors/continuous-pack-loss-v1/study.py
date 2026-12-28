"""Exclusive complete coupled continuum census and deterministic replay."""
import argparse
from collections import Counter
from fractions import Fraction as Q
import json
import time
import kernel
import record


def summary(cases):
    by_card = {}
    missions = {}
    for row in cases:
        r = row['r_ohm_kg']
        by_card.setdefault(r, Counter())[row['status']] += 1
        if row['inner_points']:
            missions.setdefault(r, set()).add(row['mission_id'])
    return {'conditions_retained': 6912, 'source_intervals': 1884, 'old_noninterval_outcomes_retained': 5028,
            'coupled_cases': len(cases), 'status_counts': dict(sorted(Counter(row['status'] for row in cases).items())),
            'status_counts_by_resistance': {r: dict(sorted(c.items())) for r, c in by_card.items()},
            'missions_with_sufficient_mass': {r: sorted(missions.get(r, set())) for r in by_card},
            'selected_supports': sum(len(row['supports']) for row in cases),
            'sufficient_inner_points': sum(len(row['inner_points']) for row in cases),
            'discovery_queries': sum(row['queries'] for row in cases)}


def run(p, pin):
    began = time.monotonic()
    source = record.load(record.HERE/'profiles.json')
    cases = []
    for index, raw in enumerate(source['profiles']):
        data = kernel.profile(raw)
        for resistance in p['cards']['r_ohm_kg']:
            result = kernel.solve(data, Q(resistance), p)
            cases.append({'source_profile_index': index, 'parent_index': raw['parent_index'],
                          'mission_id': raw['mission_id'], 'geometry_id': raw['geometry_id'],
                          'r_ohm_kg': resistance, **result})
        if time.monotonic()-began > p['phase_wall_seconds']:
            raise TimeoutError('registered complete continuum phase budget')
    assert len(cases) == 5652
    return {'version': record.VERSION, 'status': 'PASS', 'freeze_sha256': pin,
            'source_profiles_sha256': record.sha(record.HERE/'profiles.json'),
            'parent_continuous_study_sha256': record.sha(record.OWNER/'successors/continuous-pack-v1/results/study.json'),
            'cards': p['cards'], 'cases': cases, 'counts': summary(cases), 'limits': p['limits'],
            's_scale': kernel.GRID, 'support_scale': kernel.SUPPORT, 'point_margin_scale': kernel.MARGIN,
            'new_measurements': 0, 'new_independent_specimens': 0, 'physical_validation': False,
            'global_feasibility': 'insufficiently_modeled', 'served_power_trajectory': False,
            'native_model_replaced': False, 'operating_authority': 'none'}


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument('action', choices=['capture', 'replay'])
    cli.add_argument('--freeze-sha256', required=True)
    cli.add_argument('--study-sha256')
    args = cli.parse_args()
    p = record.checked(args.freeze_sha256)
    result = run(p, args.freeze_sha256)
    target = record.HERE/'results/study.json'
    if args.action == 'capture':
        record.write(target, result)
    else:
        assert record.sha(target) == args.study_sha256 and record.load(target) == result
    print(json.dumps({'status': 'PASS', 'counts': result['counts'], 'study_sha256': record.sha(target)}))


if __name__ == '__main__':
    main()
