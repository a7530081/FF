"""E26-cutflags part B engineering checks, front side: the opening exit waits for the accept event's EventFinish
(switch OF_OPENING_EXIT=1 with OF_OPENING=1, default off). No sockets, no client, no rules host: bridge_front.BridgeConn methods run on
a fake connection and the host's answers are written by hand in the shape the OriginalFront self-test checks (OpeningExitChecks.cs).
Run: python -B test_opening_exit.py (the suite runner does). Nothing here proves client behaviour; see work/e26/live/cutflags.md.

Covered: switch parsing; off (and each half-set combination) is identical to the module being absent (packets, rules messages, log
lines); on: the accept carries the defer key, nothing is sent until the host says it holds the move, the ready command goes out once and
only after the EventFinish (both shapes: EventFinish in the quest-result step, and in a later step); decline, refusal, a host without
the switch, a zone change in between, a late host message; the data file is what its builder writes and agrees with intro-tour.json."""
import argparse
import json
import os
import re
import struct
import subprocess
import sys
import threading
import types

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
SWITCHES = ('OF_OPENING_EXIT', 'OF_OPENING', 'OF_QUEST_INTRO', 'OF_SCENES_NEW', 'OF_QUEST_SCENE_FLAGS', 'OF_QUEST_CUTSCENE_FLAGS', 'OF_QUEST_INTRO_FADE_FLAGS',
            'OF_QUEST_INTRO_TRADE_AID', 'OF_QUEST_ALLOW_HANDOVER', 'OF_QUEST_TRIAL', 'OF_SCENE_PROBE')
for k in SWITCHES:
    os.environ.pop(k, None)

import bridge_front as bf         # noqa: E402
import event_flow as evf          # noqa: E402
import event_packets as ep        # noqa: E402
import opening_exit as oex        # noqa: E402

R = []


def check(name, ok, info=''):
    R.append(bool(ok))
    print(('PASS ' if ok else 'FAIL ') + name + ((' :: ' + str(info)) if info and not ok else ''))


def env(**kw):
    """Set exactly these switches (exit=, opening=, intro=, scenes=); everything else of SWITCHES is cleared."""
    names = dict(exit='OF_OPENING_EXIT', opening='OF_OPENING', intro='OF_QUEST_INTRO', scenes='OF_SCENES_NEW')
    for k in SWITCHES:
        os.environ.pop(k, None)
    for k, v in kw.items():
        if v:
            os.environ[names[k]] = '1'


class FakeConn:
    actor = 0x10000005

    def __init__(self):
        self.sent = []
        self.zs = types.SimpleNamespace(chara={})

    def ipc(self, name, payload, opcode=None, src=None):
        self.sent.append((name, opcode, bytes(payload), src))


class FakeLink:
    def __init__(self, timeline):
        self.msgs = []
        self.timeline = timeline

    def send(self, **m):
        self.msgs.append(m)
        self.timeline.append(('rules', m.get('type'), m.get('name') or m.get('op')))


def bridge(territory, state):
    b = object.__new__(bf.BridgeConn)
    b.timeline = []
    b.c = FakeConn(); b.lock = threading.RLock(); b.logs = []; b.L = b.logs.append
    b.link = FakeLink(b.timeline); b.a = argparse.Namespace(territory=territory, e3_load=set(), e3_move=False)
    b.free = list(range(1, 200)); b.next_id = 0x40000001; b.pos = (21.5, 7.45, -80.0); b.rot = 0.5
    b.in_world = True; b.zoning = False; b.evflow = None; b.evmirror = None; b.player = 0x10000005
    b.send = lambda name, payload, src=None: b.c.sent.append((name, None, bytes(payload), src))
    b.r_quest_state(state)
    b.build_logs = list(b.logs)
    b.c.sent.clear(); b.link.msgs.clear(); b.logs.clear(); b.timeline.clear()
    ipc = b.c.ipc

    def traced(name, payload, opcode=None, src=None):
        b.timeline.append(('client', name, None))
        ipc(name, payload, opcode=opcode, src=src)
    b.c.ipc = traced
    return b


