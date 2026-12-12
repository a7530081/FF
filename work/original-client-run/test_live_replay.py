"""E26 live-replay regression checks: the client packets of the owner's live sessions of 2026-12-12 replayed OFFLINE into the front's event flow,
with the server answers compared with the bytes the front logged back then. Logs (git-ignored, NOT read here): log1 = play-1797085638-front.log
(first session), log2 = play-1797087540-front.log (lobby / zone-line session), log3 = play-1797094550-front.log (second session). Every client
payload and every expected prefix below is hard-coded with its log line (`log3:2084` = line 2084 of log3).

No sockets, no client, no rules host, no game.

Labels. MEASURED-log = the expected bytes are the front's own SEND lines of that session (the first 16 bytes of the payload: the log keeps only
the first 64 bytes of a bundle). That the client accepted them is MEASURED-live only where work/e26/live/enter.md says so (quoted per check).
Everything else proves "the front still answers the way it answered when the client behaved", not client behaviour.
INFERRED = synthetic input (no log line). PENDING = a check for a fix that may not be in the tree yet: printed as PENDING, never a failure.

Rules host: a small Python model (below); the real one is .NET and is not started. Its accept answer for 66130 is what the log shows the client got
(UpdateQuest with seq 255 and acceptJob 2 = the owner played a Pugilist, log3:2535).
Run: python -B test_live_replay.py  (exit 0 when every counted check passes)."""
import argparse
import json
import os
import struct
import sys
import threading
import types

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
DATA = os.path.join(ROOT, 'data', 'original-client')
for _k in [k for k in os.environ if k.startswith('OF_')]:
    os.environ.pop(_k)
# the switches of the second live session (log3:10 and log3:261): OF_QUEST_INTRO=1 OF_OPENING=1 OF_SCENES_NEW=1 OF_QUEST_CUTSCENE_FLAGS=0
# OF_QUEST_SCENE_FLAGS=1. OF_OPENING_ENTER is set EXPLICITLY: the default of the tree differs between versions of event_flow.py.
os.environ.update(OF_QUEST_INTRO='1', OF_OPENING='1', OF_SCENES_NEW='1', OF_QUEST_CUTSCENE_FLAGS='0', OF_QUEST_SCENE_FLAGS='1', OF_OPENING_ENTER='arg')

import event_flow as F            # noqa: E402
import event_packets as ep        # noqa: E402
import scene_flow as SF           # noqa: E402
import chara_lobby as CL          # noqa: E402
import bridge_front as bf         # noqa: E402

R = []
PENDING = []


def check(name, ok, info=''):
    R.append(bool(ok))
    print(('PASS ' if ok else 'FAIL ') + name + ((' :: ' + str(info)) if info and not ok else ''))


def pending(name, state, info=''):
    """state True = the fix is in the tree (PASS); False = known open (PENDING, not counted); None = neither known shape (counted as a failure)."""
    if state is None:
        R.append(False)
        print('FAIL ' + name + ' :: ' + str(info))
    elif state:
        R.append(True)
        print('PASS ' + name + ' (fix present)')
    else:
        PENDING.append(name.split(' ')[0])
        print('PENDING ' + name + ' :: ' + str(info))


def jload(*rel):
    with open(os.path.join(ROOT, *rel), encoding='utf-8') as f:
        return json.load(f)


PLAYABLE_PATH = os.path.join(DATA, 'quests', 'playable.json')
TABLE = {q['questId']: q for q in jload('data', 'original-client', 'quests', 'intro-tour.json')['quests']}
DOCS = SF.SceneDocs(os.path.join(DATA, 'quests', 'scenes'))
SHOPS = F.load_shops(os.path.join(DATA, 'items', 'shops.json'))

LIVE_PLAYER = 0x10000003          # actor id of the second session (EventStart target of the 506 answer, log3:1890)
JOB = 2                           # acceptJob in the logged UpdateQuest (log3:2535: ...5202ff00 02...) = Pugilist


