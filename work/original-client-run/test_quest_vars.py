"""E28 quest-var-sync engineering checks for quest_vars.py (switch OF_QUEST_VARS=1, default off; spec work/e28/specs/quest-var-sync.md
section 9 front tests 1-5), its guarded lines in event_flow.py / station_flow.py / bridge_front.py and the table
data/original-client/quests/quest-vars.json (generator tools/story/build_quest_vars.py). No sockets, no client, no rules host:
bridge_front.BridgeConn methods run on a fake connection, the client's packets and the rules answers are synthetic. Run: python -B test_quest_vars.py.

Nothing here proves client behaviour: that the marker of a credited NPC disappears and that the repeat scene is the right one are INFERRED
(work/e28/live-checklist.md L1-L3, L7)."""
import argparse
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
OWN = ('OF_QUEST_VARS', 'OF_QUEST_VARS_COMPLETE', 'OF_QUEST_VARS_SEED', 'OF_QUEST_VARS_ADVANCE', 'OF_QUEST_VARS_RETALK',
       'OF_QUEST_TRADE_MULTI', 'OF_QUEST_ALLOW_HANDOVER', 'OF_SCENES_NEW', 'OF_QUEST_TRIAL', 'OF_QUEST_EOBJ', 'OF_QUEST_INTRO',
       'OF_QUEST_SCENE_FLAGS', 'OF_QUEST_CUTSCENE_FLAGS')
for k in OWN + ('OF_QUEST_EOBJ_CAST', 'OF_QUEST_EOBJ_SPAWN', 'OF_QUEST_EOBJ_SPAWN_HANDLER', 'OF_QUEST_BATTLE', 'OF_QUEST_EVENT_ENEMIES',
                'OF_QUEST_EMOTE', 'OF_SCENE_PROBE', 'OF_OPENING', 'OF_NPC_SPAWN', 'OF_NPC_EOBJ', 'OF_EVENTS', 'OF_TRAVEL',
                'OF_QUEST_CUTSCENE_FLAGS', 'OF_QUEST_RANGE', 'OF_ROOM_WARP', 'OF_QUEST_SCENE_FLAGS', 'OF_OPENING_EXIT', 'OF_SWITCHTALK_SCENE'):
    os.environ.pop(k, None)

import bridge_front as bf         # noqa: E402
import event_flow as evf          # noqa: E402
import event_packets as ep        # noqa: E402
import quest_vars as qv           # noqa: E402
import station_flow as stn        # noqa: E402

R = []


def check(name, ok, info=''):
    R.append(bool(ok))
    print(('PASS ' if ok else 'FAIL ') + name + ((' :: ' + str(info)) if info and not ok else ''))


def env(**kw):
    for k in OWN:
        os.environ.pop(k, None)
    for k, v in kw.items():
        if v is not None:
            os.environ['OF_' + k] = str(v)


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
    """active: (quest, seq) or (quest, seq, counters)."""
    b = object.__new__(bf.BridgeConn)
    b.c = FakeConn(); b.lock = threading.RLock(); b.logs = []; b.L = b.logs.append
    b.link = FakeLink(); b.a = argparse.Namespace(territory=territory, e3_load=set(), e3_move=False)
    b.free = list(range(1, 200)); b.next_id = 0x40000001; b.pos = (0.0, 0.0, 0.0); b.rot = 0.5
    b.in_world = True; b.zoning = False; b.evflow = None; b.evmirror = None; b.player = 0x10000005
    b.actors = {}; b.models = {}
    b.send = lambda name, payload, src=None: b.c.sent.append((name, None, bytes(payload), src))
    b.r_quest_state(dict(type='quest-state', active=[entry(a[0], a[1], slot=i, counters=a[2] if len(a) > 2 else None) for i, a in enumerate(active)],
                         completed=list(completed), attuned=[], level=level, jobId=3))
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
    return [struct.unpack_from('<IBBxxI', p, 0) for n, _, p, _ in b.c.sent if n == 'EventFinish']


def starts(b):
    return [n for n, _, _, _ in b.c.sent if n == 'EventStart']


def ops(b):
    return [m for m in b.link.msgs if m.get('type') == 'quest-op']


def obj(instance, typ=1):
    return (typ << 32) | instance


def snapshot(b):
    return ([(n, o, p) for n, o, p, _ in b.c.sent], [dict(m) for m in b.link.msgs], b.build_logs + b.logs)


