"""E26-live2 engineering checks (no sockets, no client, no rules host). Nothing here proves client behaviour; the live record is
docs/original-client-play.md "E26-live2" (play-1797094550-front.log).

1. Declined offer on the SceneRun path: the real 66130 scene map (plan 0 -> 1 'any' -> 2 'any') and the logged scene-0 returns
   ([0, 0, 0] on Esc, [1, 0, 0] on accept, op 486 payloads of play-1797094550-front.log lines 2105 / 2533) through EventFlow:
   a decline sends one EventFinish, no EventPlay for scene 1, no accept rule; an accept still sends the accept rule.
2. An explicit decline branch (65881: scene 2 when return != 1, role 'declined') still plays after a decline (unchanged).
3. SceneRun unit level: unconditional follow-ups are skipped after a decline, conditional ones still match.
4. EnterTerritory default: OF_OPENING_ENTER unset -> arg = territory id; explicit off -> arg 0 (unhandled_start_step).
5. Duty director: arg 0 by default, territory id only with OF_DUTY_ENTER_ARG=1 (unhandled safety net and bridge_front._duty_event).
Run: python -B test_e26_live2.py (the suite runner does)."""
import argparse
import os
import struct
import sys
import threading
import types

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
for k in ('OF_OPENING_ENTER', 'OF_DUTY_ENTER_ARG', 'OF_QUEST_ALLOW_HANDOVER', 'OF_QUEST_SCENE_FLAGS', 'OF_QUEST_CUTSCENE_FLAGS', 'OF_QUEST_INTRO',
          'OF_OPENING', 'OF_SCENES_NEW', 'OF_DUTY', 'OF_DUTY_INTRO', 'OF_QUEST_TRIAL'):
    os.environ.pop(k, None)

import event_flow as F        # noqa: E402
import event_packets as ep    # noqa: E402
import scene_flow as SF       # noqa: E402

R = []


def check(name, ok, info=''):
    R.append(bool(ok))
    print('%s %s%s' % ('PASS' if ok else 'FAIL', name, '' if ok else '  -> %r' % (info,)))


DATA = os.path.join(ROOT, 'data', 'original-client')
SCENE_DOCS = SF.SceneDocs(os.path.join(DATA, 'quests', 'scenes'))
SHOPS = F.load_shops(os.path.join(DATA, 'items', 'shops.json'))
Q66130 = 0x10252
Q65881 = 65881 | 0x10000


def flow_for(territory, level=1, completed=()):
    plans = F.QuestPlans.load(os.path.join(DATA, 'quests', 'playable.json'), scenes_new=True)
    m = F.QuestMirror()
    m.level = level
    m.completed = set(completed)
    table = F.NpcTable.load(os.path.join(DATA, 'npcs', '%d.json' % territory))
    return F.EventFlow(table, plans, m, SHOPS, scene_docs=SCENE_DOCS), table


def entity_of(table, base):
    n = table.by_base[base][0]
    aid = 0x41000000 + base % 100000
    table.spawned[aid] = ('npc', n)
    return aid


def kinds(step):
    out = []
    for name, op, payload in step.packets:
        if name == 'EventPlay':
            out.append(('play', ep.decode_event_play(payload)['scene']))
        elif name in ('EventStart', 'EventFinish'):
            out.append((name, None))
        else:
            out.append((name, None))
    return out


def logged_486(hexstr):
    """the op 486 payload as logged (event u32, scene u16, u8, count u8, results u32[])"""
    b = bytes.fromhex(hexstr)
    handler, scene = struct.unpack_from('<IH', b, 0)
    status, count = b[6], b[7]
    params = list(struct.unpack_from('<%dI' % count, b, 8))
    return handler, scene, status, params


# ============================================================================================== 1. 66130 decline / accept through EventFlow
ESC = '520201000000000300000000000000000000000000000000'      # play-1797094550-front.log:2105 (Esc on the offer)
YES = '520201000000000301000000000000000000000000000000'      # play-1797094550-front.log:2533 (accepted)
h, sc, stt, prm = logged_486(ESC)
check('logged 486 (Esc) decodes to 66130 scene 0 params [0, 0, 0]', (h, sc, prm) == (Q66130, 0, [0, 0, 0]), (h, sc, prm))
h2, sc2, stt2, prm2 = logged_486(YES)
check('logged 486 (accept) decodes to 66130 scene 0 params [1, 0, 0]', (h2, sc2, prm2) == (Q66130, 0, [1, 0, 0]), (h2, sc2, prm2))

