"""E26-testplay engineering checks for quest_trial.py (switch OF_QUEST_TRIAL=<ids>, default off), its two overlay data files for 65643 and
its guarded lines in bridge_front.py. No sockets, no client, no rules host: bridge_front.BridgeConn methods run on a fake connection, the
client's returns and the rules answers are synthetic. Run: python -B test_quest_trial.py (the suite runner does).

The owner observed 65643 in live3 C (work/e28/live3.md:142-147). These checks only prove that the front does what the trial
data says, and that nothing changes without the switch. Live steps: work/e26/live/testplay.md."""
import argparse
import hashlib
import importlib.util
import json
import os
import struct
import sys
import threading
import types

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
QDIR = os.path.join(ROOT, 'data', 'original-client', 'quests')
# the checks set the switches themselves; a value left in the calling shell must not reach them
for k in ('OF_SCENE_PROBE', 'OF_QUEST_TRIAL', 'OF_QUEST_INTRO', 'OF_OPENING', 'OF_SCENES_NEW', 'OF_NPC_SPAWN', 'OF_EVENTS', 'OF_TRAVEL',
          'OF_QUEST_CUTSCENE_FLAGS', 'OF_QUEST_ALLOW_HANDOVER'):
    os.environ.pop(k, None)

import bridge_front as bf         # noqa: E402
import event_flow as evf          # noqa: E402
import event_packets as ep        # noqa: E402
import scene_flow as sf           # noqa: E402
import quest_trial as qtr         # noqa: E402

R = []
QID = 65643


def check(name, ok, info=''):
    R.append(bool(ok))
    print(('PASS ' if ok else 'FAIL ') + name + ((' :: ' + str(info)) if info and not ok else ''))


def env(trial=None, scenes_new=True):
    for k, v in (('OF_QUEST_TRIAL', trial), ('OF_SCENES_NEW', '1' if scenes_new else None)):
        if v is None:
            os.environ.pop(k, None)
        else:
            os.environ[k] = v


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


def bridge(state=None):
    b = object.__new__(bf.BridgeConn)
    b.c = FakeConn(); b.lock = threading.RLock(); b.logs = []; b.L = b.logs.append
    b.link = FakeLink(); b.a = argparse.Namespace(territory=181, e3_load=set(), e3_move=False)
    b.free = list(range(1, 200)); b.next_id = 0x40000001; b.pos = (-47.0, 20.0, 0.0); b.rot = 0.5
    b.in_world = True; b.zoning = False; b.evflow = None; b.evmirror = None; b.player = 0x10000005
    b.send = lambda name, payload, src=None: b.c.sent.append((name, None, bytes(payload), src))
    b.r_quest_state(state or dict(type='quest-state', active=[], completed=[], attuned=[], level=1, jobId=3))
    b.build_logs = list(b.logs)
    b.c.sent.clear(); b.link.msgs.clear(); b.logs.clear()
    return b


def names(b):
    return [x[0] for x in b.c.sent]


def talk(b, target, handler=QID):
    b._events_client(766, struct.pack('<QII', target, handler, 0))


def ret(b, scene, params, handler=QID, status=0):
    op = 710 if len(params) <= 2 else 486
    b._events_client(op, ep.encode_client(op, (handler, scene, status, params)))


def answer(b, **kw):
    """The rules answer to the last quest-op the front sent (echoes its ctx)."""
    q = [m for m in b.link.msgs if m.get('type') == 'quest-op'][-1]
    m = dict(type='quest-result', ctx=q['ctx'], op=q['op'], questId=q['questId'], accepted=True, reason=None, slot=0, entry=None, cleared=False,
             completeFlag=False, reward=None, updated=[])
    m.update(kw)
    b.r_quest_result(m)
    return q


def entry(seq):
    return dict(slot=0, quest=QID, seq=seq, flags=0, acceptJob=3, vars=[0] * 6)


def plays(b):
    return [(struct.unpack_from('<H', p, 0xc)[0], struct.unpack_from('<Q', p, 0x10)[0]) for n, _, p, _ in b.c.sent if n == 'EventPlay']


