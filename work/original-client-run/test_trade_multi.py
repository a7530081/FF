"""E27-handover engineering checks for trade_multi.py (switch OF_QUEST_TRADE_MULTI=1 with OF_QUEST_ALLOW_HANDOVER=1 and OF_SCENES_NEW=1,
default off), its data (data/original-client/quests/trade-multi.json, trial/66207.json, trial/65856.json; generator
work/e26/tools/build_trade_multi.py) and its three guarded lines in event_flow.py. No sockets, no client, no rules host: bridge_front.BridgeConn
methods run on a fake connection, the client's packets and the rules answers are synthetic. Run: python -B test_trade_multi.py.

Nothing here proves client behaviour. The trade-window carrier (cancel [] / confirm [1] after the quest tail) is MEASURED-live only for the
intro NpcTrade of 66104; for these quests it is INFERRED. Live steps: work/e26/live/trade-multi.md."""
import argparse
import copy
import hashlib
import importlib.util
import itertools
import json
import os
import struct
import subprocess
import sys
import threading
import types

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
QDIR = os.path.join(ROOT, 'data', 'original-client', 'quests')
OWN = ('OF_QUEST_TRADE_MULTI', 'OF_QUEST_ALLOW_HANDOVER', 'OF_SCENES_NEW', 'OF_QUEST_TRIAL')
# the checks set the switches themselves; a value left in the calling shell must not reach them
for k in OWN + ('OF_QUEST_EOBJ', 'OF_QUEST_EOBJ_CAST', 'OF_QUEST_EOBJ_SPAWN', 'OF_QUEST_EOBJ_SPAWN_HANDLER', 'OF_QUEST_BATTLE', 'OF_QUEST_EVENT_ENEMIES',
                'OF_QUEST_EMOTE', 'OF_SCENE_PROBE', 'OF_QUEST_INTRO', 'OF_OPENING', 'OF_NPC_SPAWN', 'OF_NPC_EOBJ', 'OF_EVENTS', 'OF_TRAVEL',
                'OF_QUEST_CUTSCENE_FLAGS', 'OF_QUEST_RANGE', 'OF_ROOM_WARP', 'OF_QUEST_SCENE_FLAGS', 'OF_OPENING_EXIT', 'OF_SWITCHTALK_SCENE'):
    os.environ.pop(k, None)

import bridge_front as bf         # noqa: E402
import event_flow as evf          # noqa: E402
import event_packets as ep        # noqa: E402
import scene_flow as sf           # noqa: E402
import trade_multi as tm          # noqa: E402

R = []


def check(name, ok, info=''):
    R.append(bool(ok))
    print(('PASS ' if ok else 'FAIL ') + name + ((' :: ' + str(info)) if info and not ok else ''))


def env(**kw):
    """Set exactly these switches (keys without the OF_ prefix); the others of this lane are cleared."""
    for k in OWN:
        os.environ.pop(k, None)
    for k, v in kw.items():
        if v is not None:
            os.environ['OF_' + k] = str(v)