NPCS = {}


def npc(t, base):
    if t not in NPCS:
        NPCS[t] = {n['enpcBaseId']: n for n in evf.load_json(os.path.join(bf.DATA, 'npcs', '%d.json' % t))['npcs']}
    return NPCS[t].get(base)


TABLE = qv.table()
PLAY = {q['questId']: q for q in evf.load_json(os.path.join(QDIR, 'playable.json'))['quests']}

# ============================================================================================== 0. import / off
check('import reads nothing that changes behaviour: off, served() drops the token, describe names the switch',
      not qv.on() and qv.TOKEN not in evf.served_capabilities() and qv.TOKEN in evf.SUPPORTED_CAPABILITIES and qv.SWITCH in qv.describe())
check('the two capability lists are identical (tools/claude/check_capabilities.py) and both name quest-var-sync',
      subprocess.run([sys.executable, '-B', os.path.join(ROOT, 'tools', 'claude', 'check_capabilities.py'), '--root', ROOT], capture_output=True).returncode == 0
      and evf.SUPPORTED_CAPABILITIES == {'guild-join', 'scene-zone-move', 'hand-over', 'cutscene', 'quest-var-sync', 'quest-battle', 'event-abort-cleanup'})
env(SCENES_NEW='1')
b = bridge(145, completed=[66283], level=24)
check('off: 66284 (capabilities [quest-var-sync]) is not offered and reports the token as unsupported',
      not evf._available(b.evflow.plans, b.evmirror, 66284) and evf.unsupported_capabilities(b.evflow.plans.get(66284)) == [qv.TOKEN])
env(SCENES_NEW='1', QUEST_VARS='1')
b = bridge(145, completed=[66283], level=24)
check('on: 66284 offered with 66283 done at Lv24, one EVENTS quest-vars line at flow build',
      evf._available(b.evflow.plans, b.evmirror, 66284) and evf.unsupported_capabilities(b.evflow.plans.get(66284)) == []
      and sum('quest-vars switch on' in x for x in b.build_logs) == 1, b.build_logs[-3:])


def walk_66245(credited):
    """66245 seq 1 at NPC 1000557 with or without its own nibble set (re-talk)."""
    counters = {'UI8BH': 1} if credited else {}
    b = bridge(152, active=[(66245, 1, counters)], completed=[69392], level=20)
    talk(b, obj(npc(152, 1000557)['instanceId']), 66245)
    if plays(b):
        ret(b, 66245, plays(b)[-1], [0, 0])
    return snapshot(b), b


env(SCENES_NEW='1')
with_mod = [walk_66245(False), walk_66245(True)]
saved = evf.qv
try:
    evf.qv = None
    without = [walk_66245(False), walk_66245(True)]
finally:
    evf.qv = saved
check('off: the 66245 talks (fresh and with a set nibble) send the same packets, rules messages and log lines with and without the module',
      [w[0] for w in with_mod] == [w[0] for w in without] and all(w[0][0] for w in with_mod))

# ============================================================================================== 1. 66207 repeat scene by guard
ON = dict(SCENES_NEW='1', QUEST_TRIAL='66207', QUEST_TRADE_MULTI='1', QUEST_ALLOW_HANDOVER='1', QUEST_VARS='1')
GUARD_VAR = {t['id']: (t['var'], t['repeatScene']) for t in next(r for r in TABLE[66207]['seqs'] if r['seq'] == 1)['targets']}
check('table 66207 seq 1: guards 1004599 / 1004600 / 1004601 gate UI8AL / UI8BH / UI8BL, repeat scenes 3 / 6 / 9',
      GUARD_VAR == {1004599: ('UI8AL', 3), 1004600: ('UI8BH', 6), 1004601: ('UI8BL', 9)})
bad = []
for g, (var, rep) in GUARD_VAR.items():
    env(**ON)
    b = bridge(141, active=[(66207, 1, {'UI8AH': 1, var: 1, 'UI8CH': 2})], completed=[66131], level=4)
    talk(b, obj(npc(141, g)['instanceId']), 66207)
    if plays(b) != [rep] or ops(b) or finishes(b):
        bad.append((g, 'play', plays(b), ops(b)))
    ret(b, 66207, rep, [0, 0])
    if finishes(b) != [(66207, evf.EV_TALK, evf.FINISH_RESULT, 0)] or ops(b) or len(starts(b)) != 1:
        bad.append((g, 'finish', finishes(b), ops(b)))
    env(**dict(ON, QUEST_VARS_RETALK='silent'))
    b = bridge(141, active=[(66207, 1, {'UI8AH': 1, var: 1, 'UI8CH': 2})], completed=[66131], level=4)
    talk(b, obj(npc(141, g)['instanceId']), 66207)
    if plays(b) or ops(b) or finishes(b) != [(66207, evf.EV_TALK, evf.FINISH_RESULT, 0)]:
        bad.append((g, 'silent', plays(b), finishes(b)))
