"""Offline join. Observations corroborate identities, not enemy roles or spawn permissions."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import json

BASE = Path(__file__).resolve().parent.parent
LANES = ('e27-fate-1', 'e27-fate-2', 'e27-sys-fates')


def read(name):
    return json.loads((BASE / name).read_bytes())


def index(doc):
    result = {row['fateId']: row for row in doc['fates']}
    if len(result) != len(doc['fates']) or len(result) != doc['counts']['entries'] or doc.get('problems'):
        raise ValueError('duplicate, count or generation problems')
    return result


def pairs(rows):
    return {(m['bnpcNameId'], m['bnpcBase']) for m in rows}


def observed(rows):
    return sorted((m['bnpcNameId'], m['bnpcBase'], m['tcName'] or None) for m in rows)


def compare(regions, system, regs):
    for reg, key in zip(regs, ('playable', 'openFates', 'openFates')):
        if reg.get('enabled') is not False or reg.get(key) != []:
            raise ValueError('registration')
    a, b = regions
    if a.keys() & b.keys() or len(a) != 207 or len(b) != 182 or len(system) != 151:
        raise ValueError('catalogue scope')
    if len(system.keys() & a.keys()) != 80 or len(system.keys() & b.keys()) != 71:
        raise ValueError('overlap')
    if any(e['playable'] is not False or not e['openItems'] for e in a.values()):
        raise ValueError('fate-1 activation')
    if any(e['open'] is not False or any(e['rewards'][k] != 'OPEN' for k in ('exp', 'gil', 'items'))
           or any(e['objectives'][k] != 'OPEN' for k in ('goalCount', 'durationSec')) for e in b.values()):
        raise ValueError('fate-2 activation')
    if sum(len(e['observedMonsters']) for e in system.values()) != 276:
        raise ValueError('observation count')
    report = []
    for first, rows in zip((True, False), regions):
        counts = Counter()
        differences = []
        for fid in sorted(rows.keys() & system.keys()):
            e, ref = rows[fid], system[fid]
            c = ref['columns']
            if ref['open'] is not False or len(ref['openItems']) != 7:
                raise ValueError('system activation')
            view = (e['name'], e['objectiveText'], e['level']['min'], e['level']['max'],
                    e['territory']['id' if first else 'territoryType'],
                    e['location']['instanceId'] if first else e['position']['rangeInstanceId'],
                    e['columns']['rule'] if first else e['rule']['ruleCol7'],
                    e['columns' if first else 'rule']['fateRuleEx'])
            expected = (ref['name'], ref['objective'], c['classJobLevel'], c['classJobLevelMax'],
                        ref['observedTerritories'][0], c['locationInstance'], c['rule'], c['fateRuleEx'])
            if view != expected or len(ref['observedTerritories']) != 1:
                raise ValueError(f'identity {fid}')
            obs = [m for m in e['bnpcs'] if m['seenInObservation']] if first else e['monstersObservedMappy']
            if observed(obs) != observed(ref['observedMonsters']):
                raise ValueError(f'observed monsters {fid}')
            for m in ref['observedMonsters']:
                if not m['tcName'] and ((fid, m['bnpcNameId'], m['bnpcBase']) != (287, 952, 1466)
                                        or not m.get('excluded', '').startswith('empty-tc-name')):
                    raise ValueError('unnamed monster exclusion')
            layer = pairs([m for m in e['bnpcs'] if m['attribution'] != 'observation-only'] if first else e['monsters'])
            seen = pairs(obs)
            kind = ('equal' if seen == layer else 'observations-only' if not layer else 'layer-extra' if seen < layer
                    else 'observations-extra' if layer < seen else 'partial' if layer & seen else 'disjoint')
            counts[kind] += 1
            if kind != 'equal':
                differences.append(dict(fateId=fid, comparison=kind, layerOnly=sorted(layer-seen), observedOnly=sorted(seen-layer)))
        report.append(dict(shared=sum(counts.values()), counts=dict(sorted(counts.items())), differences=differences))
    return report


def main():
    regions = [index(read(lane + '/fates.json')) for lane in LANES[:2]]
    system = index(read(LANES[2] + '/fates-2x.json'))
    regs = [read(lane + '/register.json') for lane in LANES]
    report = compare(regions, system, regs)
    for lane, result in zip(LANES, report):
        print(lane, result['shared'], result['counts'])
    if read(LANES[2] + '/overlap.json') != json.loads(json.dumps(report)):
        raise ValueError('layer/observation differences changed; review required')
    cases = [
        ('registration', lambda r, s, g: g[2].update(enabled=True)),
        ('registration', lambda r, s, g: g[1].update(openFates=[641])),
        ('fate-2 activation', lambda r, s, g: r[1][641].update(open=True)),
        ('fate-2 activation', lambda r, s, g: r[1][641]['objectives'].update(durationSec=1)),
        ('fate-2 activation', lambda r, s, g: r[1][641]['rewards'].update(gil=1)),
        ('system activation', lambda r, s, g: s[287].update(open=True)),
        ('identity 287', lambda r, s, g: s[287]['columns'].update(locationInstance=0)),
        ('identity 641', lambda r, s, g: r[1][641]['level'].update(min=0)),
        ('unnamed monster exclusion', lambda r, s, g: next(m for m in s[287]['observedMonsters'] if not m['tcName']).pop('excluded')),
        ('observed monsters 641', lambda r, s, g: r[1][641]['monstersObservedMappy'][0].update(bnpcBase=0)),
    ]
    for expected, mutate in cases:
        args = deepcopy((regions, system, regs))
        mutate(*args)
        try:
            compare(*args)
        except ValueError as exc:
            if str(exc) != expected:
                raise
        else:
            raise AssertionError(expected)
    print('PASS mutations', len(cases), 'no FATE enabled')


if __name__ == '__main__':
    main()