NPCS = {n['enpcBaseId']: n for n in evf.load_json(os.path.join(bf.DATA, 'npcs', '181.json'))['npcs']}
RYSS, GREH, BADE = ((1 << 32) | NPCS[x]['instanceId'] for x in (1001028, 1002732, 1002697))
BOX = (1 << 32) | 4105305
PLAYABLE_PATH = os.path.join(QDIR, 'playable.json')
SCENES_PATH = os.path.join(QDIR, 'scenes', '%d.json' % QID)
HASH_BEFORE = (sha(PLAYABLE_PATH), sha(SCENES_PATH))
PLAYABLE = {q['questId']: q for q in evf.load_json(PLAYABLE_PATH)['quests']}
TRIAL = evf.load_json(os.path.join(QDIR, 'trial', '%d.json' % QID))
TSCENES = evf.load_json(os.path.join(QDIR, 'trial', 'scenes', '%d.json' % QID))

# ---------------------------------------------------------------------------------------------- data
spec = importlib.util.spec_from_file_location('build_quest_trial', os.path.join(ROOT, 'work', 'e26', 'tools', 'build_quest_trial.py'))
gen = importlib.util.module_from_spec(spec); spec.loader.exec_module(gen)
check('trial/65643.json and trial/scenes/65643.json are exactly what work/e26/tools/build_quest_trial.py writes',
      all(open(p, encoding='utf-8', newline='').read() == t for p, t in ((gen.OUT_QUEST, gen.text(gen.build_quest())), (gen.OUT_SCENES, gen.text(gen.build_scenes())))))
check('the generator writes only under data/original-client/quests/trial/',
      all(os.path.normpath(p).startswith(os.path.normpath(os.path.join(QDIR, 'trial')) + os.sep) for p in (gen.OUT_QUEST, gen.OUT_SCENES)))
check('65643 is NOT in playable.json (the verified list is unchanged; the trial lives in overlay files)', QID not in PLAYABLE)
check('the trial quest has the key set of a listed quest (66130) plus the `trial` block', set(TRIAL) == set(PLAYABLE[66130]) | {'trial'},
      (sorted(set(TRIAL) - set(PLAYABLE[66130])), sorted(set(PLAYABLE[66130]) - set(TRIAL))))
t = TRIAL['trial']
check('the trial block labels the order INFERRED, names the switch, the source and what is unverified',
      t['order'] == 'INFERRED' and t['switch'] == 'OF_QUEST_TRIAL' and 'reference' in t['source'] and len(t['unverified']) >= 3
      and TRIAL['sceneDispatch'] == 'trial-INFERRED' and TRIAL['capabilities'] == ['cutscene'] and TSCENES['override']['trial'] is True)
story = {s['scene'] for s in evf.load_json(os.path.join(ROOT, 'data', 'story', 'scenes', '%d.json' % QID))['scenes']}
used = {sc['scene'] for i in TSCENES['interactions'] for sc in i['scenes']} | {p['scene'] for i in TSCENES['interactions'] for p in i['playPlan']}
check('every scene number the trial plays exists in data/story/scenes/65643.json (0, 1, 2, 5, 11, 12, 13)', used == {0, 1, 2, 5, 11, 12, 13} and used <= story, (sorted(used), sorted(story)))
orig = evf.load_json(SCENES_PATH)
orig_sc = {sc['scene']: sc for i in orig['interactions'] for sc in i['scenes']}
check('scene records are the generated ones unchanged (only scene 5 gains the trialRequireYes mark)',
      all({k: v for k, v in sc.items() if k != 'trialRequireYes'} == orig_sc[sc['scene']] for i in TSCENES['interactions'] for sc in i['scenes'])
      and [sc['scene'] for i in TSCENES['interactions'] for sc in i['scenes'] if sc.get('trialRequireYes')] == [5])
check('the two box EObjs are not served by the trial and are listed as unverified',
      all(i['actor']['id'] not in (2001679, 2001680) for i in TSCENES['interactions']) and [i['actor']['id'] for i in TSCENES['unverifiedEobj']] == [2001679, 2001680]
      and t['unverifiedEobj'] == [2001679, 2001680])
check('NPC names in the trial files are verbatim those of npcs/181.json (利斯弗洛 / 古雷海法爾 / 巴德龍)',
      all(i['actor']['name'] == NPCS[i['actor']['id']]['name'] for i in TSCENES['interactions'])
      and all(n['name'] == NPCS[n['enpcBaseId']]['name'] for s in TRIAL['steps'] for n in s['targetEnpc'])
      and [NPCS[x]['name'] for x in (1001028, 1002732, 1002697)] == ['利斯弗洛', '古雷海法爾', '巴德龍'])
