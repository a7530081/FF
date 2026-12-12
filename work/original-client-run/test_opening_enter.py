"""E26-enter engineering checks (work/e26/specs/opening-talk-diagnosis.md F0-F3). No sockets, no client, no rules host: bridge_front.BridgeConn
methods run on a fake connection (the shape of test_opening_exit.py / test_world_e19.py). Nothing here proves client behaviour; the live
steps are work/e26/live/enter.md.

Covered:
1. off identity: OF_OPENING_ENTER=off (and unknown values) answers a client 506 with the old arg-0 bytes (packets and notes),
   for the Ul'dah Opening handler 0x130003 and for a non-opening handler, on the EventFlow path and on the no-flow safety net.
   E26-live2: unset or empty is now mode arg (MEASURED-live 2026-12-12); clear() below therefore sets an explicit 'off'.
2. mode arg (explicit and the unset default): EventStart and EventFinish carry arg = 182 (MEASURED-live territory id).
3. mode scene40 / scene0: EventStart + EventPlay, EventFinish (arg 182) only after the last return; scene 0 chains to scene 1.
4. TEST AID verbs `travel openmode <v>` and `travel rezone` (control file path BridgeConn.command).
5. zone-line rescue (OF_ZONELINE_RESCUE=1): timer path, refusal path, cancel on zone_change, loop guard; unset = no timer armed.
Run: python -B test_opening_enter.py (the suite runner does)."""
import argparse
import os
import struct
import subprocess
import sys
import threading
import time
import types

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
NEW = ('OF_OPENING_ENTER', 'OF_OPENING_SEQ', 'OF_OPENING_SCENE1_FLAGS', 'OF_ZONELINE_RESCUE', 'OF_ZONELINE_RESCUE_S', 'OF_ZONELINE_RESCUE_MODE')
SWITCHES = NEW + ('OF_OPENING_EXIT', 'OF_OPENING', 'OF_QUEST_INTRO', 'OF_SCENES_NEW', 'OF_QUEST_SCENE_FLAGS', 'OF_QUEST_CUTSCENE_FLAGS',
                  'OF_QUEST_INTRO_FADE_FLAGS', 'OF_QUEST_INTRO_TRADE_AID', 'OF_QUEST_ALLOW_HANDOVER', 'OF_QUEST_TRIAL', 'OF_SCENE_PROBE',
                  'OF_QUEST_RANGE', 'OF_QUEST_RANGE_FALLBACK', 'OF_ROOM_WARP', 'OF_QUEST_EOBJ', 'OF_FLIGHT', 'OF_DIVE', 'OF_PILLION', 'OF_WEATHER')
for k in SWITCHES:
    os.environ.pop(k, None)

import bridge_front as bf         # noqa: E402
import event_flow as evf          # noqa: E402
import event_packets as ep        # noqa: E402

R = []


def check(name, ok, info=''):
    R.append(bool(ok))
    print(('PASS ' if ok else 'FAIL ') + name + ((' :: ' + str(info)) if info and not ok else ''))


def clear():
    for k in NEW:
        os.environ.pop(k, None)
    os.environ['OF_OPENING_ENTER'] = 'off'     # E26-live2: unset = arg now; the off-identity checks below need the explicit old answer


class FakeConn:
    actor = 0x10000005

    def __init__(self):
        self.sent = []
        self.stage = 'spawned'
        self.zs = types.SimpleNamespace(chara={'level': 1, 'hp': 1000, 'pos': (0.0, 0.0, 0.0), 'rot': 0.0})

    def ipc(self, name, payload, opcode=None, src=None):
        self.sent.append((name, opcode, bytes(payload), src))


class FakeLink:
    def __init__(self):
        self.msgs = []
        self.conn = None

    def send(self, **m):
        self.msgs.append(m)


PLAYER = 0x10000005
OPENING = 0x130003
OTHER = 0x80034          # a non-opening handler (director family), only to show the 0x13 test
P506 = bytes.fromhex('0300130000000000')      # MEASURED log1:265 (play-1797085638-front.log)


def p506(handler):
    return struct.pack('<I', handler) + bytes(4)


def state(job=7, completed=()):
    return dict(type='quest-state', active=[], completed=list(completed), attuned=[], level=1, jobId=job)


def bridge(territory=182, flow=True):
    b = object.__new__(bf.BridgeConn)
    b.c = FakeConn(); b.lock = threading.RLock(); b.logs = []; b.L = b.logs.append
    b.link = FakeLink(); b.link.conn = b
    b.a = argparse.Namespace(territory=territory, e3_load=set(), e3_move=False, weather=2, char_class=1, e3_party='none')
    b.free = list(range(1, 200)); b.next_id = 0x40000001; b.pos = (40.211, 4.0, -151.389); b.rot = 0.5
    b.in_world = True; b.zoning = False; b.evflow = None; b.evmirror = None; b.player = PLAYER
    b.actors = {}; b.party_ids = []; b.pending = []; b.status_lists = {}; b.status_sent = {}; b.player_mp = 10000
    b.send = lambda name, payload, src=None: b.c.sent.append((name, None, bytes(payload), src))
    b.clear_party_rows = lambda: None
    if flow:
        b.r_quest_state(state())
    b.c.sent.clear(); b.link.msgs.clear(); b.logs.clear()
    return b


