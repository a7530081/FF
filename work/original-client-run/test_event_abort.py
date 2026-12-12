"""E28 event-abort-cleanup engineering checks of event_abort.py and its bridge_front / event_flow hooks (switch OF_EVENT_ABORT, default off;
spec work/e28/specs/event-abort-cleanup.md section 6, T0-T13 plus the qb_prompt ownership case). No sockets, no client, no rules host:
bridge_front.BridgeConn methods run on a fake connection (the test_qb_prompt.py harness, a plain Lock so a double acquire hangs here), the
client's packets are the live3 bytes (F55756 status 0x38, F59750 status 0x39, F54781 CT 9003) or synthetic, the rules answers synthetic.
Nothing here proves client behaviour: whether EventFinish / the recovery release the client is the live checklist (work/e28/live-checklist.md).
Run: work/original-client-study/venv/Scripts/python.exe -B test_event_abort.py"""
import argparse
import os
import struct
import sys
import threading
import types

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
LANE = ('OF_QUEST_EOBJ', 'OF_QUEST_EOBJ_CAST', 'OF_QUEST_EOBJ_SPAWN', 'OF_QUEST_EOBJ_SPAWN_HANDLER', 'OF_QUEST_EOBJ_CARRIER', 'OF_QUEST_BATTLE',
        'OF_QUEST_EVENT_ENEMIES', 'OF_QUEST_EMOTE', 'OF_QUEST_TRIAL', 'OF_SCENES_NEW', 'OF_QUEST_ALLOW_HANDOVER',
        'OF_QB_PROMPT', 'OF_QB_PROMPT_WIRE', 'OF_DUTY', 'OF_QB_WIRE', 'OF_QB_BIND', 'OF_DUTY_WIRE',
        'OF_OPENING', 'OF_QUEST_INTRO', 'OF_QUEST_SCENE_FLAGS', 'OF_QUEST_VARS', 'OF_QUEST_CUTSCENE_FLAGS',
        'OF_EVENT_ABORT', 'OF_EVENT_ABORT_REOPEN_TARGET', 'OF_EVENT_ABORT_REOPEN_SCENE')
for k in LANE + ('OF_SCENE_PROBE', 'OF_NPC_SPAWN', 'OF_NPC_EOBJ', 'OF_EVENTS', 'OF_TRAVEL', 'OF_QUEST_RANGE', 'OF_ROOM_WARP', 'OF_OPENING_EXIT',
                 'OF_NATIVE_DEATH', 'OF_EVENT_COND_RELEASE', 'OF_FLIGHT', 'OF_WEATHER'):
    os.environ.pop(k, None)
import bridge_front as bf         # noqa: E402
import event_flow as evf          # noqa: E402
import event_packets as ep        # noqa: E402
import event_abort as eab         # noqa: E402
import qb_prompt as qbp           # noqa: E402
import zone_c                     # noqa: E402,F401  (zone_change imports p_prepare_zoning / p_init_zone from it)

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


class FakeConn:
    actor = 0x10000005

    def __init__(self):
        self.sent = []
        self.zs = types.SimpleNamespace(chara={}, overrides={})
        self.stage = None

    def ipc(self, name, payload, opcode=None, src=None):
        self.sent.append((name, opcode, bytes(payload), src))


class FakeLink:
    def __init__(self):
        self.msgs = []
        self.conn = None

    def send(self, **m):
        self.msgs.append(m)


def entry(quest, seq, slot=0):
    return dict(slot=slot, quest=quest, seq=seq, flags=0, acceptJob=3, vars=[0] * 6, counters={})


def bridge(territory, active=(), completed=(), level=10):
    b = object.__new__(bf.BridgeConn)
    b.c = FakeConn(); b.lock = threading.Lock(); b.logs = []; b.L = b.logs.append
    b.link = FakeLink(); b.a = argparse.Namespace(territory=territory, e3_load=set(), e3_move=False, weather=1)
    b.free = list(range(1, 200)); b.next_id = 0x40000001; b.pos = (0.0, 0.0, 0.0); b.rot = 0.5
    b.in_world = True; b.zoning = False; b.evflow = None; b.evmirror = None; b.player = 0x10000005
    b.actors = {}; b.models = {}; b.pending = {}; b.party_ids = []; b.status_lists = {}; b.status_sent = {}
    b.rules_player = 'c1'; b.player_mp = 10000
    b.send = lambda name, payload, src=None: b.c.sent.append((name, None, bytes(payload), src))
    b._qstate = dict(type='quest-state', active=[entry(q, s, slot=i) for i, (q, s) in enumerate(active)], completed=list(completed), attuned=[],
                     level=level, jobId=3)
    b.r_quest_state(dict(b._qstate))
    b.build_logs = list(b.logs)
    b.c.sent.clear(); b.link.msgs.clear(); b.logs.clear()
    return b


