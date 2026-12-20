"""Offline Tam-Tara handoff. Synthetic quest receipts, area changes and queue results only."""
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
from test_sastasha_quest import DATA, entry, flow, scenes
from test_tamtara_quest import guide


def request(f, q, site, scene, action, seq=None):
    assert scenes(f.on_talk((1 << 32) | site, q)) == [scene]
    op, = f.on_scene_return(q, scene, 0, [1, 0, 0]).rules
    assert op['op'] == action and op['questId'] == q, op
    result = dict(type='quest-result', ctx=op['ctx'], questId=q, op=action,
                  accepted=True, slot=0, entry=entry(seq, q) if seq else None,
                  updated=[], cleared=not seq, completeFlag=not seq)
    return result


def report(f, q, site, scene):
    r = request(f, q, site, scene, 'complete')
    f.on_rules(dict(r, accepted=False, reason='refused', cleared=False, completeFlag=False))
    assert not f.open and f.mirror.active[q]['seq'] == 255 and q not in f.mirror.completed
    r = request(f, q, site, scene, 'complete')
    f.on_rules(r)
    assert not f.open and q in f.mirror.completed and q not in f.mirror.active


def handoff(city):
    f = flow(128, 255, (66209 if city == 'uldah' else 66210,), 16)
    assert not scenes(f.on_talk((1 << 32) | 1673081, 66212))
    report(f, 65781, 1673081, 21)
    r = request(f, 66212, 1673081, 0, 'accept', 255)
    assert not scenes(f.on_rules(r)) and not f.open
    assert f.mirror.active[66212]['seq'] == 255
    f.table = ev.NpcTable.load(DATA / 'npcs/132.json')
    assert not scenes(f.on_talk((1 << 32) | 1140490, 66213))
    report(f, 66212, 1140490, 1)
    r = request(f, 66213, 1140490, 0, 'accept', 1)
    assert scenes(f.on_rules(r)) == [1]
    assert not f.on_scene_return(66213, 1, 0, [0, 0]).rules and not f.open
    f.table = ev.NpcTable.load(DATA / 'npcs/148.json')
    assert not guide(f)
    r = request(f, 66213, 4084697, 2, 'talk', 2)
    f.on_rules(r)
    assert f.mirror.active[66213]['seq'] == 2
    assert not guide(f, handler=1900548) and not guide(f, site=4374470)
    action, = guide(f)
    assert action == dict(type='trial-duty-guide', cfc=2)
    return f, action['cfc']


def queue(f, cfc):
    b = kit.bridge(148)
    b.evflow, b.evmirror = f, f.mirror
    tokens = set(os.environ['OF_DUTY_WIRE'].split(','))
    assert {'finder', 'finder-929'} <= tokens and 'finder-auto' not in tokens
    ready = dict(type='duty-result', ctx=df.FINDER_CTX, op='register', accepted=True,
                 action='ready', cfc=cfc, territory=1037)
    assert not df.register_guide(b, cfc, tokens | {'finder-auto'})
    for choice in ('decline', 'leave', 'disconnect', 'confirm'):
        start = len(b.link.msgs)
        with b.lock:
            assert df.register_guide(b, cfc, tokens)
            assert not df.register_guide(b, cfc, tokens)
            assert b.link.msgs[start:] == [dict(type='duty-op', op='register', ctx=df.FINDER_CTX, cfc=2)]
            df.on_result(b, dict(ready, cfc=4, territory=1036), tokens)
            assert df.state(b) == df.REGISTERING
            df.on_result(b, ready, tokens)
            assert df.state(b) == df.READY
        assert not df.on_client(b, 929, bytes(8), tokens - {'finder-929'})
        assert not df.on_client(b, 929, bytes([2]) + bytes(7), tokens)
        assert len(b.link.msgs) == start + 1 and df.state(b) == df.READY
        if choice == 'leave':
            with b.lock:
                df.on_zone(b, dict(territory=132))
        elif choice == 'disconnect':
            df.on_close(b)
        else:
            reply = bytes([int(choice == 'decline')]) + bytes(7)
            assert df.on_client(b, 929, reply, tokens)
            assert not df.on_client(b, 929, reply, tokens)
        expected = 'commence' if choice == 'confirm' else 'withdraw'
        assert b.link.msgs[start+1:] == [dict(type='duty-op', op='commence', ctx=df.FINDER_CTX, answer=expected)]
        if choice == 'confirm':
            assert df.state(b) == df.COMMENCING
            with b.lock:
                df.on_result(b, dict(ready, op='commence', action='enter'), tokens)
                assert df.state(b) == df.ENTERING
                df.on_zone(b, dict(_initZone=1037, territory=1037))
        assert df.state(b) == df.IDLE and b.duty_finder is None
        assert f.mirror.active[66213]['seq'] == 2 and 66213 not in f.mirror.completed


def main():
    if not __debug__:
        raise RuntimeError('Assertions required for this regression')
    parser = argparse.ArgumentParser()
    parser.add_argument('--synthetic', action='store_true')
    synthetic = parser.parse_args().synthetic
    for city in ('uldah', 'gridania', 'limsa'):
        name = city + ('-tamtara' if synthetic else '-tamtara-check')
        options = cp.resolve({cp.SELECTOR: name})
        if synthetic:
            options['OF_DUTY_WIRE'] += ',finder,finder-929'
        with patch.dict(os.environ, options, clear=True), patch.object(df, 'timeout_s', return_value=0):
            queue(*handoff(city))
        print('PASS', name, '65781 report -> 66212 -> 66213, CFC 2 manual confirmation and finder cleanup',
              'synthetic switches' if synthetic else 'profile')


if __name__ == '__main__':
    main()
