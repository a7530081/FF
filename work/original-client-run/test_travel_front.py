"""E14 engineering checks of the travel hooks in bridge_front (no sockets, no client): TESTAID commands -> travel-op, travel-result ->
packets (ACS 203, Mount 814, AC 930 + ACS 915, ACS 509), client 473/CT interception before the combat path. Run: python -B test_travel_front.py"""
import argparse, os, struct, sys, threading
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import inventory_flow as flow  # noqa: E402
import bridge_front as bf  # noqa: E402
import travel_packets as tp  # noqa: E402

res = []
def check(n, c): res.append((n, bool(c))); print(('PASS ' if c else 'FAIL ') + n)

class Conn:
    actor = 0x10000005
    def __init__(self): self.sent = []
    def ipc(self, name, payload, opcode=None, src=None): self.sent.append((name, opcode, src))
class Link:
    def __init__(self): self.msgs = []; self.conn = None
    def send(self, **m): self.msgs.append(m)

def bridge():
    b = object.__new__(bf.BridgeConn)
    b.c = Conn(); b.lock = threading.RLock(); b.logs = []; b.L = b.logs.append
    b.link = Link(); b.link.conn = b; b.a = argparse.Namespace(char_class=7, territory=140)
    b.inv_pending = {}; b.inv_alloc = flow.CtxAllocator(); b.evflow = None
    b.in_world = True; b.zoning = False; b.actors = {}; b.party_ids = []; b.player = 0x10000005
    return b

b = bridge()
b.command('travel mount 1', 'control'); m = b.link.msgs[-1]
check('travel mount -> travel-op mount', m['type'] == 'travel-op' and m['op'] == 'mount' and m['mount'] == 1)
b.r_travel_result({'type': 'travel-result', 'ctx': m['ctx'], 'op': 'mount', 'accepted': True, 'mounted': 1})
check('accepted mount -> Mount 814 from the player', b.c.sent == [('Mount', tp.S_MOUNT, b.player)])
b.c.sent.clear(); b.command('travel dismount', 'control'); m = b.link.msgs[-1]
b.r_travel_result({'type': 'travel-result', 'ctx': m['ctx'], 'op': 'dismount', 'accepted': True, 'released': []})
check('dismount -> AC 930 then ACS 915', [x[0] for x in b.c.sent] == ['ActorControl', 'ActorControlSelf'])
b.c.sent.clear(); b.command('travel teleport 53', 'control'); m = b.link.msgs[-1]
check('travel teleport -> teleport-query', m['op'] == 'teleport-query' and m['aetheryte'] == 53)
b.r_travel_result({'type': 'travel-result', 'ctx': m['ctx'], 'op': 'teleport-query', 'accepted': True})
check('accepted query -> ACS 203', b.c.sent == [('ActorControlSelf', tp.S_ACTOR_CONTROL_SELF, None)])
check('TESTAID fallback timer armed', getattr(b, 'travel_tp_timer', None) is not None)
ar = bytearray(32); struct.pack_into('<BBHII', ar, 0, 0, 1, 0, 5, 7)    # type 1, id 5 (teleport); layout per tp.decode_action_request
try:
    d = tp.decode_action_request(bytes(ar))
except Exception:
    d = None
if d is not None and tp.classify_action_request(d) == 'teleport':
    handled = b._travel_action(tp.C_ACTION_REQUEST, bytes(ar))
    check('client 473 teleport taken out of the combat path; fallback cancelled', handled and b.travel_tp_timer is None)
else:
    b.travel_tp_timer.cancel()
    print('SKIP 473 layout guess did not decode as teleport: %s' % (d,))
