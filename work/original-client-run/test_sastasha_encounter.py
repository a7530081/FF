"""Offline replay of the two missed triggers in session 1797770058. No client, ports or timers."""
import json
import math
import os
import struct
import sys
import threading
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bridge_front as bf
import duty_director as dd
import duty_sastasha as ds
import e3_exp as e3
import event_packets as ep

DOGS = [3988322, 4087814, 4087815, 3988323]
GRATES = {2000405: 3978761, 2000406: 3978770, 2000407: 4064937, 2000408: 4064938}
MADISON, DENN = 4035056, 3978771


def evidence():
    doc = ds.load(4)
    duty = json.loads(Path(ds.DATA, 'cfc-4.json').read_bytes())
    eobjs = {o['eobjBase']: o for o in duty['eventObjects']}
    gimmicks = json.loads(Path(ds.DATA, 'eobj-gimmicks.json').read_bytes())['eobjs']
    loc = json.loads(Path(ds.DATA).parent.joinpath('spawns/encounters/1036.json').read_bytes())
    points = {p['instanceId']: p for g in loc['ambient'] if g['groupKey'] == '1036.ambient.1207.418' for p in g['points']}
    assert set(points) == set(GRATES.values())
    assert eobjs[2000235]['instanceId'] == 3281178 and eobjs[2000235]['boundInstanceId'] == 3656262
    assert doc['houndGate'] == 2000235 and doc['hounds'] == DOGS and doc['gangway2'] == 2000236
    assert doc['ripples']['guards'] == {str(k): v for k, v in GRATES.items()}
    for base, layout in GRATES.items():
        meta = gimmicks[str(base)]
        obj = eobjs[base]
        assert meta['target'] and meta['gimmickAccessor']['type'] == 4 and meta['eventHandler']
        assert obj['tcName'] and obj['boundInstanceId']
        def dist(k):
            return math.dist(points[k]['position'][::2], obj['position'][::2])
        assert min(points, key=dist) == layout and dist(layout) < 3.3
    print('PASS four unique local object/guard pairings and independent gate bindings')


def states():
    doc = ds.load(4)
    for value in ('0', 'true', '1'):
        with patch.dict(os.environ, {'OF_SASTASHA_PRESENCE': value}, clear=True):
            s = ds.Sastasha(doc)
            assert 2000235 not in s.gimmick_bases()
            assert (s.gimmick_bases() & GRATES.keys()) == (GRATES.keys() if value == '1' else set())
            s.mob('engaged', MADISON)
            assert not s.mob('hp', MADISON, 51)
            actions = s.mob('hp', MADISON, 50)
            gate = [('hide', 2000235)] if value == '1' else []
            assert actions == [('log', 2038, [1382, 1205])] + gate + [('release', DOGS)]
            assert not s.mob('hp', MADISON, 41)
            if value == '1':
                assert ('show', 2000235) in s.mob('reset', MADISON)
                assert not s.mob('hp', MADISON, 49)
                s.mob('engaged', MADISON)
                assert actions == s.mob('hp', MADISON, 49)
            assert ('hide', 2000236) in s.mob('dead', MADISON)
            assert not s.mob('hp', MADISON, 10)
            s.mob('engaged', DENN)
            if value != '1':
                assert not s.mob('hp', DENN, 40)
    with patch.dict(os.environ, {'OF_SASTASHA_PRESENCE': '1'}, clear=True):
        for changed in (dict(cfc=5), dict(territory=1048)):
            wrong = ds.Sastasha(dict(doc, **changed))
            assert not (wrong.gimmick_bases() & GRATES.keys())
        s = ds.Sastasha(doc)
        assert not s.mob('hp', DENN, 40)
        s.mob('engaged', DENN)
        assert not s.mob('hp', DENN, 80.1)
        old = None
        for value, count in ((80, 2), (59, 3), (40, 4)):
            acts = s.mob('hp', DENN, value)
            wave, = [a for a in acts if a[0] == 'ripple_later']
            assert acts.count(('log', 2040, [])) == 1
            assert wave[2] == 15 and len(s.active_ripples) == count
            assert not s.mob('hp', DENN, value) and not s.mob('hp', DENN, value + 5)
            if old is not None:
                assert not s.ripple_due(old)
            old = wave[1]
        assert s.ripple_due(old)[-1] == ('guards', list(GRATES.values()))
        assert not s.ripple_due(old) and not s.active_ripples
        s.mob('reset', DENN)
        s.mob('engaged', DENN)
        acts = s.mob('hp', DENN, 39)
        assert len(s.active_ripples) == 4
        (wave,) = [a for a in acts if a[0] == 'ripple_later']
        for base in GRATES:
            assert ('hide', base) in s.cast_done(base)
            assert s.cast_done(base) == [('finish',)]
        assert not s.ripple_due(wave[1])
        s.mob('dead', DENN)
        assert not s.mob('hp', DENN, 10)
        assert not s.mob('reset', DENN)
    print('PASS scope, 50% gate, once per pull, 80/60/40%, skipped phases, stale timers, full and partial seals')


def measured_cadence():
    # Rules ticks for 1797770058. This is an offline replay under the new rules,
    # never evidence that any of these prompts appeared in that live session.
    with patch.dict(os.environ, {'OF_SASTASHA_PRESENCE': '1'}, clear=True):
        s = ds.Sastasha(ds.load())
        s.mob('engaged', DENN)
        timers, waves, joins, alerts = [], [], [], []
        for tick, hp in [(56075, 90), (56373, 79), (56670, 69), (56938, 59), (57128, 50),
                         (57416, 40), (57696, 30), (58012, 20), (58250, 9), (58558, 0)]:
            for due, generation in list(timers):
                if due <= tick:
                    timers.remove((due, generation))
                    for event in s.ripple_due(generation):
                        if event[0] == 'guards':
                            joins.append((due, len(event[1])))
            for event in s.mob('hp' if hp else 'dead', DENN, hp):
                if event == ('log', 2040, []):
                    alerts.append(tick)
                if event[0] == 'ripple_later':
                    timers.append((tick + 60 * event[2], event[1]))
                    waves.append((tick, len(s.active_ripples)))
        assert waves == [(56373, 2), (56938, 3), (57416, 4)]
        assert alerts == [56373, 56938, 57416]
        assert joins == [(58316, 4)] and not s.active_ripples and not timers
        print('PASS prior HP cadence: wave 1 and 2 superseded, 4 guards if no seals, 242 ticks until clear')


