"""E26-ranges part A engineering checks, front side: quest range events (switch OF_QUEST_RANGE=1, default off; sub-switch
OF_QUEST_RANGE_FALLBACK). No sockets, no client, no rules host: bridge_front.BridgeConn methods run on a fake connection and the rules
answers are written by hand in the shape tests/Reimagined.QuestRange.Checks checks.
Run: python -B test_range_flow.py (the suite runner does). Nothing here proves client behaviour; see work/e26/live/ranges.md.

The C2S 434 / 364 packets used here are built with the INFERRED layout of event_packets.decode_client (arg u32, handler u32, pos 3 x f32);
neither packet has ever been seen in a log.

Covered: switch parsing; the table is what its builder writes (91 rows / 70 steps / 55 quests / 25 counter-gated); cylinder, box,
rotated and level-only containment; off (and the fallback half-switch alone) is identical to the module being absent for 434, 364 and
position reports; on: the client's reply bytes are the safety-net bytes, one rules op per (quest, seq, Level row), none at the wrong
sequence / territory / for records without a counter effect / while an event of the quest is open / after a relog with the counter set;
the fallback fires after the grace period, once, and never after a client 434; a zone change forgets the tracker."""
import argparse
import os
import struct
import subprocess
import sys
import threading
import types

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
SWITCHES = ('OF_QUEST_RANGE', 'OF_QUEST_RANGE_FALLBACK', 'OF_ROOM_WARP', 'OF_ROOM_WARP_SPAWN', 'OF_ROOM_WARP_SPAWN_HANDLER', 'OF_NPC_EOBJ_BYTE2', 'OF_NPC_SPAWN', 'OF_NPC_EOBJ',
            'OF_OPENING_EXIT', 'OF_OPENING', 'OF_QUEST_INTRO', 'OF_SCENES_NEW', 'OF_QUEST_SCENE_FLAGS', 'OF_QUEST_CUTSCENE_FLAGS', 'OF_QUEST_TRIAL', 'OF_SCENE_PROBE', 'OF_DUTY')
for k in SWITCHES:
    os.environ.pop(k, None)

import bridge_front as bf         # noqa: E402
import event_flow as evf          # noqa: E402
import event_packets as ep        # noqa: E402
import range_flow as rgf          # noqa: E402

rgf.TIMERS = False                # the checks drive the clock themselves (no threading.Timer)
R = []


def check(name, ok, info=''):
    R.append(bool(ok))
    print(('PASS ' if ok else 'FAIL ') + name + ((' :: ' + str(info)) if info and not ok else ''))


def env(**kw):
    """Set exactly these switches (range=, fallback=<value>); everything else of SWITCHES is cleared."""
    for k in SWITCHES:
        os.environ.pop(k, None)
    if kw.get('range'):
        os.environ['OF_QUEST_RANGE'] = '1'
    if kw.get('fallback') is not None:
        os.environ['OF_QUEST_RANGE_FALLBACK'] = str(kw['fallback'])


class FakeConn:
    actor = 0x10000005

    def __init__(self):
        self.sent = []
        self.zs = types.SimpleNamespace(chara={})

    def ipc(self, name, payload, opcode=None, src=None):
        self.sent.append((name, opcode, bytes(payload), src))


class FakeLink:
    def __init__(self):
        self.msgs = []

    def send(self, **m):
        self.msgs.append(m)


def bridge(territory, state):
    b = object.__new__(bf.BridgeConn)
    b.c = FakeConn(); b.lock = threading.RLock(); b.logs = []; b.L = b.logs.append
    b.link = FakeLink(); b.a = argparse.Namespace(territory=territory, e3_load=set(), e3_move=False)
    b.free = list(range(1, 200)); b.next_id = 0x40000001; b.pos = (0.0, 0.0, 0.0); b.rot = 0.5; b.last_pos_sent = 0.0
    b.in_world = True; b.zoning = False; b.evflow = None; b.evmirror = None; b.player = 0x10000005
    b.send = lambda name, payload, src=None: b.c.sent.append((name, None, bytes(payload), src))
    b.r_quest_state(state)
    b.build_logs = list(b.logs)
    b.c.sent.clear(); b.link.msgs.clear(); b.logs.clear()
    return b


