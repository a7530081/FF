"""Self-test of the events-lane hooks in bridge_front.BridgeConn (no sockets, no rules host: a fake connection and a fake rules link).
Engineering check only. It needs the PATCHED bridge_front.py (work/lane-events/patches/*.patch); on the unpatched file it reports SKIP.

Run: C:/Users/a7530081/AppData/Local/Programs/Python/Python312/python.exe -I -B -X utf8 test_event_hooks.py <dir-with-patched-bridge_front.py>
"""
import argparse
import os
import struct
import sys
import threading
os.environ["OF_NPC_SPAWN"] = "1"   # E13: the batch is off by default (U1 duplicates); these checks exercise it

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = HERE
while ROOT and not os.path.exists(os.path.join(ROOT, 'docs', 'MASTER-SPEC-V3.1.md')):
    if os.path.dirname(ROOT) == ROOT:
        raise SystemExit('repo root not found')
    ROOT = os.path.dirname(ROOT)
LIVE = os.path.join(ROOT, 'work', 'original-client-run')
LANE_DATA = os.path.join(ROOT, 'work', 'lane-events', 'changed', 'data', 'original-client')
patched = sys.argv[1] if len(sys.argv) > 1 else HERE
for extra in (LIVE, HERE, patched):
    sys.path.insert(0, extra)          # the patched copy wins over the live file
import bridge_front as bf  # noqa: E402
import event_flow as evf  # noqa: E402
import event_packets as ep  # noqa: E402

if not hasattr(bf.BridgeConn, 'r_quest_state'):
    print('SKIP bridge_front.py is not patched')
    sys.exit(0)
import shutil, tempfile
os.makedirs(os.path.join(ROOT, 'work', 'lane-events', 'build', 'tmp'), exist_ok=True)
tmp = tempfile.mkdtemp(prefix='hooks-data-', dir=os.path.join(ROOT, 'work', 'lane-events', 'build', 'tmp'))       # the lane's data files and the repo's shops.json, copied under the lane
for sub in ('npcs', 'quests'):
    shutil.copytree(os.path.join(LANE_DATA, sub), os.path.join(tmp, sub))
os.makedirs(os.path.join(tmp, 'items'))
shutil.copy(os.path.join(ROOT, 'data', 'original-client', 'items', 'shops.json'), os.path.join(tmp, 'items', 'shops.json'))
bf.DATA = tmp
import atexit
atexit.register(shutil.rmtree, tmp, True)      # removed on every exit path, including a crash

results = []


def check(name, cond, detail=''):
    results.append((name, bool(cond), detail))


class FakeConn:
    actor = 0x10000005

    def __init__(self):
        self.sent = []

    def ipc(self, name, payload, opcode=None, src=None):
        self.sent.append((name, opcode, payload, src))


class FakeLink:
    def __init__(self):
        self.msgs = []

    def send(self, **m):
        self.msgs.append(m)


def bridge(territory=130):
    b = object.__new__(bf.BridgeConn)
    b.c = FakeConn(); b.lock = threading.RLock(); b.logs = []; b.L = b.logs.append
    b.link = FakeLink(); b.a = argparse.Namespace(territory=territory)
    b.free = list(range(1, 200)); b.next_id = 0x40000001; b.pos = (-30.0, 0.0, -120.0)
    b.in_world = True; b.zoning = False; b.evflow = None; b.evmirror = None
    return b


def names(b):
    return [x[0] for x in b.c.sent]


def talk(b, target, handler):
    return b._events_client(766, struct.pack('<QII', target, handler, 0))


def scene_return(b, handler, scene, params, op=710):
    b._events_client(op, struct.pack('<IHBB', handler, scene, 0, len(params)) + b''.join(struct.pack('<I', p) for p in params) + bytes(16 - 8 - 4 * len(params)))


