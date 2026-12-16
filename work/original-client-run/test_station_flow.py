"""E26-stations engineering checks for station_flow.py (switches OF_QUEST_EOBJ / OF_QUEST_EOBJ_CAST / OF_QUEST_BATTLE /
OF_QUEST_EVENT_ENEMIES / OF_QUEST_EMOTE, all default off), its allow-list data and its guarded lines in event_flow.py and bridge_front.py.
No sockets, no client, no rules host: bridge_front.BridgeConn methods run on a fake connection, the client's packets and the rules answers
are synthetic. Run: python -B test_station_flow.py (the suite runner does).

Nothing here proves client behaviour: the carrier of a click on a quest event object, the return of the quest-battle prompt, the cast-bar
packet and the emote target form are INFERRED. These checks prove that the front does what the module says and that nothing changes
without the switches. Live steps: work/e26/live/stations.md."""
import argparse
import hashlib
import importlib.util
import json
import os
import struct
import sys
import threading
import time
import types

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
QDIR = os.path.join(ROOT, 'data', 'original-client', 'quests')
SWITCHES = ('OF_QUEST_EOBJ', 'OF_QUEST_EOBJ_CAST', 'OF_QUEST_EOBJ_SPAWN', 'OF_QUEST_EOBJ_SPAWN_HANDLER', 'OF_QUEST_EOBJ_CARRIER', 'OF_QUEST_BATTLE', 'OF_QUEST_EVENT_ENEMIES', 'OF_QUEST_EMOTE')
# the checks set the switches themselves; a value left in the calling shell must not reach them
for k in SWITCHES + ('OF_SCENE_PROBE', 'OF_QUEST_TRIAL', 'OF_QUEST_INTRO', 'OF_OPENING', 'OF_SCENES_NEW', 'OF_NPC_SPAWN', 'OF_NPC_EOBJ', 'OF_EVENTS', 'OF_TRAVEL',
                     'OF_QUEST_CUTSCENE_FLAGS', 'OF_QUEST_ALLOW_HANDOVER', 'OF_QUEST_RANGE', 'OF_ROOM_WARP', 'OF_QUEST_SCENE_FLAGS', 'OF_OPENING_EXIT'):
    os.environ.pop(k, None)

import bridge_front as bf         # noqa: E402
import event_flow as evf          # noqa: E402
import event_packets as ep        # noqa: E402
import e3_exp as e3               # noqa: E402
import station_flow as stn        # noqa: E402

R = []


def check(name, ok, info=''):
    R.append(bool(ok))
    print(('PASS ' if ok else 'FAIL ') + name + ((' :: ' + str(info)) if info and not ok else ''))


def env(**kw):
    """Set exactly these switches (keys without the OF_ prefix, e.g. QUEST_EOBJ='1'); everything else of this lane is cleared."""
    for k in SWITCHES + ('OF_QUEST_TRIAL', 'OF_SCENES_NEW', 'OF_QUEST_ALLOW_HANDOVER'):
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


def entry(quest, seq, slot=0, counters=None):
    return dict(slot=slot, quest=quest, seq=seq, flags=0, acceptJob=3, vars=[0] * 6, counters=counters or {})


def names(b):
    """Packet names in order; the Conditions release that follows every EventFinish (E15) is left out."""
    return [x[0] for x in b.c.sent if x[0] != 'Conditions']


def talk(b, target, handler):
    b._events_client(766, struct.pack('<QII', target, handler, 0))


def ret(b, handler, scene, params, status=0):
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


def plays(b):
    return [struct.unpack_from('<H', p, 0xc)[0] for n, _, p, _ in b.c.sent if n == 'EventPlay']


def ops(b):
    return [m for m in b.link.msgs if m.get('type') == 'quest-op']


def emote_ct(emote, target):
    return struct.pack('<H2xIIII4xQ', 500, emote, 0, 0, 0, target)


def obj(instance, typ=1):
    return (typ << 32) | instance


def snapshot(b):
    return ([(n, o, p) for n, o, p, _ in b.c.sent], list(b.link.msgs), b.build_logs + b.logs)


PLAYABLE_PATH = os.path.join(QDIR, 'playable.json')
LIST_PATH = os.path.join(QDIR, 'station-trial.json')
HASH_BEFORE = sha(PLAYABLE_PATH)
PLAYABLE = {q['questId']: q for q in evf.load_json(PLAYABLE_PATH)['quests']}
DEFS = {q['questId']: q for q in evf.load_json(os.path.join(QDIR, 'definitions-e25d.json'))['quests']}
LIST = evf.load_json(LIST_PATH)
PILOT = {q['questId']: q for q in LIST['quests']}
INSTALL = sorted(q for q, e in PILOT.items() if not e['listed'])
TRIAL_IDS = ','.join(map(str, INSTALL))
NPC = {t: {n['enpcBaseId']: n for n in evf.load_json(os.path.join(bf.DATA, 'npcs', '%d.json' % t))['npcs']} for t in (134, 148, 152)}
EOBJ = {t: {o['instanceId']: o for o in evf.load_json(os.path.join(bf.DATA, 'npcs', '%d.json' % t))['eobjs']} for t in (134, 141, 148)}
TABLET = 4081044                      # 66079 seq 1 object (npcs/134.json), base 2001582
MUSHROOMS = [(o['eobjBaseId'], o['placements'][0]['instanceId'], o['scenes'][0]) for o in PILOT[65913]['eventObjects']]

# ---------------------------------------------------------------------------------------------- data
spec = importlib.util.spec_from_file_location('build_station_trials', os.path.join(ROOT, 'work', 'e26', 'tools', 'build_station_trials.py'))
gen = importlib.util.module_from_spec(spec); spec.loader.exec_module(gen)
built = gen.build()
check('station-trial.json and the trial/<id>.json files are exactly what work/e26/tools/build_station_trials.py writes (%d files)' % len(built),
      all(os.path.isfile(p) and open(p, encoding='utf-8', newline='').read() == gen.text(o) for p, o in built.items()))
check('the generator writes only station-trial.json and files under data/original-client/quests/trial/',
      all(os.path.normpath(p) == os.path.normpath(LIST_PATH) or os.path.normpath(p).startswith(os.path.normpath(os.path.join(QDIR, 'trial')) + os.sep) for p in built))
