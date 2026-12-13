"""Compare the duplicated battle records as evidence only, including scripted allies."""
from collections import Counter
import json
from pathlib import Path

BASE = Path(__file__).resolve().parents[3] / 'data/original-client/quest-battles'


def keys(rows):
    return Counter((row['levelRow'], row['param']) for row in rows)


def identities(rows):
    result = Counter()
    for row in rows:
        if row['status'] == 'bound':
            raise ValueError('new binding requires independent nameplate review')
        base = row.get('bnpcBaseId', row.get('base', {}).get('bnpcBaseId'))
        # Lane 1 reserves bnpcNameId for bindings and nests the candidate id.
        name = row['bnpcNameId'] or (row.get('nameCandidate') or {}).get('bnpcNameId')
        result[row['levelRow'], row['param'], base, name] += 1
    return result


def verify(qb, owner):
    primary, boundary = [json.loads((BASE / f'e27-{lane}/qb-{qb}.json').read_bytes())
                         for lane in (owner, 2)]
    # QB52 records the scene actor separately in lane 2.
    if keys(primary['allies']) != keys(boundary['scriptedAllies'] + boundary['sceneActors']):
        raise ValueError(f'QB{qb}: ally placement mismatch')
    if identities(primary['enemies']) != identities(boundary['enemies']):
        raise ValueError(f'QB{qb}: placement or candidate mismatch')
    print('PASS', qb, len(primary['enemies']), len(primary['allies']))


if __name__ == '__main__':
    verify(26, 1)
    verify(52, 3)
