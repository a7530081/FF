"""Offline party refresh regression using only the synthetic bridge."""
import struct

import duty_test_kit as kit


def test():
    b = kit.bridge(1036)
    b.a.e3_party = 'both'
    b.a.e3_helper_dataid = 1
    b.rules_player = 'self'
    b.player_hp_max, b.player_mp_max = 344, 10000
    ally = dict(rid='ally', kind='ally', index=1, id=0x40000101, name='old', job='GLA',
                hp=75, hp_max=100, mp=80, mp_max=100, level=18)
    b.actors['ally'] = ally
    b.actors['enemy'] = dict(rid='enemy', kind='enemy', name='untouched')

    def refresh(*members):
        b.c.sent.clear()
        b.r_party(dict(members=list(members)))
        row, = [payload for name, _, payload in b.c.sent if name == 'PartyList']
        assert len(row) == 3672
        if not members:
            assert not any(row) and not b.party_ids
            return
        assert b.party_ids == ['ally'] and row[0xe51] == 2
        assert struct.unpack_from('<I', row, 456 + 0x38)[0] == 0x40000101
        assert struct.unpack_from('<I', row, 456 + 0x44)[0] == 75
        return row[456:488].split(b'\0')[0], row[456+0x55], row[456+0x57]

    key = dict(id='ally')
    assert refresh(key) == (b'old', 1, 18)
    assert refresh(dict(key, level=17)) == (b'old', 1, 17)
    assert refresh(dict(key, jobId='MRD', name='new')) == (b'new', 3, 17)
    assert refresh(key) == (b'new', 3, 17)
    assert refresh(dict(id='outside'), dict(id='enemy', name='wrong'), None, dict(id=[]),
                   dict(key, jobId='unknown', name='', level=True, hp=0, actor_id=5),
                   dict(key, level=99)) == (b'new', 3, 17)
    assert b.actors['enemy']['name'] == 'untouched' and 'outside' not in b.actors
    assert refresh(dict(key, level=999, jobId=[], name='bad\0name')) == (b'new', 3, 17)
    for invalid in (None, [dict(id='outside')], [dict(id='enemy')], [dict(id='self')]):
        b.c.sent.clear()
        b.r_party(dict(members=invalid))
        assert not b.c.sent and b.party_ids == ['ally']
    refresh()
    assert refresh(dict(key, level=18, jobId='GLA')) == (b'new', 1, 18)
    print('PASS same-id party refresh, partial updates, local actor identity and re-entry')


if __name__ == '__main__':
    test()