check('generator and module agree on capability -> switch, and the served list is event_flow.SUPPORTED_CAPABILITIES without quest-battle '
      '(E28 build-2: quest-battle is served per quest only, so for the allow-list it stays a closed capability waived by OF_QUEST_BATTLE; '
      'E28 build-3: event-abort-cleanup is carried by no quest)',
      gen.CAP_SWITCH == stn.CAP_SWITCH == LIST['capabilitySwitch'] and set(gen.SERVED) == evf.SUPPORTED_CAPABILITIES - {'quest-battle', 'event-abort-cleanup'} == set(LIST['servedCapabilities']))
check('the capability list of the front has exactly the six listed names (E28: + quest-var-sync, served only with OF_QUEST_VARS=1; + quest-battle, '
      'served only with OF_QB_PROMPT=1 + OF_QUEST_BATTLE=instance + OF_DUTY=1, per quest)',
      evf.SUPPORTED_CAPABILITIES == {'guild-join', 'scene-zone-move', 'hand-over', 'cutscene', 'quest-var-sync', 'quest-battle', 'event-abort-cleanup'} and 'quest-battle' not in evf.served_capabilities())
check('allow-list: 8 pilots; names, levels and capabilities are copied from playable.json / definitions-e25d.json',
      len(PILOT) == 8 and all((PLAYABLE.get(q) or DEFS[q])['name'] == e['name'] and (PLAYABLE.get(q) or DEFS[q])['level'] == e['level']
                              and (PLAYABLE.get(q) or DEFS[q])['capabilities'] == e['capabilities'] and e['listed'] == (q in PLAYABLE) for q, e in PILOT.items()))
check('every not-listed pilot has a trial file that keeps its closed capabilities (never served by a data edit)',
      all(evf.load_json(os.path.join(QDIR, 'trial', '%d.json' % q))['capabilities'] == PILOT[q]['capabilities'] and PILOT[q]['closed'] for q in INSTALL), INSTALL)
check('every event-object placement of the allow-list is a client-layout row of the npcs table (instance id and base)',
      all(EOBJ[p['territoryId']][p['instanceId']]['eobjBaseId'] == o['eobjBaseId'] for e in PILOT.values() for o in e['eventObjects'] for p in o['placements']
          if p['territoryId'] in EOBJ))
check('every K1 member names its TC BNpcName row and Level placement (name copied from the quest data)',
      all(k['bnpcNameId'] > 0 and k['name'] and k['levelRow'] > 0 and k['territoryId'] for e in PILOT.values() for k in e['eventEnemies'])
      and [len(PILOT[q]['eventEnemies']) for q in (69389, 65938, 65951)] == [1, 2, 1]
      and [k['levelRow'] for k in PILOT[65938]['eventEnemies']] == [3927183, 3927184])
check('the station quests left out are listed with a reason and are not pilots',
      len(LIST['notListed']) == 12 and all(n['why'] and n['questId'] not in PILOT for n in LIST['notListed']))

# ---------------------------------------------------------------------------------------------- switches
env()
check('unset: every token is off', not stn.any_on() and not any(stn.on(t) for t in stn.SWITCH) and stn.battle_mode() is None and stn.cast_setting() is None)
env(QUEST_BATTLE='1')
check('OF_QUEST_BATTLE=1 is off: the mode must be named', not stn.on('battle') and not stn.any_on())
env(QUEST_BATTLE=' Aid-Win ')
check('OF_QUEST_BATTLE=aid-win / prompt are the two modes', stn.battle_mode() == 'aid-win' and stn.on('battle'))
env(QUEST_EOBJ='true')
check('only the exact value 1 turns a 0/1 switch on', not stn.on('eobj'))
env(QUEST_EOBJ_CAST='3')
c1 = stn.cast_setting()
env(QUEST_EOBJ_CAST='2.5:16')
c2 = stn.cast_setting()
env(QUEST_EOBJ_CAST='0')
c3 = stn.cast_setting()
env(QUEST_EOBJ_CAST='abc')
c4 = stn.cast_setting()
env(QUEST_EOBJ_CAST='999')
c5 = stn.cast_setting()
check('cast switch: seconds[:row]; 0, text and more than %d s are off; alone it turns nothing on' % stn.CAST_MAX_S,
      c1 == (3.0, None) and c2 == (2.5, 16) and c3 is None and c4 is None and c5 is None and not stn.any_on(), (c1, c2, c3, c4, c5))


# ---------------------------------------------------------------------------------------------- off = identical
def replay():
    """The same client packets and rules answers; 66079 and 69393 are active as a granted save would have them."""
    out = []
    b = bridge(134, active=[(66079, 1)], completed=[65999])
    b._events_spawn()                                              # the spawn path (object spawn hook)
    talk(b, obj(TABLET), 66079)                                    # the quest object (today: nothing to do with NPC None)
    talk(b, obj(TABLET, 0), 66079)
    talk(b, obj(NPC[134][1002626]['instanceId']), 66079)           # the issuer while the quest is at seq 1
    talk(b, obj(TABLET), 0x50011)                                  # a non-quest handler on the object
    b._e19_trigger(emote_ct(11, obj(NPC[134][1002626]['instanceId'])))
    b._e19_trigger(emote_ct(11, 0))
    b.r_quest_update(dict(type='quest-update', entry=entry(66079, 2)))
    b.r_quest_result(dict(type='quest-result', ctx=999, op='battle-enter', questId=66079, accepted=False, reason='unknown-op', entry=None))
    out.append(snapshot(b))
    b = bridge(152, active=[(69393, 1)], completed=[66251], level=21)
    b._e19_trigger(emote_ct(11, obj(NPC[152][1000563]['instanceId'])))
    talk(b, obj(NPC[152][1000563]['instanceId']), 69393)
    out.append(snapshot(b))
    return out


for label, kw in (('default mode', {}), ('OF_SCENES_NEW=1', dict(SCENES_NEW='1')),
                  ('OF_SCENES_NEW=1 + only the cast and spawn sub-switches', dict(SCENES_NEW='1', QUEST_EOBJ_CAST='3', QUEST_EOBJ_SPAWN='1', QUEST_EOBJ_SPAWN_HANDLER='0')),
                  ('OF_SCENES_NEW=1 + OF_QUEST_BATTLE=1 (not a mode)', dict(SCENES_NEW='1', QUEST_BATTLE='1'))):
    env(**kw)
    a = replay()
    keep = (bf.stn, evf.stn)
    bf.stn = evf.stn = None
    try:
        n = replay()
    finally:
        bf.stn, evf.stn = keep
    check('off (%s): packets (bytes), rules messages and log lines of a replayed flow are identical with the module present and with '
          'bridge_front.stn = event_flow.stn = None (%d packets, %d messages, %d lines)'
          % (label, sum(len(x[0]) for x in a), sum(len(x[1]) for x in a), sum(len(x[2]) for x in a)), a == n,
          [(i, k) for i in range(len(a)) for k in range(3) if a[i][k] != n[i][k]])
    check('off (%s): no quest-op is sent, no scene is played, and the plans are the loaded ones'
          % label, not any(m.get('type') == 'quest-op' for x in a for m in x[1]) and not any(p[0] == 'EventPlay' for x in a for p in x[0]))