def state(job, completed):
    return dict(type='quest-state', active=[], completed=list(completed), attuned=[], level=1, jobId=job)


def names(b):
    return [x[0] for x in b.c.sent]


def talk(b, target, handler):
    b._events_client(766, struct.pack('<QII', target, handler, 0))


def ret(b, handler, scene, params, status=0):
    op = 710 if len(params) <= 2 else 486
    b._events_client(op, ep.encode_client(op, (handler, scene, status, params)))


def answer(b, **kw):
    q = [m for m in b.link.msgs if m.get('type') == 'quest-op'][-1]
    m = dict(type='quest-result', ctx=q['ctx'], op=q['op'], questId=q['questId'], accepted=True, reason=None, slot=0,
             entry=dict(slot=0, quest=q['questId'], seq=1, flags=0, acceptJob=7, vars=[0] * 6), cleared=False, completeFlag=False, reward=None, updated=[])
    m.update(kw)
    b.on_rules(m)
    return q


def host_pending(b, quest, city, pop):
    b.on_rules(dict(type='opening-exit', state='pending', questId=quest, city=city, popRange=pop))


def commands(b):
    return [m['name'] for m in b.link.msgs if m.get('type') == 'command']


def accepts(b):
    return [m for m in b.link.msgs if m.get('type') == 'quest-op' and m.get('op') == 'accept']


def npc(territory, base):
    doc = evf.load_json(os.path.join(bf.DATA, 'npcs', '%d.json' % territory))
    return (1 << 32) | next(n['instanceId'] for n in doc['npcs'] if n['enpcBaseId'] == base)


MOMODI, WYMOND, BADERON = npc(182, 1003988), npc(182, 1003987), npc(181, 1002697)
THM, MRD = 7, 3


def intro_accept(b, target, quest, accept_scene):
    """Offer -> [1] -> accept scene -> return: the front has now sent the quest-op accept (intro_tour.py)."""
    talk(b, target, quest)
    ret(b, quest, 0, [1, 0, 0])
    ret(b, quest, accept_scene, [])


# ============================================================================================== 1. switch
check('import has no side effects and on() needs BOTH switches, read on every call',
      [oex.on({}), oex.on({'OF_OPENING_EXIT': '1'}), oex.on({'OF_OPENING': '1'}), oex.on({'OF_OPENING_EXIT': '1', 'OF_OPENING': '1'}),
       oex.on({'OF_OPENING_EXIT': 'yes', 'OF_OPENING': '1'})] == [False, False, False, True, False])
env(exit=1, opening=1)
r1, r2 = dict(type='quest-op', op='accept', questId=66106, npc=1), dict(type='quest-op', op='complete', questId=66106, npc=1)
check('tag(): only a quest-op accept gets deferExit true, as a copy (the original message is not changed); other ops are the same object',
      oex.tag(r1) == dict(r1, deferExit=True) and 'deferExit' not in r1 and oex.tag(r2) is r2 and oex.tag(dict(type='shop-op', op='accept')).get('deferExit') is None)
env(opening=1)
check('tag() with the switch off returns the same object', oex.tag(r1) is r1)


# ============================================================================================== 2. off = module absent
def replay():
    """Intro accept of 66106 (answered), a host `zone`-less tail, then a 66130-style SceneRun accept in a second bridge."""
    out = []
    b = bridge(182, state(THM, [66130]))
    intro_accept(b, MOMODI, 66106, 50)
    if accepts(b):
        answer(b)
    out.append(([(n, o, p) for n, o, p, _ in b.c.sent], list(b.link.msgs), b.build_logs + b.logs))
    b = bridge(182, state(THM, []))
    talk(b, WYMOND, 66130)
    ret(b, 66130, 0, [1, 0, 0])
    if accepts(b):
        answer(b)
    ret(b, 66130, 1, [])
    ret(b, 66130, 2, [])
    out.append(([(n, o, p) for n, o, p, _ in b.c.sent], list(b.link.msgs), b.build_logs + b.logs))
    return out


