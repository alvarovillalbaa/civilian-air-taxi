"""First fixed-witness matrix and exact read-only replays."""
import argparse
from collections import Counter
from fractions import Fraction as Q
import time
import common
import kernel


def summary(rows, inputs):
    cards = inputs['resistance_times_mass_ohm_kg']; result = []
    for j, r in enumerate(cards):
        selected = rows[j::len(cards)]
        result.append({'r_ohm_kg': r, 'power_branch': dict(Counter(row[0] for row in selected)),
                       'voltage': dict(Counter(row[1] for row in selected)), 'chemical_budget': dict(Counter(row[2] for row in selected)),
                       'all_order_temperature': dict(Counter(row[3] for row in selected)), 'joint': dict(Counter(row[4] for row in selected))})
    return result


def run(protocol, inputs, profiles, freeze):
    began = time.monotonic(); rows = []; errors = []
    for i, profile in enumerate(profiles['profiles']):
        for r in map(Q, inputs['resistance_times_mass_ohm_kg']):
            try:
                row = kernel.case(profile, r, inputs, protocol)
            except ValueError as exc:
                row = ['ERROR', 'UNAVAILABLE', 'UNAVAILABLE', 'UNAVAILABLE', 'ERROR', None]+[None]*12
                errors.append({'profile_index': i, 'r_ohm_kg': str(r), 'error': str(exc)})
            rows.append(row)
        if time.monotonic()-began > protocol['phase_wall_seconds']:
            raise ValueError('180s primary phase cap')
    return {'version': common.VERSION, 'status': 'PASS' if not errors else 'FAIL', 'freeze_sha256': freeze,
            'profiles_sha256': common.sha(common.HERE/'profiles.json'), 'source_binding_sha256': common.sha(common.HERE/'source-binding.json'),
            'source_counts': profiles['source_counts'], 'columns': protocol['output_columns'], 'rows': rows, 'errors': errors,
            'case_count': len(rows), 'card_summary': summary(rows, inputs), 'new_measurements': 0, 'new_untouched_holdout': False,
            'physical_calibration': False, 'physical_validation': False, 'global_feasibility': 'insufficiently_modeled',
            'flight_chronology_validated': False, 'served_power_trajectory': False, 'new_mass_or_design_selection': False,
            'order_peak_certificate_conditional_on_written_hypotheses': True, 'operating_authority': 'none'}


def main():
    parser = argparse.ArgumentParser(); parser.add_argument('mode', choices=('capture', 'replay'))
    parser.add_argument('--freeze-sha256', required=True); parser.add_argument('--study-sha256'); args = parser.parse_args()
    protocol = common.checked(args.freeze_sha256); path = common.HERE/'results/study.json'
    if args.mode == 'capture' and path.exists():
        raise ValueError('preserve first capture')
    if args.mode == 'replay' and common.sha(path) != args.study_sha256:
        raise ValueError('external study mismatch')
    result = run(protocol, common.load(common.HERE/'inputs.json'), common.load(common.HERE/'profiles.json'), args.freeze_sha256)
    if args.mode == 'capture':
        common.write(path, result)
    elif common.encoded(result) != path.read_bytes():
        raise ValueError('exact replay mismatch')
    print({'mode': args.mode, 'status': result['status'], 'case_count': result['case_count'], 'sha256': common.sha(path)})
    if result['status'] != 'PASS':
        raise SystemExit(1)


if __name__ == '__main__':
    main()