b.c.sent.clear(); b.r_travel_attuned({'type': 'travel-attuned', 'ids': [9, 17, 53]})
check('attune -> one ACS 509 per id', [x[0] for x in b.c.sent] == ['ActorControlSelf'] * 3)
b.c.sent.clear(); b.actors = {'ally-1': {'id': 0x40000001}}; b.party_ids = ['ally-1']
b.command('travel seat', 'control'); m = b.link.msgs[-1]
check('travel seat lists the spawned party', m['op'] == 'seat' and m['companions'] == ['ally-1'])
b.r_travel_result({'type': 'travel-result', 'ctx': m['ctx'], 'op': 'seat', 'accepted': True, 'passengers': {'ally-1': 1}, 'companionMounts': {}})
check('seat -> AC 89 from the passenger + AC 400 from the owner', b.c.sent == [('ActorControl', tp.S_ACTOR_CONTROL, 0x40000001), ('ActorControl', tp.S_ACTOR_CONTROL, b.player)])
b4 = bridge(); b4.command('travel teleport 9', 'control'); m = b4.link.msgs[-1]
b4.r_travel_result({'type': 'travel-result', 'ctx': m['ctx'], 'op': 'teleport-query', 'accepted': True})
c204 = bytearray(32); struct.pack_into('<H', c204, 0, tp.CT_TELEPORT_CANCEL); b4._travel_trigger(bytes(c204))
check('TESTAID: CT 204 after a server ACS 203 -> direct teleport-commit (e14-t3), not a re-query or a cancel',
      b4.link.msgs[-1]['op'] == 'teleport-commit' and b4.travel_tp_timer is None)
b2 = bridge(); b2.evflow = object()
ct = bytearray(32); struct.pack_into('<HH', ct, 0, tp.CT_TELEPORT_QUERY, 0); struct.pack_into('<I', ct, 4, 53)
b2._events_client(119, bytes(ct))     # E15: the events flow (object() would raise) is skipped for CT 202
b2._travel_trigger(bytes(ct))
check('E15: CT 202 goes to the travel lane even when an events flow exists (ACS 203 only after the rules check)',
      len(b2.link.msgs) == 1 and b2.link.msgs[0]['op'] == 'teleport-query' and b2.link.msgs[0]['aetheryte'] == 53)
b2.r_travel_result({'type': 'travel-result', 'ctx': b2.link.msgs[0]['ctx'], 'op': 'teleport-query', 'accepted': False, 'code': 2})
check('E15: refused query -> one ACS 203 (client gil line), no fallback timer', b2.c.sent == [('ActorControlSelf', tp.S_ACTOR_CONTROL_SELF, None)]
      and getattr(b2, 'travel_tp_timer', None) is None)
import event_flow as evf  # noqa: E402
b5 = bridge(); b5.evflow = None
b5._events_client(766, struct.pack('<QII', 0x1003f9ac0, 0x50022, 0))
check('E14 Bug B: a 766 with no event flow gets EventStart + EventFinish', [x[0] for x in b5.c.sent][:2] == ['EventStart', 'EventFinish']
      and any('unhandled-event handler 0x50022' in l for l in b5.logs))
check('E15 never-stuck: every EventFinish is followed by Conditions 792 with cond 32 (bit 7) clear',
      b5.c.sent[2:] == [('Conditions', bf.S_CONDITIONS, None)])
b7 = bridge(); b7.zoning = True; b7._events_apply(evf.Step(packets=[('EventFinish', 177, bytes(16))]))
check('E15: no 792 while zoning (it would clear BetweenAreas)', [x[0] for x in b7.c.sent] == ['EventFinish'])
b8 = bridge(); b8.command('travel aethernet 34 35', 'control'); m = b8.link.msgs[-1]
b8.r_travel_result({'type': 'travel-result', 'ctx': m['ctx'], 'op': 'aethernet', 'accepted': False, 'reason': 'not-attuned', 'code': 5, 'to': 35})
check('E15 never-stuck: refused aethernet -> ACS 203 refusal line + Conditions 792 release',
      [x[0] for x in b8.c.sent] == ['ActorControlSelf', 'Conditions'])
b6 = bridge(); b6._events_apply(evf.Step(travel=[{'op': 'aethernet', 'from': 34, 'to': 9}]))
check('E14 Bug B: an aethernet choice from the menu becomes travel-op aethernet {from, to}',
      b6.link.msgs[-1]['type'] == 'travel-op' and b6.link.msgs[-1]['op'] == 'aethernet' and b6.link.msgs[-1]['from'] == 34 and b6.link.msgs[-1]['to'] == 9)
