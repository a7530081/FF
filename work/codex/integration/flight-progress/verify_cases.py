"""Negative controls operate on in-memory copies of the two static sheets only."""
from copy import deepcopy
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

spec = spec_from_file_location('flight_review', Path(__file__).with_name('verify.py'))
audit = module_from_spec(spec)
spec.loader.exec_module(audit)


def reject(label, test):
    try:
        test()
    except (ValueError, KeyError):
        return
    raise RuntimeError(f'should reject {label}')


def main():
    source, legacy = audit.read(audit.SOURCE), audit.read(audit.LEGACY)
    routes = audit.read(audit.INDEX)['routes']
    story = {r['quest']: r['exVersion'] for r in routes}

    def project(s, old=legacy, rewards=story):
        return audit.expansion_sets(s, old, story, rewards)

    audit.require(project(source) == routes, 'positive control')
    cases = [
        ('duplicated set', lambda g: g[1].update(compFlgSetRow=g[0]['compFlgSetRow'])),
        ('duplicate territory', lambda g: g[1].update(territory=g[0]['territory'])),
        ('duplicate id', lambda g: g[0]['currents'].append(g[0]['currents'][0])),
        ('duplicate quest', lambda g: g[0]['currents'][1].update(quest=67144)),
        ('negative quest', lambda g: g[0]['currents'][1].update(quest=-1)),
        ('boolean quest', lambda g: g[0]['currents'][5].update(quest=False)),
        ('zero current', lambda g: g[0]['currents'][1].update(aetherCurrentRow=0)),
        ('string row id', lambda g: g[0].update(compFlgSetRow='1')),
        ('unsupported expansion', lambda g: g[0].update(exVersion=6)),
        ('missing expansion', lambda g: g[0].pop('exVersion')),
        ('extra ARR set', lambda g: g[0].update(exVersion=0)),
        ('missing row', lambda g: g[0]['currents'].pop()),
        ('missing group', lambda g: g.pop()),
    ]
    for label, edit in cases:
        copy = deepcopy(source)
        edit(copy['compFlgSets'])
        reject(label, lambda: project(copy))
    old = deepcopy(legacy)
    old['groups'][0]['currents'][5]['position'] = [0, 0, float('nan')]
    reject('invalid ground placement', lambda: project(source, old))
    old = deepcopy(legacy)
    old['groups'][0]['currents'][1]['questId'] = 67144
    copy = deepcopy(source)
    copy['compFlgSets'][0]['currents'][1]['quest'] = 67144
    reject('duplicate quest in both sources', lambda: project(copy, old))
    reject('reward mismatch', lambda: project(source, rewards={**story, 67144: 2}))
    reject('unmapped reward', lambda: project(source, rewards={**story, 99999: 1}))
    reject('duplicate JSON key', lambda: audit.distinct_keys([('quest', 1), ('quest', 2)]))
    q = audit.read(audit.MSQ / 'quests/70424.json')
    entry = {'id': 70424, 'expansion': q['expansion']['name']}
    reject('duplicate quest entry', lambda: audit.quest_index([entry, entry], lambda _: q))
    q['rewards']['otherReward']['id'] = 2.0
    reject('floating reward id', lambda: audit.quest_index([entry], lambda _: q))
    print(f'PASS {len(cases) + 7} malformed-source rejection checks')


if __name__ == '__main__':
    main()