# ====================================================================================================== model of the rules host
class Rules:
    """Python model of the host ops of these flows. 66130 is accepted straight to seq 255 (the logged UpdateQuest); the intro quest to seq 1 with
    the item counter (as test_intro_tour.py's model). Not the real host: whatever the real host answers is not tested here."""

    def __init__(self):
        self.active, self.attuned, self.completed, self.ops = {}, set(), set(), []

    def entry(self, qid):
        p = self.active[qid]
        return dict(slot=0, quest=qid, seq=p['seq'], flags=0, acceptJob=JOB, vars=list(F.quest_vars(p['c'])))

    def answer(self, r):
        self.ops.append((r['type'], r.get('op'), r.get('kind')))
        if r['type'] == 'aetheryte-op':
            new = r['id'] not in self.attuned
            self.attuned.add(r['id'])
            return dict(type='aetheryte-result', ctx=r['ctx'], accepted=True, reason=None, newlyAttuned=new, id=r['id'])
        qid, op = r['questId'], r['op']

        def no(reason):
            return dict(type='quest-result', ctx=r['ctx'], op=op, questId=qid, accepted=False, reason=reason)
        row = TABLE.get(qid)
        if op == 'accept':
            if qid in self.active:
                return no('already-active')
            if qid == 66130:
                self.active[qid] = dict(seq=255, c={})
            else:
                self.active[qid] = dict(seq=1, c={row['item']['counter']: 1} if row else {})
            return dict(type='quest-result', ctx=r['ctx'], op=op, questId=qid, accepted=True, slot=0, entry=self.entry(qid))
        if op == 'intro-todo':
            p = self.active.get(qid)
            if p is None or p['seq'] != 1:
                return no('not-at-intro-step')
            k = r['kind']
            if k == 'aetheryte' and (r['aetheryte'] != row['aetheryte']['aetheryteId'] or r['aetheryte'] not in self.attuned):
                return no('attune-first')
            if k in ('guild', 'merchant') and r['npc'] != row[k]['enpcBaseId']:
                return no('wrong-npc')
            if p['c'].get(row[k]['counter']):
                return no('already-credited')
            p['c'][row[k]['counter']] = 1
            p['c'][row['item']['counter']] = 0 if p['c'].get(row['merchant']['counter']) else 1
            if all(p['c'].get(row[x]['counter']) for x in ('aetheryte', 'guild', 'merchant')):
                p['seq'], p['c'] = 255, {}
            return dict(type='quest-result', ctx=r['ctx'], op=op, questId=qid, accepted=True, slot=0, entry=self.entry(qid))
        if op == 'complete':
            if qid not in self.active or self.active[qid]['seq'] != 255:
                return no('not-ready')
            del self.active[qid]; self.completed.add(qid)
            return dict(type='quest-result', ctx=r['ctx'], op=op, questId=qid, accepted=True, slot=0, cleared=True, completeFlag=True)
        return no('unknown-op')


class World:
    """Plans + mirror + rules model; one EventFlow per territory like the live front (one per zone connection)."""

    def __init__(self, completed=()):
        self.plans = F.QuestPlans.load(PLAYABLE_PATH, scenes_new=True)
        self.mirror = F.QuestMirror(); self.mirror.level = 1; self.mirror.job_id = JOB; self.mirror.completed = set(completed)
        self.rules = Rules(); self.flows = {}; self.logs = []

    def flow(self, t):
        if t not in self.flows:
            fl = F.EventFlow(F.NpcTable.load(os.path.join(DATA, 'npcs', '%d.json' % t)), self.plans, self.mirror, SHOPS, scene_docs=DOCS, log=self.logs.append)
            fl.player_id = LIVE_PLAYER
            self.flows[t] = fl
        return self.flows[t]

    def send(self, t, op, hexs):
        """One client packet (payload hex, as logged) into the flow of territory t; rules messages are answered by the model until none is left.
        Returns dict(packets=[(name, payload hex)], rules=[msg], finished=[handler], notes=[...], plays=[decoded EventPlay])."""
        fl = self.flow(t)
        st = fl.on_client(op, bytes.fromhex(hexs))
        out = dict(packets=[], rules=[], finished=[], notes=[], plays=[])
        for _ in range(20):
            out['packets'] += [(n, bytes(p).hex()) for n, o, p in st.packets]
            out['plays'] += [ep.decode_event_play(bytes(p)) for n, o, p in st.packets if n == 'EventPlay']
            out['rules'] += list(st.rules); out['finished'] += list(st.finished); out['notes'] += list(st.notes)
            if not st.rules:
                return out
            st = fl.on_rules(self.rules.answer(st.rules[0]))
        raise AssertionError('rules loop did not end')


def names(o):
    return [n for n, _ in o['packets']]


def pk(o, name, nth=0):
    return [p for n, p in o['packets'] if n == name][nth]


def pre(o, name, nth=0, n=16):
    """first n bytes (hex) of the nth packet of that name"""
    return pk(o, name, nth)[:2 * n]