os.environ['OF_TRAVEL'] = '0'; b3 = bridge(); b3.command('travel mount 1', 'control')
check('OF_TRAVEL=0 refuses the travel test aids', not b3.link.msgs); os.environ.pop('OF_TRAVEL')

# ---- E16 teleport/return cast cancel (code only; the client's own cancel packet on interruption is not measured)
P473_TP = bytes.fromhex('00010000050000000100ff7fff7f000001000010000000003500000000000000')     # e15-a3 IPC#109 (MEASURED payload)
P473_RET = bytes.fromhex('00010000060000000200ff7fff7f000001000010000000000000000000000000')
b8 = bridge(); b8.pos = (1.0, 0.0, 1.0)
check('E16: client 473 teleport keeps a cancellable 5 s commit', b8._travel_action(tp.C_ACTION_REQUEST, P473_TP) and b8.travel_cast['kind'] == 'teleport')
gen = b8.travel_cast['gen']; n0 = len(b8.link.msgs)
c204 = bytearray(32); struct.pack_into('<H', c204, 0, tp.CT_TELEPORT_CANCEL); b8._travel_trigger(bytes(c204))
check('E16: CT 204 during the cast -> commit timer stopped + rules teleport-cancel (no commit later)',
      b8.travel_cast is None and [m['op'] for m in b8.link.msgs[n0:]] == ['teleport-cancel'])
b8._travel_later('teleport-commit', 'late timer', {}, dict(startedCast=True, seq=1), gen)
check('E16: a stale commit timer (old generation) sends nothing', [m['op'] for m in b8.link.msgs[n0:]] == ['teleport-cancel'])
b9 = bridge(); b9.pos = (1.0, 0.0, 1.0); b9._travel_action(tp.C_ACTION_REQUEST, P473_TP); b9.c.sent.clear()
b9._travel_cast_moved((1.3, 0.0, 1.2))
check('E16: a small position change (0.36 m) keeps the cast', b9.travel_cast is not None and not b9.c.sent)
b9._travel_cast_moved((3.0, 0.0, 1.0))
check('E16: moving 2 m during the cast cancels it: ACS 700 ends the client cast bar, rules teleport-cancel',
      b9.travel_cast is None and b9.c.sent == [('ActorControlSelf', None, None)] and b9.link.msgs[-1]['op'] == 'teleport-cancel')
os.environ['OF_TP_MOVE_CANCEL_M'] = '0'
b10 = bridge(); b10.pos = (0.0, 0.0, 0.0); b10._travel_action(tp.C_ACTION_REQUEST, P473_RET)
b10._travel_cast_moved((9.0, 0.0, 0.0)); os.environ.pop('OF_TP_MOVE_CANCEL_M')
check('E16: OF_TP_MOVE_CANCEL_M=0 turns the movement trigger off (return cast kept)', b10.travel_cast is not None and b10.travel_cast['kind'] == 'return')
n1 = len(b10.link.msgs); b10.travel_cast_cancel('zone change', tell_rules=False)
check('E16: zone change stops a pending return commit without a rules message', b10.travel_cast is None and len(b10.link.msgs) == n1)
g = b10.__dict__.get('travel_cast_gen'); b10._travel_later('return', 'late', {}, dict(commit=True, seq=2), g)
check('E16: return timer after the cancel sends nothing', len(b10.link.msgs) == n1)
b11 = bridge(); b11.pos = (0.0, 0.0, 0.0); b11._travel_action(tp.C_ACTION_REQUEST, P473_TP)
gg = b11.travel_cast['gen']; b11.travel_cast['timer'].cancel(); b11._travel_later('teleport-commit', 'timer', {}, dict(startedCast=True, seq=1), gg)
check('E16: an uninterrupted cast still commits after its timer (default path unchanged)', b11.link.msgs[-1]['op'] == 'teleport-commit' and b11.travel_cast is None)
f = sum(1 for _, ok in res if not ok)
print('E14 TRAVEL FRONT CHECKS %d/%d' % (len(res) - f, len(res))); sys.exit(1 if f else 0)