check('1 a credited guard plays its repeat scene (3/6/9), no rules op, exactly one EventFinish after the return; RETALK=silent: one EventFinish only',
      not bad, bad)
env(**ON)
b = bridge(141, active=[(66207, 1, {'UI8AH': 1, 'UI8AL': 1, 'UI8CH': 2})], completed=[66131], level=4)
talk(b, obj(npc(141, 1004600)['instanceId']), 66207)
check('... a guard whose nibble is still 0 opens the trade scene as before (not the repeat scene)', plays(b) and plays(b)[-1] not in (3, 6, 9), plays(b))
b = bridge(141, active=[(66207, 1, {'UI8AH': 1, 'UI8AL': 1, 'UI8CH': 2})], completed=[66131], level=4)
s = evf.Session('Quest', 66207, 0); st = evf.Step()
check('3 target_done reads the mirror (a zone rebuild from 398 gives the same answer); unknown target / other quest = None',
      qv.target_done(b.evmirror.active[66207], 66207, 1004599) is True and qv.target_done(b.evmirror.active[66207], 66207, 1004600) is False
      and qv.target_done(b.evmirror.active[66207], 66207, 1003995) is None and qv.target_done(None, 66207, 1004599) is None)

# ============================================================================================== 2. 66003 credited object
env(SCENES_NEW='1', QUEST_TRIAL='66003', QUEST_VARS='1')
b = bridge(141, active=[(66003, 2, {'UI8AH': 1, 'UI8AL': 1, 'UI8CH': 1})], completed=[], level=10)
s = evf.Session('Quest', 66003, 0x4000_0001); st = evf.Step()
b.evflow.open[66003] = s
stn.route_quest_eobj(b.evflow, s, st, dict(eobjBaseId=2001237, instanceId=1, name='潮濕的黑土'))
names = [p[0] for p in st.packets]
check('2 a credited object (66003 2001237 UI8AL=1): no scene, EventFinish at once, no rules op (repeat scene null)',
      names == ['EventFinish'] and not st.rules and any('quest-vars: object 2001237 already credited' in n for n in st.notes), (names, st.notes))
s = evf.Session('Quest', 66003, 0x4000_0001); st = evf.Step()
b.evflow.open[66003] = s
stn.route_quest_eobj(b.evflow, s, st, dict(eobjBaseId=2001238, instanceId=2, name='潮濕的黑土'))
check('... an object whose nibble is 0 still reaches the interaction lookup (not finished by quest-vars)',
      not any('quest-vars' in n for n in st.notes), st.notes)

# ============================================================================================== 4. QUESTVARS log line
env(SCENES_NEW='1', QUEST_VARS='1')
b = bridge(152, active=[(66245, 1)], completed=[69392], level=20)
st = evf.Step()
e = entry(66245, 1, counters={'UI8BH': 1, 'UI8AL': 1})
b.evflow._apply_quest_msg(dict(type='quest-update', questId=66245, entry=e), st)
line = [n for n in st.notes if n.startswith('QUESTVARS')]
hexv = ''.join('%02x' % x for x in e['vars'])
check('4 one QUESTVARS line per 718: slot, quest, seq, the 12 hex digits equal to the entry bytes, the named nibbles',
      line == ['QUESTVARS slot 0 quest 66245 seq 1 vars %s named {"UI8AL": 1, "UI8BH": 1}' % hexv] and hexv == '011000000000', line)
env(SCENES_NEW='1')
st = evf.Step()
b.evflow._apply_quest_msg(dict(type='quest-update', questId=66245, entry=e), st)
check('... no QUESTVARS line with the switch off', not [n for n in st.notes if n.startswith('QUESTVARS')])

# ============================================================================================== 5. generator
gen_check = subprocess.run([sys.executable, '-B', os.path.join(ROOT, 'tools', 'story', 'build_quest_vars.py'), '--check'], capture_output=True, text=True,
                           encoding='utf-8', env=dict(os.environ, PYTHONIOENCODING='utf-8'))
