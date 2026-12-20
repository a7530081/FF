"""Isolated regression for changes in the enemy list during one combat interval."""
import os
import struct
import sys
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from duty_test_kit import bridge


def pair(b, expected):
    calls = [(name, data) for name, _, data in b.c.sent if name in ('UpdateHater', 'UpdateHate')]
    if expected is None:
        assert not calls, calls
    else:
        assert [name for name, _ in calls] == ['UpdateHater', 'UpdateHate'], [name for name, _ in calls]
        for (_, data), limit in zip(calls, (32, 8)):
            assert data[0] == min(limit, len(expected))
            ids = [struct.unpack_from('<I', data, 4 + 8 * i)[0] for i in range(data[0])]
            assert ids == sorted(expected)[:limit], ids
    b.c.sent.clear()


def run():
    b = bridge()
    b.duty_director = SimpleNamespace(cfc=4)
    b.hate = set()
    b.global_seq = 0
    b.rules_player = 'self'
    b._note_hit = lambda *args: None
    b._conditions_release = lambda *args, **kw: None
    b._shot = lambda *args: None
    b.actors = {'m%d' % i: dict(kind='enemy', id=100+i, index=i, rot=0, hp=25, name='test') for i in range(1, 13)}
    b.actors['ally'] = dict(kind='ally', id=300, rot=0, hp=22, name='ally')

    def hit(src):
        b.r_effect(dict(source=src, target='self', actionId=7, amount=1))

    hit('m1')
    pair(b, None)
    b._combat_apply(True)
    pair(b, [101])
    hit('m2')
    pair(b, [101, 102])
    hit('m2')
    hit('ally')
    hit('missing')
    pair(b, None)
    b._apply_death(dict(id='m1', killer='ally'))
    pair(b, [102])
    hit('m1')
    b.r_despawn(dict(id='m1'))
    pair(b, None)
    for i in range(3, 12):
        hit('m%d' % i)
        pair(b, list(range(102, 101+i)))
    b.r_despawn(dict(id='m3'))
    pair(b, [102, *range(104, 112)])
    b._combat_apply(False)
    pair(b, [])
    assert not b.hate
    b.r_despawn(dict(id='m2'))
    pair(b, None)

    b._combat_apply(True)
    pair(b, [])
    b.zoning = True
    hit('m12')
    pair(b, None)
    b.zoning = False
    b.duty_director = None
    hit('m11')
    pair(b, None)
    print('PASS duty list additions, duplicate, ally, death, late effect, removal, caps, clear and zoning')


if __name__ == '__main__':
    with patch.dict(os.environ, {'OF_COMBAT_COND':'0'}):
        run()
