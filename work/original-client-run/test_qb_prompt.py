"""E28 qb-entry-ct9003 engineering checks of qb_prompt.py and its bridge_front / event_flow hooks (switch OF_QB_PROMPT=1, default off; spec
work/e28/specs/qb-entry-ct9003.md section 7). No sockets, no client, no rules host: bridge_front.BridgeConn methods run on a fake connection
(the test_station_flow.py harness), the client's packets are the live3 bytes or synthetic, the rules answers are synthetic.
Nothing here proves client behaviour: whether the reply opens the Yes/No window is OPEN (work/e28/live-checklist.md).
Run: work/original-client-study/venv/Scripts/python.exe -B test_qb_prompt.py"""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
for k in ('OF_QB_PROMPT', 'OF_QB_PROMPT_WIRE', 'OF_DUTY', 'OF_QB_WIRE'):
    os.environ.pop(k, None)
import argparse      # noqa: E402
import threading     # noqa: E402
import types         # noqa: E402
import bridge_front as bf         # noqa: E402
import event_flow as evf          # noqa: E402
import event_packets as ep        # noqa: E402
import e3_exp as e3               # noqa: E402
import station_flow as stn        # noqa: E402
import qb_prompt as qbp                     # noqa: E402
import duty_director as ddr                 # noqa: E402

R = []


def check(name, ok, info=''):
    R.append(bool(ok))
    print(('PASS ' if ok else 'FAIL ') + name + ((' :: ' + str(info)) if info and not ok else ''))


LANE = ('OF_QB18_TRIAL','OF_CITY_FLIGHT','OF_CITY_FLIGHT_CONFIRM','OF_DUTY_PRAETORIUM_TRIAL', 'OF_DUTY_ULTIMA_TRIAL', 'OF_DUTY_CASTRUM_TRIAL', 'OF_QB5060', 'OF_QB5061', 'OF_WORKSHOP_TRIAL', 'OF_ROOM_WARP', 'OF_QUEST_RANGE', 'OF_QUEST_RANGE_FALLBACK', 'OF_QUEST_VARS_SEED', 'OF_QUEST_VARS_COMPLETE', 'OF_DUTY_TITAN_TRIAL', 'OF_SPARK_REPORT', 'OF_DUTY_GARUDA_TRIAL', 'OF_DUTY_VIGIL_TRIAL', 'OF_DUTY_BRAY_TRIAL', 'OF_DUTY_COMBAT', 'OF_QUEST_REPORT_TRADE', 'OF_EVENT_ABORT', 'OF_QUEST_TRADE_MULTI', 'OF_QB11', 'OF_QB12', 'OF_QB14', 'OF_QB35', 'OF_QB38', 'OF_QB39', 'OF_QB44', 'OF_QB60', 'OF_QB61', 'OF_QB62', 'OF_QB63', 'OF_QB64', 'OF_NO_TRAVEL', 'OF_QB86', 'OF_QUEST_EOBJ', 'OF_QUEST_EOBJ_CAST', 'OF_QUEST_EOBJ_SPAWN', 'OF_QUEST_EOBJ_SPAWN_HANDLER', 'OF_QUEST_EOBJ_CARRIER', 'OF_QUEST_BATTLE',
        'OF_QUEST_EVENT_ENEMIES', 'OF_QUEST_EMOTE', 'OF_QUEST_TRIAL', 'OF_SCENES_NEW', 'OF_QUEST_ALLOW_HANDOVER',
        'OF_QB_PROMPT', 'OF_QB_PROMPT_WIRE', 'OF_DUTY', 'OF_QB_WIRE', 'OF_QB_BIND', 'OF_DUTY_WIRE',
        'OF_OPENING', 'OF_QUEST_INTRO', 'OF_QUEST_SCENE_FLAGS', 'OF_QUEST_VARS', 'OF_QUEST_CUTSCENE_FLAGS')
for k in LANE + ('OF_SCENE_PROBE', 'OF_QUEST_INTRO', 'OF_OPENING', 'OF_NPC_SPAWN', 'OF_NPC_EOBJ', 'OF_EVENTS', 'OF_TRAVEL', 'OF_QUEST_CUTSCENE_FLAGS',
                 'OF_QUEST_RANGE', 'OF_ROOM_WARP', 'OF_QUEST_SCENE_FLAGS', 'OF_OPENING_EXIT', 'OF_QUEST_VARS'):
    os.environ.pop(k, None)


def env(**kw):
    """Set exactly these switches (keys without the OF_ prefix); everything else of this lane is cleared."""
    for k in LANE:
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


def bridge(territory, active=(), completed=(), level=10, keep_entry=False):
    b = object.__new__(bf.BridgeConn)
    b.c = FakeConn(); b.lock = threading.Lock(); b.logs = []; b.L = b.logs.append   # a plain Lock as in BridgeConn: a hook that takes it twice deadlocks here too
    b.link = FakeLink(); b.a = argparse.Namespace(territory=territory, e3_load=set(), e3_move=False)
    b.free = list(range(1, 200)); b.next_id = 0x40000001; b.pos = (0.0, 0.0, 0.0); b.rot = 0.5
    b.in_world = True; b.zoning = False; b.evflow = None; b.evmirror = None; b.player = 0x10000005
    b.actors = {}; b.models = {}
    b.send = lambda name, payload, src=None: b.c.sent.append((name, None, bytes(payload), src))
    b.r_quest_state(dict(type='quest-state', active=[entry(q, s, slot=i) for i, (q, s) in enumerate(active)], completed=list(completed), attuned=[],
                         level=level, jobId=3))
    b.build_logs = list(b.logs)
    if keep_entry:
        return b
    b.c.sent.clear(); b.link.msgs.clear(); b.logs.clear()
    return b


def entry(quest, seq, slot=0, counters=None):
    return dict(slot=slot, quest=quest, seq=seq, flags=0, acceptJob=3, vars=list(evf.quest_vars(counters)) if counters else [0] * 6, counters=counters or {})


def names(b):
    """Packet names in order; the Conditions release that follows every EventFinish (E15) is left out."""
    return [x[0] for x in b.c.sent if x[0] != 'Conditions']


def talk(b, target, handler):
    b._events_client(766, struct.pack('<QII', target, handler, 0))


def ret(b, handler, scene, params, status=0):
    op = next(code for capacity,code,_ in ep.EVENT_RETURN if len(params) <= capacity)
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


def obj(instance, typ=1):
    return (typ << 32) | instance


TABLET = 4081044                      # 66079 seq 1 object (npcs/134.json), base 2001582
PLAYABLE = {q['questId']: q for q in evf.load_json(os.path.join(bf.DATA, 'quests', 'playable.json'))['quests']}


qbp.TIMERS = False
CLOCK = [1000.0]
qbp.CLOCK = lambda: CLOCK[0]

LIVE_CT = bytes.fromhex('2b230000' '00000000' '0a000000' '23000000' '01000000' '00000000' '0000000000000000')   # F54781-F54782 (32 B)


def ct(slot=0, kind=10, qb=35, p4=1, cmd=qbp.CMD):
    return struct.pack('<H2x5IQ', cmd, slot, kind, qb, p4, 0, 0)


def client_ct(b, p):
    """The CT branch of BridgeConn.on_client_ipc (the qb_prompt hook first), without the zone_c base class."""
    if bf.qbp is not None and bf.qbp.on_client_trigger(b, p):
        return True
    return False


def acs925(b):
    return [p for n, o, p, _ in b.c.sent if n == 'ActorControlSelf' and struct.unpack_from('<H', p, 0)[0] == 925]


def qops(b, op):
    return [m for m in b.link.msgs if m.get('type') == 'quest-op' and m.get('op') == op]


def check_answer(b, accepted=True, reason=None):
    q = qops(b, 'battle-check')[-1]
    b.r_quest_result(dict(type='quest-result', ctx=q['ctx'], op='battle-check', questId=q['questId'], accepted=accepted, reason=reason, slot=0,
                          entry=None, cleared=False, completeFlag=False, reward=None, updated=[]))
    return q


def prompt_bridge(**kw):
    env(**dict(dict(SCENES_NEW='1', QUEST_EOBJ='1', QUEST_BATTLE='aid-win', QB_PROMPT='1'), **kw))
    b = bridge(134, active=[(66079, 1)], completed=[65999])
    talk(b, obj(TABLET), 66079)
    return b


# ============================================================================================== 0. switches and decode
for v, want in ((None, False), ('0', False), ('yes', False), ('1', True)):
    env(QB_PROMPT=v)
    check('on(): OF_QB_PROMPT=%r -> %s' % (v, want), qbp.on() == want)
env(QB_PROMPT='1', QB_PROMPT_WIRE=' reply=IPC748 , dialog=0,bogus, yes=ct823')
t = qbp.tokens()
check('tokens: read per call, lower-cased, unknown words kept for one log line', t['reply'] == 'ipc748' and t['dialog'] == '0' and t['yes'] == 'ct823'
      and t['refuse'] == 'dialog' and t['_unknown'] == ['bogus'], t)
check('live payload L2 decodes to slot 0, kind 10, qb 35, p4 1', qbp.decode(LIVE_CT) == (0x232B, 0, 10, 35, 1, 0))
for e, want in ((dict(QB_PROMPT='1'), False), (dict(QB_PROMPT='1', QUEST_BATTLE='instance'), False), (dict(QB_PROMPT='1', DUTY='1'), False),
                (dict(QUEST_BATTLE='instance', DUTY='1'), False), (dict(QB_PROMPT='1', QUEST_BATTLE='instance', DUTY='1'), True)):
    env(**e)
    check('capability_on() with %s -> %s (and the quest-battle token in served_capabilities() the same)' % (sorted(e), want),
          qbp.capability_on() == want and (('quest-battle' in evf.served_capabilities()) == want))

# ============================================================================================== 1. off = identical
def replay():
    b = bridge(134, active=[(66079, 1)], completed=[65999])
    talk(b, obj(TABLET), 66079)
    b.on_client_ipc_ct = client_ct(b, LIVE_CT)
    b._events_expire()
    ret(b, 66079, 3, [1])
    b.r_quest_result(dict(type='quest-result', ctx=0x51B00001, op='battle-check', questId=66079, accepted=True, reason=None, entry=None))
    if ops(b):
        answer(b, accepted=False, reason='quest-battle-entry-not-served')
    return [(n, o, p) for n, o, p, _ in b.c.sent], list(b.link.msgs), b.build_logs + b.logs, b.on_client_ipc_ct


for label, kw in (('unset', {}), ('OF_QB_PROMPT=0', dict(QB_PROMPT='0')), ('OF_QB_PROMPT=yes', dict(QB_PROMPT='yes'))):
    env(SCENES_NEW='1', QUEST_EOBJ='1', QUEST_BATTLE='aid-win', **kw)
    a = replay()
    keep = (bf.qbp, evf.qbp)
    bf.qbp = evf.qbp = None
    try:
        n = replay()
    finally:
        bf.qbp, evf.qbp = keep
    check('off (%s): CT 9003 not consumed; packets (bytes), rules messages and log lines identical with the module present and with '
          'bridge_front.qbp = event_flow.qbp = None (%d packets, %d messages, %d lines)' % (label, len(a[0]), len(a[1]), len(a[2])),
          a == n and a[3] is False and not any('QB PROMPT' in x for x in a[2]), [k for k in range(4) if a[k] != n[k]])

# ============================================================================================== 2. kinds not answered
b = prompt_bridge()
for kind in (9, 12):
    client_ct(b, ct(kind=kind))
check('kinds 9 and 12: logged, not consumed, no rules message, no packet', not qops(b, 'battle-check') and not acs925(b)
      and sum('not a quest-battle request' in x for x in b.logs) == 2)
check('another CT command is not consumed', client_ct(b, ct(cmd=3)) is False)

# ============================================================================================== 3. 66079: the live case end to end (aid-win)
b = prompt_bridge()
first = (names(b), plays(b))
consumed = client_ct(b, LIVE_CT)
q = qops(b, 'battle-check')
check('66079 stele: EventStart + EventPlay 3 (the prompt)', first == (['EventStart', 'EventPlay'], [3]), first)
check('CT 9003 (live bytes) is consumed and sends exactly one quest-op battle-check {66079, 35, seq 1, eobj 2001582, instance 4081044, kind 10}',
      consumed and len(q) == 1 and (q[0]['questId'], q[0]['questBattleId'], q[0]['seq'], q[0]['eobj'], q[0]['instance'], q[0]['kind'], q[0]['npc'])
      == (66079, 35, 1, 2001582, TABLET, 10, 0) and q[0]['ctx'] >= qbp.CTX_BASE, q)
check('no reply before the rules answer', not acs925(b))
n0 = len(b.c.sent)
check_answer(b, True)
r = acs925(b)
check('accepted -> exactly one ActorControlSelf p_acs(925, 0, 10, 35, 1, 0, 0), 32 B, every byte; no EventFinish yet',
      r == [ddr.p_acs(925, 0, 10, 35, 1, 0, 0)] and len(r[0]) == 32 and r[0] == bytes.fromhex('9d030000' '00000000' '0a000000' '23000000' '01000000' + '00' * 12)
      and 'EventFinish' not in names(b) and b.evflow.open.get(66079) is not None, (r, names(b)))
check('the battle-check answer never reached event_flow (no UpdateQuest, no note about an unmatched ctx)', names(b)[n0:] == ['ActorControlSelf']
      and not any('matches no open session' in x for x in b.logs))
check('log lines: CT 9003 ..., check -> accepted, reply acs925', any('QB PROMPT CT 9003 slot 0 kind 10 qb 35 p4 1 -> session 0x1021f scene 3' in x for x in b.logs)
      and any('QB PROMPT check -> accepted' in x for x in b.logs) and any('QB PROMPT reply acs925' in x for x in b.logs), b.logs)
client_ct(b, LIVE_CT)
check('the same slot again: at most one reply per (session, slot)', len(acs925(b)) == 1 and len(qops(b, 'battle-check')) == 1)
ret(b, 66079, 3, [1])
o = qops(b, 'battle-enter')
check('then Yes ([1]) -> today\'s battle-enter {35, eobj 2001582, instance 4081044}', len(o) == 1 and (o[0]['questBattleId'], o[0]['eobj'], o[0]['instance']) == (35, 2001582, TABLET), o)
answer(b, entry=entry(66079, 255))
check('aid-win answer: one EventFinish, UpdateQuest, mirror at 255 (the existing path)', names(b).count('EventFinish') == 1 and b.evmirror.active[66079]['seq'] == 255)

# ============================================================================================== 4. slot echo, kind 11
b = prompt_bridge()
client_ct(b, ct(slot=3))
check_answer(b, True)
check('the slot is echoed: CT p1 3 -> ACS p1 3', acs925(b) == [ddr.p_acs(925, 3, 10, 35, 1, 0, 0)])
b = prompt_bridge()
run = b.evflow.open[66079].ctx['run']
run.by_scene[3] = dict(run.by_scene[3], requestKind=11)
client_ct(b, ct(kind=11))
check_answer(b, True)
check('kind 11 (requestKind 11, the 70057/70058/70127 shape): ACS p2 11, p3 qb, p4 flag, p5 0', acs925(b) == [ddr.p_acs(925, 0, 11, 35, 1, 0, 0)]
      and qops(b, 'battle-check')[0]['kind'] == 11)

# ============================================================================================== 5. carriers and dialog flag
for tok in ('ac921', 'ipc748', 'ipc206', 'ipc845'):
    b = prompt_bridge(QB_PROMPT_WIRE='reply=' + tok)
    client_ct(b, LIVE_CT)
    check_answer(b, True)
    last = b.c.sent[-1]
    if tok == 'ac921':
        ok = last[0] == 'ActorControl' and last[2] == e3.p_actor_control(925, 0, 10, 35, 1) and last[3] is None
    else:
        op = int(tok[3:])
        ok = last[1] == op and len(last[2]) == 32 and struct.unpack_from('<IIB', last[2], 0) == (0, 10, 2) and struct.unpack_from('<2I', last[2], 0xc) == (35, 1) \
            and last[2][0x14:] == bytes(12) and last[2][9:12] == bytes(3)
    check('reply=%s: the section 2.2 packet (from the player; count 2 at +8, params at +0xc for the IPC family)' % tok, ok and not acs925(b), last)
k11 = qbp.reply_packet(1, 11, 5063, 1, 7, 'ipc845')
check('IPC family, kind 11: count 3 and params [qb, flag, p2]', struct.unpack_from('<IIB', k11[2], 0) == (1, 11, 3) and struct.unpack_from('<3I', k11[2], 0xc) == (5063, 1, 7))
b = prompt_bridge(QB_PROMPT_WIRE='dialog=0')
client_ct(b, LIVE_CT); check_answer(b, True)
check('dialog=0 -> flag 0', acs925(b) == [ddr.p_acs(925, 0, 10, 35, 0, 0, 0)])
b = prompt_bridge(QB_PROMPT_WIRE='check=none')
client_ct(b, LIVE_CT)
check('check=none: reply at once, no rules message', acs925(b) == [ddr.p_acs(925, 0, 10, 35, 1, 0, 0)] and not qops(b, 'battle-check'))

# ============================================================================================== 6. refusal policies
b = prompt_bridge(QUEST_BATTLE='prompt')
client_ct(b, LIVE_CT); check_answer(b, False, 'quest-battle-entry-not-served')
check('refuse=dialog (default): the reply is sent anyway', acs925(b) == [ddr.p_acs(925, 0, 10, 35, 1, 0, 0)] and any('check -> refused (quest-battle-entry-not-served)' in x for x in b.logs))
ret(b, 66079, 3, [1])
answer(b, accepted=False, reason='quest-battle-entry-not-served')
fin = [p for n, _, p, _ in b.c.sent if n == 'EventFinish']
check('refuse=dialog then Yes: battle-enter refused -> EventFinish result 0, then one SystemLogMessage line; quest unchanged',
      fin == [ep.event_finish(66079, 1, 0, 0)[1]] and names(b)[-1] == 'SystemLogMessage' and b.evmirror.active[66079]['seq'] == 1 and not b.evflow.open
      and any('Yes refused by the rules (quest-battle-entry-not-served)' in x for x in b.logs), names(b))
b = prompt_bridge(QUEST_BATTLE='prompt', QB_PROMPT_WIRE='refuse=ff')
client_ct(b, LIVE_CT); check_answer(b, False, 'quest-battle-entry-not-served')
check('refuse=ff: flag 0xFF', acs925(b) == [ddr.p_acs(925, 0, 10, 35, 0xFF, 0, 0)])
b = prompt_bridge(QUEST_BATTLE='prompt', QB_PROMPT_WIRE='refuse=finish')
client_ct(b, LIVE_CT)
CLOCK[0] = 2000.0
check_answer(b, False, 'quest-battle-entry-not-served')
fin = [p for n, _, p, _ in b.c.sent if n == 'EventFinish']
check('refuse=finish: no reply, EventFinish (result 0) at once, session closed', not acs925(b) and fin == [ep.event_finish(66079, 1, 0, 0)[1]] and not b.evflow.open)
n0 = len(b.c.sent)
CLOCK[0] = 2001.0; qbp.tick(b)
check('unlock: nothing before UNLOCK_CHECK_S', len(b.c.sent) == n0)
CLOCK[0] = 2002.5; qbp.tick(b)
rec = b.c.sent[n0:]
check('unlock step 2 after 2 s without a return: EventStart (target type 0) + EventPlay scene 1, the live3 L5 bytes',
      [x[0] for x in rec] == ['EventStart', 'EventPlay'] and rec[0][2][:16] == bytes.fromhex('94453e00' '00000000' '1f020100' '01000000')
      and rec[0][2] == ep.event_start(0x3E4594, 0x1021F, 1, 0, 0)[1] and rec[1][2] == ep.event_play(0x3E4594, 0x1021F, 1, (), 0)[1], rec)
n0 = len(b.c.sent)
qbp.tap(b, 710, bytes.fromhex('1f020100' '0100' '39' '00' + '00' * 8))    # F59750: scene 1 status 0x39, count 0
fin = b.c.sent[n0:]
check('the client 0x39 return -> EventFinish `1f020100 01 00 ...` + Conditions 792 byte0 0 (F59751-F59753)',
      [x[0] for x in fin] == ['EventFinish', 'Conditions'] and fin[0][2] == bytes.fromhex('1f020100' '0100' '0000' '00000000' '00000000') and fin[1][2] == bytes(16)
      and not b.__dict__.get('qbp_unlock'), fin)
b = prompt_bridge(QUEST_BATTLE='prompt', QB_PROMPT_WIRE='refuse=finish,unlock=recipe')
client_ct(b, LIVE_CT); check_answer(b, False, 'x')
check('unlock=recipe: no EventFinish first, the recipe at once', [x[0] for x in b.c.sent][-2:] == ['EventStart', 'EventPlay'] and names(b).count('EventFinish') == 0
      and not b.evflow.open)
CLOCK[0] = 3000.0
b = prompt_bridge(QUEST_BATTLE='prompt', QB_PROMPT_WIRE='refuse=finish')
client_ct(b, LIVE_CT); check_answer(b, False, 'x')
n0 = len(b.c.sent)
qbp.tap(b, 710, bytes.fromhex('1f020100' '0300' '38' '02' + '00' * 8))    # F55756: scene 3 status 0x38 after the EventFinish
CLOCK[0] = 3005.0; qbp.tick(b)
check('a client return after step 1 ends the unlock (no recipe)', len(b.c.sent) == n0 and not b.__dict__.get('qbp_unlock'))

# ============================================================================================== 7. no session
env(SCENES_NEW='1', QUEST_EOBJ='1', QUEST_BATTLE='aid-win', QB_PROMPT='1')
b = bridge(134, active=[(66079, 1)], completed=[65999])
consumed = client_ct(b, LIVE_CT)
check('no open event: logged, consumed, no packet, no rules message', consumed and not b.c.sent and not b.link.msgs and any('no open prompt session' in x for x in b.logs))
b = prompt_bridge()
s0 = b.evflow.open[66079]
s0.ctx['run'].cur = 99                                # the session is open but its current scene is not the prompt
client_ct(b, LIVE_CT)
check('an open quest session whose current scene is not the prompt: matched by quest only -> no reply, no rules message, unlock (EventFinish result 0)',
      not acs925(b) and not qops(b, 'battle-check') and names(b).count('EventFinish') == 1 and any('matched by quest only' in x for x in b.logs), b.logs[-3:])

# ============================================================================================== 8. rules silent
CLOCK[0] = 4000.0
b = prompt_bridge()
client_ct(b, LIVE_CT)
CLOCK[0] = 4000.0 + qbp.RULES_WAIT_S + 0.1; qbp.tick(b)
check('rules silent beyond RULES_WAIT_S: refusal policy with reason rules-timeout (refuse=dialog: reply anyway)', acs925(b) == [ddr.p_acs(925, 0, 10, 35, 1, 0, 0)]
      and any('check -> refused (rules-timeout)' in x for x in b.logs))
check_answer(b, True)
check('a late answer is dropped (matches no prompt)', len(acs925(b)) == 1 and any('matches no prompt' in x for x in b.logs))

# Live3 regression: never apply the expired result to a fresh click on the same tablet.
CLOCK[0] = 4100.0
b = prompt_bridge(QB_PROMPT_WIRE='refuse=finish,retry=guard')
client_ct(b, LIVE_CT)
first_ctx = qops(b, 'battle-check')[-1]['ctx']
CLOCK[0] += qbp.RULES_WAIT_S + 0.1
qbp.tick(b)
check('timeout closes just the old tablet event without entering battle',
      names(b).count('EventFinish') == 1 and not acs925(b) and not b.evflow.open and not qops(b, 'battle-enter'))
talk(b, obj(TABLET), 66079)
client_ct(b, LIVE_CT)
attempts = qops(b, 'battle-check')
check('the next click owns a different check', len(attempts) == 2 and attempts[-1]['ctx'] != first_ctx, attempts)
before_retry = list(b.c.sent)
b.r_quest_result(dict(type='quest-result', ctx=first_ctx, op='battle-check', questId=66079, accepted=True,
                      reason=None, slot=0, entry=None, cleared=False, completeFlag=False, reward=None, updated=[]))
check('late approval cannot answer the next click', b.c.sent == before_retry and 66079 in b.evflow.open)
check_answer(b, True)
CLOCK[0] += qbp.UNLOCK_CHECK_S + 0.1
qbp.tick(b)
check('only the current click gets a reply; no stale unlock scene interrupts it',
      len(acs925(b)) == 1 and plays(b) == [3, 3] and names(b).count('EventFinish') == 1
      and not qops(b, 'battle-enter'), names(b))

# Closing a replacement session before its own CT must not queue two recoveries.
b = prompt_bridge(QB_PROMPT_WIRE='refuse=finish,retry=guard')
client_ct(b, LIVE_CT)
check_answer(b, False, 'quest-battle-entry-not-served')
talk(b, obj(TABLET), 66079)
qbp.before_zone(b, 'retry')
check('zone change queues only the latest tablet recovery', len(b.qbp_unlock) == 1
      and b.qbp_unlock[0]['why'] == 'zone change: retry' and not b.evflow.open)

# Recovery is still needed when no new session has opened.
for option in ('', ',retry=legacy', ',retry=guard'):
    b = prompt_bridge(QB_PROMPT_WIRE='refuse=finish' + option)
    client_ct(b, LIVE_CT)
    check_answer(b, False, 'quest-battle-entry-not-served')
    CLOCK[0] += qbp.UNLOCK_CHECK_S + 0.1
    qbp.tick(b)
    check('unanswered cleanup still plays the recovery scene ' + option, plays(b) == [3, 1])
    talk(b, obj(TABLET), 66079)
    prior = list(b.c.sent)
    qbp.tap(b, 710, bytes.fromhex('1f020100' '0100' '39' '00' + '00' * 8))
    check('old recovery return obeys the selected retry mode ' + option,
          (prior == b.c.sent) == (option == ',retry=guard') and not b.qbp_unlock, names(b))

# ============================================================================================== 9. zone change while REPLIED
b = prompt_bridge()
client_ct(b, LIVE_CT); check_answer(b, True)
n0 = len(b.c.sent)
import zone_c   # noqa: E402,F401  (zone_change imports p_prepare_zoning / p_init_zone from it)
b.c.zs.overrides = {}
try:
    b.zone_change(dict(territory=134, x=1.0, y=2.0, z=3.0, rot=0.0))
except Exception as e:   # the fake connection has no full zone state; only the order before PrepareZoning matters here
    pass
after = [x[0] for x in b.c.sent[n0:]]
check('zone change while REPLIED: the unlock EventFinish goes out before PrepareZoning', 'EventFinish' in after and
      ('PrepareZoning' not in after or after.index('EventFinish') < after.index('PrepareZoning')) and any('closed before zone change' in x for x in b.logs), after)

# ============================================================================================== 10. CT 823 and yes=ct823
CLOCK[0] = 5000.0
b = prompt_bridge(QB_PROMPT_WIRE='yes=ct823')
client_ct(b, LIVE_CT); check_answer(b, True)
client_ct(b, ct(cmd=qbp.CT_823, slot=1, kind=0, qb=0, p4=0))
check('CT 823 is logged and not consumed', any('QB PROMPT CT 823 p1 1' in x for x in b.logs))
CLOCK[0] = 5000.0 + qbp.YES_CT823_S + 0.1; qbp.tick(b)
check('yes=ct823: no return within 3 s -> counted as Yes: battle-enter once', len(qops(b, 'battle-enter')) == 1)
ret(b, 66079, 3, [1])
qbp.tick(b)
check('a later EventReturn does not send a second battle-enter', len(qops(b, 'battle-enter')) == 1)
b = prompt_bridge()
client_ct(b, LIVE_CT); check_answer(b, True)
client_ct(b, ct(cmd=qbp.CT_823, slot=1, kind=0, qb=0, p4=0))
CLOCK[0] += 10; qbp.tick(b)
check('yes=return (default): CT 823 alone never counts as Yes', not qops(b, 'battle-enter'))

