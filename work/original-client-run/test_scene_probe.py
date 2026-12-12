"""E26-testplay engineering checks for scene_probe.py (TEST AID, switch OF_SCENE_PROBE=1, default off) and its guarded lines in
bridge_front.py. No sockets, no client, no rules host: bridge_front.BridgeConn methods run on a fake connection and a fake rules link.
Run: python -B test_scene_probe.py (the suite runner does). Nothing here proves what the client does with a probed scene.

Covered: switch off = the verb does not exist (chat, control file, tap) and the packets / rules messages / log lines of a replayed client
flow are identical to a front without the module; switch on = play / journal / goto / finish / status, raw-param logging, hold release."""
import argparse
import os
import struct
import sys
import threading
import types

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
# the checks set the switches themselves; a value left in the calling shell must not reach them
for k in ('OF_SCENE_PROBE', 'OF_QUEST_TRIAL', 'OF_QUEST_INTRO', 'OF_OPENING', 'OF_SCENES_NEW', 'OF_NPC_SPAWN', 'OF_EVENTS', 'OF_TRAVEL'):
    os.environ.pop(k, None)

import bridge_front as bf         # noqa: E402
import event_flow as evf          # noqa: E402
import event_packets as ep        # noqa: E402
import scene_probe as spr         # noqa: E402

R = []


def check(name, ok, info=''):
    R.append(bool(ok))
    print(('PASS ' if ok else 'FAIL ') + name + ((' :: ' + str(info)) if info and not ok else ''))


def switch(value):
    if value is None:
        os.environ.pop('OF_SCENE_PROBE', None)
    else:
        os.environ['OF_SCENE_PROBE'] = value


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


def bridge(territory=181):
    b = object.__new__(bf.BridgeConn)
    b.c = FakeConn(); b.lock = threading.RLock(); b.logs = []; b.L = b.logs.append
    b.link = FakeLink(); b.a = argparse.Namespace(territory=territory, e3_load=set(), e3_move=False)
    b.free = list(range(1, 200)); b.next_id = 0x40000001; b.pos = (-47.0, 20.0, 0.0); b.rot = 0.0
    b.in_world = True; b.zoning = False; b.evflow = None; b.evmirror = None; b.player = 0x10000005
    b.send = lambda name, payload, src=None: b.c.sent.append((name, None, bytes(payload), src))
    b.r_quest_state(dict(type='quest-state', active=[], completed=[], attuned=[], level=1, jobId=3))
    b.c.sent.clear(); b.link.msgs.clear(); b.logs.clear()
    return b


def names(b):
    return [x[0] for x in b.c.sent]


def ret(handler, scene, params, status=0):
    op = 710 if len(params) <= 2 else 486
    return op, ep.encode_client(op, (handler, scene, status, params))


def talk_packet(target, handler):
    return 766, struct.pack('<QII', target, handler, 0)


def chat_packet(text):
    return bf.C_CHAT, bytes(0x18) + struct.pack('<H', 10) + text.encode('utf-8') + b'\0' * 8


def snapshot(b):
    return ([(n, o, p) for n, o, p, _ in b.c.sent], list(b.link.msgs), list(b.logs))


NPCS = {n['enpcBaseId']: n for n in evf.load_json(os.path.join(bf.DATA, 'npcs', '181.json'))['npcs']}
BADERON = (1 << 32) | NPCS[1002697]['instanceId']
RYSS = (1 << 32) | NPCS[1001028]['instanceId']
check('181 placement: 巴德龍 1002697 instance 4102072, 利斯弗洛 1001028 instance 4102039 (names verbatim from npcs/181.json)',
      (NPCS[1002697]['instanceId'], NPCS[1002697]['name'], NPCS[1001028]['instanceId'], NPCS[1001028]['name']) == (4102072, '巴德龍', 4102039, '利斯弗洛'))