warp = t['afterStep'][0]['warp']
check('after-step: seq 1 talk -> PopRange 4127803 in 181, mechanism labelled OPEN / INFERRED',
      t['afterStep'][0]['seq'] == 1 and t['afterStep'][0]['op'] == 'talk' and t['afterStep'][0]['nextSeq'] == 255 and warp['popRange'] == 4127803
      and warp['territory'] == 181 and 'OPEN' in warp['evidence'] and 'INFERRED' in warp['evidence'])
if os.path.isfile(gen.MARKERS):
    check('the PopRange position equals the local marker cache (markers.json /markers/popRanges InstanceId 4127803)', gen.marker_issue() is None, gen.marker_issue())
else:
    print('NOTE local marker cache absent (state/ is not in the repository): PopRange position not compared')
check('the lift target is 20 m above 古雷海法爾 and within 25 m of 巴德龍 on the upper deck',
      abs(warp['position'][1] - NPCS[1002732]['position'][1] - 19.0) < 1.5 and abs(warp['position'][1] - NPCS[1002697]['position'][1]) < 0.5
      and ((warp['position'][0] - NPCS[1002697]['position'][0]) ** 2 + (warp['position'][2] - NPCS[1002697]['position'][2]) ** 2) ** 0.5 < 25)

# ---------------------------------------------------------------------------------------------- switch parsing
env(None)
check('ids(): unset / empty = off; a comma list is parsed, junk and duplicates dropped; read on every call',
      [qtr.ids() for _ in [env(None)]] + [qtr.ids() for _ in [env('')]] + [qtr.ids() for _ in [env(' 65643, 66130,abc,65643,-1')]] == [[], [], [65643, 66130]]
      and qtr.enabled() and not [qtr.enabled() for _ in [env(None)]][0])

# ---------------------------------------------------------------------------------------------- switch off
env(None)
b = bridge()
check('off: the front has no plan for 65643 and its SceneDocs is the plain scene_flow.SceneDocs',
      b.evflow.plans.get(QID) is None and type(b.evflow.scene_docs) is sf.SceneDocs and not any('TRIAL' in x for x in b.build_logs), b.build_logs)
talk(b, RYSS)
check('off: 利斯弗洛 answers `quest 65643 has no plan` (start + finish), as before',
      names(b).count('EventStart') == 1 and names(b).count('EventFinish') == 1 and any('quest 65643 has no plan' in x for x in b.logs) and b.link.msgs == [], b.logs)
check('off: before_client / after_rules do nothing',
      qtr.before_client(b, 710, ep.encode_client(710, (QID, 5, 0, []))) is False
      and qtr.after_rules(b, dict(type='quest-result', accepted=True, op='talk', questId=QID, entry=entry(255))) is False and 'ActorSetPos' not in names(b))

env('65643')
check('the loaders alone never read the trial folder, even with the switch set: QuestPlans.load has no 65643, SceneDocs.get(65643) is the generated map',
      evf.QuestPlans.load(PLAYABLE_PATH, scenes_new=True).get(QID) is None
      and sf.SceneDocs(os.path.join(QDIR, 'scenes')).get(QID) == orig)


def replay(trial):
    """The same client packets and rules answers with and without the modules (switch as given)."""
    b = bridge()
    talk(b, RYSS); ret(b, 0, [1, 0, 0])
    talk(b, BADE, 590601); ret(b, 0, [], handler=590601)
    talk(b, BADE, 65644)
    b.r_quest_result(dict(type='quest-result', ctx=999, op='talk', questId=QID, accepted=True, entry=entry(255), cleared=False, completeFlag=False, reward=None, updated=[]))
    return ([(n, o, p) for n, o, p, _ in b.c.sent], b.link.msgs, b.build_logs + b.logs)


for mode in (True, False):
    env(None, scenes_new=mode)
    keep = (bf.qtr, bf.spr)
    a = replay(None)
    bf.qtr = bf.spr = None
    try:
        w = replay(None)
    finally:
        bf.qtr, bf.spr = keep
    check('off (%s): packets (bytes), rules messages and log lines of a replayed flow are identical with the module present and with '
          'bridge_front.qtr = None (%d packets, %d messages, %d lines)' % ('OF_SCENES_NEW=1' if mode else 'default mode', len(a[0]), len(a[1]), len(a[2])),
          a == w, [x for x in zip(a[2], w[2]) if x[0] != x[1]][:3])

