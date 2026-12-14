"""Postcapture fixed-witness tables;no new sizing or circuit/thermal solves."""
import argparse
from collections import Counter
import csv
from fractions import Fraction as Q
import hashlib
import io
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent; OWNER = OUT.parents[3]; STAGE = OWNER/'successors/pack-load-history-v1'
sys.path.insert(0, str(STAGE)); import common
FREEZE = '88a7b9f07c785761d053294304c675aec08bca0e339a1112ce9458d4079c871c'
STUDY = '9bac1bc367df2c8c9ad67b1f32f67bf0d89979d5a2ab63ed23740567ac63fffe'
AUDIT = '9be26c5c5f49aa98cd81f96a549764f71ac38e4418456118e8041496c3ffbc21'


def csv_bytes(rows):
    stream = io.StringIO(newline=''); writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
    writer.writeheader(); writer.writerows(rows)
    return stream.getvalue().encode()


def analyze():
    p = common.checked(FREEZE)
    assert common.sha(STAGE/'results/study.json') == STUDY and common.sha(STAGE/'results/audit.json') == AUDIT
    study = common.load(STAGE/'results/study.json'); audit = common.load(STAGE/'results/audit.json')
    inputs = common.load(STAGE/'inputs.json'); profiles = common.load(STAGE/'profiles.json')['profiles']
    assert study['status'] == audit['status'] == 'PASS' and audit['study_sha256'] == STUDY
    cards = inputs['resistance_times_mass_ohm_kg']; rows = []; summary = []; examples = []
    bits = [('minimum_terminal_V', 6, p['voltage_bits']), ('chemical_Wh', 8, p['energy_Wh_bits']),
            ('listed_peak_K', 10, p['temperature_bits']), ('listed_final_K', 12, p['temperature_bits']),
            ('minimum_final_K', 14, p['temperature_bits']), ('maximum_final_and_peak_K', 16, p['temperature_bits'])]
    for i, profile in enumerate(profiles):
        for j, r in enumerate(cards):
            raw = study['rows'][len(cards)*i+j]
            item = {'parent_condition_index': profile['parent_index'], 'mission_id': profile['mission_id'],
                    'geometry_id': profile['geometry_id'], 'battery_kg_source_value': profile['mass_kg'], 'r_ohm_kg': r,
                    'power_branch': raw[0], 'voltage_gate': raw[1], 'chemical_gate': raw[2],
                    'all_order_temperature_gate': raw[3], 'joint_gate': raw[4],
                    'first_no_branch_hold': '' if raw[5] is None else raw[5]}
            for label, start, n in bits:
                for k, side in enumerate(('lower_exact', 'upper_exact')):
                    item[label+'_'+side] = '' if raw[start+k] is None else str(Q(raw[start+k], 2**n))
            rows.append(item)
            if raw[0] == 'PASS' and Q(raw[11], 2**p['temperature_bits']) <= Q(inputs['temperature_cap_K']) and raw[3] == 'FAIL':
                examples.append({'profile_index': i, 'resistance_card': r, 'profile': profile, 'result': raw})
    for j, r in enumerate(cards):
        selected = study['rows'][j::len(cards)]; stable = [a for a in selected if a[0] == 'PASS']
        joint_missions = sorted({profiles[i]['mission_id'] for i, raw in enumerate(selected) if raw[4] == 'PASS'})
        summary.append({'r_ohm_kg': r, 'fixed_witnesses': len(selected), 'no_stable_branch': sum(a[0] == 'NO_STABLE_BRANCH' for a in selected),
                        'voltage_pass': sum(a[1] == 'PASS' for a in selected), 'chemical_pass': sum(a[2] == 'PASS' for a in selected),
                        'all_order_temperature_pass': sum(a[3] == 'PASS' for a in selected), 'joint_pass': sum(a[4] == 'PASS' for a in selected),
                        'listed_peak_pass_but_worst_peak_fail': sum(Q(a[11], 2**p['temperature_bits']) <= Q(inputs['temperature_cap_K']) and a[3] == 'FAIL' for a in stable),
                        'listed_final_pass_but_listed_peak_fail': sum(Q(a[13], 2**p['temperature_bits']) <= Q(inputs['temperature_cap_K']) < Q(a[10], 2**p['temperature_bits']) for a in stable),
                        'joint_pass_mission_count': len(joint_missions), 'joint_pass_missions': '|'.join(joint_missions)})
    payloads = {'pack-load-cases.csv': csv_bytes(rows), 'pack-load-summary.csv': csv_bytes(summary)}
    analysis = {'version': common.VERSION, 'status': 'PASS', 'pins': {'freeze': FREEZE, 'study': STUDY, 'audit': AUDIT},
                'profiles': len(profiles), 'cases': len(rows), 'card_summary': study['card_summary'], 'display': summary,
                'listed_peak_pass_but_worst_peak_fail': len(examples),
                'first_order_sensitive_example_selected_after_capture': examples[0] if examples else None,
                'CSV': {name: {'sha256': hashlib.sha256(raw).hexdigest(), 'bytes': len(raw), 'rows': len(rows) if name.endswith('cases.csv') else len(summary)} for name, raw in payloads.items()},
                'all_fixed_masses_and_parent_outcomes_preserved': True, 'chemical_budget_is_a_declared_counterfactual_boundary': True,
                'constant_coefficients_nonnegative_heat_and_ambient_start_required_for_order_peak': True,
                'flight_chronology_validated': False, 'served_power_trajectory': False, 'new_mass_or_design_optimization': False,
                'new_measurements': 0, 'physical_validation': False, 'global_feasibility': 'insufficiently_modeled', 'operating_authority': 'none'}
    return analysis, rows, summary, payloads


def main():
    parser = argparse.ArgumentParser(); parser.add_argument('--check', action='store_true'); args = parser.parse_args()
    analysis, rows, summary, payloads = analyze(); payloads['pack-load-analysis.json'] = common.encoded(analysis)
    for name, raw in payloads.items():
        if args.check:
            assert (OUT/name).read_bytes() == raw, name
        else:
            with (OUT/name).open('xb') as stream:
                stream.write(raw)
    print({'status': 'PASS', 'cases': len(rows), 'summary_rows': len(summary),
           'CSV_cells': sum(map(len, rows))+sum(map(len, summary)), 'summary': summary})


if __name__ == '__main__':
    main()