# ---------------------------------------------------------------------------------------------- switch off: the verb does not exist
switch(None)
check('on() reads the environment each call: unset / 0 / true / on are off, only 1 is on',
      [spr.on() for _ in [switch(None)]] + [spr.on() for _ in [switch('0')]] + [spr.on() for _ in [switch('true')]] + [spr.on() for _ in [switch('on')]]
      + [spr.on() for _ in [switch('1')]] == [False, False, False, False, True])
switch(None)

b = bridge()
check('off: scene_probe.command returns False, sends nothing, logs nothing',
      spr.command(b, 'scenetest play 65643 11 target=1002697', 'x') is False and snapshot(b) == ([], [], []), snapshot(b))
check('off: scene_probe.tap returns None and logs nothing (Talk and return packets)',
      spr.tap(b, *talk_packet(BADERON, 65643)) is None and spr.tap(b, *ret(65643, 11, [0, 0])) is None and snapshot(b) == ([], [], []), snapshot(b))


def replay(b):
    """A client flow through the real hooks: control-file line, chat line, Talk on a quest NPC, a return, a stray return."""
    bf.BridgeConn.command(b, 'scenetest play 65643 11,12 flags=0xc02,0 target=1002697', 'control')
    bf.BridgeConn.command(b, 'scenetest status', 'control')
    b.on_client_ipc(*chat_packet('scenetest play 65643 11 target=1002697'))
    b.on_client_ipc(*chat_packet('/scenetest goto 1 2 3'))
    b._events_client(*talk_packet(RYSS, 65643))
    b._events_client(*ret(65643, 0, [1, 0, 0]))
    b._events_client(*talk_packet(BADERON, 590601))
    b._events_client(*ret(590601, 0, []))
    b._events_client(*ret(65643, 11, [0, 0]))
    return snapshot(b)


def off_run(without_modules):
    keep = (bf.spr, bf.qtr)
    if without_modules:
        bf.spr = bf.qtr = None
    try:
        return replay(bridge())
    finally:
        bf.spr, bf.qtr = keep


chat_ok = True
try:
    with_mod = off_run(False)
except Exception as e:      # a fake-connection gap in on_client_ipc would show here, not a product fault
    chat_ok = False
    with_mod = repr(e)
check('off: the replay runs on the fake connection (chat goes through the real on_client_ipc)', chat_ok, with_mod)
if chat_ok:
    without = off_run(True)
    check('off: packets, rules messages and log lines are identical with the modules present and with bridge_front.spr = qtr = None (%d packets, '
          '%d rules messages, %d log lines)' % (len(with_mod[0]), len(with_mod[1]), len(with_mod[2])), with_mod == without,
          [x for x in zip(with_mod[2], without[2]) if x[0] != x[1]][:3])
    check('off: the control-file line goes to the rules host as an unknown command, exactly as before (`CMD scenetest ... -> rules`)',
          with_mod[1][:2] == [dict(type='command', name='scenetest play 65643 11,12 flags=0xc02,0 target=1002697'), dict(type='command', name='scenetest status')]
          and with_mod[2][0].startswith('CMD scenetest play') and with_mod[2][0].endswith('-> rules'), (with_mod[1][:2], with_mod[2][:1]))
    check('off: the chat line is dropped (only its CHAT log line; no packet, no rules message, no event opened by it)',
          sum(1 for x in with_mod[2] if x.startswith('CHAT ')) == 2 and not any('SCENEPROBE' in x for x in with_mod[2])
          and not any(n == 'ActorSetPos' for n, _, _ in with_mod[0]), with_mod[2][:6])
    check('off: no EventPlay of scene 11 was ever sent (the probe plan never started)',
          not any(n == 'EventPlay' and struct.unpack_from('<H', p, 0xc)[0] == 11 for n, _, p in with_mod[0]))