env(SCENES_NEW='1')
b = bridge(134, active=[(66079, 1)], completed=[65999])
check('off: 66079 keeps its capabilities in the plans, nothing is marked as a station trial, no STATION / stations line is logged',
      b.evflow.plans.get(66079)['capabilities'] == PLAYABLE[66079]['capabilities'] and not any('stationTrial' in q for q in b.evflow.plans.quests.values())
      and not any('STATION' in x or 'stations' in x for x in b.build_logs) and not hasattr(b.evflow, 'station_front'))
check('off: a quest that is not active is not offered either (66079 / 69393: closed capabilities)',
      not evf._available(b.evflow.plans, b.evmirror, 66079) and not evf._available(b.evflow.plans, b.evmirror, 69393))

# ---------------------------------------------------------------------------------------------- waiving capabilities
env(SCENES_NEW='1', QUEST_EOBJ='1')
b = bridge(134, completed=[65999], level=5)
check('66079 with only OF_QUEST_EOBJ: stays closed (its quest-battle switch is off), and the log says which switch is missing',
      b.evflow.plans.get(66079)['capabilities'] == PLAYABLE[66079]['capabilities'] and not evf._available(b.evflow.plans, b.evmirror, 66079)
      and any('quest 66079 stays closed: also needs OF_QUEST_BATTLE' in x for x in b.build_logs), b.build_logs)
check('a not-installed pilot is named in the log with the way to install it', any('quest 65913 is not installed' in x and 'OF_QUEST_TRIAL' in x for x in b.build_logs))
env(SCENES_NEW='1', QUEST_EOBJ='1', QUEST_BATTLE='prompt')
b = bridge(134, completed=[65999], level=5)
q = b.evflow.plans.get(66079)
check('66079 with OF_QUEST_EOBJ + OF_QUEST_BATTLE: both closed capabilities waived in memory, quest offered; playable.json object untouched',
      q['capabilities'] == [] and q['stationTrial'] == ['eobj-interact', 'quest-battle'] and evf._available(b.evflow.plans, b.evmirror, 66079)
      and PLAYABLE[66079]['capabilities'] == ['eobj-interact', 'quest-battle'])
others = [x for x in PLAYABLE.values() if 'quest-battle' in (x.get('capabilities') or []) and x['questId'] not in PILOT]
env(SCENES_NEW='1', QUEST_EOBJ='1', QUEST_BATTLE='aid-win', QUEST_EVENT_ENEMIES='1', QUEST_EMOTE='1', QUEST_TRIAL=TRIAL_IDS)
b = bridge(134, completed=[65999], level=5)
check('with every switch on, the %d other listed quests with capability quest-battle keep it and stay unoffered (not on the allow-list)' % len(others),
      len(others) >= 5 and all(b.evflow.plans.get(x['questId'])['capabilities'] == x['capabilities'] and 'stationTrial' not in b.evflow.plans.get(x['questId'])
                               for x in others))
check('with every switch on, only allow-listed quests are changed', sorted(q for q, x in b.evflow.plans.quests.items() if 'stationTrial' in x)
      == sorted(PILOT) and evf.SUPPORTED_CAPABILITIES == {'guild-join', 'scene-zone-move', 'hand-over', 'cutscene', 'quest-var-sync', 'quest-battle', 'event-abort-cleanup'})
env(QUEST_EOBJ='1', QUEST_BATTLE='prompt')
b = bridge(134, completed=[65999], level=5)
check('without OF_SCENES_NEW=1 nothing is waived and one line says why',
      b.evflow.plans.get(66079)['capabilities'] == PLAYABLE[66079]['capabilities'] and any('need OF_SCENES_NEW=1' in x for x in b.build_logs))

env(SCENES_NEW='1', QUEST_TRIAL=TRIAL_IDS)
b = bridge(148, completed=[65912])
check('installed by OF_QUEST_TRIAL alone, 65913 is NOT offered (capability eobj-interact kept in the trial file, seq 1 blocked)',
      b.evflow.plans.get(65913) is not None and not evf._available(b.evflow.plans, b.evmirror, 65913))
env(SCENES_NEW='1', QUEST_TRIAL=TRIAL_IDS, QUEST_EOBJ='1')
b = bridge(148, completed=[65912])
st1 = b.evflow.plans.step(65913, 1)
check('65913 with OF_QUEST_EOBJ: waived, seq 1 (four completing objects, scenes []) unblocked, offered at level 10 after 65912',
      b.evflow.plans.get(65913)['stationTrial'] == ['eobj-interact'] and 'scenesBlocked' not in st1 and st1.get('stationUnblocked')
      and evf._available(b.evflow.plans, b.evmirror, 65913))
b9 = bridge(148, completed=[65912], level=9)
check('level and prerequisite gates still apply to a waived quest', not evf._available(b9.evflow.plans, b9.evmirror, 65913)
      and not evf._available(bridge(148).evflow.plans, bridge(148).evmirror, 65913))
check('65915 / 66003 (objects placed, definition rows null) are waived too; 65938 is not (other switch)',
      all(b.evflow.plans.get(x).get('stationTrial') == ['eobj-interact'] for x in (65915, 66003)) and 'stationTrial' not in b.evflow.plans.get(65938))
env(SCENES_NEW='1', QUEST_TRIAL=TRIAL_IDS, QUEST_EVENT_ENEMIES='1')
b = bridge(134, completed=[65933, 65948, 65866])
check('event enemies: 65938 / 69389 waived, their K1 kill step unblocked, offered; 65951 also needs OF_QUEST_ALLOW_HANDOVER=1',
      all(b.evflow.plans.get(x).get('stationTrial') == ['event-enemies'] for x in (65938, 69389, 65951))
      and 'scenesBlocked' not in b.evflow.plans.step(65938, 1) and evf._available(b.evflow.plans, b.evmirror, 65938) and evf._available(b.evflow.plans, b.evmirror, 69389)
      and not evf._available(b.evflow.plans, b.evmirror, 65951))