def bridge():
    with patch.dict(os.environ, dict(OF_DUTY='1', OF_DUTY_INTRO='1', OF_DUTY_EOBJ_HANDLER='coral',
                                    OF_DUTY_SASTASHA_GATE='1', OF_SASTASHA_PRESENCE='1'), clear=True), \
            patch.object(threading, 'Timer') as timer:
        issued, packets, logs = [], [], []
        b = object.__new__(bf.BridgeConn)
        b.lock = threading.RLock()
        b.player = 0x10000005
        b.c = SimpleNamespace(actor=b.player, ipc=lambda name, payload, opcode=None, src=None: packets.append((name, src)))
        b.a = SimpleNamespace(territory=1036, char_class=7)
        b.L = logs.append
        b.in_world, b.zoning = True, False
        b.free, b.next_id = list(range(1, 200)), 0x40000100
        b.actors, b.party_ids = {}, []
        b.evflow = b.link = None
        b._director_later = lambda *args: None
        st = b.duty_director = dd.DirectorState(4, territory=1036)
        b._dsend(st.init(), 'initialization')
        b._duty_client_trigger(struct.pack('<H', e3.TRIGGER_FINISH_ZONING) + bytes(30))
        s = b.duty_sas

        def row(base):
            return b._sas_entity(base)[1]

        def log_release(**kw):
            if kw['op'] == 'guards':
                assert kw['stage'] == s.ripple_stage
            else:
                assert 'stage' not in kw
            issued.append((kw['op'], kw['layouts'], row(2000235)['shown'], row(2000236)['shown']))

        b.link = SimpleNamespace(send=log_release)

        def mob(lay, ev='hp', pct=100):
            b.r_duty_mob(dict(ev=ev, layout=lay, pct=pct))

        def current():
            return {k for k in GRATES if row(k)['shown']}

        def click(base, incorrect=0):
            aid, obj = b._sas_entity(base)
            b.pos = obj['pos']
            packets.clear()
            assert b._duty_event(766, struct.pack('<IIII', aid, 0, obj['handler'] + incorrect, 0))
            return [k for k, _ in packets]

        def reply():
            handler = b.duty_gimmick_talk[1]
            packets.clear()
            assert b._duty_event(ep.EVENT_RETURN[0][1], struct.pack('<IHBBII', handler, 1, 0, 1, 0, 0))
            return [k for k,_ in packets]

        def later(seconds):
            return [c.args[1] for c in timer.call_args_list if c.args[0] == seconds][-1]

        assert row(2000235)['shown'] and row(2000235)['layout'] == 3281178 and not current()
        assert all(any('wire handler %#x' % row(k)['handler'] in t and str(k) in t for t in logs) for k in GRATES)
        mob(MADISON, 'engaged')
        mob(MADISON, pct=49)
        mob(MADISON, pct=42)
        assert issued == [('release', DOGS, False, True)]
        mob(MADISON, 'dead')
        assert not row(2000236)['shown']
        issued.clear()
        mob(DENN, 'engaged')
        assert click(2000405) == ['EventFinish', 'Conditions']
        mob(DENN, pct=79)
        timeout = later(15)
        assert len(current()) == 2
        one, other = sorted(current())
        assert click(one, 1) == ['EventFinish', 'Conditions']
        assert click(one) == ['EventStart', 'EventPlay']
        b.pos = (0, 0, 0)
        assert reply() == ['EventFinish', 'Conditions'] and current() == {one, other}
        assert click(other) == ['EventStart', 'EventPlay']
        assert 'ActorControlTarget' in reply()
        b.player_native_dead = True
        later(2)()
        b.player_native_dead = False
        assert current() == {one, other} and not b.duty_gimmick_talk
        assert click(one) == ['EventStart', 'EventPlay']
        assert 'ActorControlTarget' in reply()
        finish = later(2)
        finish()
        assert current() == {other} and not b.duty_gimmick_talk
        finish()
        timeout()
        timeout()
        assert not current() and issued == [('guards', [GRATES[other]], False, False)]
        mob(DENN, pct=59)
        assert len(current()) == 3
        old = later(15)
        # A new wave may select the very same grate. A delayed completion may not close it.
        base = min(current())
        assert click(base) == ['EventStart', 'EventPlay']
        assert 'ActorControlTarget' in reply()
        stale = later(2)
        mob(DENN, pct=39)
        newest = later(15)
        old()
        stale()
        assert len(current()) == 4 and not b.duty_gimmick_talk
        mob(DENN, 'reset')
        assert not current()
        mob(DENN, 'engaged')
        mob(DENN, pct=79)
        retry = later(15)
        newest()
        assert len(current()) == 2 and len(issued) == 1
        b.zoning = True
        retry()
        b.zoning = False
        assert len(issued) == 1
        mob(DENN, 'dead')
        retry()
        assert not current() and len(issued) == 1
        assert not s.active_ripples
        print('PASS live bridge sequence, door before release, current handler, stale completion, timeout once, death cleanup')


if __name__ == '__main__':
    evidence()
    states()
    measured_cadence()
    bridge()