# ============================================================================================== 11. no reply after EventFinish
b = prompt_bridge()
ret(b, 66079, 3, [0])                                 # No: the session finishes
client_ct(b, LIVE_CT)
check('CT 9003 after the session finished: no ACS 925, no rules message', not acs925(b) and not qops(b, 'battle-check'))
b = prompt_bridge()
client_ct(b, LIVE_CT)
ret(b, 66079, 3, [0])                                 # No while the check is pending
check_answer(b, True)
check('the check answer after the session finished: no reply', not acs925(b) and any('no longer open: no reply' in x for x in b.logs))

# ============================================================================================== 12. hard limit
CLOCK[0] = 6000.0
b = prompt_bridge()
client_ct(b, LIVE_CT); check_answer(b, True)
CLOCK[0] = 6000.0 + qbp.PROMPT_HARD_LIMIT_S + 1; qbp.tick(b)
check('no return for PROMPT_HARD_LIMIT_S after the reply: unlock (EventFinish result 0)', names(b).count('EventFinish') == 1 and not b.evflow.open)

# ============================================================================================== 13. per-quest capability gate (front side)
env(QB_PROMPT='1', QUEST_BATTLE='instance', DUTY='1')
iq = stn.instance_quests()
served = qbp.served_quests()
check('served quests = instance-bindings.json battles whose enemy gate passes and not waive:false: %s' % served,
      all(qbp.battle_entry_served(iq[q]) for q in served) and all(q in served for q in iq if qbp.battle_entry_served(iq[q])))
fake = dict(questId=1, enemies=[dict(status='bound', bnpcNameId=5)])
check('gate: all bound -> served; one candidate -> not without names=candidate; waive:false never; no enemies never',
      qbp.battle_entry_served(fake) and not qbp.battle_entry_served(dict(fake, enemies=[dict(status='candidate', bnpcNameId=None, candidate=dict(bnpcNameId=9, name='x'))]))
      and not qbp.battle_entry_served(dict(fake, waive=False)) and not qbp.battle_entry_served(dict(fake, enemies=[])))
env(QB_PROMPT='1', QUEST_BATTLE='instance', DUTY='1', QB_WIRE='names=candidate')
check('names=candidate (test token): candidate rows pass', qbp.battle_entry_served(dict(fake, enemies=[dict(status='candidate', candidate=dict(bnpcNameId=9, name='x'))])))
env(QB_PROMPT='1', QUEST_BATTLE='instance', DUTY='1')
listed = [q for q in PLAYABLE.values() if 'quest-battle' in (q.get('capabilities') or [])]
check('every listed quest whose battle is not served keeps quest-battle closed (%d listed with the token)' % len(listed),
      all(('quest-battle' in evf.unsupported_capabilities(q)) == (q['questId'] not in served) for q in listed))
env()
check('off: unsupported_capabilities lists quest-battle for every listed quest with the token', all('quest-battle' in evf.unsupported_capabilities(q) for q in listed))

# ============================================================================================== 14. 66086 under the Play-Trial.cmd switch set
# Play-Trial.cmd (E28 build-2): OF_OPENING=1 OF_SCENES_NEW=1 OF_QUEST_CUTSCENE_FLAGS=0 OF_QUEST_INTRO=1 OF_QUEST_SCENE_FLAGS=1 OF_QUEST_VARS=1
# OF_QUEST_ALLOW_HANDOVER=1 + OF_QB_PROMPT=1 OF_QUEST_BATTLE=instance OF_DUTY=1 OF_DUTY_WIRE=spawnid,acs-late
TRIAL = dict(OPENING='1', SCENES_NEW='1', QUEST_CUTSCENE_FLAGS='0', QUEST_INTRO='1', QUEST_SCENE_FLAGS='1', QUEST_VARS='1', QUEST_ALLOW_HANDOVER='1',
             QB_PROMPT='1', QUEST_BATTLE='instance', DUTY='1', DUTY_WIRE='spawnid,acs-late')
cmd = open(os.path.join(HERE, '..', '..', 'Play-Trial.cmd'), encoding='utf-8').read()
check('Play-Trial.cmd sets exactly this switch set (the one-line-off switch OF_QB_PROMPT is set to 1)',
      all(('set OF_%s=%s' % (k, v)) in cmd for k, v in TRIAL.items() if k != 'DUTY_WIRE') and 'set OF_DUTY_WIRE=spawnid,acs-late' in cmd)
GIRL, PAPA = kit_npc = (3970361, 3970164)
# The duty quest itself remains outside playable.json. Exercise only the opt-in prompt.
copper = next(q for q in evf.load_json(os.path.join(bf.DATA, 'quests', 'definitions-e25d.json'))['quests']
              if q['questId'] == 66196)
for switches in ({}, dict(QB44='1', QB_BIND='strict'), dict(QB44='1', DUTY=None), dict(QB44='1', QB_PROMPT=None)):
    env(**dict(TRIAL, **switches))
    b = bridge(130, active=[(66196,4)], completed=[66214], level=17)
    b.evflow.plans.quests[66196] = copper
    talk(b, obj(4088929), 66196)
    check('QB44 closed %s' % switches, not plays(b) and not ops(b) and not b.evflow.open, b.logs[-3:])
for selection in (0,1):
    env(**dict(TRIAL, QB44='1'))
    b = bridge(130, active=[(66196,4)], completed=[66214], level=17)
    b.evflow.plans.quests[66196] = copper
    check('no QB44 during duty', evf.scene_interaction(b.evflow.scene_docs,66196,copper['steps'][3],1002285) is None)
    talk(b, obj(4088929),66196)
    check('QB44 prompt alone', plays(b)==[10], b.logs[-4:])
    client_ct(b, ct(slot=0,kind=10,qb=44,p4=1))
    requests44=qops(b,'battle-check')
    check('QB44 check after duty', len(requests44)==1 and requests44[0]['seq']==4 and
          requests44[0]['npc']==1004621 and not qops(b,'battle-enter'), requests44)
    check_answer(b,True)
    ret(b,66196,10,[selection])
    check('QB44 selection %d' % selection,len(qops(b,'battle-enter'))==selection and not qops(b,'talk'))
    check('QB44 preserves original guard binding', b.evflow.scene_docs.interaction(66196,3,actor_id=1002285)['headScene']==9)
env(**dict(TRIAL, QB44='1', QUEST_TRIAL='66196'))
for trial44 in ('no-check','kind','refused','cancel','stale','yes'):
    b=bridge(130, active=[(66196,4)], completed=[66214], level=17)
    talk(b,obj(4088929),66196)
    check('trial copper prompt '+trial44,plays(b)==[10],b.logs[-4:])
    if trial44=='kind':
        client_ct(b,ct(qb=44,kind=11))
        check('trial copper wrong kind',not qops(b,'battle-check'))
    elif trial44!='no-check':
        client_ct(b,ct(slot=0,kind=10,qb=44,p4=1))
        query44=qops(b,'battle-check')
        check('trial copper check '+trial44,[(r['questId'],r['seq'],r['npc'],r['instance'],r['questBattleId'])
              for r in query44]==[(66196,4,1004621,4088929,44)] and not qops(b,'battle-enter'),b.logs[-4:])
        if not query44: continue
        check_answer(b,trial44!='refused')
    if trial44=='stale':
        b.evmirror.active[66196]['seq']=5
    if b.evflow.open:
        ret(b,66196,10,[int(trial44!='cancel')])
    check('trial copper enter '+trial44,[r.get('instance') for r in qops(b,'battle-enter')]==(
        [4088929] if trial44=='yes' else []) and not qops(b,'talk'),b.logs[-4:])
shadow38 = dict(TRIAL,QB38='1',QUEST_TRIAL='66087',ROOM_WARP='1',QUEST_EOBJ='1',QUEST_EOBJ_SPAWN='1')
for change in ([{k:None} for k in ('QUEST_TRIAL','QB38','DUTY','QB_PROMPT','QUEST_BATTLE','SCENES_NEW',
                                   'ROOM_WARP','QUEST_EOBJ','QUEST_EOBJ_SPAWN','QUEST_VARS','QUEST_ALLOW_HANDOVER')]
               +[dict(QB_BIND='strict'),dict(QB_WIRE='seq=early'),dict(QB_WIRE='noenemies'),dict(QUEST_VARS_SEED='off')]):
    env(**dict(shadow38,**change))
    check('shadow closed %s'%change,66087 not in qbp.served_quests())
env(**shadow38)
binding38=stn.instance_quests()[66087]
for key in ('promptActors','scriptAllies','scriptWaves','enemies','promptScene','requestKind'):
    check('shadow needs '+key,not qbp.battle_entry_served({k:v for k,v in binding38.items() if k!=key}))
for case38 in ('AL','no-check','kind','refused','cancel','stale','yes'):
    b=bridge(141,active=[(66087,2)],completed=[66164],level=14)
    stn.spawn_objects(b)
    target38=b.evflow.table.entity_of.get(('eobj',3978247))
    check('shadow object '+case38,target38 is not None and not stn.spawn_objects(b),b.build_logs[-4:])
    if case38=='AL':
        b.evmirror.active[66087]['vars'][0]=1
    talk(b,obj(target38 or 0),66087)
    if case38=='AL':
        check('shadow already started',not plays(b) and not ops(b))
        continue
    check('shadow prompt '+case38,plays(b)==[8],b.logs[-5:])
    if case38 not in ('no-check','kind'):
        client_ct(b,ct(qb=38))
        query=qops(b,'battle-check')
        check('shadow exact check '+case38,[(r['questId'],r['seq'],r['npc'],r['eobj'],r['instance'],r['questBattleId'])
            for r in query]==[(66087,2,0,2001427,3978247,38)] and not qops(b,'battle-enter'),b.logs[-5:])
        if not query: continue
        check_answer(b,case38!='refused')
    elif case38=='kind':
        client_ct(b,ct(qb=38,kind=11))
        check('shadow refuses mismatched kind',not qops(b,'battle-check'))
    if case38=='stale':
        b.evmirror.active[66087]['vars'][0]=1
    if b.evflow.open:
        ret(b,66087,8,[int(case38!='cancel'),0,0])
    check('shadow result '+case38,[(r['npc'],r['eobj'],r['instance'],r['questBattleId']) for r in qops(b,'battle-enter')]
          ==[(0,2001427,3978247,38)]*int(case38=='yes') and b.evmirror.active[66087]['seq']==2
          and not any(o['op'] in ('talk','interact','battle-result') for o in ops(b)),b.logs[-5:])

captain39 = dict(TRIAL, QB39='1', QUEST_TRIAL='65872', QUEST_REPORT_TRADE='1')
for change in ([{k:None} for k in ('QUEST_TRIAL','QB39','DUTY','QB_PROMPT','QUEST_BATTLE','SCENES_NEW')]
               + [dict(QB_BIND='strict'),dict(QB_WIRE='seq=early'),dict(QB_WIRE='noenemies')]):
    env(**dict(captain39,**change))
    check('captain closed %s' % change, 65872 not in qbp.served_quests())
env(**captain39)
binding39=stn.instance_quests()[65872]
for key in ('scriptAllies','scriptWaves','enemies','promptActors','promptScene','requestKind','levelSync'):
    check('captain needs '+key,not qbp.battle_entry_served({k:v for k,v in binding39.items() if k!=key}))
b=bridge(140,completed=[65870],level=14)
talk(b,obj(3629901),65872)
check('captain offer',plays(b)==[0],b.logs[-4:])
ret(b,65872,0,[1])
check('captain accept', [o['op'] for o in ops(b)]==['accept'],b.logs[-4:])
answer(b,entry=entry(65872,1))
check('captain introduction',plays(b)==[0,1],b.logs[-4:])
ret(b,65872,1,[0])
check('captain closed introduction',not b.evflow.open)
for incorrect in (obj(3931798),obj(3629823)):
    b.c.sent.clear()
    talk(b,incorrect,65872)
    check('captain wrong site %s'%incorrect,not plays(b) and not b.evflow.open and not qops(b,'talk'))
b.evmirror.active[65872]['vars'][0]=1
talk(b,obj(3931797),65872)
check('captain AL prevents repeat',not plays(b) and not b.evflow.open)
b.evmirror.active[65872]['vars'][0]=0
for accepted,selection in ((False,1),(True,0),(True,1)):
    b.c.sent.clear()
    talk(b,obj(3931797),65872)
    check('captain prompt',65872 in qbp.served_quests() and plays(b)==[2],b.logs[-4:])
    client_ct(b,ct(qb=39))
    query=qops(b,'battle-check')[-1]
    check('captain check',(query['questId'],query['seq'],query['npc'],query['instance'],query['questBattleId'])==
          (65872,1,1003816,3931797,39) and not qops(b,'battle-enter'),query)
    check_answer(b,accepted)
    ret(b,65872,2,[selection])
    check('captain %s choice %d'%(accepted,selection),len(qops(b,'battle-enter'))==int(accepted and selection)
          and not qops(b,'talk') and b.evmirror.active[65872]['seq']==1)
enter39,=qops(b,'battle-enter')
check('captain entry location',(enter39['instance'],enter39['npc'],enter39['questBattleId'])==(3931797,1003816,39))
# A successful battle is simulated by the host snapshot. The scene choice alone never completes the quest.
b=bridge(140,active=[(65872,255)],completed=[65870],level=14)
talk(b,obj(3629823),65872)
check('captain reward',plays(b)==[9],b.logs[-4:])
ret(b,65872,9,[1,0,0])
check('captain complete', [o['op'] for o in ops(b)]==['complete'])
answer(b,cleared=True,completeFlag=True)
b.c.sent.clear()
talk(b,obj(3629823),66164)
check('sunset offer',plays(b)==[0],b.logs[-4:])
ret(b,66164,0,[1])
check('sunset accept',ops(b)[-1]['op']=='accept' and ops(b)[-1]['questId']==66164)
answer(b,entry=entry(66164,255,counters={'UI8BH':1}))
b=bridge(130,active=[(66164,255)],completed=[65872],level=14)
b.evmirror.active[66164]['vars'][1]=16
talk(b,obj(3146810),66164)
check('sunset trade',plays(b)==[1],b.logs[-4:])
ret(b,66164,1,[0])
check('sunset cancel',not b.evflow.open and not ops(b))
for accepted,left in ((False,1),(True,1),(True,0)):
    b.c.sent.clear()
    talk(b,obj(3146810),66164)
    ret(b,66164,1,[1,0,0])
    gift=ops(b)[-1]
    check('sunset one letter', gift['op']=='hand-over' and gift['items']==[dict(eventItemId=2000396,count=1)] and
          (gift['seq'],gift['instance'],gift['npc'],gift['scene'],gift['raw'])==(255,3146810,1001353,1,[1]))
    answer(b,accepted=accepted,entry=entry(66164,255,counters={'UI8BH':left}) if accepted else None)
    check('sunset confirmed %s BH%d'%(accepted,left),plays(b)==([1,2] if accepted and not left else [1]),b.logs[-4:])
ret(b,66164,2,[0])
b.c.sent.clear()
talk(b,obj(3146810),66164)
check('sunset resume reward without trade',plays(b)==[2],b.logs[-4:])
ret(b,66164,2,[1,0,0])
check('sunset complete once',len(qops(b,'complete'))==1 and len(qops(b,'hand-over'))==3)
answer(b,cleared=True,completeFlag=True)
check('sunset reported',66164 in b.evmirror.completed and not b.evflow.open)
for overrides in ({}, dict(QB11='1'), dict(QUEST_EOBJ='1'), dict(QB11='1',QUEST_EOBJ='1',QB_BIND='strict')):
    env(**dict(TRIAL, **overrides))
    check('QB11 disabled %s' % overrides, 65981 not in qbp.served_quests())
env(**dict(TRIAL, QB11='1', QUEST_EOBJ='1'))
check('QB11 data bindings only with both switches', 65981 in qbp.served_quests())
for settings in (dict(QB35='1'), dict(QUEST_EOBJ='1'), dict(QB35='1', QUEST_EOBJ='1', QB_BIND='strict')):
    env(**dict(TRIAL, **settings))
    check('QB35 stays gated: %s' % settings, 66079 not in qbp.served_quests())
for selection in (0, 1):
    b = prompt_bridge(**dict(TRIAL, QB35='1', QUEST_EOBJ='1'))
    check('trial QB35: installed with real stele prompt', 66079 in qbp.served_quests() and plays(b) == [3])
    client_ct(b, LIVE_CT)
    check('trial QB35: check precedes entry', len(qops(b, 'battle-check')) == 1 and not qops(b, 'battle-enter'))
    request = qops(b, 'battle-check')[0]
    for fields in (dict(questId=65981, accepted=True), dict(accepted=True), dict(questId=66079, accepted='false')):
        b.r_quest_result(dict(type='quest-result', ctx=request['ctx'], op='battle-check', **fields))
    check('trial QB35: mismatched answers preserve the current question',
          not acs925(b) and request['ctx'] in b.qbp_pending and not qops(b, 'battle-enter'))
    check_answer(b, True)
    check_answer(b, True)
    check('trial QB35: valid reply consumed once', len(acs925(b)) == 1 and request['ctx'] not in b.qbp_pending)
    ret(b, 66079, 3, [selection])
    check('trial QB35: entry follows choice %d' % selection, len(qops(b, 'battle-enter')) == selection)
env(**TRIAL)
b = bridge(134, active=[(66079, 1)], completed=[65999])
talk(b, obj(TABLET), 66079)
check('trial 66079: an unavailable instance ends once without playing the prompt',
      names(b) == ['EventStart', 'EventFinish'] and not b.evflow.open and 66079 not in qbp.served_quests())
client_ct(b, LIVE_CT)
check('trial 66079: a late request cannot award or start an unavailable battle',
      not acs925(b) and not ops(b) and names(b) == ['EventStart', 'EventFinish'], names(b))
env(**TRIAL)
check('trial switches: QB37 (66086) is served (every enemy bound at data level), QB18 (65856) is waive:false, QB15/QB29 quests are not registered',
      qbp.served_quests() == [65665, 66005, 66086] and stn.instance_quests()[65856].get('waive') is False and 65665 not in PLAYABLE and 66005 not in PLAYABLE,
      qbp.served_quests())
q66086 = PLAYABLE[66086]
check('66086 大霸王樹下 is registered with capabilities cutscene + quest-battle and needs 66207', q66086['name'] == '大霸王樹下'
      and q66086['capabilities'] == ['cutscene', 'quest-battle'] and q66086['requirements']['previous'] == [66207])
check('trial switches: 66086 has no closed capability', evf.unsupported_capabilities(q66086) == [])
for label, extra in (('OF_QB_PROMPT=0', dict(QB_PROMPT='0')), ('OF_QB_BIND=strict', dict(QB_BIND='strict')), ('OF_DUTY unset', dict(DUTY=None))):
    env(**dict(TRIAL, **extra))
    check('%s: 66086 keeps quest-battle closed' % label, evf.unsupported_capabilities(q66086) == ['quest-battle'], evf.unsupported_capabilities(q66086))
env(**TRIAL)
others = {qid: evf.unsupported_capabilities(q) for qid, q in PLAYABLE.items() if qid != 66086}
env(**dict(TRIAL, QB_PROMPT=None, QUEST_BATTLE=None, DUTY=None, DUTY_WIRE=None))
before = {qid: evf.unsupported_capabilities(q) for qid, q in PLAYABLE.items() if qid != 66086}
check('the closed capabilities of every other registered quest are the same with and without the qb switches (%d quests)' % len(others), others == before,
      [q for q in others if others[q] != before[q]])
def talk_replay(e):
    env(**e)
    b = bridge(134, active=[], completed=[65999], level=10)
    talk(b, obj(3906890), 66079)                           # 修太爾威爾恩 (Limsa issuer): an ordinary offer, no battle
    ret(b, 66079, 0, [0])
    return [(n, o, p) for n, o, p, _ in b.c.sent], list(b.link.msgs)
a, n = talk_replay(TRIAL), talk_replay(dict(TRIAL, QB_PROMPT=None, QUEST_BATTLE=None, DUTY=None, DUTY_WIRE=None))
check('an ordinary talk / offer / decline replay at 134 sends the same bytes and rules messages with and without the qb switches (%d packets)' % len(a[0]),
      a == n and len(a[0]) > 0, (a, n))
# Only the `set OF_QB_PROMPT=1` line of Play-Trial.cmd REMed (OF_QUEST_BATTLE=instance and OF_DUTY=1 stay): 66086 must not be waived or offered and
# its prompt scene must not play (a prompt without the CT 9003 answer is the live3 item 3 lock).
env(**dict(TRIAL, QB_PROMPT=None))
b = bridge(141, active=[(66086, 1)], completed=[66207], level=4)
check('OF_QB_PROMPT line off (instance + duty still on): station_flow does not waive 66086 and its plan keeps quest-battle closed',
      66086 not in (b.evflow.plans.quests[66086].get('stationTrial') or []) and 'quest-battle' in (b.evflow.plans.quests[66086].get('capabilities') or [])
      and any('quest 66086: instance battle QB37 needs OF_QB_PROMPT=1' in x for x in b.build_logs), [x for x in b.build_logs if '66086' in x])
talk(b, obj(GIRL), 66086)
check('OF_QB_PROMPT line off: talking to 穿袍子的少女 plays no QB37 prompt scene 2', 2 not in plays(b), (names(b), plays(b), b.logs))
b = bridge(141, active=[], completed=[66207], level=4)
talk(b, obj(PAPA), 66086)
check('OF_QB_PROMPT line off: 帕帕夏恩 does not offer 66086 (no scene 0)', 0 not in plays(b), (names(b), plays(b), b.logs[-3:]))
env(**TRIAL)
b = bridge(141, active=[(66086, 1)], completed=[66207], level=4)
check('trial: the 66086 flow is built (territory 141) and the build log names the qb prompt line',
      b.evflow is not None and any('qb prompt on (OF_QB_PROMPT=1)' in x and '66086' in x for x in b.build_logs), [x for x in b.build_logs if 'QB' in x or 'qb' in x])
talk(b, obj(GIRL), 66086)
check('66086 seq 1: talk to 穿袍子的少女 (Level 3970361) -> EventStart + EventPlay scene 2 (the QB37 prompt; scene map merged from gap-data-1)',
      names(b) == ['EventStart', 'EventPlay'] and plays(b) == [2], (names(b), plays(b), b.logs[-4:]))
client_ct(b, ct(slot=0, kind=10, qb=37, p4=1))
q = qops(b, 'battle-check')
check('CT 9003 {0, 10, 37, 1} -> battle-check {66086, 37, seq 1, npc 1003996, eobj 0}', len(q) == 1
      and (q[0]['questId'], q[0]['questBattleId'], q[0]['seq'], q[0]['npc'], q[0]['eobj'], q[0]['kind']) == (66086, 37, 1, 1003996, 0, 10), q)
check_answer(b, True)
check('accepted -> ACS 925 {0, 10, 37, 1}', acs925(b) == [ddr.p_acs(925, 0, 10, 37, 1, 0, 0)])
ret(b, 66086, 2, [1])
o = qops(b, 'battle-enter')
check('Yes -> battle-enter {66086, QB37, seq 1, npc 1003996}; the EventFinish waits for the rules', len(o) == 1
      and (o[0]['questId'], o[0]['questBattleId'], o[0]['seq'], o[0]['npc']) == (66086, 37, 1, 1003996) and 'EventFinish' not in names(b), o)
env()

# One front session. Synthetic host replies, no direct completion of either prerequisite during the replay.
profile = cmd.split('if "%OF_ARR_LIVE_ULDAH%"=="1" (', 1)[1].split(')', 1)[0]
overrides = dict(line.strip()[8:-1].split('=', 1) for line in profile.splitlines() if line.strip().startswith('set "OF_'))
check('combined: trial profile opt-in, no quest grants', 'setlocal' in profile and
      overrides.get('QUEST_TRIAL') == '66207' and overrides.get('QUEST_TRADE_MULTI') == '1'
      and overrides.get('QUEST_REPORT_TRADE') == '1' and 'QUEST_TEST_AID' not in overrides)
abort_mode = next(line.split('=',1)[1] for line in cmd.splitlines() if line.startswith('set OF_EVENT_ABORT='))
env(**dict(TRIAL, EVENT_ABORT=abort_mode, **{k: v or None for k, v in overrides.items()}))
b = bridge(141, completed=[66131], level=4)
actors = {n['enpcBaseId']: obj(n['instanceId']) for n in evf.load_json(os.path.join(bf.DATA, 'npcs', '141.json'))['npcs']}
def available(qid):
    return evf._available(b.evflow.plans, b.evmirror, qid)


def take(qid, counters):
    talk(b, obj(PAPA), qid)
    check('combined offer %d' % qid, plays(b)[-1:] == [0])
    ret(b, qid, 0, [1, 0, 0])
    check('combined accept %d' % qid, ops(b)[-1]['op'] == 'accept' and ops(b)[-1]['questId'] == qid)
    answer(b, entry=entry(qid, 1, counters=counters))
    if qid in b.evflow.open and plays(b)[-1:] == [1]:
        ret(b, qid, 1, [0, 0])
    check('combined offer ends %d' % qid, not b.evflow.open and qid in b.evmirror.active)


check('combined: only delivery is available initially', available(66207) and not available(66086))
take(66207, {'UI8CH': 3})
done, flags = [], {}
for npc, scene, flag in [(1004600, 4, 'UI8BH'), (1004599, 1, 'UI8AL'), (1004601, 7, 'UI8BL')]:
    talk(b, actors[npc], 66207)
    if not done:
        ret(b, 66207, scene, [0, 0])
        check('combined: cancel first trade', not b.evflow.open and len(ops(b)) == 1)
        talk(b, actors[npc], 66207)
    ret(b, 66207, scene, [1, 0, 0])
    check('combined: deliver %d' % npc, ops(b)[-1]['op'] == 'hand-over' and ops(b)[-1]['npc'] == npc)
    done.append(npc)
    flags[flag] = 1
    left = 3 - len(done)
    state = entry(66207, 1, counters=dict(flags, UI8AH=len(done), UI8CH=left)) if left else entry(66207, 255)
    answer(b, entry=state, tradeDone=list(done) if left else [])
    ret(b, 66207, scene + 1, [0, 0])
    check('combined: no early unlock %d' % npc, not b.evflow.open and not available(66086))
    if left:
        talk(b, actors[npc], 66207)
        check('combined: credited guard repeats %d' % npc, plays(b)[-1:] == [scene+2])
        ret(b, 66207, scene + 2, [0, 0])
talk(b, obj(PAPA), 66207)
ret(b, 66207, 10, [1, 0, 0])
check('combined: exactly three deliveries', [m['op'] for m in ops(b)] == ['accept'] + ['hand-over'] * 3 + ['complete'])
answer(b, cleared=True, completeFlag=True)
check('combined: unlock 66086 without rebuilding flow', not b.evflow.open and not available(66207) and available(66086))
take(66086, {})
for choice in (0, 1):
    talk(b, obj(GIRL), 66086)
    check('combined: prompt ready %d' % choice, plays(b)[-1:] == [2])
    client_ct(b, ct(qb=37))
    check_answer(b, True)
    ret(b, 66086, 2, [choice])
    check('combined: decline then retry %d' % choice, len(qops(b, 'battle-enter')) == choice and
          len(qops(b, 'battle-check')) == choice + 1 and (choice or not b.evflow.open))
env()