def sent(b):
    return [(n, o, p) for n, o, p, _ in b.c.sent]


def names(b):
    return [x[0] for x in b.c.sent]


def first(b, name):
    return next(p for n, o, p, _ in b.c.sent if n == name)


def all_of(b, name):
    return [p for n, o, p, _ in b.c.sent if n == name]


def fin(payload):
    h, t, r, a = struct.unpack_from('<IBBxxI', payload, 0)
    return dict(handler=h, type=t, result=r, arg=a)


def ret(b, handler, scene, params=(), status=0):
    op = 710 if len(params) <= 2 else 486
    b._events_client(op, ep.encode_client(op, (handler, scene, status, list(params))))


def expected_off(handler, target=PLAYER):
    """Literal expectation (not a call of the code under test): log1:267-272 shape, arg 0, result 1."""
    return ([('EventStart',) + ep.event_start(target, handler, 15, 0, 0), ('EventFinish',) + ep.event_finish(handler, 15, 1, 0)],
            ['unhandled-event handler %#x kind EnterTerritory? type 15 target %#x: started and finished at once' % (handler, target)])


def step_tuple(st):
    return ([(n, o, p) for n, o, p in st.packets], list(st.notes), list(st.finished), list(st.rules), list(st.travel))


# ---- the committed event_flow.py (git show HEAD, read-only) for a direct before/after comparison
OLD = None
try:
    src = subprocess.run(['git', 'show', 'HEAD:work/original-client-run/event_flow.py'], cwd=ROOT, capture_output=True, timeout=120)
    if src.returncode == 0 and b'def unhandled_start_step(d, player_id=0):' in src.stdout:
        OLD = types.ModuleType('event_flow_head')
        OLD.__file__ = os.path.join(HERE, 'event_flow.py')
        exec(compile(src.stdout.decode('utf-8'), 'event_flow.py@HEAD', 'exec'), OLD.__dict__)
except Exception as e:     # git missing: the literal expectations below still run
    print('NOTE committed event_flow.py not loaded (%r): literal expectations only' % (e,))
if OLD is None:
    print('NOTE committed event_flow.py has no pre-E26-enter unhandled_start_step (already committed?): literal expectations only')

# ============================================================================================== 1. off identity
D_OPEN = ep.decode_client(506, P506)
D_OTHER = ep.decode_client(506, p506(OTHER))
check('the MEASURED 506 bytes decode to EnterTerritory? handler 0x130003', D_OPEN == dict(kind='EnterTerritory?', handler=OPENING), D_OPEN)
for val in (None, 'off', '1', 'on', 'Scene40x'):     # None = clear()'s explicit 'off' (unset is arg since E26-live2)
    clear()
    if val is not None:
        os.environ['OF_OPENING_ENTER'] = val
    for h, d in ((OPENING, D_OPEN), (OTHER, D_OTHER)):
        pk_, nt = expected_off(h)
        for terr in (0, 182):
            st = evf.unhandled_start_step(d, PLAYER, terr)
            ok = [(n, o, p) for n, o, p in st.packets] == pk_ and st.notes == nt and st.finished == [h]
            if OLD is not None:
                ok = ok and step_tuple(st) == step_tuple(OLD.unhandled_start_step(d, PLAYER))
            check('off identity (OF_OPENING_ENTER=%r): unhandled_start_step(%#x, territory %d) = arg-0 start+finish and the old note%s' % (
                val, h, terr, ' = committed code' if OLD is not None else ''), ok, step_tuple(st))
clear()
os.environ.pop('OF_OPENING_ENTER')
_unset = evf.opening_enter_mode()
check('opening_enter_mode: unset/empty -> arg (E26-live2 default), unknown -> off; the four modes are read per call',
      [_unset] + [(os.environ.__setitem__('OF_OPENING_ENTER', v), evf.opening_enter_mode())[1] for v in ('off', 'arg', 'scene40', 'scene0', 'SCENE0', 'x', '', '  ')]
      == ['arg', 'off', 'arg', 'scene40', 'scene0', 'scene0', 'off', 'arg', 'arg'])
clear()

# EventFlow path (flow built for 182 through r_quest_state), with OLD.EventFlow.on_client on the same state as a comparison
b = bridge(182)
check('a flow is built for territory 182 and knows the player', b.evflow is not None and b.evflow.player_id == PLAYER and int(b.evflow.table.territory) == 182)
for h in (OPENING, OTHER):
    clear()
    pk_, nt = expected_off(h)
    fl = b.evflow
    st = fl.on_client(506, p506(h))
    ok = [(n, o, p) for n, o, p in st.packets] == pk_ and st.notes == nt and not fl.open
    if OLD is not None:
        old = object.__new__(OLD.EventFlow); old.__dict__.update(fl.__dict__); old.open = {}
        ok = ok and step_tuple(st) == step_tuple(old.on_client(506, p506(h)))
    check('off identity: EventFlow.on_client(506 handler %#x) with the variable unset = today\'s step%s' % (h, ' (= committed EventFlow)' if OLD else ''), ok, step_tuple(st))
    # repeated start on an open handler: the committed path (finish result 0, then the pair) is unchanged too
    s = evf.Session('Opening', h, PLAYER, ev_type=15); fl.open[h] = s
    st = fl.on_client(506, p506(h))
    ok = [n for n, o, p in st.packets] == ['EventFinish', 'EventStart', 'EventFinish'] and fin(st.packets[0][2])['result'] == 0 and not fl.open
    if OLD is not None:
        old = object.__new__(OLD.EventFlow); old.__dict__.update(fl.__dict__); old.open = {h: evf.Session('Opening', h, PLAYER, ev_type=15)}
        ok = ok and step_tuple(st) == step_tuple(old.on_client(506, p506(h)))
    check('off identity: a 506 on an already open handler %#x closes it (result 0) and answers as before' % h, ok, step_tuple(st))