def talk(b, target, handler):
    b._events_client(766, struct.pack('<QII', target, handler, 0))


def ret(b, handler, scene, params, status=0):
    op = 710 if len(params) <= 2 else 486
    b._events_client(op, ep.encode_client(op, (handler, scene, status, params)))


def obj(instance, typ=1):
    return (typ << 32) | instance


def zone(b, territory=134):
    b.zone_change(dict(territory=territory, x=1.0, y=2.0, z=3.0, rot=0.0))


def burst(b):
    """The client's 866 -> PlayerSpawn (BURST-B): in world again; then the quest-sync answer builds the new flow (E3 order)."""
    b.in_world = True; b.zoning = False
    b.r_quest_state(dict(b._qstate))


def finish_zoning(b):
    """The FinishZoning branch of on_client_ipc (zone_c base class not run): _send_ready, then the event-abort hook (static check below)."""
    b.ready_sent = False
    b._send_ready('client FinishZoning')
    if bf.eab is not None:
        bf.eab.after_finish_zoning(b)


def sent(b, frm=0):
    return [(n, p) for n, _, p, _ in b.c.sent[frm:]]


def names(b, frm=0):
    return [n for n, _, _, _ in b.c.sent[frm:]]


def aborts(b):
    return [m for m in b.link.msgs if m.get('type') == 'event-abort']


TABLET = 4081044                      # 66079 seq 1 object (npcs/134.json), base 2001582 (live3 E1: target 0x1003e4594)
H = 66079                             # handler 0x1021f
E4 = bytes.fromhex('1f020100030038020000000000000000')          # F55756: scene 3, status 0x38, count 2
E7_RET = bytes.fromhex('1f020100010039000000000000000000')      # F59750: scene 1, status 0x39, count 0
FIN = bytes.fromhex('1f020100' '01' '00' '0000' '00000000' '00000000')   # F59751: EventFinish type 1 result 0 arg 0
COND0 = bytes(16)                                                # F59753: Conditions byte0 0
START_E7 = bytes.fromhex('94453e00' '00000000' '1f020100' '01000000' '00000000' '00000000')   # F59744 (first 24 B)
LIVE_CT = bytes.fromhex('2b230000' '00000000' '0a000000' '23000000' '01000000' '00000000' '0000000000000000')   # F54781-F54782

eab.TIMERS = False
qbp.TIMERS = False
CLOCK = [1000.0]
eab.CLOCK = lambda: CLOCK[0]
qbp.CLOCK = lambda: CLOCK[0]
BASE = dict(SCENES_NEW='1', QUEST_EOBJ='1', QUEST_BATTLE='aid-win')


def stele(**kw):
    """The live3 E1 state: 66079 seq 1, the stele talk -> EventStart + EventPlay scene 3 (the QB prompt)."""
    env(**dict(BASE, **kw))
    b = bridge(134, active=[(H, 1)], completed=[65999])
    talk(b, obj(TABLET), H)
    return b


# ============================================================================================== 0. switch parsing
for v, want in ((None, False), ('', False), (' ', False), ('0', False), ('1', True), ('late', True)):
    env(EVENT_ABORT=v)
    check('on(): OF_EVENT_ABORT=%r -> %s; capability token served the same' % (v, want), eab.on() == want
          and (('event-abort-cleanup' in evf.served_capabilities()) == want) and 'event-abort-cleanup' in evf.SUPPORTED_CAPABILITIES)
env(EVENT_ABORT='late,pre,reopen,retry=10,death,prompt=15,cmd,bogus')
t = eab.tokens()
check('Play-Trial token set parses: late every, pre, reopen dropped, retry 10, death, prompt 15 (+ prompt-noct 60), cmd; unknown kept for the log',
      (t['late'], t['pre'], t['reopen'], t['retry'], t['death'], t['prompt'], t['prompt_noct'], t['cmd'], t['_unknown'])
      == ('every', True, 'dropped', 10.0, True, 15.0, 60.0, True, ['bogus']), t)