for label, payload in (('Esc', ESC), ('accept', YES)):
    flow, table = flow_for(182)
    npc = entity_of(table, 1003987)
    s1 = flow.on_talk(npc, Q66130)
    k1 = kinds(s1)
    started = ('EventStart', None) in k1 and ('play', 0) in k1
    hh, scn, st_, pp = logged_486(payload)
    s2 = flow.on_scene_return(hh, scn, st_, pp)
    k2 = kinds(s2)
    accept_rules = [r for r in s2.rules if r.get('op') == 'accept']
    if label == 'Esc':
        check('66130 offer (SceneRun over the real scene map) starts with scene 0', started, k1)
        check('66130 Esc ([0]): exactly one EventFinish, no EventPlay for scene 1 or 2, no accept rule, session closed',
              k2.count(('EventFinish', None)) == 1 and not any(k == 'play' for k, _ in k2) and not accept_rules and Q66130 not in flow.open,
              (k2, s2.rules, s2.notes))
        check('66130 Esc: the declined note names the skipped plan', any('declined' in n and 'skipped' in n for n in s2.notes), s2.notes)
        s3 = flow.on_scene_return(hh, 1, 0, [1, 0, 0])
        check('66130 Esc: a late return for scene 1 sends nothing', not s3.packets and not s3.rules, (kinds(s3), s3.rules))
    else:
        check('66130 accept ([1]): the accept rule goes to the rules host (scenes 1 and 2 follow after its answer, as before)',
              len(accept_rules) == 1 and accept_rules[0].get('questId') == 66130 and ('EventFinish', None) not in k2, (k2, s2.rules, s2.notes))

# ============================================================================================== 2. explicit decline branch (65881)
doc = SCENE_DOCS.get(65881)
it = next(m for m in doc['interactions'] if m['sequence'] == 0)
run = SF.SceneRun(65881, it, Q65881, 0x41000001)
run.start()
st = run.on_return(0, [0])
pl = [ep.decode_event_play(p)['scene'] for n, o, p in st.packets if n == 'EventPlay']
check('65881 decline: the explicit decline scene 2 (when return != 1) still plays, no accept', pl == [2] and not st.rules and not run.done, (pl, st.rules))
st = run.on_return(2, [])
check('65881 decline: the decline reply then finishes once', [n for n, o, p in st.packets] == ['EventFinish'] and run.done and not st.rules)

# ============================================================================================== 3. SceneRun unit: 'any' follow-ups skipped after a decline
it66130 = next(m for m in SCENE_DOCS.get(66130)['interactions'] if m['sequence'] == 0)
run = SF.SceneRun(66130, it66130, Q66130, 0x41000002)
run.start()
st = run.on_return(0, [])
check('SceneRun 66130: an empty return on the offer is a decline (no accept, finished, no scene 1)',
      [n for n, o, p in st.packets] == ['EventFinish'] and run.done and not st.rules and run.outcome.get('offerAccepted') is False, st.packets)
run = SF.SceneRun(66130, it66130, Q66130, 0x41000002)
run.start()
st = run.on_return(0, [1])
pl = [ep.decode_event_play(p)['scene'] for n, o, p in st.packets if n == 'EventPlay']
check('SceneRun 66130: an accept plays scene 1 and emits the accept rule (unchanged)', pl == [1] and [r['op'] for r in st.rules] == ['accept'], (pl, st.rules))
n_any = 0
for qid in (65575, 65613, 65643, 66087, 66130, 66391, 69412):
    d = SCENE_DOCS.get(qid)
    if not d:
        continue
    for m in d['interactions']:
        if m['sequence'] != 0 or not any(s['role'] == 'offer' for s in m['scenes']):
            continue
        r = SF.SceneRun(qid, m, qid | 0x10000, 0x41000003)
        r.start()
        o = next(s['scene'] for s in m['scenes'] if s['role'] == 'offer')
        if r.cur != o:
            continue
        s = r.on_return(o, [0])
        n_any += 1
        if not ([n for n, _, _ in s.packets] == ['EventFinish'] and not s.rules):
            check('decline finishes at once for %d' % qid, False, s.packets)
check('the offer plans with unconditional follow-ups (65575, 65613, 65643, 66087, 66130, 66391, 69412): a decline finishes at once', n_any >= 5, n_any)

# ============================================================================================== 4. EnterTerritory default arg
D_OPEN = ep.decode_client(506, bytes.fromhex('0300130000000000'))
DIRECTOR = 0x80030004
D_DIR = ep.decode_client(506, struct.pack('<I', DIRECTOR) + bytes(4))


def fin_arg(step):
    p = next(p for n, o, p in step.packets if n == 'EventFinish')
    return struct.unpack_from('<IBBxxI', p, 0)[3]


def start_arg(step):
    return ep.decode_event_start(next(p for n, o, p in step.packets if n == 'EventStart'))['arg']


