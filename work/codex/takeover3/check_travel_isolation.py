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
        link = bf.Link(0, log=lambda _: None)
        b.link = link
        link.entered = entry
        link.conn = b
        outgoing = []
        link.send = lambda **kw: outgoing.append(kw)
        # Two expired waits, then replies in reverse order, even for the same character.
        assert link.request_travel(0, receiver=b) is None
        old = outgoing[-1]['requestId']
        link.entered = dict(entry)
        assert link.request_travel(0, receiver=b) is None
        current = outgoing[-1]['requestId']
        assert current != old
        for bad in (old, True, None, str(current), 0):
            assert not link._travel_reply(dict(state, requestId=bad))
        assert not link._travel_ticket.done.is_set()
        answer = dict(state, requestId=current)
        assert link._travel_reply(answer)
        assert not link._travel_reply(dict(state, home=3, requestId=old))
        assert not link._travel_reply(dict(state, home=3, requestId=current))
        b._finish_login_travel()
        b._finish_login_travel()
        b.on_rules(answer)
        assert sent == home + [(509, 9, 1), (509, 125, 1)], sent
        sent.clear()
        assert link.request_travel(0, receiver=b) is None
        assert link._travel_reply(dict(state, requestId=outgoing[-1]['requestId'], home=3))
        link.entered = dict(entry)
        b._finish_login_travel()
        assert not sent
        # The selection can be invalidated after dispatch but before zone readiness.
        b.zoning = True
        assert link.request_travel(0, receiver=b) is None
        held = dict(state, requestId=outgoing[-1]['requestId'], home=3)
        assert link._travel_reply(held)
        b.on_rules(held)
        assert not sent
        link.entered = dict(entry)
        b._finish_zone_level()
        assert not sent
        # Exercise the actual reader and a blocked caller without sockets or sleeps.
        import json
        from concurrent.futures import ThreadPoolExecutor
        from queue import Queue
        incoming, requests = Queue(), Queue()
        link.s = NS(recv=lambda size: incoming.get(timeout=4))
        delivered = threading.Event()
        def signal(name, data, **kw):
            record(name, data, **kw)
            delivered.set()
        b.c.ipc = signal
        link.send = lambda **kw: requests.put(kw)

        def feed(msg):
            incoming.put((json.dumps(msg) + '\n').encode())

        with ThreadPoolExecutor(max_workers=3) as workers:
            reader = workers.submit(link._reader)
            try:
                first = workers.submit(link.request_travel, 4, receiver=b)
                request1 = requests.get(timeout=2)
                second = workers.submit(link.request_travel, 4, receiver=b)
                request2 = requests.get(timeout=2)
                assert first.result(timeout=2) is None
                feed(dict(state, requestId=request1['requestId'], home=3))
                feed(dict(state, requestId=request2['requestId'], home=125))
                assert second.result(timeout=2)['home'] == 125
                assert delivered.wait(2), 'reader did not finish delivery'
                third = workers.submit(link.request_travel, 4, receiver=b)
                request3 = requests.get(timeout=2)
                feed(dict(type='travel-result', reason='travel-not-attached', requestId=request3['requestId']))
                assert third.result(timeout=2) is None and not link.flight_ev.is_set()
                assert sent == [(507, 125, 0)], sent
                sent.clear()
                pending = workers.submit(link.request_travel, 4, receiver=b)
                cancelled = requests.get(timeout=2)
                selection = workers.submit(link.select, 4)
                assert requests.get(timeout=2)['type'] == 'select'
                assert pending.result(timeout=2) is None
                feed(dict(state, requestId=cancelled['requestId'], home=3))
                feed(dict(type='entered', characterId='fourth'))
                assert selection.result(timeout=2)['characterId'] == 'fourth'
                assert not sent
                last = workers.submit(link.request_travel, 4, receiver=b)
                requests.get(timeout=2)
            finally:
                incoming.put(b'')
                reader.result(timeout=2)
            assert last.result(timeout=2) is None
        print('PASS request IDs, stale and duplicate replies, timeout, supersession, refusal and disconnect')
        assert b.rules_player == 'fourth' and not getattr(b, 'travel_state', None)
        b.on_rules(dict(state, home=125))
        assert sent == [(507, 125, 0), (509, 9, 1), (509, 125, 1)], sent
        sent.clear()
        b.r_travel_attuned({'ids': None})
        b.r_travel_attuned({'ids': [17, 17, False, True, 0, 240, '3', None, {}]})
        assert 1 not in b._attuned_sent
        b.on_rules(dict(state, home=125, attuned=[9, 125, 17]))
        assert sent == [(509, 17, 1)], sent
        sent.clear()
        os.environ['OF_TRAVEL'] = '0'
        b.on_rules(dict(state, home=125, attuned=[53]))
        assert not sent
        del os.environ['OF_TRAVEL']
        b.link.conn = None
        b.on_rules(dict(state, home=3, attuned=[53]))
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