env(EVENT_ABORT='late=once,reopen=all,prompt=0,late-any')
t = eab.tokens()
check('variants: late=once, reopen=all, prompt=0 (watchdog off, no prompt-noct), late-any', (t['late'], t['reopen'], t['prompt'], t['prompt_noct'], t['late_any'])
      == ('once', 'all', None, None, True), t)
env()
check('no quest definition carries the event-abort-cleanup token (offers unchanged)',
      not any('event-abort-cleanup' in (q.get('capabilities') or []) for q in evf.load_json(os.path.join(bf.DATA, 'quests', 'playable.json'))['quests']))


# ============================================================================================== T0 off = identical
def replay_e4():
    b = stele()
    zone(b)
    burst(b)
    b._events_client(710, E4)
    finish_zoning(b)
    return [(n, o, p) for n, o, p, _ in b.c.sent], list(b.link.msgs), b.logs


for label, kw in (('unset', {}), ('OF_EVENT_ABORT=0', dict(EVENT_ABORT='0')), ('OF_EVENT_ABORT empty', dict(EVENT_ABORT=''))):
    a = (lambda: (env(**dict(BASE, **kw)), replay_e4())[1])()
    keep = (bf.eab, evf.eab)
    bf.eab = evf.eab = None
    try:
        n = (lambda: (env(**dict(BASE, **kw)), replay_e4())[1])()
    finally:
        bf.eab, evf.eab = keep
    nm = [x[0] for x in a[0]]
    check('T0 off (%s): bytes, rules messages and log lines identical to bridge_front.eab = event_flow.eab = None (%d packets); no EventFinish before '
          'PrepareZoning; the E4 return logged "no open session ignored"' % (label, len(a[0])),
          a == n and 'PrepareZoning' in nm and 'EventFinish' not in nm[:nm.index('PrepareZoning')] and 'EventFinish' not in nm
          and any('no open session ignored' in x for x in a[2]) and not any('EVENTS abort' in x for x in a[2]), [k for k in range(3) if a[k] != n[k]])

# switch on but nothing open: the zone change bytes are today's
env(**BASE)
b0 = bridge(134, active=[(H, 1)], completed=[65999]); zone(b0); off_bytes = sent(b0)
env(**dict(BASE, EVENT_ABORT='late,pre,reopen,retry=10,death,prompt=15,cmd'))
b1 = bridge(134, active=[(H, 1)], completed=[65999]); zone(b1)
check('switch on with no open event: the zone change sends the same bytes (%d packets) and no rules message' % len(off_bytes),
      sent(b1) == off_bytes and not aborts(b1) and 'PrepareZoning' in names(b1))

# ============================================================================================== T1 abort_all
env(**BASE)
b = bridge(134, active=[(H, 1)], completed=[65999])
f = b.evflow
par = evf.Session('SwitchTalk', 0x000B0001, obj(1), ev_type=1, arg=0)
q = evf.Session('Quest', H, obj(TABLET), ev_type=1, arg=0)
child = evf.Session('DefaultTalk', 0x00090002, obj(1), ev_type=7, arg=5, parent=par)
f.open = {par.handler: par, q.handler: q, child.handler: child}
st, done = f.abort_all(0)
fins = [p for n, _, p in st.packets if n == 'EventFinish']
check('T1 abort_all: child, then its parent, then the quest; each echoes its type/arg; result 0; one EventFinish each; open empty',
      fins == [ep.event_finish(0x00090002, 7, 0, 5)[1], ep.event_finish(0x000B0001, 1, 0, 0)[1], ep.event_finish(H, 1, 0, 0)[1]]
      and [s.handler for s in done] == [0x00090002, 0x000B0001, H] and not f.open, (fins, [hex(s.handler) for s in done]))
b = stele()
run = b.evflow.open[H].ctx['run']
st, done = b.evflow.abort_all(0)
check('T1 abort_all on a SceneRun session marks the run done (it never sends its own EventFinish later)', run.done and len(done) == 1)