for qid, site, base, prev, reward in [(66345,4286266,2002033,66052,4), (66346,4286899,2002034,66345,14)]:
    env(**dict(TRIAL, QUEST_TRIAL=str(qid), QUEST_EOBJ='1', QUEST_EVENT_ENEMIES='0'))
    b = bridge(135, completed=[prev], level=30)
    check('windmill disabled %d' % qid, qid not in b.evflow.plans.quests)
    env(**dict(TRIAL, QUEST_TRIAL=str(qid), QUEST_EOBJ='1', QUEST_EVENT_ENEMIES='1'))
    b = bridge(135, active=[(qid, 1)], completed=[prev], level=30)
    talk(b, obj(site), qid)
    check('windmill search %d' % qid, plays(b) == [3] and not ops(b), b.logs[-4:])
    ret(b, qid, 3, [0, 0])
    check('windmill interact %d' % qid, [(m['op'],m.get('eobj'),m.get('instance')) for m in ops(b)] ==
          [('interact',base,site)], b.logs[-5:])
    answer(b, entry=entry(qid, 1))
    check('windmill stays active %d' % qid, not b.evflow.open and b.evmirror.active[qid]['seq'] == 1)
    b = bridge(135, completed=[prev], level=30)
    check('windmill offer %d' % qid, available(qid), b.build_logs[-5:])
    b = bridge(135, active=[(qid,255)], completed=[prev], level=30)
    talk(b, obj(4259850), qid)
    check('windmill reward %d' % qid, plays(b) == [reward], b.logs[-4:])

banquet = dict(TRIAL, QUEST_TRIAL='66391,66392', QUEST_EOBJ='1')
env(**dict(banquet, QUEST_EOBJ='0'))
b = bridge(137,completed=[66386],level=33)
check('banquet closed without objects', all(q not in b.evflow.plans.quests for q in (66391,66392)))
check('no banquet issuer by default',4258769 not in b.evflow.table.by_instance)
env(**banquet)
b = bridge(137,completed=[66386],level=33)
check('banquet issuer visible',any(n['instanceId']==4258769 for n in b.evflow.table.visible(b.evmirror,b.evflow.plans)))
talk(b,obj(4258769),66391)
check('banquet offer scene',plays(b)==[0],b.logs[-4:])
ret(b,66391,0,[0,0,0])
check('coast feast declined',not ops(b) and not b.evflow.open and plays(b)==[0])
for qid,zone,site,scene in [(66391,137,4258769,75),(66392,139,4260014,8)]:
    b = bridge(zone,active=[(qid,255)],level=33)
    talk(b,obj(site),qid)
    check('coast report scene %d' % qid,plays(b)==[scene],b.logs[-4:])
    ret(b,qid,scene,[0,0,0])
    check('coast report cancel %d' % qid,not ops(b) and not b.evflow.open)
    talk(b,obj(site),qid)
    ret(b,qid,scene,[1,0,0])
    check('coast report once %d' % qid,[m['op'] for m in ops(b)]==['complete'],b.logs[-4:])
    answer(b,cleared=True,completeFlag=True)
    check('coast report persisted %d' % qid,qid in b.evmirror.completed and not b.evflow.open)
for qid,prev in [(66391,66386),(66392,66391)]:
    b = bridge(137,completed=[prev],level=33)
    check('banquet offer %d' % qid,available(qid),b.build_logs[-4:])
for seq,site,scene in [(1,4258484,3),(3,4258355,51),(3,4258521,53),(3,4258500,55),(3,4258524,57),(3,4258525,59)]:
    b = bridge(137,active=[(66391,seq)],level=33)
    talk(b,obj(site),66391)
    check('banquet speaker %d' % scene,plays(b)==[scene],b.logs[-4:])
    ret(b,66391,scene,[0,0])
    check('banquet talk %d' % scene,[m['op'] for m in ops(b)]==['talk'],b.logs[-4:])
for qid,zone,seq,site,scene in [(66391,137,2,4331560,27),(66392,139,1,4293527,2),(66392,139,1,4293528,3),(66392,139,1,4293529,7)]:
    b = bridge(zone,active=[(qid,seq)],level=33)
    talk(b,obj(site),qid)
    check('banquet site %d' % site,plays(b)==[scene],b.logs[-4:])
    ret(b,qid,scene,[0,0],status=0x32)
    check('banquet cancelled %d' % site,not ops(b) and not b.evflow.open)
    talk(b,obj(site),qid)
    ret(b,qid,scene,[0,0])
    check('banquet object %d' % site,[(m['op'],m.get('instance')) for m in ops(b)]==[('interact',site)],b.logs[-4:])

wine = dict(TRIAL, QUEST_TRIAL='66384,66386', QUEST_EOBJ='1', QUEST_EVENT_ENEMIES='1', QUEST_REPORT_TRADE='1')
env(**dict(wine, QUEST_EOBJ='0'))
b = bridge(137,completed=[66382],level=33)
check('vineyard closed without objects', all(q not in b.evflow.plans.quests for q in (66384,66386)))
env(**wine)
for qid, prev in [(66384,66382),(66386,66384)]:
    b = bridge(137,completed=[prev],level=33)
    check('vineyard offer %d' % qid,available(qid),b.build_logs[-4:])
for qid,seq,site,scene in [(66384,1,4293291,2),(66384,1,4293292,3),(66384,1,4293293,7),(66386,2,4293296,5)]:
    b = bridge(137,active=[(qid,seq)],level=33)
    talk(b,obj(site),qid)
    check('vineyard scene %d' % site,plays(b)==[scene],b.logs[-4:])
    ret(b,qid,scene,[0,0],status=0x32)
    check('vineyard cancelled %d' % site,not ops(b) and not b.evflow.open)
    talk(b,obj(site),qid)
    ret(b,qid,scene,[0,0])
    check('vineyard object %d' % site,[(m['op'],m.get('instance')) for m in ops(b)]==[('interact',site)],b.logs[-4:])
for qid,seq,site,head,after in [(69402,255,4258062,2,255),(66381,255,4258297,3,255),(66384,255,4258062,8,255),
                                (66386,1,4258297,2,2),(66386,3,4258062,6,255),(66386,255,4258355,8,255)]:
    b = bridge(137,active=[(qid,seq)],level=33)
    talk(b,obj(site),qid)
    ret(b,qid,head,[1,0,0])
    check('vineyard trade %d/%d' % (qid,seq),[m['op'] for m in ops(b)]==['hand-over'],b.logs[-4:])
    answer(b,entry=entry(qid,after))
    check('vineyard continuation %d/%d' % (qid,seq),plays(b)==[head,head+1],b.logs[-4:])

env(**dict(TRIAL, QUEST_REPORT_TRADE='1'))
b = bridge(145,completed=[66053],level=35)
check('watch offer',available(69403),b.build_logs[-4:])
for seq,site,scene,after in [(1,8371789,2,2),(2,4248257,4,255),(255,4100772,7,255)]:
    b = bridge(145,active=[(69403,seq)],level=35)
    talk(b,obj(site),69403)
    check('watch trade scene %d' % seq,plays(b)==[scene],b.logs[-4:])
    ret(b,69403,scene,[0,0,0])
    check('watch trade cancelled %d' % seq,not ops(b) and not b.evflow.open,b.logs[-4:])
    talk(b,obj(site),69403)
    ret(b,69403,scene,[1,0,0])
    check('watch trade once %d' % seq,[m['op'] for m in ops(b)]==['hand-over'],b.logs[-4:])
    answer(b,entry=entry(69403,after))
    check('watch follow-up %d' % seq,plays(b)==[scene,scene,scene+1],b.logs[-4:])
    if seq==255:
        ret(b,69403,8,[1,0,0])
        check('watch complete',[m['op'] for m in ops(b)]==['hand-over','complete'],b.logs[-4:])
        answer(b,cleared=True,completeFlag=True)
    else:
        ret(b,69403,scene+1,[0,0])
    check('watch closed %d' % seq,not b.evflow.open,b.logs[-4:])

letter = dict(TRIAL, QUEST_TRIAL='66476', QUEST_EMOTE='1', QUEST_EOBJ='1', QUEST_REPORT_TRADE='1')
for key in ('QUEST_EMOTE','QUEST_EOBJ','QUEST_VARS','QUEST_REPORT_TRADE','QUEST_ALLOW_HANDOVER'):
    env(**dict(letter, **{key:'0'}))
    b = bridge(155,completed=[66475],level=40)
    check('letter closed '+key,66476 not in b.evflow.plans.quests)
env(**letter)
b = bridge(155,completed=[66475],level=40)
check('letter offer',available(66476),b.build_logs[-4:])
for seq,site,head in [(1,4261609,2),(2,4262276,4),(255,4261568,16)]:
    b = bridge(155,active=[(66476,seq)],level=40)
    b.r_quest_update(dict(type='quest-update',entry=entry(66476,seq,counters={'UI8BH':1,'UI8BL':int(seq==255)})))
    talk(b,obj(site),66476)
    ret(b,66476,head,[0,0,0])
    check('letter cancel %d'%seq,not ops(b) and not b.evflow.open,b.logs[-4:])
    talk(b,obj(site),66476)
    ret(b,66476,head,[1,0,0])
    check('letter trade %d'%seq,[m['op'] for m in ops(b)]==['hand-over'],b.logs[-4:])
    answer(b,entry=entry(66476,min(seq+1,255),counters={'UI8BH':1}))
    check('letter continuation %d'%seq,plays(b)==[head,head,head+1],b.logs[-4:])
    ret(b,66476,head+1,[1,3854,0] if seq==255 else [0,0])
    check('letter finish %d'%seq,[m['op'] for m in ops(b)]==(['hand-over','complete'] if seq==255 else ['hand-over']),b.logs[-4:])
for seq,site,scene in [(4,4297161,8),(5,4297163,14)]:
    b = bridge(155,active=[(66476,seq)],level=40)
    talk(b,obj(site),66476)
    check('letter search %d'%seq,plays(b)==[scene],b.logs[-4:])
    ret(b,66476,scene,[0,0])
    check('letter evidence %d'%seq,[(m['op'],m.get('instance')) for m in ops(b)]==[('interact',site)],b.logs[-4:])

snow = dict(TRIAL, QUEST_TRIAL='66475', QUEST_RANGE='1', QUEST_EOBJ='1', QUEST_EVENT_ENEMIES='1', QUEST_REPORT_TRADE='1')
for key in ('QUEST_RANGE','QUEST_RANGE_FALLBACK','QUEST_EOBJ','QUEST_VARS','QUEST_EVENT_ENEMIES','QUEST_REPORT_TRADE'):
    env(**dict(snow, **{key:'0'}))
    b = bridge(155,completed=[66474],level=40)
    check('snow closed '+key,66475 not in b.evflow.plans.quests)
env(**snow)
b = bridge(155,completed=[66474],level=40)
check('snow offer',available(66475),b.build_logs[-4:])
b = bridge(155,active=[(66475,1)],level=40)
centre = (-486.58,150.072,-315.876)
bf.rgf.on_pos(b,centre,1)
check('snow range',[m.get('levelRow') for m in ops(b)]==[4297079],b.logs[-4:])
answer(b,accepted=False,reason='outside-snow-range')
bf.rgf.on_pos(b,centre,2)
check('snow retry',len(ops(b))==2 and not plays(b))
answer(b,entry=entry(66475,1))
check('snow notice',plays(b)==[2],b.logs[-4:])
ret(b,66475,2,[0,0])
for seq,n,site,scene in [(1,0,4297129,3),(1,2,4297129,3),(1,3,4297129,3),(2,0,4330878,6)]:
    b = bridge(155,active=[(66475,seq)],level=40)
    b.r_quest_update(dict(type='quest-update',entry=entry(66475,seq,counters={'UI8AL':n})))
    talk(b,obj(site),66475)
    check('snow scene %d/%d'%(seq,n),plays(b)==[scene],b.logs[-4:])
    ret(b,66475,scene,[0,0])
    check('snow credit %d/%d'%(seq,n),[(m['op'],m.get('instance')) for m in ops(b)]==
          ([('interact',site)] if seq==2 or n==3 else []),b.logs[-4:])
b = bridge(155,active=[(66475,255)],level=40)
talk(b,obj(4261630),66475)
ret(b,66475,10,[1,0,0])
check('snow trade',[m['op'] for m in ops(b)]==['hand-over'],b.logs[-4:])
answer(b,entry=entry(66475,255))
ret(b,66475,11,[1,0,0])
check('snow reward',plays(b)==[10,11] and [m['op'] for m in ops(b)]==['hand-over','complete'],b.logs[-4:])

meals = dict(TRIAL, QUEST_TRIAL='66463', QUEST_EOBJ='1', QUEST_EVENT_ENEMIES='1', QUEST_REPORT_TRADE='1')
for key,value in [('QUEST_VARS_COMPLETE','first'),('QUEST_VARS_SEED','off'),('QUEST_EOBJ','0'),
                  ('QUEST_EVENT_ENEMIES','0'),('QUEST_ALLOW_HANDOVER','0'),('QUEST_REPORT_TRADE','0')]:
    env(**dict(meals, **{key:value}))
    b = bridge(155,completed=[66460],level=39)
    check('meals closed '+key,66463 not in b.evflow.plans.quests)
env(**meals)
for qid,level,prev in [(66463,39,66460),(69405,39,66463),(66474,40,69405)]:
    b = bridge(155,completed=[prev],level=level)
    check('meals offer %d'%qid,available(qid),b.build_logs[-4:])
b = bridge(155,active=[(66463,1)],level=39)
talk(b,obj(4293213),66463)
check('meals spring',plays(b)==[3],b.logs[-4:])
ret(b,66463,3,[0,0])
check('meals search',[(m['op'],m.get('instance')) for m in ops(b)]==[('interact',4293213)],b.logs[-4:])
for qid,seq,site,head,after in [(66463,2,4261551,4,3),(66463,3,4261554,6,3),(66463,3,4261555,8,3),
                               (66463,3,4261556,10,4),(66463,255,4308372,13,255),(69405,255,4261600,2,255)]:
    b = bridge(155,active=[(qid,seq)],level=39)
    talk(b,obj(site),qid)
    ret(b,qid,head,[0,0,0])
    check('meals cancel %d'%head,not ops(b) and not b.evflow.open,b.logs[-4:])
    talk(b,obj(site),qid)
    ret(b,qid,head,[1,0,0])
    check('meals trade %d'%head,[m['op'] for m in ops(b)]==['hand-over'],b.logs[-4:])
    answer(b,entry=entry(qid,after))
    check('meals continuation %d'%head,plays(b)==[head,head,head+1],b.logs[-4:])
    ret(b,qid,head+1,([1,1,0,0] if qid==66463 else [1,0,0]) if seq==255 else [0,0])
    check('meals finish %d'%head,[m['op'] for m in ops(b)]==(['hand-over','complete'] if seq==255 else ['hand-over']),b.logs[-4:])
for qid,seq,site,scene in [(66463,4,4261551,12),(66474,1,4261609,2),(66474,1,4261590,3),
                          (66474,1,4261551,4),(66474,1,4309817,5),(66474,255,4261630,6)]:
    b = bridge(155,active=[(qid,seq)],level=40)
    talk(b,obj(site),qid)
    check('meals scene %d'%site,plays(b)==[scene],b.logs[-4:])
    ret(b,qid,scene,[1,0,0] if seq==255 else [0,0])
    check('meals op %d'%site,[m['op'] for m in ops(b)]==['complete' if seq==255 else 'talk'],b.logs[-4:])

guardian = dict(TRIAL, QUEST_TRIAL='69406', QUEST_EOBJ='1', QUEST_EVENT_ENEMIES='1', QUEST_REPORT_TRADE='1')
for key in ('QUEST_EOBJ','QUEST_EVENT_ENEMIES','QUEST_VARS','QUEST_REPORT_TRADE','QUEST_ALLOW_HANDOVER'):
    env(**dict(guardian, **{key:'0'}))
    b=bridge(138,completed=[66503],level=43)
    check('guardian closed '+key,69406 not in b.evflow.plans.quests)
env(**guardian)
for qid,prev,zone,site in [(69406,66503,138,4266607),(66511,69406,133,4265786)]:
    b=bridge(zone,completed=[prev],level=43)
    check('guardian offer %d'%qid,available(qid),b.build_logs[-4:])
    talk(b,obj(site),qid)
    ret(b,qid,0,[1,0,0])
    check('guardian accept %d'%qid,[o['op'] for o in ops(b)]==['accept'],b.logs[-4:])
    if ops(b):
        answer(b,entry=entry(qid,1 if qid==69406 else 255))
        ret(b,qid,1,[0,0])
        check('guardian intro %d'%qid,plays(b)==[0,1] and not b.evflow.open,b.logs[-4:])
b=bridge(133,active=[(69406,1)],level=43)
talk(b,obj(4265786),69406)
ret(b,69406,2,[0,0])
check('guardian directions',plays(b)==[2] and [o['op'] for o in ops(b)]==['talk'],b.logs[-4:])
b=bridge(148,active=[(69406,2)],level=43)
for choice in (0,1,2003020,2003019):
    talk(b,obj(4300667),69406)
    ret(b,69406,3,[choice,0,0])
    check('guardian item %d'%choice,[(o.get('instance'),o.get('eventItem')) for o in ops(b)]==
          ([(4300667,2003019)] if choice==2003019 else []),b.logs[-4:])
for qid,zone,site,head,item in [(69406,133,4265786,7,0),(66511,132,4265780,2,3868)]:
    b=bridge(zone,active=[(qid,255)],level=43)
    talk(b,obj(site),qid)
    ret(b,qid,head,[0,0,0])
    check('guardian cancel %d'%qid,not ops(b) and not b.evflow.open,b.logs[-4:])
    talk(b,obj(site),qid)
    ret(b,qid,head,[1,0,0])
    check('guardian trade %d'%qid,[o['op'] for o in ops(b)]==['hand-over'],b.logs[-4:])
    if ops(b):
        answer(b,entry=entry(qid,255))
        ret(b,qid,head+1,[1,item,0,0])
        check('guardian report %d'%qid,plays(b)==[head,head,head+1] and ops(b)[-1]['op']=='complete'
              and ops(b)[-1].get('choice')==item,b.logs[-4:])

patrol63 = dict(TRIAL, QUEST_TRIAL='66540', QB63='1', QUEST_EOBJ='1', QUEST_EMOTE='1')
for key,value in [('QB63','0'),('QB_BIND','strict'),('DUTY','0'),('QB_PROMPT','0'),('QUEST_BATTLE','prompt'),
                  ('QUEST_EOBJ','0'),('QUEST_EMOTE','0'),('QUEST_VARS','0'),('QUEST_VARS_SEED','off')]:
    env(**dict(patrol63, **{key:value}))
    b=bridge(156,completed=[66537,69407],level=46)
    check('QB63 closed '+key,66540 not in b.evflow.plans.quests)
env(**patrol63)
for done in ([66537],[69407],[66537,69407]):
    b=bridge(156,completed=done,level=46)
    check('QB63 offer '+str(done),bool(available(66540))==(len(done)==2),b.build_logs[-4:])
for seq,site in [(1,4302067),(2,4300142),(255,4302067)]:
    b=bridge(156,active=[(66540,seq)],level=46)
    talk(b,obj(site),66540)
    check('QB63 blocked %d/%d'%(seq,site),not plays(b) and not ops(b),b.logs[-4:])
for item,selection in (([],0),([2000766],0),([2000771],0),([2000771],1)):
    b=bridge(156,active=[(66540,2)],level=46)
    talk(b,obj(4302067),66540)
    check('QB63 site',plays(b)==[11],b.logs[-4:])
    ret(b,66540,11,item)
    if item!=[2000771]:
        check('QB63 missing selection',not ops(b) and not b.evflow.open,b.logs[-4:])
        continue
    check('QB63 prompt',plays(b)==[11,12] and not ops(b),b.logs[-4:])
    client_ct(b,ct(slot=0,kind=10,qb=63,p4=1))
    req=qops(b,'battle-check')
    check('QB63 check',len(req)==1 and (req[0]['seq'],req[0]['eobj'],req[0]['instance'])==(2,2002329,4302067),b.logs[-4:])
    if not req: continue
    check_answer(b,True)
    ret(b,66540,12,[selection,0,0])
    check('QB63 choice %d'%selection,[(x['eobj'],x['instance'],x.get('eventItem')) for x in qops(b,'battle-enter')]==[(2002329,4302067,2000771)]*selection and not qops(b,'interact'),b.logs[-4:])
b=bridge(156,active=[(66540,255)],level=46)
talk(b,obj(4321520),66540)
ret(b,66540,20,[1,0,0])
check('QB63 report',[m['op'] for m in ops(b)]==['complete'],b.logs[-4:])

workshop63 = dict(patrol63, ROOM_WARP='1', WORKSHOP_TRIAL='1')
for setting,seq in [({'ROOM_WARP':'0'},255),({'WORKSHOP_TRIAL':'0'},255),({},2)]:
    env(**dict(workshop63,**setting))
    b=bridge(156,active=[(66540,seq)],level=46)
    talk(b,obj(4264514),66540)
    check('workshop closed '+str(setting),not plays(b) and not b.evflow.open,b.logs[-4:])
env(**workshop63)
for params,status,expected in [([],0,0),([0],0,0),([1,1],0,0),([1],53,0),([1],0,1)]:
    b=bridge(156,active=[(66540,255)],level=46)
    talk(b,obj(4264514),66540)
    check('workshop confirm',plays(b)==[21],b.logs[-4:])
    ret(b,66540,21,params+[0,0],status)
    ret(b,66540,21,[1,0,0])
    moves=[m for m in b.link.msgs if m.get('type')=='workshop-entry']
    check('workshop decision %s/%d'%(params,status),len(moves)==expected and not ops(b) and not b.evflow.open,b.logs[-4:])
env(**patrol63)

escape65 = dict(TRIAL, QUEST_TRIAL='66057', QB65='1', ROOM_WARP='1', WORKSHOP_TRIAL='1', QUEST_EMOTE='1', QUEST_EOBJ='1')
env(**escape65)
for selection in (0,1):
    b=bridge(156,completed=[66541],level=46)
    talk(b,obj(4264514),66057)
    ret(b,66057,3,[selection,0,0])
    moves=[m for m in b.link.msgs if m.get('type')=='workshop-entry']
    check('QB65 workshop',plays(b)==[3] and moves==[dict(type='workshop-entry',questId=66057,scene=3)]*selection,b.logs[-4:])
    b=bridge(335,active=[(66057,5)],level=46)
    talk(b,obj(4305420),66057)
    check('QB65 tower',plays(b)==[35],b.logs[-4:])
    client_ct(b,ct(slot=0,kind=10,qb=65,p4=1))
    req=qops(b,'battle-check')
    check('QB65 check',len(req)==1 and (req[0]['seq'],req[0]['eobj'],req[0]['instance'])==(5,2002376,4305420) and not qops(b,'battle-enter'),b.logs[-4:])
    if req:
        check_answer(b,True)
        ret(b,66057,35,[selection,0,0])
        check('QB65 choice',[(x['eobj'],x['instance']) for x in qops(b,'battle-enter')]==[(2002376,4305420)]*selection and not qops(b,'interact'),b.logs[-4:])
for status in (0,1):
    b=bridge(130,active=[(66057,6)],level=46,keep_entry=True)
    check('QB65 landing',plays(b)==[40] and not ops(b) and b.evflow.escape_arrival() is None,b.logs[-4:])
    ret(b,66057,40,[0,0],status=status)
    check('QB65 landing result',[(m['op'],m['questId']) for m in ops(b)]==([] if status else [('room-arrival',66057)]),b.logs[-4:])

for seq,scene in [(2,14),(3,26),(4,31),(5,36)]:
    for choice in (0,1):
        b=bridge(156,active=[(66057,seq)],level=46)
        talk(b,obj(4298768),66057)
        ret(b,66057,scene,[choice,0,0])
        check('QB65 reentry %d/%d'%(seq,choice),plays(b)==[scene] and not ops(b) and
              len([m for m in b.link.msgs if m.get('type')=='escape-move'])==choice,b.logs[-4:])
for choice in (0,1):
    b=bridge(335,active=[(66057,4)],level=46)
    b.r_quest_update(dict(type='quest-update',entry=entry(66057,4,counters={'UI8BH':1})))
    talk(b,obj(4273822),66057)
    ret(b,66057,29,[choice,0,0])
    check('QB65 key',plays(b)==[29] and [m['op'] for m in ops(b)]==['hand-over']*choice,b.logs[-4:])
    if choice and ops(b):
        answer(b,entry=entry(66057,5))
        ret(b,66057,30,[0,0])
        check('QB65 trade move',plays(b)==[29,30] and any(m.get('type')=='escape-move' for m in b.link.msgs),b.logs[-5:])
b=bridge(156,active=[(66057,1)],level=46)
talk(b,obj(4298768),66057)
ret(b,66057,8,[0,0])
check('QB65 entry',plays(b)==[8] and len(ops(b))==1,b.logs[-4:])
if ops(b):
    answer(b,entry=entry(66057,2))
    check('QB65 entry move',any(m.get('type')=='escape-move' for m in b.link.msgs),b.logs[-4:])

for seq,site,npc in [(2,4273826,1006567),(2,4273827,1006568),(2,4273828,1006569),(3,4317487,1007611)]:
    b=bridge(335,active=[(66057,seq)],level=46)
    check('QB65 salute target %d'%site,bf.stn.emote_target(b,obj(site))==str(npc))
    talk(b,obj(site),66057)
    check('QB65 no talk credit %d'%site,not plays(b) and not ops(b) and not b.evflow.open,b.logs[-4:])
b=bridge(335,active=[(66057,4)],level=46)
b.r_quest_update(dict(type='quest-update',entry=entry(66057,4,counters={'UI8BH':1})))
talk(b,obj(4273822),66057)
ret(b,66057,29,[1,0,0])
if ops(b):
    answer(b,accepted=False,reason='wrong-key')
check('QB65 refused key',len(ops(b))==1 and plays(b)==[29] and not b.evflow.open and
      not any(m.get('type')=='escape-move' for m in b.link.msgs),b.logs[-4:])
for qid,zone,site,scene in [(66057,130,4264487,41),(66058,212,4259225,6)]:
    if qid==66058:
        env(**dict(TRIAL,QUEST_TRIAL='66058'))
    for choice in (0,1):
        b=bridge(zone,active=[(qid,255)],level=46)
        talk(b,obj(site),qid)
        ret(b,qid,scene,[choice,0,0])
        check('report %d/%d'%(qid,choice),plays(b)==[scene] and [x['op'] for x in ops(b)]==['complete']*choice,b.logs[-4:])
for done in ([],[66057]):
    b=bridge(130,completed=done,level=46)
    check('council available '+str(done),available(66058)==bool(done),b.build_logs[-5:])
    if done:
        talk(b,obj(4264487),66058)
        ret(b,66058,0,[1,0,0])
        if ops(b):
            answer(b,entry=entry(66058,1))
            ret(b,66058,1,[0,0])
        check('council offer',plays(b)==[0,1] and not b.evflow.open,b.logs[-4:])
for cancel in (3,4,5,None):
    b=bridge(131,active=[(66058,1)],level=46)
    talk(b,obj(2621121),66058)
    for scene in (3,4,5):
        ret(b,66058,scene,[0,0],status=53 if scene==cancel else 0)
        if scene==cancel: break
    check('council scenes '+str(cancel),plays(b)==list(range(3,(cancel or 5)+1)) and
          [x['op'] for x in ops(b)]==([] if cancel else ['talk']),b.logs[-5:])