# real BridgeConn: packets on the wire and log lines, flow path and no-flow safety net
for flow in (True, False):
    clear()
    b = bridge(182, flow=flow)
    b._events_client(506, P506)
    pk_, nt = expected_off(OPENING)
    check('off identity (BridgeConn, %s): 506 -> EventStart, EventFinish (arg 0), Conditions 792; EVENTS note unchanged; no E26-enter line' % (
        'flow path' if flow else 'no-flow safety net'),
          sent(b)[:2] == pk_ and names(b) == ['EventStart', 'EventFinish', 'Conditions'] and ('EVENTS ' + nt[0]) in b.logs
          and not any('opening-enter' in x or 'ZONELINE' in x for x in b.logs), (names(b), b.logs))

# ============================================================================================== 2. mode arg
os.environ['OF_OPENING_ENTER'] = 'arg'
for flow in (True, False):
    b = bridge(182, flow=flow)
    b._events_client(506, P506)
    s_ = ep.decode_event_start(first(b, 'EventStart')); f_ = fin(first(b, 'EventFinish'))
    check('mode arg (%s): EventStart{player, 0x130003, type 15, flags 0, arg 182} + EventFinish{0x130003, 15, result 1, arg 182} + 792, at once' % (
        'flow' if flow else 'no flow'),
          names(b) == ['EventStart', 'EventFinish', 'Conditions'] and s_ == dict(target=PLAYER, handler=OPENING, type=15, flags=0, arg=182)
          and f_ == dict(handler=OPENING, type=15, result=1, arg=182) and '030013000f010000b6000000' in first(b, 'EventFinish').hex()
          and 'EVENTS opening-enter mode arg: arg 182 (MEASURED-live territory id)' in b.logs, (names(b), s_, f_, b.logs))
for unset in (True, False):
    for flow in (True, False):
        if unset:
            os.environ.pop('OF_OPENING_ENTER', None)
        else:
            os.environ['OF_OPENING_ENTER'] = ''
        b = bridge(182, flow=flow)
        b._events_client(506, P506)
        s_ = ep.decode_event_start(first(b, 'EventStart')); f_ = fin(first(b, 'EventFinish'))
        check('E26-live2 default (OF_OPENING_ENTER %s, %s): 506 answered with arg 182 on EventStart and EventFinish' % (
            'unset' if unset else "''", 'flow' if flow else 'no flow'),
              names(b) == ['EventStart', 'EventFinish', 'Conditions'] and s_['arg'] == 182 and f_ == dict(handler=OPENING, type=15, result=1, arg=182)
              and 'EVENTS opening-enter mode arg: arg 182 (MEASURED-live territory id)' in b.logs, (names(b), s_, f_, b.logs))
os.environ['OF_OPENING_ENTER'] = 'arg'
b = bridge(182)
b._events_client(506, p506(OTHER))
check('mode arg: a non-opening EnterTerritory handler gets arg 182 too (F1 applies to every EnterTerritory start)',
      fin(first(b, 'EventFinish'))['arg'] == 182 and ep.decode_event_start(first(b, 'EventStart'))['arg'] == 182)
st = evf.unhandled_start_step(D_OPEN, PLAYER)
check('mode arg without a territory (old call shape) keeps arg 0 and adds no note', fin(st.packets[1][2])['arg'] == 0 and len(st.notes) == 1)
b = bridge(182)
b._events_client(766, struct.pack('<QII', PLAYER, 0x50022, 0))
check('mode arg leaves a Talk 766 alone (no opening-enter note)', not any('opening-enter' in x for x in b.logs))
clear()

# ============================================================================================== 3. scene modes
os.environ['OF_OPENING_ENTER'] = 'scene40'
b = bridge(182)
b._events_client(506, P506)
s_ = ep.decode_event_start(first(b, 'EventStart')); pl = ep.decode_event_play(first(b, 'EventPlay'))
check('scene40: EventStart{type 15, arg 182} + EventPlay{0x130003 scene 40 flags 0 params [0]} in one step; no EventFinish, no 792; the event stays open',
      names(b) == ['EventStart', 'EventPlay'] and s_ == dict(target=PLAYER, handler=OPENING, type=15, flags=0, arg=182)
      and pl == dict(target=PLAYER, handler=OPENING, scene=40, flags=0, params=[0]) and OPENING in b.evflow.open
      and any(x.startswith('EVENTS opening-enter mode scene40: handler 0x130003') and 'INFERRED' in x for x in b.logs), (names(b), pl, b.logs))