def entry(quest, seq, slot=0, **counters):
    return dict(slot=slot, quest=quest, seq=seq, flags=0, acceptJob=7, vars=list(evf.quest_vars(counters)))


def state(*active):
    return dict(type='quest-state', active=list(active), completed=[], attuned=[], level=50, jobId=7)


def range_packet(arg, handler, pos):
    return struct.pack('<II3f', arg, handler, *pos) + bytes(4)        # 24 B, INFERRED layout


def within(b, arg, handler, pos):
    b._events_client(434, range_packet(arg, handler, pos))


def outside(b, arg, handler, pos):
    b._events_client(364, range_packet(arg, handler, pos))


def move(b, pos, now):
    b._forward_pos(dict(pos=tuple(pos), rot=0.25, src='move'), now)


def ops(b):
    return [m for m in b.link.msgs if m.get('type') == 'quest-op']


def snapshot(b):
    return [(n, o, p) for n, o, p, _ in b.c.sent], list(b.link.msgs), b.build_logs + b.logs


def answer(b, quest, seq, **counters):
    """The rules host's accepted answer to the last range op (shape of QuestHost.QuestResult)."""
    q = ops(b)[-1]
    b.on_rules(dict(type='quest-result', ctx=q['ctx'], op='range', questId=quest, accepted=True, reason=None, slot=0,
                    entry=dict(slot=0, quest=quest, seq=seq, flags=0, acceptJob=7, vars=list(evf.quest_vars(counters)), counters=counters),
                    cleared=False, completeFlag=False, reward=None, updated=[]))


Q, ROW, CENTRE = 66728, 4502916, (-459.174, 24.43, -371.367)      # 66728 seq 2, cylinder radius 5 in 140 (MEASURED-static)
KILL_ROW = 4502918                                                # 66728 seq 3: a kill-step range without a counter gate
FAR = (-400.0, 24.43, -371.367)
table = rgf.RangeTable.load()
by = {(r['questId'], r['levelRow'], r['eventType']): r for r in table.rows}

# ============================================================================================== 1. switch
check('import has no side effects; on() is OF_QUEST_RANGE == 1 and fallback_on() additionally needs OF_QUEST_RANGE_FALLBACK != 0, read on every call',
      [rgf.on({}), rgf.on({'OF_QUEST_RANGE': '1'}), rgf.on({'OF_QUEST_RANGE': 'yes'}), rgf.fallback_on({}), rgf.fallback_on({'OF_QUEST_RANGE_FALLBACK': '1'}),
       rgf.fallback_on({'OF_QUEST_RANGE': '1'}), rgf.fallback_on({'OF_QUEST_RANGE': '1', 'OF_QUEST_RANGE_FALLBACK': '0'})] == [False, True, False, False, False, True, False])

# ============================================================================================== 2. table
c = table.counts
check('table: 91 rows (90 within, 1 outside), 70 steps, 55 quests, 25 counter-gated rows on 23 steps (UI8AL 14, UI8BH 9, UI8BL 2), 25 with the trial effect',
      (len(table.rows), c.get('type10'), c.get('type11'), c.get('steps'), c.get('quests'), c.get('counterGated'), c.get('counterGatedSteps'), c.get('setCounter'))
      == (91, 90, 1, 70, 55, 25, 23, 25) and c.get('counterGatedByCounter') == {'UI8AL': 14, 'UI8BH': 9, 'UI8BL': 2}, c)
direct = [r for r in table.rows if r.get('gateSource')]
check('direct scene returns only change four counter effects',
      len(direct) == 17 and {(r['questId'], r['levelRow'], r['counter']) for r in direct if r['serverEffect']=='set-counter'} ==
      {(65628,4195892,'UI8BL'),(66218,4126799,'UI8BH'),(66448,4333660,'UI8BH'),(66519,4330077,'UI8BH')}
      and all(r['serverEffect']=='none' for r in direct if r['gateClass']=='accept-no-counter'), len(direct))