# ---------------------------------------------------------------------------------------------- switch on: play
switch('1')
b = bridge()
check('on: control-file line is handled by the probe (returns True, nothing forwarded to the rules host)',
      bf.BridgeConn.command(b, 'scenetest play 65643 11,12 flags=0xc02,0 target=1002697', 'control') is True and b.link.msgs == [], b.link.msgs)
st = [x for x in b.c.sent if x[0] == 'EventStart']
pl = [x for x in b.c.sent if x[0] == 'EventPlay']
tgt, handler, typ = struct.unpack_from('<QIB', st[0][2], 0) if st else (0, 0, 0)
check('play: one EventStart on 巴德龍 (1 << 32 | 4102072), handler 65643, type 1 (Talk)', len(st) == 1 and (tgt, handler, typ) == ((1 << 32) | 4102072, 65643, 1), (tgt, handler, typ))
check('play: one EventPlay scene 11 with flags 0xC02 on the same target / handler',
      len(pl) == 1 and struct.unpack_from('<QIH', pl[0][2], 0) == (tgt, 65643, 11) and struct.unpack_from('<Q', pl[0][2], 0x10)[0] == 0xC02,
      pl and pl[0][2][:0x20].hex())
check('play: the log line carries handler, scenes, flags, target and the TEST AID label',
      any(x.startswith('SCENEPROBE play handler 0x1006b (65643) scenes [11, 12] flags [\'0xc02\', \'0x0\'] target %#x (ENpcBase 1002697 巴德龍 layout instance 4102072)' % BADERON) and 'TEST AID' in x for x in b.logs), b.logs)
n0 = len(b.c.sent)
bf.BridgeConn.command(b, 'scenetest play 65643 5 target=1002732', 'control')
check('play: a second play while an event is open is refused (no packet, a refusal line)',
      len(b.c.sent) == n0 and any('play refused: an event is open' in x for x in b.logs), b.logs[-2:])
b._events_client(*ret(65643, 11, [0, 0]))
pl = [x for x in b.c.sent if x[0] == 'EventPlay']
check('play: the client return of scene 11 plays scene 12 with flags 0', len(pl) == 2 and struct.unpack_from('<H', pl[1][2], 0xc)[0] == 12
      and struct.unpack_from('<Q', pl[1][2], 0x10)[0] == 0 and 'EventFinish' not in names(b), names(b))
check('tap: the return line carries the RAW params including the 2-dword quest tail, status and the probe marker',
      any(x.startswith('SCENEPROBE return op=710 handler=0x1006b scene=11 status=0x0 params=[0, 0]') and 'session=probe' in x and 'dt=' in x for x in b.logs), b.logs)
b._events_client(*ret(65643, 12, [1, 0, 7, 9]))
check('play: the second return closes the event with exactly one EventFinish (handler / type echo) and the 792 release follows',
      names(b).count('EventFinish') == 1 and names(b).count('EventStart') == 1 and struct.unpack_from('<IB', [x for x in b.c.sent if x[0] == 'EventFinish'][0][2], 0) == (65643, 1)
      and names(b)[-1] == 'Conditions' and b.evflow.open == {}, names(b))
check('tap: a 4-param return (op 486) is logged raw: params=[1, 0, 7, 9]', any('SCENEPROBE return op=486' in x and 'params=[1, 0, 7, 9]' in x for x in b.logs), b.logs)
check('play: a probed reward scene sends NO rules message (the quest is untouched on the rules host)', b.link.msgs == [], b.link.msgs)
check('play: the quest mirror is untouched (nothing active, nothing completed)', b.evmirror.active == {} and b.evmirror.completed == set())

b = bridge()
bf.BridgeConn.command(b, 'scenetest play 65643 1 flags=0x2', 'control')
st = [x for x in b.c.sent if x[0] == 'EventStart']
check('play: the default target is the player actor', st and struct.unpack_from('<Q', st[0][2], 0)[0] == b.player, st)
b._events_client(*ret(65643, 1, [], status=0x40))
check('play: a non-zero return status (client aborted) closes the probe with one EventFinish and is logged with its status',
      names(b).count('EventFinish') == 1 and any('SCENEPROBE return' in x and 'status=0x40' in x for x in b.logs) and b.evflow.open == {}, b.logs)