os.environ.pop('OF_OPENING_ENTER', None)
st = F.unhandled_start_step(D_OPEN, 0x10000005, 182)
check('OF_OPENING_ENTER unset: opening 506 answered with arg 182 on both packets (MEASURED-live default)',
      start_arg(st) == 182 and fin_arg(st) == 182 and any('MEASURED-live' in n for n in st.notes), st.notes)
os.environ['OF_OPENING_ENTER'] = 'off'
st = F.unhandled_start_step(D_OPEN, 0x10000005, 182)
check('OF_OPENING_ENTER=off: the old arg-0 bytes and only the old note', start_arg(st) == 0 and fin_arg(st) == 0 and len(st.notes) == 1, st.notes)
os.environ.pop('OF_OPENING_ENTER', None)

# ============================================================================================== 5. duty director arg (default off)
check('director handler test value is 0x8003xxxx', F.is_director_handler(DIRECTOR) and not F.is_director_handler(0x130003) and not F.is_director_handler(0x80034))
st = F.unhandled_start_step(D_DIR, 0x10000005, 1036)
check('safety net: a director EnterTerritory keeps arg 0 by default (unmeasured), even with the new opening default',
      start_arg(st) == 0 and fin_arg(st) == 0 and len(st.notes) == 1, st.notes)
os.environ['OF_DUTY_ENTER_ARG'] = '1'
st = F.unhandled_start_step(D_DIR, 0x10000005, 1036)
check('safety net: OF_DUTY_ENTER_ARG=1 -> director arg 1036 on both packets with an UNMEASURED note',
      start_arg(st) == 1036 and fin_arg(st) == 1036 and any('UNMEASURED' in n for n in st.notes), st.notes)
os.environ['OF_OPENING_ENTER'] = 'off'
st = F.unhandled_start_step(D_DIR, 0x10000005, 1036)
check('OF_DUTY_ENTER_ARG=1 is independent of OF_OPENING_ENTER=off', start_arg(st) == 1036, st.notes)
os.environ.pop('OF_OPENING_ENTER', None)
os.environ.pop('OF_DUTY_ENTER_ARG', None)

import bridge_front as bf     # noqa: E402


class FakeConn:
    def __init__(self):
        self.sent = []

    def ipc(self, name, payload, opcode=None, src=None):
        self.sent.append((name, opcode, bytes(payload)))


def duty_bridge(territory=1036):
    b = object.__new__(bf.BridgeConn)
    b.c = FakeConn(); b.lock = threading.RLock(); b.logs = []; b.L = b.logs.append
    b.a = argparse.Namespace(territory=territory)
    b.player = 0x10000005
    b.duty_director = types.SimpleNamespace(handler=DIRECTOR, time_limit_s=1800, commenced=True, commence=lambda: [])
    b._duty_on = lambda: True
    b._scene_hold = lambda *a, **k: None
    b._conditions_release = lambda *a, **k: None
    b._dsend = lambda *a, **k: None
    return b


if getattr(bf, 'ddr', None) is not None:
    os.environ.pop('OF_DUTY_INTRO', None)
    for on in (False, True):
        if on:
            os.environ['OF_DUTY_ENTER_ARG'] = '1'
        b = duty_bridge()
        consumed = b._duty_event(506, struct.pack('<I', DIRECTOR) + bytes(4))
        s_ = ep.decode_event_start(next(p for n, o, p in b.c.sent if n == 'EventStart'))
        b._duty_event(486, ep.encode_client(486, (DIRECTOR, 1, 0, [0, 0, 0])))
        f_ = [struct.unpack_from('<IBBxxI', p, 0) for n, o, p in b.c.sent if n == 'EventFinish']
        want = 1036 if on else 0
        check('_duty_event (OF_DUTY_ENTER_ARG %s): director EventStart arg %d, intro EventFinish arg %d' % ('=1' if on else 'unset', want, want),
              consumed and s_['type'] == 15 and s_['arg'] == want and len(f_) == 1 and f_[0][3] == want
              and (any('DIRECTOR enter arg 1036' in x for x in b.logs) == on), (s_, f_, b.logs))
        b = duty_bridge()
        b.duty_intro = True
        b._duty_intro_fallback(b.duty_director)
        f_ = [struct.unpack_from('<IBBxxI', p, 0) for n, o, p in b.c.sent if n == 'EventFinish']
        check('_duty_intro_fallback (OF_DUTY_ENTER_ARG %s): EventFinish arg %d' % ('=1' if on else 'unset', want), len(f_) == 1 and f_[0][3] == want, f_)
    os.environ.pop('OF_DUTY_ENTER_ARG', None)
else:
    check('duty_director module loaded in bridge_front (needed for the director checks)', False)

print('E26 LIVE2 CHECKS %d/%d' % (sum(R), len(R)))
sys.exit(0 if all(R) else 1)