env(SCENES_NEW='1', QUEST_TRIAL=TRIAL_IDS, QUEST_EVENT_ENEMIES='1', QUEST_ALLOW_HANDOVER='1')
b = bridge(134, completed=[65948])
check('65951 with the hand-over switch as well: offered', evf._available(b.evflow.plans, b.evmirror, 65951))
env(SCENES_NEW='1', QUEST_EMOTE='1')
b = bridge(152, completed=[66251], level=21)
check('emote: 69393 waived, its use-emote step unblocked, offered', b.evflow.plans.get(69393).get('stationTrial') == ['emote']
      and 'scenesBlocked' not in b.evflow.plans.step(69393, 1) and evf._available(b.evflow.plans, b.evmirror, 69393))

# ---------------------------------------------------------------------------------------------- event objects: 65913
env(SCENES_NEW='1', QUEST_TRIAL=TRIAL_IDS, QUEST_EOBJ='1')
b = bridge(148, active=[(65913, 1)], completed=[65912])
check('the front says once which switches are on (never run live)', any('stations trial switches on: OF_QUEST_EOBJ=1' in x and 'never run live' in x for x in b.build_logs))
seen = []
for i, (base, inst, scene) in enumerate(MUSHROOMS):
    b.c.sent.clear(); b.link.msgs.clear()
    talk(b, obj(inst), 65913)
    first = (names(b), plays(b), ops(b))
    ret(b, 65913, scene, [])
    o = ops(b)
    held = 'EventFinish' not in names(b)
    answer(b, entry=entry(65913, 255 if i == 3 else 1, counters={'UI8AL': i + 1} if i < 3 else {}))
    seen.append((first, o, held, names(b)))
check('65913: each of the four objects: click -> EventStart + EventPlay of its scene, nothing sent to the rules yet',
      all(f == (['EventStart', 'EventPlay'], [MUSHROOMS[i][2]], []) for i, (f, _, _, _) in enumerate(seen)), [s[0] for s in seen])
check('65913: the scene return sends exactly one quest-op interact {eobj, instance} per object, four different instances',
      all(len(o) == 1 and o[0]['op'] == 'interact' and o[0]['questId'] == 65913 and o[0]['seq'] == 1 and (o[0]['eobj'], o[0]['instance']) == MUSHROOMS[i][:2]
          for i, (_, o, _, _) in enumerate(seen)) and len({s[1][0]['instance'] for s in seen}) == 4, [s[1] for s in seen])
check('65913: the EventFinish waits for the rules answer; then exactly one EventFinish and the UpdateQuest',
      all(held and n.count('EventFinish') == 1 and 'UpdateQuest' in n for _, _, held, n in seen), [s[3] for s in seen])
check('65913: after the fourth object the mirror is on the report step', b.evmirror.active[65913]['seq'] == 255 and not b.evflow.open)

b = bridge(148, active=[(65913, 1)], completed=[65912])
talk(b, obj(MUSHROOMS[0][1]), 65913); ret(b, 65913, MUSHROOMS[0][2], [])
answer(b, accepted=False, reason='already-credited')
fin = [p for n, _, p, _ in b.c.sent if n == 'EventFinish']
check('a refused interact ends the event (one EventFinish, result 0), the quest is not changed and no second op is sent',
      len(fin) == 1 and fin[0] == ep.event_finish(65913, 1, 0, 0)[1] and len(ops(b)) == 1 and b.evmirror.active[65913]['seq'] == 1 and not b.evflow.open)
b = bridge(148, active=[(65913, 1)], completed=[65912])
talk(b, obj(MUSHROOMS[1][1], 0), 65913)
check('an unexpected target type byte still resolves by the instance id and is named in the log', plays(b) == [MUSHROOMS[1][2]] and any('target type 0' in x for x in b.logs), b.logs)
b = bridge(148, active=[(65913, 1)], completed=[65912])
talk(b, obj(3687684), 65913)                       # 2000689, an object of 65915
check('an object that is not a target of the current step: started and finished, no scene, no op',
      names(b) == ['EventStart', 'EventFinish'] and not ops(b) and any('no interaction for this object at seq 1' in x for x in b.logs))
b = bridge(148, completed=[65912])
talk(b, obj(MUSHROOMS[0][1]), 65913)
check('the quest is not active: started and finished', names(b) == ['EventStart', 'EventFinish'] and not ops(b) and any('quest is not active' in x for x in b.logs))
b = bridge(148, active=[(65913, 1)], completed=[65912])
talk(b, obj(MUSHROOMS[0][1]), 0x50011)
b2 = None
env(SCENES_NEW='1', QUEST_TRIAL=TRIAL_IDS)
b2 = bridge(148, active=[(65913, 1)], completed=[65912])
talk(b2, obj(MUSHROOMS[0][1]), 0x50011)
env(SCENES_NEW='1', QUEST_TRIAL=TRIAL_IDS, QUEST_EOBJ='1')
check('a non-quest handler on an event object is answered exactly as without the switch', [x[:3] for x in b.c.sent] == [x[:3] for x in b2.c.sent] and not ops(b))
b = bridge(148, completed=[65912])
iss = NPC[148][1000435]
talk(b, obj(iss['instanceId']), 65913)
s = b.evflow.open.get(65913)
check('an NPC target is still resolved as the NPC (accept offer of 65913 plays)', s is not None and s.ctx.get('base') == 1000435 and s.ctx.get('eobj') is None and plays(b) == [0])
ret(b, 65913, 0, [1, 0, 0])
check('and its accept is the ordinary quest-op accept (not rewritten)', [o['op'] for o in ops(b)] == ['accept'] and 'eobj' not in ops(b)[0])

# 65915: a non-completing object plays and sends nothing; the completing one sends interact
env(SCENES_NEW='1', QUEST_TRIAL=TRIAL_IDS, QUEST_EOBJ='1')
b = bridge(148, active=[(65915, 2)], completed=[65913])
talk(b, obj(3687683), 65915)                       # 2000688: plan [4], completesStep false
p1 = plays(b); ret(b, 65915, 4, [])
check('65915 seq 2: the non-completing object 2000688 plays its scene and ends with no rules op', p1 == [4] and not ops(b) and names(b)[-1] == 'EventFinish' and not b.evflow.open)
talk(b, obj(3687684), 65915); ret(b, 65915, 3, [])
check('65915 seq 2: the completing object 2000689 sends interact with its instance',
      [(o['op'], o['eobj'], o['instance']) for o in ops(b)] == [('interact', 2000689, 3687684)])