b = bridge()
bf.BridgeConn.command(b, 'scenetest play 65643 5 target=999', 'control')
check('play: an ENpcBase that is not placed in the territory is refused (no guess, no packet)',
      b.c.sent == [] and any('ENpcBase 999 is not placed' in x for x in b.logs), b.logs)
bf.BridgeConn.command(b, 'scenetest play 65643 5,6 flags=1,2,3', 'control')
bf.BridgeConn.command(b, 'scenetest play 65643', 'control')
bf.BridgeConn.command(b, 'scenetest play xyz 5', 'control')
bf.BridgeConn.command(b, 'scenetest nonsense', 'control')
check('play: bad flag count / missing scene / bad number / unknown sub-command are refused with a line and send nothing',
      b.c.sent == [] and b.link.msgs == [] and len([x for x in b.logs if x.startswith('SCENEPROBE')]) == 5, b.logs)
bf.BridgeConn.command(b, 'scenetest play 0x130001 0 flags=0 type=15 target=0x10000005', 'control')
st = [x for x in b.c.sent if x[0] == 'EventStart']
check('play: type= and an explicit game object id are sent as given (handler 0x130001, type 15)',
      st and struct.unpack_from('<QIB', st[0][2], 0) == (0x10000005, 0x130001, 15), st)
bf.BridgeConn.command(b, 'scenetest finish', 'control')
check('finish: closes the open probe with one EventFinish that echoes type 15', names(b).count('EventFinish') == 1
      and struct.unpack_from('<IB', [x for x in b.c.sent if x[0] == 'EventFinish'][0][2], 0) == (0x130001, 15) and b.evflow.open == {}, names(b))
b._events_client(*ret(0x130001, 0, []))
check('finish: a late client return after the finish is ignored by the flow (no second EventFinish)', names(b).count('EventFinish') == 1, names(b))

# hold
b = bridge()
bf.BridgeConn.command(b, 'scenetest play 65643 11 flags=0xc02 target=1002697 hold', 'control')
check('hold: the rules world is paused when the probe starts (`scene on`)', b.link.msgs == [dict(type='command', name='scene on')], b.link.msgs)
b._events_client(*ret(65643, 11, [0, 0]))
check('hold: still held right after the closing return (released by the next client packet)', b.link.msgs == [dict(type='command', name='scene on')] and b.evflow.open == {})
b._events_client(999, bytes(16))
check('hold: released by the first client packet after the probe closed (`scene off`), exactly once',
      b.link.msgs == [dict(type='command', name='scene on'), dict(type='command', name='scene off')], b.link.msgs)
b._events_client(999, bytes(16))
check('hold: no second release', len(b.link.msgs) == 2)
b = bridge()
bf.BridgeConn.command(b, 'scenetest play 65643 11 target=1002697 hold', 'control')
bf.BridgeConn.command(b, 'scenetest finish', 'control')
check('hold: `scenetest finish` releases it at once', [m['name'] for m in b.link.msgs] == ['scene on', 'scene off'], b.link.msgs)

# a real Talk is not a probe: finish (without all) leaves it open
b = bridge()
b._events_client(*talk_packet(BADERON, 590601))
open_before = dict(b.evflow.open)
bf.BridgeConn.command(b, 'scenetest finish', 'control')
check('finish: without `all` a non-probe event stays open; `finish all` closes it', bool(open_before) and dict(b.evflow.open) == open_before)
bf.BridgeConn.command(b, 'scenetest finish all', 'control')
check('finish all: every open event closed, one EventFinish per EventStart', b.evflow.open == {} and names(b).count('EventFinish') == names(b).count('EventStart') >= 1, names(b))