for label, kw in (('OF_OPENING=1 + intro + SceneRun, OF_OPENING_EXIT unset', dict(opening=1, intro=1, scenes=1)),
                  ('OF_OPENING=1 + intro, default scene mode', dict(opening=1, intro=1)),
                  ('OF_OPENING_EXIT=1 WITHOUT OF_OPENING (half set)', dict(exit=1, intro=1, scenes=1)),
                  ('no switch at all', dict())):
    env(**kw)
    a = replay()
    keep, bf.oex = bf.oex, None
    try:
        w = replay()
    finally:
        bf.oex = keep
    n = sum(len(x[0]) for x in a), sum(len(x[1]) for x in a), sum(len(x[2]) for x in a)
    check('off (%s): packets (bytes), rules messages and log lines are identical with the module present and with bridge_front.oex = None '
          '(%d packets, %d messages, %d lines); no message carries deferExit' % ((label,) + n),
          a == w and n[0] > 4 and not any('deferExit' in m for x in a for m in x[1]), [x for x in zip(a[0][2] + a[1][2], w[0][2] + w[1][2]) if x[0] != x[1]][:3])
env(opening=1, intro=1, scenes=1)
check('off: the replay really accepts both quests (66106 through intro_tour, 66130 through a SceneRun)',
      [[m['questId'] for m in x[1] if m.get('op') == 'accept'] for x in replay()] == [[66106], [66130]])
b = bridge(182, state(THM, [66130]))
host_pending(b, 66106, 130, 4110794)
check('off: a host opening-exit message is only logged as ignored; no command is sent', commands(b) == [] and any('ignored' in x for x in b.logs), b.logs)

# ============================================================================================== 3. on: intro path (EventFinish in the quest-result step)
env(exit=1, opening=1, intro=1, scenes=1)
b = bridge(182, state(THM, [66130]))
check('on: the flow start logs the switch once', sum(1 for x in b.build_logs if 'OF_OPENING_EXIT=1' in x) == 1, b.build_logs)
talk(b, MOMODI, 66106)
ret(b, 66106, 0, [1, 0, 0])
check('on, Ul\'dah 66106: offer scene 0, then on [1] the accept scene 50; no quest-op yet', [struct.unpack_from('<H', p, 0xc)[0] for n, _, p, _ in b.c.sent if n == 'EventPlay'] == [0, 50] and b.link.msgs == [])
ret(b, 66106, 50, [])
acc = accepts(b)
check('on: after scene 50 returned the accept goes out WITH deferExit true; no EventFinish and no command yet',
      len(acc) == 1 and acc[0].get('deferExit') is True and acc[0]['questId'] == 66106 and 'EventFinish' not in names(b) and commands(b) == [], b.link.msgs)
answer(b)
check('on: the quest-result brings UpdateQuest + exactly one EventFinish; still no command (the host has not said it holds the move)',
      names(b).count('EventFinish') == 1 and commands(b) == [], names(b))
host_pending(b, 66106, 130, 4110794)
tl = b.timeline
i_fin = max(i for i, t in enumerate(tl) if t[:2] == ('client', 'EventFinish'))
i_cmd = [i for i, t in enumerate(tl) if t == ('rules', 'command', oex.READY)]
check('on: the host\'s pending message releases exactly one "opening exit ready", after the EventFinish on the wire',
      commands(b) == [oex.READY] and len(i_cmd) == 1 and i_cmd[0] > i_fin and b.evflow.open == {}, tl[-6:])
talk(b, WYMOND, 66130)
b._events_apply(evf.Step())
check('on: later events and steps send no second command', commands(b) == [oex.READY])

# Limsa 65644: the intro accept scene is 1; same sequence
b = bridge(181, state(MRD, [65643]))
intro_accept(b, BADERON, 65644, 1)
acc = accepts(b)
got = bool(acc) and acc[0].get('deferExit') is True
if got:
    answer(b)
    host_pending(b, 65644, 128, 4127823)
check('on, Limsa 65644: offer 0 -> accept scene 1 -> accept with deferExit -> quest-result + EventFinish -> host pending -> one ready command',
      got and [struct.unpack_from('<H', p, 0xc)[0] for n, _, p, _ in b.c.sent if n == 'EventPlay'] == [0, 1] and names(b).count('EventFinish') == 1 and commands(b) == [oex.READY],
      (b.link.msgs, b.logs))