ret(b, OPENING, 40, [])
check('scene40: the client return (710) of scene 40 brings EventFinish{arg 182, result 1} and then the 792 release',
      names(b) == ['EventStart', 'EventPlay', 'EventFinish', 'Conditions'] and fin(first(b, 'EventFinish')) == dict(handler=OPENING, type=15, result=1, arg=182)
      and not b.evflow.open, names(b))
os.environ['OF_OPENING_SEQ'] = '2'
b = bridge(182); b._events_client(506, P506)
check('scene40: OF_OPENING_SEQ=2 -> params [2]', ep.decode_event_play(first(b, 'EventPlay'))['params'] == [2])
os.environ.pop('OF_OPENING_SEQ')
b = bridge(182); b._events_client(506, P506); ret(b, OPENING, 40, [], status=0x35)
check('scene40: an aborted return (status 0x35) finishes with result 0', fin(first(b, 'EventFinish'))['result'] == 0 and not b.evflow.open)
b = bridge(182); b._events_client(506, P506); b._events_client(506, P506)
check('scene40: a second 506 while the scene is open finishes the old session (result 0) and starts again',
      names(b) == ['EventStart', 'EventPlay', 'EventFinish', 'EventStart', 'EventPlay'] and fin(first(b, 'EventFinish'))['result'] == 0 and OPENING in b.evflow.open, names(b))
b = bridge(182); b._events_client(506, p506(OTHER))
check('scene40: a non-opening handler (not 0x13xxxx) falls through to the arg-only answer (start+finish, arg 182)',
      names(b) == ['EventStart', 'EventFinish', 'Conditions'] and fin(first(b, 'EventFinish'))['arg'] == 182, names(b))
b = bridge(182, flow=False); b._events_client(506, P506)
check('scene40 with no event flow yet: arg-only answer and an explicit "not applied" line (known gap)',
      names(b) == ['EventStart', 'EventFinish', 'Conditions'] and fin(first(b, 'EventFinish'))['arg'] == 182
      and 'EVENTS opening-enter scene mode scene40 not applied: no event flow yet (arg-only answer)' in b.logs, (names(b), b.logs))
b = bridge(182); b._events_client(506, P506)
b.command('travel evfinish', 'control')
check('scene40: `travel evfinish` (existing escape) closes the open opening event with arg 182',
      fin(all_of(b, 'EventFinish')[-1]) == dict(handler=OPENING, type=15, result=1, arg=182) and not b.evflow.open, names(b))

os.environ['OF_OPENING_ENTER'] = 'scene0'
b = bridge(182); b._events_client(506, P506)
pl0 = ep.decode_event_play(first(b, 'EventPlay'))
check('scene0: EventStart{arg 182} + EventPlay scene 0 flags 0x4BAC05 params [0]', names(b) == ['EventStart', 'EventPlay'] and
      pl0 == dict(target=PLAYER, handler=OPENING, scene=0, flags=0x4BAC05, params=[0]) and ep.decode_event_start(first(b, 'EventStart'))['arg'] == 182, (names(b), pl0))
ret(b, OPENING, 0, [])
pl1 = ep.decode_event_play(all_of(b, 'EventPlay')[-1])
check('scene0: the return of scene 0 plays scene 1 (flags 0, no params), still no EventFinish',
      names(b) == ['EventStart', 'EventPlay', 'EventPlay'] and pl1 == dict(target=PLAYER, handler=OPENING, scene=1, flags=0, params=[]) and OPENING in b.evflow.open, names(b))
ret(b, OPENING, 1, [])
check('scene0: the return of scene 1 brings EventFinish{arg 182} + 792',
      names(b) == ['EventStart', 'EventPlay', 'EventPlay', 'EventFinish', 'Conditions'] and fin(first(b, 'EventFinish'))['arg'] == 182 and not b.evflow.open, names(b))
os.environ['OF_OPENING_SCENE1_FLAGS'] = '0x2001'
b = bridge(182); b._events_client(506, P506); ret(b, OPENING, 0, [])
check('scene0: OF_OPENING_SCENE1_FLAGS=0x2001 -> scene 1 flags 0x2001', ep.decode_event_play(all_of(b, 'EventPlay')[-1])['flags'] == 0x2001)
os.environ.pop('OF_OPENING_SCENE1_FLAGS')
b = bridge(182); b._events_client(506, P506); ret(b, OPENING, 1, [])
check('scene0: a return for the wrong scene aborts (result 0, as every session does)', fin(first(b, 'EventFinish'))['result'] == 0 and not b.evflow.open)
clear()

# ============================================================================================== 4. TEST AID verbs
b = bridge(182)
b.command('travel openmode scene40', 'control')
m1 = os.environ.get('OF_OPENING_ENTER')
b.command('travel openmode bogus', 'control')
m2 = os.environ.get('OF_OPENING_ENTER')
b.command('travel openmode', 'control')
b.command('travel openmode off', 'control')
m3 = os.environ.get('OF_OPENING_ENTER')
check('travel openmode <v>: sets OF_OPENING_ENTER, logs TRAVEL TESTAID openmode; a bad or missing value logs the usage and changes nothing; nothing goes to the rules',
      m1 == 'scene40' and m2 == 'scene40' and m3 == 'off' and 'TRAVEL TESTAID openmode scene40 (OF_OPENING_ENTER, read at the next client 506)' in b.logs
      and sum('TRAVEL TESTAID openmode usage' in x for x in b.logs) == 2 and not b.link.msgs and not b.c.sent, (b.logs, b.link.msgs))