# ============================================================================================== T2 pre
b = stele(EVENT_ABORT='pre')
check('T2 setup: the stele talk opened 0x1021f with target 0x1003e4594, type 1, arg 0 (live3 E1)',
      b.evflow.open[H].target == 0x1003e4594 and b.evflow.open[H].ev_type == 1 and b.evflow.open[H].arg == 0)
n0 = len(b.c.sent)
zone(b)
nm = names(b, n0)
fin_i = nm.index('EventFinish') if 'EventFinish' in nm else -1
check('T2 pre: EventFinish 1f020100 01 00 0000 ... (F59751 shape), Conditions 792 all zero, then DeleteActor..., PrepareZoning, InitZone',
      fin_i >= 0 and sent(b, n0)[fin_i][1] == FIN and nm[fin_i + 1] == 'Conditions' and sent(b, n0)[fin_i + 1][1] == COND0
      and nm.index('PrepareZoning') > fin_i + 1 and nm[-2:] == ['PrepareZoning', 'InitZone'] and nm.count('EventFinish') == 1, nm)
rec = eab.registry(b)
check('T2 record finished-pre {handler 0x1021f, quest 66079, scene 3, qbPrompt}; one rules event-abort reason zone',
      len(rec) == 1 and rec[0]['state'] == 'finished-pre' and rec[0]['questId'] == H and rec[0]['scene'] == 3 and rec[0]['qbPrompt']
      and [(m['reason'], m['handler'], m['questId'], m['scene']) for m in aborts(b)] == [('zone', H, H, 3)], (rec, aborts(b)))
burst(b)
n1 = len(b.c.sent)
b._events_client(710, E4)
check('T2 + late (not set here): the E4 return after pre is not answered (no late token) and reaches the flow as before',
      names(b, n1) == [] and any('no open session ignored' in x for x in b.logs))

# ============================================================================================== T3 late
b = stele(EVENT_ABORT='late')
zone(b)
check('T3 late, pre off: the zone change drops the session without EventFinish and records it dropped',
      'EventFinish' not in names(b) and [r['state'] for r in eab.registry(b)] == ['dropped'] and not aborts(b))
burst(b)
n1 = len(b.c.sent)
b._events_client(710, E4)
check('T3 late: the E4 return (status 0x38) -> EventFinish echo result 0 + Conditions 792 byte0 0 (F59751/F59753 shape); record closed; '
      'rules event-abort reason late status 0x38', sent(b, n1) == [('EventFinish', FIN), ('Conditions', COND0)]
      and eab.registry(b)[0]['state'] == 'closed' and [(m['reason'], m['status']) for m in aborts(b)] == [('late', 0x38)], (sent(b, n1), aborts(b)))
b._events_client(710, E4)
check('T3 late (every): a second stale return is answered again', names(b, n1).count('EventFinish') == 2)
b = stele(EVENT_ABORT='late=once,pre')
zone(b); burst(b)
n1 = len(b.c.sent)
b._events_client(710, E4)
check('T3 late=once after pre: no second EventFinish (record finished-pre, not dropped)', 'EventFinish' not in names(b, n1))
b = stele(EVENT_ABORT='late,pre')
zone(b); burst(b)
n1 = len(b.c.sent)
b._events_client(710, E4)
check('T3 late (every) after pre: the stale return is answered once more', names(b, n1) == ['EventFinish', 'Conditions'])

# ============================================================================================== T4 late while zoning
b = stele(EVENT_ABORT='late')
zone(b)
n1 = len(b.c.sent)
b._events_client(710, E4)                           # before the client's 866: still zoning
check('T4 late while zoning: EventFinish sent, the 792 deferred (never while zoning)', names(b, n1) == ['EventFinish'] and b.__dict__.get('eab_cond_pending'))
b.in_world = True; b.zoning = False
finish_zoning(b)
check('T4: the deferred 792 goes out at FinishZoning', names(b, n1) == ['EventFinish', 'Conditions'] and not b.__dict__.get('eab_cond_pending'))

# ============================================================================================== T5 reopen
b = stele(EVENT_ABORT='reopen')
zone(b); burst(b)
n1 = len(b.c.sent)
finish_zoning(b)
s5 = sent(b, n1)
check('T5 reopen: after FinishZoning EventStart 94453e00 00000000 1f020100 01000000 00000000 00000000 (F59744) + EventPlay scene 1 flags 0 no params',
      [n for n, _ in s5] == ['EventStart', 'EventPlay'] and s5[0][1] == START_E7 and s5[1][1] == ep.event_play(0x3e4594, H, 1, (), 0)[1]
      and s5[1][1][:0x10] == bytes.fromhex('94453e00' '00000000' '1f020100' '0100') + bytes(2), s5)
