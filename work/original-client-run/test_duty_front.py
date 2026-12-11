"""E16 engineering checks of the duty hooks in bridge_front (lane-duty merge, OF_DUTY=1). No sockets, no client: CODE ONLY, never run live.
Run: python -I -B test_duty_front.py"""
import argparse, inspect, os, struct, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import inventory_flow as flow  # noqa: E402
import bridge_front as bf  # noqa: E402
import duty_flow as df  # noqa: E402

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
    b.link = Link(); b.link.conn = b; b.a = argparse.Namespace(char_class=7, territory=141, weather=1)
    b.inv_pending = {}; b.inv_alloc = flow.CtxAllocator(); b.evflow = None
    b.in_world = True; b.zoning = False; b.actors = {}; b.party_ids = []; b.player = 0x10000005
    return b

ENTER = {'type': 'duty-result', 'ctx': 3, 'op': 'commence', 'accepted': True, 'reason': None, 'action': 'enter', 'cfc': 4, 'instance': 1,
         'territory': 1036, 'state': 'entered', 'x': 1.5, 'y': 2.0, 'z': -3.25, 'rot': 0.0, 'party': []}

os.environ.pop('OF_DUTY', None)
b = bridge(); zones = []; b.zone_change = zones.append
b.r_duty_result(dict(ENTER)); time.sleep(0.2)
check('OF_DUTY unset: duty-result is only logged as unhandled, no zone change', not zones and any('RULES unhandled' in l for l in b.logs))
b.r_duty_state({'type': 'duty-state', 'unlocked': [4]})
check('OF_DUTY unset: duty-state is only logged as unhandled', sum('RULES unhandled' in l for l in b.logs) == 2)

os.environ['OF_DUTY'] = '1'
try:
    b = bridge(); zones = []; ev = threading.Event()
    b.zone_change = lambda z: (zones.append(z), ev.set())
    b.r_duty_result(dict(ENTER)); ev.wait(2.0)
    check('OF_DUTY=1: an enter result zones the client once (on a timer thread, outside the lock)', len(zones) == 1 and zones[0]['territory'] == 1036)
    z = zones[0] if zones else {}
    iz = z.get('_initZone', b'')
    t, inst, cfc = struct.unpack_from('<HHH', iz, 2) if len(iz) == 112 else (0, 0, 0)
    flags = struct.unpack_from('<H', iz, 0x12)[0] if len(iz) == 112 else 0
    check('enter InitZone: 112 B, territory 1036 @2, instance 1 @4, CFC 4 @6, instanced flag 0x80 @0x12',
          (len(iz), t, inst, cfc, flags & df.INIT_ZONE_INSTANCED) == (112, 1036, 1, 4, df.INIT_ZONE_INSTANCED))
    check('enter position = the host entrance (INFERRED) and the duty id is kept', (z.get('x'), z.get('y'), z.get('z'), z.get('_duty')) == (1.5, 2.0, -3.25, 4))
    b2 = bridge(); zones2 = []; b2.zone_change = zones2.append
    for m in ({'type': 'duty-result', 'op': 'register', 'accepted': True, 'action': 'ready'},
              {'type': 'duty-result', 'op': 'commence', 'accepted': False, 'reason': 'not-registered', 'action': 'enter'},
              {'type': 'duty-result', 'op': 'leave', 'accepted': True, 'action': 'return', 'returnTerritory': 141}):
        b2.r_duty_result(m)
    time.sleep(0.2)
    check('ready / refused enter / return results do not zone from the front (return arrives as the host zone message)', not zones2)
    b3 = bridge(); b3.r_duty_state({'type': 'duty-state', 'unlocked': [4], 'cleared': [], 'active': None})
    check('OF_DUTY=1: duty-state is logged as DUTY state', any(l.startswith('DUTY state') for l in b3.logs))
finally:
    os.environ.pop('OF_DUTY', None)

src_zone = inspect.getsource(bf.BridgeConn.zone_change)
check('zone_change uses the instanced InitZone when the duty hands one over', "m.get('_initZone')" in src_zone)
src_ipc = inspect.getsource(bf.BridgeConn)
check("chat 'duty ...' test aid is forwarded only with OF_DUTY=1", "text.startswith('duty ') and os.environ.get('OF_DUTY') == '1'" in src_ipc)
p4 = df.party_plan(4, 'damage')[0]
check('python party plan for 4 matches the rules host: 1 tank, 1 healer, 2 damage (melee/ranged), one player slot',
      [s['role'] for s in p4].count('tank') == 1 and [s['role'] for s in p4].count('healer') == 1
      and sum(s['role'] in ('melee', 'ranged') for s in p4) == 2 and sum(s['player'] for s in p4) == 1)
p8 = df.party_plan(8, 'healer')[0]
check('python party plan for 8: 2 tank, 2 healer, 4 damage',
      ([s['role'] for s in p8].count('tank'), [s['role'] for s in p8].count('healer'), sum(s['role'] in ('melee', 'ranged') for s in p8)) == (2, 2, 4))
s4 = df.load_duty(4)
check('Sastasha data (CFC 4) loads from the live data tree', s4.get('territory', s4.get('territoryType')) == 1036 or '1036' in str(s4)[:4000])

ok = sum(c for _, c in res)
print('E16 DUTY FRONT CHECKS %d/%d' % (ok, len(res)))
sys.exit(0 if ok == len(res) else 1)
