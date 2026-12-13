"""E26-ranges part B engineering checks, front side: indoor room doors (switch OF_ROOM_WARP=1, default off; sub-switches
OF_ROOM_WARP_SPAWN / OF_ROOM_WARP_SPAWN_HANDLER) and the quest-EObj ObjectSpawn byte 2 switch (OF_NPC_EOBJ_BYTE2, default off).
No sockets, no client, no rules host: bridge_front.BridgeConn methods run on a fake connection.
Run: python -B test_room_warp.py (the suite runner does). Nothing here proves client behaviour; see work/e26/live/ranges.md.

The door click used here is a C2S Talk 766 naming the door's layout instance id; that the client sends this for a door EObj, and with
which handler id, is INFERRED (measured for ENpcs and aetherytes only).

Covered: switch parsing; the table is what its builder writes; lookup by every handler form and target type, wrong territory, Quest
handler, ENpc holder; off is identical to the module being absent; on: same client packets plus one room-warp message (also with no
event flow), nothing while zoning, nothing for other targets; the door spawn (byte 2 = 0, object indices from 39 down, no duplicates,
click on the spawned entity, forgotten on a zone change); OF_NPC_EOBJ_BYTE2 changes only byte 2 of quest EObj spawns."""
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
SWITCHES = ('OF_WORKSHOP_TRIAL', 'OF_ROOM_WARP', 'OF_ROOM_WARP_SPAWN', 'OF_ROOM_WARP_SPAWN_HANDLER', 'OF_NPC_EOBJ_BYTE2', 'OF_NPC_SPAWN', 'OF_NPC_EOBJ', 'OF_NPC_AETHERYTE', 'OF_QUEST_RANGE',
            'OF_QUEST_RANGE_FALLBACK', 'OF_OPENING_EXIT', 'OF_OPENING', 'OF_QUEST_INTRO', 'OF_SCENES_NEW', 'OF_QUEST_SCENE_FLAGS', 'OF_QUEST_CUTSCENE_FLAGS', 'OF_QUEST_TRIAL',
            'OF_SCENE_PROBE', 'OF_DUTY', 'OF_NPC_BUDGET', 'OF_NPC_RADIUS')
for k in SWITCHES:
    os.environ.pop(k, None)

import bridge_front as bf         # noqa: E402
import event_flow as evf          # noqa: E402
import event_packets as ep        # noqa: E402
import room_warp as rwp           # noqa: E402

R = []


def check(name, ok, info=''):
    R.append(bool(ok))
    print(('PASS ' if ok else 'FAIL ') + name + ((' :: ' + str(info)) if info and not ok else ''))


def env(**kw):
    for k in SWITCHES:
        os.environ.pop(k, None)
    for k, v in kw.items():
        os.environ[k] = str(v)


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


def bridge(territory, state=None, clear=True):
    b = object.__new__(bf.BridgeConn)
    b.c = FakeConn(); b.lock = threading.RLock(); b.logs = []; b.L = b.logs.append
    b.link = FakeLink(); b.a = argparse.Namespace(territory=territory, e3_load=set(), e3_move=False)
    b.free = list(range(1, 200)); b.next_id = 0x40000001; b.pos = (0.0, 0.0, 0.0); b.rot = 0.5; b.last_pos_sent = 0.0
    b.in_world = True; b.zoning = False; b.evflow = None; b.evmirror = None; b.player = 0x10000005
    b.send = lambda name, payload, src=None: b.c.sent.append((name, None, bytes(payload), src))
    b.r_quest_state(state or dict(type='quest-state', active=[], completed=[], attuned=[], level=1, jobId=7))
    b.build_logs = list(b.logs); b.build_sent = list(b.c.sent)
    if clear:
        b.c.sent.clear(); b.link.msgs.clear(); b.logs.clear()
    return b


def talk(b, target, handler):
    b._events_client(766, struct.pack('<QII', target, handler, 0))