check('table: step types of the 70 steps (kill 47, enter-area 10, talk 10, use-action-at-location 2, interact-eobj 1); all 10 enter-area steps are counter-gated; '
      '73 cylinders, 10 boxes, 8 level-only; no gate counter is a kill or multi-ToDo counter; only 66608 is playable',
      c.get('stepsByType') == {'enter-area': 10, 'interact-eobj': 1, 'kill': 47, 'talk': 10, 'use-action-at-location': 2}
      and {(r['questId'], r['seq']) for r in table.rows if r['stepType'] == 'enter-area'} <= {(r['questId'], r['seq']) for r in table.rows if r['gateClass'] == 'counter-gated'}
      and (c.get('cylinder'), c.get('box'), c.get('levelOnly'), c.get('counterInUse'), c.get('inPlayable')) == (73, 10, 8, 0, [66608]), c)
r = by[(Q, ROW, 10)]
check('table: 66728 seq 2 range 4502916 is a cylinder of radius 5 in territory 140 gated on UI8AL >= 1; 69421 seq 4 (8361398) is gated too; '
      '66002 has a within and an outside row on one Level row',
      (r['seq'], r['shape'], r['levelRadius'], r['territory'], r['counter'], r['threshold'], r['serverEffect'], r['matrix'][0], r['matrix'][10]) == (2, 'cylinder', 5.0, 140, 'UI8AL', 1, 'set-counter', 5.0, 5.0)
      and by[(69421, 8361398, 10)]['counter'] == 'UI8AL' and (66002, 3929588, 10) in by and (66002, 3929588, 11) in by, r)
check('table: every row is a type-10/11 row with a territory, a centre and a radius; serverEffect set-counter only on within rows with a counter',
      all(x['eventType'] in (10, 11) and x['territory'] > 0 and len(x['centre']) == 3 and x['levelRadius'] > 0 for x in table.rows)
      and all((x['serverEffect'] == 'set-counter') == (x['gateClass'] == 'counter-gated' and x['eventType'] == 10 and not x['counterInUse']) for x in table.rows))
py = sys.executable
gen = subprocess.run([py, '-B', os.path.join(ROOT, 'tools', 'original-client', 'quests', 'build_range_triggers.py'), '--check'], capture_output=True, text=True)
check('table: data/original-client/quests/range-triggers.json is what its builder writes (--check)', gen.returncode == 0, gen.stdout + gen.stderr)
check('table: a missing file gives an empty table (no exception)', rgf.RangeTable.load(os.path.join(HERE, 'no-such-range-table.json')).rows == [])

# ============================================================================================== 3. containment
cx, cy, cz = CENTRE
check('contains: cylinder 4502916 (radius 5, half height 1.6): centre, 4.9 m out and 1.5 m up are inside; 5.1 m out, the 4 m corner and 1.7 m up are outside',
      [rgf.contains(r, p) for p in ((cx, cy, cz), (cx + 4.9, cy, cz), (cx, cy + 1.5, cz - 4.9), (cx + 5.1, cy, cz), (cx + 4.0, cy, cz + 4.0), (cx, cy + 1.7, cz))]
      == [True, True, True, False, False, False])
bx = by[(66608, 4307802, 10)]
x0, y0, z0 = bx['matrix'][12], bx['matrix'][13], bx['matrix'][14]
check('contains: box 4307802 (half extents 5.02 x 2.04 x 3.35): the corner (4.9, 3.3) is inside (a cylinder would refuse it), z 3.4 and x 5.1 are outside',
      bx['shape'] == 'box' and [rgf.contains(bx, p) for p in ((x0 + 4.9, y0, z0 + 3.3), (x0 + 4.9, y0, z0 + 3.4), (x0 + 5.1, y0, z0), (x0, y0 + 2.1, z0), (x0, y0 - 2.0, z0))]
      == [True, False, False, False, True])
