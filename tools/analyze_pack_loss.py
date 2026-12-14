"""Complete window tables and explicit inherited native-bound inclusion checks."""
import argparse
from collections import Counter
import csv
from fractions import Fraction as F
import hashlib
import io
from pathlib import Path
import sys

OWNER = Path(__file__).resolve().parents[1]
STAGE = OWNER/'successors/continuous-pack-loss-v1'
OUT = OWNER/'docs/results/2026/11-21'
sys.path.insert(0, str(STAGE))
import record
import audit


def pins():
    values = record.load(OUT/'pack-loss-pins.json')
    assert set(values) == {'freeze.json', 'results/study.json', 'results/audit.json'}
    assert values['freeze.json'] == '3fbc2f1605100c0f3b75e3d5ca99d0eeb16a8d17627ecb90d11e8641d5e37d28'
    for name, digest in values.items():
        assert record.sha(STAGE/name) == digest
    record.checked(values['freeze.json'])
    return values


def inherited_inclusion(row, raw):
    """Supplement the numerical audit with every inherited domain and wire field."""
    native_inner = [n*16 for n in raw['native_inner_s_2pow32']]
    native_outer = [n*16 for n in raw['native_outer_s_2pow32']]
    assert set(row['voltage']) == {'inner_s', 'outer_s'}
    for name in ['inner_s', 'outer_s']:
        pair = row['voltage'][name]
        assert len(pair) == 2 and all(type(n) is int for n in pair)
    vi, vo = row['voltage']['inner_s'], row['voltage']['outer_s']
    if vo[0] <= vo[1]:
        assert native_outer[0] <= vo[0] <= vo[1] <= native_outer[1]
        if vi[0] <= vi[1]:
            assert native_inner[0] <= vi[0] <= vi[1] <= native_inner[1]
        for item in row['inner_points']:
            assert native_inner[0] <= item['at_s'] <= native_inner[1]
            assert set(item) == {'at_s', 'margins'} and set(item['margins']) == {'chemical', 'thermal'}
            assert all(type(n) is int for bounds in item['margins'].values() for n in bounds)
    else:
        assert row['status'] == 'EMPTY_VOLTAGE' and row['outer_s'] == vo and not row['inner_points']
    assert len(row['outer_s']) == 2 and all(type(n) is int for n in row['outer_s'])
    assert type(row['queries']) is int and row['queries'] >= 0


def table(rows):
    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode()


