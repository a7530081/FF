"""Validate the four inert battle registers together, using the plan to assign boundary rows."""
from collections import Counter
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / 'data/original-client/quest-battles'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def verify(order, groups):
    require(len(order) == len(set(order)) == 97 and len(groups) == 4, 'unexpected plan')
    ownership = {}
    counts = Counter()
    overlaps = {}
    for lane, rows in enumerate(groups, 1):
        expected = order[(0, 25, 49, 73)[lane-1]:(25, 49, 73, 97)[lane-1]]
        require(len({r['questBattleId'] for r in rows}) == len(rows), 'duplicate within lane')
        core = set()
        for r in rows:
            qb = r['questBattleId']
            require((r.get('closed') is True if lane == 2 else r['status'] == 'closed'), f'QB{qb} opened')
            require((DATA / f'e27-{lane}' / f'qb-{qb}.json').is_file(), f'QB{qb} missing')
            if lane == 2 and r['split'] == 'boundary':
                overlaps[qb] = r
                continue
            core.add(qb)
            ownership[qb] = r
            statuses = r.get('enemyStatus', r)
            require(statuses.get('bound', 0) == 0, f'unverified binding QB{qb}')
            require(r['enemies'] == sum(statuses.get(k, 0) for k in ('candidate', 'open')), f'QB{qb} enemies')
            counts.update({k: statuses.get(k, 0) for k in ('candidate', 'open')})
        require(core == set(expected), f'lane {lane} coverage {sorted(core ^ set(expected))}')
    require(set(overlaps) == {26, 52}, 'boundary ids changed')
    for qb, row in overlaps.items():
        src = ownership[qb]
        require(row['quests'] == src.get('quests', src.get('questIds')) and
                row['enemies'] == src['enemies'], f'QB{qb} boundary evidence disagrees')
    return counts


if __name__ == '__main__':
    plan = (ROOT / 'work/e26/plan/questbattle-enemies.md').read_text('utf8')
    order = list(map(int, re.findall(r'^### QB(\d+) - ', plan, re.M)))
    groups = [json.loads((DATA / f'e27-{i}/register.json').read_bytes())['battles'] for i in range(1, 5)]
    counts = verify(order, groups)
    print('PASS', len(order), 'closed battles, enemies', dict(counts))