lo = by[(65983, 3854369, 10)]
lx, ly, lz = lo['centre']
check('contains: level-only 3854369 (Level radius 28, |dy| <= 3): 27 m inside, 29 m outside, 3.5 m above outside',
      lo['shape'] == 'level-only' and lo['matrix'] is None and [rgf.contains(lo, p) for p in ((lx + 27, ly, lz), (lx, ly + 2.9, lz - 27), (lx + 29, ly, lz), (lx, ly + 3.5, lz))]
      == [True, True, False, False])
ro = by[(66002, 3929588, 10)]
rx, ry, rz = ro['matrix'][12], ro['matrix'][13], ro['matrix'][14]
check('contains: rotated cylinder 3929588 (radius 9.39): 9.3 m along x and along z are inside, 9.5 m is outside; a non-finite or short point is outside',
      [rgf.contains(ro, p) for p in ((rx + 9.3, ry, rz), (rx, ry, rz + 9.3), (rx + 9.5, ry, rz), (float('nan'), ry, rz), (rx, ry))] == [True, True, False, False, False])

# ============================================================================================== 4. off = module absent
def replay(recheck=True):
    b = bridge(140, state(entry(Q, 2)))
    within(b, ROW, Q, CENTRE)
    outside(b, ROW, Q, FAR)
    within(b, 12345, Q, FAR)
    for i in range(6):
        move(b, (cx + 0.1 * i, cy, cz), 100.0 + 0.5 * i)
    if recheck:
        rgf.recheck(b, 200.0)
    return snapshot(b)


for label, kw in (('no switch at all', dict()), ('OF_QUEST_RANGE_FALLBACK=1 WITHOUT OF_QUEST_RANGE (half set)', dict(fallback=1))):
    env(**kw)
    a = replay()
    keep, bf.rgf = bf.rgf, None
    try:
        w = replay(recheck=False)
    finally:
        bf.rgf = keep
    check('off (%s): packets (bytes), rules messages and log lines for 434, 364 and six position reports inside the range are identical with the module '
          'present and with bridge_front.rgf = None (%d packets, %d messages, %d lines); no quest-op is sent' % (label, len(a[0]), len(a[1]), len(a[2])),
          a == w and [n for n, _, _ in a[0]] == ['EventStart', 'EventFinish', 'Conditions'] * 3 and [m.get('type') for m in a[1]] == ['pos'] * 6,
          [x for x in zip(a[2], w[2]) if x[0] != x[1]][:3])
env()
b = bridge(140, state(entry(Q, 2)))
check('off: the flow build logs no ranges line and the EventFlow gets no tracker', not any('ranges:' in x for x in b.build_logs) and not hasattr(b.evflow, rgf.ATTR))
off_packets = replay()[0]

# ============================================================================================== 5. on: client 434
env(range=1)
b = bridge(140, state(entry(Q, 2)))
check('on: the flow build logs one ranges line (91 records, 25 with the trial effect, fallback on)', sum('ranges: OF_QUEST_RANGE=1, 91 range records (25 ' in x for x in b.build_logs) == 1, b.build_logs)
within(b, ROW, Q, CENTRE)
net = evf.unhandled_start_step(ep.decode_client(434, range_packet(ROW, Q, CENTRE)), b.player)
check('on: the reply to 434 is the safety net, byte for byte (EventStart type 10 + EventFinish), exactly as with the switch off',
      [(n, o, p) for n, o, p, _ in b.c.sent if n.startswith('Event')] == [(n, o, p) for n, o, p in net.packets] and [(n, o, p) for n, o, p, _ in b.c.sent] == off_packets[:len(b.c.sent)],
      [n for n, _, _, _ in b.c.sent])
check('on: one rules op {quest-op range, questId, levelRow, source client, arg, ctx 0}',
      ops(b) == [dict(type='quest-op', op='range', questId=Q, levelRow=ROW, source='client', ctx=0, arg=ROW)], ops(b))
check('on: the measurement line names arg, handler and both positions, and how the record was matched',
      any('RANGE client 434 (within, INFERRED layout): arg %d handler 0x104a8' % ROW in x for x in b.logs) and any('matched by arg; arg==row True, handler==quest True, packet pos inside True' in x for x in b.logs), b.logs)