def snapshot(b):
    return [(n, o, p) for n, o, p, _ in b.c.sent], list(b.link.msgs), b.build_logs + b.logs


def warps(b):
    return [m for m in b.link.msgs if m.get('type') == 'room-warp']


def T1(instance):
    return (1 << 32) | instance


table = rwp.RoomTable.load()
rec = {r['warpRow']: r for r in table.records}
ENTER, LEAVE, INNER_IN, INNER_OUT, STONES, GUARD = rec[131088], rec[131089], rec[131090], rec[131091], rec[131144], rec[131166]

# ============================================================================================== 1. switch
check('import has no side effects; on() is OF_ROOM_WARP == 1 and spawn_on() additionally needs OF_ROOM_WARP_SPAWN == 1, read on every call',
      [rwp.on({}), rwp.on({'OF_ROOM_WARP': '1'}), rwp.on({'OF_ROOM_WARP': '2'}), rwp.spawn_on({'OF_ROOM_WARP_SPAWN': '1'}), rwp.spawn_on({'OF_ROOM_WARP': '1'}),
       rwp.spawn_on({'OF_ROOM_WARP': '1', 'OF_ROOM_WARP_SPAWN': '1'})] == [False, True, False, False, False, True])

# ============================================================================================== 2. table
py = sys.executable
gen = subprocess.run([py, '-B', os.path.join(ROOT, 'tools', 'original-client', 'travel', 'build_room_warps.py'), '--check'], capture_output=True, text=True)
check('table: data/original-client/travel/room-warps.json is what its builder writes (--check)', gen.returncode == 0, gen.stdout + gen.stderr)
c = table.counts
check('table: 16 records (15 EObj doors, 1 ENpc); 3 entries, 6 inner doors, 7 exits; 14 destinations from the baked markers and 2 from the Level row',
      (c.get('records'), c.get('eobj'), c.get('enpc'), c.get('entry'), c.get('inner'), c.get('exit'), c.get('destFromMarkers'), c.get('destFromLevel')) == (16, 15, 1, 3, 6, 7, 14, 2), c)
rooms = table.rooms
check('table: every indoor room has an entry record or is listed OPEN (212, 351, 395 have one; 198, 204, 205, 210, 433 are OPEN) and 198/204/205/210/212/351/395 '
      'have exactly one exit record with a resolved destination',
      sorted(rooms) == ['198', '204', '205', '210', '212', '351', '395', '433']
      and {t: v['entry'] for t, v in rooms.items()} == {'198': 'OPEN', '204': 'OPEN', '205': 'OPEN', '210': 'OPEN', '212': [131088], '351': [131144], '395': [131166], '433': 'OPEN'}
      and all(len(rooms[t]['exit']) == 1 and len(rec[rooms[t]['exit'][0]]['dest']) == 3 for t in ('198', '204', '205', '210', '212', '351', '395'))
      and c.get('roomsWithOpenEntry') == [198, 204, 205, 210, 433], {t: v['entry'] for t, v in rooms.items()})
check('table: 進入砂之家 = EObj 2001711 in 140 (instance 4148333), handler chain [0xd0095, 0x1a0001, 0x20010] -> 212 PopRange 4107477; '
      '進入石之家 = EObj 2002881 in 156 -> 351; 131090 and 131142 stay in their territory; 131090 requires 66045 + 65879 of which only 66045 is playable',
      (ENTER['baseId'], ENTER['territory'], ENTER['instanceId'], ENTER['handlers'], ENTER['destTerritory'], ENTER['popRange'], ENTER['name']) == (2001711, 140, 4148333, [852117, 1703937, 131088], 212, 4107477, '進入砂之家')
      and (STONES['baseId'], STONES['territory'], STONES['destTerritory'], STONES['handlers']) == (2002881, 156, 351, [852392, 1703951, 1703938, 131144])
      and INNER_IN['sameTerritory'] and rec[131142]['sameTerritory'] and not ENTER['sameTerritory']
      and INNER_IN['requiredQuests'] == [66045, 65879] and INNER_IN['requiredQuestsEnforced'] == [66045], ENTER)