morale49 = dict(TRIAL,QUEST_TRIAL='69408',QUEST_EMOTE='1')
env(**dict(morale49,QUEST_EMOTE='0'))
b=bridge(147,completed=[66573],level=49)
check('morale closed',not available(69408))
env(**morale49)
b=bridge(140,completed=[70057],level=49)
check('road available',available(66573),b.build_logs[-3:])
talk(b,obj(4265821),66573)
ret(b,66573,0,[1,0,0])
check('road accept',[o['op'] for o in ops(b)]==['accept'],b.logs[-3:])
b=bridge(147,active=[(66573,255)],level=49)
talk(b,obj(4268906),66573)
ret(b,66573,2,[1,0,0])
check('road report',[o['op'] for o in ops(b)]==['complete'],b.logs[-3:])
b=bridge(147,completed=[66573],level=49)
check('morale available',available(69408),b.build_logs[-4:])
talk(b,obj(4268906),69408)
ret(b,69408,0,[1,0,0])
check('morale accept',[o['op'] for o in ops(b)]==['accept'],b.logs[-3:])
b=bridge(147,active=[(69408,1)],level=49)
talk(b,obj(4269927),69408)
ret(b,69408,2,[0,0])
check('morale briefing',[o['op'] for o in ops(b)]==['talk'],b.logs[-3:])
for soldier,site in enumerate((4269961,4269983,4269984),1006648):
    b=bridge(147,active=[(69408,2)],level=49)
    check('morale target %d'%site,bf.stn.emote_target(b,obj(site))==str(soldier))
    talk(b,obj(site),69408)
    check('morale no talk credit %d'%site,not ops(b) and not b.evflow.open,b.logs[-3:])
b=bridge(147,active=[(69408,255)],level=49)
talk(b,obj(4269938),69408)
ret(b,69408,25,[0,17,19])
check('morale decline reward',not ops(b) and not b.evflow.open,b.logs[-3:])
for option in range(4):
    b=bridge(147,active=[(69408,255)],level=49)
    talk(b,obj(4269938),69408)
    # Two Lua values followed by the two handler tail words.
    ret(b,69408,25,[1,option,17,19])
    check('morale reward %d'%option,[(o['op'],o['choice']) for o in ops(b)]==[('complete',option)],b.logs[-3:])

fort_cfg=dict(TRIAL,QUEST_TRIAL='69409',DUTY_CASTRUM_TRIAL='1')
for off in ('DUTY_CASTRUM_TRIAL','DUTY_COMBAT','DUTY','SCENES_NEW'):
    env(**dict(fort_cfg,**{off:'0'}))
    check('fort closed '+off,69409 not in bridge(147,level=50).evflow.plans.quests)
env(**fort_cfg)
b=bridge(147,completed=[69408],level=50)
check('fort available',available(69409),b.build_logs[-4:])
talk(b,obj(4269938),69409)
ret(b,69409,0,[1,0,0])
check('fort accept',[o['op'] for o in ops(b)]==['accept'],b.logs[-4:])
b=bridge(147,active=[(69409,1)],level=50)
talk(b,obj(4270118),69409)
ret(b,69409,2,[0,0])
check('fort briefing',[o['op'] for o in ops(b)]==['talk'],b.logs[-4:])
b=bridge(147,active=[(69409,255)],level=50)
talk(b,obj(4270118),69409)
ret(b,69409,13,[1,0,17,19])
check('fort report',[(o['op'],o['choice']) for o in ops(b)]==[('complete',0)],b.logs[-4:])

# Run through the real opt-in trial, without injecting a plan or a win.
env(**TRIAL)
b=bridge(140,active=[(70057,4)],level=49,keep_entry=True)
check('west closed by default',70057 not in b.evflow.plans.quests and not plays(b) and not ops(b))
env(**dict(TRIAL, QUEST_TRIAL='70057', QB5060='1', QUEST_EOBJ='1', QUEST_EOBJ_SPAWN='1'))
for zone,seq,status in [(1049,4,0),(147,4,0),(140,3,0),(140,4,53),(140,4,0)]:
    b=bridge(zone,active=[(70057,seq)],level=49,keep_entry=True)
    if zone == 1049:
        check('west arena has no NPC arrival', not plays(b) and not ops(b))
        continue
    check('west trial enabled',70057 in b.evflow.plans.quests)
    if zone!=140 or seq!=4:
        check('west no early arrival',not plays(b) and not ops(b))
        continue
    check('west return once',plays(b)==[11] and b.evflow.archon_arrival() is None and not ops(b))
    ret(b,70057,11,[0,0],status=status)
    check('west return status %d'%status,[(x['op'],x['questId'],x.get('seq'),x.get('scene')) for x in ops(b)]
          ==([] if status else [('room-arrival',70057,4,11)]))
    if not status and ops(b):
        answer(b,entry=entry(70057,255))
    check('west return released',not b.evflow.open)
# Use the trial data for arrivals. Never infer a clear from a zone sync.
final_cfg=dict(TRIAL,QUEST_TRIAL='70058',QB5061='1',DUTY_PRAETORIUM_TRIAL='1',DUTY_ULTIMA_TRIAL='1')
env(**final_cfg)
b=bridge(147,completed=[69409],level=50)
check('finale available',available(70058),b.build_logs[-4:])
talk(b,obj(4270118),70058)
ret(b,70058,0,[1,0,0])
check('finale accept',[o['op'] for o in ops(b)]==['accept'],b.logs[-4:])
b=bridge(147,active=[(70058,1)],level=50)
talk(b,obj(4270160),70058)
ret(b,70058,2,[0,0])
check('finale briefing',[o['op'] for o in ops(b)]==['talk'],b.logs[-4:])
b=bridge(212,active=[(70058,255)],level=50)
talk(b,obj(4259227),70058)
ret(b,70058,36,[1,0,17,19])
check('finale report',[o['op'] for o in ops(b)]==['complete'],b.logs[-4:])
for seq,zone,scene in [(3,1053,10),(5,1053,19),(7,212,30)]:
    for status in (0,53):
        env(**TRIAL)
        b=bridge(zone,active=[(70058,seq)],level=50)
        check('finale closed %d'%seq,b.evflow.finale_arrival() is None and not ops(b))
        env(**final_cfg)
        # The first quest-state already plays arrival. Keep those packets and assert no second play.
        b=bridge(zone,active=[(70058,seq)],level=50,keep_entry=True)
        check('finale arrival %d'%seq,plays(b)==[scene] and not ops(b) and b.evflow.finale_arrival() is None,b.logs[-4:])
        ret(b,70058,scene,[0,0],status=status)
        check('finale return %d/%d'%(seq,status),[(m['op'],m['questId']) for m in ops(b)]==
              ([] if status else [('room-arrival',70058)]),b.logs[-4:])
        if not status and ops(b):
            answer(b,entry=entry(70058,255 if seq==7 else seq+1))
        check('finale released %d/%d'%(seq,status),not b.evflow.open,b.logs[-4:])
    b=bridge(212 if zone==1053 else 1053,active=[(70058,seq)],level=50)
    check('finale wrong room %d'%seq,b.evflow.finale_arrival() is None and not ops(b))

for qid,seq,zone,site,guide,cfc in [(69409,2,147,4374399,1900559,15),
                                     (70058,2,147,4374400,1900806,16),
                                     (70058,4,1053,9168841,1900807,830)]:
    def guide_bridge(stage, wire='finder'):
        env(**dict(final_cfg if qid==70058 else fort_cfg,DUTY_WIRE=wire,DUTY='1'))
        conn=bridge(zone,active=[(qid,stage)],level=50)
        # Match BridgeConn on a live link. A detached or replaced connection must not queue.
        conn.link.conn=conn
        return conn
    for wire in ('','finder-auto,finder','finder-log'):
        b=guide_bridge(seq,wire)
        talk(b,obj(site),guide)
        check('guide off %d/%s'%(cfc,wire),not b.link.msgs and not b.evflow.open,b.logs[-4:])
    b=guide_bridge(seq-1)
    arrival=b.evflow.open.get(qid)
    check('guide prior arrival %d'%cfc,(arrival is not None)==(cfc==830))
    talk(b,obj(site),guide)
    check('guide early %d'%cfc,not b.link.msgs and b.evflow.open.get(qid) is arrival
          and len(b.evflow.open)==int(cfc==830),b.logs[-4:])
    for reason,other in (('detached',None),('replaced',object())):
        b=guide_bridge(seq)
        b.link.conn=other
        talk(b,obj(site),guide)
        check('guide %s %d'%(reason,cfc),not b.link.msgs and not b.evflow.open
              and not getattr(b,'duty_finder',None),b.logs[-4:])
    b=guide_bridge(seq)
    talk(b,obj(site+1),guide)
    talk(b,obj(site),1900839)
    check('guide wrong target or other duty %d'%cfc,not b.link.msgs and not b.evflow.open,b.logs[-4:])
    talk(b,obj(site),guide)
    talk(b,obj(site),guide)
    check('guide single registration %d'%cfc,[(m.get('type'),m.get('op'),m.get('cfc')) for m in b.link.msgs]
          ==[('duty-op','register',cfc)] and not b.evflow.open,b.logs[-5:])

def on_disk(path):
    return os.path.isfile(os.path.join(bf.DATA,path))

check('finale present',bf.qtr.finale_files(on_disk))
for path in ('duties/cfc-16.json','duties/cfc-830.json','spawns/encounters/1044.json','spawns/encounters/1048.json',
             'spawns/1044.json','spawns/1048.json','npcs/1053.json','quest-battles/instance-qb5061.json','travel/zone-lines.json'):
    check('finale missing or shadowed '+path,not bf.qtr.finale_files(lambda p: not on_disk(p) if p==path else on_disk(p)))
env(**dict(final_cfg,QB_WIRE='companions'))
check('finale solo after companion quests',70058 in bridge(1053,active=[(70058,6)],level=50).evflow.plans.quests)
for key,val in [('QB_WIRE','companions, NoEnemies'),('DUTY_PRAETORIUM_TRIAL','0'),('DUTY_ULTIMA_TRIAL','0'),('DUTY','0'),('QB5061','0'),('QB_BIND','strict'),('DUTY_COMBAT','0'),('NO_TRAVEL','1')]:
    env(**dict(final_cfg,**{key:val}))
    check('finale closed '+key,70058 not in bridge(1053,active=[(70058,6)],level=50).evflow.plans.quests)
env(**final_cfg)
def final_prompt(zone=1053):
    b=bridge(zone,active=[(70058,6)],level=50)
    check('finale loaded trial',70058 in b.evflow.plans.quests,b.logs[-4:])
    return b

for allowed,choice in [(False,1),(True,0),(True,1)]:
    b=final_prompt()
    talk(b,obj(9164247),70058)
    check('finale prompt only',plays(b)==[24],b.logs[-4:])
    client_ct(b,ct(slot=0,kind=11,qb=5061,p4=1))
    req=qops(b,'battle-check')
    check('finale request',[(m['npc'],m['instance'],m['seq'],m['kind'],m['scene']) for m in req]==[(1039201,9164247,6,11,24)],b.logs[-4:])
    if req:
        check_answer(b,allowed,None if allowed else 'quest-battle-enemies-unbound')
        ret(b,70058,24,[choice,0,0])
        enter=qops(b,'battle-enter')
        check('finale gated %d/%d'%(allowed,choice),[(m['npc'],m['instance'],m['questBattleId'],m['scene'],m['kind'],m['result']) for m in enter]
              ==[(1039201,9164247,5061,24,11,1)]*int(allowed and choice),b.logs[-4:])
        if enter:
            answer(b,accepted=False,reason='quest-battle-busy')
        check('finale retry ready',not b.evflow.open and b.evmirror.active[70058]['seq']==6,b.logs[-4:])
        talk(b,obj(9164247),70058)
        check('finale retry',plays(b)[-1:]==[24] and 70058 in b.evflow.open,b.logs[-4:])
b=final_prompt()
talk(b,obj(9164247),70058)
ret(b,70058,24,[1,0,0])
check('finale no unchecked entry',not ops(b) and not b.evflow.open,b.logs[-4:])
b=final_prompt()
talk(b,obj(1039201),70058)
check('finale no base fallback',not plays(b) and not ops(b),b.logs[-4:])

core64 = dict(TRIAL, QUEST_TRIAL='66541', QB64='1', ROOM_WARP='1', WORKSHOP_TRIAL='1', QUEST_EMOTE='1', QUEST_RANGE='1')
def core_bridge(seq,done=(66540,)):
    return bridge(156,active=[(66541,seq)] if seq else [],completed=done,level=46)

for key,value in [('QB64','0'),('QUEST_RANGE','0'),('QUEST_RANGE_FALLBACK','0'),('QB_BIND','strict'),('DUTY','0'),
                  ('QUEST_ALLOW_HANDOVER','0'),('QUEST_EMOTE','0'),('QUEST_VARS_SEED','off'),('NO_TRAVEL','1'),
                  ('ROOM_WARP','0'),('WORKSHOP_TRIAL','0'),('QB_PROMPT','0')]:
    env(**dict(core64,**{key:value}))
    b=core_bridge(0)
    check('QB64 closed '+key,66541 not in b.evflow.plans.quests)
env(**core64)
b=core_bridge(0)
check('QB64 offer',available(66541),b.build_logs[-5:])
for seq,scene in [(0,2),(1,4),(3,8),(255,51)]:
    for choice in (0,1):
        b=core_bridge(seq)
        talk(b,obj(4264514),66541)
        ret(b,66541,scene,[choice,0,0])
        moves=[m for m in b.link.msgs if m.get('type')=='workshop-entry']
        check('core guide %d/%d'%(seq,choice),plays(b)==[scene] and not ops(b) and
              moves==[dict(type='workshop-entry',questId=66541,scene=scene)]*choice,b.logs[-5:])
for seq,done in [(0,[]),(2,[66540])]:
    b=core_bridge(seq,done)
    talk(b,obj(4264514),66541)
    check('core guide closed %d'%seq,not plays(b) and not ops(b),b.logs[-4:])
for choice in (0,1):
    b=core_bridge(3)
    b.r_quest_update(dict(type='quest-update',entry=entry(66541,3,counters={'UI8BH':1})))
    talk(b,obj(4321522),66541)
    ret(b,66541,6,[choice,0,0])
    check('core trade %d'%choice,plays(b)==[6] and [m['op'] for m in ops(b)]==['hand-over']*choice,b.logs[-5:])
    if choice and ops(b):
        answer(b,entry=entry(66541,4))
        check('core trade continuation',plays(b)==[6,7],b.logs[-4:])

env(**core64)
for seq,scene in [(4,9),(5,17),(6,23),(7,30)]:
    b=core_bridge(seq)
    talk(b,obj(4265704),66541)
    ret(b,66541,scene,[0,0],53)
    check('ride cancel %d'%seq,not ops(b) and not b.link.msgs,b.logs[-4:])
    talk(b,obj(4265704),66541)
    ret(b,66541,scene,[0,0])
    check('ride request %d'%seq,plays(b)==[scene,scene] and not ops(b) and
          [m for m in b.link.msgs if m['type']=='workshop-ride']==[dict(type='workshop-ride',scene=scene)],b.logs[-5:])
for seq,centre in enumerate([(-169.747,14.219,-610.08),(-227.004,13.919,-669.496),(-66.03,3.734,-633.148)],5):
    b=core_bridge(seq)
    bf.rgf.on_pos(b,centre,0)
    check('ride on foot %d'%seq,not ops(b))
    b.r_travel_result(dict(type='travel-result',ctx=0,op='mount',accepted=True,mounted=14,seats=1,order=-1))
    check('ride mount display %d'%seq,b.ride_mount==14 and 'Mount' in names(b),b.logs[-4:])
    bf.rgf.on_pos(b,centre,1)
    bf.rgf.on_pos(b,centre,2)
    check('ride single checkpoint %d'%seq,[x.get('levelRow') for x in ops(b)]==[4322851+seq],b.logs[-5:])
    if ops(b):
        answer(b,accepted=False,reason='outside-workshop-range')
        bf.rgf.on_pos(b,centre,3)
        check('ride retry %d'%seq,len(ops(b))==2,b.logs[-4:])
        answer(b,entry=entry(66541,seq+1))
        bf.rgf.on_pos(b,centre,4)
        check('ride advance %d'%seq,b.evmirror.active[66541]['seq']==seq+1 and len(ops(b))==2,b.logs[-4:])
    b.r_travel_update(dict(type='travel-update',reason='workshop',mounted=0,released=[]))
    check('ride end %d'%seq,b.ride_mount==0 and 'ActorControl' in names(b),b.logs[-4:])
env(**patrol63)

env(**core64)
for selection in (0,1):
    b=core_bridge(10)
    talk(b,obj(4265705),66541)
    check('QB64 prompt',plays(b)==[44],b.logs[-5:])
    client_ct(b,ct(slot=0,kind=10,qb=64,p4=1))
    req=qops(b,'battle-check')
    check('QB64 check',len(req)==1 and (req[0]['seq'],req[0]['npc'])==(10,1006560),b.logs[-4:])
    if not req: continue
    check_answer(b,True)
    ret(b,66541,44,[selection,0,0])
    check('QB64 choice %d'%selection,[(x['npc'],x['questBattleId']) for x in qops(b,'battle-enter')]==[(1006560,64)]*selection and not qops(b,'talk'),b.logs[-4:])
b=core_bridge(255)
talk(b,obj(4321520),66541)
ret(b,66541,50,[1,0,0])
check('QB64 report',[m['op'] for m in ops(b)]==['complete'],b.logs[-5:])

forest11 = dict(TRIAL, QUEST_TRIAL='65981', QB11='1', QUEST_EOBJ='1', QUEST_EOBJ_SPAWN='1', QUEST_REPORT_TRADE='1')
for key,value in [('QB_WIRE','seq=early'),('QB11','0'),('QB_BIND','strict'),('QB_WIRE','noenemies'),('DUTY','0'),('QB_PROMPT','0'),
                  ('QUEST_EOBJ','0'),('QUEST_EOBJ_SPAWN','0'),('QUEST_REPORT_TRADE','0'),('QUEST_VARS_SEED','off')]:
    env(**dict(forest11, **{key:value}))
    b=bridge(148,completed=[65737],level=5)
    check('QB11 closed '+key,65981 not in b.evflow.plans.quests)
env(**forest11)
b=bridge(148,completed=[65737],level=5)
check('QB11 offer',available(65981),b.build_logs[-5:])
for area,seq,site in [(148,1,3802075),(148,2,None),(148,3,4202446),(134,1,None),(148,255,None)]:
    b=bridge(area,active=[(65981,seq)],level=5,keep_entry=True)
    stn.spawn_objects(b)
    layout=[struct.unpack_from('<I',packet,12)[0] for kind,_,packet,_ in b.c.sent if kind=='ObjectSpawn']
    check('QB11 spawn %d/%d'%(area,seq),layout==([site] if site else []) and stn.spawn_objects(b)==0,(layout,b.logs[-4:]))
    if site:
        aid=b.evflow.table.entity_of.get(('eobj',site))
        check('QB11 rotation %d'%seq,aid and abs(b.evflow.table.spawned[aid][1]['yaw']+.769051)<.00001)
        if aid:
            talk(b,aid,65981)
            check('QB11 entity click %d'%seq,plays(b)==[3 if seq==1 else 5],b.logs[-4:])
for area,seq,site in [(148,1,4202446),(148,2,3802075),(148,2,4202446),(148,3,3802075),(134,1,3802075)]:
    b=bridge(area,active=[(65981,seq)],level=5)
    talk(b,obj(site),65981)
    check('QB11 blocked %d/%d/%d'%(area,seq,site),not plays(b) and not ops(b),b.logs[-4:])
for selection in (0,1):
    b=bridge(148,active=[(65981,1)],level=5)
    talk(b,obj(3802075),65981)
    check('QB11 briefing',plays(b)==[3],b.logs[-5:])
    client_ct(b,ct(slot=0,kind=10,qb=11,p4=1))
    req=qops(b,'battle-check')
    check('QB11 check',len(req)==1 and (req[0]['eobj'],req[0]['instance'])==(2000953,3802075) and not qops(b,'battle-enter'),b.logs[-4:])
    if req: check_answer(b,True)
    ret(b,65981,3,[selection,0,0])
    check('QB11 choice %d'%selection,len(qops(b,'battle-enter'))==selection and not qops(b,'interact'),b.logs[-4:])
b=bridge(148,active=[(65981,3)],level=5)
talk(b,obj(4202446),65981)
ret(b,65981,5,[0,0])
check('QB11 recovery',plays(b)==[5] and [(m['eobj'],m['instance']) for m in qops(b,'interact')]==[(2001194,4202446)],b.logs[-6:])
for amount in (0,2):
    b=bridge(148,active=[(65981,255)],level=5)
    b.evmirror.active[65981]=entry(65981,255,counters={'UI8BH':amount,'UI8BL':1})
    talk(b,obj(1145504),65981)
    check('QB11 reject recovered count %d'%amount,not plays(b) and not ops(b) and not b.evflow.open,b.logs[-5:])
for outcome in ('cancel','refuse','retry','accept'):
    b=bridge(148,active=[(65981,255)],level=5)
    recovered=entry(65981,255,counters={'UI8BH':1})
    b.evmirror.active[65981]=recovered
    talk(b,obj(1145504),65981)
    ret(b,65981,9,[int(outcome!='cancel'),0,0])
    if outcome=='cancel':
        check('QB11 cancel trade',plays(b)==[9] and not ops(b) and not b.evflow.open,b.logs[-5:])
        continue
    check('QB11 trade '+outcome,[m['op'] for m in ops(b)]==['hand-over'] and ops(b)[0]['npc']==1000421,b.logs[-5:])
    if not qops(b,'hand-over'):
        continue
    if outcome=='refuse':
        answer(b,accepted=False,reason='investigation-item-required')
        check('QB11 rejected trade stops before reward',plays(b)==[9] and not qops(b,'complete') and not b.evflow.open,b.logs[-5:])
        continue
    answer(b,entry=recovered)
    if outcome=='retry':
        ret(b,65981,10,[0,0,0])
        check('QB11 cancelled reward stays active',not qops(b,'complete') and not b.evflow.open and 65981 in b.evmirror.active,b.logs[-5:])
        talk(b,obj(1145504),65981)
        ret(b,65981,9,[1,0,0])
        if len(qops(b,'hand-over'))==2:
            answer(b,entry=recovered)
    ret(b,65981,10,[1,0,0])
    attempts=2 if outcome=='retry' else 1
    check('QB11 report '+outcome,plays(b)==[9,10]*attempts and [m['op'] for m in ops(b)]==['hand-over']*attempts+['complete'],b.logs[-5:])

b=bridge(148,completed=[65737],level=5)
check('69390 requires forest report',not available(69390))
b=bridge(148,completed=[65737,65981],level=5)
check('69390 unlocked by forest report',available(69390))
talk(b,obj(1145504),69390)
ret(b,69390,0,[1,0,0])
if qops(b,'accept'):
    answer(b,entry=entry(69390,1))
if plays(b)==[0,1]:
    ret(b,69390,1,[0,0])
check('69390 offer and accept',69390 in b.evmirror.active and not b.evflow.open and plays(b)==[0,1] and [o['op'] for o in ops(b)]==['accept'],b.logs[-4:])
for confirm,reward in [(0,0),(1,0),(1,1)]:
    b=bridge(148,active=[(69390,255)],level=5)
    eggs=entry(69390,255,counters={'UI8BH':3})
    b.evmirror.active[69390]=eggs
    talk(b,obj(1145816),69390)
    ret(b,69390,2,[confirm,0,0])
    trade=qops(b,'hand-over')
    check('69390 trade %d/%d'%(confirm,reward),len(trade)==confirm and
          (not trade or (trade[0]['npc']==1000449 and [x['eventItemId'] for x in trade[0].get('items',[])]==[2003025])),trade)
    if trade:
        answer(b,entry=eggs)
        ret(b,69390,3,[reward,0,0])
    check('69390 report %d/%d'%(confirm,reward),plays(b)==[2]+[3]*confirm and
          [o['op'] for o in ops(b)]==['hand-over']*confirm+['complete']*reward,b.logs[-5:])

survey65711=dict(forest11,QUEST_TRIAL='65981,65711')
for key in ('QUEST_EOBJ','QUEST_EOBJ_SPAWN','QUEST_VARS','QUEST_REPORT_TRADE','QUEST_ALLOW_HANDOVER'):
    env(**dict(survey65711,**{key:'0'}))
    b=bridge(148,completed=[69390],level=5)
    check('65711 closed '+key,65711 not in b.evflow.plans.quests)
env(**survey65711)
b=bridge(148,completed=[69390],level=5)
check('65711 available',available(65711),b.build_logs[-6:])
talk(b,obj(1145816),65711)
ret(b,65711,0,[1,0,0])
check('65711 offer',plays(b)==[0] and len(qops(b,'accept'))==1,b.logs[-4:])
for site,base,scene in [(2538891,2000141,1),(2648853,2000147,2),(2648854,2000148,99),(2648855,2000149,100)]:
    b=bridge(148,active=[(65711,1)],level=5,keep_entry=True)
    stn.spawn_objects(b)
    aid=b.evflow.table.entity_of.get(('eobj',site))
    check('65711 placement %d'%site,aid and stn.spawn_objects(b)==0,b.logs[-4:])
    if aid:
        talk(b,aid,65711)
        ret(b,65711,scene,[0,0])
        check('65711 search %d'%site,plays(b)==[scene] and
              [(x['eobj'],x['instance']) for x in qops(b,'interact')]==[(base,site)],b.logs[-5:])
for accepted,pick in ((0,0),(1,3008),(1,3000),(1,5824)):
    b=bridge(148,active=[(65711,255)],level=5)
    goods=entry(65711,255,counters={'UI8BH':1,'UI8BL':2,'UI8CH':1})
    b.evmirror.active[65711]=goods
    talk(b,obj(1161162),65711)
    ret(b,65711,5,[accepted,0,0])
    trades=qops(b,'hand-over')
    check('65711 trade %d'%accepted,len(trades)==accepted and (not trades or
          [(i['eventItemId'],i['count']) for i in trades[0]['items']]==[(2000141,1),(2000146,2),(2000147,1)]),b.logs[-4:])
    if trades:
        answer(b,entry=goods)
        ret(b,65711,92,[1,pick,0,0])
    check('65711 report %d'%accepted,plays(b)==[5]+[92]*accepted and
          [o['choice'] for o in qops(b,'complete')]==[pick]*accepted,b.logs[-5:])

nest69391=dict(forest11,QUEST_TRIAL='65981,65711,69391')
for key in ('QUEST_EOBJ','QUEST_EOBJ_SPAWN','QUEST_VARS','QUEST_REPORT_TRADE','QUEST_ALLOW_HANDOVER'):
    env(**dict(nest69391,**{key:'0'}))
    b=bridge(148,completed=[65711],level=5)
    check('69391 closed '+key,69391 not in b.evflow.plans.quests)
env(**nest69391)
b=bridge(148,completed=[65711],level=5)
check('69391 available',available(69391),b.build_logs[-5:])
talk(b,obj(1161162),69391)
ret(b,69391,0,[1,0,0])
if qops(b,'accept'): answer(b,entry=entry(69391,1))
if plays(b)==[0,1]: ret(b,69391,1,[0,0])
check('69391 accepted',plays(b)==[0,1] and not b.evflow.open and 69391 in b.evmirror.active,b.logs[-4:])
for before in range(4):
    b=bridge(148,active=[(69391,1)],level=5)
    b.evmirror.active[69391]=entry(69391,1,counters={'UI8BH':before})
    stn.spawn_objects(b)
    aid=b.evflow.table.entity_of.get(('eobj',1450121))
    check('69391 spawn',aid and not stn.spawn_objects(b),b.logs[-4:])
    if aid:
        talk(b,aid,69391)
        ret(b,69391,3,[0,0])
        check('69391 pickup after %d'%before,plays(b)==[3] and
              [(x['eobj'],x['instance']) for x in qops(b,'interact')]==[(2000010,1450121)],b.logs[-5:])
