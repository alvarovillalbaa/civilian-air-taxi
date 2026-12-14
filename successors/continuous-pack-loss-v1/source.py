"""Materialize the complete exposed dry-concept interval cohort, not new data."""
import math
import sys
import record

sys.path.insert(0, str(record.OWNER/'src'))
from civilian_air_taxi.model import G, evaluate


def build():
    parent = record.load(record.OWNER/'successors/continuous-pack-v1/results/study.json')
    catalog = record.load(record.OWNER/'architectures/catalog.json')
    missions = {m['id']: m for m in record.load(record.OWNER/'missions/main.json')}
    geometries = {g['id']: g for g in parent['geometries']}
    architectures = {a['id']: a for a in catalog['architectures']}
    materials = {m['id']: m for m in catalog['materials']}
    profiles = []
    error = 0.
    for index, row in enumerate(parent['rows']):
        if row['status'] != 'INTERVAL':
            continue
        m = missions[row['mission_id']]
        design = geometries[row['geometry_id']]['base_design']
        a = architectures[design['architecture']]
        h = G**1.5/math.sqrt(2*m['density_kg_m3']*a['lift_rotors']*math.pi*design['rotor_radius_m']**2)/.72/.92
        climb = G*m['altitude_m']/m['climb_s']/.92
        ground = m['airspeed_m_s']-m['headwind_m_s']
        cruise = (.8*h, 0., .5*m['density_kg_m3']*a['drag_area_m2']*m['airspeed_m_s']**3/.8) if a['lift_mechanism'] == 'rotor' else (0., G*m['airspeed_m_s']/a['lift_drag']/.8/.92, 0.)
        segments = [('hover', (h, 0., 0.), m['hover_s']),
                    ('climb', (h, climb, 0.), m['climb_s']),
                    ('cruise', cruise, m['distance_m']/ground),
                    ('transition_proxy', (h*m['transition_scale'], 0., 0.), a['transition_s']),
                    ('reserve_cruise', cruise, m['reserve_s']+m['alternate_m']/ground),
                    ('reserve_hover', (h, 0., 0.), 60.)]
        coefficients = [math.fsum(power[j]*dt/3600 for _, power, dt in segments) for j in range(3)]
        assert coefficients == row['coefficients'][2:]
        native = evaluate(m, a, dict(design, battery_kg=row['witness_battery_kg']), materials[design['material']])
        assert native['screen_status'] == 'pass' and native['global_feasibility'] == 'insufficiently_modeled'
        gross = row['coefficients'][0]+row['witness_battery_kg']
        for (name, power, dt), actual in zip(segments, native['segments'], strict=True):
            value = power[0]*gross**1.5+power[1]*gross+power[2]
            error = max(error, abs(value-actual['power_W'])/(1+abs(actual['power_W'])))
            assert name == actual['name'] and dt == actual['duration_s'] and error <= 2e-12
        profiles.append({'parent_index': index, 'source_row_sha256': record.digest(row),
                         'mission_id': row['mission_id'], 'geometry_id': row['geometry_id'],
                         'dry_kg': float(row['coefficients'][0]).hex(), 'usable_Wh_kg': float(row['coefficients'][1]).hex(),
                         'ambient_K': float(m['ambient_K']).hex(),
                         'native_inner_s_2pow32': row['inner_s'], 'native_outer_s_2pow32': row['outer_s'],
                         'old_witness_battery_kg': float(row['witness_battery_kg']).hex(),
                         'segments': [[name, *[float(v).hex() for v in power], float(dt).hex()] for name, power, dt in segments]})
    assert len(parent['rows']) == 6912 and len(profiles) == 1884
    return {'version': record.VERSION, 'profiles': profiles, 'source_conditions': 6912,
            'old_empty_or_unresolved_conditions_not_promoted': 5028,
            'maximum_native_power_relative_reconstruction_error': error,
            'new_independent_specimens': 0, 'new_measurements': 0}


if __name__ == '__main__':
    result = build()
    record.write(record.HERE/'profiles.json', result)
    print({'status': 'PASS', 'profiles': len(result['profiles']), 'maximum_relative_error': result['maximum_native_power_relative_reconstruction_error']})