n2 = len(b.c.sent)
b._events_client(710, E7_RET)
check('T5: the client return 0x39 (F59750) -> EventFinish + 792 (F59751/F59753); record closed; no rules quest-op; reasons [reopen]',
      sent(b, n2) == [('EventFinish', FIN), ('Conditions', COND0)] and eab.registry(b)[0]['state'] == 'closed'
      and not [m for m in b.link.msgs if m.get('type') == 'quest-op'] and [m['reason'] for m in aborts(b)] == ['reopen'], (sent(b, n2), aborts(b)))
check('T5: the quest mirror is unchanged (66079 still at seq 1)', b.evmirror.active[H]['seq'] == 1)
b = stele(EVENT_ABORT='reopen', EVENT_ABORT_REOPEN_TARGET='orig', EVENT_ABORT_REOPEN_SCENE='3')
zone(b); burst(b)
n1 = len(b.c.sent)
finish_zoning(b)
check('T5 variants: OF_EVENT_ABORT_REOPEN_TARGET=orig keeps type byte 1; OF_EVENT_ABORT_REOPEN_SCENE=3 plays scene 3',
      sent(b, n1)[0][1] == ep.event_start(0x1003e4594, H, 1, 0, 0)[1] and struct.unpack_from('<H', sent(b, n1)[1][1], 0xc)[0] == 3)

# ============================================================================================== T6 reopen without a return
CLOCK[0] = 2000.0
b = stele(EVENT_ABORT='reopen')
zone(b); burst(b); finish_zoning(b)
n1 = len(b.c.sent)
CLOCK[0] += eab.REOPEN_WAIT_S - 0.1; eab.tick(b)
early = names(b, n1)
CLOCK[0] += 0.2; eab.tick(b)
check('T6 reopen, no return: nothing before 3 s, then EventFinish + 792 and the note "no return, finished anyway"',
      early == [] and names(b, n1) == ['EventFinish', 'Conditions'] and any('no return, finished anyway' in x for x in b.logs)
      and eab.registry(b)[0]['state'] == 'closed')

# ============================================================================================== T7 retry
CLOCK[0] = 3000.0
b = stele(EVENT_ABORT='retry=10')
zone(b)
n1 = len(b.c.sent)
CLOCK[0] += 9.9; eab.tick(b)
CLOCK[0] += 0.2; eab.tick(b)
CLOCK[0] += 30; eab.tick(b)
check('T7 retry=10: no FinishZoning -> exactly one extra EventFinish echo after 10 s, no EventStart while loading', names(b, n1) == ['EventFinish']
      and sent(b, n1)[0][1] == FIN, names(b, n1))
b = stele(EVENT_ABORT='retry=10')
zone(b); burst(b); finish_zoning(b)
n1 = len(b.c.sent)
CLOCK[0] += 30; eab.tick(b)
check('T7 retry: FinishZoning in time cancels the retry', names(b, n1) == [])

# ============================================================================================== T8 death
b = stele(EVENT_ABORT='death')                     # an open dialogue (the stele prompt) while the player falls
open_before = list(b.evflow.open)
n1 = len(b.c.sent)
b._apply_death(dict(id='c1'))
nm = names(b, n1)
fi = nm.index('EventFinish') if 'EventFinish' in nm else -1
check('T8 death: the fall (HP 0, AC 14 Kill, AC 2 SetMode 2 Dead, the queue reset) first, then EventFinish (result 0) + 792; record finished-death; rules reason death',
      open_before and nm[:3] == ['UpdateHpMpTp', 'ActorControl', 'ActorControl'] and fi >= 3 and nm[fi:] == ['EventFinish', 'Conditions'] and not b.evflow.open
      and sent(b, n1)[fi][1] == FIN and [r['state'] for r in eab.registry(b)] == ['finished-death']
      and [m['reason'] for m in aborts(b)] == ['death'], (open_before, nm, aborts(b)))