b=bridge(148,level=5)
b.evmirror.active[69391]=entry(69391,1,counters={'UI8AL':1,'UI8BL':1})
check('69391 no respawn',not stn.spawn_objects(b))
talk(b,obj(1450121),69391)
check('69391 duplicate ignored',not plays(b) and not ops(b))
b=bridge(148,active=[(69391,2)],level=5)
talk(b,obj(1161162),69391)
ret(b,69391,4,[0,0])
check('69391 return',plays(b)==[4] and len(qops(b,'talk'))==1,b.logs[-5:])
for accepted in (0,1):
    b=bridge(148,active=[(69391,255)],level=5)
    b.evmirror.active[69391]=entry(69391,255,counters={'UI8BH':1})
    talk(b,obj(1145490),69391)
    ret(b,69391,5,[accepted,0,0])
    trade=qops(b,'hand-over')
    check('69391 trade',len(trade)==accepted and (not trade or trade[0]['items'][0]['eventItemId']==2003026),b.logs[-4:])
    if trade:
        answer(b,entry=entry(69391,255,counters={'UI8BH':1}))
        ret(b,69391,6,[1,5824,0,0])
    check('69391 reward',plays(b)==[5]+[6]*accepted and [o['choice'] for o in qops(b,'complete')]==[5824]*accepted,b.logs[-4:])

rescue15=dict(TRIAL,QUEST_TRIAL='65665')
for change in (dict(QB_PROMPT='0'),dict(QUEST_VARS='0'),dict(QB_BIND='strict'),dict(QB_WIRE='seq=early'),dict(QB_WIRE='noenemies')):
    env(**dict(rescue15,**change))
    b=bridge(148,completed=[69391],level=9)
    check('QB15 closed '+str(change),65665 not in b.evflow.plans.quests)
env(**rescue15)
b=bridge(148,completed=[69391],level=9)
check('QB15 available',available(65665),b.build_logs[-5:])
for i in range(5):
    b=bridge(148,active=[(65665,2)],level=9)
    scene=4+3*i
    talk(b,obj(1475678+i),65665)
    ret(b,65665,scene,[0,0])
    check('QB15 rescue %d'%i,plays(b)==[scene] and [o['npc'] for o in qops(b,'talk')]==[1000512+i],b.logs[-5:])
b=bridge(148,active=[(65665,2)],level=9)
talk(b,obj(1699226),65665)
check('QB15 no early battle',not ops(b) and 19 not in plays(b),b.logs[-4:])
for selection in (0,1):
    b=bridge(148,active=[(65665,3)],level=9)
    talk(b,obj(1699226),65665)
    check('QB15 prompt',plays(b)==[19],b.logs[-5:])
    client_ct(b,ct(qb=15))
    check('QB15 precheck',len(qops(b,'battle-check'))==1 and not qops(b,'battle-enter'),b.logs[-4:])
    if qops(b,'battle-check'): check_answer(b,True)
    ret(b,65665,19,[selection,0,0])
    check('QB15 answer %d'%selection,len(qops(b,'battle-enter'))==selection and not qops(b,'talk'),b.logs[-4:])
for area,seq,site,scene,action in [(148,1,1145864,2,'talk'),(148,5,1145864,24,'talk'),(132,255,1140490,25,'complete')]:
    b=bridge(area,active=[(65665,seq)],level=9)
    talk(b,obj(site),65665)
    ret(b,65665,scene,[1,0,0])
    check('QB15 report %d'%seq,plays(b)==[scene] and len(qops(b,action))==1,b.logs[-5:])

env(**dict(forest11,QUEST_TRIAL='65981,65711,69391,65665,65913'))
for forest_id,prior,area,issuer,receiver,final_scene,items in (
        (65712,65665,132,1140490,1145876,1,(3318,3316,5824)),
        (65912,65712,148,1145876,1317430,3,(3016,3015,5824)),
        (65913,65912,148,3636767,3637589,5,(2662,2661,5824))):
    b=bridge(area,completed=[prior],level=10)
    talk(b,obj(issuer),forest_id)
    ret(b,forest_id,0,[1,0,0])
    check('%d offer'%forest_id,plays(b)==[0] and len(qops(b,'accept'))==1,b.logs[-4:])
    for pick in items:
        b=bridge(148,active=[(forest_id,255)],level=10)
        talk(b,obj(receiver),forest_id)
        ret(b,forest_id,final_scene,[1,pick,0,0])
        check('%d reward %d'%(forest_id,pick),plays(b)==[final_scene] and not qops(b,'hand-over') and
              [o['choice'] for o in qops(b,'complete')]==[pick],b.logs[-5:])
b=bridge(148,active=[(65912,1)],level=10)
talk(b,obj(1317430),65912)
ret(b,65912,1,[0,0])
check('65912 briefing',plays(b)==[1] and len(qops(b,'talk'))==1,b.logs[-4:])
for offset,site in enumerate((3800559,3800562,3800569,3800617)):
    b=bridge(148,active=[(65913,1)],level=10,keep_entry=True)
    stn.spawn_objects(b)
    aid=b.evflow.table.entity_of.get(('eobj',site))
    check('65913 placement %d'%site,aid and stn.spawn_objects(b)==0,b.logs[-4:])
    if aid:
        talk(b,aid,65913)
        ret(b,65913,offset+1,[0,0])
        check('65913 clear %d'%site,plays(b)==[offset+1] and
              [(o['eobj'],o['instance']) for o in qops(b,'interact')]==[(2000748+offset,site)],b.logs[-4:])

pouch_env=dict(forest11,QUEST_TRIAL='65981,65711,69391,65665,65913,65915')
env(**pouch_env)
b=bridge(148,completed=[65913],level=10)
talk(b,obj(3637589),65915)
ret(b,65915,0,[1,0,0])
check('65915 offer',plays(b)==[0] and len(qops(b,'accept'))==1,b.logs[-4:])
b=bridge(148,active=[(65915,1)],level=10)
talk(b,obj(1317430),65915)
ret(b,65915,1,[0,0])
check('65915 briefing',plays(b)==[1] and len(qops(b,'talk'))==1,b.logs[-4:])
for site,scene in ((3687683,4),(3687684,3)):
    b=bridge(148,active=[(65915,2)],level=10,keep_entry=True)
    stn.spawn_objects(b)
    aid=b.evflow.table.entity_of.get(('eobj',site))
    check('65915 site %d'%site,bool(aid),b.logs[-4:])
    if aid:
        talk(b,aid,65915)
        ret(b,65915,scene,[0,0])
        check('65915 search %d'%site,plays(b)==[scene] and
              [(o['eobj'],o['instance']) for o in qops(b,'interact')]==([(2000689,site)] if scene==3 else []),b.logs[-4:])
for confirm,pick in ((0,0),(1,0),(1,3770),(1,3769),(1,5824)):
    b=bridge(148,active=[(65915,255)],level=10)
    pouch=entry(65915,255,counters={'UI8BH':1})
    b.evmirror.active[65915]=pouch
    talk(b,obj(1317430),65915)
    ret(b,65915,5,[confirm,0,0])
    trades=qops(b,'hand-over')
    check('65915 trade %d'%confirm,len(trades)==confirm and (not trades or
          [(i['eventItemId'],i['count']) for i in trades[0]['items']]==[(2000191,1)]),b.logs[-5:])
    if trades:
        answer(b,entry=pouch)
        ret(b,65915,94,[int(bool(pick)),pick,0,0])
    check('65915 report %d'%pick,plays(b)==[5]+[94]*confirm and
          [o['choice'] for o in qops(b,'complete')]==([pick] if pick else []),b.logs[-5:])
env(**dict(pouch_env,QUEST_REPORT_TRADE='0'))
b=bridge(148,active=[(65915,255)],level=10)
talk(b,obj(1317430),65915)
check('65915 baseline unchanged',plays(b)==[94],b.logs[-4:])

env(**pouch_env)
b=bridge(148,completed=[65915],level=10)
talk(b,obj(1317430),65916)
ret(b,65916,0,[1,0,0])
check('65916 accept',plays(b)==[0] and len(qops(b,'accept'))==1,b.logs[-5:])
for stage,site,scene,slot in ((1,2299929,1,'UI8BH'),(2,1146385,2,'UI8BL'),(255,1317437,3,'UI8CH')):
    for confirm in (0,1):
        b=bridge(148,active=[(65916,stage)],level=10)
        letter=entry(65916,stage,counters={slot:1})
        b.evmirror.active[65916]=letter
        talk(b,obj(site),65916)
        ret(b,65916,scene,[confirm,0,0])
        trades=qops(b,'hand-over')
        check('65916 trade %d confirm %d'%(scene,confirm),plays(b)==[scene] and len(trades)==confirm and
              (not trades or [(i['eventItemId'],i['count']) for i in trades[0]['items']]==[(2000185+scene,1)]),b.logs[-5:])
        if trades:
            answer(b,entry=letter if stage==255 else entry(65916,2 if stage==1 else 255))
            if stage==255:
                ret(b,65916,96,[1,0,0])
        reward=confirm and stage==255
        check('65916 result %d confirm %d'%(scene,confirm),plays(b)==[scene]+[96]*reward and
              len(qops(b,'complete'))==reward,b.logs[-5:])
env(**dict(pouch_env,QUEST_REPORT_TRADE='0'))
b=bridge(148,active=[(65916,255)],level=10)
talk(b,obj(1317437),65916)
check('65916 baseline unchanged',plays(b)==[96],b.logs[-4:])

bird_env=dict(pouch_env,QUEST_TRIAL=pouch_env['QUEST_TRIAL']+',65917',QUEST_EVENT_ENEMIES='1')
for gate in ('QUEST_EOBJ','QUEST_EOBJ_SPAWN','QUEST_EVENT_ENEMIES'):
    env(**dict(bird_env,**{gate:'0'}))
    b=bridge(148,completed=[65916],level=10)
    check('65917 closed '+gate,65917 not in b.evflow.plans.quests)
env(**bird_env)
b=bridge(148,completed=[65916],level=10)
talk(b,obj(1317437),65917)
ret(b,65917,0,[1,0,0])
check('65917 offer',plays(b)==[0] and len(qops(b,'accept'))==1,b.logs[-6:])
b=bridge(148,active=[(65917,1)],level=10,keep_entry=True)
stn.spawn_objects(b)
egg202=b.evflow.table.entity_of.get(('eobj',3838947))
check('65917 nest placement',egg202 and stn.spawn_objects(b)==0,b.logs[-5:])
if egg202:
    talk(b,egg202,65917)
    ret(b,65917,1,[0,0])
    check('65917 field trigger',plays(b)==[1] and
          [(o['eobj'],o['instance']) for o in qops(b,'interact')]==[(2001006,3838947)],b.logs[-6:])
for pick in (3539,3538,5824):
    b=bridge(148,active=[(65917,255)],level=10)
    talk(b,obj(1146409),65917)
    ret(b,65917,2,[1,pick,0,0])
    check('65917 reward %d'%pick,plays(b)==[2] and [o['choice'] for o in qops(b,'complete')]==[pick],b.logs[-5:])

env(**bird_env)
b=bridge(148,completed=[65917],level=10)
talk(b,obj(1146409),65920)
ret(b,65920,0,[1,0,0])
check('65920 offer',plays(b)==[0] and len(qops(b,'accept'))==1,b.logs[-4:])
for stage,scene in ((1,1),(255,3)):
    b=bridge(148,active=[(65920,stage)],level=10)
    talk(b,obj(3746516),65920)
    ret(b,65920,scene,[0,0])
    check('65920 talk %d'%stage,plays(b)==[scene] and
          [o['op'] for o in ops(b)]==(['talk'] if stage==1 else []),b.logs[-5:])
env(**pouch_env)
b=bridge(148,active=[(65920,255)],level=10)
talk(b,obj(3746516),65920)
check('65920 baseline reminder off',not plays(b) and not ops(b),b.logs[-4:])
env(**bird_env)
for pick in (0,1823,1894,1960,5824):
    b=bridge(148,active=[(65920,255)],level=10)
    talk(b,obj(1146423),65920)
    ret(b,65920,2,[int(bool(pick)),pick,0,0])
    check('65920 reward %d'%pick,plays(b)==[2] and
          [o['choice'] for o in qops(b,'complete')]==([pick] if pick else []),b.logs[-4:])

cargo_env=dict(bird_env,QUEST_TRIAL=bird_env['QUEST_TRIAL']+',65923')
for gate in ('QUEST_EOBJ','QUEST_EOBJ_SPAWN','QUEST_EVENT_ENEMIES','QUEST_ALLOW_HANDOVER','QUEST_REPORT_TRADE','QUEST_VARS'):
    env(**dict(cargo_env,**{gate:'0'}))
    b=bridge(148,completed=[65920],level=10)
    check('65923 closed '+gate,65923 not in b.evflow.plans.quests)
env(**cargo_env)
b=bridge(148,completed=[65920],active=[(65695,1)],level=10)
check('65923 conflict',not available(65923))
b=bridge(148,completed=[65920],level=10)
talk(b,obj(1146423),65923)
ret(b,65923,0,[1,0,0])
if qops(b,'accept'):
    answer(b,entry=entry(65923,1))
    ret(b,65923,1,[0,0])
check('65923 offer',plays(b)==[0,1] and len(qops(b,'accept'))==1,b.logs[-6:])
for base,site,scene in ((2001016,3842564,2),(2001018,3875402,3)):
    b=bridge(148,active=[(65923,1)],level=10,keep_entry=True)
    stn.spawn_objects(b)
    aid=b.evflow.table.entity_of.get(('eobj',site))
    check('65923 site %d'%site,aid and stn.spawn_objects(b)==0,b.logs[-4:])
    if aid:
        talk(b,aid,65923)
        ret(b,65923,scene,[0,0])
        check('65923 search %d'%site,plays(b)==[scene] and
              [(o['eobj'],o['instance']) for o in qops(b,'interact')]==[(base,site)],b.logs[-6:])
for confirm in (0,1):
    b=bridge(148,active=[(65923,255)],level=10)
    goods=entry(65923,255,counters={'UI8BH':2})
    b.evmirror.active[65923]=goods
    talk(b,obj(1145876),65923)
    ret(b,65923,23,[confirm,0,0])
    trades=qops(b,'hand-over')
    check('65923 trade %d'%confirm,len(trades)==confirm and (not trades or
          [(i['eventItemId'],i['count']) for i in trades[0]['items']]==[(2000237,2)]),b.logs[-5:])
    if trades:
        answer(b,entry=goods)
        ret(b,65923,24,[1,0,0])
    check('65923 reward %d'%confirm,plays(b)==[23]+[24]*confirm and len(qops(b,'complete'))==confirm,b.logs[-6:])

relic_env=dict(cargo_env,QUEST_TRIAL=cargo_env['QUEST_TRIAL']+',65697',QB14='1')
for change in (dict(QB14='0'),dict(QUEST_ALLOW_HANDOVER='0'),dict(QUEST_VARS_SEED='off'),
               dict(QB_BIND='strict'),dict(QB_WIRE='noenemies'),dict(QB_WIRE='seq=early')):
    env(**dict(relic_env,**change))
    b=bridge(148,completed=[65923],level=14)
    check('QB14 closed '+str(change),65697 not in b.evflow.plans.quests)
env(**relic_env)
b=bridge(148,completed=[65923],active=[(65692,1)],level=14)
check('QB14 conflict',not available(65697))
b=bridge(148,completed=[65923],level=14)
talk(b,obj(1145877),65697)
ret(b,65697,0,[1,0,0])
check('QB14 offer',plays(b)==[0] and len(qops(b,'accept'))==1,b.logs[-6:])
for stage,site,scene in ((1,1146378,1),(1,1146385,2),(1,1146387,3),(2,1145877,4),(4,3857282,11)):
    b=bridge(148,active=[(65697,stage)],level=14)
    talk(b,obj(site),65697)
    ret(b,65697,scene,[0,0])
    check('QB14 talk %d'%scene,plays(b)==[scene] and len(qops(b,'talk'))==1,b.logs[-6:])
for selection in (0,1):
    b=bridge(148,active=[(65697,3)],level=14)
    talk(b,obj(3857282),65697)
    check('QB14 prompt',plays(b)==[5],b.logs[-5:])
    client_ct(b,ct(qb=14))
    check('QB14 check',len(qops(b,'battle-check'))==1 and not qops(b,'battle-enter'),b.logs[-4:])
    if qops(b,'battle-check'): check_answer(b,True)
    ret(b,65697,5,[selection,0,0])
    check('QB14 enter %d'%selection,len(qops(b,'battle-enter'))==selection and not qops(b,'talk'),b.logs[-5:])
    b=bridge(148,active=[(65697,5)],level=14)
    b.evmirror.active[65697]=entry(65697,5,counters={'UI8BH':1})
    talk(b,obj(1145877),65697)
    ret(b,65697,15,[selection,0,0])
    trades=qops(b,'hand-over')
    if trades:
        answer(b,entry=entry(65697,255))
        ret(b,65697,16,[0,0])
    check('QB14 trade %d'%selection,plays(b)==[15]+[16]*selection and len(trades)==selection and
          (not trades or [i['eventItemId'] for i in trades[0]['items']]==[2000096]),b.logs[-6:])
for pick in (2229,5824):
    b=bridge(148,active=[(65697,255)],level=14)
    talk(b,obj(1145877),65697)
    ret(b,65697,18,[1,pick,0,0])
    check('QB14 reward %d'%pick,plays(b)==[18] and [o['choice'] for o in qops(b,'complete')]==[pick],b.logs[-6:])

env(**relic_env)
b=bridge(148,level=14)
check('65982 requires relic',not available(65982))
b=bridge(148,completed=[65697],level=14)
talk(b,obj(1145877),65982)
ret(b,65982,0,[1,0,0])
check('65982 offer',plays(b)==[0] and len(qops(b,'accept'))==1,b.logs[-5:])
for confirm,take in ((0,0),(1,0),(1,1)):
    b=bridge(132,active=[(65982,255)],level=14)
    note=entry(65982,255,counters={'UI8BH':1})
    b.evmirror.active[65982]=note
    talk(b,obj(1140490),65982)
    ret(b,65982,1,[confirm,0,0])
    trades=qops(b,'hand-over')
    check('65982 trade %d'%confirm,len(trades)==confirm and (not trades or
          [(i['eventItemId'],i['count']) for i in trades[0]['items']]==[(2000240,1)]),b.logs[-5:])
    if trades:
        answer(b,entry=note)
        ret(b,65982,100,[take,0,0])
    check('65982 report %d/%d'%(confirm,take),plays(b)==[1]+[100]*confirm and
          len(qops(b,'complete'))==take,b.logs[-6:])
env(**dict(relic_env,QUEST_REPORT_TRADE='0'))
b=bridge(132,active=[(65982,255)],level=14)
talk(b,obj(1140490),65982)
check('65982 legacy report',plays(b)==[100] and not qops(b,'hand-over'),b.logs[-4:])

command_env=dict(relic_env,QUEST_TRIAL=relic_env['QUEST_TRIAL']+',65983',ROOM_WARP='1')
env(**command_env)
b=bridge(132,completed=[65982],level=14)
talk(b,obj(1140490),65983)
check('65983 no offer without QB12',not plays(b) and not ops(b) and not b.evflow.open and
      'quest-battle' in evf.unsupported_capabilities(b.evflow.plans.quests[65983]),b.logs[-6:])
for confirm in (0,1):
    b=bridge(204,active=[(65983,1)],level=14)
    b.evmirror.active[65983]=entry(65983,1,counters={'UI8BH':1})
    talk(b,obj(3883960),65983)
    ret(b,65983,2,[confirm,0,0])
    trades=qops(b,'hand-over')
    if trades:
        answer(b,entry=entry(65983,2))
        ret(b,65983,3,[0,0])
    check('65983 trade %d'%confirm,plays(b)==[2]+[3]*confirm and len(trades)==confirm and not b.evflow.open and
          (not trades or (trades[0]['npc']==1003061 and trades[0]['items'][0]['eventItemId']==2000249)),b.logs[-6:])
for seq,scene in [(1,5),(255,22)]:
    for params,status,expected in [([],0,0),([0],0,0),([1,1],0,0),([1],53,0),([1],0,1)]:
        b=bridge(132,active=[(65983,seq)],level=14)
        talk(b,obj(3861082),65983)
        ret(b,65983,scene,params+[0,0],status)
        ret(b,65983,scene,[1,0,0])
        moves=[m for m in b.link.msgs if m.get('type')=='command-room-entry']
        check('65983 guide %d %s/%d'%(seq,params,status),plays(b)==[scene] and not ops(b) and not b.evflow.open and
              moves==[dict(type='command-room-entry',questId=65983,scene=scene)]*expected,b.logs[-5:])
for seq,on in [(1,'0'),(2,'1'),(3,'1')]:
    env(**dict(command_env,ROOM_WARP=on))
    b=bridge(132,active=[(65983,seq)],level=14)
    talk(b,obj(3861082),65983)
    check('65983 closed %d'%seq,not plays(b) and not ops(b) and not b.evflow.open,b.logs[-4:])

guardian_env=dict(command_env,QB12='1')
for change in (dict(ROOM_WARP='0'),dict(QB_BIND='strict'),dict(QB_WIRE='seq=early'),dict(QB_WIRE='noenemies')):
    env(**dict(guardian_env,**change))
    b=bridge(132,completed=[65982],level=14)
    check('QB12 closed '+str(change),not available(65983))
env(**guardian_env)
b=bridge(132,completed=[65982],level=14)
talk(b,obj(1140490),65983)
ret(b,65983,0,[1,0,0])
if qops(b,'accept'):
    answer(b,entry=entry(65983,1,counters={'UI8BH':1}))
check('QB12 offer',plays(b)==[0,1] and len(qops(b,'accept'))==1,b.logs[-6:])
for selection in (0,1):
    b=bridge(148,active=[(65983,2)],level=14)
    talk(b,obj(3803248),65983)
    check('QB12 commander',plays(b)==[6],b.logs[-5:])
    client_ct(b,ct(qb=12))
    check('QB12 precheck',len(qops(b,'battle-check'))==1 and not qops(b,'battle-enter'),b.logs[-4:])
    if qops(b,'battle-check'): check_answer(b,True)
    ret(b,65983,6,[selection,0,0])
    check('QB12 answer %d'%selection,len(qops(b,'battle-enter'))==selection and not qops(b,'talk'),b.logs[-4:])
    b=bridge(204,active=[(65983,255)],level=14)
    talk(b,obj(3883960),65983)
    ret(b,65983,21,[selection,0,0])
    check('QB12 reward %d'%selection,plays(b)==[21] and len(qops(b,'complete'))==selection,b.logs[-4:])

for params,status,move in [([],0,0),([0],0,0),([1,1],0,0),([1],53,0),([1],0,1)]:
    b=bridge(132,completed=[65983],level=14)
    talk(b,obj(3861082),65984)
    ret(b,65984,2,params+[0,0],status)
    ret(b,65984,2,[1,0,0])
    moves=[m for m in b.link.msgs if m.get('type')=='command-room-entry']
    check('65984 guard %s/%d'%(params,status),plays(b)==[2] and not ops(b) and not b.evflow.open and
          moves==[dict(type='command-room-entry',questId=65984,scene=2)]*move,b.logs[-5:])
for done,active,on in [([],[],'1'),([65983],[(65984,1)],'1'),([65983,65984],[],'1'),([65983],[],'0')]:
    env(**dict(guardian_env,ROOM_WARP=on))
    b=bridge(132,active=active,completed=done,level=14)
    talk(b,obj(3861082),65984)
    check('65984 guard closed',not plays(b) and not ops(b) and not b.evflow.open,b.logs[-4:])
env(**guardian_env)
for take in (0,1):
    b=bridge(204,completed=[65983],level=14)
    talk(b,obj(3883960),65984)
    ret(b,65984,0,[take,0,0])
    if qops(b,'accept'):
        answer(b,entry=entry(65984,1))
        ret(b,65984,1,[0,0])
    check('65984 offer %d'%take,plays(b)==[0]+[1]*take and len(qops(b,'accept'))==take,b.logs[-5:])
for seq,site,scene,npc in [(1,1140490,3,1000100),(2,1141132,4,1000153)]:
    b=bridge(132,active=[(65984,seq)],level=14)
    talk(b,obj(site),65984)
    ret(b,65984,scene,[0,0])
    check('65984 talk %d'%scene,plays(b)==[scene] and [m['npc'] for m in qops(b,'talk')]==[npc],b.logs[-5:])
for confirm,take in [(0,0),(1,0),(1,1)]:
    b=bridge(132,active=[(65984,255)],level=14)
    box=entry(65984,255,counters={'UI8BH':1})
    b.evmirror.active[65984]=box
    talk(b,obj(1140490),65984)
    ret(b,65984,5,[confirm,0,0])
    trades=qops(b,'hand-over')
    if trades:
        answer(b,entry=box)
        ret(b,65984,6,[take,0,0])
    check('65984 box %d/%d'%(confirm,take),plays(b)==[5]+[6]*confirm and len(trades)==confirm and
          (not trades or trades[0]['items'][0]['eventItemId']==2000250) and len(qops(b,'complete'))==take,b.logs[-6:])

festival_env=dict(guardian_env,QUEST_TRIAL=guardian_env['QUEST_TRIAL']+',65985')
env(**dict(festival_env,ROOM_WARP='0'))
b=bridge(132,completed=[65984],level=14)
check('65985 needs guide',not available(65985))
env(**festival_env)
b=bridge(132,completed=[65984],level=14)
talk(b,obj(1140490),65985)
ret(b,65985,0,[1,0,0])
if qops(b,'accept'):
    answer(b,entry=entry(65985,1))
    ret(b,65985,1,[0,0])
check('65985 offer',plays(b)==[0,1] and len(qops(b,'accept'))==1,b.logs[-6:])
b=bridge(133,active=[(65985,1)],level=14)
b.inv_mirror=bf.flow.InventoryMirror(dict(slots=[dict(c=0,s=2,item=2651)]))
for item in (0,2650,2651):
    b.inv_mirror.apply([dict(c=1000,s=2,item=item)])
    talk(b,obj(1354953),65985)
    ret(b,65985,2,[0,0])
    if item!=2651:
        ret(b,65985,5,[0,0])
        check('65985 denied %d'%item,plays(b)[-2:]==[2,5] and not b.evflow.open and not ops(b),b.logs[-5:])
    else:
        ret(b,65985,3,[0,0])
        check('65985 ceremony',plays(b)[-3:]==[2,3,4] and not ops(b),b.logs[-5:])
        ret(b,65985,4,[0,0])
        check('65985 after ceremony',[m['op'] for m in ops(b)]==['talk'],b.logs[-5:])
for choice in (0,1):
    b=bridge(133,active=[(65985,255)],level=14)
    talk(b,obj(3854439),65985)
    ret(b,65985,8,[choice,0,0])
    moves=[m for m in b.link.msgs if m.get('type')=='command-room-entry']
    check('65985 lotus %d'%choice,plays(b)==[8] and not ops(b) and not b.evflow.open and
          moves==[dict(type='command-room-entry',questId=65985,scene=8)]*choice,b.logs[-5:])
    b=bridge(205,active=[(65985,255)],level=14)
    talk(b,obj(3877984),65985)
    ret(b,65985,7,[choice,0,0])
    check('65985 report %d'%choice,plays(b)==[7] and len(qops(b,'complete'))==choice,b.logs[-4:])

air_env=dict(festival_env,QUEST_TRIAL=festival_env['QUEST_TRIAL']+',66043')
for key in ('ROOM_WARP','QUEST_EOBJ_SPAWN','QUEST_REPORT_TRADE','QUEST_ALLOW_HANDOVER'):
    env(**dict(air_env,**{key:'0'}))
    b=bridge(205,completed=[65985],level=14)
    check('66043 closed '+key,not available(66043))
env(**air_env)
b=bridge(133,completed=[65985],level=14)
talk(b,obj(3854439),66043)
ret(b,66043,2,[1,0,0])
check('66043 guide',plays(b)==[2] and not ops(b) and any(m.get('type')=='command-room-entry' for m in b.link.msgs),b.logs[-5:])
b=bridge(205,completed=[65985],level=14)
talk(b,obj(3877984),66043)
ret(b,66043,0,[1,0,0])
if qops(b,'accept'):
    answer(b,entry=entry(66043,1))
    ret(b,66043,1,[0,0])