# fallback: an object that is in no placement table, named only by the step's Level row
b = bridge(134, active=[(66079, 1)], completed=[65999])
b.evflow.table.doc = dict(b.evflow.table.doc, eobjs=[])
got = stn.resolve_eobj(b.evflow, obj(TABLET))
check('an object missing from the placement table resolves through the current step\'s targetEobj Level row (65981 shape)',
      got is not None and got[0] == 'eobj' and got[1]['eobjBaseId'] == 2001582 and 'targetEobj Level row' in got[1]['resolvedBy'])
check('an id that is neither a placement nor a step Level row does not resolve', stn.resolve_eobj(b.evflow, obj(1234567)) is None)

# an EObj this front spawned itself (OF_NPC_SPAWN + OF_NPC_EOBJ, the existing batch) takes the same route
env(SCENES_NEW='1', QUEST_TRIAL=TRIAL_IDS, QUEST_EOBJ='1')
b = bridge(148, active=[(65913, 1)], completed=[65912])
o0 = EOBJ[148][MUSHROOMS[0][1]]
b.evflow.table.spawned[0x41000001] = ('eobj', o0)
talk(b, 0x41000001, 65913); ret(b, 65913, MUSHROOMS[0][2], [])
check('a server-spawned quest object (entity id target) is routed the same way', [(o['op'], o['eobj'], o['instance']) for o in ops(b)] == [('interact',) + MUSHROOMS[0][:2]])

# the objects-only spawn sub-switch (in case the client does not draw quest objects)
env(SCENES_NEW='1', QUEST_TRIAL=TRIAL_IDS, QUEST_EOBJ='1', QUEST_EOBJ_SPAWN='1')
b = bridge(148, active=[(65913, 1), (65915, 1)], completed=[65912])
b.c.sent.clear(); b.logs.clear()
b._events_spawn()
check('object spawn runs once per object: a second call sends nothing', not b.c.sent)
b = object.__new__(bf.BridgeConn)
b.c = FakeConn(); b.lock = threading.RLock(); b.logs = []; b.L = b.logs.append
b.link = FakeLink(); b.a = argparse.Namespace(territory=148, e3_load=set(), e3_move=False)
b.free = list(range(1, 200)); b.next_id = 0x40000001; b.pos = (0.0, 0.0, 0.0); b.rot = 0.5
b.in_world = True; b.zoning = False; b.evflow = None; b.evmirror = None; b.player = 0x10000005; b.actors = {}; b.models = {}
b.send = lambda name, payload, src=None: b.c.sent.append((name, None, bytes(payload), src))
b.r_quest_state(dict(type='quest-state', active=[entry(65913, 1), entry(65915, 1, slot=1)], completed=[65912], attuned=[], level=10, jobId=3))
sp = [x for x in b.c.sent if x[0] == 'ObjectSpawn']
want = sorted([m[1] for m in MUSHROOMS] + [3687683])           # the four 65913 objects and the one object of 65915 seq 1
check('OF_QUEST_EOBJ_SPAWN: one ObjectSpawn per current-step object of the active allow-listed quests (4 + 1), no NPC batch',
      sorted(struct.unpack_from('<I', x[2], 0xc)[0] for x in sp) == want and 'NpcSpawn' not in [x[0] for x in b.c.sent], [x[0] for x in b.c.sent])
check('spawned objects: kind EventObj, byte 2 = 0 (INFERRED selectable), event id = quest id, layout id = instance, position of the client-layout row',
      all(x[2][1] == ep.OBJECT_KIND['EventObj'] and x[2][2] == 0 and struct.unpack_from('<I', x[2], 0x10)[0] in (65913, 65915)
          and struct.unpack_from('<3f', x[2], 0x34) == tuple(struct.unpack('<3f', struct.pack('<3f', *EOBJ[148][struct.unpack_from('<I', x[2], 0xc)[0]]['position'])))
          and struct.unpack_from('<I', x[2], 4)[0] == EOBJ[148][struct.unpack_from('<I', x[2], 0xc)[0]]['eobjBaseId'] for x in sp))
aid = b.evflow.table.entity_of[('eobj', MUSHROOMS[0][1])]
b.c.sent.clear(); b.link.msgs.clear()
talk(b, aid, 65913); ret(b, 65913, MUSHROOMS[0][2], [])
check('a click on a spawned object (entity id target, type 0) sends the same interact op', [(o['op'], o['eobj'], o['instance']) for o in ops(b)] == [('interact',) + MUSHROOMS[0][:2]])
answer(b, entry=entry(65915, 2, slot=1))            # 65915 moves to seq 2: its seq-2 objects appear, the others are not repeated
sp2 = [struct.unpack_from('<I', x[2], 0xc)[0] for x in b.c.sent if x[0] == 'ObjectSpawn']
check('after a quest step change only the objects of the new step that are not there yet are spawned', sp2 == [3687684], sp2)
env(SCENES_NEW='1', QUEST_TRIAL=TRIAL_IDS, QUEST_EOBJ='1', QUEST_EOBJ_SPAWN='1', QUEST_EOBJ_SPAWN_HANDLER='0')
b = bridge(148, active=[(65913, 1)], completed=[65912])
b.evflow.table.entity_of.clear(); b.evflow.table.spawned.clear(); b.c.sent.clear()
b._events_spawn()
check('OF_QUEST_EOBJ_SPAWN_HANDLER=0 sends event id 0', [struct.unpack_from('<I', x[2], 0x10)[0] for x in b.c.sent if x[0] == 'ObjectSpawn'] == [0] * 4)
env(SCENES_NEW='1', QUEST_TRIAL=TRIAL_IDS, QUEST_EOBJ_SPAWN='1')
b = bridge(148, active=[(65913, 1)], completed=[65912])
b._events_spawn()
check('the spawn sub-switch without OF_QUEST_EOBJ spawns nothing', 'ObjectSpawn' not in [x[0] for x in b.c.sent])

# ---------------------------------------------------------------------------------------------- quest-battle prompt: 66079
env(SCENES_NEW='1', QUEST_EOBJ='1')
b = bridge(134, active=[(66079, 1)], completed=[65999])
talk(b, obj(TABLET), 66079)
check('66079 object without OF_QUEST_BATTLE: the prompt is not played (started and finished), nothing sent',
      names(b) == ['EventStart', 'EventFinish'] and not ops(b) and any('quest-battle prompt needs OF_QUEST_BATTLE' in x for x in b.logs))