# ---------------------------------------------------------------------------------------------- journal / goto / status
b = bridge()
bf.BridgeConn.command(b, 'scenetest journal 65643 255', 'control')
uq = [x for x in b.c.sent if x[0] == 'UpdateQuest']
check('journal: one 24-byte UpdateQuest 718, slot 29, quest 65643 (u16 0x6b), seq 255; nothing to the rules host',
      len(uq) == 1 and uq[0][1] == ep.update_quest(0, bytes(16))[0] and len(uq[0][2]) == 24 and uq[0][2][0] == 29
      and struct.unpack_from('<HB', uq[0][2], 4) == (65643 - 0x10000, 255) and b.link.msgs == [], uq)
check('journal: the line says packet only / rules unaware', any('PACKET ONLY' in x and 'rules host is unaware' in x for x in b.logs), b.logs)
bf.BridgeConn.command(b, 'scenetest journal 66130 1', 'control')
check('journal: another quest on the occupied probe slot is refused (the client ignores a different id on an occupied slot)',
      len([x for x in b.c.sent if x[0] == 'UpdateQuest']) == 1 and any('already shows probe quest 65643' in x for x in b.logs), b.logs)
bf.BridgeConn.command(b, 'scenetest journal 65643 1 28', 'control')
uq = [x for x in b.c.sent if x[0] == 'UpdateQuest']
check('journal: explicit slot 28, seq 1', len(uq) == 2 and uq[1][2][0] == 28 and struct.unpack_from('<HB', uq[1][2], 4) == (65643 - 0x10000, 1))
bf.BridgeConn.command(b, 'scenetest journal clear', 'control')
uq = [x for x in b.c.sent if x[0] == 'UpdateQuest']
check('journal clear: zero entry on slot 29', len(uq) == 3 and uq[2][2][0] == 29 and uq[2][2][4:20] == bytes(16))
b.evmirror.apply_entry(dict(slot=0, quest=65643, seq=1, vars=[0] * 6))
n0 = len(b.c.sent)
bf.BridgeConn.command(b, 'scenetest journal 65643 255', 'control')
bf.BridgeConn.command(b, 'scenetest journal 66130 1 0', 'control')
bf.BridgeConn.command(b, 'scenetest journal clear 0', 'control')
check('journal: refused when the quest is really active, and never writes or clears a slot the rules host uses',
      len(b.c.sent) == n0 and len([x for x in b.logs if 'refused' in x]) >= 3, b.logs[-3:])

b = bridge()
bf.BridgeConn.command(b, 'scenetest goto 10.2 40.0 14.5', 'control')
sp = [x for x in b.c.sent if x[0] == 'ActorSetPos']
check('goto: one ActorSetPos, the front position is updated, nothing to the rules host',
      len(sp) == 1 and b.pos == (10.2, 40.0, 14.5) and b.link.msgs == [] and any(x.startswith('WARP player') and 'SCENEPROBE goto' in x for x in b.logs), (b.pos, b.logs))
bf.BridgeConn.command(b, 'scenetest goto 1 2', 'control')
check('goto: too few numbers = usage line, no packet', len([x for x in b.c.sent if x[0] == 'ActorSetPos']) == 1)
bf.BridgeConn.command(b, 'scenetest', 'control')
check('status: bare `scenetest` prints the status line', any(x.startswith('SCENEPROBE status: flow yes; open none') for x in b.logs), b.logs[-1:])

# ---------------------------------------------------------------------------------------------- tap: every client event start is logged
b = bridge()
BOX = (1 << 32) | 4105305
b._events_client(*talk_packet(BOX, 65643))
check('tap: a Talk on the unnamed box EObj 2001680 (layout instance 4105305) is logged with its base id and layer (the observation that '
      'could contradict the scene-11 inference)',
      any(x.startswith('SCENEPROBE start kind=Talk op=766 handler=0x1006b target=%#x = eobj 2001680 layer EVT_OP_ONLY_BOX' % BOX) for x in b.logs), b.logs)