finish_zoning(b)
check('T8: the death record is closed at the next FinishZoning', eab.registry(b)[0]['state'] == 'closed')
b = stele(EVENT_ABORT='late'); n1 = len(b.c.sent)
b._apply_death(dict(id='c1'))
check('T8 without the death token: the open dialogue is left alone', 'EventFinish' not in names(b, n1) and b.evflow.open)

# ============================================================================================== T9 prompt watchdog
CLOCK[0] = 4000.0
b = stele(EVENT_ABORT='prompt=15')
check('T9 setup: scene 3 of 66079 is a quest-battle prompt (not a cutscene) and waits for its return', eab.is_prompt(b.evflow.open[H])
      and not eab._is_cutscene(b.evflow.open[H]))
eab.ct9003(b, LIVE_CT)
n1 = len(b.c.sent)
CLOCK[0] += 14.9; eab.tick(b)
early = names(b, n1)
CLOCK[0] += 0.2; eab.tick(b)
check('T9 prompt=15: CT 9003 (live bytes, no qb answer) -> after 15 s EventFinish (result 0) + 792 + rules event-abort reason prompt-timeout',
      early == [] and names(b, n1) == ['EventFinish', 'Conditions'] and [m['reason'] for m in aborts(b)] == ['prompt-timeout']
      and not b.evflow.open, (early, names(b, n1)))
check('T9: no quest-op and the quest mirror unchanged (the quest stays at its step)', not [m for m in b.link.msgs if m.get('type') == 'quest-op']
      and b.evmirror.active[H]['seq'] == 1)
talk(b, obj(TABLET), H)
check('T9: the stele can be clicked again afterwards (EventStart + EventPlay 3)', [n for n in names(b, n1)][-2:] == ['EventStart', 'EventPlay'])
b = stele(EVENT_ABORT='prompt=15')
b.evflow.open[H].ctx['qbPrompt'] = dict(phase='replied')
eab.ct9003(b, LIVE_CT); n1 = len(b.c.sent)
CLOCK[0] += 100; eab.tick(b)
check('T9: not fired when qb_prompt owns the prompt (phase replied)', names(b, n1) == [] and b.evflow.open.get(H) is not None
      and any('qb_prompt owns the prompt' in x for x in b.logs))
b = stele(EVENT_ABORT='prompt=15')
run = b.evflow.open[H].ctx['run']
run.by_scene[3] = dict(run.by_scene[3], isCutscene=True)
eab.ct9003(b, LIVE_CT); n1 = len(b.c.sent)
CLOCK[0] += 100; eab.tick(b)
check('T9: never armed for an isCutscene scene (E24)', names(b, n1) == [] and b.evflow.open.get(H) is not None)
b = stele(EVENT_ABORT='prompt=15')
n1 = len(b.c.sent)
CLOCK[0] += 59.9; eab.tick(b)
early = names(b, n1)
CLOCK[0] += 0.2; eab.tick(b)
check('T9 prompt-noct (60 s default with prompt=): a prompt scene without any CT 9003 closes after 60 s, not before', early == []
      and names(b, n1) == ['EventFinish', 'Conditions'])
b = stele(EVENT_ABORT='prompt=0')
eab.ct9003(b, LIVE_CT); n1 = len(b.c.sent)
CLOCK[0] += 1000; eab.tick(b)
check('T9 prompt=0: watchdog off', names(b, n1) == [])

# ============================================================================================== T10 unstick
b = stele(EVENT_ABORT='cmd')
ret(b, H, 3, [0])                                   # No: the session finishes normally (registry stays empty)
n1 = len(b.c.sent)
check('T10 setup: registry empty, last EventStart remembered', not eab.registry(b) and b.eab_last_start == (0x1003e4594, H, 1, 0))
eab.unstick(b, 'owner chat')
check('T10 cmd with an empty registry: the L5 recovery on the last EventStart (721 type byte 0 + 502 scene 1); rules reason command',
      sent(b, n1)[0] == ('EventStart', START_E7) and names(b, n1) == ['EventStart', 'EventPlay'] and [m['reason'] for m in aborts(b)] == ['command'])
b._events_client(710, E7_RET)
check('T10: the client return closes it (EventFinish + 792)', names(b, n1) == ['EventStart', 'EventPlay', 'EventFinish', 'Conditions'])
b = stele(EVENT_ABORT='cmd')
n1 = len(b.c.sent)
b.command('event unstick', 'control')
check('T10 control `event unstick` with an open prompt: EventFinish + 792 first, then the recovery for it', names(b, n1) == ['EventFinish', 'Conditions', 'EventStart', 'EventPlay']
      and not b.evflow.open)