check('5 tools/story/build_quest_vars.py --check reproduces quest-vars.json byte for byte', gen_check.returncode == 0, gen_check.stdout + gen_check.stderr)
spec = importlib.util.spec_from_file_location('build_quest_vars', os.path.join(ROOT, 'tools', 'story', 'build_quest_vars.py'))
gen = importlib.util.module_from_spec(spec); spec.loader.exec_module(gen)

check('5 rock use item never increases with fragment collection',
      [(s['seq'], i['eventItemId'], i['seed'], i.get('perCredit'))
       for s in TABLE[66323]['seqs'] if s['seq'] for i in s.get('items', [])] == [
          (1, 2000616, 1, None), (2, 2000616, 0, None), (2, 2000617, 0, 1),
          (255, 2000616, 0, None), (255, 2000617, 5, None)])


def report_items(qid):
    return [(i['eventItemId'], i['seed']) for s in TABLE[qid]['seqs'] if s['seq'] == 255 for i in s.get('items', [])]


check('5 report counts use the matching final trade and preserve prior collection and multi-item stages',
      all(report_items(q) == rows for q, rows in {
          65923: [(2000237, 2)], 66039: [(2000369, 3)], 66447: [(2000711, 2)],
          65991: [(2000796, 2)], 66310: [(2000612, 1), (2000613, 1)]}.items()))


for envoy, first, second in ((66043,2000456,2000457), (66064,2000445,2000446), (66082,2000458,2000459)):
    for phase in TABLE[envoy]['seqs']:
        if not phase['seq']:
            continue
        pair = [(first, 'UI8BH', 1), (second, 'UI8BL', 1)]
        if phase['seq'] > 5:
            pair = [(first, 'UI8BH', 0), (second, 'UI8BL', 1)] if envoy == 66064 else [(second, 'UI8BH', 1)]
        check('envoy letters %d seq %d' % (envoy, phase['seq']),
              [(x['eventItemId'], x['var'], x['seed']) for x in phase['items']] == pair)


check('5 literal counts for lower-case trade helpers', all(report_items(q)==[(item,count)] for q,item,count in (
    (66154,2000399,3),(66894,2001215,2),(69390,2003025,3),(69394,2003005,3),(69397,2003009,3),(69405,2003018,3))))
lower = gen.load(os.path.join(gen.LUA_DIR,'66154.json'))
lower_trade = [i for i in gen.load(os.path.join(gen.MAP_DIR,'66154.json'))['interactions']
               if i['sequence']==255 and i.get('handsOverItems')]
lower_item = dict(define='ITEM0',eventItemId=2000399)
check('5 lower-case helper in matching trade scene',gen.finish_trade_count(lower,lower_trade,lower_item)==3)
check('5 lower-case helper in unrelated scene is not sufficient',gen.finish_trade_count(
    lower,[dict(lower_trade[0],scenes=[dict(scene=20,handsOverItems=True)])],lower_item) is None)


def literal_trade(actor=9, item=7, qty=3, seq='SEQ_FINISH', copies=1):
    expr = '{1={1=ITEM0, 2=%d, 3=false, 4=0, 5=0, 6=0, 7=0, 8=0}}[p1]' % qty
    step = dict(condition='p2 == %s and p3 == ACTOR1' % seq, args=[dict(expr=expr)])
    lua = dict(defines=dict(ITEM0=dict(value=item), ACTOR1=dict(value=actor)),
               hooks=dict(GetNpcTradeItemInfo=dict(steps=[step] * copies)))
    return gen.finish_trade_count(lua, [dict(actor=dict(id=9), tradeItems=[dict(eventItemId=7)])],
                                  dict(eventItemId=7, define='ITEM0'))


check('5 only one unambiguous final trade with the correct recipient, item and nibble is accepted',
      literal_trade() == 3 and all(x is None for x in (literal_trade(actor=8), literal_trade(item=6),
          literal_trade(qty=16), literal_trade(seq='SEQ_01'), literal_trade(copies=2))))
sources = gen.definition_sources()
held_sources = [name for name, rows in sources if any('/e27-' + kind + '-' in name.lower()
                for kind in ('class', 'job', 'doh', 'gap-unlock', 'side'))]
