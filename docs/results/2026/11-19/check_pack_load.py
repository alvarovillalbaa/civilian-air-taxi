"""Twelve complete-report refusals and six separately validated FND envelopes."""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent; OWNER = OUT.parents[3]; STAGE = OWNER/'successors/pack-load-history-v1'
sys.path.insert(0, str(STAGE)); import common; import audit
from analyze_pack_load import FREEZE, STUDY, AUDIT


def save_or_check(name, value, check):
    path = OUT/name
    if check:
        assert path.read_bytes() == common.encoded(value), name
    else:
        common.write(path, value)


def negative(check):
    p = common.checked(FREEZE); inputs = common.load(STAGE/'inputs.json'); profiles = common.load(STAGE/'profiles.json')
    assert common.sha(STAGE/'results/study.json') == STUDY and common.sha(STAGE/'results/audit.json') == AUDIT
    report = common.load(STAGE/'results/study.json'); checks = []
    def variant(name, fn):
        bad = deepcopy(report); fn(bad)
        try:
            audit.verify(bad, p, inputs, profiles, FREEZE, STUDY)
        except ValueError as exc:
            checks.append({'mutation': name, 'rejected': True, 'reason': str(exc)})
        else:
            raise AssertionError('forged complete report accepted: '+name)
    def shift(row, i, amount):
        row[i] += amount; row[i+1] += amount
    variant('case_removed', lambda r: r['rows'].pop())
    variant('profile_binding_forged', lambda r: r.__setitem__('profiles_sha256', '0'*64))
    variant('column_meaning_changed', lambda r: r['columns'].__setitem__(6, 'midpoint_voltage'))
    variant('voltage_bounds_shifted', lambda r: shift(r['rows'][0], 6, 2**32))
    variant('chemical_draw_shifted', lambda r: shift(r['rows'][0], 8, 2**12))
    variant('listed_peak_shifted', lambda r: shift(r['rows'][0], 10, 2**24))
    variant('all_order_peak_shifted', lambda r: shift(r['rows'][0], 16, 2**24))
    variant('joint_gate_flipped', lambda r: r['rows'][0].__setitem__(4, 'FAIL' if r['rows'][0][4] == 'PASS' else 'PASS'))
    variant('stable_branch_relabelled_unavailable', lambda r: r['rows'][0].__setitem__(0, 'NO_STABLE_BRANCH'))
    variant('unavailable_voltage_replaced_by_zero', lambda r: next(a for a in r['rows'] if a[0] == 'NO_STABLE_BRANCH').__setitem__(6, 0))
    variant('physical_validation_promoted', lambda r: r.__setitem__('physical_validation', True))
    variant('requested_demand_promoted_to_delivery', lambda r: r.__setitem__('served_power_trajectory', True))
    assert 'kernel' not in sys.modules and 'study' not in sys.modules
    save_or_check('pack-load-negative-reports.json', {'status': 'PASS', 'complete_report_tamper_rejections': len(checks),
                  'checks': checks, 'source_sha256': common.sha(Path(__file__)), 'primary_physics_modules_imported': False,
                  'scope': 'Twelve specific complete-report mutations,not an exhaustive or formal verifier.'}, check)
    print({'status': 'PASS', 'complete_report_tamper_rejections': len(checks)})


def contracts(check):
    common.checked(FREEZE); sys.path.insert(0, str(OWNER.parent/'research-contracts/src'))
    from research_contracts import validate, verify_payloads
    envelopes = []; controls = []
    for role, path in [('freeze', STAGE/'freeze.json'), ('source-binding', STAGE/'source-binding.json'), ('profiles', STAGE/'profiles.json'),
                       ('study', STAGE/'results/study.json'), ('audit', STAGE/'results/audit.json'), ('analysis', OUT/'pack-load-analysis.json')]:
        name = 'pack-load-'+role+'.artifact.json'
        created = common.load(OUT/name)['provenance']['created_at'] if check else datetime.now(timezone.utc).isoformat()
        obj = {'schema_version': '0.1.0', 'artifact_id': 'AE-02:pack-load-history:1.0.0:'+role,
               'artifact_type': 'FixedPackLoad'+role.title(), 'project_id': 'AE-02', 'producer_version': 'sha256:'+FREEZE,
               'evidence_class': 'derived', 'payload_path': str(path.relative_to(OWNER)), 'payload_sha256': common.sha(path),
               'payload_schema': 'ae02/pack-load-'+role+'/1.0.0',
               'units': {'mass': 'kg', 'voltage': 'V', 'temperature': 'K', 'power': 'W', 'time': 's', 'energy': 'Wh'},
               'provenance': {'created_at': created, 'producer_revision': 'sha256:'+FREEZE,
                              'source_refs': ['urn:sha256:'+FREEZE, 'urn:sha256:'+STUDY, 'urn:sha256:'+AUDIT],
                              'parent_artifact_ids': [] if role == 'freeze' else ['AE-02:pack-load-history:1.0.0:freeze']},
               'limitations': ['All source compatible-interval witnesses retain their fixed mass. New circuit/thermal cards and cutoffs are authored sensitivities,not calibrated pack or chemistry allowables.',
                               'Source usableWh is assigned to ideal chemical energy only as an explicit counterfactual;real terminal ratings may already include loss. New G/m is not identified with the installed cooler.',
                               'Load permutations and their conditional peak theorem are not authenticated flight schedules. Full-request diagnostics after budget/voltage failure are not delivered trajectories.',
                               'Exact enclosures qualify finite equations,not physical uncertainty,cell-to-pack transfer,aircraft feasibility,hardware or operating authority.',
                               'No new measurement,untouched holdout,mass optimization,source export,fresh installation or publication. FND checks structure/raw integrity,not physics or the written theorem.']}
        assert not validate(obj, 'artifact', root=OWNER), validate(obj, 'artifact', root=OWNER)
        assert not verify_payloads(obj, root=OWNER)
        save_or_check(name, obj, check); envelopes.append({'role': role, 'path': name, 'sha256': common.sha(OUT/name)})
        for key, value in [('payload_sha256', '0'*64), ('payload_path', '../escape.json'), ('schema_version', '99')]:
            bad = deepcopy(obj); bad[key] = value; errors = validate(bad, 'artifact', root=OWNER)
            assert errors; controls.append({'role': role, 'mutation': key, 'rejected': True, 'errors': errors})
    save_or_check('pack-load-fnd.json', {'status': 'PASS', 'envelopes': envelopes, 'tamper_rejections': len(controls),
                  'checks': controls, 'FND_source_changed': False, 'physical_validation': False, 'operating_authority': 'none'}, check)
    print({'status': 'PASS', 'envelopes': len(envelopes), 'tamper_rejections': len(controls)})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('mode', choices=('negative', 'contracts')); parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    if args.mode == 'negative':
        negative(args.check)
    else:
        contracts(args.check)
