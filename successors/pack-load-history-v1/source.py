"""Materialize all exposed fixed witnesses without changing their aircraft."""
import sys
import common

sys.path.insert(0, str(common.OWNER/'src'))
from civilian_air_taxi.model import evaluate


def build():
    parent = common.load(common.OWNER/'successors/continuous-pack-v1/results/study.json')
    catalog = common.load(common.OWNER/'architectures/catalog.json')
    missions = {m['id']: m for m in common.load(common.OWNER/'missions/main.json')}
    geometries = {g['id']: g for g in parent['geometries']}
    architecture = {a['id']: a for a in catalog['architectures']}; materials = {m['id']: m for m in catalog['materials']}
    profiles = []
    for index, row in enumerate(parent['rows']):
        if row['status'] != 'INTERVAL':
            continue
        design = dict(geometries[row['geometry_id']]['base_design'], battery_kg=row['witness_battery_kg'])
        result = evaluate(missions[row['mission_id']], architecture[design['architecture']], design, materials[design['material']])
        if result['screen_status'] != 'pass' or result['global_feasibility'] != 'insufficiently_modeled':
            raise ValueError('parent fixed witness no longer native-pass')
        profiles.append({'parent_index': index, 'source_row_sha256': common.digest(row), 'mission_id': row['mission_id'],
                         'geometry_id': row['geometry_id'], 'mass_kg': design['battery_kg'], 'available_Wh': result['usable_Wh'],
                         'ambient_K': result['ambient_K'],
                         'segments': [[s['name'], s['power_W'], s['duration_s'], s['reserve']] for s in result['segments']]})
    assert len(parent['rows']) == 6912 and len(profiles) == 1884
    return {'version': common.VERSION, 'source_parent_sha256': common.sha(common.OWNER/'successors/continuous-pack-v1/results/study.json'),
            'source_counts': {'all_conditions': 6912, 'fixed_witnesses': 1884, 'noninterval_not_promoted': 5028},
            'profiles': profiles, 'selection_uses_all_parent_intervals': True, 'new_design_or_mass_selection': False,
            'validated_flight_chronology': False, 'new_measurements': 0}


if __name__ == '__main__':
    value = build(); common.write(common.HERE/'profiles.json', value)
    print({'status': 'PASS', 'fixed_witnesses': len(value['profiles']), 'bytes': (common.HERE/'profiles.json').stat().st_size})
