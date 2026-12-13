"""E27-eobj engineering checks (WP-B of work/e26/specs/wp-handover-eobj.md): the install sets S1 / S2 (station-trial.json installSets,
OF_QUEST_TRIAL + OF_QUEST_EOBJ), the object resolution table of 65913 / 66003, the definition Level-row placement fallback, the carrier
sub-switch OF_QUEST_EOBJ_CARRIER (953 / 994 / handler-any / select, default off) and the log-only carrier probe eobj_probe.py
(OF_SCENE_PROBE=1). No sockets, no client, no rules host: bridge_front.BridgeConn methods run on a fake connection, every client packet and
rules answer is synthetic. Run: python -B test_eobj_install.py (the suite runner does).

Nothing here proves client behaviour: which carrier the client uses for a quest event object is OPEN (spec B-3) and is what the probe lines
are for. Live steps: work/e26/live/eobj-install.md."""
import argparse
import copy
import hashlib
import importlib.util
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
LANE = ('OF_QUEST_EOBJ', 'OF_QUEST_EOBJ_CAST', 'OF_QUEST_EOBJ_SPAWN', 'OF_QUEST_EOBJ_SPAWN_HANDLER', 'OF_QUEST_EOBJ_CARRIER', 'OF_QUEST_BATTLE',
        'OF_QUEST_EVENT_ENEMIES', 'OF_QUEST_EMOTE', 'OF_QUEST_TRIAL', 'OF_SCENES_NEW', 'OF_QUEST_ALLOW_HANDOVER', 'OF_QUEST_TRADE_MULTI', 'OF_SCENE_PROBE')
for k in LANE + ('OF_QUEST_INTRO', 'OF_OPENING', 'OF_NPC_SPAWN', 'OF_NPC_EOBJ', 'OF_EVENTS', 'OF_TRAVEL', 'OF_QUEST_CUTSCENE_FLAGS', 'OF_QUEST_RANGE',
                 'OF_ROOM_WARP', 'OF_QUEST_SCENE_FLAGS', 'OF_OPENING_EXIT', 'OF_QUEST_TEST_AID'):
    os.environ.pop(k, None)

import bridge_front as bf         # noqa: E402
import event_flow as evf          # noqa: E402
import event_packets as ep        # noqa: E402
import eobj_probe as eop          # noqa: E402
import station_flow as stn        # noqa: E402

R = []


def check(name, ok, info=''):
    R.append(bool(ok))
    print(('PASS ' if ok else 'FAIL ') + name + ((' :: ' + str(info)) if info and not ok else ''))


def env(**kw):
    for k in LANE:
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
    return dict(slot=slot, quest=quest, seq=seq, flags=0, acceptJob=3, vars=[0] * 6, counters=counters or {})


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


def names(b):
    return [x[0] for x in b.c.sent if x[0] != 'Conditions']


def packets(b, name):
    return [p for n, _, p, _ in b.c.sent if n == name]


def plays(b):
    return [struct.unpack_from('<H', p, 0xc)[0] for p in packets(b, 'EventPlay')]


def ops(b):
    return [m for m in b.link.msgs if m.get('type') == 'quest-op']


def answer(b, **kw):
    q = ops(b)[-1]
    m = dict(type='quest-result', ctx=q['ctx'], op=q['op'], questId=q['questId'], accepted=True, reason=None, slot=0, entry=None, cleared=False,
             completeFlag=False, reward=None, updated=[])
    m.update(kw)
    b.r_quest_result(m)


def obj(instance, typ=1):
    return (typ << 32) | instance


def talk(b, target, handler):
    b._events_client(766, struct.pack('<QII', target, handler, 0))


def action_result(b, target, handler, arg=0):
    b._events_client(953, struct.pack('<QIIB7x', target, handler, arg, 0))


def emote(b, target, handler, emote_id=11):
    b._events_client(994, struct.pack('<QIHH', target, handler, emote_id, 0))


def select(b, oid, typ=0):
    b._events_client(119, struct.pack('<H2xIIII4xQ', 3, oid, typ, 0, 0, 0))


def ret(b, handler, scene, params, status=0):
    op = 710 if len(params) <= 2 else 486
    b._events_client(op, ep.encode_client(op, (handler, scene, status, params)))


def snapshot(b):
    return ([(n, o, p) for n, o, p, _ in b.c.sent], list(b.link.msgs), b.build_logs + b.logs)