def sha(path):
    with open(path, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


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
        self.conn = None

    def send(self, **m):
        self.msgs.append(m)


def entry(quest, seq, slot=0, counters=None):
    counters = counters or {}
    return dict(slot=slot, quest=quest, seq=seq, flags=0, acceptJob=3, vars=list(evf.quest_vars(counters)) if counters else [0] * 6, counters=counters)


def bridge(territory, active=(), completed=(), level=10):
    b = object.__new__(bf.BridgeConn)
    b.c = FakeConn(); b.lock = threading.RLock(); b.logs = []; b.L = b.logs.append
    b.link = FakeLink(); b.a = argparse.Namespace(territory=territory, e3_load=set(), e3_move=False)
    b.free = list(range(1, 200)); b.next_id = 0x40000001; b.pos = (0.0, 0.0, 0.0); b.rot = 0.5
    b.in_world = True; b.zoning = False; b.evflow = None; b.evmirror = None; b.player = 0x10000005
    b.actors = {}; b.models = {}
    b.send = lambda name, payload, src=None: b.c.sent.append((name, None, bytes(payload), src))
    b.r_quest_state(dict(type='quest-state', active=[entry(q, s, slot=i) for i, (q, s) in enumerate(active)], completed=list(completed), attuned=[],
                         level=level, jobId=3))
    b.build_logs = list(b.logs)
    b.c.sent.clear(); b.link.msgs.clear(); b.logs.clear()
    return b


def talk(b, target, handler):
    b._events_client(766, struct.pack('<QII', target, handler, 0))


def ret(b, handler, scene, params, status=0):
    op = 710 if len(params) <= 2 else 486
    b._events_client(op, ep.encode_client(op, (handler, scene, status, params)))


def answer(b, **kw):
    q = [m for m in b.link.msgs if m.get('type') == 'quest-op'][-1]
    m = dict(type='quest-result', ctx=q['ctx'], op=q['op'], questId=q['questId'], accepted=True, reason=None, slot=0, entry=None, cleared=False,
             completeFlag=False, reward=None, updated=[])
    m.update(kw)
    b.r_quest_result(m)
    return q


def plays(b):
    return [struct.unpack_from('<H', p, 0xc)[0] for n, _, p, _ in b.c.sent if n == 'EventPlay']


def finishes(b):
    """(handler, type, result, arg) of every EventFinish sent."""
    return [struct.unpack_from('<IBBxxI', p, 0) for n, _, p, _ in b.c.sent if n == 'EventFinish']


def starts(b):
    return [n for n, _, _, _ in b.c.sent if n == 'EventStart']


def ops(b):
    return [m for m in b.link.msgs if m.get('type') == 'quest-op']


def obj(instance, typ=1):
    return (typ << 32) | instance


def snapshot(b):
    return ([(n, o, p) for n, o, p, _ in b.c.sent], [{k: v for k, v in m.items()} for m in b.link.msgs], b.build_logs + b.logs)


def npc_index(t):
    return {n['enpcBaseId']: n for n in evf.load_json(os.path.join(bf.DATA, 'npcs', '%d.json' % t))['npcs']}


TABLE_PATH = os.path.join(QDIR, 'trade-multi.json')
TABLE = {q['questId']: q for q in evf.load_json(TABLE_PATH)['quests']}
SCENE_DIR = os.path.join(QDIR, 'scenes')
WATCH = [os.path.join(QDIR, 'playable.json'), os.path.join(SCENE_DIR, '66003.json'), os.path.join(SCENE_DIR, '65938.json'),
         os.path.join(SCENE_DIR, '66207.json'), os.path.join(QDIR, 'trial', '66003.json'), os.path.join(QDIR, 'trial', '65938.json')]
HASH_BEFORE = {p: sha(p) for p in WATCH}
NPC = {t: npc_index(t) for t in (134, 138, 140, 141, 145)}
GUARDS = [n['enpc'] for n in TABLE[66207]['trades'][0]['npcs']]
GUARD_SCENES = {n['enpc']: (n['tradeScene'], n['afterScene']) for n in TABLE[66207]['trades'][0]['npcs']}
EF_RESULT = evf.FINISH_RESULT

# ---------------------------------------------------------------------------------------------- data
spec = importlib.util.spec_from_file_location('build_trade_multi', os.path.join(ROOT, 'work', 'e26', 'tools', 'build_trade_multi.py'))
gen = importlib.util.module_from_spec(spec); spec.loader.exec_module(gen)
built = gen.build()
check('trade-multi.json, trial/66207.json and trial/65856.json are exactly what build_trade_multi.py writes (%d files)' % len(built),
      len(built) == 4 and all(os.path.isfile(p) and open(p, encoding='utf-8', newline='').read() == gen.text(o) for p, o in built.items()))
check('the generator writes only the table, two trials and the paired QB18 scene document',
      sorted(os.path.relpath(p, QDIR).replace('\\', '/') for p in built) == ['trade-multi.json', 'trial/65856.json', 'trial/66207.json', 'trial/scenes/65856.json'])
check('66039 stays outside trade-multi and uses its own trial',
      66039 not in TABLE and [b['questId'] for b in evf.load_json(TABLE_PATH)['blocked']] == [66039]
      and evf.load_json(os.path.join(QDIR, 'trial', '66039.json'))['trial']['stoneItem']==2000369)
DEFS = {q['questId']: q for q in evf.load_json(os.path.join(QDIR, 'definitions-e25d.json'))['quests']}
check('rows: 66207 / 65856 per-npc with every target NPC once (names verbatim from the definitions); 66003 / 65938 single report trades',
      [TABLE[q]['trades'][0]['mode'] for q in (66207, 65856, 66003, 65938)] == ['per-npc', 'per-npc', 'single', 'single']
      and all([(n['enpc'], n['name']) for n in TABLE[q]['trades'][0]['npcs']]
              == [(n['enpcBaseId'], n['name']) for n in next(s for s in DEFS[q]['steps'] if s['seq'] == TABLE[q]['trades'][0]['seq'])['targetEnpc']]
              for q in (66207, 65856))
      and TABLE[66207]['name'] == DEFS[66207]['name'] == '美味的慰勞品' and TABLE[65856]['name'] == '成功的兩面')
TRIAL = {q: evf.load_json(os.path.join(QDIR, 'trial', '%d.json' % q)) for q in (66207, 65856)}
for qid, plan in TRIAL.items():
    row = TABLE[qid]
    check('valid delivery table %d' % qid, tm._matches(plan, row) and not tm._index({'quests': [row, row]}))
    for key, value in [('need', 1), ('mode', 'single'), ('counter', row['trades'][0]['itemVar'])]:
        bad = copy.deepcopy(row)
        bad['trades'][0][key] = value
        check('reject %s mismatch %d' % (key, qid), not tm._index({'quests': [bad]}))
    bad = copy.deepcopy(row)
    bad['trades'][0]['npcs'][0]['enpc'] = 999999
    check('refuse wrong delivery target %d' % qid, not tm._matches(plan, bad))
check('65856 upgraded independently of the 66207 pilot',
      TRIAL[65856]['trial']['cookieBattle'] == 18 and TRIAL[65856]['sceneMapFile'] == 'trial/scenes/65856.json'
      and 'cookieBattle' not in TRIAL[66207]['trial'])
check('the two trial files carry the closed token hand-over-multi and no kill row',
      TRIAL[66207]['capabilities'] == ['hand-over', tm.TOKEN] and TRIAL[65856]['capabilities'] == ['hand-over', 'quest-battle', tm.TOKEN]
      and all(not s['kills'] for q in TRIAL.values() for s in q['steps']))
check('the token is in neither capability list, and the two lists are still identical (tools/claude/check_capabilities.py)',
      tm.TOKEN not in evf.SUPPORTED_CAPABILITIES and evf.SUPPORTED_CAPABILITIES == {'guild-join', 'scene-zone-move', 'hand-over', 'cutscene', 'quest-var-sync', 'quest-battle', 'event-abort-cleanup'}
      and subprocess.run([sys.executable, '-B', os.path.join(ROOT, 'tools', 'claude', 'check_capabilities.py'), '--root', ROOT],
                         capture_output=True).returncode == 0)

# ---------------------------------------------------------------------------------------------- off: byte-identical
env()
check('unset: off, nothing ready, describe still names the switch', not tm.on() and not tm.ready() and tm.SWITCH in tm.describe())


def legacy_walk(qid, territory, seq, npc, level, done, follow):
    """A legacy hand-over through the bridge (OF_SCENES_NEW=1 + OF_QUEST_ALLOW_HANDOVER=1, trade switch off)."""
    b = bridge(territory, active=[(qid, seq)], completed=done, level=level)
    talk(b, obj(NPC[territory][npc]['instanceId']), qid)
    first = plays(b)[-1] if plays(b) else None
    if first is not None:
        ret(b, qid, first, [1, 0, 0])
        if ops(b):
            answer(b, entry=entry(qid, follow))
        if len(plays(b)) > 1:
            ret(b, qid, plays(b)[-1], [0, 0])
    return snapshot(b), b


WALKS = [(65839, 141, 1, 1001455, 4, [66086], 255), (65839, 141, 255, 1001541, 4, [66086], 255), (66155, 145, 1, 1003964, 18, [66154], 2),
         (65864, 140, 255, 1002061, 10, [66159], 255)]
env(SCENES_NEW='1', QUEST_ALLOW_HANDOVER='1')
with_module = [legacy_walk(*w) for w in WALKS]
saved = evf.tm
try:
    evf.tm = None
    without = [legacy_walk(*w) for w in WALKS]
finally:
    evf.tm = saved
check('off: the 65839 / 66155 / 65864 hand-over walks send exactly the same packets, rules messages and log lines with the hooks present',
      [w[0] for w in with_module] == [w[0] for w in without] and all(w[0][0] for w in with_module),
      [len(w[0][0]) for w in with_module])
check('off: the legacy deliver-item confirm still sends hand-over (no talk), as before',
      [m['op'] for m in ops(with_module[0][1])] == ['hand-over'] and not hasattr(with_module[0][1].evflow, 'trade_done'))
env(SCENES_NEW='1', QUEST_ALLOW_HANDOVER='1', QUEST_TRIAL='66207,65856,66003,65938')
b_on_mod = bridge(141, completed=[66131, 65843], level=10)
avail_mod = {q: evf._available(b_on_mod.evflow.plans, b_on_mod.evmirror, q) for q in b_on_mod.evflow.plans.quests}
evf.tm = None
try:
    b_no_mod = bridge(141, completed=[66131, 65843], level=10)
    avail_no = {q: evf._available(b_no_mod.evflow.plans, b_no_mod.evmirror, q) for q in b_no_mod.evflow.plans.quests}
    docs_no = {q: json.dumps(b_no_mod.evflow.scene_docs.get(q), sort_keys=True) for q in (66003, 65938, 66207)}
finally:
    evf.tm = saved
docs_mod = {q: json.dumps(b_on_mod.evflow.scene_docs.get(q), sort_keys=True) for q in (66003, 65938, 66207)}
check('off with trial files + OF_QUEST_ALLOW_HANDOVER: the offer list and the scene documents equal those without the module; 66207 / 65856 not offered',
      avail_mod == avail_no and docs_mod == docs_no and not avail_mod[66207] and not avail_mod[65856]
      and b_on_mod.build_logs == b_no_mod.build_logs and evf.unsupported_capabilities(b_on_mod.evflow.plans.get(66207)) == [tm.TOKEN])

# ---------------------------------------------------------------------------------------------- gate
env(SCENES_NEW='1', QUEST_TRIAL='66207', QUEST_TRADE_MULTI='1')
b = bridge(141, completed=[66131], level=4)
check('OF_QUEST_TRADE_MULTI without OF_QUEST_ALLOW_HANDOVER: not offered and one ignored line',
      not evf._available(b.evflow.plans, b.evmirror, 66207) and 'TRADE-MULTI ignored: needs OF_QUEST_ALLOW_HANDOVER=1 and OF_SCENES_NEW=1' in b.build_logs)
env(QUEST_TRIAL='66207', QUEST_TRADE_MULTI='1', QUEST_ALLOW_HANDOVER='1')
b = bridge(141, completed=[66131], level=4)
check('without OF_SCENES_NEW=1: the trial quest is not even added, nothing offered', 66207 not in b.evflow.plans.quests
      and any('TRADE-MULTI ignored' in x for x in b.build_logs))
env(SCENES_NEW='1', QUEST_TRIAL='66207,65856', QUEST_TRADE_MULTI='1', QUEST_ALLOW_HANDOVER='1')
b = bridge(141, completed=[66131, 65843], level=4)
check('all three switches: 66207 offered at Lv4 with 66131 done (token removed in memory only, plan copy marked tradeMulti); not before',
      evf._available(b.evflow.plans, b.evmirror, 66207) and b.evflow.plans.get(66207)['capabilities'] == ['hand-over']
      and b.evflow.plans.get(66207)['tradeMulti'] == [tm.TOKEN] and any('TRADE-MULTI quest 66207' in x and 'enabled' in x for x in b.build_logs)
      and evf.load_json(os.path.join(QDIR, 'trial', '66207.json'))['capabilities'] == ['hand-over', tm.TOKEN])
check('65856 stays off the offer list without QB18 instance support',
      not evf._available(b.evflow.plans, b.evmirror, 65856) and evf.unsupported_capabilities(b.evflow.plans.get(65856)) == ['quest-battle']
      and any('65856' in x and 'still closed by quest-battle' in x for x in b.build_logs))
b2 = bridge(141, completed=[], level=4)
check('66207 not offered while 66131 is not completed', not evf._available(b2.evflow.plans, b2.evmirror, 66207))
b.c.sent.clear()
talk(b, obj(NPC[141][1003995]['instanceId']), 66207)
check('accept at 帕帕夏恩 1003995 plays the offer scene 0', plays(b) == [0])
ret(b, 66207, 0, [1, 0, 0])
check('offer Yes sends quest-op accept (the rules seed the nibbles)', [m['op'] for m in ops(b)] == ['accept'])

# ---------------------------------------------------------------------------------------------- per-NPC delivery
ON = dict(SCENES_NEW='1', QUEST_TRIAL='66207', QUEST_TRADE_MULTI='1', QUEST_ALLOW_HANDOVER='1')
env(**ON)


def at_guard(b, npc):
    talk(b, obj(NPC[141][npc]['instanceId']), 66207)


bad_orders, talk_ops, early = [], [], []
for order in itertools.permutations(GUARDS):
    b = bridge(141, active=[(66207, 1)], completed=[66131], level=4)
    left = 3
    for i, npc in enumerate(order):
        tr, af = GUARD_SCENES[npc]
        before = len(b.c.sent)
        at_guard(b, npc)
        if plays(b)[-1:] != [tr]:
            bad_orders.append((order, i, 'trade scene', plays(b)))
        if i == 0:            # cancel first: [0, 0] is the 2-dword tail only, the window answer is []
            n_ops = len(ops(b))
            ret(b, 66207, tr, [0, 0])
            if len(ops(b)) != n_ops or finishes(b)[-1] != (66207, evf.EV_TALK, EF_RESULT, 0):
                bad_orders.append((order, 'cancel', finishes(b)[-1:], ops(b)[n_ops:]))
            at_guard(b, npc)
        ret(b, 66207, tr, [1, 0, 0])
        q = ops(b)[-1]
        if not (q['op'] == 'hand-over' and q['npc'] == npc and q['seq'] == 1 and q['raw'] == [1] and q['items'][0]['eventItemId'] == 2000463):
            bad_orders.append((order, i, 'op', q))
        left -= 1
        done = list(order[:i + 1])
        nxt = entry(66207, 1, counters={'UI8AH': i + 1, 'UI8CH': left}) if left else entry(66207, 255, counters={'UI8CL': 0})
        answer(b, entry=nxt, tradeDone=done if left else [])
        if plays(b)[-1] != af:
            bad_orders.append((order, i, 'after scene', plays(b)))
        ret(b, 66207, af, [0, 0])
        if finishes(b)[-1] != (66207, evf.EV_TALK, EF_RESULT, 0):
            bad_orders.append((order, i, 'finish', finishes(b)[-1]))
        if left and b.evmirror.active[66207]['seq'] != 1:
            early.append((order, i))
        if i == 0:            # the same guard again: finished by the front, no window, no rules op
            n_ops, n_play = len(ops(b)), len(plays(b))
            at_guard(b, npc)
            if len(ops(b)) != n_ops or len(plays(b)) != n_play or finishes(b)[-1] != (66207, evf.EV_TALK, EF_RESULT, 0):
                bad_orders.append((order, 'repeat', plays(b)[n_play:], ops(b)[n_ops:]))
    talk_ops += [m for m in ops(b) if m['op'] == 'talk']
    if b.evmirror.active[66207]['seq'] != 255 or len(starts(b)) != len(finishes(b)):
        bad_orders.append((order, 'end', b.evmirror.active[66207], len(starts(b)), len(finishes(b))))
check('6 orders of the three guards: cancel changes nothing (no op, EventFinish result %d), each confirm sends one hand-over for that NPC, '
      'the follow-up scene plays after the accept, a delivered guard is finished without a window, seq 255 only after the third' % EF_RESULT,
      not bad_orders and not early, (bad_orders[:3], early[:3]))
check('no permutation ever sends quest-op talk', not talk_ops, talk_ops[:2])

b = bridge(141, active=[(66207, 1)], completed=[66131], level=4)
at_guard(b, GUARDS[0]); ret(b, 66207, GUARD_SCENES[GUARDS[0]][0], [1, 0, 0])
answer(b, entry=entry(66207, 1, counters={'UI8AH': 1, 'UI8CH': 2}), tradeDone=[GUARDS[0]])
ret(b, 66207, GUARD_SCENES[GUARDS[0]][1], [0, 0])
b.evflow.trade_done.clear()          # a new zone flow forgets the list: the host's already-credited refusal is the guard
n_f = len(finishes(b))
at_guard(b, GUARDS[0]); ret(b, 66207, GUARD_SCENES[GUARDS[0]][0], [1, 0, 0])
answer(b, accepted=False, reason='already-credited', tradeDone=[GUARDS[0]])
check('front list lost: the window opens again, the host refuses already-credited, the event ends with result 0 and no follow-up scene',
      finishes(b)[n_f:] == [(66207, evf.EV_TALK, 0, 0)] and plays(b)[-1] == GUARD_SCENES[GUARDS[0]][0] and b.evflow.trade_done == {66207: {GUARDS[0]}})
n_f, n_p = len(finishes(b)), len(plays(b))
at_guard(b, GUARDS[0])
check('... and the refusal carried tradeDone, so the next talk is finished by the front', len(plays(b)) == n_p and len(finishes(b)) == n_f + 1)

# ---------------------------------------------------------------------------------------------- status / abort
cases = {}
for name, act in (('status', lambda b, tr: ret(b, 66207, tr, [1, 0, 0], status=0x32)), ('wrong-scene', lambda b, tr: ret(b, 66207, tr + 40, [1, 0, 0])),
                  ('no-item', None)):
    b = bridge(141, active=[(66207, 1)], completed=[66131], level=4)
    tr = GUARD_SCENES[GUARDS[1]][0]
    at_guard(b, GUARDS[1])
    if act:
        act(b, tr)
    else:
        ret(b, 66207, tr, [1, 0, 0]); answer(b, accepted=False, reason='no-item')
    cases[name] = (finishes(b), [m['op'] for m in ops(b)], starts(b))
check('client abort, wrong scene and a rules refusal (no-item) each end with exactly one EventFinish (handler / type / arg echoed, result 0)',
      all(f == [(66207, evf.EV_TALK, 0, 0)] and len(s) == 1 for f, _, s in cases.values())
      and cases['status'][1] == [] and cases['wrong-scene'][1] == [] and cases['no-item'][1] == ['hand-over'], cases)
b = bridge(141, active=[(66207, 255)], completed=[66131], level=4)
at_guard(b, GUARDS[2])
check('seq 255: a guard plays nothing (its report-step scene does not complete the step)', plays(b) == [] and finishes(b) == [(66207, evf.EV_TALK, EF_RESULT, 0)])
b.c.sent.clear()
talk(b, obj(NPC[141][1003995]['instanceId']), 66207)
ret(b, 66207, 10, [1, 0, 0])
check('report to 1003995: reward scene 10 sends complete', plays(b) == [10] and [m['op'] for m in ops(b)] == ['complete'])
answer(b, cleared=True, completeFlag=True, entry=None)
check('the completed quest drops its tradeDone list', 66207 not in b.evflow.trade_done)

# ---------------------------------------------------------------------------------------------- overlay (66003 / 65938)
fresh = sf.SceneDocs(SCENE_DIR)
plain = {q: copy.deepcopy(fresh.get(q)) for q in (66003, 65938, 66207, 65856)}
env(SCENES_NEW='1', QUEST_TRADE_MULTI='1', QUEST_ALLOW_HANDOVER='1')
own = sf.SceneDocs(SCENE_DIR)
plans = evf.QuestPlans.load(os.path.join(QDIR, 'playable.json'), scenes_new=True)
flow = evf.EventFlow(evf.NpcTable.load(os.path.join(bf.DATA, 'npcs', '141.json')), plans, evf.QuestMirror(), {}, scene_docs=own)
flow2 = evf.EventFlow(evf.NpcTable.load(os.path.join(bf.DATA, 'npcs', '141.json')), plans, evf.QuestMirror(), {}, scene_docs=own)


def plan_of(doc, seq, actor):
    it = [m for m in doc['interactions'] if m['sequence'] == seq and m['actor']['id'] == actor]
    return [(p['scene'], p['playAfter'], (p['when'] or {}).get('value')) for p in it[0]['playPlan']] if len(it) == 1 else None


def others_equal(q, seq, actor):
    a = [json.dumps(m, sort_keys=True) for m in own.get(q)['interactions'] if not (m['sequence'] == seq and m['actor']['id'] == actor)]
    b_ = [json.dumps(m, sort_keys=True) for m in plain[q]['interactions'] if not (m['sequence'] == seq and m['actor']['id'] == actor)]
    return a == b_ and {k: v for k, v in own.get(q).items() if k != 'interactions'} == {k: v for k, v in plain[q].items() if k != 'interactions'}


it66003 = own.interaction(66003, 255, actor_id=1002631)
it65938 = own.interaction(65938, 255, actor_id=1003244)
check('overlay: 66003 seq 255 佛茹阿爾 plays [5, 94 when ret[0]==1]; scene 5 is an item-hand-over record with every key SceneRun reads',
      plan_of(own.get(66003), 255, 1002631) == [(5, None, None), (94, 5, 1)] and it66003['handsOverItems']
      and it66003['tradeItems'][0]['eventItemId'] == 2000347 and it66003['tradeItems'][0]['name'] == '潮濕的黑土'
      and all(k in next(sc for sc in it66003['scenes'] if sc['scene'] == 5)
              for k in ('role', 'isCutscene', 'cutscenes', 'handsOverItems', 'reward', 'startsQuestBattle', 'fadeOutWithoutFadeIn')))
check('overlay: 65938 seq 255 利爾夫 1003244 plays [6, 90]; the structure interaction is replaced, not shadowed',
      plan_of(own.get(65938), 255, 1003244) == [(6, None, None), (90, 6, 1)] and it65938['playPlan'][0]['scene'] == 6
      and len([m for m in own.get(65938)['interactions'] if m['sequence'] == 255 and m['actor']['id'] == 1003244]) == 1)
check('overlay: every other interaction (66003 seq 2 soils, 65938 seq 1 EObj 2001257 trade) and every other key is hash-equal to the scene map',
      others_equal(66003, 255, 1002631) and others_equal(65938, 255, 1003244)
      and json.dumps(own.get(66207), sort_keys=True) == json.dumps(plain[66207], sort_keys=True)
      and own.get(66207) is own.get(66207) and json.dumps(own.interaction(65938, 1, actor_id=2001257), sort_keys=True)
      == json.dumps(next(m for m in plain[65938]['interactions'] if m['sequence'] == 1 and m['actor']['id'] == 2001257), sort_keys=True))
check('install is idempotent per SceneDocs object (a second flow on the same documents does not wrap twice)',
      own.get(66003) is own.get(66003) and getattr(own, '_trade_multi_overlay', False) and flow2.trade_done == {})
env(SCENES_NEW='1')
check('switch off again: the same documents object returns the unpatched map', plan_of(own.get(66003), 255, 1002631) == [(94, None, None)]
      and plan_of(own.get(65938), 255, 1003244) == [(90, None, None)])

# 66003 report walk through the bridge (trial file is WP-B's; the trade row comes from trade-multi.json)
env(SCENES_NEW='1', QUEST_TRIAL='66003', QUEST_TRADE_MULTI='1', QUEST_ALLOW_HANDOVER='1')
b = bridge(134, active=[(66003, 255)], level=5)
talk(b, obj(NPC[134][1002631]['instanceId']), 66003)
p1 = plays(b)
ret(b, 66003, 5, [1, 0, 0])
o1 = [m['op'] for m in ops(b)]
answer(b, entry=entry(66003, 255, counters={'UI8BH': 0}), tradeDone=[1002631])
p2 = plays(b)
ret(b, 66003, 94, [1, 0, 0])
check('66003 on: trade scene 5, confirm -> hand-over, then reward scene 94 -> complete (INFERRED link)',
      p1 == [5] and o1 == ['hand-over'] and p2 == [5, 94] and [m['op'] for m in ops(b)] == ['hand-over', 'complete'])
b = bridge(134, active=[(66003, 255)], level=5)
talk(b, obj(NPC[134][1002631]['instanceId']), 66003); ret(b, 66003, 5, [0, 0])
check('66003 on: cancel the trade -> no rules op, no reward scene, EventFinish result %d' % EF_RESULT,
      plays(b) == [5] and ops(b) == [] and finishes(b) == [(66003, evf.EV_TALK, EF_RESULT, 0)])
# E28 live3: the trade echoes the item and quantity. Cancel the reward, then retry.
for reload in (False,True):
    b = bridge(134, active=[(66003, 255)], level=5)
    recipient = obj(NPC[134][1002631]['instanceId'])
    talk(b,recipient,66003)
    b._events_client(702, ep.encode_client(702, (66003,5,0,[1,2000347,3,0,0,0])))
    check('66003 live trade echo', len(ops(b))==1 and ops(b)[0]['raw']==[1,2000347,3,0])
    receipt = dict(entry(66003,255), reportTradeConfirmed=1002631)
    answer(b,entry=receipt,tradeDone=[1002631])
    ret(b,66003,94,[0,0])
    check('66003 cancel reward keeps only the handover', [m['op'] for m in ops(b)]==['hand-over'] and not b.evflow.open)
    if reload:
        b = bridge(134,active=[(66003,255)],level=5)
        b.r_quest_state(dict(type='quest-state',active=[receipt],completed=[66002],attuned=[],level=5,jobId=3))
    b.c.sent.clear(); b.link.msgs.clear()
    talk(b,recipient,66003)
    check('66003 reopen only the reward, reload=%s' % reload, plays(b)==[94] and not ops(b),plays(b))
    ret(b,66003,94,[1,4092,0,0])
    check('66003 resumed choice is the measured item ID', [(m['op'],m.get('choice')) for m in ops(b)]==[('complete',4092)])
env(SCENES_NEW='1', QUEST_TRIAL='66003', QUEST_ALLOW_HANDOVER='1')
b = bridge(134, active=[(66003, 255)], level=5)
talk(b, obj(NPC[134][1002631]['instanceId']), 66003)
check('66003 off: the report plays scene 94 directly, as before', plays(b) == [94])
env(SCENES_NEW='1', QUEST_TRIAL='65938', QUEST_TRADE_MULTI='1', QUEST_ALLOW_HANDOVER='1')
b = bridge(138, active=[(65938, 255)], level=10)
talk(b, obj(NPC[138][1003244]['instanceId']), 65938)
check('65938 on: 利爾夫 plays trade scene 6 first (initiator OPEN, labelled candidate)', plays(b) == [6])

for reload in (False, True):
    b = bridge(138, active=[(65938, 255)])
    recipient = obj(NPC[138][1003244]['instanceId'])
    talk(b, recipient, 65938)
    b._events_client(702, ep.encode_client(702, (65938,6,0,[1,2000342,1,0,0,0])))
    check('65938 one handover', [m['op'] for m in ops(b)] == ['hand-over'], ops(b))
    receipt = dict(entry(65938,255), reportTradeConfirmed=1003244)
    answer(b, entry=receipt, tradeDone=[1003244])
    check('65938 reward after receipt', plays(b)==[6,90], plays(b))
    ret(b,65938,90,[0,0])
    check('65938 cancelled reward', not b.evflow.open and len(ops(b))==1)
    if reload:
        b = bridge(138,active=[(65938,255)])
        b.r_quest_state(dict(type='quest-state',active=[receipt],completed=[65933],attuned=[],level=10,jobId=3))
    b.c.sent.clear(); b.link.msgs.clear()
    talk(b,recipient,65938)
    check('65938 reopen reward only, reload=%s' % reload, plays(b)==[90] and not ops(b), plays(b))
    ret(b,65938,90,[1,3016,0,0])
    check('65938 one completion', [(m['op'],m.get('choice')) for m in ops(b)]==[('complete',3016)], ops(b))

# 66004: replay the adjacent soil trade shape with the item/amount from GetNpcTradeItemInfo.
env(SCENES_NEW='1', QUEST_ALLOW_HANDOVER='1', QUEST_VARS='1', LIMSA_TOOLS='1')
for decision in ('cancel','refuse','confirm'):
    b = bridge(134,active=[(66004,2)],level=8)
    b.evmirror.apply_entry(entry(66004,2,counters={'UI8BH':3}))
    talk(b,obj(NPC[134][1002631]['instanceId']),66004)
    check('66004 starts trade at the tool receiver',plays(b)==[1],plays(b))
    if decision=='cancel':
        ret(b,66004,1,[0,0])
        check('66004 cancelled without a handover',not ops(b) and not b.evflow.open)
        continue
    b._events_client(702,ep.encode_client(702,(66004,1,0,[1,2000348,3,0,0,0])))
    request,=ops(b)
    check('66004 handover evidence', (request['op'],request['seq'],request['npc'],request['raw'])==
          ('hand-over',2,1002631,[1,2000348,3,0]) and
          [x['eventItemId'] for x in request['items']]==[2000348],request)
    if decision=='refuse':
        answer(b,accepted=False,reason='invalid-farm-tools')
        check('66004 refusal retains the trade stage',plays(b)==[1] and not b.evflow.open and b.evmirror.active[66004]['seq']==2)
        continue
    answer(b,entry=entry(66004,255))
    check('66004 dialogue follows confirmation',plays(b)==[1,2])
    ret(b,66004,2,[0,0])
    check('66004 no extra credit after dialogue',len(ops(b))==1 and not b.evflow.open)
    talk(b,obj(NPC[134][1002626]['instanceId']),66004)
    ret(b,66004,4,[1,0,0])
    check('66004 no reward without explicit choice',len(ops(b))==1 and not b.evflow.open)
    talk(b,obj(NPC[134][1002626]['instanceId']),66004)
    ret(b,66004,4,[1,1751,0,0])
    check('66004 report goes to the issuer of 66005',plays(b)==[1,2,4,4] and
          [(x['op'],x['npc'],x.get('choice')) for x in ops(b)]==[('hand-over',1002631,None),('complete',1002626,1751)],ops(b))

os.environ.pop('OF_LIMSA_TOOLS',None)
env()
check('no project data file was changed by the checks', all(sha(p) == HASH_BEFORE[p] for p in WATCH))
n = len(R)
print('%d/%d trade-multi checks passed' % (sum(R), n))
sys.exit(0 if all(R) else 1)