check('66043 offer',plays(b)==[0,1] and len(qops(b,'accept'))==1,b.logs[-6:])
for seq,area,site,scene in [(1,132,1140490,3),(2,132,1141020,4),(4,128,4081264,11),(6,128,4081477,24),(8,130,4087565,35)]:
    for yes in ((0,1) if seq in (2,6) else (1,)):
        b=bridge(area,active=[(66043,seq)],level=14)
        talk(b,obj(site),66043)
        ret(b,66043,scene,([yes] if seq in (2,6) else [])+[0,0])
        check('66043 talk %d/%d'%(seq,yes),plays(b)==[scene] and len(qops(b,'talk'))==yes,b.logs[-6:])
for seq,area,site,head in [(3,132,4103568,7),(7,128,4103502,29)]:
    for reply,status,go in [([],0,0),([0],0,0),([1,1],0,0),([1],53,0),([1],0,1)]:
        b=bridge(area,active=[(66043,seq)],level=14)
        stn.spawn_objects(b)
        aid=b.evflow.table.entity_of.get(('eobj',site))
        check('66043 plank %d'%seq,aid and stn.spawn_objects(b)==0,b.logs[-5:])
        if not aid: continue
        talk(b,aid,66043)
        ret(b,66043,head,reply+[0,0])
        flights=lambda:[m for m in b.link.msgs if m.get('type')=='envoy-flight']
        check('66043 not yet boarded',not flights() and not ops(b),b.logs[-4:])
        if reply==[1]:
            ret(b,66043,head+1,[0,0],status)
            ret(b,66043,head+1,[0,0])
        check('66043 fly %d %s/%d'%(seq,reply,status),plays(b)==[head]+[head+1]*(reply==[1]) and
              flights()==[dict(type='envoy-flight',questId=66043,instance=site,scene=head+1)]*go and
              not ops(b) and not b.evflow.open,b.logs[-6:])
for seq,area,site,head,letter in [(5,129,4054953,16,2000456),(255,131,2621121,42,2000457)]:
    for show in (0,1):
        b=bridge(area,active=[(66043,seq)],level=14)
        talk(b,obj(site),66043)
        ret(b,66043,head,[show,0,0])
        trades=qops(b,'hand-over')
        if trades:
            answer(b,entry=entry(66043,6 if seq==5 else 255))
            ret(b,66043,head+1,[0,0])
            ret(b,66043,head+2,[0,0])
            if seq==255: ret(b,66043,45,[1,0,0])
        check('66043 letter %d/%d'%(seq,show),len(trades)==show and
              (not trades or trades[0]['items'][0]['eventItemId']==letter) and len(qops(b,'complete'))==(show and seq==255)
              and plays(b)==[head]+list(range(head+1,head+(4 if seq==255 else 3)))*show,b.logs[-6:])

for prior in ([],[66064],[66043],[66082]):
    b=bridge(131,completed=prior,level=14)
    check('66210 prerequisites '+str(prior),bool(available(66210))==(prior in ([66043],[66082])))
for prior in (66043,66082):
    for take in (0,1):
        b=bridge(131,completed=[prior],level=14)
        talk(b,obj(2621121),66210)
        ret(b,66210,0,[take,0,0])
        check('66210 offer %d/%d'%(prior,take),plays(b)==[0] and len(qops(b,'accept'))==take,b.logs[-5:])
for values in ([1],[1,99999],[1,0,0],[1,0]):
    b=bridge(128,active=[(66210,255)],level=14)
    talk(b,obj(1673081),66210)
    ret(b,66210,1,values+[0,0])
    check('66210 explicit index or refusal %s'%values,
          [o['choice'] for o in qops(b,'complete')]==([0] if values==[1,0] else []),b.logs[-5:])
for pick in (0,3026,3022,3024,5824):
    b=bridge(128,active=[(66210,255)],level=14)
    talk(b,obj(1673081),66210)
    ret(b,66210,1,[int(bool(pick)),pick,0,0])
    check('66210 reward %d'%pick,plays(b)==[1] and
          [o['choice'] for o in qops(b,'complete')]==([pick] if pick else []),b.logs[-5:])

# Client-sheet Warp handlers. Scene 0 / [1] is a probe hypothesis, not a recorded exchange.
for area,desk,row in [(130,4077455,131101),(132,1141020,131103),(128,4081477,131105)]:
    for flight in (row,row+1):
        for switch,confirm,passed,status,scene,reply in [
                (0,1,1,0,0,[1]),(1,1,0,0,0,[1]),(1,0,1,0,0,[1]),(1,1,1,0,0,[1]),
                (1,1,1,0,0,[]),(1,1,1,0,0,[0]),(1,1,1,0,0,[1,0]),(1,1,1,53,0,[1]),(1,1,1,0,2,[1])]:
            env(**dict(air_env,CITY_FLIGHT=switch,CITY_FLIGHT_CONFIRM=confirm))
            b=bridge(area,completed=[66043] if passed else [],level=14)
            talk(b,obj(desk),flight)
            def desk_msgs():
                return [m for m in b.link.msgs if m.get('type')=='city-flight']
            check('desk click %d'%flight,not desk_msgs() and plays(b)==([0] if switch and passed else []),b.logs[-4:])
            ret(b,flight,scene,reply,status)
            ret(b,flight,scene,[1])
            expected=(switch and passed and not status and scene==0 and reply==[1])
            check('desk return %d %s/%s/%s'%(flight,status,scene,reply),
                  desk_msgs()==([dict(type='city-flight',row=flight,instance=desk,commit=bool(confirm))] if expected else [])
                  and names(b).count('EventFinish')==1 and not b.evflow.open,b.logs[-5:])
    b=bridge(area,completed=[66043],level=14)
    talk(b,obj(desk),131101 if area!=130 else 131104)
    check('wrong desk %d'%area,not plays(b) and not b.evflow.open and not desk_msgs(),b.logs[-4:])
    b.travel_kind='aethernet'
    for kind in ('city-fare','city-flight'):
        b.r_travel_result(dict(op=kind,accepted=kind=='city-fare',fee=120,mounted=0))
        check('desk no movement '+kind,b.travel_kind=='aethernet')
env(**air_env)

song86 = dict(TRIAL, QUEST_TRIAL='66503', QB86='1', QUEST_EOBJ='1', QUEST_REPORT_TRADE='1')
for key,value in [('QB86','0'),('QB_BIND','strict'),('DUTY','0'),('QB_PROMPT','0'),('QUEST_BATTLE','prompt'),
                  ('QUEST_EOBJ','0'),('QUEST_REPORT_TRADE','0'),('QUEST_VARS_SEED','off')]:
    env(**dict(song86, **{key:value}))
    b=bridge(138,completed=[66499],level=42)
    check('QB86 closed '+key,66503 not in b.evflow.plans.quests)
env(**song86)
b=bridge(138,completed=[66499],level=42)
check('QB86 offer',available(66503),b.build_logs[-4:])
for seq,site,scene in [(1,4266612,2),(2,4373298,3),(4,4373298,15),(5,4268612,16)]:
    b=bridge(138,active=[(66503,seq)],level=42)
    talk(b,obj(site),66503)
    ret(b,66503,scene,[0,0])
    check('QB86 talk %d'%seq,plays(b)==[scene] and [m['op'] for m in ops(b)]==['talk'],b.logs[-4:])
for seq,site in [(2,4300218),(3,4300228),(4,4300218)]:
    b=bridge(138,active=[(66503,seq)],level=42)
    talk(b,obj(site),66503)
    check('QB86 blocked %d/%d'%(seq,site),not plays(b) and not ops(b),b.logs[-4:])
for selection in (0,1):
    b=bridge(138,active=[(66503,3)],level=42)
    talk(b,obj(4300218),66503)
    check('QB86 fire',plays(b)==[9],b.logs[-4:])
    client_ct(b,ct(slot=0,kind=10,qb=86,p4=1))
    req=qops(b,'battle-check')
    check('QB86 check',len(req)==1 and (req[0]['seq'],req[0]['eobj'],req[0]['instance'])==(3,2002189,4300218) and not qops(b,'battle-enter'),b.logs[-4:])
    if not req: continue
    check_answer(b,True)
    ret(b,66503,9,[selection,0,0])
    check('QB86 choice %d'%selection,[(x['eobj'],x['instance']) for x in qops(b,'battle-enter')]==[(2002189,4300218)]*selection and not qops(b,'interact'),b.logs[-4:])
b=bridge(138,active=[(66503,255)],level=42)
talk(b,obj(4266607),66503)
ret(b,66503,17,[1,0,0])
check('QB86 jar',[m['op'] for m in ops(b)]==['hand-over'],b.logs[-4:])
if ops(b):
    answer(b,entry=entry(66503,255))
    ret(b,66503,18,[1,0,0])
    check('QB86 report',[m['op'] for m in ops(b)]==['hand-over','complete'],b.logs[-4:])

rescue62 = dict(TRIAL, QUEST_TRIAL='66519', QB62='1')
for key,value in [('QB62','0'),('QB_BIND','strict'),('DUTY','0'),('QB_PROMPT','0'),('QUEST_BATTLE','prompt')]:
    env(**dict(rescue62, **{key:value}))
    b = bridge(155,completed=[66518],level=44)
    check('QB62 closed '+key,66519 not in b.evflow.plans.quests)
env(**rescue62)
b = bridge(155,completed=[66518],level=44)
check('QB62 offer',available(66519),b.build_logs[-4:])
b = bridge(155,active=[(66519,1)],level=44)
talk(b,obj(4273905),66519)
ret(b,66519,2,[0,0])
check('QB62 Ignace',plays(b)==[2] and [m['op'] for m in ops(b)]==['talk'],b.logs[-4:])
for selection in (0,1):
    b = bridge(155,active=[(66519,2)],level=44)
    talk(b,obj(4274613),66519)
    check('QB62 prompt',plays(b)==[3],b.logs[-4:])
    client_ct(b,ct(slot=0,kind=10,qb=62,p4=1))
    req=qops(b,'battle-check')
    check('QB62 check',len(req)==1 and req[0]['seq']==2 and req[0]['npc']==1006525 and not qops(b,'battle-enter'),req)
    check_answer(b,True)
    ret(b,66519,3,[selection])
    check('QB62 selection %d'%selection,len(qops(b,'battle-enter'))==selection and not qops(b,'talk'),b.logs[-4:])
b = bridge(155,active=[(66519,255)],level=44)
talk(b,obj(4273899),66519)
ret(b,66519,15,[1,0,0])
check('QB62 report',[m['op'] for m in ops(b)]==['complete'],b.logs[-4:])

dragon61 = dict(TRIAL, QUEST_TRIAL='66477', QB61='1')
for key,value in [('QB61','0'),('QB_BIND','strict'),('DUTY','0'),('QB_PROMPT','0'),('QUEST_BATTLE','prompt')]:
    env(**dict(dragon61, **{key:value}))
    b = bridge(155,completed=[66476],level=40)
    check('QB61 closed '+key,66477 not in b.evflow.plans.quests)
env(**dragon61)
b = bridge(155,completed=[66476],level=40)
check('QB61 offer',available(66477),b.build_logs[-4:])
for selection in (0,1):
    b = bridge(155,active=[(66477,1)],level=40)
    talk(b,obj(4262315),66477)
    check('QB61 rider',plays(b)==[2],b.logs[-4:])
    client_ct(b,ct(slot=0,kind=10,qb=61,p4=1))
    req=qops(b,'battle-check')
    check('QB61 check',len(req)==1 and req[0]['seq']==1 and req[0]['npc']==1006469 and not qops(b,'battle-enter'),req)
    check_answer(b,True)
    ret(b,66477,2,[selection])
    check('QB61 selection %d'%selection,len(qops(b,'battle-enter'))==selection and not qops(b,'talk'),b.logs[-4:])
b = bridge(155,active=[(66477,255)],level=40)
talk(b,obj(4261630),66477)
ret(b,66477,10,[1,0,0])
check('QB61 report',[m['op'] for m in ops(b)]==['complete'],b.logs[-4:])

inquest = dict(TRIAL, QUEST_TRIAL='66448', QB60='1')
for key,value in [('QB60','0'),('QB_BIND','strict'),('DUTY','0'),('QB_PROMPT','0'),('QUEST_BATTLE','prompt')]:
    env(**dict(inquest, **{key:value}))
    b = bridge(155,completed=[66447],level=38)
    check('QB60 closed '+key,66448 not in b.evflow.plans.quests)
env(**inquest)
b = bridge(155,completed=[66447],level=38)
check('QB60 offer',available(66448),b.build_logs[-4:])
b = bridge(155,active=[(66448,3)],level=38)
st = b.duty_director = bf.qbf.state_for(b,dict(_qb=60,territory=301,_duty=343))
pickup = dict(phase='pickup',questBattleId=60,battle='trial-60',layout=4285063,eobj=2002279,position=[458.884,304.806,-279.591])
b.r_quest_battle_state(dict(pickup,layout=4285064))
check('QB60 reject wrong pickup',not getattr(st,'rosary',None))
b.r_quest_battle_state(pickup)
b.r_quest_battle_state(pickup)
check('QB60 spawn once',names(b).count('ObjectSpawn')==1)
aid = st.rosary[0]
def click_rosary():
    return b._duty_event(766,struct.pack('<QII',aid,st.handler,0))
check('QB60 pickup talk',click_rosary() and names(b)[-2:]==['EventStart','EventFinish'])
check('QB60 pickup request',b.link.msgs[-1]==dict(type='quest-battle-op',ctx=0,op='rosary',battle='trial-60',eobj=2002279,layout=4285063))
b.r_quest_battle_state(dict(phase='won',questBattleId=60))
check('QB60 pickup cleared',st.rosary is None and st.completed)
for seq,site,scene in [(1,4261384,2),(2,4261335,3)]:
    b = bridge(155,active=[(66448,seq)],level=38)
    talk(b,obj(site),66448)
    ret(b,66448,scene,[0,0])
    check('QB60 no early entry %d'%seq,plays(b)==[scene] and [m['op'] for m in ops(b)]==['talk'],b.logs[-4:])
for selection in (0,1):
    b = bridge(155,active=[(66448,3)],level=38)
    talk(b,obj(4261528),66448)
    check('QB60 Hourlinet',plays(b)==[4],b.logs[-4:])
    client_ct(b,ct(slot=0,kind=10,qb=60,p4=1))
    req=qops(b,'battle-check')
    check('QB60 check',len(req)==1 and req[0]['seq']==3 and req[0]['npc']==1006416 and not qops(b,'battle-enter'),req)
    check_answer(b,True)
    ret(b,66448,4,[selection])
    check('QB60 selection %d'%selection,len(qops(b,'battle-enter'))==selection and not qops(b,'talk'),b.logs[-4:])
b = bridge(155,active=[(66448,255)],level=38)
talk(b,obj(4261335),66448)
ret(b,66448,19,[1,0,0])
check('QB60 report',[m['op'] for m in ops(b)]==['complete'],b.logs[-4:])
env(**dict(TRIAL, QUEST_REPORT_TRADE='1'))
for qid,level,prev,sites in [(69404,38,66448,[4261535,4261335,4261319,4261544]),(66460,39,69404,[4261590,4261579,4261565,4261568])]:
    b=bridge(155,completed=[prev],level=level)
    check('post-inquest offer %d'%qid,available(qid),b.build_logs[-4:])
    for seq,site,scene in zip((1,2,3,255),sites,(2,3,4,5)):
        b=bridge(155,active=[(qid,seq)],level=level)
        talk(b,obj(site),qid)
        check('post-inquest scene %d/%d'%(qid,seq),plays(b)==[scene],b.logs[-4:])
        ret(b,qid,scene,[1,0,0] if seq==255 else [0,0])
        check('post-inquest op %d/%d'%(qid,seq),[m['op'] for m in ops(b)]==['hand-over' if seq==255 else 'talk'],b.logs[-4:])
        if seq==255:
            answer(b,entry=entry(qid,255,counters={'UI8BH':1,'UI8BL':1}))
            check('post-inquest reward scene %d'%qid,plays(b)==[5,6],b.logs[-4:])
            ret(b,qid,6,[1,0,0])
            check('post-inquest completion %d'%qid,[m['op'] for m in ops(b)]==['hand-over','complete'],b.logs[-4:])

clues = dict(TRIAL, QUEST_TRIAL='66447', QUEST_EOBJ='1', QUEST_REPORT_TRADE='1')
for key in ('QUEST_EOBJ','QUEST_VARS','QUEST_REPORT_TRADE','QUEST_ALLOW_HANDOVER'):
    env(**dict(clues, **{key:'0'}))
    b = bridge(155,completed=[66446],level=38)
    check('clues closed '+key,66447 not in b.evflow.plans.quests)
env(**clues)
b = bridge(155,completed=[66446],level=38)
check('clues offer',available(66447),b.build_logs[-4:])
for seq,site,scene in [(1,4261440,2),(2,4261496,3),(3,4293141,10),(3,4293142,14),(3,4293143,12)]:
    b = bridge(155,active=[(66447,seq)],level=38)
    talk(b,obj(site),66447)
    check('clues scene %d'%scene,plays(b)==[scene],b.logs[-4:])
    ret(b,66447,scene,[0,0],status=0x32)
    check('clues cancel %d'%scene,not ops(b) and not b.evflow.open)
    talk(b,obj(site),66447)
    ret(b,66447,scene,[0,0])
    check('clues credit %d'%scene,[(m['op'],m.get('instance')) for m in ops(b)]==
          ([('interact',site)] if seq==3 else [('talk',None)]),b.logs[-4:])
for seq,site,head in [(4,4261496,27),(255,4261335,40)]:
    b = bridge(155,active=[(66447,seq)],level=38)
    b.r_quest_update(dict(type='quest-update',entry=entry(66447,seq,counters={'UI8BH':2})))
    talk(b,obj(site),66447)
    ret(b,66447,head,[0,0,0])
    check('clues trade back %d'%seq,not ops(b) and not b.evflow.open,b.logs[-4:])
    talk(b,obj(site),66447)
    ret(b,66447,head,[1,0,0])
    check('clues trade %d'%seq,[m['op'] for m in ops(b)]==['hand-over'],b.logs[-4:])
    answer(b,entry=entry(66447,255,counters={'UI8BH':2}))
    check('clues continuation %d'%seq,plays(b)==[head,head,head+1],b.logs[-4:])
    ret(b,66447,head+1,[1,0,0] if seq==255 else [0,0])
    check('clues finish %d'%seq,[m['op'] for m in ops(b)]==(['hand-over','complete'] if seq==255 else ['hand-over']),b.logs[-4:])

vigil = dict(TRIAL, QUEST_TRIAL='66446', QUEST_EVENT_ENEMIES='1')
for key,value in [('QUEST_VARS','0'),('QUEST_VARS_COMPLETE','first'),('QUEST_EVENT_ENEMIES','0')]:
    env(**dict(vigil, **{key:value}))
    b = bridge(155,completed=[66433],level=38)
    check('vigil closed '+key,66446 not in b.evflow.plans.quests)
env(**vigil)
b = bridge(155,completed=[66433],level=38)
check('vigil offer',available(66446),b.build_logs[-4:])
for seq,site,scene in [(1,4261464,2),(1,4261473,3),(1,4261474,4),(1,4261475,5),(2,4261464,12),
                       (2,4261473,7),(2,4261474,9),(2,4261475,11),(3,4261464,14)]:
    b = bridge(155,active=[(66446,seq)],level=38)
    talk(b,obj(site),66446)
    check('vigil scene %d'%scene,plays(b)==[scene],b.logs[-4:])
    ret(b,66446,scene,[0,0])
    check('vigil credit %d'%scene,[m['op'] for m in ops(b)]==(['talk'] if scene in (7,9,11,14) else []),b.logs[-4:])
b = bridge(155,active=[(66446,255)],level=38)
talk(b,obj(4261335),66446)
ret(b,66446,15,[1,0,0])
check('vigil report',[m['op'] for m in ops(b)]==['complete'],b.logs[-4:])

letter = dict(TRIAL, QUEST_TRIAL='66426')
for key,value in [('QUEST_VARS','0'),('QUEST_VARS_SEED','off'),('SCENES_NEW','0')]:
    env(**dict(letter, **{key:value}))
    b = bridge(155,completed=[66425],level=36)
    check('letter closed '+key,66426 not in b.evflow.plans.quests)
env(**letter)
b = bridge(155,completed=[66425],level=36)
check('letter offer',available(66426),b.build_logs[-4:])
b = bridge(155,active=[(66426,1)],level=36)
talk(b,obj(4261319),66426)
ret(b,66426,2,[0,0],status=0x32)
check('password abort',plays(b)==[2] and not ops(b) and not b.evflow.open,b.logs[-4:])
talk(b,obj(4261319),66426)
ret(b,66426,2,[0,0])
check('password retry',plays(b)==[2,2,3] and not ops(b),b.logs[-4:])
ret(b,66426,3,[0,0])
check('password conversation',[m['op'] for m in ops(b)]==['talk'],b.logs[-4:])
b = bridge(155,active=[(66426,255)],level=36)
talk(b,obj(4261335),66426)
ret(b,66426,5,[0,0])
check('letter greeting',plays(b)==[5,6] and not ops(b),b.logs[-4:])
ret(b,66426,6,[0,0,0])
check('letter reward back',not ops(b) and not b.evflow.open,b.logs[-4:])
talk(b,obj(4261335),66426)
ret(b,66426,5,[0,0])
ret(b,66426,6,[1,1,0,0])
check('letter direct reward',[m['op'] for m in ops(b)]==['complete'],b.logs[-4:])
env(**TRIAL)
b = bridge(155,completed=[66426],level=37)
check('houses offer',available(66433),b.build_logs[-4:])
for site,scene in [(4261373,2),(4261439,3),(4260915,4)]:
    b = bridge(155,active=[(66433,1)],level=37)
    talk(b,obj(site),66433)
    check('houses scene %d'%site,plays(b)==[scene],b.logs[-4:])
    ret(b,66433,scene,[0,0])
    check('houses inquiry %d'%site,[m['op'] for m in ops(b)]==['talk'],b.logs[-4:])
b = bridge(155,active=[(66433,255)],level=37)
talk(b,obj(4261335),66433)
ret(b,66433,5,[1,0,0])
check('houses report',[m['op'] for m in ops(b)]==['complete'],b.logs[-4:])

cargo = dict(TRIAL, QUEST_TRIAL='66425', QUEST_EVENT_ENEMIES='1', QUEST_RANGE='1', QUEST_EOBJ='1', QUEST_REPORT_TRADE='1')
for key in ('QUEST_RANGE','QUEST_EOBJ','QUEST_EVENT_ENEMIES','QUEST_REPORT_TRADE','QUEST_VARS'):
    env(**dict(cargo, **{key:'0'}))
    b = bridge(155,completed=[66423],level=36)
    check('cargo closed '+key,66425 not in b.evflow.plans.quests)
env(**cargo)
b = bridge(155,completed=[66423],level=36)
check('cargo offer',available(66425),b.build_logs[-4:])
b = bridge(155,active=[(66425,1)],level=36)
bf.rgf.on_pos(b,(4.62,206.33,465.75),1)
check('cargo range',[m.get('levelRow') for m in ops(b)]==[4290068],b.logs[-4:])
answer(b,entry=entry(66425,1))
check('cargo notice',plays(b)==[2],b.logs[-4:])
ret(b,66425,2,[0,0])
for site,scene,n in [(4291275,3,2),(4291275,3,3),(4290066,5,0),(4290065,7,0)]:
    b = bridge(155,active=[(66425,1)],level=36)
    b.r_quest_update(dict(type='quest-update',entry=entry(66425,1,counters={'UI8BL':n})))
    talk(b,obj(site),66425)
    check('cargo scene %d/%d'%(site,n),plays(b)==[scene],b.logs[-4:])
    ret(b,66425,scene,[0,0])
    check('cargo credit %d/%d'%(site,n),[(m['op'],m.get('instance')) for m in ops(b)]==([] if n==2 else [('interact',site)]),b.logs[-4:])
b = bridge(155,active=[(66425,255)],level=36)
talk(b,obj(4260908),66425)
ret(b,66425,9,[1,0,0])
check('cargo delivery',[m['op'] for m in ops(b)]==['hand-over'],b.logs[-4:])
answer(b,entry=entry(66425,255))
check('cargo reward',plays(b)==[9,10],b.logs[-4:])

rider = dict(TRIAL, QUEST_TRIAL='66422', QUEST_EVENT_ENEMIES='1', QUEST_RANGE='1')
for key in ('QUEST_RANGE','QUEST_RANGE_FALLBACK','QUEST_EVENT_ENEMIES'):
    env(**dict(rider, **{key:'0'}))
    b = bridge(155,completed=[66420],level=36)
    check('rider closed '+key,66422 not in b.evflow.plans.quests)
env(**rider)
b = bridge(155,completed=[66420],level=36)
check('rider offer',available(66422),b.build_logs[-4:])
talk(b,obj(4260907),66422)
check('rider offer scene',plays(b)==[0],b.logs[-4:])
ret(b,66422,0,[0,0,0])
check('rider refusal',not ops(b) and not b.evflow.open)
b = bridge(155,active=[(66422,1)],level=36)
for pos in [(55,235,349),(51,239,349)]:
    bf.rgf.on_pos(b,pos,0)
check('rider outside',not ops(b))
centre = (50.788,234.915,348.784)
bf.rgf.on_pos(b,centre,1)
bf.rgf.on_pos(b,centre,2)
check('rider once',[(m['op'],m.get('levelRow')) for m in ops(b)]==[('range',4289908)],b.logs[-4:])
answer(b,accepted=False,reason='outside-rider-range')
bf.rgf.on_pos(b,centre,3)
check('rider retry after mismatch',len(ops(b))==2 and not plays(b))
answer(b,entry=entry(66422,1))
check('rider notice',plays(b)==[2],b.logs[-4:])
ret(b,66422,2,[0,0])
bf.rgf.on_pos(b,centre,4)
check('rider notice closed once',not b.evflow.open and len(ops(b))==2)
for n in (0,1,2):
    b = bridge(155,active=[(66422,1)],level=36)
    b.r_quest_update(dict(type='quest-update',entry=entry(66422,1,counters={'UI8AL':n})))
    talk(b,obj(4275515),66422)
    scene = 3 if n<2 else 4
    check('rider dialogue %d'%n,plays(b)==[scene],b.logs[-4:])
    ret(b,66422,scene,[0,0])
    check('rider dialogue credit %d'%n,[m['op'] for m in ops(b)]==(['talk'] if n==2 else []),b.logs[-4:])
for qid,seq,site,scene in [(66422,2,4260907,7),(66422,3,4260913,8),(66422,255,4260915,9),
                           (66423,1,4261306,3),(66423,2,4260916,4),(66423,255,4260908,5)]:
    b = bridge(155,active=[(qid,seq)],level=36)
    talk(b,obj(site),qid)
    ret(b,qid,scene,[1,0,0,0] if seq==255 else [0,0])
    check('rider route %d/%d'%(qid,seq),plays(b)==[scene] and [m['op'] for m in ops(b)]==['complete' if seq==255 else 'talk'],b.logs[-4:])
investigation = dict(TRIAL, QUEST_TRIAL='66054', QUEST_EOBJ='1', QUEST_EVENT_ENEMIES='1', QUEST_REPORT_TRADE='1')
for key in ('QUEST_EOBJ','QUEST_EVENT_ENEMIES','QUEST_REPORT_TRADE','QUEST_ALLOW_HANDOVER','QUEST_VARS'):
    env(**dict(investigation, **{key:'0'}))
    b = bridge(145,completed=[66414],level=35)
    check('investigation closed '+key,66054 not in b.evflow.plans.quests)