# ACN uses a trial row. A synthetic pending message tests ordering only, not the arrival location.
env(exit=1, opening=1, intro=1, scenes=1)
os.environ.update(OF_QUEST_TRIAL='65643,65645', OF_QUEST_ALLOW_HANDOVER='1')
b = bridge(181, state(26, [65643]))
intro_accept(b, BADERON, 65645, 1)
check('ACN sends one deferred accept', len(accepts(b)) == 1 and accepts(b)[0].get('deferExit') is True, b.logs)
host_pending(b, 65645, 128, 0)
answer(b, ctx=-1)
check('ACN stale accept cannot release a held exit', not commands(b) and 65645 not in b.evmirror.active and 65645 in b.evflow.open)
entry = dict(slot=0, quest=65645, seq=1, flags=0, acceptJob=26, vars=[0] * 6)
for bad_vars in (None, [0] * 5, [0] * 5 + [256], [0] * 5 + [False]):
    answer(b, entry=dict(entry, vars=bad_vars))
check('ACN incomplete journal cannot release a held exit', not commands(b) and 65645 not in b.evmirror.active and 65645 in b.evflow.open)
answer(b, entry=entry)
before = list(b.timeline)
answer(b, entry=entry)
check('ACN valid accept finishes once before ready, duplicate does nothing',
      names(b).count('EventFinish') == 1 and commands(b) == [oex.READY] and before == b.timeline
      and before[-1] == ('rules', 'command', oex.READY) and 65645 in b.evmirror.active and not b.evflow.open, b.timeline[-6:])

# ============================================================================================== 4. on: EventFinish in a LATER step (SceneRun shape)
env(exit=1, opening=1, scenes=1)
b = bridge(182, state(THM, []))
talk(b, WYMOND, 66130)
ret(b, 66130, 0, [1, 0, 0])
acc = accepts(b)
answer(b)
host_pending(b, 66130, 130, 0)          # hand-made: the real host holds only the quests of exits.json; the front's rule is the same for any quest
check('on, later shape: the accept (sent after scene 0) carries the key; after the quest-result and the host message the event is still open '
      '(scene 1 playing): NO command', len(acc) == 1 and acc[0].get('deferExit') is True and 66130 in b.evflow.open and commands(b) == [] and 'EventFinish' not in names(b), names(b))
ret(b, 66130, 1, [])
check('on, later shape: still open during scene 2: no command', commands(b) == [] and 66130 in b.evflow.open)
ret(b, 66130, 2, [])
tl = b.timeline
i_fin = [i for i, t in enumerate(tl) if t[:2] == ('client', 'EventFinish')]
i_cmd = [i for i, t in enumerate(tl) if t == ('rules', 'command', oex.READY)]
check('on, later shape: the step that sends the one EventFinish is followed by exactly one ready command',
      len(i_fin) == 1 and len(i_cmd) == 1 and i_cmd[0] > i_fin[0] and commands(b) == [oex.READY], tl[-6:])
b._events_apply(evf.Step())
check('on, later shape: nothing more afterwards', commands(b) == [oex.READY])

# ============================================================================================== 5. decline, refusal, mixed switches, zone change
env(exit=1, opening=1, intro=1, scenes=1)
b = bridge(182, state(THM, [66130]))
talk(b, MOMODI, 66106)
ret(b, 66106, 0, [0, 0, 0])
check('decline (offer returns 0): no scene 50, no accept, the event is finished, no command',
      [struct.unpack_from('<H', p, 0xc)[0] for n, _, p, _ in b.c.sent if n == 'EventPlay'] == [0] and accepts(b) == [] and names(b).count('EventFinish') == 1 and commands(b) == [])
b = bridge(182, state(THM, [66130]))
intro_accept(b, MOMODI, 66106, 50)
answer(b, accepted=False, reason='level', entry=None)
check('rules refusal: one EventFinish, the host sends no pending message, so no command', names(b).count('EventFinish') == 1 and commands(b) == [])
b = bridge(182, state(THM, [66130]))
intro_accept(b, MOMODI, 66106, 50)
answer(b)
check('front on, host WITHOUT the switch: the accept carried the key, the host answered with the quest-result only (it moves at accept time as before): '
      'the front never sends the command', accepts(b)[0].get('deferExit') is True and commands(b) == [])