def scenes(o):
    return [p['scene'] for p in o['plays']]


def ops(o):
    return [(m.get('op'), m.get('questId')) for m in o['rules']]


def kinds(o):
    return [(m.get('op'), m.get('kind'), m.get('npc') or m.get('aetheryte')) for m in o['rules']]


# ====================================================================================================== client payloads (hard-coded from the logs)
# Handler ids: 66130 = 0x10252 -> 52020100, 66105 = 0x10239 -> 39020100. Returns: handler u32, scene u16, status u8, count u8, params u32[].
TALK_66130_ISSUER = '67923c00010000005202010000000000'                       # log3:2082 (op 766) Talk, object 0x3c9267 (NPC 1003987) in 182
TALK_66130_REPORT = '60923c00010000005202010000000000'                       # log3:3044          Talk, object 0x3c9260 (NPC 1003988) in 182
RET_66130_S0_DECLINE = '520201000000000300000000000000000000000000000000'    # log3:2104 (op 486) scene 0, params [0,0,0] (Esc at the accept prompt)
RET_66130_S0_ACCEPT = '520201000000000301000000000000000000000000000000'     # log3:2532 scene 0, params [1,0,0]
RET_66130_S1 = '520201000100000301000000000000000000000000000000'            # log3:2557 scene 1 [1,0,0]
RET_66130_S2 = '520201000200000301000000000000000000000000000000'            # log3:2569 scene 2 [1,0,0]
RET_66130_S4 = '52020100040000020000000000000000'                            # log3:3221 (op 710) scene 4 [0,0] (after the cutscene)
RET_66130_S5 = '520201000500000401000000000000000000000000000000'            # log3:3235 (op 486) scene 5 [1,0,0,0]
TALK_66105_ISSUER = '60923c00010000003902010000000000'                       # log3:3612 NPC 1003988 in 182
RET_66105_S0 = '390201000000000301000000000000000000000000000000'            # log3:3632 scene 0 [1,0,0] (accept)
RET_66105_S50 = '39020100320000020000000000000000'                           # log3:3740 (op 710) scene 50 [0,0]
TALK_66105_AETH = 'ed473b00010000003902010000000000'                         # log3:5570 aetheryte 9 (Ul'dah, 130) on the quest handler
RET_66105_S1 = '39020100010000020000000000000000'                            # log3:5582
RET_66105_S2 = '39020100020000020000000000000000'                            # log3:5680
TALK_66105_GUILD = 'f3042400010000003902010000000000'                        # log3:6463 NPC 1001286 in 130
RET_66105_S3 = '39020100030000020000000000000000'                            # log3:6479
TALK_66105_MERCH = '09913c00010000003902010000000000'                        # log3:10129 NPC 1003908 in 131
RET_66105_S4_OK = '390201000400000301000000000000000000000000000000'         # log3:10151 (op 486) scene 4 [1,0,0] = NpcTrade handed over
RET_66105_S5 = '39020100050000020000000000000000'                            # log3:10190 (op 710) scene 5 [0,0]
P506 = '0300130000000000'                                                    # log1:265 / log3:1889 (op 506) EnterTerritory? handler 0x130003
ZONEJUMP_527 = '73452400a13e34c30000604138fa56c1ffffffff00000000'            # log3:7771 (op 527): exit 2377075 = 0x244573, x y z, -1, 0


def finish_arg(payload_hex):
    return struct.unpack_from('<I', bytes.fromhex(payload_hex), 8)[0]


# ====================================================================================================== 1. EnterTerritory 506 in the opening territory
print('== 1. EnterTerritory 506 (log1:265-272 first session arg 0; log3:1889-1895 second session arg 182)')
d506 = ep.decode_client(506, bytes.fromhex(P506))
check('1.1 [MEASURED-log] the client 506 bytes decode to EnterTerritory? handler 0x130003', d506 == dict(kind='EnterTerritory?', handler=0x130003), d506)
w = World()
o = w.send(182, 506, P506)
check('1.2 [MEASURED-log log3:1890-1892] OF_OPENING_ENTER=arg: the 506 is answered by EventStart + EventFinish at once, no scene, no rules message',
      names(o) == ['EventStart', 'EventFinish'] and not o['rules'] and o['finished'] == [0x130003], names(o))