within(b, ROW, Q, CENTRE)
check('on: a second 434 for the same (quest, seq, Level row) sends no second op (and is still answered)', len(ops(b)) == 1 and sum(1 for n, _, _, _ in b.c.sent if n == 'EventStart') == 2)
n_before = len(b.c.sent)
answer(b, Q, 2, UI8AL=1)
upd = [p for n, o, p, _ in b.c.sent[n_before:] if n == 'UpdateQuest']
check('on: the accepted answer (ctx 0, no open session) is applied as one 718 with UI8AL = 1 at seq 2, and the mirror follows',
      len(upd) == 1 and rgf.counter_value(b.evmirror, Q, 'UI8AL') == 1 and b.evmirror.active[Q]['seq'] == 2 and not b.evflow.open, [n for n, _, _, _ in b.c.sent[n_before:]])
move(b, CENTRE, 500.0); rgf.recheck(b, 510.0)
check('on: after the counter is set neither a third 434 nor the position fallback sends anything', len(ops(b)) == 1)

b = bridge(140, state(entry(Q, 2)))
within(b, ROW, Q, CENTRE)
q = ops(b)[-1]
n_before, l_before = len(b.c.sent), len(b.logs)
b.on_rules(dict(type='quest-result', ctx=q['ctx'], op='range', questId=Q, accepted=False, reason='unknown-op', slot=-1, entry=None, cleared=False,
                completeFlag=False, reward=None, updated=[]))
refused_packets = len(b.c.sent) - n_before
within(b, ROW, Q, CENTRE); move(b, CENTRE, 300.0); rgf.recheck(b, 310.0)
check('on, rules host without the switch (not rebuilt): its refusal (unknown-op, ctx 0, no entry) raises nothing, sends no client packet, changes no counter, and '
      'the op is not sent again by a later 434 or by the position fallback',
      refused_packets == 0 and len(ops(b)) == 1 and rgf.counter_value(b.evmirror, Q, 'UI8AL') == 0 and b.evmirror.active[Q]['seq'] == 2, b.logs[l_before:])

b = bridge(140, state(entry(Q, 2)))
within(b, 777, 0x999, CENTRE)
check('on: an arg that is no Level row still matches by the packet position inside the armed range (the arg is a measurement, never required)',
      len(ops(b)) == 1 and ops(b)[0]['levelRow'] == ROW and ops(b)[0]['arg'] == 777 and any('matched by position; arg==row False, handler==quest False' in x for x in b.logs), b.logs)
b = bridge(140, state(entry(Q, 2)))
within(b, 777, Q, FAR)
check('on: an unknown arg at a position outside every armed range sends nothing (still answered by the safety net)',
      ops(b) == [] and [n for n, _, _, _ in b.c.sent] == ['EventStart', 'EventFinish', 'Conditions'] and any('no record' in x for x in b.logs), b.logs)
b = bridge(140, state(entry(Q, 2)))
outside(b, ROW, Q, FAR)
check('on: 364 (outside range) is logged and never sends an op; 66728 has no outside row, so there is no record',
      ops(b) == [] and any('RANGE client 364 (outside' in x for x in b.logs))
b = bridge(134, state(entry(66002, 2)))
outside(b, 3929588, 66002, (rx + 50, ry, rz)); within(b, 3929588, 66002, (rx, ry, rz))
check('on: 66002 seq 2 (kill step, no counter gate): its outside row and its within row are matched and logged, no op is sent for either',
      ops(b) == [] and sum('record quest 66002 seq 2 Level row 3929588 matched by arg' in x for x in b.logs) == 2 and any('no server effect' in x for x in b.logs), b.logs)

# ---- not armed
b = bridge(140, state(entry(Q, 3)))
within(b, ROW, Q, CENTRE)
within(b, KILL_ROW, Q, (-470.731, 22.712, -439.574))
check('on: at seq 3 the seq 2 range is not armed (no op); the seq 3 kill-step range is matched but has no server effect (logged, no op)',
      ops(b) == [] and any('no server effect' in x and 'row %d' % KILL_ROW in x for x in b.logs), b.logs)