PLAYABLE_PATH = os.path.join(QDIR, 'playable.json')
HASH_BEFORE = sha(PLAYABLE_PATH)
PLAYABLE = {q['questId']: q for q in evf.load_json(PLAYABLE_PATH)['quests']}
DEFS = {q['questId']: q for q in evf.load_json(os.path.join(QDIR, 'definitions-e25d.json'))['quests']}
LIST = evf.load_json(os.path.join(QDIR, 'station-trial.json'))
PILOT = {q['questId']: q for q in LIST['quests']}
SETS = LIST['installSets']
S1, S2 = SETS['S1']['questTrial'], SETS['S2']['questTrial']
OBJS = {q: [(o['eobjBaseId'], o['placements'][0]['instanceId'], o['scenes'][0], o['seq']) for o in PILOT[q]['eventObjects']] for q in (65913, 66003)}

# ---------------------------------------------------------------------------------------------- install sets (data)
spec = importlib.util.spec_from_file_location('build_station_trials', os.path.join(ROOT, 'work', 'e26', 'tools', 'build_station_trials.py'))
gen = importlib.util.module_from_spec(spec); spec.loader.exec_module(gen)
built = gen.build()
check('station-trial.json (with installSets) and the trial files are exactly what build_station_trials.py writes',
      all(open(p, encoding='utf-8', newline='').read() == gen.text(o) for p, o in built.items()))
check('installSets: S1 = 65913,66003 and S2 = 65913,66003,65938 (the spec strings), both made of not-listed pilots with trial files',
      S1 == '65913,66003' and S2 == '65913,66003,65938' and all(not PILOT[q]['listed'] and os.path.isfile(os.path.join(QDIR, 'trial', '%d.json' % q))
                                                                for s in ('S1', 'S2') for q in SETS[s]['quests']))
check('installSets equals the pilot entries: front switches = OF_SCENES_NEW + OF_QUEST_TRIAL + the union of the pilots\' switches; host = OF_QUEST_TRIAL '
      '+ the host-read ones; previous / levels copied',
      all(SETS[s]['front'] == ['OF_SCENES_NEW=1', 'OF_QUEST_TRIAL=' + SETS[s]['questTrial']] + ['%s=1' % x for x in sorted({y for q in SETS[s]['quests'] for y in PILOT[q]['switches']})]
          and SETS[s]['previous'] == {str(q): PILOT[q]['previous'] for q in SETS[s]['quests']} for s in ('S1', 'S2'))
      and SETS['S1']['host'] == ['OF_QUEST_TRIAL=65913,66003'] and SETS['S2']['host'] == ['OF_QUEST_TRIAL=65913,66003,65938', 'OF_QUEST_EVENT_ENEMIES=1'])
check('S3 stays outside the station allow-list. Survey and nest have separate trial files',
      SETS['S3']['status'].startswith('deferred') and all(q in {n['questId'] for n in LIST['notListed']} and os.path.isfile(os.path.join(QDIR, 'trial', '%d.json' % q)) == (q in (65711,69391))
                                                          for q in SETS['S3']['quests']))
check('no pilot placement needed the definition Level-row fallback (every placement is a client-layout row today)',
      all('evidence' not in p for e in PILOT.values() for o in e['eventObjects'] for p in o['placements']))
rows = gen.level_rows(DEFS[65981], 1, 2000953)
check('generator Level-row fallback: 65981 seq 1 object 2000953 -> territory 148, instance = Level row 3802075, position copied, evidence named',
      rows == [dict(territoryId=148, instanceId=3802075, layer=None, position=DEFS[65981]['steps'][1]['targetEobj'][0]['position'],
                    evidence='definitions-e25d.json targetEobj levelRow (client-sheet)')] and DEFS[65981]['steps'][1]['seq'] == 1, rows)
check('generator Level-row fallback: an object whose definition row has no Level row (66003 2001237) gives nothing', gen.level_rows(DEFS[66003], 2, 2001237) == [])

PY = sys.executable
tool = os.path.join(ROOT, 'work', 'e26', 'tools', 'check_trial_install.py')
res = {a: subprocess.run([PY, '-I', '-B', '-X', 'utf8', tool, a, '--json'], capture_output=True, text=True, encoding='utf-8') for a in ('S1', 'S2', 'S3', '65913,99999')}
j1 = json.loads(res['S1'].stdout)
check('check_trial_install.py S1 / S2: exit 0, no problem; S1 lists the aids (setlevel 10 / 5, questgrant 65912 / 66002) and the downstream 66004',
      res['S1'].returncode == 0 and res['S2'].returncode == 0 and not j1['problems']
      and [q['aids'] for q in j1['quests']] == [['/say setlevel 10', '/say questgrant 65912'], ['/say setlevel 5', '/say questgrant 66002']]
      and [d['questId'] for d in j1['downstreamPlayable']] == [66004], (res['S1'].stdout[-400:], res['S1'].stderr[-400:]))
check('check_trial_install.py S3 and an id without a trial file: exit 1 with the problem named',
      res['S3'].returncode == 1 and res['65913,99999'].returncode == 1 and any('99999' in p for p in json.loads(res['65913,99999'].stdout)['problems']))