check('table: exits 205 -> 133 (pop only in the Level sheet) and 198 -> 129 (pop only in the baked markers) both have a destination point',
      rec[131076]['destSource'] == 'level' and rec[131076]['destSources'] == {'markers': False, 'level': True} and rec[131076]['dest'] == [-157.534, 4.0, -7.022]
      and rec[131123]['destSource'] == 'markers' and rec[131123]['destSources'] == {'markers': True, 'level': False} and rec[131123]['dest'] == [9.848, 20.999, -11.898])
check('table: room inventory: playable quests with an issuer, receiver or step target in a room (212: 20, 351: 19, 205: 4, 198: 2, 395: 2, 210: 1, 204: 1)',
      c.get('playableQuestsByRoom') == {'198': 2, '204': 1, '205': 4, '210': 1, '212': 20, '351': 19, '395': 2}, c.get('playableQuestsByRoom'))
check('table: a missing file gives an empty table (no exception)', rwp.RoomTable.load(os.path.join(HERE, 'no-such-room-table.json')).records == [])

# ============================================================================================== 3. lookup
forms = [rwp.lookup(table, 140, T1(4148333), h) for h in (0xD0095, 0x1A0001, 0x20010)]
check('lookup: the door is found by its layout instance id with each handler form (ArrayEventHandler row, Story member, Warp row)',
      all(r is ENTER and how == 'instance' and 'is in the record list' in note for r, how, note in forms), forms)
check('lookup: the target type is not required (type 0, 1 and 7 all match); it is only reported',
      all(rwp.lookup(table, 140, (t << 32) | 4148333, 0x20010)[0] is ENTER for t in (0, 1, 7)))
r0, how0, note0 = rwp.lookup(table, 140, T1(4148333), 0x90123)
check('lookup: an unlisted (unmeasured) handler form still matches and is reported as not in the record list', r0 is ENTER and 'is NOT in the record list' in note0, note0)
r1, how1, note1 = rwp.lookup(table, 140, T1(4148333), 66728)
check('lookup: a Quest handler on the door is the quest script\'s click: no warp', r1 is None and how1 == 'instance' and 'Quest handler' in note1, note1)
check('lookup: the same instance id in another territory, and an unknown instance, match nothing',
      rwp.lookup(table, 141, T1(4148333), 0x20010)[:2] == (None, None) and rwp.lookup(table, 140, T1(1), 0x20010)[:2] == (None, None))
g_ok, g_story = rwp.lookup(table, 155, T1(GUARD['instanceId']), 131166), rwp.lookup(table, 155, T1(GUARD['instanceId']), 1703938)
check('lookup: the ENpc holder (福爾唐家的衛兵, 155 -> 395) warps only on its Warp handler; its Story handler is left alone',
      g_ok[0] is GUARD and g_story[0] is None and g_story[1] == 'instance' and 'not the Warp row' in g_story[2], g_story)
check('lookup: a door this front spawned is found by its entity id', rwp.lookup(table, 212, 0x40000009, 0x20011, {0x40000009: LEAVE})[:2] == (LEAVE, 'spawned'))

# ============================================================================================== 4. off = module absent
def replay(territory, target, handler):
    b = bridge(territory)
    talk(b, target, handler)
    talk(b, T1(1), 0x20010)
    return snapshot(b)