check('tap: the packet still reaches the flow unchanged (start + finish for a quest without a plan)',
      names(b).count('EventStart') == 1 and names(b).count('EventFinish') == 1 and any('has no plan' in x for x in b.logs), b.logs)
b._events_client(434, struct.pack('<II3f', 7, 0x130001, 1.0, 2.0, 3.0))
check('tap: a range start (op 434) is logged with arg and position', any('SCENEPROBE start kind=WithinRange? op=434 handler=0x130001' in x and 'arg=7' in x for x in b.logs), b.logs)
b._events_client(*talk_packet(BADERON, 590601))
check('tap: a Talk on a named NPC shows its base id and name', any('SCENEPROBE start kind=Talk' in x and "npc 1002697 '巴德龍'" in x for x in b.logs), b.logs)
n = len(b.logs)
b._events_client(766, b'\x01')
b._events_client(710, b'')
check('tap: a truncated packet never raises (logged as a tap error at most)', True)
check('tap: the one-time notice names the switch', sum(1 for x in b.logs if x.startswith('SCENEPROBE on (OF_SCENE_PROBE=1)')) == 1)
b.evflow = None
check('tap/command with no event flow: tap is silent for non-event packets, play is refused',
      spr.tap(b, 999, bytes(8)) is None and spr.command(b, 'scenetest play 65643 1', 'x') is True and any('no event flow' in x for x in b.logs))

# chat entry (on)
if chat_ok:
    b = bridge()
    b.on_client_ipc(*chat_packet('scenetest play 65643 11 flags=0xC02 target=1002697'))
    pl = [x for x in b.c.sent if x[0] == 'EventPlay']
    check('on: /say reaches the probe (EventStart + EventPlay scene 11 flags 0xC02; the chat text is lower-cased by the front)',
          len(pl) == 1 and struct.unpack_from('<H', pl[0][2], 0xc)[0] == 11 and struct.unpack_from('<Q', pl[0][2], 0x10)[0] == 0xC02
          and any('owner /say TEST AID' in x for x in b.logs) and b.link.msgs == [], (names(b), b.logs))
    b = bridge()
    b.on_client_ipc(*chat_packet('/scenetest goto 10.2 40 14.5'))
    check('on: a leading / or ! is accepted in chat', len([x for x in b.c.sent if x[0] == 'ActorSetPos']) == 1, b.logs)

# ---------------------------------------------------------------------------------------------- switch off again mid-session
switch(None)
b = bridge()
r = bf.BridgeConn.command(b, 'scenetest status', 'control')
check('off again (same process): the verb is gone (forwarded to the rules host as an unknown command)',
      b.link.msgs == [dict(type='command', name='scenetest status')] and not any('SCENEPROBE' in x for x in b.logs), (r, b.link.msgs))

src = open(os.path.join(HERE, 'bridge_front.py'), encoding='utf-8').read()
lines = src.splitlines()
uses = [i for i, ln in enumerate(lines) if 'spr.command(' in ln or 'spr.tap(' in ln]
check('bridge_front.py: the three uses of the probe module (chat, control file, tap) each sit on or right under a line that tests '
      '`spr is not None and spr.on()`; nothing else calls into it',
      len(uses) == 3 and all('spr is not None and spr.on()' in lines[i] or 'spr is not None and spr.on()' in lines[i - 1] for i in uses)
      and src.count('spr.') == 3 + 3 + 1, (uses, src.count('spr.')))
check('no other module of the front names the verb',
      [f for f in os.listdir(HERE) if f.endswith('.py') and not f.startswith('test_') and f not in ('scene_probe.py', 'bridge_front.py')
       and 'scenetest' in open(os.path.join(HERE, f), encoding='utf-8', errors='replace').read()] == [])

print('%d/%d' % (sum(R), len(R)))
sys.exit(0 if all(R) else 1)