spec2 = importlib.util.spec_from_file_location('check_trial_install', tool)
cti = importlib.util.module_from_spec(spec2); spec2.loader.exec_module(cti)
keep = cti.trial_files
cti.trial_files = lambda: {**keep(), 65913: ['65913.json', 'copy-of-65913.json']}
try:
    dup = cti.report([65913])
finally:
    cti.trial_files = keep
check('check_trial_install: two trial files claiming one quest id is a problem', any('2 trial files' in p for p in dup['problems']), dup['problems'])

# ---------------------------------------------------------------------------------------------- carrier switch parsing
env(QUEST_EOBJ_CARRIER='all')
c0 = stn.carriers()
env(QUEST_EOBJ='1', QUEST_EOBJ_CARRIER=' 953, Select ,bogus,,')
c1 = stn.carriers()
env(QUEST_EOBJ='1', QUEST_EOBJ_CARRIER='all')
c2 = stn.carriers()
env(QUEST_EOBJ='1')
c3 = stn.carriers()
check('OF_QUEST_EOBJ_CARRIER: a comma list of tokens (case and spaces ignored, unknown words dropped), `all` = 953 / 994 / handler-any, nothing without OF_QUEST_EOBJ=1',
      c0 == frozenset() and c1 == {'953', 'select'} and c2 == {'953', '994', 'handler-any'} and c3 == frozenset(), (c0, c1, c2, c3))
env(QUEST_EOBJ='1', QUEST_EOBJ_CARRIER='all,select')
check('`all` never includes the TEST AID select; `all,select` does', 'select' not in c2 and stn.carriers() == set(stn.CARRIERS))


# ---------------------------------------------------------------------------------------------- off = identical
def replay():
    out = []
    b = bridge(148, active=[(65913, 1)], completed=[65912])
    m = OBJS[65913][0]
    talk(b, obj(m[1]), 65913); ret(b, 65913, m[2], [])
    talk(b, obj(m[1]), 0x50011)
    action_result(b, obj(OBJS[65913][1][1]), 65913)
    emote(b, obj(OBJS[65913][2][1]), 65913)
    select(b, OBJS[65913][3][1])
    select(b, 0xE0000000)
    b._events_client(434, struct.pack('<II3f', 0, 65913, 1.0, 2.0, 3.0) + bytes(4))
    out.append(snapshot(b))
    b = bridge(134, active=[(66003, 2)], completed=[66002], level=5)
    talk(b, obj(OBJS[66003][0][1]), 66003)
    action_result(b, obj(OBJS[66003][1][1]), 66003)
    out.append(snapshot(b))
    return out


def stripped():
    keep = (bf.stn, evf.stn, bf.eop)
    bf.stn = evf.stn = bf.eop = None
    try:
        return replay()
    finally:
        bf.stn, evf.stn, bf.eop = keep


for label, kw in (('default mode', {}), ('OF_SCENES_NEW=1 + both trial sets installed', dict(SCENES_NEW='1', QUEST_TRIAL=S2)),
                  ('OF_SCENES_NEW=1 + OF_QUEST_EOBJ_CARRIER=all without OF_QUEST_EOBJ', dict(SCENES_NEW='1', QUEST_TRIAL=S2, QUEST_EOBJ_CARRIER='all'))):
    env(**kw)
    a = replay()
    n = stripped()
    check('off (%s): packets (bytes), rules messages and log lines of a replay with 766 / 953 / 994 / CT 3 / 434 on quest objects are identical '
          'with the modules present and with bridge_front.stn = event_flow.stn = bridge_front.eop = None' % label, a == n,
          [(i, k) for i in range(len(a)) for k in range(3) if a[i][k] != n[i][k]])
env(SCENES_NEW='1', QUEST_TRIAL=S1, QUEST_EOBJ='1')
a = replay()
for junk in ('', 'bogus', '1'):
    env(SCENES_NEW='1', QUEST_TRIAL=S1, QUEST_EOBJ='1', QUEST_EOBJ_CARRIER=junk)
    check('OF_QUEST_EOBJ=1 with OF_QUEST_EOBJ_CARRIER=%r: identical to OF_QUEST_EOBJ=1 alone (carrier tokens inert)' % junk, replay() == a)

# ---------------------------------------------------------------------------------------------- S1 / S2 install, negatives
env(SCENES_NEW='1', QUEST_TRIAL=S1)
b = bridge(148, completed=[65912])
p = b.evflow.plans
check('S1 installed without OF_QUEST_EOBJ: 65913 / 66003 are in the plans but NOT offered (eobj-interact kept closed)',
      p.get(65913) is not None and p.get(66003) is not None and not evf._available(p, b.evmirror, 65913)
      and 'stationTrial' not in p.get(65913) and 'stationTrial' not in p.get(66003))