env('65643', scenes_new=False)
b = bridge()
check('on without OF_SCENES_NEW=1: the trial is refused with a line and nothing is added',
      b.evflow.plans.get(QID) is None and any(x.startswith('TRIAL OF_QUEST_TRIAL=65643 ignored') for x in b.build_logs), b.build_logs)

# ---------------------------------------------------------------------------------------------- switch on: offer
env('65643,99999')
b = bridge()
check('on: 65643 is added in memory with a line that says INFERRED / never played; an id without a trial file is reported and skipped',
      any(x.startswith('TRIAL quest 65643 歡迎來到海洋之都 added') and 'INFERRED' in x and 'NEVER played' in x for x in b.build_logs)
      and any('TRIAL quest 99999: no trial file' in x for x in b.build_logs) and b.evflow.plans.get(99999) is None, b.build_logs)
check('on: offered to a new character (empty mirror, level 1) by _available; 65644 (attune) and 65645 (attune) are not',
      evf._available(b.evflow.plans, b.evmirror, QID) and not evf._available(b.evflow.plans, b.evmirror, 65644) and not evf._available(b.evflow.plans, b.evmirror, 65645))
check('on: the flow reads the trial scene map for 65643 and the generated maps for every other quest',
      b.evflow.scene_docs.get(QID)['override']['trial'] is True and b.evflow.scene_docs.get(66130) == evf.load_json(os.path.join(QDIR, 'scenes', '66130.json'))
      and isinstance(b.evflow.scene_docs, sf.SceneDocs))
check('on: every other plan is the object the loader produced (same count + 1; 66130 equal to a fresh load)',
      len(b.evflow.plans.quests) == len(evf.QuestPlans.load(PLAYABLE_PATH, scenes_new=True).quests) + 1
      and b.evflow.plans.get(66130) == evf.QuestPlans.load(PLAYABLE_PATH, scenes_new=True).get(66130))
check('on: files on disk are untouched (playable.json and scenes/65643.json hashes)', (sha(PLAYABLE_PATH), sha(SCENES_PATH)) == HASH_BEFORE)

# ---------------------------------------------------------------------------------------------- walk: accept (seq 0)
env('65643')
b = bridge()
talk(b, RYSS)
check('accept: Talk on 利斯弗洛 starts a SceneRun and plays scene 0 (flags 0)', names(b) == ['EventStart', 'EventPlay'] and plays(b) == [(0, 0)]
      and any('SceneRun over interaction actor 1001028 (structure), plan [0, 1, 2]' in x for x in b.logs), (names(b), b.logs))
ret(b, 0, [1, 0, 0])
q = [m for m in b.link.msgs if m.get('type') == 'quest-op']
check('accept: the offer return [1, tail] sends quest-op accept (npc 1001028) and holds scene 1 until the rules answer',
      len(q) == 1 and (q[0]['op'], q[0]['questId'], q[0]['npc']) == ('accept', QID, 1001028) and plays(b) == [(0, 0)], (q, plays(b)))
answer(b, entry=entry(1))
check('accept: the rules answer writes the journal (718) and plays scene 1', 'UpdateQuest' in names(b) and plays(b) == [(0, 0), (1, 0)] and b.evmirror.active[QID]['seq'] == 1)
ret(b, 1, [0, 0])
ret(b, 2, [1, 0, 0])
check('accept: scenes 1 and 2 follow and the event closes with exactly one EventFinish; no move, no second rules op',
      plays(b) == [(0, 0), (1, 0), (2, 0)] and names(b).count('EventStart') == 1 and names(b).count('EventFinish') == 1 and 'ActorSetPos' not in names(b)
      and len([m for m in b.link.msgs if m.get('type') == 'quest-op']) == 1 and b.evflow.open == {}, (names(b), b.link.msgs))

# ---------------------------------------------------------------------------------------------- walk: seq 1 (古雷海法爾, scene 5)
ACTIVE1 = dict(type='quest-state', active=[entry(1)], completed=[], attuned=[], level=1, jobId=3)
b = bridge(ACTIVE1)
talk(b, RYSS)
check('seq 1: 利斯弗洛 has nothing to do (start + finish)', any('quest 65643 seq 1: nothing to do with NPC 1001028' in x for x in b.logs) and names(b).count('EventFinish') == 1)
b = bridge(ACTIVE1)
talk(b, BOX)
check('seq 1: a Talk on the box EObj (if the client ever sends one) logs `nothing to do with NPC None` and is closed',
      any('quest 65643 seq 1: nothing to do with NPC None' in x for x in b.logs) and names(b).count('EventStart') == names(b).count('EventFinish') == 1, b.logs)