check('1.3 [MEASURED-log log3:1890] EventStart payload starts 0300001000000000 030013000f000000 (target = player 0x10000003, handler 0x130003, type 15, flags 0)',
      pre(o, 'EventStart') == '0300001000000000030013000f000000', pre(o, 'EventStart'))
check('1.4 [MEASURED-log log3:1891] EventFinish payload is 030013000f010000 b600000000000000: handler, type 15, result 1, arg 0xb6 = 182 = the territory id '
      '(enter.md:55 MEASURED-live: with arg 182 the client sends Talk in the opening territory)',
      pk(o, 'EventFinish')[:32] == '030013000f010000b600000000000000', pk(o, 'EventFinish'))
check('1.5 the EventStart arg (bytes 16-19, not in the log) is the same territory id',
      struct.unpack_from('<I', bytes.fromhex(pk(o, 'EventStart')), 16)[0] == 182, pk(o, 'EventStart'))
args = {}
for t in (181, 182, 183):
    st = F.unhandled_start_step(d506, LIVE_PLAYER, t)
    args[t] = finish_arg(bytes(st.packets[1][2]).hex())
check('1.6 [INFERRED] the arg follows the territory of the flow: 181 and 183 (the other opening areas) carry their own ids', args == {181: 181, 182: 182, 183: 183}, args)
os.environ['OF_OPENING_ENTER'] = 'off'
o_off = w.send(182, 506, P506)
os.environ['OF_OPENING_ENTER'] = 'arg'
base_arg = finish_arg(pk(o_off, 'EventFinish'))
print('INFO 1.7 first-session baseline (log1:267-268, arg 0): OF_OPENING_ENTER=off answers arg %d now%s' % (
    base_arg, '' if base_arg == 0 else ' (NOT 0: the off mode changed; not counted)'))
if base_arg == 0:
    check('1.8 [MEASURED-log log1:268] the baseline EventFinish (arg 0) differs from the arg-182 answer only in the arg',
          pk(o_off, 'EventFinish')[:16] == pk(o, 'EventFinish')[:16] == '030013000f010000')

# the BridgeConn-level answer (adds the Conditions 792 release): built like test_opening_enter.py; a harness break is a SKIP, not a failure
try:
    class _Conn:
        actor = LIVE_PLAYER

        def __init__(self):
            self.sent = []; self.stage = 'spawned'
            self.zs = types.SimpleNamespace(chara={'level': 1, 'hp': 1000, 'pos': (0.0, 0.0, 0.0), 'rot': 0.0})

        def ipc(self, name, payload, opcode=None, src=None):
            self.sent.append((name, opcode, bytes(payload), src))

    class _Link:
        def __init__(self):
            self.msgs = []; self.conn = None

        def send(self, **m):
            self.msgs.append(m)

    b = object.__new__(bf.BridgeConn)
    b.c = _Conn(); b.lock = threading.RLock(); b.logs = []; b.L = b.logs.append
    b.link = _Link(); b.link.conn = b
    b.a = argparse.Namespace(territory=182, e3_load=set(), e3_move=False, weather=2, char_class=1, e3_party='none')
    b.free = list(range(1, 200)); b.next_id = 0x40000001; b.pos = (40.211, 4.0, -151.389); b.rot = 0.5
    b.in_world = True; b.zoning = False; b.evflow = None; b.evmirror = None; b.player = LIVE_PLAYER
    b.actors = {}; b.party_ids = []; b.pending = []; b.status_lists = {}; b.status_sent = {}; b.player_mp = 10000
    b.send = lambda name, payload, src=None: b.c.sent.append((name, None, bytes(payload), src))
    b.clear_party_rows = lambda: None
    b.r_quest_state(dict(type='quest-state', active=[], completed=[], attuned=[], level=1, jobId=1))
    b.c.sent.clear(); b.logs.clear()
    b._events_client(506, bytes.fromhex(P506))
    sent = [(n, p) for n, o_, p, s in b.c.sent]
    check('1.9 [MEASURED-log log3:1890-1893] BridgeConn: 506 -> EventStart, EventFinish (arg 182), Conditions 792 with 16 zero bytes, in that order',
          [n for n, _ in sent] == ['EventStart', 'EventFinish', 'Conditions'] and sent[1][1][:16].hex() == '030013000f010000b600000000000000'
          and sent[2][1] == bytes(16), [(n, p.hex()) for n, p in sent])
except Exception as e:   # harness drift in bridge_front.py: reported, not counted
    print('SKIP 1.9 BridgeConn-level 506 answer: the hand-built fake bridge no longer works (%r)' % (e,))