env(SCENES_NEW='1', QUEST_TRIAL=S1, QUEST_EOBJ='1')
b = bridge(148, completed=[65912])
b5 = bridge(134, completed=[66002], level=5)
p = b.evflow.plans
check('S1 with OF_QUEST_EOBJ=1: both installed together, both waived, 65913 offered at Lv10 after 65912 and 66003 at Lv5 after 66002',
      p.get(65913)['stationTrial'] == ['eobj-interact'] and b5.evflow.plans.get(66003)['stationTrial'] == ['eobj-interact']
      and evf._available(p, b.evmirror, 65913) and evf._available(b5.evflow.plans, b5.evmirror, 66003))
check('negative: trial quests NOT named by S1 stay out of the plans (65915, 65938, 65951, 69389, 66207, 65856) although their files exist',
      all(p.get(q) is None for q in (65915, 65938, 65951, 69389, 66207, 65856)) and all(os.path.isfile(os.path.join(QDIR, 'trial', '%d.json' % q)) for q in (65915, 66207)))
check('negative: no listed quest changed (only the S1 quests carry stationTrial; capability lists untouched)',
      sorted(q for q, x in p.quests.items() if 'stationTrial' in x) == [65913, 66003]
      and all(p.get(q)['capabilities'] == PLAYABLE[q]['capabilities'] for q in PLAYABLE if q != 66079 and p.get(q) is not None)
      and evf.SUPPORTED_CAPABILITIES == {'guild-join', 'scene-zone-move', 'hand-over', 'cutscene', 'quest-var-sync', 'quest-battle', 'event-abort-cleanup'})
check('negative: 66003 is not offered below Lv5 or without 66002', not evf._available(bridge(134, completed=[66002], level=4).evflow.plans, bridge(134, completed=[66002], level=4).evmirror, 66003)
      and not evf._available(bridge(134, level=5).evflow.plans, bridge(134, level=5).evmirror, 66003))
env(SCENES_NEW='1', QUEST_TRIAL=S2, QUEST_EOBJ='1')
b = bridge(134, completed=[65933, 66002], level=10)
check('S2 with OF_QUEST_EOBJ=1 only: 65938 is installed but stays closed (its capability event-enemies needs OF_QUEST_EVENT_ENEMIES=1); 66003 offered',
      b.evflow.plans.get(65938) is not None and 'stationTrial' not in b.evflow.plans.get(65938) and not evf._available(b.evflow.plans, b.evmirror, 65938)
      and evf._available(b.evflow.plans, b.evmirror, 66003))
env(SCENES_NEW='1', QUEST_TRIAL=S2, QUEST_EOBJ='1', QUEST_EVENT_ENEMIES='1')
b = bridge(134, completed=[65933, 66002], level=10)
check('S2 with OF_QUEST_EVENT_ENEMIES=1 as well: 65938, 66003 offered; 65913 waived', evf._available(b.evflow.plans, b.evmirror, 65938)
      and evf._available(b.evflow.plans, b.evmirror, 66003) and b.evflow.plans.get(65913)['stationTrial'] == ['eobj-interact'])
env(SCENES_NEW='1', QUEST_TRIAL='66207', QUEST_EOBJ='1', QUEST_EOBJ_CARRIER='all')
b = bridge(141, completed=[66131], level=4)
check('negative: 66207 (hand-over-multi, not an eobj pilot) installed with every eobj switch on stays closed',
      b.evflow.plans.get(66207) is not None and not evf._available(b.evflow.plans, b.evmirror, 66207) and 'stationTrial' not in b.evflow.plans.get(66207))

# ---------------------------------------------------------------------------------------------- B-8.1 resolution table: 65913 x4, 66003 x3
env(SCENES_NEW='1', QUEST_TRIAL=S1, QUEST_EOBJ='1')
for qid, terr, done, level in ((65913, 148, [65912], 10), (66003, 134, [66002], 5)):
    rows = []
    for typ in (1, 0):
        for i, (base, inst, scene, seq) in enumerate(OBJS[qid]):
            b = bridge(terr, active=[(qid, seq)], completed=done, level=level)
            talk(b, obj(inst, typ), qid)
            first = (names(b), plays(b))
            ret(b, qid, scene, [])
            o = ops(b)
            held = 'EventFinish' not in names(b)
            answer(b, entry=entry(qid, seq, counters={'UI8AL' if qid == 65913 else 'UI8AH': i + 1}))
            rows.append((typ, first == (['EventStart', 'EventPlay'], [scene]), [(x['op'], x['eobj'], x['instance'], x['seq']) for x in o] == [('interact', base, inst, seq)],
                         held, names(b).count('EventFinish') == 1, any('target type %d' % typ in x for x in b.logs)))
    check('%d: each of its %d objects, type byte 1 and 0: Talk 766 (target = layout instance, handler = quest id) -> EventStart + EventPlay of the '
          'scene-map scene; return -> one interact {eobj, instance, seq}; EventFinish held for the rules answer, then exactly one; target type logged'
          % (qid, len(OBJS[qid])), len(rows) == 2 * len(OBJS[qid]) and all(all(r[1:]) for r in rows), rows)