check('5a held class, job, trade, unlock and side records cannot override runtime definitions',
      not held_sources and all(gen.find_def(sources, i)[0] for i in (65975, 65977, 66615)), held_sources)
st_ = gen.stats(evf.load_json(qv.TABLE_PATH))
check('5b spec section 12 counts: group A 65 quests (per-target 62, mixed 3), shared 37', (st_['groupA'], st_['per-target'], st_['mixed'], st_['shared']) == (65, 62, 3, 37), st_)
DEFS = {q['questId']: q for q in evf.load_json(os.path.join(QDIR, 'definitions-e25d.json'))['quests']}
TRIALQ = {}
bad = []
for qid, q in TABLE.items():
    d = PLAY.get(qid) or DEFS.get(qid)
    if d is None and os.path.isfile(os.path.join(QDIR, 'trial', '%d.json' % qid)):
        d = evf.load_json(os.path.join(QDIR, 'trial', '%d.json' % qid))
    for r in q['seqs']:
        if r['status'] != 'ok' or r['kind'] not in ('per-target', 'mixed', 'shared'):
            continue
        step = next((x for x in (d or {}).get('steps', []) if x['seq'] == r['seq']), None)
        ids = {n['enpcBaseId'] for n in (step or {}).get('targetEnpc', [])} | set(gen.eobj_ids(step))
        bad += [(qid, r['seq'], t['id']) for t in r['targets'] if t['id'] not in ids]
check('5c every target of an actionable row is an NPC / EObj target of its definition step', not bad, bad[:5])
names = {}
for qid, q in TABLE.items():
    for r in q['seqs']:
        for t in r.get('targets', []):
            if t['kind'] == 'enpc' and t.get('name'):
                names[t['id']] = t['name']
mism = [(i, n) for i, n in names.items() if any(x['enpcBaseId'] == i and x['name'] != n for d in list(PLAY.values()) for s_ in d['steps'] for x in s_.get('targetEnpc', []))]
check('5d target names are copied from the decoded script defines and agree with the definitions where both name the NPC', not mism, mism[:5])

# ============================================================================================== sweep on the real scene maps
# Every playable.json quest with an actionable row (per-target, mixed, shared), under the Play-Trial switch set: each target NPC has a
# placement in its territory, its interaction plays a scene and sends exactly one talk / hand-over for that NPC; a re-talk of a credited
# per-target NPC plays its repeat scene or ends, with no rules op; a re-talk on a shared row is refused already-credited by the rules and ends
# with one EventFinish; the sequence moves only after the last target. Orders: all for up to 3 targets, else forward and reversed.
TRIAL = dict(SCENES_NEW='1', QUEST_VARS='1', QUEST_ALLOW_HANDOVER='1', QUEST_INTRO='1', QUEST_SCENE_FLAGS='1', QUEST_CUTSCENE_FLAGS='0')
SWEEP = []
for qid, q in sorted(PLAY.items()):
    for r in (TABLE.get(qid) or {}).get('seqs', []):
        if r['status'] == 'ok' and r['kind'] in ('per-target', 'mixed', 'shared'):
            SWEEP.append((qid, r))
check('sweep set: the 11 listed quests with an actionable row (10 installed before + 66284)',
      sorted(q for q, _ in SWEEP) == [66155, 66245, 66284, 66297, 66313, 66379, 66433, 66474, 66496, 66499, 66711], sorted(q for q, _ in SWEEP))


def drain(b, qid, n_ops, deliver):
    """Return every scene of the open session until a rules op appears (the confirm of a trade is [1, 0, 0], else the 2-dword tail)."""
    for _ in range(12):
        s_ = b.evflow.open.get(qid)
        if s_ is None or s_.waiting != 'return' or len(ops(b)) > n_ops:
            return
        ret(b, qid, plays(b)[-1], [1, 0, 0] if deliver else [0, 0])


def close(b, qid):
    for _ in range(12):
        s_ = b.evflow.open.get(qid)
        if s_ is None or s_.waiting != 'return':
            return
        ret(b, qid, plays(b)[-1], [0, 0])