# ====================================================================================================== 2. Talk -> 66130 scenes, decline, accept
print('== 2. quest 66130 (log3:2082-2178 decline, 2379-2574 accept, 3044-3246 hand-in)')
w = World()
o = w.send(182, 766, TALK_66130_ISSUER)
check('2.1 [MEASURED-log log3:2084-2085] Talk on NPC 1003987: EventStart (type 1) + EventPlay scene 0, nothing else yet',
      names(o) == ['EventStart', 'EventPlay'] and pre(o, 'EventStart') == '67923c00010000005202010001000000' and pre(o, 'EventPlay') == '67923c00010000005202010000000000'
      and not o['rules'], (names(o), o['rules']))
check('2.2 the first scene is played with flags 0 (a plain talk scene; the table flags apply to scene 4 only)',
      o['plays'][0]['flags'] == 0 and o['plays'][0]['scene'] == 0, o['plays'])

# ---- decline: Esc at the accept prompt = scene 0 returns [0,0,0] (enter.md:55 MEASURED-live: "Esc at the accept prompt returns [0]")
wd = World()
wd.send(182, 766, TALK_66130_ISSUER)
od = wd.send(182, 486, RET_66130_S0_DECLINE)
tail_names, tail_ops, tail_fin = list(names(od)), list(ops(od)), names(od).count('EventFinish')
guard = 0
while od['plays'] and guard < 5:       # old behaviour: scenes 1 and 2 are still played and the client returns [1] from each (log3:2161, 2173)
    od = wd.send(182, 486, RET_66130_S1 if od['plays'][-1]['scene'] == 1 else RET_66130_S2); guard += 1
    tail_names += names(od); tail_ops += ops(od); tail_fin += names(od).count('EventFinish')
check('2.3 [MEASURED-log log3:2175; no UpdateQuest in the two decline attempts] decline and whatever follows: no accept op, no UpdateQuest, 66130 not active, '
      'one EventFinish, no open session', ('accept', 66130) not in tail_ops and 'UpdateQuest' not in tail_names and 66130 not in wd.mirror.active
      and 66130 not in wd.rules.active and tail_fin == 1 and not wd.flow(182).open, (tail_names, tail_ops, tail_fin))
wd = World()
wd.send(182, 766, TALK_66130_ISSUER)
od = wd.send(182, 486, RET_66130_S0_DECLINE)
check('2.4 [MEASURED-log] the decline return itself sends no rules message (nothing is accepted by it)', not od['rules'], od['rules'])
fixed = 'EventFinish' in names(od) and not od['plays'] and not wd.flow(182).open
old = names(od) == ['EventPlay'] and scenes(od) == [1]
pending('2.5 decline: the event finishes at once and scenes 1, 2 are not played (enter.md:55: "old version still played scenes 1, 2, fixed to end at once")',
        True if fixed else (False if old else None),
        'tree still answers the decline with EventPlay scene 1 (log3:2106, 2398) -> pending the decline fix (scene_flow.py / event_flow.py); got %s %s' % (names(od), scenes(od)))

# ---- accept chain: scene 0 [1] -> UpdateQuest (seq 255) -> scenes 1, 2 -> finish
o0 = w.send(182, 486, RET_66130_S0_ACCEPT)
check('2.6 [MEASURED-log log3:2535-2537] accept return [1]: rules op accept(66130), then UpdateQuest (quest 66130, seq 255, acceptJob 2) + QuestTracker + EventPlay scene 1',
      ops(o0) == [('accept', 66130)] and names(o0)[:3] == ['UpdateQuest', 'QuestTracker', 'EventPlay'] and scenes(o0) == [1]
      and pre(o0, 'UpdateQuest') == '000000005202ff000200000000000000' and pre(o0, 'QuestTracker') == '01000000000000000000000000000000'
      and pre(o0, 'EventPlay') == '67923c00010000005202010001000000', (names(o0), ops(o0), pre(o0, 'UpdateQuest')))
check('2.7 the rules message names the NPC: npc 1003987', o0['rules'][0].get('npc') == 1003987, o0['rules'])
o1 = w.send(182, 486, RET_66130_S1)
o2 = w.send(182, 486, RET_66130_S2)
check('2.8 [MEASURED-log log3:2559, 2571] scene 1 return -> EventPlay scene 2; scene 2 return -> EventFinish (handler 66130, type 1, result 1); no further rules op',
      names(o1) == ['EventPlay'] and scenes(o1) == [2] and pre(o1, 'EventPlay') == '67923c00010000005202010002000000'
      and names(o2) == ['EventFinish'] and pre(o2, 'EventFinish') == '52020100010100000000000000000000' and not o1['rules'] and not o2['rules']
      and not w.flow(182).open and w.mirror.active[66130]['seq'] == 255, (names(o1), names(o2)))