b = bridge(ACTIVE1)
talk(b, GREH)
check('seq 1: Talk on 古雷海法爾 plays scene 5 (reference tier)', plays(b) == [(5, 0)] and any('actor 1002732 (reference), plan [5]' in x for x in b.logs), b.logs)
ret(b, 5, [0, 0, 0])
check('seq 1: 不乘坐 as [0, tail] does not advance: no rules op, one EventFinish, no move',
      not [m for m in b.link.msgs if m.get('type') == 'quest-op'] and names(b).count('EventFinish') == 1 and 'ActorSetPos' not in names(b)
      and any('not a Yes' in x for x in b.logs), b.logs)

b = bridge(ACTIVE1)
talk(b, GREH)
ret(b, 5, [0, 0])
check('seq 1: an EMPTY return (only the quest tail) does not advance either (trial guard; plain SceneRun would have advanced)',
      not [m for m in b.link.msgs if m.get('type') == 'quest-op'] and names(b).count('EventFinish') == 1 and 'ActorSetPos' not in names(b)
      and any(x.startswith('TRIAL guard quest 65643 scene 5: empty return') for x in b.logs), b.logs)
b2 = bridge(ACTIVE1); talk(b2, GREH); ret(b2, 5, [])
check('seq 1: a return with no params at all is guarded the same way',
      not [m for m in b2.link.msgs if m.get('type') == 'quest-op'] and any(x.startswith('TRIAL guard') for x in b2.logs))
b3 = bridge(ACTIVE1); talk(b3, GREH)
keep_guard = qtr.before_client
qtr.before_client = lambda *a, **k: False
try:
    ret(b3, 5, [0, 0])
finally:
    qtr.before_client = keep_guard
check('guard is what makes the difference: with it disabled the same empty return sends quest-op talk (the hazard the critique named)',
      [m['op'] for m in b3.link.msgs if m.get('type') == 'quest-op'] == ['talk'], b3.link.msgs)
check('guard: the cached scene map is not modified (古雷海法爾 seq 1 still completes the step for the next talk)',
      b.evflow.scene_docs.interaction(QID, 1, actor_id=1002732)['completesStep'] is True)
talk(b, GREH)
ret(b, 5, [1, 0, 0])
q = [m for m in b.link.msgs if m.get('type') == 'quest-op']
check('seq 1: talking again and answering 乘坐 ([1, tail]) sends quest-op talk (seq 1, npc 1002732); the EventFinish waits for the rules',
      len(q) == 1 and (q[0]['op'], q[0]['questId'], q[0]['seq'], q[0]['npc']) == ('talk', QID, 1, 1002732) and names(b).count('EventFinish') == 1
      and 'ActorSetPos' not in names(b), (q, names(b)))
answer(b, entry=entry(255))
MOVE = dict(type='command', name='trial move 65643')
check('seq 1: the accepted answer closes the event, THEN asks the rules host for the move (E26-fix: one command "trial move 65643", no ActorSetPos of the front\'s own)',
      'ActorSetPos' not in names(b) and b.link.msgs.count(MOVE) == 1 and b.link.msgs[-1] == MOVE
      and names(b).count('EventFinish') == 2 and names(b).count('EventStart') == 2 and b.evmirror.active[QID]['seq'] == 255, (names(b), b.link.msgs))
n_before = len(names(b))
b.r_warp(dict(type='warp', x=warp['position'][0], y=warp['position'][1], z=warp['position'][2], rot=b.rot, reason='trial move quest 65643 PopRange 4127803 (INFERRED mechanism)'))
check('seq 1: the host\'s `warp` answer is the single ActorSetPos, after the EventFinish and its 792; the request and the move are logged as TRIAL / INFERRED and the facing is kept',
      names(b)[n_before:] == ['ActorSetPos'] and b.pos == tuple(warp['position']) and b.rot == 0.5
      and any(x.startswith('TRIAL quest 65643 after seq 1: asked the rules host for the move to PopRange 4127803') and 'INFERRED' in x for x in b.logs)
      and any(x.startswith('WARP player') and 'trial move quest 65643' in x for x in b.logs), b.logs)