env(**investigation)
b = bridge(145,completed=[66414],level=35)
check('investigation offer',available(66054),b.build_logs[-4:])
b = bridge(145,active=[(66054,1)],level=35)
talk(b,obj(4296977),66054)
check('investigation search',plays(b)==[3],b.logs[-4:])
ret(b,66054,3,[0,0],status=0x32)
check('investigation cancel search',not ops(b) and not b.evflow.open)
talk(b,obj(4296977),66054)
ret(b,66054,3,[0,0])
check('investigation site',[(m['op'],m.get('instance')) for m in ops(b)]==[('interact',4296977)],b.logs[-4:])
for result in ('trade-cancel','reward-cancel','refuse','success'):
    b = bridge(145,active=[(66054,255)],level=35)
    talk(b,obj(4260832),66054)
    ret(b,66054,5,[int(result!='trade-cancel'),0,0])
    if result=='trade-cancel':
        check('investigation cancel trade',plays(b)==[5] and not ops(b) and not b.evflow.open)
        continue
    check('investigation trade '+result,[m['op'] for m in ops(b)]==['hand-over'],b.logs[-4:])
    answer(b,entry=entry(66054,255))
    ret(b,66054,6,[int(result!='reward-cancel'),1,0,0])
    check('investigation hold scene '+result,plays(b)==[5,6],b.logs[-4:])
    if result=='reward-cancel':
        check('investigation cancel reward',len(ops(b))==1 and not b.evflow.open)
        continue
    check('investigation claim '+result,ops(b)[-1]['op']=='complete' and ops(b)[-1]['choice']==1)
    if result=='refuse':
        answer(b,accepted=False,reason='declined')
        check('investigation refusal',plays(b)==[5,6] and not b.evflow.open)
    else:
        answer(b,cleared=True,completeFlag=True)
        check('investigation conclusion',plays(b)==[5,6,7],b.logs[-4:])
        ret(b,66054,7,[0,0])
        check('investigation finished once',len(ops(b))==2 and not b.evflow.open)
for qid,seq,zone,site,scene,op in [(66054,2,145,4248257,4,'talk'),(66419,1,154,3656535,2,'talk'),
                                   (66419,255,154,4257008,3,'complete'),(66420,255,155,4260907,2,'complete')]:
    b = bridge(zone,active=[(qid,seq)],level=36)
    talk(b,obj(site),qid)
    ret(b,qid,scene,[1,0,0,0] if op=='complete' else [0,0])
    check('investigation route %d/%d'%(qid,seq),plays(b)==[scene] and [m['op'] for m in ops(b)]==[op],b.logs[-4:])

funeral = dict(TRIAL, QUEST_TRIAL='66412')
for key, val in [('QUEST_VARS','0'),('QUEST_VARS_SEED','off'),('QUEST_VARS_COMPLETE','first'),('QUEST_ALLOW_HANDOVER','0')]:
    env(**dict(funeral, **{key:val}))
    b = bridge(145,completed=[69403],level=35)
    check('funeral closed '+key,66412 not in b.evflow.plans.quests)
env(**funeral)
b = bridge(145,completed=[69403],level=35)
check('funeral offer',available(66412),b.build_logs[-4:])
for seq,site,head in [(1,4265610,2),(2,4313439,11),(2,4313440,13),(2,4313441,15),(2,4313442,17),
                      (4,4313448,36),(4,4313436,38),(4,4313450,48),(4,4313453,50)]:
    b = bridge(140,active=[(66412,seq)],level=35)
    talk(b,obj(site),66412)
    check('funeral target %d' % site,plays(b)==[head],b.logs[-4:])
    ret(b,66412,head,[0,0],status=0x32)
    check('funeral cancel %d' % site,not ops(b) and not b.evflow.open)
    talk(b,obj(site),66412)
    ret(b,66412,head,[0,0])
    check('funeral pickup %d' % site,[m['op'] for m in ops(b)]==['talk'],b.logs[-4:])
for qid,seq,zone,site,head,after in [(66412,3,140,4265609,27,4),(66412,5,140,4265609,52,255),(66414,1,152,1146516,2,255)]:
    b = bridge(zone,active=[(qid,seq)],level=35)
    talk(b,obj(site),qid)
    ret(b,qid,head,[0,0,0])
    check('funeral decline trade %d' % head,not ops(b) and not b.evflow.open)
    talk(b,obj(site),qid)
    ret(b,qid,head,[1,0,0])
    check('funeral trade %d' % head,[m['op'] for m in ops(b)]==['hand-over'],b.logs[-4:])
    answer(b,entry=entry(qid,after))
    check('funeral followup %d' % head,plays(b)==[head,head,head+1],b.logs[-4:])
    ret(b,qid,head+1,[0,0])
    check('funeral closed %d' % head,not b.evflow.open)
for qid,head in [(66412,61),(66414,5)]:
    b = bridge(145,active=[(qid,255)],level=35)
    talk(b,obj(4100772),qid)
    ret(b,qid,head,[1,0,0,0])
    check('funeral reward %d' % qid,[m['op'] for m in ops(b)]==['complete'],b.logs[-4:])
env(**dict(TRIAL, QUEST_TRIAL='66053'))
b = bridge(139,completed=[66393],level=34)
check('Sands offer',available(66053),b.build_logs[-4:])
for zone,seq,site,scene in [(128,1,4101423,2),(212,3,4309225,8)]:
    b = bridge(zone,active=[(66053,seq)],level=34)
    talk(b,obj(site),66053)
    check('Sands talk scene %d' % scene,plays(b)==[scene],b.logs[-4:])
    ret(b,66053,scene,[0,0])
    check('Sands talk %d' % scene,[m['op'] for m in ops(b)]==['talk'],b.logs[-4:])
for zone,seq in [(128,2),(212,1),(212,3)]:
    b = bridge(zone,active=[(66053,seq)],level=34,keep_entry=True)
    check('Sands wrong arrival %d/%d' % (zone,seq),not plays(b) and not ops(b))
for status in (0x32,0):
    b = bridge(212,active=[(66053,2)],level=34,keep_entry=True)
    check('Sands arrival scene',plays(b)==[3] and not ops(b) and b.evflow.sands_arrival() is None,b.logs[-4:])
    ret(b,66053,3,[0,0],status=status)
    check('Sands arrival result %d' % status,[m['op'] for m in ops(b)]==([] if status else ['room-arrival']),b.logs[-4:])
    if not status:
        answer(b,entry=entry(66053,3))
    check('Sands arrival finished',not b.evflow.open and b.evmirror.active[66053]['seq']==(2 if status else 3))
b = bridge(145,active=[(66053,255)],level=34)
talk(b,obj(4260832),66053)
ret(b,66053,9,[0,0,0])
check('Sands menu back',plays(b)==[9] and not ops(b) and not b.evflow.open,b.logs[-4:])
talk(b,obj(4260832),66053)
ret(b,66053,9,[1,0,0])
check('Sands reward',[m['op'] for m in ops(b)]==['complete'],b.logs[-4:])
answer(b,cleared=True,completeFlag=True)
check('Sands concluding cutscene',plays(b)==[9,9,10],b.logs[-4:])
ret(b,66053,10,[0,0])
check('Sands closed',not b.evflow.open and 66053 in b.evmirror.completed)
titan = dict(TRIAL, QUEST_TRIAL='66393', DUTY_TITAN_TRIAL='1', QUEST_EOBJ='1')
for off in ('DUTY','DUTY_TITAN_TRIAL','DUTY_COMBAT','QUEST_EOBJ'):
    env(**dict(titan, **{off:'0'}))
    b = bridge(139,completed=[66392],level=34)
    check('Titan closed without '+off,66393 not in b.evflow.plans.quests)
env(**titan)
b = bridge(139,completed=[66392],level=34)
check('Titan offer',available(66393),b.build_logs[-4:])
talk(b,obj(4260014),66393)
check('Titan offer scene',plays(b)==[0],b.logs[-4:])
b = bridge(139,active=[(66393,1)],level=34)
talk(b,obj(4293686),66393)
check('Titan crystal scene',plays(b)==[2],b.logs[-4:])
ret(b,66393,2,[0,0],status=0x32)
check('Titan crystal cancel',not ops(b) and not b.evflow.open)
talk(b,obj(4293686),66393)
ret(b,66393,2,[0,0])
check('Titan crystal once',[(m['op'],m.get('instance')) for m in ops(b)]==[('interact',4293686)],b.logs[-4:])
b = bridge(139,active=[(66393,255)],level=34)
talk(b,obj(4260022),66393)
check('Titan report',plays(b)==[6],b.logs[-4:])
ret(b,66393,6,[1,0,0])
check('Titan complete',[m['op'] for m in ops(b)]==['complete'],b.logs[-4:])

crystal = dict(TRIAL, QUEST_TRIAL='66492', QUEST_EOBJ='1', QUEST_REPORT_TRADE='1')
for key in ('QUEST_EOBJ','QUEST_VARS','QUEST_REPORT_TRADE','QUEST_ALLOW_HANDOVER'):
    env(**dict(crystal, **{key:'0'}))
    b = bridge(145,completed=[66491],level=41)
    check('crystal closed '+key,66492 not in b.evflow.plans.quests)
env(**crystal)
for qid,prev,zone,site in [(66489,66488,132,4265780),(66491,66489,145,4260889),(66492,66491,145,4260892),
                          (66495,66492,145,4260889),(66496,66495,138,4266607),(66497,66496,138,4266607),
                          (66498,66497,138,4266607),(66499,66498,138,4268612)]:
    b=bridge(zone,completed=[prev],level=42)
    check('crystal offer %d'%qid,available(qid),b.build_logs[-4:])
    talk(b,obj(site),qid)
    ret(b,qid,0,[1,0,0])
    check('crystal accept %d'%qid,plays(b)[:1]==[0] and [o['op'] for o in ops(b)]==['accept'],b.logs[-4:])
    if not ops(b): continue
    answer(b,entry=entry(qid,255 if qid in (66489,66491,66495) else 1))
    check('crystal intro %d'%qid,plays(b)==[0,1],b.logs[-4:])
    ret(b,qid,1,[0,0])
for seq,site,scene,item in [(1,4299848,2,2000742),(2,4335308,4,2000837)]:
    b=bridge(145,active=[(66492,seq)],level=41)
    for choice in (0,1,2000838,item):
        talk(b,obj(site),66492)
        ret(b,66492,scene,[choice,0,0])
        check('crystal tool %d/%d'%(seq,choice),[(o.get('instance'),o.get('eventItem')) for o in ops(b)]==
              ([(site,item)] if choice==item else []),b.logs[-4:])
for qid,seq,zone,site,head,item in [(66491,255,145,4260892,2,3149),(66492,3,145,4260892,6,0),(66492,255,145,4260889,8,3628),
                                    (66495,255,138,4266607,2,3411),(66497,3,138,4268449,5,0),(66497,255,138,4266607,8,0),
                                    (66498,255,138,4268612,6,0)]:
    b=bridge(zone,active=[(qid,seq)],level=42)
    b.r_quest_update(dict(type='quest-update',entry=entry(qid,seq,counters={'UI8BH':1})))
    talk(b,obj(site),qid)
    ret(b,qid,head,[1,0,0])
    check('crystal trade %d/%d'%(qid,seq),[o['op'] for o in ops(b)]==['hand-over'],b.logs[-4:])
    if not ops(b): continue
    answer(b,entry=entry(qid,255,counters={'UI8BH':1}))
    ret(b,qid,head+1,[1,item,0,0] if seq==255 else [0,0])
    if seq==255:
        check('crystal choice %d'%qid,ops(b)[-1].get('choice')==item,ops(b)[-1])
    check('crystal after trade %d/%d'%(qid,seq),plays(b)==[head,head+1] and [o['op'] for o in ops(b)]==
          (['hand-over','complete'] if seq==255 else ['hand-over']),b.logs[-4:])
for qid,seq,site,scene in [(66489,255,4260889,3),(66496,1,4268434,2),(66496,1,4268432,3),(66496,1,4268436,4),(66496,255,4266607,5),
                          (66497,1,4268470,2),(66497,2,4266607,3),(66498,1,4329171,2),(66498,2,4300024,3),
                          (66499,1,4268615,2),(66499,1,4329167,3),(66499,1,4268614,4),(66499,255,4268612,5)]:
    b=bridge(145 if qid==66489 else 138,active=[(qid,seq)],level=42)
    talk(b,obj(site),qid)
    ret(b,qid,scene,[1,2812 if qid==66489 else 0,0,0] if seq==255 else [0,0])
    check('crystal scene %d/%d'%(qid,scene),plays(b)==[scene] and [o['op'] for o in ops(b)]==
          ['complete' if seq==255 else 'talk'],b.logs[-4:])

snow = dict(TRIAL, QUEST_TRIAL='66517', QUEST_EOBJ='1', SPARK_REPORT='1')
for off in ('QUEST_EOBJ','SCENES_NEW'):
    env(**dict(snow, **{off:'0'}))
    b=bridge(155,completed=[66516],level=44)
    check('snow closed '+off,not available(66517))
env(**dict(snow, SPARK_REPORT='0'))
b=bridge(130,completed=[66055],level=44)
check('spark stays closed without report trial',not available(66056))
env(**snow)
b=bridge(212,active=[(66056,255)],level=44)
talk(b,obj(4326395),66056)
ret(b,66056,3,[0,0,0])
check('spark decline skips cutscene',plays(b)==[3] and not ops(b) and not b.evflow.open,b.logs[-4:])
for qid,prev,zone,site in [(66056,66055,130,4277023),(66514,66056,212,4309241),(66516,66514,155,4260908),(66517,66516,155,4273884)]:
    b=bridge(zone,completed=[prev],level=44)
    check('snow offer %d'%qid,available(qid),b.build_logs[-4:])
    talk(b,obj(site),qid)
    ret(b,qid,0,[1,0,0])
    check('snow accept %d'%qid,[o['op'] for o in ops(b)]==['accept'],b.logs[-4:])
    if ops(b):
        answer(b,entry=entry(qid,1 if qid in (66516,66517) else 255))
        ret(b,qid,1,[0,0])
        check('snow intro %d'%qid,plays(b)==[0,1] and not b.evflow.open,b.logs[-4:])
b=bridge(155,active=[(66516,1)],level=44)
for ok in (0,1):
    talk(b,obj(4273882),66516)
    ret(b,66516,2,[ok,2000842,1,0,0] if ok else [0,0])
    check('snow letter %d'%ok,[o['op'] for o in ops(b)]==(['hand-over'] if ok else []),b.logs[-4:])
if ops(b):
    answer(b,entry=entry(66516,255))
    ret(b,66516,3,[0,0])
    check('snow letter finish',plays(b)==[2,2,3] and not b.evflow.open,b.logs[-4:])
for seq,(site,scene) in enumerate([(4301694,2),(4301697,10),(4301701,16),(4301704,22),(4301713,28)],1):
    b=bridge(155,active=[(66517,seq)],level=44)
    talk(b,obj(site),66517)
    ret(b,66517,scene,[0,0],status=0x32)
    check('snow cancelled %d'%seq,plays(b)==[scene] and not ops(b) and not b.evflow.open,b.logs[-4:])
    talk(b,obj(site),66517)
    ret(b,66517,scene,[0,0])
    check('snow footprint %d'%seq,[(o['op'],o.get('instance')) for o in ops(b)]==[('interact',site)],b.logs[-4:])
b=bridge(155,active=[(66517,6)],level=44)
talk(b,obj(4274654),66517)
ret(b,66517,62,[0,0])
check('snow bridge',plays(b)==[62] and [o['op'] for o in ops(b)]==['talk'],b.logs[-4:])
for qid,zone,site,head,item,tail in [(66056,212,4326395,3,27644,4),(66514,155,4260908,2,3649,3),
                                     (66516,155,4273884,4,3431,None),(66517,155,4273900,73,0,None)]:
    b=bridge(zone,active=[(qid,255)],level=44)
    talk(b,obj(site),qid)
    ret(b,qid,head,[1,item,0,0])
    check('snow report %d'%qid,[(o['op'],o.get('choice')) for o in ops(b)]==[('complete',item)],b.logs[-4:])
    if ops(b):
        answer(b,cleared=True,completeFlag=True)
        if tail:
            ret(b,qid,tail,[0,0])
        if qid==66056:
            check('spark does not issue speculative travel',not any('scene travel request' in line for line in b.logs)
                  and [m['name'] for m in b.link.msgs if m.get('type')=='command']==['scene on','scene off']
                  and not any(m.get('type')=='travel-op' for m in b.link.msgs),b.logs[-4:])
        check('snow close %d'%qid,plays(b)==([head,tail] if tail else [head]) and not b.evflow.open,b.logs[-4:])

cave = dict(TRIAL, QUEST_TRIAL='66518', QUEST_EOBJ='1', QUEST_EVENT_ENEMIES='1')
for off in ('QUEST_EOBJ','QUEST_EVENT_ENEMIES','SCENES_NEW'):
    env(**dict(cave, **{off:'0'}))
    b=bridge(155,completed=[66517],level=44)
    check('cave closed '+off,not available(66518))
env(**cave)
b=bridge(155,completed=[66517],level=44)
check('cave offer',available(66518),b.build_logs[-4:])
talk(b,obj(4273899),66518)
ret(b,66518,0,[1,0,0])
check('cave accept',[o['op'] for o in ops(b)]==['accept'],b.logs[-4:])
if ops(b):
    answer(b,entry=entry(66518,1))
    ret(b,66518,1,[0,0])
    check('cave intro',plays(b)==[0,1] and not b.evflow.open,b.logs[-4:])
for seq,site,scene,op in [(1,4273900,2,'talk'),(2,4301773,4,'interact'),(255,4273899,5,'complete')]:
    b=bridge(155,active=[(66518,seq)],level=44)
    talk(b,obj(site),66518)
    ret(b,66518,scene,[0,0],status=0x32)
    check('cave cancel %d'%seq,plays(b)==[scene] and not ops(b) and not b.evflow.open,b.logs[-4:])
    talk(b,obj(site),66518)
    ret(b,66518,scene,[1,0,0] if seq==255 else [0,0])
    check('cave '+op,[o['op'] for o in ops(b)]==[op],b.logs[-4:])
    if seq==2 and ops(b):
        check('cave exact site',(ops(b)[0]['eobj'],ops(b)[0]['instance'])==(2002265,4301773))
for zone,seq,site in [(155,1,4301773),(155,2,4301774),(155,255,4301773),(154,2,4301773)]:
    b=bridge(zone,active=[(66518,seq)],level=44)
    talk(b,obj(site),66518)
    check('cave reject %d/%d/%d'%(zone,seq,site),not plays(b) and not ops(b),b.logs[-4:])

marsh = dict(TRIAL, QUEST_TRIAL='66522', QUEST_EOBJ='1', QUEST_EVENT_ENEMIES='1')
for off in ('QUEST_EOBJ','QUEST_EVENT_ENEMIES','SCENES_NEW'):
    env(**dict(marsh, **{off:'0'}))
    b=bridge(156,completed=[66520],level=44)
    check('marsh closed '+off,not available(66522))
env(**marsh)
for qid,prev,zone,site in [(66520,66519,155,4274605),(66522,66520,156,4264515)]:
    b=bridge(zone,completed=[prev],level=44)
    check('marsh offer %d'%qid,available(qid),b.build_logs[-4:])
    talk(b,obj(site),qid)
    ret(b,qid,0,[1,0,0])
    check('marsh accept %d'%qid,[o['op'] for o in ops(b)]==['accept'],b.logs[-4:])
    if ops(b):
        answer(b,entry=entry(qid,1))
        ret(b,qid,1,[0,0])
        check('marsh intro %d'%qid,plays(b)==[0,1] and not b.evflow.open,b.logs[-4:])
for qid,seq,site,scene,op in [(66520,1,4264514,2,'talk'),(66520,255,4264515,3,'complete'),
        (66522,1,4301936,3,'interact'),(66522,2,4301946,5,'interact'),
        (66522,3,4277015,6,'talk'),(66522,255,4277017,7,'complete')]:
    b=bridge(156,active=[(qid,seq)],level=44)
    talk(b,obj(site),qid)
    ret(b,qid,scene,[0,0],status=0x32)
    check('marsh cancel %d/%d'%(qid,seq),plays(b)==[scene] and not ops(b) and not b.evflow.open,b.logs[-4:])
    talk(b,obj(site),qid)
    ret(b,qid,scene,[1,0,0] if seq==255 else [0,0])
    check('marsh %d/%d'%(qid,seq),[o['op'] for o in ops(b)]==[op],b.logs[-4:])
    if ops(b):
        if op=='interact':
            check('marsh site %d'%seq,(ops(b)[0]['eobj'],ops(b)[0]['instance'])==(2002200+seq,site))
        if seq==255:
            answer(b,cleared=True,completeFlag=True)
        else:
            answer(b,entry=entry(qid,255 if op=='talk' else (1 if seq==1 else 3)))
        check('marsh close %d/%d'%(qid,seq),not b.evflow.open and not any(
              m.get('type')=='travel-op' for m in b.link.msgs),b.logs[-4:])
for zone,seq,site in [(156,1,4301946),(156,2,4301936),(155,1,4301936),(155,2,4301946)]:
    b=bridge(zone,active=[(66522,seq)],level=44)
    talk(b,obj(site),66522)
    check('marsh reject %d/%d/%d'%(zone,seq,site),not plays(b) and not ops(b),b.logs[-4:])

relay = dict(TRIAL, QUEST_TRIAL='66537', QUEST_EOBJ='1', QUEST_EVENT_ENEMIES='1', QUEST_REPORT_TRADE='1')
for off in ('QUEST_EOBJ','QUEST_EVENT_ENEMIES','SCENES_NEW','QUEST_REPORT_TRADE','QUEST_VARS','QUEST_ALLOW_HANDOVER','QUEST_VARS_SEED'):
    env(**dict(relay, **{off:'off' if off=='QUEST_VARS_SEED' else '0'}))
    b=bridge(156,completed=[66522],level=45)
    check('relay closed '+off,not available(66537))
env(**relay)
b=bridge(156,completed=[66522],level=45)
check('relay available',available(66537),b.build_logs[-5:])
talk(b,obj(4277017),66537)
ret(b,66537,0,[1,0,0])
check('relay accept',[o['op'] for o in ops(b)]==['accept'],b.logs[-4:])
if ops(b):
    answer(b,entry=entry(66537,1,counters={'UI8DH':1}))
    ret(b,66537,1,[0,0])
    check('relay intro',plays(b)==[0,1] and not b.evflow.open,b.logs[-4:])
for offset,head in enumerate((6,2,8,4,10)):
    site=4300103+offset
    b=bridge(156,active=[(66537,1)],level=45)
    for choice in (0,1,2000765,2000766):
        talk(b,obj(site),66537)
        ret(b,66537,head,[choice,0,0])
        check('relay selection %d/%d'%(offset,choice),not ops(b) and
              (plays(b)[-2:]==[head,head+1] if choice==2000766 else not b.evflow.open),b.logs[-4:])
    ret(b,66537,head+1,[0,0])
    check('relay use %d'%site,[(o['op'],o.get('eobj'),o.get('instance'),o.get('eventItem')) for o in ops(b)]==
          [('interact',2002230+offset,site,2000766)],b.logs[-5:])
b=bridge(156,active=[(66537,255)],level=45)
talk(b,obj(4277017),66537)
ret(b,66537,12,[0,0])
check('relay trade cancel',not ops(b) and not b.evflow.open)
talk(b,obj(4277017),66537)
ret(b,66537,12,[1,2000766,1,0,0])
check('relay trade',[o['op'] for o in ops(b)]==['hand-over'],b.logs[-4:])
if ops(b):
    answer(b,entry=entry(66537,255))
    ret(b,66537,13,[1,0,0])
    check('relay reward',plays(b)==[12,12,13] and ops(b)[-1]['op']=='complete',b.logs[-4:])

uniform = dict(TRIAL, QUEST_TRIAL='66538,69407', QUEST_RANGE='1', QUEST_EOBJ='1',
               QUEST_EVENT_ENEMIES='1', QUEST_REPORT_TRADE='1')
for off in ('QUEST_RANGE','QUEST_RANGE_FALLBACK','QUEST_EVENT_ENEMIES','QUEST_EOBJ','SCENES_NEW'):
    env(**dict(uniform, **{off:'0'}))
    b=bridge(156,completed=[66522],level=45)
    check('salute closed '+off,not available(66538))
def salute_links(b):
    return sum(name=='ActorControlSelf' and data==bf.e3.p_acs(41,23,1) for name,_,data,_ in b.c.sent)

env(**TRIAL)
check('salute trial off',salute_links(bridge(156,completed=[66538],level=45,keep_entry=True))==0)
env(**uniform)
b=bridge(156,active=[(66538,255)],level=45,keep_entry=True)
check('salute not granted before report',salute_links(b)==0)
for _ in range(2):
    b.r_quest_state(dict(type='quest-state',active=[],completed=[66538],attuned=[],level=45,jobId=3))
check('salute once on completion',salute_links(b)==1,b.logs[-5:])
check('salute restored on login',salute_links(bridge(156,completed=[66538],level=45,keep_entry=True))==1)
b=bridge(156,active=[(66539,1)],completed=[66538],level=45)
check('uniform legacy conflict',not available(69407))
for qid,prev,site in [(66538,66522,4264515),(69407,66538,4264516)]:
    b=bridge(156,completed=[prev],level=45)
    check('salute offer %d'%qid,available(qid),b.build_logs[-4:])
    talk(b,obj(site),qid)
    ret(b,qid,0,[1,0,0])
    check('salute accept %d'%qid,[o['op'] for o in ops(b)]==['accept'],b.logs[-4:])
    if ops(b):
        answer(b,entry=entry(qid,1))
        ret(b,qid,1,[0,0])
        check('salute intro %d'%qid,plays(b)==[0,1] and not b.evflow.open,b.logs[-4:])
b=bridge(156,active=[(66538,1)],level=45)
bf.rgf.on_pos(b,(-502.741,-2.016,-470.709),1)
check('salute range',[o.get('levelRow') for o in ops(b)]==[4324033],b.logs[-4:])
if ops(b):
    answer(b,entry=entry(66538,1))
    check('salute notice',plays(b)==[2],b.logs[-4:])
for n in range(3):
    b=bridge(156,active=[(66538,1)],level=45)
    b.r_quest_update(dict(type='quest-update',entry=entry(66538,1,counters={'UI8AL':n})))
    talk(b,obj(4300142),66538)
    scene=4 if n==2 else 3
    check('salute observation %d'%n,plays(b)==[scene],b.logs[-4:])
    ret(b,66538,scene,[0,0])
    check('salute credit %d'%n,[o['op'] for o in ops(b)]==(['interact'] if n==2 else []),b.logs[-4:])
b=bridge(156,active=[(66538,255)],level=45)
talk(b,obj(4264515),66538)
ret(b,66538,7,[1,0,0])
check('salute reward',[o['op'] for o in ops(b)]==['complete'],b.logs[-4:])
for seq,site,head,target in [(2,4264516,2,3),(3,4880816,4,255),(255,4264516,6,255)]:
    b=bridge(156,active=[(69407,seq)],level=45)
    talk(b,obj(site),69407)
    ret(b,69407,head,[0,0])
    check('uniform cancel %d'%seq,not ops(b) and not b.evflow.open,b.logs[-4:])
    talk(b,obj(site),69407)
    ret(b,69407,head,[1,0,0])
    check('uniform trade %d'%seq,[o['op'] for o in ops(b)]==['hand-over'],b.logs[-4:])
    if ops(b):
        answer(b,entry=entry(69407,target))
        ret(b,69407,head+1,[1,0,0] if seq==255 else [0,0])
        check('uniform follow-up %d'%seq,plays(b)==[head,head,head+1] and
              [o['op'] for o in ops(b)]==(['hand-over','complete'] if seq==255 else ['hand-over']),b.logs[-4:])