for qid, row in SWEEP:
    q = PLAY[qid]
    st = next(x for x in q['steps'] if x['seq'] == row['seq'])
    terr = {n['enpcBaseId']: n['territoryId'] for n in st['targetEnpc']}
    deliver = st['type'] == 'deliver-item'
    tg = [t['id'] for t in row['targets']]
    nxt = q['steps'][[x['seq'] for x in q['steps']].index(row['seq']) + 1]['seq']
    orders = list(itertools.permutations(tg)) if len(tg) <= 3 else [tuple(tg), tuple(reversed(tg))]
    bad = []
    try:
        missing = [n for n in tg if npc(terr[n], n) is None]
    except KeyError as e:
        missing = [str(e)]
    if missing:
        bad.append(('no placement', missing))
    for order in ([] if missing else orders):
        counters = {}
        for i, n in enumerate(order):
            env(**TRIAL)
            b = bridge(terr[n], active=[(qid, row['seq'], dict(counters))], completed=q['requirements']['previous'], level=q['level'])
            n_ops, n_play = len(ops(b)), len(plays(b))
            talk(b, obj(npc(terr[n], n)['instanceId']), qid)
            if len(plays(b)) == n_play:
                bad.append((order, i, n, 'no scene', finishes(b))); break
            drain(b, qid, n_ops, deliver)
            new = ops(b)[n_ops:]
            want = 'hand-over' if deliver else 'talk'
            if [m['op'] for m in new] != [want] or new[0].get('npc') != n:
                bad.append((order, i, n, 'op', [(m['op'], m.get('npc')) for m in new])); break
            t = next(x for x in row['targets'] if x['id'] == n)
            counters[t['var']] = min(int(t['threshold']), counters.get(t['var'], 0) + 1)
            for td in row.get('todo', []):
                if td['max'] > 0 and td['var'] not in {x['var'] for x in row['targets']}:
                    counters[td['var']] = i + 1
            last = i == len(order) - 1
            answer(b, entry=entry(qid, nxt) if last else entry(qid, row['seq'], counters=dict(counters)))
            close(b, qid)
            if len(starts(b)) != len(finishes(b)):
                bad.append((order, i, n, 'start/finish', len(starts(b)), len(finishes(b)))); break
            if last:
                if b.evmirror.active.get(qid, {}).get('seq') != nxt:
                    bad.append((order, 'end', b.evmirror.active.get(qid)))
                continue
            n_ops, n_play, n_fin = len(ops(b)), len(plays(b)), len(finishes(b))
            talk(b, obj(npc(terr[n], n)['instanceId']), qid)          # the same NPC again
            if row['kind'] == 'shared' or sum(1 for x in row['targets'] if x['var'] == t['var']) > 1:
                drain(b, qid, n_ops, deliver)
                if len(ops(b)) > n_ops:
                    answer(b, accepted=False, reason='already-credited')
                close(b, qid)
            elif t.get('repeatScene') is not None:
                if plays(b)[n_play:] != [t['repeatScene']] or len(ops(b)) != n_ops:
                    bad.append((order, i, n, 'repeat scene', plays(b)[n_play:])); break
                ret(b, qid, t['repeatScene'], [0, 0])
            elif plays(b)[n_play:] or len(ops(b)) != n_ops:
                bad.append((order, i, n, 'credited NPC played / sent', plays(b)[n_play:], ops(b)[n_ops:])); break
            if len(finishes(b)) != n_fin + 1 or len(starts(b)) != len(finishes(b)) or b.evflow.open.get(qid) is not None:
                bad.append((order, i, n, 're-talk end', finishes(b)[n_fin:], len(starts(b)))); break
    check('sweep %d %s seq %d (%s %s, %d NPC, %d orders, Play-Trial switches): placements, one %s per NPC, re-talk %s, one EventFinish per '
          'EventStart, seq %d after the last' % (qid, q['name'], row['seq'], row['kind'], st['type'], len(tg), len(orders), 'hand-over' if deliver else 'talk',
                                                 'refused by the rules' if row['kind'] == 'shared' else 'repeat scene or silent', nxt), not bad, bad[:2])

# ============================================================================================== merge guard
mg = subprocess.run([sys.executable, '-B', os.path.join(ROOT, 'work', 'e28', 'tools', 'merge_e27b_66284.py'), '--check'], capture_output=True, text=True,
                    encoding='utf-8', env=dict(os.environ, PYTHONIOENCODING='utf-8'))
check('the 66284 merge (msq-b hooks 2-4) is still in playable.json / scenes / index / blocked list (merge_e27b_66284.py --check)', mg.returncode == 0,
      mg.stdout + mg.stderr)

env()
print('%d/%d passed' % (sum(R), len(R)))
sys.exit(0 if all(R) else 1)