b._events_client(506, P506)
check('travel openmode off -> the next 506 is answered exactly as today', sent(b)[:2] == expected_off(OPENING)[0] and names(b) == ['EventStart', 'EventFinish', 'Conditions'])
clear()
b = bridge(182)
b.link = None        # the verb needs neither the travel lane nor the rules link
b.command('travel openmode arg', 'control')
check('travel openmode works without a rules link', os.environ.get('OF_OPENING_ENTER') == 'arg' and any('TRAVEL TESTAID openmode arg' in x for x in b.logs), b.logs)
clear()

b = bridge(182)
b.pos = (40.211, 4.0, -151.389); b.rot = 0.5
b.command('travel rezone', 'control')
pz = [p for n, o, p, _ in b.c.sent if n == 'PrepareZoning']; iz = [p for n, o, p, _ in b.c.sent if n == 'InitZone']
check('travel rezone: PrepareZoning + InitZone for the same territory 182 at the current point, facing unchanged; logged as TEST AID; state reset for the zone-in',
      len(pz) == 1 and len(iz) == 1 and b.a.territory == 182 and b.zoning and not b.in_world and b.evflow is None and b.c.zs.chara['pos'] == (40.211, 4.0, -151.389)
      and abs(b.rot - 0.5) < 1e-9 and 'TRAVEL TESTAID rezone' in b.logs and any(x.startswith('REZONE same territory 182 at (40.211, 4.0, -151.389) rot 0.500 (TESTAID travel rezone)') for x in b.logs)
      and any(x.startswith('ZONE change -> 182') for x in b.logs) and not any('ZONELINE' in x for x in b.logs), (names(b), b.logs))
import zone_c as zc    # noqa: E402
check('travel rezone: the InitZone names territory 182 (same builder as every zone change)', iz and iz[0] == zc.p_init_zone(182, b.weather_sent[1], (40.211, 4.0, -151.389), 0))
check('travel rezone: OF_ZONELINE_RESCUE unset -> no rescue state was created', not any(k.startswith('zj_') for k in b.__dict__), [k for k in b.__dict__ if k.startswith('zj_')])

# ============================================================================================== 5. zone-line rescue
EXIT = 2377078
P_EXIT = (30.0, 4.0, -170.0)


def walk(b, n=30):
    """UpdatePosition samples toward the exit: 1.5 y apart along z, ending at the 527 point."""
    for i in range(n, -1, -1):
        b._zoneline_pos(dict(src='move', pos=(P_EXIT[0], P_EXIT[1], P_EXIT[2] + 1.5 * i), rot=0.0))


def wait_for(pred, secs=5.0):
    end = time.monotonic() + secs
    while not pred() and time.monotonic() < end:
        time.sleep(0.02)
    return pred()


bsrc = open(os.path.join(HERE, 'bridge_front.py'), encoding='utf-8').read()
check('on_client_ipc hooks: the ring and the 527 arm run only behind zoneline_rescue_on(); the zonejump message to the rules is unchanged',
      "        if pos and zoneline_rescue_on():\n            self._zoneline_pos(pos)" in bsrc
      and "            if zj and zoneline_rescue_on():\n                self._zoneline_arm(zj)" in bsrc
      and "            elif zj and self.link:\n                self.link.send(type='zonejump', exitId=zj[0])" in bsrc)
check('zoneline_rescue_on: only OF_ZONELINE_RESCUE=1', [(os.environ.__setitem__('OF_ZONELINE_RESCUE', v), bf.zoneline_rescue_on())[1] for v in ('1', '0', 'yes', '')] == [True, False, False, False])
clear()

# unset: zone change and refusal change nothing
b = bridge(130, flow=False)
b.zone_change(dict(territory=130, x=1.0, y=2.0, z=3.0, rot=0.0))
log_off = list(b.logs)
b2 = bridge(130, flow=False)
b2.r_travel_result(dict(type='travel-result', op='zone-line', accepted=False, reason='opening', ctx=None))
check('rescue unset: zone_change logs no ZONELINE line and creates no rescue state; a refused zone-line result sends nothing new',
      not any('ZONELINE' in x for x in log_off) and not any(k.startswith('zj_') for k in b.__dict__) and not b2.c.sent and not any('ZONELINE' in x for x in b2.logs), (log_off, b2.logs, b2.c.sent))

# timer path
os.environ['OF_ZONELINE_RESCUE'] = '1'; os.environ['OF_ZONELINE_RESCUE_S'] = '0.2'
b = bridge(130, flow=False)
b.rot = 0.25
walk(b)
b._zoneline_arm((EXIT, P_EXIT))
armed = b.__dict__.get('zj_timer') is not None and b.zj_timer.daemon and b.zj_pending[1] == EXIT
ok = wait_for(lambda: any(x.startswith('ZONELINE rescue rezone exit %d: no answer after 0.2 s' % EXIT) for x in b.logs))
pos = b.c.zs.chara['pos']
check('rescue timer (0.2 s): armed as a daemon timer; with no zone change the front logs ZONELINE rescue rezone and reloads 130 with PrepareZoning + InitZone',
      armed and ok and names(b).count('PrepareZoning') == 1 and names(b).count('InitZone') == 1 and b.a.territory == 130 and b.zoning, (names(b), b.logs))