wind58 = dict(TRIAL, QUEST_TRIAL='66055', DUTY_GARUDA_TRIAL='1')
for off in ('DUTY','DUTY_GARUDA_TRIAL','DUTY_COMBAT','SCENES_NEW'):
    env(**dict(wind58, **{off:'0'}))
    b = bridge(132,completed=[66511],level=44)
    check('Garuda closed '+off,not available(66055))
env(**wind58)
b = bridge(132,completed=[66511],level=44)
check('Garuda offer',available(66055),b.build_logs[-4:])
def flights(b):
    return [m['name'] for m in b.link.msgs if m.get('type')=='command' and m.get('name','').startswith('trial move ')]

for approved,seq,status in [(False,1,0),(True,2,0),(True,1,53),(True,1,0)]:
    b = bridge(132,completed=[66511],level=44)
    talk(b,obj(4265780),66055)
    check('Garuda Cid offer scene',plays(b)==[0],b.logs[-4:])
    ret(b,66055,0,[1,0,0])
    check('Garuda Cid request',[m['op'] for m in ops(b)]==['accept'] and plays(b)==[0],b.logs[-4:])
    answer(b,accepted=approved,entry=entry(66055,seq) if approved else None)
    valid=approved and seq==1
    check('Garuda flight gated',plays(b)==([0,1] if valid else [0]) and not flights(b),b.logs[-5:])
    if valid:
        ret(b,66055,1,[11,13],status=status)
        ret(b,66055,1,[11,13])
        answer(b,entry=entry(66055,1))
    check('Garuda departure once',not b.evflow.open and flights(b)==(['trial move 66055'] if valid and not status else []),b.logs[-5:])
for seq,choice,status in [(1,[],0),(1,[0],0),(1,[1],53),(1,[1,1],0),(1,[1],0),(2,[1],0)]:
    b=bridge(132,active=[(66055,seq)],level=44)
    talk(b,obj(4265780),66055)
    check('Garuda retry scene',plays(b)==([4] if seq==1 else []),b.logs[-4:])
    ret(b,66055,4,choice+[17,19],status=status)
    ret(b,66055,4,[1,0,0])
    check('Garuda retry once',not b.evflow.open and not ops(b) and b.evmirror.active[66055]['seq']==seq and
          flights(b)==(['trial move 66055'] if seq==1 and not status and choice==[1] else []),b.logs[-5:])
for status,tail in [(53,[0,0]),(0,[1,0,0])]:
    b=bridge(132,completed=[66511],level=44)
    talk(b,obj(4265780),66055)
    ret(b,66055,0,[1,0,0])
    answer(b,entry=entry(66055,1))
    check('Garuda hold during departure',b.evflow.using_cutscene_hold() and plays(b)==[0,1])
    ret(b,66055,1,tail,status=status)
    check('Garuda interrupted flight releases',not flights(b) and not b.evflow.open and not b.evflow.using_cutscene_hold())
    for choice in (0,1):
        talk(b,obj(4265780),66055)
        ret(b,66055,4,[choice,23,25])
        check('Garuda same connection retry '+str(choice),not b.evflow.open and flights(b)==['trial move 66055']*choice)
    check('Garuda no duplicate acceptance',plays(b)==[0,1,4,4] and [x['op'] for x in ops(b)]==['accept'] and
          names(b).count('EventFinish')==3 and b.evmirror.active[66055]['seq']==1,b.logs[-6:])
b=bridge(132,completed=[66511],level=44)
talk(b,obj(4265780),66055)
ret(b,66055,0,[0,17,19])
check('Garuda decline stays in town',plays(b)==[0] and not flights(b) and not ops(b) and not b.evflow.open)
for seq,site,scene in [(1,4332319,3),(2,4332319,6),(255,4277023,8)]:
    b = bridge(130 if seq==255 else 331,active=[(66055,seq)],level=44)
    talk(b,obj(site),66055)
    check('Garuda scene %d'%scene,plays(b)==[scene],b.logs[-4:])
    ret(b,66055,scene,[1,0,0] if seq==255 else [0,0])
    check('Garuda action %d'%seq,[m['op'] for m in ops(b)]==([] if seq==2 else ['complete' if seq==255 else 'talk']),b.logs[-4:])
for zone,seq in [(331,3),(130,2),(130,255)]:
    b=bridge(zone,active=[(66055,seq)],level=44,keep_entry=True)
    check('Garuda no arrival %d/%d'%(zone,seq),not plays(b) and not ops(b))
for status in (0x32,0):
    b=bridge(130,active=[(66055,3)],level=44,keep_entry=True)
    check('Garuda landing',plays(b)==[7] and not ops(b) and b.evflow.garuda_arrival() is None,b.logs[-4:])
    ret(b,66055,7,[0,0],status=status)
    check('Garuda landing result %d'%status,[(m['op'],m['questId']) for m in ops(b)]==([] if status else [('room-arrival',66055)]),b.logs[-4:])
    if not status:
        answer(b,entry=entry(66055,255))
    check('Garuda landing close',not b.evflow.open and b.evmirror.active[66055]['seq']==(3 if status else 255))

stone11 = dict(TRIAL, QUEST_TRIAL='66488', DUTY_VIGIL_TRIAL='1')
for off in ('DUTY','DUTY_VIGIL_TRIAL','DUTY_COMBAT','SCENES_NEW'):
    env(**dict(stone11, **{off:'0'}))
    b = bridge(155,completed=[66477],level=41)
    check('Vigil closed '+off,not available(66488))
env(**stone11)
b = bridge(155,completed=[66477],level=41)
check('Vigil offer',available(66488),b.build_logs[-4:])
for seq,site,scene in [(1,4261568,2),(2,4265658,3),(3,4265658,6),(255,4265777,8)]:
    b = bridge(132 if seq==255 else 155,active=[(66488,seq)],level=41)
    talk(b,obj(site),66488)
    check('Vigil scene %d'%scene,plays(b)==[scene],b.logs[-4:])
    ret(b,66488,scene,[1,0,0] if seq==255 else [0,0])
    check('Vigil action %d'%seq,[m['op'] for m in ops(b)]==([] if seq==3 else ['complete' if seq==255 else 'talk']),b.logs[-4:])
for zone,seq in [(155,4),(132,3),(132,255)]:
    b=bridge(zone,active=[(66488,seq)],level=41,keep_entry=True)
    check('Vigil no arrival %d/%d'%(zone,seq),not plays(b) and not ops(b))
for status in (0x32,0):
    b=bridge(132,active=[(66488,4)],level=41,keep_entry=True)
    check('Vigil landing',plays(b)==[7] and not ops(b) and b.evflow.vigil_arrival() is None,b.logs[-4:])
    ret(b,66488,7,[0,0],status=status)
    check('Vigil landing result %d'%status,[(m['op'],m['questId']) for m in ops(b)]==([] if status else [('room-arrival',66488)]),b.logs[-4:])
    if not status:
        answer(b,entry=entry(66488,255))
    check('Vigil landing close',not b.evflow.open and b.evmirror.active[66488]['seq']==(4 if status else 255))

bray = dict(TRIAL, QUEST_TRIAL='66368', DUTY_BRAY_TRIAL='1', QUEST_REPORT_TRADE='1')
for off in ('DUTY','DUTY_BRAY_TRIAL','DUTY_COMBAT','QUEST_REPORT_TRADE'):
    env(**dict(bray, **{off:'0'}))
    b = bridge(137, completed=[66367], level=32)
    check('Bray closed without '+off, 66368 not in b.evflow.plans.quests)
env(**bray)
b = bridge(137, completed=[66367], level=32)
check('Bray offer',available(66368), b.build_logs[-4:])
for seq, site, scene in [(1,4258438,2),(2,4258449,3),(3,4258449,4),(4,4258449,5)]:
    b = bridge(137,active=[(66368,seq)],completed=[66367],level=32)
    talk(b,obj(site),66368)
    check('Bray scene %d' % scene,plays(b)==[scene],b.logs[-4:])
    ret(b,66368,scene,[0,0])
    check('Bray talk %d' % scene,[m['op'] for m in ops(b)]==([] if seq==3 else ['talk']),b.logs[-4:])
b = bridge(137,active=[(66368,255)],completed=[66367],level=32)
talk(b,obj(4258355),66368)
ret(b,66368,6,[0,0])
check('Bray cancelled trade',not ops(b) and not b.evflow.open)
talk(b,obj(4258355),66368)
ret(b,66368,6,[1,0,0])
check('Bray cheese', [m['op'] for m in ops(b)]==['hand-over'],b.logs[-4:])
answer(b,entry=entry(66368,255))
check('Bray reward',plays(b)[-1:]==[7],b.logs[-4:])

egg = dict(TRIAL, QUEST_TRIAL='69401', QUEST_EOBJ='1', QUEST_EVENT_ENEMIES='1', QUEST_EOBJ_SPAWN='1')
env(**dict(egg, QUEST_EOBJ_SPAWN='0'))
b = bridge(153, completed=[66350], level=30)
check('egg needs object spawning', 69401 not in b.evflow.plans.quests)
env(**egg)
b = bridge(153, completed=[66350], level=30)
check('egg offer', available(69401), b.build_logs[-4:])
b = bridge(153, active=[(69401,1)], completed=[66350], level=30)
for seq, site, base, scene in [(1,4335236,2002646,3), (2,4330015,2002574,6)]:
    bf.stn.spawn_objects(b)
    entity = b.evflow.table.entity_of.get(('eobj',site))
    check('egg spawned %d' % seq, entity is not None and not bf.stn.spawn_objects(b), b.logs[-5:])
    count = len(ops(b))
    if seq==2:
        talk(b, obj(old_egg), 69401)
        check('egg stale target', not b.evflow.open and len(ops(b))==count)
    old_egg = entity
    talk(b, obj(entity or 0), 69401)
    check('egg scene %d' % seq, plays(b)[-1:]==[scene], b.logs[-4:])
    ret(b,69401,scene,[0,0],status=0x32)
    check('egg cancel %d' % seq, not b.evflow.open and len(ops(b))==count)
    talk(b, obj(entity or 0), 69401)
    ret(b,69401,scene,[0,0])
    check('egg interaction %d' % seq, [(m.get('eobj'),m.get('instance')) for m in ops(b)[count:]]==[(base,site)], b.logs[-4:])
    answer(b,entry=entry(69401,1 if seq==1 else 3))
    if seq==1:
        b.r_quest_update(dict(type='quest-update', entry=entry(69401,2)))
talk(b, obj(4256140),69401)
ret(b,69401,10,[1,0,0])
check('egg delivery', ops(b)[-1]['op']=='hand-over', b.logs[-4:])
answer(b,entry=entry(69401,255))
check('egg follow-up', plays(b)[-2:]==[10,11])
ret(b,69401,11,[0,0])
b = bridge(146, active=[(69401,255)], completed=[66350],level=30)
talk(b,obj(4108786),69401)
check('egg reward', plays(b)==[12], b.logs[-4:])

coast = dict(TRIAL, QUEST_TRIAL='66348', QUEST_EOBJ='1', QUEST_EVENT_ENEMIES='1', QUEST_REPORT_TRADE='1')
env(**dict(coast, QUEST_REPORT_TRADE='0'))
b = bridge(137, completed=[66347], level=30)
check('coast disabled without trade', 66348 not in b.evflow.plans.quests)
env(**coast)
b = bridge(137, completed=[66347], level=30)
check('coast offer', available(66348), b.build_logs[-5:])
for value in ([], [0], [1], [2000637], [2000636, 1], [2000636]):
    b = bridge(137, active=[(66348,1)], completed=[66347], level=30)
    talk(b, obj(4291559), 66348)
    check('coast inventory', plays(b)==[2] and not ops(b), b.logs[-4:])
    ret(b, 66348, 2, value + [0, 0])
    if value == [2000636]:
        check('coast placement', [(m['op'],m.get('eventItem'),m.get('instance')) for m in ops(b)] ==
              [('interact',2000636,4291559)], b.logs[-4:])
        answer(b, entry=entry(66348,2))
    check('coast selection %s' % value, not b.evflow.open and len(ops(b))==int(value==[2000636]), b.logs[-4:])
b = bridge(137, active=[(66348,2)], completed=[66347], level=30)
talk(b, obj(4334883), 66348)
check('coast scenery inert', not plays(b) and not ops(b))
talk(b, obj(4334884), 66348)
check('coast wait', plays(b)==[6], b.logs[-4:])
ret(b, 66348, 6, [0,0], status=0x32)
check('coast wait cancelled', not ops(b) and not b.evflow.open)
talk(b, obj(4334884), 66348)
ret(b, 66348, 6, [0,0])
check('coast waited', [(m['op'],m.get('instance')) for m in ops(b)]==[('interact',4334884)], b.logs[-4:])
answer(b, entry=entry(66348,2))
b = bridge(137, active=[(66348,255)], completed=[66347], level=30)
talk(b, obj(4258355), 66348)
ret(b, 66348, 8, [1,0,0])
check('coast trade', [m['op'] for m in ops(b)]==['hand-over'], b.logs[-4:])
answer(b, entry=entry(66348,255))
check('coast reward', plays(b)==[8,9], b.logs[-4:])

for qid, prev, first, site, bait, wait in [(66357,69401,1,4293183,2000643,4293184),
                                            (66358,66357,2,4293189,2000645,4330140)]:
    env(**dict(coast, QUEST_TRIAL=str(qid)))
    b = bridge(146, completed=[prev], level=31)
    check('desert offer %d' % qid, available(qid), b.build_logs[-4:])
    b = bridge(146, active=[(qid,first)], completed=[prev], level=31)
    talk(b,obj(site),qid)
    ret(b,qid,2,[2000636,0,0])
    check('desert wrong bait %d' % qid, not b.evflow.open and not ops(b))
    talk(b,obj(site),qid)
    ret(b,qid,2,[bait,0,0])
    check('desert bait %d' % qid, [m.get('eventItem') for m in ops(b)]==[bait], b.logs[-4:])
    answer(b,entry=entry(qid,first+1))
    talk(b,obj(wait),qid)
    ret(b,qid,6,[0,0])
    check('desert wait %d' % qid, [m.get('instance') for m in ops(b)]==[site,wait], b.logs[-4:])
    answer(b,entry=entry(qid,first+1))
    b = bridge(146, active=[(qid,255)], completed=[prev], level=31)
    talk(b,obj(4108786),qid)
    ret(b,qid,8,[1,0,0])
    check('desert handover %d' % qid, [m['op'] for m in ops(b)]==['hand-over'], b.logs[-4:])
    answer(b,entry=entry(qid,255))
    check('desert reward %d' % qid, plays(b)==[8,9])

# 66336 reuses the same button at three interviews and the report.
env(**dict(TRIAL, QUEST_TRIAL='66336', QUEST_REPORT_TRADE='0'))
b = bridge(154, completed=[66335], level=28)
check('lily closed without report trades', 66336 not in b.evflow.plans.quests)
env(**dict(TRIAL, QUEST_TRIAL='66336', QUEST_REPORT_TRADE='1'))
b = bridge(154, completed=[66335], level=28)
check('lily available', available(66336), b.build_logs[-5:])
talk(b, obj(3656535), 66336)
check('lily offer', plays(b) == [0], b.logs[-4:])
ret(b, 66336, 0, [1, 0, 0])
answer(b, entry=entry(66336, 1, counters={'UI8BH': 1}))
check('lily accepted', plays(b)[-1:] == [1], b.logs[-4:])
ret(b, 66336, 1, [0, 0])
for seq, zone, site, npc, head, after in [(1,132,1140490,1000100,2,2), (2,132,1141124,1000146,4,3),
                                          (3,133,1141267,1000248,6,255), (255,133,4258824,1006263,8,255)]:
    b = bridge(zone, active=[(66336, seq)], completed=[66335], level=28)
    talk(b, obj(site), 66336)
    check('lily trade %d' % seq, plays(b) == [head], b.logs[-4:])
    ret(b, 66336, head, [0, 0])
    check('lily cancel %d' % seq, not b.evflow.open and not ops(b))
    talk(b, obj(site), 66336)
    ret(b, 66336, head, [1, 0, 0])
    check('lily handover %d' % seq, [(m['op'], m.get('npc')) for m in ops(b)] == [('hand-over', npc)], b.logs[-4:])
    answer(b, entry=entry(66336, after, counters={'UI8BH': 1}))
    check('lily follow-up %d' % seq, plays(b)[-1:] == [head + 1], b.logs[-4:])
    ret(b, 66336, head + 1, [1, 0, 0] if seq == 255 else [0, 0])
    if seq == 255:
        check('lily report', [m['op'] for m in ops(b)] == ['hand-over', 'complete'], b.logs[-4:])
        answer(b, cleared=True, completeFlag=True)
    check('lily ends once %d' % seq, not b.evflow.open and len(ops(b)) == (2 if seq == 255 else 1), b.logs[-4:])

# 69399: no report until the host confirms a targeted soothe.
env(**dict(TRIAL, QUEST_TRIAL='69399', QUEST_EMOTE='0'))
b = bridge(212, completed=[66319], level=27)
check('Medrod disabled without target mapping', 69399 not in b.evflow.plans.quests)
env(**dict(TRIAL, QUEST_TRIAL='69399', QUEST_EMOTE='1'))
b = bridge(212, completed=[66319], level=27)
check('Medrod opt-in', available(69399), b.build_logs[-6:])
for zone, seq, site, scene in [(212, 1, 4309174, 2), (154, 2, 4256812, 3)]:
    b = bridge(zone, active=[(69399, seq)], completed=[66319], level=27)
    talk(b, obj(site), 69399)
    check('Medrod talk scene %s' % scene, plays(b) == [scene], b.logs[-3:])
    ret(b, 69399, scene, [0, 0])
    check('Medrod talk advances once %s' % scene, [m['op'] for m in ops(b)] == ['talk'], b.logs[-4:])
b = bridge(154, active=[(69399, 255)], completed=[66319], level=27)
talk(b, obj(4256812), 69399)
check('Medrod reminder', plays(b) == [6], b.logs[-4:])
ret(b, 69399, 6, [0, 0])
check('Medrod reminder never awards', not ops(b) and not b.evflow.open, b.logs[-4:])
b.r_quest_update(dict(type='quest-update', entry=dict(entry(69399, 255), reportEmoteConfirmed=True)))
talk(b, obj(4256812), 69399)
check('Medrod reward after targeted soothe', plays(b)[-1:] == [5], b.logs[-4:])
check('Medrod target mapped', bf.stn.emote_target(b, obj(4256812)) == '1006240')
ret(b, 69399, 5, [0, 0, 0])
check('Medrod cancelled reward', not ops(b) and not b.evflow.open)
talk(b, obj(4256812), 69399)
check('Medrod reward retry', plays(b)[-1:] == [5])
ret(b, 69399, 5, [1, 0, 0])
check('Medrod sends one report', [m['op'] for m in ops(b)] == ['complete'], b.logs[-4:])
answer(b, cleared=True, completeFlag=True)
check('Medrod report closes', not b.evflow.open and 69399 in b.evmirror.completed and not available(69400))
b.evmirror.level = 28
check('Medrod unlocks Ziz at required level', available(69400))
env()

# 66088: scene 5 is a denial. Read changed inventory on every conversation.
env(**dict(TRIAL, QUEST_TRIAL='66088'))
b = bridge(131, active=[(66088, 1)], completed=[66177], level=14)
b.inv_mirror = bf.flow.InventoryMirror(dict(slots=[dict(c=0, s=8, item=4196)]))
for item in (0, 4195, 4196):
    b.inv_mirror.apply([dict(c=1000, s=8, item=item)])
    talk(b, obj(2621121), 66088)
    if item != 4196:
        check('banquet denied %d' % item, plays(b)[-1:] == [5], b.logs[-3:])
        ret(b, 66088, 5, [0, 0])
        check('banquet denial closes', not b.evflow.open and not ops(b))
    else:
        check('banquet invitation', plays(b)[-1:] == [3], b.logs[-3:])
        ret(b, 66088, 3, [0, 0])
        check('banquet cutscene', plays(b)[-1:] == [4] and not ops(b))
        ret(b, 66088, 4, [0, 0])
        check('banquet only credits after cutscene', [m['op'] for m in ops(b)] == ['talk'], b.logs[-4:])
        answer(b, entry=entry(66088, 255))
        check('banquet closes once', not b.evflow.open and names(b).count('EventFinish') == 3)
env()

# SubWil066 uses the installed trial, not a substituted plan or a patched binding.
cookies = dict(TRIAL, QUEST_TRIAL='65856', QUEST_TRADE_MULTI='1', QB18_TRIAL='1')
for key in ('QUEST_TRIAL','QUEST_TRADE_MULTI','QUEST_ALLOW_HANDOVER','SCENES_NEW','QUEST_VARS','DUTY','QB_PROMPT','QUEST_BATTLE','QB18_TRIAL'):
    env(**dict(cookies, **{key:'0'}))
    check('QB18: closed without '+key, not qbp.quest_served(65856))
for change in (dict(QB_WIRE='seq=early'),dict(QB_WIRE='noenemies'),dict(QB_BIND='strict'),dict(QUEST_VARS_SEED='off')):
    env(**dict(cookies, **change))
    check('QB18: closed for '+str(change), not qbp.quest_served(65856))
env(**dict(cookies,QB18_TRIAL='0'))
b = bridge(141, active=[(65856,4)], completed=[65843], level=9)
talk(b, actors[1002955], 65856)
check('QB18 disabled trial never opens the prompt', not b.evflow.open and not plays(b) and not ops(b))
env(**cookies)
import quest_trial as cookie_trial
cookie_q = cookie_trial.load(65856)
cookie_map = evf.load_json(os.path.join(cookie_trial.TRIAL_DIR,'scenes','65856.json'))
check('QB18 paired route', cookie_trial.cookie_route(cookie_q,cookie_map))
for missing in (1,2,3,4,6,255):
    partial = dict(cookie_map, interactions=[i for i in cookie_map['interactions'] if i['sequence'] != missing])
    check('QB18 missing scene group %d rejected' % missing, not cookie_trial.cookie_route(cookie_q,partial))
b = bridge(141, completed=[65843], level=9)
check('QB18 available after ore while binding unchanged', available(65856) and stn.instance_quests()[65856]['waive'] is False, b.build_logs[-6:])
talk(b, actors[1001578], 65856)
check('QB18 offer', plays(b)==[0])
ret(b,65856,0,[1,0,0])
check('QB18 accept', [op['op'] for op in ops(b)]==['accept'])
answer(b,entry=entry(65856,1))
check('QB18 follow-up', plays(b)==[0,1])
ret(b,65856,1,[0,0])
talk(b,actors[1002947],65856)
check('QB18 briefing', plays(b)[-1:]==[2])
ret(b,65856,2,[0,0])
check('QB18 request cookies', ops(b)[-1]['op']=='talk')
answer(b,entry=entry(65856,2,counters=dict(UI8CL=4)))
b.link.msgs.clear()
delivered, marks = [], {}
for child, head, nibble in [(1002948, 3, 'UI8AL'), (1002949, 6, 'UI8BH'), (1002950, 9, 'UI8BL'), (1002951, 12, 'UI8CH')]:
    talk(b, actors[child], 65856)
    check('QB18: actual child trade scene %d' % head, plays(b)[-1:] == [head])
    if not delivered:
        ret(b, 65856, head, [0, 0])
        check('QB18: cancelled trade closes', not ops(b) and not b.evflow.open)
        talk(b, actors[child], 65856)
    ret(b, 65856, head, [1, 0, 0])
    hand = ops(b)[-1]
    check('QB18: one cookie for %d' % child, hand['op'] == 'hand-over' and hand['npc'] == child and
          hand['items'][0]['eventItemId'] == 2000239)
    delivered.append(child)
    marks[nibble] = 1
    left = 4 - len(delivered)
    state = entry(65856, 2, counters=dict(marks, UI8AH=len(delivered), UI8CL=left)) if left else entry(65856, 3)
    answer(b, entry=state, tradeDone=list(delivered) if left else [])
    check('QB18: thanks after trade %d' % head, plays(b)[-1:] == [head+1])
    ret(b, 65856, head+1, [0, 0])
    check('QB18: delivery state %d' % left, not b.evflow.open and b.evmirror.active[65856]['seq'] == (2 if left else 3))
talk(b, actors[1002947], 65856)
check('QB18: after all four only Wystan scene 16, no extra delivery', plays(b)[-1:] == [16] and len(ops(b)) == 4)
ret(b, 65856, 16, [0, 0])
check('QB18: confirm candidate talk', ops(b)[-1]['op'] == 'talk' and ops(b)[-1]['npc'] == 1002947)
answer(b, entry=entry(65856, 4))
b.c.sent.clear()
talk(b, actors[1002952], 65856)
check('QB18 guard cannot prompt', not plays(b) and not b.evflow.open and len(ops(b))==5)
b.evmirror.active[65856]['vars'][0]=1
talk(b, actors[1002955], 65856)
check('QB18 AL blocks repeat', not plays(b) and not b.evflow.open and len(ops(b))==5)
b.evmirror.active[65856]['vars'][0]=0
for accepted,choose in ((False,1),(True,0),(True,1)):
    b.c.sent.clear()
    talk(b, actors[1002955], 65856)
    check('QB18 Wystan scene 17', plays(b) == [17])
    client_ct(b, ct(qb=18))
    query = qops(b, 'battle-check')[-1]
    check('QB18 prompt target', (query['questId'], query['seq'], query['npc'], query['questBattleId'],query['instance']) == (65856, 4, 1002955, 18,3817007))
    check_answer(b, accepted)
    ret(b, 65856, 17, [choose])
    check('QB18 check %s choice %d' % (accepted,choose), len(qops(b, 'battle-enter')) == int(accepted and choose) and
          ((accepted and choose) or not b.evflow.open) and b.evmirror.active[65856]['seq'] == 4)
enter18, = qops(b,'battle-enter')
check('QB18 entry instance', enter18['instance']==3817007 and enter18['npc']==1002955)
b = bridge(141,active=[(65856,5)],completed=[65843],level=9)
talk(b,actors[1002947],65856)
check('QB18 no talk before victory', not plays(b) and not ops(b) and not b.evflow.open)
b.r_quest_update(dict(type='quest-update',entry=entry(65856,6)))
talk(b,actors[1002947],65856)
check('QB18 victory talk',plays(b)==[27])
ret(b,65856,27,[0,0])
check('QB18 returns to Wystan',ops(b)[-1]['op']=='talk' and ops(b)[-1]['npc']==1002947)
answer(b,entry=entry(65856,255))
b = bridge(130,active=[(65856,255)],completed=[65843],level=9)
talk(b,obj(3146810),65856)
check('QB18 report', plays(b)==[28])
ret(b,65856,28,[1,0,0])
check('QB18 report once', [m['op'] for m in ops(b)]==['complete'])
answer(b,cleared=True,completeFlag=True)
talk(b,obj(3146810),65856)
check('QB18 complete once',65856 in b.evmirror.completed and not b.evflow.open and len(ops(b))==1)
env(**dict(cookies,QB18_TRIAL='0'))
check('QB18 closes when opt-in is removed', not qbp.quest_served(65856))
env()

src = open(os.path.join(HERE, 'bridge_front.py'), encoding='utf-8').read()
check('bridge_front hooks are single guarded lines', src.count('qbp.on_client_trigger(self, p)') == 1 and src.count('qbp.on_rules(self, m)') == 1
      and src.count('qbp.before_zone(self') == 1 and src.count('qbp.tap(self, op, p)') == 1 and src.count('qbp.tick(self)') == 1)
env()
print('qb_prompt checks: %d/%d' % (sum(R), len(R)))
sys.exit(0 if all(R) else 1)
