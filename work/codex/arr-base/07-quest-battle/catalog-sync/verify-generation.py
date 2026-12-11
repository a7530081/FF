"""Compare complete E25d outputs across the QB35 correction. Reads both directories only."""
import argparse
import json
from pathlib import Path


def verify(before, after):
    names = {p.name for p in before.glob('*.json')}
    expected = {'data-ready.json', 'definitions.json', 'playable-before-after.json',
                'playable-blocked.json', 'playable-rules-ready.json', 'playable.json'}
    if names != expected or {p.name for p in after.glob('*.json')} != names:
        raise ValueError('unexpected output set')
    for name in sorted(names):
        old = json.loads((before / name).read_bytes())
        new = json.loads((after / name).read_bytes())
        if name in ('definitions.json', 'playable.json'):
            quest, = [q for q in old['quests'] if q['questId'] == 66079]
            step, = [s for s in quest['steps'] if s['type'] == 'quest-battle']
            if step['seq'] != 2 or 'questBattleId' in step:
                raise ValueError(name + ': unexpected preimage for QB35')
            step['questBattleId'] = 35
            print(name, len(old['quests']), 'quests')
        if old != new:
            raise ValueError(name + ': unexpected changes')
    print('Full catalog delta checked.')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('before', type=Path)
    ap.add_argument('after', type=Path)
    args = ap.parse_args()
    verify(args.before, args.after)