import math    # noqa: E402
check('rescue timer: the pull-back point is the last ring sample >= 12 y from the 527 point (here 12.0 y back), facing reversed',
      abs(math.dist(pos, P_EXIT) - 12.0) < 1e-6 and abs(abs(b.rot - 0.25) - math.pi) < 1e-9 and -math.pi <= b.rot <= math.pi, (pos, b.rot))
check('rescue timer: one rescue only (nothing pending afterwards; the zone_change it caused logged no cancel)',
      b.__dict__.get('zj_pending') is None and b.__dict__.get('zj_timer') is None and sum(x.startswith('ZONELINE rescue rezone') for x in b.logs) == 1
      and not any('rescue cancelled' in x for x in b.logs), b.logs)

# cancel on zone_change
b = bridge(130, flow=False)
b._zoneline_arm((EXIT, P_EXIT))
tm = b.zj_timer
b.zone_change(dict(territory=131, x=1.0, y=2.0, z=3.0, rot=0.0))
time.sleep(0.4)
check('rescue: a zone change before the timer cancels it (logged), and no rescue fires afterwards',
      tm.finished.is_set() and b.__dict__.get('zj_pending') is None and 'ZONELINE exit %d: rescue cancelled (zone change)' % EXIT in b.logs
      and not any(x.startswith('ZONELINE rescue ') for x in b.logs) and names(b).count('PrepareZoning') == 1, b.logs)

# refusal path (rules zone-line refused, e.g. TravelHost opening refusal)
os.environ['OF_ZONELINE_RESCUE_S'] = '30'
b = bridge(182, flow=False)
walk(b)
b._zoneline_arm((EXIT, P_EXIT))
b.r_travel_result(dict(type='travel-result', op='zone-line', accepted=False, reason='opening: zone-line refused', ctx=None))
check('rescue refusal: a refused zone-line result rescues at once (no 30 s wait): ZONELINE rescue rezone ... refused, PrepareZoning + InitZone into 182',
      any(x.startswith('ZONELINE rescue rezone exit %d: refused: opening: zone-line refused' % EXIT) for x in b.logs)
      and names(b).count('PrepareZoning') == 1 and b.__dict__.get('zj_timer') is None and b.a.territory == 182, (names(b), b.logs))
b = bridge(182, flow=False)
b.r_travel_result(dict(type='travel-result', op='zone-line', accepted=False, reason='x', ctx=None))
check('rescue refusal: with no client 527 waiting (e.g. a rules-side test aid) a refusal does nothing', not b.c.sent and not any('ZONELINE' in x for x in b.logs), b.logs)
b = bridge(182, flow=False)
b._zoneline_arm((EXIT, P_EXIT))
b.r_travel_result(dict(type='travel-result', op='zone-line', accepted=True, ctx=None))
check('rescue: an accepted zone-line result does not rescue (the zone change that follows cancels the timer)',
      not any(x.startswith('ZONELINE rescue ') for x in b.logs) and b.__dict__.get('zj_pending') is not None)
b._zoneline_cancel('test end')

# loop guard: the same exit refused again and again
b = bridge(182, flow=False)
for i in range(5):
    b.in_world = True; b.zoning = False
    b._zoneline_arm((EXIT, P_EXIT))
    b.r_travel_result(dict(type='travel-result', op='zone-line', accepted=False, reason='again', ctx=None))
check('rescue loop guard: at most %d rescues in a row for one exit, then a stop line and nothing sent' % bf.BridgeConn.ZONELINE_RESCUE_LIMIT,
      names(b).count('PrepareZoning') == bf.BridgeConn.ZONELINE_RESCUE_LIMIT and sum(x.startswith('ZONELINE rescue stopped exit %d' % EXIT) for x in b.logs) == 2, b.logs)

# release mode (R1) and its escalation
os.environ['OF_ZONELINE_RESCUE_MODE'] = 'release'
b = bridge(182, flow=False)
walk(b)
b._zoneline_arm((EXIT, P_EXIT))
b.r_travel_result(dict(type='travel-result', op='zone-line', accepted=False, reason='r1', ctx=None))
first_names = names(b)
b._zoneline_pos(dict(src='ping', pos=P_EXIT, rot=0.0))      # pings do not count as moving again
t_ok = wait_for(lambda: any('no UpdatePosition within 3 s after the release (escalated)' in x for x in b.logs), 5.0)
check('rescue release: 792 + ActorSetPos to the pull-back point + ACS 203 refusal line; after 3 s without UpdatePosition (pings ignored) it escalates to the rezone',
      first_names == ['Conditions', 'ActorSetPos', 'ActorControlSelf'] and t_ok and names(b).count('PrepareZoning') == 1, (first_names, b.logs))
b = bridge(182, flow=False)
walk(b)
b._zoneline_arm((EXIT, P_EXIT))
b.r_travel_result(dict(type='travel-result', op='zone-line', accepted=False, reason='r1', ctx=None))
time.sleep(0.05)
b._zoneline_pos(dict(src='move', pos=(0.0, 0.0, 0.0), rot=0.0))
wait_for(lambda: any('UpdatePosition resumed' in x for x in b.logs), 5.0)
check('rescue release: UpdatePosition after the release -> no escalation', any('UpdatePosition resumed, no escalation' in x for x in b.logs)
      and 'PrepareZoning' not in names(b), b.logs)