env(SCENES_NEW='1', QUEST_BATTLE='prompt')
b = bridge(134, active=[(66079, 1)], completed=[65999])
talk(b, obj(TABLET), 66079)
env(SCENES_NEW='1')
bo = bridge(134, active=[(66079, 1)], completed=[65999])
talk(bo, obj(TABLET), 66079)
check('OF_QUEST_BATTLE without OF_QUEST_EOBJ: the object click is answered as today (the click route is the EObj switch)', [x[:3] for x in b.c.sent] == [x[:3] for x in bo.c.sent])

env(SCENES_NEW='1', QUEST_EOBJ='1', QUEST_BATTLE='prompt', QUEST_EOBJ_CAST='3')
b = bridge(134, active=[(66079, 1)], completed=[65999])
talk(b, obj(TABLET), 66079)
check('66079: click -> EventStart + EventPlay scene 3 (the prompt; never behind a cast bar)', names(b) == ['EventStart', 'EventPlay'] and plays(b) == [3])
ret(b, 66079, 3, [1])
o = ops(b)
check('66079: Yes ([1]) sends exactly one quest-op battle-enter {questBattleId 35, eobj 2001582, instance 4081044} and holds the EventFinish',
      len(o) == 1 and (o[0]['op'], o[0]['questBattleId'], o[0]['eobj'], o[0]['instance'], o[0]['seq']) == ('battle-enter', 35, 2001582, TABLET, 1)
      and 'EventFinish' not in names(b), o)
answer(b, accepted=False, reason='quest-battle-entry-not-served')
fin = [p for n, _, p, _ in b.c.sent if n == 'EventFinish']
check('66079 prompt mode: the host refusal ends the event with result 0; quest still at seq 1; no travel request, no second message',
      len(fin) == 1 and fin[0] == ep.event_finish(66079, 1, 0, 0)[1] and b.evmirror.active[66079]['seq'] == 1 and len(ops(b)) == 1 and not b.evflow.open
      and any('refused: quest-battle-entry-not-served' in x for x in b.logs))
for label, params in (('No ([0])', [0]), ('an empty return', [])):
    b = bridge(134, active=[(66079, 1)], completed=[65999])
    talk(b, obj(TABLET), 66079); ret(b, 66079, 3, params)
    check('66079: %s ends the event with no rules message' % label, not ops(b) and names(b) == ['EventStart', 'EventPlay', 'EventFinish'] and not b.evflow.open)
b = bridge(134, active=[(66079, 1)], completed=[65999])
talk(b, obj(TABLET), 66079); ret(b, 66079, 3, [1], status=0x35)
check('66079: a return with a non-zero status (client aborted) sends nothing', not ops(b) and names(b)[-1] == 'EventFinish')
env(SCENES_NEW='1', QUEST_EOBJ='1', QUEST_BATTLE='aid-win')
b = bridge(134, active=[(66079, 1)], completed=[65999])
talk(b, obj(TABLET), 66079); ret(b, 66079, 3, [1])
answer(b, entry=entry(66079, 255))
check('66079 aid-win: the accepted answer (entry at seq 255) releases one EventFinish and the UpdateQuest; mirror on the report step',
      names(b).count('EventFinish') == 1 and 'UpdateQuest' in names(b) and b.evmirror.active[66079]['seq'] == 255 and len(ops(b)) == 1)
env(SCENES_NEW='1', QUEST_EOBJ='1', QUEST_BATTLE='aid-win', QUEST_EVENT_ENEMIES='1', QUEST_EMOTE='1')
some = next(x for x in others if any(i.get('startsQuestBattle') and i['actorId'] > 2000000 for st in x['steps'] for i in st.get('interactions', [])))
st = next(st for st in some['steps'] if any(i.get('startsQuestBattle') and i['actorId'] > 2000000 for i in st.get('interactions', [])))
it = next(i for i in st['interactions'] if i.get('startsQuestBattle') and i['actorId'] > 2000000)
row = next((e.get('levelRow') for e in st.get('targetEobj', []) if e['eobjId'] == it['actorId'] and e.get('levelRow')), None)
if row is not None:
    terr = next(e['territoryId'] for e in st['targetEobj'] if e['eobjId'] == it['actorId'])
    if os.path.isfile(os.path.join(bf.DATA, 'npcs', '%d.json' % terr)):
        b = bridge(terr, active=[(some['questId'], st['seq'])], level=60)
        talk(b, obj(row), some['questId'])
        check('a quest-battle prompt of a quest that is NOT on the allow-list (%d) is never played, whatever the switches' % some['questId'],
              'EventPlay' not in names(b) and not ops(b) and names(b)[-1] == 'EventFinish', names(b))

# ---------------------------------------------------------------------------------------------- cast bar (INFERRED packet)
env(SCENES_NEW='1', QUEST_TRIAL=TRIAL_IDS, QUEST_EOBJ='1', QUEST_EOBJ_CAST='3')
b = bridge(148, active=[(65913, 1)], completed=[65912])
b.evflow.station_front = None                      # no timer: the check drives cast_finish itself
talk(b, obj(MUSHROOMS[0][1]), 65913)
ac = [p for n, _, p, _ in b.c.sent if n == 'ActorControl']
s = b.evflow.open.get(65913)
check('cast switch: click -> EventStart + ActorControl category %d {1, EventAction row 1 (EVENT_ACTION_SEARCH of 65913), %#x}; no scene yet'
      % (stn.CAST_CATEGORY, stn.CAST_START_PARAM),
      names(b) == ['EventStart', 'ActorControl'] and ac[0] == e3.p_actor_control(3, 1, 1, 0x4000004E) and len(ac[0]) == 24 and s.waiting == 'cast'
      and PILOT[65913]['eventActions'] == {'EVENT_ACTION_SEARCH': 1})
step = stn.cast_finish(b.evflow, s)
b._events_apply(step)
ac = [p for n, _, p, _ in b.c.sent if n == 'ActorControl']
check('cast end: ActorControl {0, row}, then the object\'s EventPlay; a second cast_finish does nothing',
      names(b) == ['EventStart', 'ActorControl', 'ActorControl', 'EventPlay'] and ac[1] == e3.p_actor_control(3, 0, 1) and plays(b) == [MUSHROOMS[0][2]]
      and stn.cast_finish(b.evflow, s) is None)