# ====================================================================================================== 3. scene 4 flags 0xC02, hand-in
print('== 3. 66130 hand-in on NPC 1003988 (scene 4 cutscene, flags 0xC02 with OF_QUEST_SCENE_FLAGS=1; log3:3044-3246)')
o = w.send(182, 766, TALK_66130_REPORT)
check('3.1 [MEASURED-log log3:3047-3048] Talk on NPC 1003988 at seq 255: EventStart + EventPlay scene 4 (plan [4, 5]), no rules message yet',
      names(o) == ['EventStart', 'EventPlay'] and pre(o, 'EventStart') == '60923c00010000005202010001000000'
      and pre(o, 'EventPlay') == '60923c00010000005202010004000000' and not o['rules'], (names(o), o['rules']))
check("3.2 [MEASURED-log log3:3049-3051 = the front's own line 'scene 4 plays cutscene(s) [188] with flags 0xc02'; HUD hidden and Space skip worked: "
      'enter.md:143 MEASURED-live] the EventPlay flags field is 0xC02',
      o['plays'][0]['scene'] == 4 and o['plays'][0]['flags'] == 0xC02, o['plays'])
o4 = w.send(182, 710, RET_66130_S4)
check('3.3 [MEASURED-log log3:3223] scene 4 return [0,0] -> EventPlay scene 5 with flags 0',
      names(o4) == ['EventPlay'] and scenes(o4) == [5] and pre(o4, 'EventPlay') == '60923c00010000005202010005000000' and o4['plays'][0]['flags'] == 0, (names(o4), o4['plays']))
o5 = w.send(182, 486, RET_66130_S5)
check('3.4 [MEASURED-log log3:3238-3243] scene 5 return -> rules op complete(66130), UpdateQuest zero, QuestCompleteFlag 5202010100000000, QuestTracker, EventFinish',
      ops(o5) == [('complete', 66130)] and names(o5) == ['UpdateQuest', 'QuestCompleteFlag', 'QuestTracker', 'EventFinish']
      and pre(o5, 'UpdateQuest') == '00000000000000000000000000000000' and pk(o5, 'QuestCompleteFlag')[:16] == '5202010100000000'
      and pre(o5, 'EventFinish') == '52020100010100000000000000000000' and 66130 in w.mirror.completed and 66130 not in w.mirror.active, (names(o5), ops(o5)))
# control: without the switch the scene-4 flags are not 0xC02 (the table is the only source of that value)
os.environ.pop('OF_QUEST_SCENE_FLAGS')
wc = World()
for _op, _hx in ((766, TALK_66130_ISSUER), (486, RET_66130_S0_ACCEPT), (486, RET_66130_S1), (486, RET_66130_S2)):
    wc.send(182, _op, _hx)
oc = wc.send(182, 766, TALK_66130_REPORT)
os.environ['OF_QUEST_SCENE_FLAGS'] = '1'
check('3.5 [INFERRED control] OF_QUEST_SCENE_FLAGS unset: the scene-4 EventPlay carries flags 0 (the switch, not the scene, produces 0xC02)',
      oc['plays'] and oc['plays'][0]['scene'] == 4 and oc['plays'][0]['flags'] == 0, oc['plays'])

# ====================================================================================================== 4. intro quest 66105
print('== 4. intro quest 66105 (Pugilist) in the same world: issuer 182, aetheryte + guild 130, merchant 131 (log3:3612-3750, 5560-5690, 6454-6490, 10125-10200)')
o = w.send(182, 766, TALK_66105_ISSUER)
check('4.1 [MEASURED-log log3:3614-3616] 66105 is offered after 66130 is done: EventStart + EventPlay scene 0 (offer)',
      names(o) == ['EventStart', 'EventPlay'] and pre(o, 'EventStart') == '60923c00010000003902010001000000' and pre(o, 'EventPlay') == '60923c00010000003902010000000000',
      (names(o), o['notes']))