os.environ['OF_NPC_BUDGET'] = '150'
b = bridge()
b._events_start()
check('quest-sync is asked after spawn', b.link.msgs == [{'type': 'quest-sync'}], b.link.msgs)
state = dict(type='quest-state', active=[], completed=[], attuned=[], level=1, jobId=7)
b.r_quest_state(state)
check('flow built for territory 130', b.evflow is not None)
check('login packets 398 / 503 / 820 sent', {'QuestActiveList', 'QuestCompleteList', 'QuestTracker'} <= set(names(b)), names(b)[:6])
spawns = [x for x in b.c.sent if x[0] == 'NpcSpawn']
check('NPCs spawned within the budget, each with its own source actor id', 0 < len(spawns) <= 150 and all(s[3] and s[3] >= 0x40000001 for s in spawns), len(spawns))
check('spawn indices unique and removed from the free pool', len(b.free) == 199 - len(spawns), (len(b.free), len(spawns)))

# find the Quest 65881 issuer among the spawned entities
q = evf.QuestPlans.load(os.path.join(bf.DATA, 'quests', 'playable.json')).get(65881)
issuer = q['issuer']['enpcBaseId']
aid = next((a for a, (k, n) in b.evflow.table.spawned.items() if n['enpcBaseId'] == issuer), None)
check('the quest issuer is among the spawned NPCs', aid is not None)
b.c.sent.clear()
handler = 65881
talk(b, aid, handler)
check('Talk 766 -> EventStart then a scene', names(b)[:1] == ['EventStart'] and 'EventPlay' in names(b), names(b))
check('no rules message before the offer is answered', not [m for m in b.link.msgs if m['type'] == 'quest-op'])
b.c.sent.clear()
scene_return(b, handler, 0, [1])
ops = [m for m in b.link.msgs if m['type'] == 'quest-op']
check('accepting the offer asks the rules host (quest-op accept with ctx)', len(ops) == 1 and ops[0]['op'] == 'accept' and ops[0]['questId'] == 65881 and 'ctx' in ops[0], ops)
entry = dict(slot=0, quest=65881, seq=1, flags=0, acceptJob=7, vars=[0] * 6, counters={})
b.c.sent.clear()
b.r_quest_result(dict(type='quest-result', ctx=ops[0]['ctx'], op='accept', questId=65881, accepted=True, entry=entry, cleared=False, completeFlag=False, slot=0))
nm = names(b)
check('the accept answer sends UpdateQuest then plays the accepted scene', 'UpdateQuest' in nm and nm[-1] == 'EventPlay' and 'EventFinish' not in nm, nm)
plan = evf.QuestPlans.load(os.path.join(bf.DATA, 'quests', 'playable.json'))
acc_scene = next(x['scene'] for x in plan.step(65881, 0)['scenes'] if x['accepted'])
b.c.sent.clear()
scene_return(b, handler, acc_scene, [])
# E15: the EventFinish is followed by the 792 Conditions release (cond 32 cleared; bridge_front._conditions_release)
check('the scene return closes the event with exactly one EventFinish (then the E15 792 release)', names(b) == ['EventFinish', 'Conditions'], names(b))
check('mirror shows the quest as active', 65881 in b.evmirror.active)

# an event packet from a client that is zoning is ignored; reset on zone change
b.zoning = True; b.c.sent.clear(); talk(b, aid, handler)
check('no event handling while zoning', not b.c.sent)
b._events_reset()
check('zone change drops the flow', b.evflow is None)

# a territory without a placement file: no flow, no packets, no crash
b2 = bridge(territory=999)
b2.r_quest_state(state)
check('unknown territory is a log line, not a failure', b2.evflow is None and any('no NPC placement' in l for l in b2.logs))

# the budget caps the NPCs of the connection; later spawn batches (after quest updates) never add more than the cap
os.environ['OF_NPC_BUDGET'] = '20'
b4 = bridge(); b4.r_quest_state(state)
n1 = sum(1 for x in b4.c.sent if x[0] == 'NpcSpawn')
b4._events_spawn(); b4.r_quest_update(dict(type='quest-update', entry=entry)); b4._events_spawn()
n2 = sum(1 for x in b4.c.sent if x[0] == 'NpcSpawn')
check('spawn budget is a cap per connection, not per call', n1 == 20 and n2 == 20, (n1, n2))
os.environ['OF_NPC_BUDGET'] = '150'