ret(b, 65913, MUSHROOMS[0][2], [])
check('cast: the scene return sends the same interact op', [(o['op'], o['eobj'], o['instance']) for o in ops(b)] == [('interact',) + MUSHROOMS[0][:2]])
env(SCENES_NEW='1', QUEST_TRIAL=TRIAL_IDS, QUEST_EOBJ='1', QUEST_EOBJ_CAST='2:16')
b = bridge(148, active=[(65913, 1)], completed=[65912])
b.evflow.station_front = None
talk(b, obj(MUSHROOMS[0][1]), 65913)
check('cast switch with an explicit row (2:16) uses that EventAction row', [p for n, _, p, _ in b.c.sent if n == 'ActorControl'] == [e3.p_actor_control(3, 1, 16, 0x4000004E)])
talk(b, obj(MUSHROOMS[1][1]), 65913)
check('a second click during the cast closes the first event (one EventFinish) and starts again; the old cast can no longer play a scene',
      names(b).count('EventFinish') == 1 and names(b).count('EventStart') == 2 and len(b.evflow.open) == 1)
env(SCENES_NEW='1', QUEST_TRIAL=TRIAL_IDS, QUEST_EOBJ='1', QUEST_EOBJ_CAST='3')
b = bridge(141, active=[(69389, 1)], completed=[65866])
talk(b, obj(4164999), 69389)                       # 2001740: 69389 has no EVENT_ACTION define -> no cast is invented
check('a quest without an EventAction define gets no cast bar (never guessed): the scene plays at once', names(b) == ['EventStart', 'EventPlay'] and plays(b) == [2])
env(SCENES_NEW='1', QUEST_TRIAL=TRIAL_IDS, QUEST_EOBJ='1', QUEST_EOBJ_CAST='0.05')
b = bridge(148, active=[(65913, 1)], completed=[65912])
check('the bridge attaches itself for the cast timer only while a switch is on', b.evflow.station_front is b)
talk(b, obj(MUSHROOMS[2][1]), 65913)
before = names(b)
for _ in range(60):
    if 'EventPlay' in names(b):
        break
    time.sleep(0.05)
check('real timer: after the cast time the scene is played through the bridge', before == ['EventStart', 'ActorControl'] and names(b) == ['EventStart', 'ActorControl', 'ActorControl', 'EventPlay'])
b = bridge(148, active=[(65913, 1)], completed=[65912])
talk(b, obj(MUSHROOMS[2][1]), 65913)
b._events_reset()                                   # zone change before the timer fires
time.sleep(0.3)
check('a cast timer that fires after the flow is gone sends nothing', names(b) == ['EventStart', 'ActorControl'])

# ---------------------------------------------------------------------------------------------- emote
env(SCENES_NEW='1', QUEST_EMOTE='1')
b = bridge(152, active=[(69393, 1)], completed=[66251], level=21)
ami = NPC[152][1000563]
b._e19_trigger(emote_ct(11, obj(ami['instanceId'])))
em = [m for m in b.link.msgs if m.get('type') == 'emote']
check('emote at a client-placed NPC: the rules message names the ENpcBase id as a string (QuestHost.OnEmote parses it); the echo is unchanged',
      em == [dict(type='emote', emote=11, target='1000563')] and names(b) == ['ActorControlTarget'] and any('ENpcBase 1000563' in x for x in b.logs), em)
b._e19_trigger(emote_ct(11, ami['instanceId']))
check('the same instance id without the type byte still maps', [m for m in b.link.msgs if m.get('type') == 'emote'][-1]['target'] == '1000563')
b._e19_trigger(emote_ct(11, 0)); b._e19_trigger(emote_ct(11, obj(424242)))
check('no target / an unknown target: target None as before', [m['target'] for m in b.link.msgs if m.get('type') == 'emote'][-2:] == [None, None])
b.actors['m152.7'] = dict(id=0x40000099)
b._e19_trigger(emote_ct(11, 0x40000099))
check('a rules-side actor keeps its rules id', [m for m in b.link.msgs if m.get('type') == 'emote'][-1]['target'] == 'm152.7')
b.c.sent.clear()
b.r_quest_update(dict(type='quest-update', entry=entry(69393, 1, counters={'UI8AL': 1})))
check('the host\'s quest-update after an emote credit reaches the client as UpdateQuest', names(b).count('UpdateQuest') == 1, names(b))
env(SCENES_NEW='1')
b = bridge(152, active=[(69393, 1)], completed=[66251], level=21)
b._e19_trigger(emote_ct(11, obj(ami['instanceId'])))
check('without OF_QUEST_EMOTE the same emote names no target (today\'s behaviour)', [m for m in b.link.msgs if m.get('type') == 'emote'] == [dict(type='emote', emote=11, target=None)])

# Live3 F87531/F88143: only the first /dance also produced event 994.
# The rules own distinct-target credit. No Talk was recorded at the report marker.
env(SCENES_NEW='1', QUEST_EMOTE='1', QUEST_VARS='1')
b = bridge(152, active=[(69393, 1)], completed=[66251], level=21)
first_dance = bytes.fromhex('f40100000b00000000000000000000000000000070020000907e110001000000')
for i, npc in enumerate((1000576, 1000563, 1000587), 1):
    target = obj(NPC[152][npc]['instanceId'])
    b._e19_trigger(first_dance if i == 1 else emote_ct(11, target))
    check('69393 dance %d names its actual target' % i, b.link.msgs[-1] == dict(type='emote', emote=11, target=str(npc)))
    if i == 1:
        b._events_client(994, bytes.fromhex('907e110001000000110f01000b000000'))
        check('69393 first dance event closes without a second operation',
              names(b).count('EventFinish') == 1 and not ops(b) and not b.evflow.open, names(b))
    update = entry(69393, 1, counters={'UI8AL': i}) if i < 3 else entry(69393, 255)
    update['vars'] = list(evf.quest_vars(update['counters']))
    b.r_quest_update(dict(type='quest-update', entry=update))
    check('69393 update %d does not invent a report' % i, names(b).count('UpdateQuest') == i and not ops(b))
    if i == 1:
        b._e19_trigger(first_dance)
        check('69393 repeated dance cannot locally advance without rules credit',
              names(b).count('UpdateQuest') == 1 and b.evmirror.active[69393]['seq'] == 1)
check('69393 report-ready with no Talk does not submit a reward',
      b.evmirror.active[69393]['seq'] == 255 and not ops(b) and not b.evflow.open)