def analyze():
    scientific = pins()
    d = record.load(STAGE/'results/study.json')
    a = record.load(STAGE/'results/audit.json')
    assert d['status'] == a['status'] == 'PASS' and a['study_sha256'] == scientific['results/study.json']
    source = record.load(STAGE/'profiles.json')['profiles']
    old = record.load(OWNER/'successors/pack-load-history-v1/results/study.json')
    windows = []
    old_index = old['columns'].index('joint_gate')
    contrasts = {r: Counter() for r in d['cards']['r_ohm_kg']}
    for i, row in enumerate(d['cases']):
        raw = source[row['source_profile_index']]
        assert row['parent_index'] == raw['parent_index'] and row['mission_id'] == raw['mission_id'] and row['geometry_id'] == raw['geometry_id']
        inherited_inclusion(row, raw)
        dry = audit.hexadecimal(raw['dry_kg'])

        def mass(n):
            return str(F(n*n, 2**72)-dry)

        nonempty = row['outer_s'][0] <= row['outer_s'][1]
        inner = row['inner_points']
        old_status = old['rows'][i][old_index]
        contrasts[row['r_ohm_kg']][old_status+'->'+row['status']] += 1
        windows.append({'case_index': i, 'parent_index': row['parent_index'], 'mission_id': row['mission_id'],
                        'geometry_id': row['geometry_id'], 'r_ohm_kg': row['r_ohm_kg'], 'status': row['status'],
                        'old_fixed_witness_joint_status': old_status,
                        'necessary_lower_battery_kg': mass(row['outer_s'][0]) if nonempty else None,
                        'necessary_upper_battery_kg': mass(row['outer_s'][1]) if nonempty else None,
                        'sufficient_lower_battery_kg': mass(inner[0]['at_s']) if inner else None,
                        'sufficient_upper_battery_kg': mass(inner[-1]['at_s']) if inner else None,
                        'lower_boundary_gap_kg': row.get('boundary_gaps_kg', [None, None])[0],
                        'upper_boundary_gap_kg': row.get('boundary_gaps_kg', [None, None])[1],
                        'selected_supports': len(row['supports']), 'discovery_queries': row['queries']})
    summaries = []
    for r in d['cards']['r_ohm_kg']:
        rows = [row for row in d['cases'] if row['r_ohm_kg'] == r]
        counts = Counter(row['status'] for row in rows)
        summaries.append({'r_ohm_kg': r, 'cases': len(rows), 'certified_intervals': counts['INTERVAL_CERTIFIED'],
                          'partial_intervals': counts['INTERVAL_PARTIAL'], 'empty_voltage': counts['EMPTY_VOLTAGE'],
                          'empty_convex': counts['EMPTY_CONVEX'], 'unresolved': counts['UNRESOLVED']+counts['UNRESOLVED_STABILITY_EDGE'],
                          'missions_with_sufficient_mass': len(d['counts']['missions_with_sufficient_mass'][r]),
                          'old_fixed_witness_joint_passes': sum(v for k, v in contrasts[r].items() if k.startswith('PASS->')),
                          'old_fixed_failures_with_new_mass_interval': sum(v for k, v in contrasts[r].items() if k.startswith('FAIL->INTERVAL_'))})
    payloads = {'pack-loss-windows.csv': table(windows), 'pack-loss-summary.csv': table(summaries)}
    lineage = {'version': record.VERSION, 'scientific_pins': scientific,
               'source_profiles': {'path': 'successors/continuous-pack-loss-v1/profiles.json', 'sha256': record.sha(STAGE/'profiles.json')},
               'continuous_parent': {'path': 'successors/continuous-pack-v1/results/study.json', 'sha256': record.sha(OWNER/'successors/continuous-pack-v1/results/study.json')},
               'fixed_load_parent': {'path': 'successors/pack-load-history-v1/results/study.json', 'sha256': record.sha(OWNER/'successors/pack-load-history-v1/results/study.json')},
               'old_native_profiles': {'path': 'successors/pack-load-history-v1/profiles.json', 'sha256': record.sha(OWNER/'successors/pack-load-history-v1/profiles.json')},
               'supplement_reader_sha256': record.sha(Path(__file__)), 'all_inherited_domain_inclusions_checked': len(d['cases']),
               'old_and_new_profiles_are_bitwise_identical': False, 'new_independent_specimens': 0}
    gaps = [F(x) for row in d['cases'] for x in row.get('boundary_gaps_kg', [])]
    result = {'status': 'PASS', 'scientific_pins': scientific, 'counts': d['counts'],
              'card_summary': summaries, 'paired_old_fixed_status_to_new_window': {r: dict(sorted(v.items())) for r, v in contrasts.items()},
              'maximum_boundary_gap_kg': str(max(gaps)) if gaps else None,
              'inherited_domain_inclusions_checked': len(d['cases']),
              'CSV': {n: {'sha256': hashlib.sha256(raw).hexdigest(), 'rows': len(windows) if 'windows' in n else len(summaries)} for n, raw in payloads.items()},
              'CSV_cells': sum(len(v) for v in windows+summaries), 'lineage_sha256': record.digest(lineage),
              'physical_validation': False, 'global_feasibility': 'insufficiently_modeled'}
    return result, payloads, lineage


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--check', action='store_true')
    args = cli.parse_args()
    result, payloads, lineage = analyze()
    for name, value in [('pack-loss-analysis.json', result), ('pack-loss-lineage.json', lineage)]:
        if args.check:
            assert (OUT/name).read_bytes() == record.encoded(value)
        else:
            record.write(OUT/name, value)
    for name, raw in payloads.items():
        if args.check:
            assert (OUT/name).read_bytes() == raw
        else:
            with (OUT/name).open('xb') as stream:
                stream.write(raw)
    print(record.encoded({'status': 'PASS', 'card_summary': result['card_summary'], 'CSV_cells': result['CSV_cells']}).decode(), end='')