b = stele(EVENT_ABORT='late')
n1 = len(b.c.sent)
b.command('event unstick', 'control')
check('T10 without the cmd token: refused, nothing sent', names(b, n1) == [] and any('unstick refused' in x for x in b.logs))

# ============================================================================================== T11 registry bound / expiry / close
env(**dict(BASE, EVENT_ABORT='late'))
b = bridge(134, active=[(H, 1)], completed=[65999])
CLOCK[0] = 5000.0
for i in range(9):
    eab._record(b, evf.Session('DefaultTalk', 0x00090000 + i, obj(1)), 'dropped-zone', 'dropped')
check('T11: 9 records -> the newest 8 kept', [r['handler'] & 0xFF for r in eab.registry(b)] == list(range(1, 9)))
CLOCK[0] += eab.MAX_AGE_S + 1
n1 = len(b.c.sent)
b._events_client(710, ep.encode_client(710, (0x00090005, 1, 0x38, [0, 0])))
check('T11: a record older than 300 s is ignored by late', names(b, n1) == [] and not eab.registry(b))
eab._record(b, evf.Session('DefaultTalk', 0x00090001, obj(1)), 'dropped-zone', 'dropped')
eab.on_close(b)
check('T11: cleared on close', not eab.registry(b))

# ============================================================================================== late-any
env(**dict(BASE, EVENT_ABORT='late-any'))
b = bridge(134, active=[(H, 1)], completed=[65999])
n1 = len(b.c.sent)
b._events_client(710, E4)
b._events_client(710, ep.encode_client(710, (H, 3, 0, [0, 0])))
check('late-any: a non-zero return with no session and no record gets the type-1 arg-0 echo; a status-0 one does not',
      sent(b, n1) == [('EventFinish', FIN), ('Conditions', COND0)])

# ============================================================================================== qb_prompt ownership under the Play-Trial switch set
TRIAL = dict(OPENING='1', SCENES_NEW='1', QUEST_CUTSCENE_FLAGS='0', QUEST_INTRO='1', QUEST_SCENE_FLAGS='1', QUEST_VARS='1', QUEST_ALLOW_HANDOVER='1',
             QB_PROMPT='1', QUEST_BATTLE='instance', DUTY='1', DUTY_WIRE='spawnid,acs-late', EVENT_ABORT='late,pre,reopen,retry=10,death,prompt=15,cmd')
cmd = open(os.path.join(HERE, '..', '..', 'Play-Trial.cmd'), encoding='utf-8').read()
check('Play-Trial.cmd sets exactly this switch set (OF_EVENT_ABORT with its one-line off value named); Play-Original.cmd does not set OF_EVENT_ABORT',
      all(('set OF_%s=%s' % (k, v)) in cmd for k, v in TRIAL.items() if k != 'DUTY_WIRE') and 'set OF_EVENT_ABORT=0' in cmd
      and 'OF_EVENT_ABORT' not in open(os.path.join(HERE, '..', '..', 'Play-Original.cmd'), encoding='utf-8').read())
GIRL = 3970361
CLOCK[0] = 7000.0
env(**TRIAL)
b = bridge(141, active=[(66086, 1)], completed=[66207], level=4)
talk(b, obj(GIRL), 66086)
check('trial: 66086 prompt scene 2 plays', names(b)[-2:] == ['EventStart', 'EventPlay'])
qbp.on_client_trigger(b, struct.pack('<H2x5IQ', qbp.CMD, 0, 10, 37, 1, 0, 0))
eab.ct9003(b, struct.pack('<H2x5IQ', qbp.CMD, 0, 10, 37, 1, 0, 0))
q = [m for m in b.link.msgs if m.get('op') == 'battle-check'][-1]
b.r_quest_result(dict(type='quest-result', ctx=q['ctx'], op='battle-check', questId=66086, accepted=True, reason=None, slot=0, entry=None, cleared=False,
                      completeFlag=False, reward=None, updated=[]))
CLOCK[0] += 20; eab.tick(b)
check('trial: the 15 s watchdog does not close a prompt qb_prompt answered (phase replied; the Yes/No window is the player\'s)',
      b.evflow.open.get(66086) is not None and 'EventFinish' not in names(b))