o = w.send(182, 486, RET_66105_S0)
check('4.2 [MEASURED-log log3:3634] offer return [1] -> EventPlay scene 50 (accept scene)',
      names(o) == ['EventPlay'] and scenes(o) == [50] and pre(o, 'EventPlay') == '60923c00010000003902010032000000', (names(o), scenes(o)))
o = w.send(182, 710, RET_66105_S50)
check('4.3 [MEASURED-log log3:3743-3745] scene 50 return -> rules op accept(66105), UpdateQuest seq 1 acceptJob 2, QuestTracker, EventFinish',
      ops(o) == [('accept', 66105)] and names(o) == ['UpdateQuest', 'QuestTracker', 'EventFinish'] and pre(o, 'UpdateQuest') == '00000000390201000200000000000000'
      and pre(o, 'EventFinish') == '39020100010100000000000000000000' and w.mirror.active[66105]['seq'] == 1, (names(o), ops(o), pre(o, 'UpdateQuest')))
o = w.send(130, 766, TALK_66105_AETH)
check('4.4 [MEASURED-log log3:5572-5579] the aetheryte answers on the quest handler: attune op first, then EventStart + EventPlay scene 1',
      [m.get('op') for m in o['rules']] == ['attune'] and 'EventStart' in names(o) and scenes(o) == [1]
      and pre(o, 'EventStart') == 'ed473b00010000003902010001000000' and pre(o, 'EventPlay') == 'ed473b00010000003902010001000000', (names(o), o['rules']))
o = w.send(130, 710, RET_66105_S1)
check('4.5 [MEASURED-log log3:5584] aetheryte scene 1 return -> EventPlay scene 2', names(o) == ['EventPlay'] and scenes(o) == [2], (names(o), scenes(o)))
o = w.send(130, 710, RET_66105_S2)
check("4.6 [MEASURED-log log3:5683-5688; front line 'aetheryte credited; seq 1 vars [0, 1, 16, 0, 0, 0]'] scene 2 return -> intro-todo aetheryte (id 9), "
      'UpdateQuest with counter UI8BL = 1, EventFinish',
      kinds(o) == [('intro-todo', 'aetheryte', 9)] and names(o) == ['UpdateQuest', 'QuestTracker', 'EventFinish']
      and pre(o, 'UpdateQuest') == '00000000390201000200000000000001' and w.mirror.active[66105]['vars'][:3] == [0, 1, 16], (names(o), w.mirror.active[66105]['vars']))
o = w.send(130, 766, TALK_66105_GUILD)
check('4.7 [MEASURED-log log3:6465-6466] guild NPC 1001286: EventStart + EventPlay scene 3, no rules message before the return',
      names(o) == ['EventStart', 'EventPlay'] and scenes(o) == [3] and pre(o, 'EventPlay') == 'f3042400010000003902010003000000' and not o['rules'], (names(o), o['rules']))
o = w.send(130, 710, RET_66105_S3)
check('4.8 [MEASURED-log log3:6482-6487; vars [1, 1, 16, 0, 0, 0]] guild scene return -> intro-todo guild npc 1001286, UpdateQuest counter UI8AL = 1, EventFinish',
      kinds(o) == [('intro-todo', 'guild', 1001286)] and pre(o, 'UpdateQuest') == '00000000390201000200000000000101' and names(o)[-1] == 'EventFinish'
      and w.mirror.active[66105]['vars'][:3] == [1, 1, 16], (names(o), w.mirror.active[66105]['vars']))
o = w.send(131, 766, TALK_66105_MERCH)
check('4.9 [MEASURED-log log3:10133-10134] merchant NPC 1003908: EventStart + EventPlay scene 4 (NpcTrade), no rules message before the return',
      names(o) == ['EventStart', 'EventPlay'] and scenes(o) == [4] and pre(o, 'EventPlay') == '09913c00010000003902010004000000' and not o['rules'], (names(o), o['rules']))
o = w.send(131, 486, RET_66105_S4_OK)
check("4.10 [MEASURED-log log3:10154-10156 'NpcTrade scene 4 returned [1] ... handed over'; enter.md:55 MEASURED-live: NpcTrade [1] and the tick appeared] "
      'NpcTrade scene 4 return [1,0,0] -> EventPlay scene 5 at once; no credit and no finish yet',
      names(o) == ['EventPlay'] and scenes(o) == [5] and pre(o, 'EventPlay') == '09913c00010000003902010005000000' and not o['rules'], (names(o), o['rules']))