# a completed quest asks the rules host for a fresh quest-state (the level may have changed)
b5 = bridge(); b5.r_quest_state(state); b5.link.msgs.clear()
b5._events_rules(dict(type='quest-result', ctx=99, op='complete', questId=65881, accepted=True, cleared=True, completeFlag=True, slot=0))
check('quest completion triggers a quest-sync', {'type': 'quest-sync'} in b5.link.msgs, b5.link.msgs)

# E19: the bridge builds EventFlow without default_scene_kinds, so SwitchTalk (0x1F) plays scene 0 with no bridge change; a client-placed ENpc
# talk target (layout instance | 1 << 32, MEASURED) resolves to its ENpcBase; a quest with no plan is closed and a SystemLogMessage line follows
b6 = bridge(); b6.r_quest_state(state)
yy = next(n for n in b6.evflow.table.npcs if n['enpcBaseId'] == 1002279)
sw = next(h['handlerId'] for h in yy['handlers'] if h['kind'] == 'SwitchTalk')
b6.c.sent.clear(); talk(b6, (1 << 32) | yy['instanceId'], sw)
# E20: with a resolved SwitchTalkVariation the SwitchTalk opens a NESTED DefaultTalk (EventStart type 7) and plays its scene 0 (REF Kawari)
nested = [h for h, x in b6.evflow.open.items() if h != sw]
check('E20 SwitchTalk through the bridge: EventStart, nested EventStart (DefaultTalk), EventPlay scene 0', names(b6) == ['EventStart', 'EventStart', 'EventPlay'] and sw in b6.evflow.open and len(nested) == 1, (names(b6), nested))
b6.c.sent.clear(); scene_return(b6, nested[0] if nested else sw, 0, [])
check('E20 nested DefaultTalk return closes it, then the SwitchTalk (finish, finish, 792)', names(b6) == ['EventFinish', 'EventFinish', 'Conditions'] and not b6.evflow.open, names(b6))
check('E19 instance target resolves to the ENpcBase', b6.evflow.table.resolve_target((1 << 32) | yy['instanceId'])[1]['enpcBaseId'] == 1002279)
b6.c.sent.clear(); talk(b6, (1 << 32) | yy['instanceId'], 66108)
check('E19 quest without a plan: start, finish, a SystemLogMessage line, 792', names(b6) == ['EventStart', 'EventFinish', 'SystemLogMessage', 'Conditions'], names(b6))

# E21 TEST AID 'travel evreturn <scene> [params]': the EventReturn a click sends, injected through _events_client (same path).
# With the 65881 SceneRun (OF_SCENES_NEW=1) the offer return [1] must reach the rules as quest-op accept.
os.environ['OF_SCENES_NEW'] = '1'
b7 = bridge(); b7.r_quest_state(state); b7.link.msgs.clear()
yy7 = next(n for n in b7.evflow.table.npcs if n['enpcBaseId'] == 1002279)
b7.c.sent.clear(); talk(b7, (1 << 32) | yy7['instanceId'], 65881)
first = names(b7)
seen = []
for sc in range(0, 4):
    if not b7.evflow.open or any(m.get('type') == 'quest-op' for m in b7.link.msgs):
        break
    b7.c.sent.clear(); b7._travel_test('travel evreturn %d 1' % sc); seen.append((sc, names(b7)))
ops = [m for m in b7.link.msgs if m.get('type') == 'quest-op']
check('E21 evreturn: 65881 talk starts a scene, injected returns reach quest-op accept', first[:1] == ['EventStart'] and ops and ops[0].get('op') == 'accept' and ops[0].get('questId') == 65881,
      (first, seen, b7.link.msgs[-3:], b7.logs[-4:]))
os.environ.pop('OF_SCENES_NEW', None)

# OF_EVENTS=0 switches everything off
os.environ['OF_EVENTS'] = '0'
b3 = bridge(); b3._events_start(); b3.r_quest_state(state)
check('OF_EVENTS=0 sends nothing and builds nothing', not b3.link.msgs and b3.evflow is None and not b3.c.sent)

bad = [r for r in results if not r[1]]
for n, ok, d in results:
    print(('PASS ' if ok else 'FAIL ') + n + ((' :: ' + str(d)) if not ok else ''))
print('%d checks, %d failed' % (len(results), len(bad)))
sys.exit(1 if bad else 0)