# Counterfactual: simulate the missing Talk, not a credit from selection alone.
talk(b, obj(4250366), 69393)
check('69393 synthetic Talk to 1006674 offers scene 11 first', plays(b) == [11] and not ops(b))
ret(b, 69393, 11, [1])
check('69393 synthetic scene acceptance produces exactly one report',
      [(o['op'], o['questId'], o['npc']) for o in ops(b)] == [('complete', 69393, 1006674)])
answer(b, cleared=True, completeFlag=True)
check('69393 report closes after the rules acknowledge it', not b.evflow.open and names(b).count('EventFinish') == 2)
os.environ.pop('OF_QUEST_VARS', None)

# Live3 F23203 used Talk with the quest handler. The timer is driven by the test.
env(SCENES_NEW='1', QUEST_TRIAL='66003', QUEST_EOBJ='1', QUEST_EOBJ_CAST='3', QUEST_VARS='1')
b = bridge(134, active=[(66003, 2)], completed=[66002], level=7)
b.evflow.station_front = None
b._events_client(766, bytes.fromhex('b2f43b0001000000d301010000000000'))
stale = b.evflow.open[66003]
talk(b, obj(3929266), 66003)
check('66003 a second click replaces the cast; a late timer cannot submit or play',
      stn.cast_finish(b.evflow, stale) is None and not ops(b) and not plays(b))
counts = {}
for i, flag in enumerate(('UI8AL', 'UI8BH', 'UI8BL')):
    if i:
        talk(b, obj(3929266 + i), 66003)
    current = b.evflow.open[66003]
    check('66003 item %d waits for the cast before a scene' % i,
          current.waiting == 'cast' and names(b)[-1] == 'ActorControl' and len(ops(b)) == i)
    b._events_apply(stn.cast_finish(b.evflow, current))
    check('66003 item %d finishes the cast once' % i,
          plays(b)[-1] == 2 + i and stn.cast_finish(b.evflow, current) is None)
    ret(b, 66003, 2 + i, [0, 0])
    op = ops(b)[-1]
    check('66003 item %d matched actual object and placement' % i,
          (op['op'], op['eobj'], op['instance']) == ('interact', 2001237 + i, 3929266 + i))
    counts[flag] = 1
    counts['UI8AH'] = counts['UI8CH'] = i + 1
    if i == 2:
        counts = {'UI8BH': 3}  # QuestVars.Checks 4/11: clear the step flags at report
    update = entry(66003, 2 if i < 2 else 255, counters=dict(counts))
    update['vars'] = list(evf.quest_vars(counts))
    answer(b, entry=update)
    if i < 2:
        start = len(names(b))
        talk(b, obj(3929266 + i), 66003)
        check('66003 credited object %d closes without a new cast, scene or operation' % i,
              names(b)[start:] == ['EventStart', 'EventFinish'] and len(ops(b)) == i + 1, names(b)[start:])
check('66003 three distinct objects, one interaction each, report ready',
      len(ops(b)) == 3 and plays(b) == [2, 3, 4] and b.evmirror.active[66003]['seq'] == 255 and not b.evflow.open)
os.environ.pop('OF_QUEST_VARS', None)

# ---------------------------------------------------------------------------------------------- event enemies on the front
env(SCENES_NEW='1', QUEST_TRIAL=TRIAL_IDS, QUEST_EVENT_ENEMIES='1')
k = PILOT[65938]['eventEnemies'][0]
msg = dict(kind='enemy', x=k['position'][0], y=k['position'][1], z=k['position'][2], name=k['name'], hp=300, hpMax=300, level=10, bnpcBase=k['bnpcBaseId'], bnpcName=k['bnpcNameId'])
b = bridge(134, active=[(65938, 1)], completed=[65933])
b.r_spawn(dict(msg, id='qq65938.1.%d.1' % k['levelRow']))
b2 = bridge(134, active=[(65938, 1)], completed=[65933])
b2.r_spawn(dict(msg, id='m134.5'))
sp = [x for x in b.c.sent if x[0] == 'NpcSpawn']
check('a K1 event enemy (rules id qq<quest>.<seq>.<Level row>.<n>) arrives on the ordinary enemy lane: one NpcSpawn, byte-identical to an ambient monster '
      'with the same fields (BNpcName %d shown by the client from its own sheet)' % k['bnpcNameId'],
      len(sp) == 1 and [x[2] for x in sp] == [x[2] for x in b2.c.sent if x[0] == 'NpcSpawn']
      and any('SPAWN enemy qq65938.1.%d.1' % k['levelRow'] in x and 'BNpcName %d' % k['bnpcNameId'] in x for x in b.logs), b.logs)
b.c.sent.clear()
b.r_quest_update(dict(type='quest-update', entry=entry(65938, 255)))
check('the credit: the host\'s quest-update moves the mirror to the report step and sends UpdateQuest', names(b).count('UpdateQuest') == 1 and b.evmirror.active[65938]['seq'] == 255, names(b))
b = bridge(134, active=[(65938, 1)], completed=[65933])
talk(b, obj(3927161), 65938)
check('65938 seq 1 objects need their own switch: without OF_QUEST_EOBJ a click is answered as today', names(b) == ['EventStart', 'EventFinish'] and not ops(b))

# ---------------------------------------------------------------------------------------------- hooks never break the flow
env(SCENES_NEW='1', QUEST_TRIAL=TRIAL_IDS, QUEST_EOBJ='1')
b = bridge(148, active=[(65913, 1)], completed=[65912])
keep = stn.pick_interaction
stn.pick_interaction = lambda *a, **k: 1 / 0
try:
    talk(b, obj(MUSHROOMS[0][1]), 65913)
finally:
    stn.pick_interaction = keep
check('an exception inside the object route ends the event (EventFinish) instead of leaving it open',
      names(b) == ['EventStart', 'EventFinish'] and not b.evflow.open and any('flow error' in x for x in b.logs))
env(SCENES_NEW='1', QUEST_EMOTE='1')
b = bridge(152, active=[(69393, 1)], completed=[66251], level=21)
b.evflow.table.resolve_target = lambda t: 1 / 0
b._e19_trigger(emote_ct(11, obj(ami['instanceId'])))
check('an exception inside the emote mapping falls back to the old target and is logged',
      [m for m in b.link.msgs if m.get('type') == 'emote'] == [dict(type='emote', emote=11, target=None)] and any('emote target error' in x for x in b.logs))

env()
check('playable.json is byte-identical after all checks', sha(PLAYABLE_PATH) == HASH_BEFORE)
print('station_flow checks: %d/%d' % (sum(R), len(R)))
sys.exit(0 if all(R) else 1)
