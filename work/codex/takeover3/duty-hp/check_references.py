"""Verify the identity and provenance of each opt-in reference before running any combat."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
DATA = ROOT / 'data/original-client'
SPAWNS = DATA / 'spawns/encounters'
PROFILE = SPAWNS / 'duty-hp-reference.json'
sys.path.insert(0, str(ROOT / "tools/suite"))
from duty_hp_model import unheld_rows


def read(path):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f'duplicate {key} in {path}')
            result[key] = value
        return result
    return json.loads(path.read_text(encoding='utf-8-sig'), object_pairs_hook=unique)


def verify(profile):
    if profile['schema'] != 'duty-hp-reference-v1':
        raise ValueError('unknown schema')
    duties = {d['territoryType']: d for d in
              (read(p)['duty'] for p in (DATA / 'duties').glob('cfc-*.json'))
              if d['totalPlayers'] == 4 and d['parties'] == 1}
    sources = profile['sources']
    used = set()
    zones, fixed, refs = {}, {}, {}
    # A release audit is strict even when a runtime category is switched off.
    for key in ('modelRows', 'variantRows', 'historicalRows'):
        unheld_rows(profile, key)
    for row in unheld_rows(profile, 'rows'):
        for key in ('territory', 'instance', 'base', 'name', 'level', 'hp'):
            if type(row[key]) is not int or not 0 < row[key] <= 2147483647:
                raise ValueError(key)
        src = sources[row['source']]
        if not src['basis'].strip() or not src['url'].startswith('https://'):
            raise ValueError('source')
        used.add(row['source'])
        t, inst = row['territory'], row['instance']
        if t not in duties:
            raise ValueError(f'not a four-member duty {t}')
        if t not in zones:
            doc = read(SPAWNS / f'{t}.json')
            if (doc['territory']['territoryType'], doc['territory']['bg']) != (t, duties[t]['bg']):
                raise ValueError(f'wrong zone {t}')
            ids = {}
            for g in doc['ambient']:
                for point in g['points']:
                    key = point['instanceId']
                    if key in ids:
                        raise ValueError(f'duplicate placement {t}/{key}')
                    ids[key] = (g['bnpcBase']['value'], g['bnpcName']['id']['value'], point['level'])
            zones[t] = ids
            explicit = SPAWNS / f'{t}.hp.json'
            fixed[t] = read(explicit)['hp'] if explicit.is_file() else {}
        if (t, inst) in refs or str(inst) in fixed[t]:
            raise ValueError(f'duplicate or conflicting HP {t}/{inst}')
        if zones[t].get(inst) != (row['base'], row['name'], row['level']):
            raise ValueError(f'mismatched actor {t}/{inst}')
        refs[t, inst] = row['hp']
    if set(sources) != used:
        raise ValueError('stale source')
    return refs


if __name__ == '__main__':
    data = read(PROFILE)
    hp = verify(data)
    if hp.get((1047, 4246177)) != 47300 or any(t == 1047 and i != 4246177 for t, i in hp):
        raise ValueError('review primary and alternate wind positions')
    anchor = next(r for r in data['rows'] if r['territory'] == 1047)
    for change in ({'territory': 294}, {'instance': 4246419}, {'base': 1570}, {'name': 1647}, {'level': 50},
                   {'hp': 0}, {'hp': True}, {'hp': 2147483648}, {'source': 'missing'}, None):
        try:
            mutated = [r if r != anchor else {**anchor, **(change or {})} for r in data['rows']]
            if change is None:
                mutated.append(anchor)
            verify({**data, 'rows': mutated})
        except (ValueError, KeyError):
            continue
        raise AssertionError(change)
    print(f'PASS {len(hp)} references, {len({t for t, _ in hp})} four-member duties, 10 invalid cases rejected')