b = bridge(ACTIVE1)
talk(b, GREH); ret(b, 5, [1, 0, 0])
answer(b, accepted=False, reason='unknown-quest')
check('seq 1: a refused talk (e.g. `unknown-quest` when the rules host has no switch) closes the event with result 0 and never moves the player',
      names(b).count('EventFinish') == 1 and 'ActorSetPos' not in names(b) and any('refused: unknown-quest' in x for x in b.logs), b.logs)
b = bridge(ACTIVE1)
talk(b, GREH); ret(b, 5, [], status=0x33)
check('seq 1: a non-zero return status (client cancelled) is an abort: no rules op, no guard line, one EventFinish',
      not b.link.msgs and names(b).count('EventFinish') == 1 and not any(x.startswith('TRIAL guard') for x in b.logs), b.logs)

# ---------------------------------------------------------------------------------------------- walk: seq 255 (巴德龍, 11 -> 12)
ACTIVE255 = dict(type='quest-state', active=[entry(255)], completed=[], attuned=[], level=1, jobId=3)
b = bridge(ACTIVE255)
talk(b, GREH)
check('seq 255: 古雷海法爾 only starts and finishes (the lift replay, scene 13, is not served: known gap)',
      any('quest 65643 seq 255: nothing to do with NPC 1002732' in x for x in b.logs) and names(b).count('EventStart') == names(b).count('EventFinish') == 1 and plays(b) == [], b.logs)
b = bridge(ACTIVE255)
talk(b, BADE)
check('seq 255: Talk on 巴德龍 plays scene 11 (cutscene 202) with the OF_QUEST_CUTSCENE_FLAGS value (default 0) and pauses the rules world',
      plays(b) == [(11, 0)] and dict(type='command', name='scene on') in b.link.msgs
      and any('actor 1002697 (reference), plan [11, 12]' in x for x in b.logs) and any('scene 11 plays cutscene(s) [202]' in x for x in b.logs), (plays(b), b.logs))
ret(b, 11, [0, 0])
check('seq 255: the return of scene 11 plays scene 12 and releases the world hold', plays(b) == [(11, 0), (12, 0)] and dict(type='command', name='scene off') in b.link.msgs, b.link.msgs)
ret(b, 12, [1, 0, 0, 0])
q = [m for m in b.link.msgs if m.get('type') == 'quest-op']
check('seq 255: the reward return [1, choice, tail] sends quest-op complete (npc 1002697, choice 0) once',
      len(q) == 1 and (q[0]['op'], q[0]['questId'], q[0]['npc'], q[0]['choice']) == ('complete', QID, 1002697, 0), q)
answer(b, cleared=True, completeFlag=True, reward=dict(exp=100, gil=103, items=[]))
check('seq 255: the accepted answer clears the journal slot, sets the complete flag and closes with exactly one EventFinish; no move',
      names(b).count('EventFinish') == 1 and names(b).count('EventStart') == 1 and 'QuestCompleteFlag' in names(b) and QID in b.evmirror.completed
      and QID not in b.evmirror.active and 'ActorSetPos' not in names(b) and b.evflow.open == {}, names(b))
talk(b, BADE, 65644)
check('afterwards 巴德龍 does NOT offer 65644 (capability attune): `quest 65644 not available (level/prerequisites)`',
      any('quest 65644 not available (level/prerequisites)' in x for x in b.logs), b.logs[-3:])
talk(b, BADE)
check('afterwards 65643 itself answers `already completed`', any('quest 65643 already completed' in x for x in b.logs))

b = bridge(ACTIVE255)
talk(b, BADE); ret(b, 11, [0, 0]); ret(b, 12, [0, 0, 0, 0])
check('seq 255: a declined reward window sends no rules op and closes the event', not [m for m in b.link.msgs if m.get('type') == 'quest-op'] and names(b).count('EventFinish') == 1)
os.environ['OF_QUEST_CUTSCENE_FLAGS'] = '0xC01'
b = bridge(ACTIVE255)
talk(b, BADE)
check('seq 255: OF_QUEST_CUTSCENE_FLAGS=0xC01 reaches scene 11 (the existing switch; value OPEN)', plays(b) == [(11, 0xC01)], plays(b))
os.environ.pop('OF_QUEST_CUTSCENE_FLAGS')