n1 = len(b.c.sent)
zone(b, 141)
nm = names(b, n1)
fins = [p for n, p in sent(b, n1) if n == 'EventFinish']
check('trial zone change with the answered prompt open: exactly one EventFinish for 0x10226 before PrepareZoning (qb_prompt unlock), '
      'none from event_abort; the prompt is recorded finished-pre (owner qb_prompt) with no rules event-abort', len(fins) == 1
      and struct.unpack_from('<I', fins[0], 0)[0] == 66086 and nm.index('EventFinish') < nm.index('PrepareZoning')
      and [(r['handler'], r['state'], r.get('owner')) for r in eab.registry(b)] == [(66086, 'finished-pre', 'qb_prompt')] and not aborts(b), (nm, eab.registry(b)))
burst(b)
n2 = len(b.c.sent)
E4_86 = ep.encode_client(710, (66086, 2, 0x38, [0, 0]))
b.on_client_ipc_tap = bf.qbp.tap(b, 710, E4_86)        # on_client_ipc order: qbp.tap, then _events_client
b._events_client(710, E4_86)
check('trial: the client\'s post-InitZone 0x38 return for the prompt (the live3 E4 shape) is answered by late: EventFinish echo + 792; '
      'qb_prompt\'s unlock marked done (a second EventFinish, INFERRED harmless, spec 8)', names(b, n2) == ['EventFinish', 'Conditions']
      and struct.unpack_from('<I', sent(b, n2)[0][1], 0)[0] == 66086 and not b.__dict__.get('qbp_unlock') and [m['reason'] for m in aborts(b)] == ['late'],
      (names(b, n2), aborts(b)))
n2 = len(b.c.sent)
finish_zoning(b)
check('trial: after FinishZoning event_abort sends no reopen recovery (reopen covers dropped records; qb_prompt owns its own unlock recipe)',
      'EventStart' not in names(b, n2) and not any('abort reopen' in x for x in b.logs))
env(**TRIAL)
b = bridge(134, active=[(H, 1)], completed=[65999])
dlg = evf.Session('DefaultTalk', 0x00090123, obj(3906890), ev_type=1, arg=0)   # a dialogue the client still shows (synthetic session)
b.evflow.open[dlg.handler] = dlg
n1 = len(b.c.sent)
zone(b)
check('trial: an ordinary dialogue open at a zone change is finished first (pre) and recorded finished-pre; reopen does nothing for it',
      names(b, n1)[:2] == ['EventFinish', 'Conditions'] and [r['state'] for r in eab.registry(b)] == ['finished-pre'])
burst(b); n2 = len(b.c.sent); finish_zoning(b)
check('trial: no visible recovery after the zone (reopen covers dropped records only)', 'EventStart' not in names(b, n2))

# ============================================================================================== static: hooks are single guarded lines
src = open(os.path.join(HERE, 'bridge_front.py'), encoding='utf-8').read()
check('bridge_front hooks: one guarded line each (zone_out, stale_return, after_finish_zoning, ct9003, on_death, after_apply, tick, on_close)',
      all(src.count(h) == 1 for h in ('eab.zone_out(self, m)', 'eab.stale_return(self, op, p)', 'eab.after_finish_zoning(self)', 'eab.ct9003(self, p)',
                                       'eab.on_death(self)', 'eab.after_apply(self, step)', 'eab.tick(self)', 'eab.on_close(self)')))
i_ready = src.index("self._send_ready('client FinishZoning')")
check('the FinishZoning hook directly follows _send_ready (the order finish_zoning() reproduces)', src.index('eab.after_finish_zoning(self)') - i_ready < 120)
check('zone_out runs before zoning = True and after qbp.before_zone', src.index('qbp.before_zone(self') < src.index('eab.zone_out(self, m)')
      < src.index('self.zoning = True; self.in_world = False', src.index('eab.zone_out(self, m)') - 400))
check('the chat `unstick` and control `event unstick` routes exist and are gated by cmd_on()', "text == 'unstick' and eab is not None and eab.cmd_on()" in src
      and "cmd.split()[:2] == ['event', 'unstick']" in src)
env()
print('event_abort checks: %d/%d' % (sum(R), len(R)))
sys.exit(0 if all(R) else 1)
