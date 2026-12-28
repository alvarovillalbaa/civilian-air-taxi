"""Targeted certificate/claim forgeries and local FND interchange."""
import argparse
from collections import Counter
import copy
from datetime import datetime, timezone
from fractions import Fraction as F
from pathlib import Path
import sys

OWNER = Path(__file__).resolve().parents[1]
STAGE = OWNER/'successors/continuous-pack-loss-v1'
OUT = OWNER/'docs/results/2026/11-21'
sys.path.insert(0, str(STAGE))
sys.path.insert(0, str(OWNER.parent/'research-contracts/src'))
import audit
import record
from analyze_pack_loss import pins, analyze, inherited_inclusion

UNITS = {'mass': 'kg', 's': 'sqrt(kg)', 'terminal_power': 'W', 'specific_chemical_energy': 'Wh/kg',
         'temperature': 'K', 'resistance_times_mass': 'ohm*kg', 'normalized_margin': '1'}


def refused(label, call):
    try:
        call()
    except (AssertionError, ValueError, KeyError, IndexError, TypeError, StopIteration) as exc:
        return {'case': label, 'rejected': True, 'structured_errors': [{'code': 'coupled_pack_certificate_refused', 'message': str(exc)}]}
    raise AssertionError('forgery admitted: '+label)