for label, kw in (('no switch at all', dict()), ('OF_ROOM_WARP_SPAWN=1 WITHOUT OF_ROOM_WARP (half set)', dict(OF_ROOM_WARP_SPAWN=1))):
    env(**kw)
    a = [replay(140, T1(4148333), 0x20010), replay(140, T1(4148333), 0xD0095), replay(212, T1(LEAVE['instanceId']), 0x20011), replay(155, T1(GUARD['instanceId']), 131166)]
    keep, bf.rwp = bf.rwp, None
    try:
        w = [replay(140, T1(4148333), 0x20010), replay(140, T1(4148333), 0xD0095), replay(212, T1(LEAVE['instanceId']), 0x20011), replay(155, T1(GUARD['instanceId']), 131166)]
    finally:
        bf.rwp = keep
    n = sum(len(x[0]) for x in a), sum(len(x[1]) for x in a), sum(len(x[2]) for x in a)
    check('off (%s): packets (bytes), rules messages and log lines of a Talk 766 on four doors are identical with the module present and with '
          'bridge_front.rwp = None (%d packets, %d messages, %d lines); no room-warp message, no ObjectSpawn' % ((label,) + n),
          a == w and n[0] >= 8 and not any(m.get('type') == 'room-warp' for x in a for m in x[1]) and not any(p[0] == 'ObjectSpawn' for x in a for p in x[0]))
env()
off = replay(140, T1(4148333), 0x20010)
off_array = replay(140, T1(4148333), 0xD0095)

# ============================================================================================== 5. on
env(OF_WORKSHOP_TRIAL=1)
check('workshop alone stays off', not any(r['instanceId']==4321649 for r in rwp.RoomTable.load().records))
env(OF_ROOM_WARP=1, OF_WORKSHOP_TRIAL=1)
workshop = bridge(156)
talk(workshop, T1(4321649), 131137)
check('workshop exit only on matching door', warps(workshop) == [
    dict(type='room-warp', warpRow=131137, instance=4321649, handler=131137, targetType=1)], warps(workshop))
env(OF_ROOM_WARP=1)
check('workshop table does not leak across switches', not any(r['instanceId']==4321649 for r in rwp.RoomTable.load().records))
b = bridge(140)
check('on: the flow build logs one rooms line naming the doors of the territory', sum('rooms: OF_ROOM_WARP=1, 16 door records (1 in territory 140: 2001711->212); door spawn off' in x for x in b.build_logs) == 1, b.build_logs)
talk(b, T1(4148333), 0x20010)
talk(b, T1(1), 0x20010)
on = snapshot(b)
check('on: the client packets of a door click are byte for byte the ones of the switch-off path (EventStart + EventFinish of the unrouted Warp handler)',
      on[0] == off[0] and [n for n, _, _ in on[0]][:2] == ['EventStart', 'EventFinish'], [n for n, _, _ in on[0]])
check('on: exactly one room-warp message {warpRow, instance, handler, targetType}; the other target sends none',
      warps(b) == [dict(type='room-warp', warpRow=131088, instance=4148333, handler=0x20010, targetType=1)] and len(b.link.msgs) == len(off[1]) + 1, b.link.msgs)
check('on: one measurement line with the target type, the handler form and the destination', sum('ROOM door click EObj' in x and 'target type 1, handler 0x20010 is in the record list; warp 131088 -> territory 212 PopRange 4107477' in x for x in b.logs) == 1, b.logs)
b = bridge(140)
talk(b, T1(4148333), 0xD0095)
check('on: the ArrayEventHandler form (unknown handler kind 0xd) is answered as with the switch off and also sends the room-warp',
      snapshot(b)[0] == off_array[0][:3] and len(off_array[0]) == 6 and [m['handler'] for m in warps(b)] == [0xD0095])