clear()

# ---- review additions
# the ring never crosses a territory change
os.environ['OF_ZONELINE_RESCUE'] = '1'; os.environ['OF_ZONELINE_RESCUE_S'] = '30'
b = bridge(130, flow=False)
walk(b)
b.zone_change(dict(territory=131, x=5.0, y=6.0, z=7.0, rot=0.0))
b.in_world = True; b.zoning = False
b._zoneline_arm((EXIT, (5.0, 6.0, 8.0)))
b.r_travel_result(dict(type='travel-result', op='zone-line', accepted=False, reason='x', ctx=None))
check('rescue: the 130 samples are dropped at the zone change; a rescue in 131 uses the 131 point, never a 130 sample',
      b.c.zs.chara['pos'] == (5.0, 6.0, 7.0) and any('no sample: current position' in x for x in b.logs) and b.a.territory == 131, (b.c.zs.chara['pos'], b.logs[-4:]))
os.environ['OF_ZONELINE_RESCUE_S'] = 'x'
b = bridge(130, flow=False)
b._zoneline_arm((EXIT, P_EXIT))
check('rescue: a non-numeric OF_ZONELINE_RESCUE_S falls back to 3 s with a log line', b.zj_timer.interval == 3.0 and any('is not a number: 3 s used' in x for x in b.logs))
b._zoneline_cancel('test end')
clear()

# the real on_client_ipc path for 527 (duty_test_kit bridge: the harness the E26-duty tests drive on_client_ipc with)
import duty_test_kit as kit    # noqa: E402
Z527 = struct.pack('<Ifff', EXIT, *P_EXIT)
for on in (False, True):
    clear()
    if on:
        os.environ['OF_ZONELINE_RESCUE'] = '1'; os.environ['OF_ZONELINE_RESCUE_S'] = '30'
    kb = kit.bridge(130)
    kb.on_client_ipc(bf.C_ZONEJUMP, Z527)
    zj = [m for m in kb.link.msgs if m.get('type') == 'zonejump']
    if not on:
        check('on_client_ipc 527 with OF_ZONELINE_RESCUE unset: ZONEJUMP logged, zonejump {exitId} to the rules, no rescue state and no timer',
              zj == [dict(type='zonejump', exitId=EXIT)] and not any(k.startswith('zj_') for k in kb.__dict__) and not any('ZONELINE' in x for x in kb.logs), (zj, kb.logs))
    else:
        check('on_client_ipc 527 with OF_ZONELINE_RESCUE=1: the same zonejump message, plus a pending rescue and a daemon timer',
              zj == [dict(type='zonejump', exitId=EXIT)] and kb.zj_pending[1] == EXIT and kb.zj_timer.daemon and kb.zj_timer.is_alive(), (zj, kb.logs))
        kb._zoneline_cancel('test end')
clear()

# rezone guard and the live order: rezone -> spawn -> quest-sync answer -> 506 in scene40
b = bridge(182)
b.zoning = True
b.command('travel rezone', 'control')
check('travel rezone while a zone change is still loading is refused (log line, nothing sent)',
      any('TRAVEL TESTAID rezone refused' in x for x in b.logs) and 'PrepareZoning' not in names(b), b.logs)
b.zoning = False
os.environ['OF_OPENING_ENTER'] = 'scene40'
b._events_client(506, P506)
b.command('travel rezone', 'control')
warned = any('TRAVEL TESTAID rezone warning: events still open' in x for x in b.logs)
b.in_world = True; b.zoning = False        # what after_spawn does on the client's FinishLoading
b.r_quest_state(state())                   # the quest-sync answer builds the flow again
b.c.sent.clear()
b._events_client(506, P506)
check('live order: travel rezone (warns about the open opening event), then the quest-sync answer rebuilds the 182 flow, then a 506 in scene40 plays scene 40',
      warned and b.evflow is not None and int(b.evflow.table.territory) == 182 and names(b) == ['EventStart', 'EventPlay']
      and ep.decode_event_play(first(b, 'EventPlay'))['scene'] == 40, (warned, names(b)))
os.environ['OF_OPENING_SEQ'] = 'abc'
b = bridge(182); b._events_client(506, P506)
check('scene40: a non-numeric OF_OPENING_SEQ uses 0 with a note (the 506 is still answered)',
      ep.decode_event_play(first(b, 'EventPlay'))['params'] == [0] and any("OF_OPENING_SEQ='abc' is not a number" in x for x in b.logs), b.logs)
clear()

# ============================================================================================== 5b. travel refusezone TEST AID
clear()
check('refusezone: verb is in the front dispatch tuple and an unused bridge carries no zj_ state',
      "'openmode', 'rezone', 'refusezone')" in bsrc and not any(k.startswith('zj_') for k in bridge(130).__dict__))
b = bridge(130)
for bad in ('travel refusezone', 'travel refusezone maybe', 'travel refusezone silent x', 'travel refusezone refuse 0', 'travel refusezone silent 1 2'):
    b._travel_test(bad)