# A delayed response cannot write the journal again or initiate a second move.
def lift_request():
    front = bridge(ACTIVE1)
    talk(front, GREH)
    ret(front, 5, [1, 0, 0])
    op = [msg for msg in front.link.msgs if msg.get('type') == 'quest-op'][-1]
    return front, dict(type='quest-result', ctx=op['ctx'], accepted=True, op='talk', questId=QID,
                       entry=entry(255), slot=0, cleared=False, completeFlag=False, updated=[])


b, receipt = lift_request()
b.r_quest_result(receipt)
journal = names(b).count('UpdateQuest')
b.r_quest_result(receipt)
check('lift duplicate cannot move or refresh the journal twice',
      b.link.msgs.count(MOVE)==1 and names(b).count('UpdateQuest')==journal and not b.evflow.open)
b, receipt = lift_request()
b.evflow.release_all()
b.r_quest_result(receipt)
check('lift late reply after release leaves the journal alone',
      MOVE not in b.link.msgs and b.evmirror.active[QID]['seq']==1)
for label, change in [('ctx', dict(ctx=999999)), ('boolean ctx', dict(ctx=True)), ('op', dict(op='accept')),
                      ('other quest', dict(questId=66130)), ('wrong entry', dict(entry=dict(entry(255),quest=66130))),
                      ('slot', dict(entry=dict(entry(255),slot=1))), ('wrong phase', dict(entry=entry(1))),
                      ('cleared', dict(cleared=True)), ('complete', dict(completeFlag=True))]:
    b, receipt = lift_request()
    b.r_quest_result(dict(receipt, **change))
    check('lift ignores inconsistent '+label, MOVE not in b.link.msgs and QID in b.evflow.open
          and b.evmirror.active.get(QID,{}).get('seq')==1 and 66130 not in b.evmirror.active)
    b.r_quest_result(receipt)
    check('lift can still finish after '+label, b.link.msgs.count(MOVE)==1 and not b.evflow.open)

b, receipt = lift_request()
b.evflow.release_all()
b.evflow = b._events_build()
talk(b, GREH)
ret(b, 5, [1, 0, 0])
b.r_quest_result(receipt)
check('old lift ctx after rebuild cannot release a new conversation',
      b.evmirror.active[QID]['seq']==1 and MOVE not in b.link.msgs and QID in b.evflow.open)
answer(b, entry=entry(255))
check('rebuilt lift uses its own receipt', b.link.msgs.count(MOVE)==1 and not b.evflow.open)

b = bridge(ACTIVE1)
talk(b, GREH)
ret(b, 5, [0, 0], status=0x32)
check('live3 decline: status 0x32 closes the lift without requesting progress',
      not b.evflow.open and not b.link.msgs and b.evmirror.active[QID]['seq']==1)

b = bridge()
talk(b, RYSS)
ret(b, 0, [1, 0, 0])
b.evmirror.apply_entry(dict(entry(1),slot=2,quest=66130))
answer(b, slot=2, entry=dict(entry(1),slot=2))
check('accept preserves a slot owned by another quest', b.evmirror.active[66130]['slot']==2 and QID not in b.evmirror.active
      and QID in b.evflow.open and 'UpdateQuest' not in names(b))
answer(b, slot=30, entry=dict(entry(1),slot=30))
check('accept cannot write beyond the thirty journal slots', QID not in b.evmirror.active and QID in b.evflow.open)
answer(b, slot=4, entry=dict(entry(1),slot=4))
answer(b, slot=4, entry=dict(entry(1),slot=4))
check('accept once in a nonzero slot', names(b).count('UpdateQuest')==1 and b.evmirror.active[QID]['slot']==4)
ret(b, 1, [0, 0])
ret(b, 2, [1, 0, 0])
talk(b, GREH)
ret(b, 5, [1, 0, 0])
answer(b, slot=4, entry=dict(entry(255),slot=4))
talk(b, BADE)
ret(b, 11, [0, 0])
ret(b, 12, [1, 0, 0, 0])
answer(b, slot=0, cleared=True, completeFlag=True)
check('wrong report slot preserves the open quest', QID in b.evmirror.active and QID not in b.evmirror.completed)
answer(b, slot=4, cleared=True, completeFlag=True)
answer(b, slot=4, cleared=True, completeFlag=True)
check('accept, lift and report: one move and one completion despite duplicate replies',
      names(b).count('QuestCompleteFlag')==1 and names(b).count('UpdateQuest')==3 and b.link.msgs.count(MOVE)==1
      and QID in b.evmirror.completed and QID not in b.evmirror.active and not b.evflow.open)
