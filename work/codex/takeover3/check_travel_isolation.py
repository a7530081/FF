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
    print('OPEN: late travel-state emitted home only, no attunements')


if __name__ == '__main__':
    main()
