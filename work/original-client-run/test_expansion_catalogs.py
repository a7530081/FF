"""Check offline slices, opt-in boundaries and duplicated rows against the actual quest list."""
from collections import Counter
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / 'data/original-client'
sys.path.insert(0, str(ROOT / 'tools/story'))
from e27_defaults import snapshot


def read(path):
    return json.loads(path.read_bytes())


def qid(row):
    return row if isinstance(row, int) else row.get('questId', row.get('id'))


def validate():
    before = dict(os.environ)
    caps, visible = snapshot(ROOT)
    assert before == dict(os.environ) and len(caps) == 7 and len(visible) == 37
    live = {qid(q) for q in read(DATA / 'quests/playable.json')['quests']}
    all_ids = set()
    for expansion, count in [('hw', 138), ('sb', 162), ('shb', 157), ('ew', 155), ('dt', 125)]:
        ids = Counter()
        candidates = []
        for i in range(1, 4 if expansion == 'dt' else 5):
            base = DATA / 'quests' / ('e27-x-%s-%d' % (expansion, i))
            reg = read(base / 'register.json')
            for flag in ('live', 'registered', 'enabled'):
                assert reg.get(flag, False) is False, (base, flag)
            if 'servedCapabilities' in reg:
                assert set(reg['servedCapabilities']) == caps, base
            section = reg['slice'].get('ids') if 'slice' in reg else None
            if not section:
                rows = reg.get('inventory') or read(base / 'inventory.json')['quests']
                section = [qid(q) for q in rows]
            assert len(set(section)) == len(section) and all(type(q) is int for q in section)
            for row in reg['quests']:
                assert qid(row) in section
                if isinstance(row, dict):
                    assert row.get('enabled', False) is False
                    if expansion == 'sb':
                        assert row['blockedBy']
                candidates.append(qid(row))
            ids.update(section)
        assert len(ids) == count, (expansion, len(ids))
        duplicates = {k: n for k, n in ids.items() if n > 1}
        assert duplicates == ({68498: 2} if expansion == 'sb' else {}), duplicates
        assert not all_ids.intersection(ids) and not live.intersection(ids), (expansion, live.intersection(ids))
        all_ids.update(ids)
        print(expansion, len(ids), 'inert rows in quests[]', len(candidates))
    assert len(all_ids) == 737
    side = read(DATA / 'quests/e27-ew-optional/register.json')
    assert side['live'] is False and side['enabled'] is False
    assert {qid(x) for x in side['register']} == {70200, 70201, 70185}
    assert all(x['frontScenePlan'] is False and qid(x) not in live for x in side['register'])
    book = read(DATA / 'e27-sys-blue-mage/register.json')
    assert book['approvedPairs'] == 0 and book['default'] == 'off'
    print('PASS 737 unique MSQ IDs, none added to playable')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Assertions required')
    validate()