check('only one quest sync for a confirmed report', sum(m.get('type')=='quest-sync' for m in b.link.msgs)==1)


# ---------------------------------------------------------------------------------------------- after_rules matching
b = bridge(ACTIVE1)
no = [dict(type='quest-result', accepted=True, op='talk', questId=66130, entry=dict(entry(255), quest=66130)),      # another quest
      dict(type='quest-result', accepted=True, op='accept', questId=QID, entry=entry(1)),                            # not the talk
      dict(type='quest-result', accepted=True, op='talk', questId=QID, entry=entry(1)),                              # did not reach 255
      dict(type='quest-result', accepted=False, op='talk', questId=QID, entry=entry(255)),                           # refused
      dict(type='quest-update', questId=QID, entry=entry(255)),
      dict(type='quest-result', accepted=True, op='complete', questId=QID, entry=None, cleared=True)]
check('after_rules: no move for another quest, another op, a talk that did not reach seq 255, a refusal, a quest-update or the completion',
      [qtr.after_rules(b, m) for m in no] == [False] * 6 and 'ActorSetPos' not in names(b) and MOVE not in b.link.msgs)
check('after_rules: an unsolicited success without a matching conversation never requests movement',
      qtr.after_rules(b, dict(type='quest-result', accepted=True, op='talk', questId=QID, entry=entry(255))) is False and MOVE not in b.link.msgs
      and 'ActorSetPos' not in names(b))
env('66130')
check('after_rules / before_client: a switch that names another id does nothing for 65643',
      qtr.after_rules(b, dict(type='quest-result', accepted=True, op='talk', questId=QID, entry=entry(255))) is False and MOVE not in b.link.msgs)
b = bridge()
check('a quest that is already in playable.json is never replaced by the switch (66130: no trial file, plan unchanged)',
      b.evflow.plans.get(66130) == evf.QuestPlans.load(PLAYABLE_PATH, scenes_new=True).get(66130) and b.evflow.plans.get(QID) is None)
env(None)

# ---------------------------------------------------------------------------------------------- hooks in bridge_front.py
src = open(os.path.join(HERE, 'bridge_front.py'), encoding='utf-8').read()
lines = src.splitlines()
uses = [i for i, ln in enumerate(lines) if 'qtr.apply(' in ln or 'qtr.scene_docs(' in ln or 'qtr.before_client(' in ln or 'qtr.after_rules(' in ln or 'qtr.ids(' in ln]
check('bridge_front.py: the five uses of quest_trial each sit right under a line that tests `qtr is not None and qtr.enabled()`',
      len(uses) == 5 and all('qtr is not None and qtr.enabled()' in lines[i - 1] for i in uses) and src.count('qtr.') == 5 + 5 + 1, (uses, src.count('qtr.')))
check('no Codex-owned file names the trial: event_flow.py, scene_flow.py and ClientQuests.cs do not mention quest_trial / OF_QUEST_TRIAL',
      all('quest_trial' not in open(p, encoding='utf-8').read() and 'OF_QUEST_TRIAL' not in open(p, encoding='utf-8').read()
          for p in (os.path.join(HERE, 'event_flow.py'), os.path.join(HERE, 'scene_flow.py'), os.path.join(ROOT, 'src', 'Reimagined.Runs', 'ClientQuests.cs'))))
check('files on disk are still untouched at the end (playable.json and scenes/65643.json hashes)', (sha(PLAYABLE_PATH), sha(SCENES_PATH)) == HASH_BEFORE)

env(None)
trial_plans = evf.QuestPlans.load(PLAYABLE_PATH, scenes_new=True)
check('65949 absent by default', qtr.apply(trial_plans) == [] and trial_plans.get(65949) is None)
env('65949')
check('65949 trial once, predecessor preserved', qtr.apply(trial_plans) == [65949]
      and qtr.apply(trial_plans) == [] and trial_plans.get(65949)['requirements']['previous'] == [65951])
env(None)
print('%d/%d' % (sum(R), len(R)))
sys.exit(0 if all(R) else 1)
