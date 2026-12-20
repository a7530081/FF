"""Offline Copperbell guide. Synthetic quest receipts, territory changes and finder replies."""
import argparse
import os
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import content_profiles as cp
import duty_finder as df
import duty_test_kit as kit
import event_flow as ev
from test_sastasha_quest import DATA, flow, scenes
from test_tamtara_handoff import request, report
from test_copperbell_quest import Q, guide, talk


def handoff():
    # Start at the Tam-Tara report with no completed quests in this fixture.
    f = flow(132, 255, (), 17, 66213)
    assert not scenes(f.on_talk((1 << 32) | 1140490, 66214))
    report(f, 66213, 1140490, 14)
    r = request(f, 66214, 1140490, 0, 'accept', 255)
    assert not scenes(f.on_rules(r)) and not f.open
    assert f.mirror.active[66214]['seq'] == 255
    f.table = ev.NpcTable.load(DATA / 'npcs/130.json')
    assert not talk(f, 3146810)
    report(f, 66214, 3146810, 1)
    r = request(f, Q, 3146810, 0, 'accept', 1)
    assert scenes(f.on_rules(r)) == [1]
    assert not f.on_scene_return(Q, 1, 0, [0, 0]).rules and not f.open
    assert f.mirror.active[Q]['seq'] == 1
    f.on_rules(request(f, Q, 4088929, 2, 'talk', 2))
    assert f.mirror.active[Q]['seq'] == 2
    f.table = ev.NpcTable.load(DATA / 'npcs/140.json')
    assert not guide(f)
    f.on_rules(request(f, Q, 3921235, 3, 'talk', 3))
    assert f.mirror.active[Q]['seq'] == 3
    assert not guide(f, handler=1900546) and not guide(f, site=4374439)
    action, = guide(f)
    assert action == dict(type='trial-duty-guide', cfc=3)
    return f, action['cfc']


def queue(f, cfc):
    b = kit.bridge(140)
    b.evflow, b.evmirror = f, f.mirror
    tokens = set(os.environ['OF_DUTY_WIRE'].split(','))
    assert {'finder', 'finder-929'} <= tokens and 'finder-auto' not in tokens
    ready = dict(type='duty-result', ctx=df.FINDER_CTX, op='register', accepted=True,
                 action='ready', cfc=cfc, territory=1038)
    with b.lock:
        assert not df.register_guide(b, cfc, tokens | {'finder-auto'})
        assert not df.register_guide(b, cfc, tokens - {'finder'})
    for choice in ('refuse', 'decline', 'leave', 'disconnect', 'blocked', 'confirm'):
        start = len(b.link.msgs)
        with b.lock:
            assert df.register_guide(b, cfc, tokens)
            assert not df.register_guide(b, cfc, tokens)
            assert b.link.msgs[start:] == [dict(type='duty-op', op='register', ctx=df.FINDER_CTX, cfc=3)]
            df.on_result(b, dict(ready, cfc=2, territory=1037), tokens)
            assert df.state(b) == df.REGISTERING
            if choice == 'refuse':
                df.on_result(b, dict(ready, accepted=False, action='none', reason='locked'), tokens)
            else:
                df.on_result(b, ready, tokens)
                assert df.state(b) == df.READY
        if choice != 'refuse':
            assert not df.on_client(b, 929, bytes(8), tokens - {'finder-929'})
            assert not df.on_client(b, 929, bytes([2]) + bytes(7), tokens)
            assert len(b.link.msgs) == start + 1 and df.state(b) == df.READY
            if choice == 'leave':
                with b.lock:
                    df.on_zone(b, dict(territory=130))
            elif choice == 'disconnect':
                df.on_close(b)
            else:
                reply = bytes([int(choice == 'decline')]) + bytes(7)
                assert df.on_client(b, 929, reply, tokens)
                assert not df.on_client(b, 929, reply, tokens)
            answer = 'commence' if choice in ('confirm', 'blocked') else 'withdraw'
            assert b.link.msgs[start+1:] == [dict(type='duty-op', op='commence', ctx=df.FINDER_CTX, answer=answer)]
            if answer == 'commence':
                assert df.state(b) == df.COMMENCING
                with b.lock:
                    if choice == 'blocked':
                        df.on_result(b, dict(ready, op='commence', accepted=False, action='none'), tokens)
                    else:
                        df.on_result(b, dict(ready, op='commence', action='enter'), tokens)
                        assert df.state(b) == df.ENTERING
                        df.on_zone(b, dict(_initZone=1038, territory=1038))
        else:
            assert not b.link.msgs[start+1:]
        assert df.state(b) == df.IDLE and b.duty_finder is None
        assert not df.on_client(b, 929, bytes(8), tokens)
        assert f.mirror.active[Q]['seq'] == 3 and f.mirror.completed == {66213, 66214}


def main():
    if not __debug__:
        raise RuntimeError('Assertions required for this regression')
    parser = argparse.ArgumentParser()
    parser.add_argument('--synthetic', action='store_true')
    synthetic = parser.parse_args().synthetic
    for city in ('uldah', 'gridania', 'limsa'):
        name = city + ('-copperbell' if synthetic else '-copperbell-check')
        options = cp.resolve({cp.SELECTOR: name})
        if synthetic:
            options['OF_DUTY_WIRE'] += ',finder,finder-929'
        with patch.dict(os.environ, options, clear=True), patch.object(df, 'timeout_s', return_value=0):
            queue(*handoff())
        print('PASS', name, '66213 report -> 66214 -> 66196 seq 3, CFC 3 manual confirmation and cleanup',
              'synthetic switches' if synthetic else 'profile')


if __name__ == '__main__':
    main()