check('66003 objects are the three 潮濕的黑土 of npcs/134.json (instances 3929266-68, scenes 2 / 3 / 4, seq 2)',
      [(o[0], o[1], o[2], o[3]) for o in OBJS[66003]] == [(2001237, 3929266, 2, 2), (2001238, 3929267, 3, 2), (2001239, 3929268, 4, 2)]
      and all(PILOT[66003]['eventObjects'][i]['name'] == '潮濕的黑土' for i in range(3)))

# ---------------------------------------------------------------------------------------------- definition Level-row placement (65981 shape, in memory)
env(SCENES_NEW='1', QUEST_EOBJ='1', QUEST_EOBJ_SPAWN='1')
fake = {65981: dict(questId=65981, name=DEFS[65981]['name'], eventObjects=[dict(seq=1, eobjBaseId=2000953, name=DEFS[65981]['steps'][1]['targetEobj'][0]['name'], scenes=[3],
                                                                                  placements=gen.level_rows(DEFS[65981], 1, 2000953))])}
keep = stn.allow_list
stn.allow_list = lambda path=None: fake
try:
    b = bridge(148)
    got = stn.resolve_eobj(b.evflow, obj(3802075))
    check('resolve_eobj fallback 3: an allow-listed object that is in no npcs table resolves by its definition Level row (instance 3802075 -> base 2000953)',
          got is not None and got[1]['eobjBaseId'] == 2000953 and 'definition Level row' in got[1]['resolvedBy'] and 3802075 not in {o['instanceId'] for o in b.evflow.table.doc['eobjs']}, got)
    b.evflow.plans.quests[65981] = copy.deepcopy(DEFS[65981])
    b.evflow.mirror.active[65981] = entry(65981, 1)
    b.c.sent.clear()
    b._events_spawn()
    sp = packets(b, 'ObjectSpawn')
    pos = tuple(struct.unpack('<3f', struct.pack('<3f', *fake[65981]['eventObjects'][0]['placements'][0]['position'])))
    check('OF_QUEST_EOBJ_SPAWN: the Level-row object is spawned at the definition position (base 2000953, layout 3802075; yaw 0, not in the Level row)',
          len(sp) == 1 and struct.unpack_from('<I', sp[0], 4)[0] == 2000953 and struct.unpack_from('<I', sp[0], 0xc)[0] == 3802075
          and struct.unpack_from('<3f', sp[0], 0x34) == pos, [x[0] for x in b.c.sent])
    b2 = bridge(134)
    check('the fallback is per territory: the same instance in another territory does not resolve', stn.resolve_eobj(b2.evflow, obj(3802075)) is None)
    # Use the two independently recorded placements. Never dispatch the unverified seq 3 cutscene.
    with open(os.path.join(QDIR, 'station-battle-observations.json'), encoding='utf-8') as fp:
        observations = json.load(fp)['swords']
    objects = []
    for sword in observations:
        seq = sword['questUses'][0]['seq']
        posrow, = gen.level_rows(DEFS[65981], seq, sword['eobjBaseId'])
        check('65981 placement %d' % seq, posrow['instanceId'] == sword['instanceId'] and
              max(abs(x-y) for x, y in zip(posrow['position'], sword['position'])) < .001)
        posrow.update(position=sword['position'], yaw=sword['yaw'], layer=sword['layer'])
        objects.append(dict(seq=seq, eobjBaseId=sword['eobjBaseId'], name=sword['name'], placements=[posrow]))
    fake[65981]['eventObjects'] = objects
    for territory, seq, expected in [(148, 1, 3802075), (148, 2, None), (148, 3, 4202446), (134, 1, None), (134, 3, None)]:
        trial = bridge(territory)
        flow = trial.evflow
        flow.plans.quests[65981] = copy.deepcopy(DEFS[65981])
        flow.mirror.active[65981] = entry(65981, seq)
        label = '65981 territory %d seq %d' % (territory, seq)
        for oid in (3802075, 4202446):
            check(label + ' target %d' % oid, (stn.resolve_eobj(flow, obj(oid)) is not None) == (oid == expected))
        check(label + ' spawn once', stn.spawn_objects(trial) == int(expected is not None) and stn.spawn_objects(trial) == 0)
        spawned = packets(trial, 'ObjectSpawn')
        check(label + ' correct layout', [struct.unpack_from('<I', payload, 12)[0] for payload in spawned] ==
              ([] if expected is None else [expected]))
        if expected:
            aid = flow.table.entity_of[('eobj', expected)]
            row = flow.table.spawned[aid][1]
            check(label + ' preserves observed rotation', row['yaw'] == next(s['yaw'] for s in observations if s['instanceId']==expected))