b = bridge(140)
talk(b, T1(4148333), 66728)
check('on: a Quest handler on the door sends no room-warp (logged)', warps(b) == [] and any('Quest handler' in x for x in b.logs), b.logs)
b = bridge(141)
talk(b, T1(4148333), 0x20010)
check('on: the same click in another territory sends nothing and logs nothing', warps(b) == [] and not any('ROOM' in x for x in b.logs))
b = bridge(140)
b.evflow = None
talk(b, T1(4148333), 0x20010)
check('on: with no event flow the no-flow safety net answers and the room-warp is still sent', warps(b) != [] and [n for n, _, _, _ in b.c.sent][:2] == ['EventStart', 'EventFinish'])
b = bridge(140)
b.zoning = True
talk(b, T1(4148333), 0x20010)
check('on: nothing while zoning', warps(b) == [] and b.c.sent == [])
b = bridge(155)
talk(b, T1(GUARD['instanceId']), 131166); talk(b, T1(GUARD['instanceId']), 1703938)
check('on: the ENpc holder sends room-warp 131166 for its Warp handler only', [m['warpRow'] for m in warps(b)] == [131166], b.logs)
b = bridge(212)
for r in (LEAVE, INNER_IN, INNER_OUT):
    talk(b, T1(r['instanceId']), r['warpRow'])
check('on: the three doors inside 砂之家 (exit, 進入拂曉之間, 離開拂曉之間) each send their own Warp row', [m['warpRow'] for m in warps(b)] == [131089, 131090, 131091])
keep = rwp.lookup
try:
    rwp.lookup = lambda *a, **k: (_ for _ in ()).throw(RuntimeError('boom'))
    b = bridge(140)
    talk(b, T1(4148333), 0x20010)
    check('a failing hook is logged and ignored: the click is still answered', [n for n, _, _, _ in b.c.sent][:2] == ['EventStart', 'EventFinish'] and any('hook error' in x for x in b.logs))
finally:
    rwp.lookup = keep

# ============================================================================================== 6. door spawn (OF_ROOM_WARP_SPAWN=1)
env(OF_ROOM_WARP=1)
b = bridge(212, clear=False)
check('spawn off (OF_ROOM_WARP=1 alone): no ObjectSpawn is sent', not any(n == 'ObjectSpawn' for n, _, _, _ in b.c.sent))
env(OF_ROOM_WARP=1, OF_ROOM_WARP_SPAWN=1)
b = bridge(212, clear=False)
sp = [p for n, o, p, _ in b.c.sent if n == 'ObjectSpawn']
dec = [struct.unpack_from('<BBBBIII', p, 0) + struct.unpack_from('<I', p, 0x10) for p in sp]
doors212 = [r for r in table.by_territory[212] if r['holderKind'] == 'EObj']
check('spawn on: one 786 per door EObj of 212 (3): kind EventObj, byte 2 = 0 (INFERRED not_targetable 0), base id, layout instance id, handler 0, object indices 39, 38, 37',
      len(sp) == 3 and [d[0] for d in dec] == [39, 38, 37] and all(d[1] == ep.OBJECT_KIND['EventObj'] and d[2] == 0 and d[3] == 0 and d[7] == 0 for d in dec)
      and [(d[4], d[6]) for d in dec] == [(r['baseId'], r['instanceId']) for r in doors212] and all(o == ep.OBJECT_SPAWN for n, o, p, _ in b.c.sent if n == 'ObjectSpawn'), dec)
check('spawn on: the position is the layout position and the actor index pool is untouched', all(struct.unpack_from('<3f', p, 0x34) == tuple(struct.unpack('<3f', struct.pack('<3f', *r['position']))) for p, r in zip(sp, doors212))
      and len(b.free) == 199)