def changed_candidate(fake, baseline, profiles, p):
    """Audit only changed rows after the entire positive matrix has been audited."""
    assert set(fake) == set(baseline)
    for key in set(baseline)-{'cases', 'counts'}:
        assert fake[key] == baseline[key]
    assert len(fake['cases']) == len(baseline['cases']) == 5652
    for i, row in enumerate(fake['cases']):
        if row == baseline['cases'][i]:
            continue
        raw = profiles[i//3]
        assert (row['source_profile_index'], row['parent_index'], row['mission_id'], row['geometry_id'], row['r_ohm_kg']) == (
            i//3, raw['parent_index'], raw['mission_id'], raw['geometry_id'], p['cards']['r_ohm_kg'][i%3])
        assert set(row) == set(baseline['cases'][i])
        inherited_inclusion(row, raw)
        audit.verify_case(row, raw, F(row['r_ohm_kg']), p)
    rows = fake['cases']
    expected = {'conditions_retained': 6912, 'source_intervals': 1884, 'old_noninterval_outcomes_retained': 5028,
                'coupled_cases': 5652, 'status_counts': dict(sorted(Counter(row['status'] for row in rows).items())),
                'status_counts_by_resistance': {r: dict(sorted(Counter(row['status'] for row in rows if row['r_ohm_kg'] == r).items())) for r in p['cards']['r_ohm_kg']},
                'missions_with_sufficient_mass': {r: sorted({row['mission_id'] for row in rows if row['r_ohm_kg'] == r and row['inner_points']}) for r in p['cards']['r_ohm_kg']},
                'selected_supports': sum(len(row['supports']) for row in rows),
                'sufficient_inner_points': sum(len(row['inner_points']) for row in rows),
                'discovery_queries': sum(row['queries'] for row in rows)}
    assert fake['counts'] == expected


def negative(check=False):
    scientific = pins()
    p = record.checked(scientific['freeze.json'])
    d = record.load(STAGE/'results/study.json')
    full = audit.verify(d, p, scientific['freeze.json'])
    assert full['counts'] == d['counts']
    analyze()
    profiles = record.load(STAGE/'profiles.json')['profiles']
    positive = next(i for i, row in enumerate(d['cases']) if row['inner_points'])
    support = next(i for i, row in enumerate(d['cases']) if row['supports'])
    mutations = [
        ('status-promotion', lambda x: x.update(status='QUALIFIED')),
        ('wrong-version', lambda x: x.update(version='main')),
        ('wrong-freeze', lambda x: x.update(freeze_sha256='0'*64)),
        ('physical-validation-promotion', lambda x: x.update(physical_validation=True)),
        ('global-aircraft-feasibility', lambda x: x.update(global_feasibility='pass')),
        ('served-trajectory-promotion', lambda x: x.update(served_power_trajectory=True)),
        ('new-measurement-promotion', lambda x: x.update(new_measurements=1)),
        ('native-replacement-promotion', lambda x: x.update(native_model_replaced=True)),
        ('wrong-source-digest', lambda x: x.update(source_profiles_sha256='0'*64)),
        ('changed-temperature-card', lambda x: x['cards'].update(T_max_K='500')),
        ('missing-case', lambda x: x['cases'].pop()),
        ('wrong-case-identity', lambda x: x['cases'][positive].update(parent_index=0)),
        ('forged-summary', lambda x: x['counts'].update(coupled_cases=1)),
        ('inherited-inner-domain-escape', lambda x: x['cases'][positive]['voltage']['inner_s'].__setitem__(0, profiles[positive//3]['native_inner_s_2pow32'][0]*16-1)),
        ('wrong-necessary-window', lambda x: x['cases'][positive]['outer_s'].__setitem__(0, x['cases'][positive]['outer_s'][0]+1)),
        ('false-zero-chemical-margin', lambda x: x['cases'][positive]['inner_points'][0]['margins'].__setitem__('chemical', [0, 0])),
        ('false-zero-thermal-margin', lambda x: x['cases'][positive]['inner_points'][0]['margins'].__setitem__('thermal', [0, 0])),
        ('missing-active-support', lambda x: x['cases'][support]['supports'].pop()),
        ('optimistic-support-intercept', lambda x: x['cases'][support]['supports'][0].update(intercept=x['cases'][support]['supports'][0]['intercept']+10**20)),
        ('forged-support-gate', lambda x: x['cases'][support]['supports'][0].update(gate='physical-temperature')),
        ('forged-boundary-gap', lambda x: x['cases'][positive]['boundary_gaps_kg'].__setitem__(0, '0')),
        ('query-cap-escape', lambda x: x['cases'][positive].update(queries=129)),
    ]
    checks = []
    for label, mutate in mutations:
        fake = copy.deepcopy(d)
        mutate(fake)
        checks.append(refused(label, lambda: changed_candidate(fake, d, profiles, p)))
    result = {'status': 'PASS', 'complete_positive_matrix_audited': True, 'targeted_forgery_refusals': len(checks),
              'checks': checks, 'checker_sha256': record.sha(Path(__file__)), 'scientific_pins': scientific,
              'unchanged_rows_reuse_the_complete_positive_audit': True, 'changed_rows_numerically_rechecked': True,
              'inherited_native_domain_supplement': True, 'physical_validation': False}
    target = OUT/'pack-loss-negative.json'
    if check:
        assert target.read_bytes() == record.encoded(result)
    else:
        record.write(target, result)
    print(record.encoded({'status': 'PASS', 'targeted_forgery_refusals': len(checks)}).decode(), end='')


def graph(lineage):
    assert lineage == analyze()[2]
    for key in ['source_profiles', 'continuous_parent', 'fixed_load_parent', 'old_native_profiles']:
        value = lineage[key]
        rel = Path(value['path'])
        assert not rel.is_absolute() and '..' not in rel.parts and not (OWNER/rel).is_symlink()
        assert (OWNER/rel).resolve().is_relative_to(OWNER) and record.sha(OWNER/rel) == value['sha256']
    return {'source_payloads_reopened': 4, 'all_inherited_native_domain_inclusions': 5652}


def contracts(check=False):
    from research_contracts import validate, verify_payloads
    scientific = pins()
    target = OUT/'pack-loss-fnd.json'
    created = record.load(target)['created_at'] if check else datetime.now(timezone.utc).isoformat()
    lineage = record.load(OUT/'pack-loss-lineage.json')
    source_graph = graph(lineage)
    prefix = 'successors/continuous-pack-loss-v1/'
    payloads = [('freeze', prefix+'freeze.json'), ('study', prefix+'results/study.json'), ('audit', prefix+'results/audit.json'),
                ('profiles', prefix+'profiles.json'), ('windows', 'docs/results/2026/11-21/pack-loss-windows.csv'),
                ('analysis', 'docs/results/2026/11-21/pack-loss-analysis.json'), ('lineage', 'docs/results/2026/11-21/pack-loss-lineage.json')]

    def errors(obj):
        found = validate(obj, 'artifact', root=OWNER)+verify_payloads(obj, root=OWNER)
        if obj['units'] != UNITS:
            found.append({'code': 'coupled_pack_units_refused', 'path': 'units'})
        return found

    artifacts, checks = [], []
    for label, payload in payloads:
        obj = {'schema_version': '0.1.0', 'artifact_id': 'AE-02:continuous-pack-loss:1.0.0:'+label,
               'project_id': 'AE-02', 'artifact_type': 'ConditionalContinuousPackWindow',
               'producer_version': 'sha256:'+scientific['freeze.json'], 'payload_schema': 'ae02/continuous-pack-loss/'+label+'/1.0.0',
               'payload_path': payload, 'payload_sha256': record.sha(OWNER/payload), 'units': UNITS, 'evidence_class': 'derived',
               'provenance': {'created_at': created, 'producer_revision': 'sha256:'+scientific['freeze.json'],
                              'source_refs': ['urn:sha256:'+lineage['source_profiles']['sha256'], 'urn:sha256:'+lineage['continuous_parent']['sha256']], 'parent_artifact_ids': []},
               'limitations': ['Exact binary-coefficient extension of exposed hypothetical inputs,not physical pack or aircraft validation.',
                               'Source numerical usableWh maps counterfactually to ideal chemical energy;OCV,R,c,g and cutoffs are authored. No installed cooler or terminal rating identified.',
                               'Every-load-order temperature envelope is mathematical,not a flight chronology or served-power trajectory. Unknown transition,fatigue,faults and load paths remain.',
                               'Sufficient and necessary mass intervals are conditional certificates,not global aircraft/design objective optima or calibrated mass uncertainty.',
                               'FND proves bytes/structure,not scientific truth or admission by another repository. Primary search and independent selected-certificate auditing share the written derivation and declared coefficients.',
                               'No empirical holdout,new specimens,measurement,installation,publication,hardware authority or laptop-data merge.']}
        assert not errors(obj), errors(obj)
        path = OUT/('pack-loss-'+label+'.artifact.json')
        if check:
            assert path.read_bytes() == record.encoded(obj)
        else:
            record.write(path, obj)
        artifacts.append({'path': path.name, 'sha256': record.sha(path)})
        for kind in ['hash', 'producer', 'units']:
            fake = copy.deepcopy(obj)
            if kind == 'hash':
                fake['payload_sha256'] = '0'*64
            elif kind == 'producer':
                fake['producer_version'] = 'main'
            else:
                fake['units']['mass'] = 'W'
            found = errors(fake)
            assert found
            checks.append({'artifact': label, 'tamper': kind, 'rejected': True, 'structured_errors': found})
    graph_checks = []
    for key in ['source_profiles', 'continuous_parent', 'old_native_profiles']:
        fake = copy.deepcopy(lineage)
        fake[key]['sha256'] = '0'*64
        graph_checks.append(refused(key, lambda: graph(fake)))
    result = {'status': 'PASS', 'created_at': created, 'artifacts': artifacts, 'checks': checks,
              'structured_tamper_refusals': len(checks), 'source_graph': source_graph, 'graph_checks': graph_checks,
              'transitive_refusals': len(graph_checks), 'FND_source_changed': False, 'physical_validation': False}
    if check:
        assert target.read_bytes() == record.encoded(result)
    else:
        record.write(target, result)
    print(record.encoded({'status': 'PASS', 'artifacts': len(artifacts), 'tamper_refusals': len(checks)}).decode(), end='')


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('mode', choices=['negative', 'contracts'])
    cli.add_argument('--check', action='store_true')
    args = cli.parse_args()
    globals()[args.mode](args.check)