finally:
    stn.allow_list = keep

# ---------------------------------------------------------------------------------------------- carriers routed to the same handler
M = OBJS[65913]
def old_route(b_target, handler, active=((65913, 1),)):
    """The packets the same Talk gets with OF_QUEST_EOBJ=1 and no carrier token (today's answer)."""
    keep_env = os.environ.get('OF_QUEST_EOBJ_CARRIER')
    os.environ.pop('OF_QUEST_EOBJ_CARRIER', None)
    try:
        bo = bridge(148, active=list(active), completed=[65912])
        talk(bo, b_target, handler)
        return [x[:3] for x in bo.c.sent]
    finally:
        if keep_env is not None:
            os.environ['OF_QUEST_EOBJ_CARRIER'] = keep_env


env(SCENES_NEW='1', QUEST_TRIAL=S1, QUEST_EOBJ='1')
b = bridge(148, active=[(65913, 1)], completed=[65912])
action_result(b, obj(M[0][1]), 65913)
emote(b, obj(M[0][1]), 65913)
select(b, M[0][1])
check('carrier sub-switch off: 953 / 994 get the safety net (start + finish), CT 3 nothing; no op, no scene',
      names(b) == ['EventStart', 'EventFinish', 'EventStart', 'EventFinish'] and not ops(b) and not plays(b), names(b))
for token, send, typ, label in (('953', action_result, 18, 'C3 953 ActionResult'), ('994', emote, 2, 'C4 994 Emote')):
    env(SCENES_NEW='1', QUEST_TRIAL=S1, QUEST_EOBJ='1', QUEST_EOBJ_CARRIER=token)
    b = bridge(148, active=[(65913, 1)], completed=[65912])
    send(b, obj(M[1][1]), 65913)
    st = packets(b, 'EventStart')
    first = (names(b), plays(b))
    ret(b, 65913, M[1][2], [])
    o = ops(b)
    answer(b, entry=entry(65913, 1, counters={'UI8AL': 1}))
    fin = packets(b, 'EventFinish')
    check('%s=%s: %s on a quest object -> EventStart (event type %d) + EventPlay scene %d; return -> interact {eobj, instance}; one EventFinish echoing type %d'
          % (stn.CARRIER_SWITCH, token, label, typ, M[1][2], typ),
          first == (['EventStart', 'EventPlay'], [M[1][2]]) and st == [ep.event_start(obj(M[1][1]), 65913, typ, 0, 0)[1]]
          and [(x['op'], x['eobj'], x['instance']) for x in o] == [('interact', M[1][0], M[1][1])] and fin == [ep.event_finish(65913, typ, evf.FINISH_RESULT, 0)[1]],
          (first, o, names(b)))
    b = bridge(148, active=[(65913, 1)], completed=[65912])
    send(b, obj(4242424), 65913)
    check('%s: the same packet on an object that is not a quest object keeps the safety net' % label, names(b) == ['EventStart', 'EventFinish'] and not ops(b))
env(SCENES_NEW='1', QUEST_TRIAL=S1, QUEST_EOBJ='1', QUEST_EOBJ_CARRIER='953')
b = bridge(148, active=[(65913, 1)], completed=[65912])
action_result(b, obj(M[1][1]), 0x50011)
check('953 with a handler that is not a quest id and handler-any off: safety net', names(b) == ['EventStart', 'EventFinish'] and not ops(b))
env(SCENES_NEW='1', QUEST_TRIAL=S1, QUEST_EOBJ='1', QUEST_EOBJ_CARRIER='953,handler-any')
b = bridge(148, active=[(65913, 1)], completed=[65912])
action_result(b, obj(M[1][1]), 0x50011, arg=5)
st, fin = packets(b, 'EventStart'), packets(b, 'EventFinish')
check('953 + handler-any with a non-quest handler: the client\'s own start is answered first (EventStart + EventFinish of 0x50011, type 18, arg 5), '
      'then quest 65913 is started by the server (type 1) and its scene played',
      names(b) == ['EventStart', 'EventFinish', 'EventStart', 'EventPlay'] and st[0] == ep.event_start(obj(M[1][1]), 0x50011, 18, 0, 5)[1]
      and fin == [ep.event_finish(0x50011, 18, evf.FINISH_RESULT, 5)[1]] and st[1] == ep.event_start(obj(M[1][1]), 65913, 1, 0, 0)[1] and plays(b) == [M[1][2]], names(b))