env(exit=1, opening=1, scenes=1)
b = bridge(182, state(THM, []))
talk(b, WYMOND, 66130)
ret(b, 66130, 0, [1, 0, 0])
answer(b)
host_pending(b, 66130, 130, 0)
held = getattr(b.evflow, oex.ATTR, None)
b._events_reset()
b._events_apply(evf.Step())
check('a zone change while the marker is set (the flow is dropped) forgets it: no command', held == 66130 and b.evflow is None and commands(b) == [])
b = bridge(182, state(THM, [66130]))
b.evflow = None
host_pending(b, 66106, 130, 4110794)
check('a pending message with no event flow at all (nothing can be open) sends the command at once', commands(b) == [oex.READY])
b = bridge(182, state(THM, [66130]))
b.on_rules(dict(type='opening-exit', state='moved', questId=66106))
check('an unknown host state is logged and ignored', commands(b) == [] and any('unknown host state' in x for x in b.logs))

# ============================================================================================== 6. hooks and data
src = open(os.path.join(HERE, 'bridge_front.py'), encoding='utf-8').read().splitlines()
uses = [i for i, l in enumerate(src) if re.search(r'\boex\.(tag_rules|after_step)\(', l)]
check('bridge_front.py: tag_rules and after_step each sit right under a line that tests `oex is not None and oex.on()`; on_host under `oex is not None`',
      len(uses) == 2 and all('oex is not None and oex.on()' in src[i - 1] for i in uses)
      and [src[i - 1].strip() for i, l in enumerate(src) if 'oex.on_host(' in l] == ['if oex is not None:'])
ef = open(os.path.join(HERE, 'event_flow.py'), encoding='utf-8').read()
check('event_flow.py has no opening-exit hook (the accept scene is intro_tour\'s; no scene is appended to any interaction)', 'opening_exit' not in ef and 'oex' not in ef)
PY = sys.executable
r = subprocess.run([PY, '-B', os.path.join(ROOT, 'tools', 'original-client', 'opening', 'build_opening_exits.py'), '--check'], capture_output=True, text=True,
                   env=dict(os.environ, PYTHONIOENCODING='utf-8'), cwd=ROOT)
check('data/original-client/opening/exits.json is what its builder writes (--check; every PopRange id is in the city pack\'s markers)', r.returncode == 0, r.stdout + r.stderr)
with open(os.path.join(ROOT, 'data', 'original-client', 'opening', 'exits.json'), encoding='utf-8') as f:
    EXITS = {e['quest']: e for e in json.load(f)['exits']}
with open(os.path.join(ROOT, 'data', 'original-client', 'quests', 'intro-tour.json'), encoding='utf-8') as f:
    INTRO = {q['questId']: q for q in json.load(f)['quests']}
check('exits.json: the same seven quests as intro-tour.json; afterAcceptScene equals the intro accept scene where the Lua defines one (Ul\'dah / Gridania 50); '
      'Limsa has none and is labelled INFERRED candidate; rows carry ids only (no coordinates)',
      set(EXITS) == set(INTRO) and all(e['afterAcceptScene'] in (None, INTRO[q]['scenes']['accept']) for q, e in EXITS.items())
      and sorted(q for q, e in EXITS.items() if e['afterAcceptScene'] is None) == [65644] and EXITS[65644]['label'].startswith('INFERRED candidate')
      and all(e['openingTerritory'] == INTRO[q]['issuer']['territoryId'] and e['cityTerritory'] == INTRO[q]['receiver']['territoryId'] for q, e in EXITS.items())
      and not any(k in e for e in EXITS.values() for k in ('position', 'x', 'facing', 'rotation'))
      and {e['popRange'] for e in EXITS.values()} == {4110794, 2280858, 4127823})

print('OPENING EXIT CHECKS %d/%d' % (sum(R), len(R)))
sys.exit(0 if all(R) else 1)
