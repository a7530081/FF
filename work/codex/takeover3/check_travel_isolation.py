"""E28 #9, replay the live3 R37 values on synthetic connections only."""
from check_login_isolation import FRONT, Snapshot
import argparse
import os
import struct
import sys
from types import SimpleNamespace as NS


def main():
    if not __debug__:
        raise RuntimeError('checks require assertions')
    parser = argparse.ArgumentParser()
    parser.add_argument('--snapshot', action='store_true')
    snapshot = parser.parse_args().snapshot
    if snapshot:
        sys.meta_path.insert(0, Snapshot())
    sys.path.insert(0, str(FRONT))
    for name in list(os.environ):
        if name.startswith('OF_'):
            del os.environ[name]
    import bridge_front as bf
    os.environ.update(OF_LOGIN_UNLOCK='1', OF_LOGIN_HOME='acs', OF_LOGIN_ATTUNE='acs', OF_LOGIN_CONTENT='0')
    state = dict(type='travel-state', home=9, attuned=[9, 125])
    sent = []

    def record(name, data, **kw):
        assert name == 'ActorControlSelf'
        sent.append(struct.unpack_from('<HxxII', data))

    def connect(initial):
        b = object.__new__(bf.BridgeConn)
        b.c, b.L, b.link = NS(ipc=record), lambda line: None, None
        b.in_world, b.zoning = True, False
        b.login_travel, b.login_content = initial, []
        return b

    home = [(507, 9, 0)]
    if not snapshot:
        os.environ["OF_LOGIN_ATTUNE"] = "0"
    b = connect(state)
    if snapshot:
        b._login_unlock_after_spawn()
        b._login_unlock_after_spawn()
    b.r_travel_state(state)
    b.r_travel_state(state)
    assert sent == home + ([(509, 9, 1), (509, 125, 1)] if snapshot else []), sent
    sent.clear()
    b.zoning = True
    other = dict(state, home=125)
    b.r_travel_state(other)
    assert b.travel_state == other and not sent
    b.zoning = False
    if snapshot:
        b._login_unlock_after_spawn()
    assert not sent, sent
    b.r_travel_state(other)
    b.r_travel_state(other)
    assert sent == [(507, 125, 0)], sent
    sent.clear()
    b = connect(None)
    if snapshot:
        b._login_unlock_after_spawn()
    b.r_travel_state(state)
    assert sent == home, sent
    print('PASS', 'snapshot' if snapshot else 'installed', 'R37, repeated state, zoning, new connection')
    sent.clear()
    os.environ['OF_LOGIN_ATTUNE'] = 'acs'
    if not snapshot:
        import threading
        b = connect(None)
        b.lock = threading.RLock()
        b.rules_player = 'first'
        b.in_world = False
        update = dict(state, attuned=[9, 9, 125, 0, 240, -1, True, None, '4'])
        b.on_rules(update)
        assert not sent
        b._finish_zone_level()
        assert sent == home + [(509, 9, 1), (509, 125, 1)], sent
        sent.clear()
        b.on_rules(state)
        b.on_rules(dict(state, error='unavailable', home=3))
        assert not sent and b.travel_state == state
        b.zoning = True
        b.on_rules(dict(state, home=2))
        b.on_rules(dict(state, home=125, attuned=[9, 125, 17]))
        assert not sent
        b._finish_zone_level()
        b._finish_zone_level()
        assert sent == [(507, 125, 0), (509, 17, 1)], sent
        sent.clear()
        b.zoning = True
        b.on_rules(dict(state, home=3))
        b.on_rules(dict(type='entered', characterId='second'))
        b._finish_zone_level()
        assert not sent and not getattr(b, 'travel_state', None)
        b.on_rules(state)
        assert sent == home + [(509, 9, 1), (509, 125, 1)], sent
        sent.clear()
        entry = dict(characterId='third')
        b = connect(None)
        b.lock = threading.RLock()
        b.rules_player = 'third'
        b.link = NS(entered=entry, travel=state, conn=b)
        b._travel_login_owner = dict(entry)
        b._finish_login_travel()
        assert not sent
        b._travel_login_owner = entry
        b._finish_login_travel()
        b._finish_login_travel()
        b.on_rules(state)
        assert sent == home + [(509, 9, 1), (509, 125, 1)], sent
        sent.clear()
        b.r_travel_attuned({'ids': [17]})
        b.on_rules(dict(state, attuned=[9, 125, 17]))
        assert sent == [(509, 17, 1)], sent
        sent.clear()
        os.environ['OF_TRAVEL'] = '0'
        b.on_rules(dict(state, attuned=[53]))
        assert not sent
        del os.environ['OF_TRAVEL']
        b.link.conn = None
        b.on_rules(dict(state, home=125, attuned=[17]))
        assert not sent
        os.environ['OF_LOGIN_ATTUNE'] = '0'
        b = connect(None)
        b.lock = threading.RLock()
        b.on_rules(state)
        assert sent == home
        print('PASS installed travel state: early, delayed, duplicate, zoning, replaced session, disconnect and off')
    else:
        print('OPEN: historical snapshot delivered only home on late state')


if __name__ == '__main__':
    main()