check('refusezone: bad forms log usage and set nothing', sum('refusezone usage' in x for x in b.logs) == 5 and 'zj_refuse' not in b.__dict__, b.logs)
b._travel_test('travel refusezone silent'); b._travel_test('travel refusezone off')
check('refusezone off clears', 'zj_refuse' not in b.__dict__ and any(x == 'TRAVEL TESTAID refusezone off' for x in b.logs), b.logs)
b = bridge(130)
b.command('travel refusezone silent 2', 'control')
check('refusezone through command(): armed x2 via the front dispatch (no rules link needed)', b.__dict__.get('zj_refuse') == ('silent', 2)
      and any(x.startswith('TRAVEL TESTAID refusezone silent x2 armed') for x in b.logs), b.logs)
# --- silent through the real on_client_ipc path: no forward, one-shot
os.environ['OF_ZONELINE_RESCUE'] = '1'; os.environ['OF_ZONELINE_RESCUE_S'] = '30'
kb = kit.bridge(130)
kb._travel_test('travel refusezone silent')
kb.on_client_ipc(bf.C_ZONEJUMP, Z527)
check('refusezone silent: the 527 is logged, armed, NOT forwarded to the rules; the aid is one-shot',
      not [m for m in kb.link.msgs if m.get('type') == 'zonejump'] and kb.zj_pending[1] == EXIT and 'zj_refuse' not in kb.__dict__
      and any('refusezone silent: 527 exit %d not forwarded' % EXIT in x for x in kb.logs), kb.logs)
kb._zoneline_cancel('test end')
kb.on_client_ipc(bf.C_ZONEJUMP, Z527)
check('refusezone: the next 527 after the one-shot is forwarded normally',
      [m for m in kb.link.msgs if m.get('type') == 'zonejump'] == [dict(type='zonejump', exitId=EXIT)], kb.link.msgs)
kb._zoneline_cancel('test end')
# --- silent: timer rescue
os.environ['OF_ZONELINE_RESCUE_S'] = '0.2'
b = bridge(130, flow=False); walk(b)
b._travel_test('travel refusezone silent')
b._zoneline_arm((EXIT, P_EXIT)); b._zoneline_refuse_take((EXIT, P_EXIT))     # the two calls on_client_ipc makes for a 527
ok = wait_for(lambda: any(x.startswith('ZONELINE rescue rezone exit %d: no answer after 0.2 s' % EXIT) for x in b.logs))
check('refusezone silent: no answer -> timer rescue rezone (PrepareZoning + InitZone), no refusal log',
      ok and names(b).count('PrepareZoning') == 1 and not any('refused:' in x for x in b.logs), b.logs)
# --- refuse: refusal path, not the timer
os.environ['OF_ZONELINE_RESCUE_S'] = '30'
b = bridge(130, flow=False); walk(b)
b._travel_test('travel refusezone refuse')
b._zoneline_arm((EXIT, P_EXIT)); b._zoneline_refuse_take((EXIT, P_EXIT))
ok = wait_for(lambda: any(x.startswith('ZONELINE rescue rezone exit %d: refused: TESTAID refusezone' % EXIT) for x in b.logs))
check('refusezone refuse: the front-fed refused zone-line result rescues at once (no 30 s wait), one reload, nothing pending',
      ok and names(b).count('PrepareZoning') == 1 and b.__dict__.get('zj_timer') is None and b.__dict__.get('zj_pending') is None, b.logs)
# --- count 4 + refuse: loop guard (3 rescues, then the stop line)
b = bridge(130, flow=False); walk(b)
b._travel_test('travel refusezone refuse 4')
for i in range(4):
    b._zoneline_arm((EXIT, P_EXIT)); b._zoneline_refuse_take((EXIT, P_EXIT))
    wait_for(lambda: sum(x.startswith('ZONELINE rescue ') for x in b.logs) >= i + 1, 2.0)
    b.zoning = False; b.in_world = True      # what after_spawn does on the client's FinishLoading
check('refusezone refuse x4: the loop guard stops at %d rescues and logs the stop line' % bf.BridgeConn.ZONELINE_RESCUE_LIMIT,
      names(b).count('PrepareZoning') == bf.BridgeConn.ZONELINE_RESCUE_LIMIT and sum(x.startswith('ZONELINE rescue stopped exit %d' % EXIT) for x in b.logs) == 1
      and 'zj_refuse' not in b.__dict__, b.logs)
b._zoneline_cancel('test end')
# --- rescue switch off: the aid still works as the stuck-client baseline, with a warning, and nothing rescues
clear()
b = bridge(130, flow=False)
b._travel_test('travel refusezone silent')
check('refusezone with OF_ZONELINE_RESCUE unset: armed with a WARNING; the 527 is swallowed; no timer, no rescue, no reload',
      any('WARNING rescue switch off' in x for x in b.logs) and b._zoneline_refuse_take((EXIT, P_EXIT)) and not b.__dict__.get('zj_timer')
      and not any(x.startswith('ZONELINE rescue') for x in b.logs) and 'PrepareZoning' not in names(b), b.logs)
clear()

print('E26 ENTER CHECKS %d/%d' % (sum(R), len(R)))
sys.exit(0 if all(R) else 1)