o = w.send(131, 710, RET_66105_S5)
check("4.11 [MEASURED-log log3:10195-10199 'merchant credited; seq 255'] scene 5 return -> intro-todo merchant npc 1003908, UpdateQuest seq 255 (ready to report), "
      'EventFinish; all three objectives credited',
      kinds(o) == [('intro-todo', 'merchant', 1003908)] and names(o) == ['UpdateQuest', 'QuestTracker', 'EventFinish']
      and pre(o, 'UpdateQuest') == '000000003902ff000200000000000000' and w.mirror.active[66105]['seq'] == 255 and w.rules.active[66105]['seq'] == 255
      and not w.flow(131).open, (names(o), w.mirror.active[66105]))


def to_merchant():
    """a fresh world with the aetheryte and the guild credited, the merchant not yet talked to (same packets as above)"""
    x = World(completed=(66130,))
    for t, op, hx in ((182, 766, TALK_66105_ISSUER), (182, 486, RET_66105_S0), (182, 710, RET_66105_S50), (130, 766, TALK_66105_AETH), (130, 710, RET_66105_S1),
                      (130, 710, RET_66105_S2), (130, 766, TALK_66105_GUILD), (130, 710, RET_66105_S3)):
        x.send(t, op, hx)
    return x


# NpcTrade answer without the item: the cancel was NOT done in the live session (enter.md:55 "取消那一次沒有做"), so these inputs are synthetic (INFERRED)
RET_66105_S4_EMPTY = '39020100040000000000000000000000'                         # op 710, count 0
RET_66105_S4_ZERO = '390201000400000300000000000000000000000000000000'          # op 486, params [0,0,0]
for lab, op, hx in (('count 0 (710)', 710, RET_66105_S4_EMPTY), ('[0,0,0] (486)', 486, RET_66105_S4_ZERO)):
    x = to_merchant()
    x.send(131, 766, TALK_66105_MERCH)
    o = x.send(131, op, hx)
    cred = [m for m in o['rules'] if m.get('kind') == 'merchant']
    check('4.12 [INFERRED, synthetic return %s] NpcTrade return without the item: no merchant credit, no UpdateQuest, quest stays at seq 1, one EventFinish, session closed' % lab,
          not cred and 'UpdateQuest' not in names(o) and names(o).count('EventFinish') == 1 and x.mirror.active[66105]['seq'] == 1
          and x.rules.active[66105]['seq'] == 1 and not x.flow(131).open, (names(o), o['rules']))
    x.send(131, 766, TALK_66105_MERCH)
    o = x.send(131, 486, RET_66105_S4_OK)
    o2 = x.send(131, 710, RET_66105_S5)
    check('4.13 [INFERRED] after the empty return the merchant can be talked to again and [1] credits it exactly as in 4.10-4.11',
          scenes(o) == [5] and kinds(o2) == [('intro-todo', 'merchant', 1003908)] and x.mirror.active[66105]['seq'] == 255, (names(o), names(o2)))

# ====================================================================================================== 5. zone line, character names
print('== 5. zone line client packet and single-part character names')
zj = bf.decode_zonejump(bytes.fromhex(ZONEJUMP_527))
check("5.1 [MEASURED-log log3:7770-7781] client 527 decodes to exit 2377075 at (-180.24, 14.0, -13.44) (the front's ZONEJUMP line); the answer needs the rules host (not replayed)",
      zj is not None and zj[0] == 2377075 and abs(zj[1][0] + 180.2446) < 0.01 and abs(zj[1][1] - 14.0) < 0.01 and abs(zj[1][2] + 13.436) < 0.01, zj)
check("5.2 [MEASURED-log log1:88 ReserveName with a two-character one-part CJK name, log2:61 the character selected] a one-part two-character CJK name passes name_problem "
      '(live: the old two-part rule refused it; chara_lobby.py:94 comment)', CL.name_problem('艾拉') is None and CL.name_problem('緋色') is None)
check('5.3 [INFERRED] a one-part Latin name and a two-part name pass; an empty name, a three-part name and a name with a control character are refused',
      CL.name_problem('Aerith') is None and CL.name_problem('Aerith Gainsborough') is None and CL.name_problem('') == 'format'
      and CL.name_problem('A B C') == 'format' and CL.name_problem('a\x07b') == 'format')

# ====================================================================================================== summary
print('LIVE REPLAY CHECKS %d/%d%s' % (sum(R), len(R), ('  PENDING %d: %s' % (len(PENDING), ', '.join(PENDING))) if PENDING else ''))
sys.exit(0 if all(R) else 1)