ids = [d[5] for d in dec]
b.r_quest_state(dict(type='quest-state', active=[], completed=[], attuned=[], level=1, jobId=7))
check('spawn on: a later quest-state refresh does not spawn the doors again', sum(1 for n, _, _, _ in b.c.sent if n == 'ObjectSpawn') == 3)
b.link.msgs.clear()
talk(b, ids[doors212.index(LEAVE)], 0x20011)
check('spawn on: a click naming the spawned entity id (type 0) is matched as a spawned door', [m['warpRow'] for m in warps(b)] == [131089] and warps(b)[0]['targetType'] == 0 and any('matched by spawned' in x for x in b.logs))
check('spawn on: the doors are kept outside the NPC table (EventFlow.table.spawned)', not any(i in b.evflow.table.spawned for i in ids) and set(getattr(b.evflow, rwp.ATTR)) == set(ids))
b._events_reset()
b.a.territory = 140
b.c.sent.clear()
b.r_quest_state(dict(type='quest-state', active=[], completed=[], attuned=[], level=1, jobId=7))
d140 = [struct.unpack_from('<BBBBIII', p, 0) for n, o, p, _ in b.c.sent if n == 'ObjectSpawn']
check('spawn on: after a zone change the new flow has its own doors and the object indices start at 39 again', [(d[0], d[4]) for d in d140] == [(39, 2001711)] and len(getattr(b.evflow, rwp.ATTR)) == 1, d140)
env(OF_ROOM_WARP=1, OF_ROOM_WARP_SPAWN=1, OF_ROOM_WARP_SPAWN_HANDLER=1)
b = bridge(140, clear=False)
h = [struct.unpack_from('<I', p, 0x10)[0] for n, o, p, _ in b.c.sent if n == 'ObjectSpawn']
check('OF_ROOM_WARP_SPAWN_HANDLER=1: the 786 carries the EObj\'s own handler id (0xd0095) instead of 0', h == [0xD0095], h)
env(OF_ROOM_WARP=1, OF_ROOM_WARP_SPAWN=1)
b = bridge(155, clear=False)
check('spawn on: an ENpc holder is never spawned as an object', not any(n == 'ObjectSpawn' for n, _, _, _ in b.c.sent))

# ============================================================================================== 7. quest EObj ObjectSpawn byte 2 (OF_NPC_EOBJ_BYTE2)
pick = None
for name in sorted(os.listdir(os.path.join(bf.DATA, 'npcs'))):
    doc = evf.load_json(os.path.join(bf.DATA, 'npcs', name))
    for o in doc['eobjs']:
        if o['layerClass'] == 'base' and o['questUses']:
            pick = (doc['territory'], o, o['questUses'][0]['questId'])
            break
    if pick:
        break
check('byte 2: the placement data has a quest EObj to test with', pick is not None)
if pick:
    terr, eobj, quest = pick
    st = dict(type='quest-state', active=[dict(slot=0, quest=quest, seq=1, flags=0, acceptJob=7, vars=[0] * 6)], completed=[], attuned=[], level=1, jobId=7)

    def eobj_spawns(**kw):
        env(OF_NPC_SPAWN=1, OF_NPC_EOBJ=1, **kw)
        bb = bridge(terr, st, clear=False)
        return [p for n, o, p, _ in bb.c.sent if n == 'ObjectSpawn']

    base, zero, one, junk = eobj_spawns(), eobj_spawns(OF_NPC_EOBJ_BYTE2=0), eobj_spawns(OF_NPC_EOBJ_BYTE2=1), eobj_spawns(OF_NPC_EOBJ_BYTE2='x')
    keep, bf.rwp = bf.rwp, None
    try:
        absent = eobj_spawns()
    finally:
        bf.rwp = keep
    check('byte 2: default (switch unset) is unchanged: quest EObj spawns (territory %d, quest %d: %d) carry 1, identical with and without the room module, and an invalid value is ignored'
          % (terr, quest, len(base)), len(base) >= 1 and all(p[2] == 1 for p in base) and base == absent == one == junk)
    check('byte 2: OF_NPC_EOBJ_BYTE2=0 sends 0 (INFERRED not_targetable = 0) and changes no other byte',
          len(zero) == len(base) and all(z[2] == 0 and z[:2] == p[:2] and z[3:] == p[3:] for z, p in zip(zero, base)))
env()

print('ROOM WARP FRONT CHECKS %d/%d' % (sum(R), len(R)))
sys.exit(0 if all(R) else 1)