b = bridge(141, state(entry(Q, 2)))
within(b, ROW, Q, CENTRE)
check('on: in another territory (141) nothing is armed: no op', ops(b) == [] and any('no armed range record in territory 141' in x for x in b.logs), b.logs)
b = bridge(140, state())
within(b, ROW, Q, CENTRE)
check('on: without the quest in the log: no op', ops(b) == [])
b = bridge(140, state(entry(Q, 2, UI8AL=1)))
within(b, ROW, Q, CENTRE); move(b, CENTRE, 10.0); rgf.recheck(b, 20.0)
check('on: after a relog with UI8AL already 1 in the quest log neither the 434 nor the fallback sends an op', ops(b) == [] and any('already at 1' in x for x in b.logs), b.logs)
b = bridge(140, state(entry(Q, 2)))
b.evflow.open[Q] = evf.Session('Quest', Q, b.player)
within(b, ROW, Q, CENTRE)
check('on: while an event of the quest is open (the safety net closes it in this step) no op is sent',
      ops(b) == [] and any('an event of quest %d is open' % Q in x for x in b.logs) and Q not in b.evflow.open, b.logs)
b = bridge(140, state(entry(Q, 2)))
b.evflow = None
within(b, ROW, Q, CENTRE); move(b, CENTRE, 10.0); rgf.recheck(b, 20.0)
check('on: with no event flow (no mirror to arm from) the hook does nothing; the no-flow safety net answers as before',
      ops(b) == [] and [n for n, _, _, _ in b.c.sent][:2] == ['EventStart', 'EventFinish'] and not any('RANGE' in x for x in b.logs), b.logs)

# ============================================================================================== 6. position fallback
b = bridge(140, state(entry(Q, 2)))
move(b, FAR, 100.0); move(b, CENTRE, 101.0)
first = len(ops(b))
move(b, (cx + 0.5, cy, cz), 101.6); mid = len(ops(b))
move(b, (cx + 1.0, cy, cz), 102.05)
check('fallback: nothing on entering, nothing 0.6 s later, one op {source server-pos, no arg} once the player has been inside for the 1.0 s grace',
      (first, mid) == (0, 0) and ops(b) == [dict(type='quest-op', op='range', questId=Q, levelRow=ROW, source='server-pos', ctx=0)], ops(b))
check('fallback: position reports and the op add no client packet (the pos lane only)', b.c.sent == [] and sum(1 for m in b.link.msgs if m.get('type') == 'pos') == 4)
move(b, (cx + 1.5, cy, cz), 103.0); rgf.recheck(b, 110.0)
check('fallback: sent once per (quest, seq, Level row)', len(ops(b)) == 1)
b = bridge(140, state(entry(Q, 2)))
move(b, CENTRE, 100.0); rgf.recheck(b, 100.5); a0 = len(ops(b)); rgf.recheck(b, 101.1)
check('fallback: a player who stops inside (no further report) is credited by the recheck after the grace period', a0 == 0 and len(ops(b)) == 1 and ops(b)[0]['source'] == 'server-pos')
b = bridge(140, state(entry(Q, 2)))
move(b, CENTRE, 100.0); move(b, FAR, 100.6); move(b, CENTRE, 100.9); move(b, (cx + 0.2, cy, cz), 101.5); a0 = len(ops(b))
move(b, (cx + 0.4, cy, cz), 102.0)
check('fallback: leaving the range restarts the grace period', a0 == 0 and len(ops(b)) == 1)
b = bridge(140, state(entry(Q, 2)))
move(b, CENTRE, 100.0); within(b, ROW, Q, CENTRE); move(b, (cx + 0.3, cy, cz), 105.0); rgf.recheck(b, 110.0)
check('fallback: a client 434 inside the grace period wins: one op, source client, and no server-pos op afterwards', [m['source'] for m in ops(b)] == ['client'])
b = bridge(140, state(entry(Q, 2)))
b.evflow.open[Q] = evf.Session('Quest', Q, b.player)
move(b, CENTRE, 100.0); move(b, (cx + 0.3, cy, cz), 102.0); held = len(ops(b))
del b.evflow.open[Q]
move(b, (cx + 0.6, cy, cz), 102.5)
check('fallback: held back while an event of the quest is open, sent at the next report after it closed', held == 0 and len(ops(b)) == 1)
b = bridge(140, state(entry(Q, 3)))
move(b, (-470.731, 22.712, -439.574), 100.0); rgf.recheck(b, 110.0)
check('fallback: a range without the counter effect (66728 seq 3, kill step) is never credited by position', ops(b) == [])
b = bridge(140, state(entry(Q, 2)))
b.zoning = True
rgf.on_pos(b, CENTRE, 100.0); rgf.recheck(b, 110.0)
check('fallback: nothing while zoning', ops(b) == [])
import time                       # noqa: E402
keep_t, keep_g = rgf.TIMERS, rgf.GRACE_S
try:
    rgf.TIMERS, rgf.GRACE_S = True, 0.05
    b = bridge(140, state(entry(Q, 2)))
    move(b, CENTRE, time.time())
    at_once = len(ops(b))
    end = time.time() + 3.0
    while time.time() < end and not ops(b):
        time.sleep(0.02)
    time.sleep(0.2)
    check('fallback: the real timer (threading.Timer, daemon; grace shortened to 0.05 s here) credits a player who stops inside, once, under the bridge lock',
          at_once == 0 and [m['source'] for m in ops(b)] == ['server-pos'] and not any('error' in x for x in b.logs), b.logs)
    b = bridge(140, state(entry(Q, 2)))
    move(b, CENTRE, time.time())
    b._events_reset(); b.evflow = None
    time.sleep(0.4)
    check('fallback: a timer that fires after the flow was reset (zone change) sends nothing and raises nothing', ops(b) == [] and not any('error' in x for x in b.logs), b.logs)