env(SCENES_NEW='1', QUEST_TRIAL=S1, QUEST_EOBJ='1', QUEST_EOBJ_CARRIER='handler-any')
b = bridge(148, active=[(65913, 1)], completed=[65912])
talk(b, obj(M[2][1]), 0x50011)
st, fin = packets(b, 'EventStart'), packets(b, 'EventFinish')
check('C2 handler-any: Talk handler 0x50011 on a quest object -> that session started and finished, then quest 65913 started by the server and its scene played',
      names(b) == ['EventStart', 'EventFinish', 'EventStart', 'EventPlay'] and st[1] == ep.event_start(obj(M[2][1]), 65913, 1, 0, 0)[1]
      and fin == [ep.event_finish(0x50011, 1, evf.FINISH_RESULT, 0)[1]] and plays(b) == [M[2][2]], names(b))
ret(b, 65913, M[2][2], [])
check('C2 handler-any: the return sends the same interact op', [(x['op'], x['eobj'], x['instance']) for x in ops(b)] == [('interact', M[2][0], M[2][1])])
b = bridge(148, completed=[65912])
talk(b, obj(M[2][1]), 0x50011)
check('C2 handler-any: no active quest targets the object -> exactly the old route of the handler kind',
      [x[:3] for x in b.c.sent] == old_route(obj(M[2][1]), 0x50011, active=()) and not ops(b))
env(SCENES_NEW='1', QUEST_TRIAL=S1, QUEST_EOBJ='1', QUEST_EOBJ_CARRIER='select')
b = bridge(148, active=[(65913, 1)], completed=[65912])
select(b, M[3][1], 0)
first = (names(b), plays(b), packets(b, 'EventStart'))
select(b, M[3][1], 0)
again = names(b)
ret(b, 65913, M[3][2], [])
check('C7 select (TEST AID): CT 3 of a quest object -> the server starts quest 65913 on (instance | 1<<32) and plays its scene; a repeated select while open '
      'does nothing; the return sends interact',
      first[:2] == (['EventStart', 'EventPlay'], [M[3][2]]) and first[2] == [ep.event_start(obj(M[3][1]), 65913, 1, 0, 0)[1]] and again == first[0]
      and [(x['op'], x['eobj'], x['instance']) for x in ops(b)] == [('interact', M[3][0], M[3][1])] and any('C7 select' in x and 'TEST AID' in x for x in b.logs), (first, again))
answer(b, entry=entry(65913, 1, counters={'UI8AL': 1}))
n0 = len(b.c.sent)
select(b, M[3][1], 0)
check('C7 select: the same object again within %.0f s after the event ended starts nothing' % stn.SELECT_REPEAT_S, len(b.c.sent) == n0)
b.evflow.station_last_select = (M[3][1], -100.0)
select(b, M[3][1], 0)
check('C7 select: later it starts again (the rules decide whether it counts)', names(b)[-2:] == ['EventStart', 'EventPlay'])
b = bridge(148, active=[(65913, 1)], completed=[65912])
select(b, evf.load_json(os.path.join(bf.DATA, 'npcs', '148.json'))['npcs'][0]['instanceId'], 0)
select(b, 0xE0000000)
select(b, 4242424)
check('C7 select: an NPC, a cleared target or an unknown object starts nothing', not b.c.sent)
env(SCENES_NEW='1', QUEST_TRIAL=S1, QUEST_EOBJ_CARRIER='all')
b = bridge(148, active=[(65913, 1)], completed=[65912])
select(b, M[3][1], 0); action_result(b, obj(M[1][1]), 65913)
check('every carrier token is inert without OF_QUEST_EOBJ=1 (select: nothing; 953: safety net)', names(b) == ['EventStart', 'EventFinish'] and not ops(b))
env(SCENES_NEW='1', QUEST_TRIAL=S1, QUEST_EOBJ='1', QUEST_EOBJ_CARRIER='953')
b = bridge(148, active=[(65913, 1)], completed=[65912])
keep = stn.route_quest_eobj
stn.route_quest_eobj = lambda *a, **k: 1 / 0
try:
    action_result(b, obj(M[1][1]), 65913)
finally:
    stn.route_quest_eobj = keep
check('an exception inside a carrier route ends the event it started (one EventFinish, result 0)',
      names(b) == ['EventStart', 'EventFinish'] and not b.evflow.open and any('flow error' in x for x in b.logs))