finally:
    rgf.TIMERS, rgf.GRACE_S = keep_t, keep_g
env(range=1, fallback=0)
b = bridge(140, state(entry(Q, 2)))
move(b, CENTRE, 100.0); move(b, (cx + 0.3, cy, cz), 105.0); rgf.recheck(b, 110.0); none = len(ops(b))
within(b, ROW, Q, CENTRE)
check('OF_QUEST_RANGE_FALLBACK=0: position reports never send an op; the client 434 still does', none == 0 and [m['source'] for m in ops(b)] == ['client']
      and any('position fallback off' in x for x in b.build_logs), b.build_logs)

# ============================================================================================== 7. tracker life
env(range=1)
b = bridge(140, state(entry(Q, 2)))
within(b, ROW, Q, CENTRE)
t = getattr(b.evflow, rgf.ATTR)
b.evmirror.apply_entry(entry(Q, 3)); move(b, FAR, 100.0)
gone = (Q, 2, ROW) not in t.sent and (Q, 2, ROW) not in t.client_seen
b.evmirror.apply_entry(entry(Q, 2)); within(b, ROW, Q, CENTRE)
check('tracker: a key is forgotten when the quest leaves that sequence, so the range re-arms if the sequence comes back', gone and len(ops(b)) == 2)
b._events_reset()
b.r_quest_state(state(entry(Q, 2)))
check('tracker: a zone change (new EventFlow) starts with no tracker', b.evflow is not None and not hasattr(b.evflow, rgf.ATTR))
keep = rgf.RangeTable.load
try:
    rgf.RangeTable.load = classmethod(lambda cls, path=None: (_ for _ in ()).throw(RuntimeError('boom')))
    b = bridge(140, state(entry(Q, 2)))
    b.logs.clear()
    within(b, ROW, Q, CENTRE); move(b, CENTRE, 100.0)
    check('a failing hook is logged and ignored: the 434 is still answered by the safety net and the position is still forwarded',
          [n for n, _, _, _ in b.c.sent][:2] == ['EventStart', 'EventFinish'] and any(m.get('type') == 'pos' for m in b.link.msgs) and any('hook error' in x for x in b.logs), b.logs)
finally:
    rgf.RangeTable.load = keep

print('RANGE FLOW CHECKS %d/%d' % (sum(R), len(R)))
sys.exit(0 if all(R) else 1)