# ---------------------------------------------------------------------------------------------- probe (OF_SCENE_PROBE=1, log only)
env(SCENES_NEW='1', QUEST_TRIAL=S1, QUEST_EOBJ='1', SCENE_PROBE='1')
b = bridge(148, active=[(65913, 1)], completed=[65912])
npc = evf.load_json(os.path.join(bf.DATA, 'npcs', '148.json'))['npcs'][0]
talk(b, obj(npc['instanceId']), 0x50011)
b.evflow.open.clear()
talk(b, obj(M[0][1]), 65913); b.evflow.open.clear()
talk(b, obj(M[0][1]), 0x50011); b.evflow.open.clear()
action_result(b, obj(M[1][1]), 65913)
emote(b, obj(M[2][1]), 65913)
b._events_client(434, struct.pack('<II3f', 7, 65913, 1.0, 2.0, 3.0) + bytes(4))
talk(b, obj(3456789), 65913); b.evflow.open.clear()
lines = [x for x in b.logs if x.startswith('EOBJPROBE')]
want = ['EOBJPROBE on', 'EOBJPROBE C1 talk', 'EOBJPROBE C2 talk', 'EOBJPROBE C3 action-result', 'EOBJPROBE C4 emote', 'EOBJPROBE C6 range', 'EOBJPROBE C1 talk']
check('probe: one line per candidate (on, C1, C2, C3, C4, C6, unknown object); an NPC click gets no EOBJPROBE line',
      [next((w for w in want if x.startswith(w)), x) for x in lines] == want, lines)
check('probe lines name the object, its source, the current-step quest and what the front does',
      'eobj 2000748' in lines[1] and 'placement table' in lines[1] and "65913 seq 1" in lines[1] and 'event-object route' in lines[1]
      and 'old route' in lines[2] and 'safety net' in lines[3] and 'carrier 953 off' in lines[3] and 'unknown layout object 3456789' in lines[6], lines)
b = bridge(148, active=[(65913, 1)], completed=[65912])
select(b, 3456789, 0)
check('probe C7: a select of an unknown layout-range object (not an NPC) is logged too', any('EOBJPROBE C7 select CT 3 object %#x' % 3456789 in x and 'unknown layout object' in x
                                                                                       for x in b.logs), [x for x in b.logs if 'EOBJPROBE' in x])
select(b, M[3][1], 0)
b._events_client(999, struct.pack('<II', 0, M[3][1]) + bytes(8))
b._events_client(999, bytes(16))
talk(b, obj(M[3][1]), 65913)
lines = [x for x in b.logs if x.startswith('EOBJPROBE')]
check('probe C7: a select of a quest object is logged with the object; an undecoded packet that contains its instance id is flagged, one that does not '
      'is not; the Talk that follows is reported as "followed by"',
      any(x.startswith('EOBJPROBE C7 select CT 3 object %#x' % M[3][1]) and 'eobj 2000751' in x for x in lines)
      and sum('undecoded op=999' in x for x in lines) == 1 and any('followed by Talk op=766' in x for x in lines), lines)
b = bridge(148, active=[(65913, 1)], completed=[65912])
select(b, M[3][1], 0)
b.eobj_probe_watch['t0'] -= 10
b._events_client(911, bytes(24))
check('probe C7/C8: no event start within the watch time -> one "no event start" line', sum('no event start within' in x for x in b.logs) == 1
      and b.eobj_probe_watch is None, [x for x in b.logs if 'EOBJPROBE' in x])
for kw in (dict(SCENES_NEW='1', QUEST_TRIAL=S1, QUEST_EOBJ='1'), dict(SCENES_NEW='1', QUEST_TRIAL=S1, QUEST_EOBJ='1', QUEST_EOBJ_CARRIER='all')):
    env(**kw)
    a = replay()
    env(SCENE_PROBE='1', **kw)
    n = replay()
    check('probe changes no packet and no rules message (%s): only log lines are added' % ','.join(sorted(kw)),
          [x[:2] for x in a] == [x[:2] for x in n] and all(set(x[2]) <= set(y[2]) for x, y in zip(a, n)) and any('EOBJPROBE' in l for y in n for l in y[2]))
env()
b = bridge(148, active=[(65913, 1)], completed=[65912])
talk(b, obj(M[0][1]), 65913)
check('probe off: no EOBJPROBE line', not any('EOBJPROBE' in x for x in b.logs))
b.eobj_probe_noted = False
keep = stn.name_object
stn.name_object = lambda *a: 1 / 0
os.environ['OF_SCENE_PROBE'] = '1'
try:
    b2 = bridge(148, active=[(65913, 1)], completed=[65912])
    talk(b2, obj(M[0][1]), 0x50011)
finally:
    stn.name_object = keep
    os.environ.pop('OF_SCENE_PROBE', None)
check('a probe error is logged and the packet is still answered as without the probe', any('EOBJPROBE tap error' in x for x in b2.logs)
      and [x[:3] for x in b2.c.sent] == old_route(obj(M[0][1]), 0x50011))

env()
check('playable.json is byte-identical after all checks', sha(PLAYABLE_PATH) == HASH_BEFORE)
print('eobj install checks: %d/%d' % (sum(R), len(R)))
sys.exit(0 if all(R) else 1)
