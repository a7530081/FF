"""E20 engineering checks of bridge_front / zone_c changes (no sockets, no client). Run: python -B test_e20_front.py
Covers: Status-sheet removal gate (owner item 2), CT 200 arg 8 death return, combat 792 edges, ACS 507 home point, death-return
spawn HP + held 衰弱, item recast ACS 16 + food extension (2x cap), PlayerSetup +0x87 first class, sprint survives a zone (wall-clock store)."""
import os, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import argparse, threading  # noqa: E402
import inventory_flow as flow  # noqa: E402
import e3_exp as e3  # noqa: E402
import bridge_front as bf  # noqa: E402
bf.BridgeConn.COMBAT_END_GRACE_S = 0.0   # E24: the end grace (debounce) is tested in test_e24_timing.py; this file keeps the E20 edge contract
import zone_c  # noqa: E402

# ---- fake bridge copied from test_e19_front.py (that module runs its checks and exits on import)
class Conn:
    actor = 0x10000005
    def __init__(self): self.sent = []; self.payloads = []
    def ipc(self, name, payload, opcode=None, src=None): self.sent.append((name, opcode, src)); self.payloads.append(payload)
class Link:
    def __init__(self): self.msgs = []; self.conn = None
    def send(self, **m): self.msgs.append(m)

def bridge():
    b = object.__new__(bf.BridgeConn)
    b.c = Conn(); b.lock = threading.RLock(); b.logs = []; b.L = b.logs.append
    b.link = Link(); b.link.conn = b; b.a = argparse.Namespace(char_class=1, territory=140)
    b.inv_pending = {}; b.inv_alloc = flow.CtxAllocator(); b.evflow = None
    b.in_world = True; b.zoning = False; b.actors = {'m1': {'id': 0x40000010}}; b.party_ids = []; b.player = 0x10000005
    b.rules_player = 'p1'; b.status_lists = {}; b.status_sent = {}; b.pending = []; b.global_seq = 0; b.rot = 0.0
    b.player_mp = 5000; b.player_mp_max = 10000
    b.inv_mirror = flow.InventoryMirror({'slots': [{'c': 0, 's': 3, 'item': 4551, 'qty': 5}]})
    b.sent_named = []
    b.send = lambda name, payload, src=None: b.sent_named.append((name, payload, src))
    b._player_status = lambda force_extra=None, force=False: b.sent_named.append(('status', None, None))
    return b

def ct(cmd, p1=0, p2=0, p3=0, p4=0, tgt=0):
    p = bytearray(0x20); struct.pack_into('<HxxIIIIIQ', p, 0, cmd, p1, p2, p3, p4, 0xdeadbeef, tgt); return bytes(p)


class _T: pass
t19 = _T(); t19.bridge = bridge; t19.ct = ct; t19.res = []

res = []
def check(n, c): res.append((n, bool(c))); print(('PASS ' if c else 'FAIL ') + 'e20 ' + n)

# ---- owner item 2: Status sheet gate
for sid, want in ((50, True), (48, True), (49, True), (79, True), (43, False), (44, False), (161, False), (999999, False)):
    ok, why = bf.status_removable(sid)
    check('status_removable(%d) == %s (%s)' % (sid, want, why), ok == want)
b = t19.bridge(); b.status_lists['p1'] = [{'statusId': 43, 'seconds': 50}]; n = len(b.link.msgs)
b._e19_trigger(t19.ct(104, 43))
check('CT 104 on 衰弱 43 is refused: nothing to the rules, the status list is resent', len(b.link.msgs) == n and b.sent_named[-1][0] == 'status')

# ---- owner item 8: CT 200 arg 8 = Revive dialog "return to the home point"
b = t19.bridge(); b.player_native_dead = True
b._e19_trigger(t19.ct(0xC8, 8))
check('CT 200 arg 8 while dead -> rules death-return', b.link.msgs[-1].get('type') == 'death-return')
b = t19.bridge(); b.player_native_dead = False; b._e19_trigger(t19.ct(0xC8, 8))
check('CT 200 arg 8 while alive is ignored', not b.link.msgs)
b = t19.bridge(); b.player_native_dead = True; b.player_hp = 0; b.player_hp_max = 2970
b.c.zs = type('ZS', (), {'chara': {'hp': 2970}})()
b.r_death_return_result({'type': 'death-return-result', 'accepted': True, 'moved': True, 'reason': 'home-point'})
check('death-return moved: next spawn stands with full HP (e20b-edh frame 68 showed 0)', not b.player_native_dead and b.player_hp == 2970)
check('death-return moved: the front holds 衰弱 43 for ~100 s (town has no rules status)', 95 < b.front_status[43]['until'] - time.time() <= 100)

# ---- owner item 7: Conditions 792 on both combat edges
b = t19.bridge(); b.hate = {0x40000010}; b.cond_sent = []
b._conditions_release = lambda why, byte0=None, hold_update=False: b.cond_sent.append((why, byte0, hold_update))
b.r_combat({'on': True}); b.r_combat({'on': False})
check('combat start -> 792 byte0 InCombat 0x02', b.cond_sent[0][1] & 0x02 and b.cond_sent[0][2])
check('combat end -> 792 byte0 without InCombat, hate cleared', not (b.cond_sent[1][1] & 0x02) and not b.hate)

# ---- ACS 507 home point
b = t19.bridge()
b.r_travel_state({'type': 'travel-state', 'home': 9})
p = b.c.payloads[-1]
check('travel-state home 9 -> ACS 507 {9}', b.c.sent[-1][0] == 'ActorControlSelf' and struct.unpack_from('<HxxI', p, 0) == (507, 9))
n = len(b.c.sent); b.r_travel_state({'type': 'travel-state', 'home': 9})
check('same home is not resent', len(b.c.sent) == n)

# ---- A / coordinator: ACS 16 item recast and food extension
b = t19.bridge(); b.item_uses = {}; b._inv_send = lambda *a, **k: None; b.inv_mirror = None; b.a.char_class = 7
b.r_item_result({'accepted': True, 'seq': 1, 'item': 4551, 'actionType': 847, 'amount': 160, 'recastSeconds': 25, 'hq': False, 'inv': {}})
acs = [pl for (nm, op, src), pl in zip(b.c.sent, b.c.payloads) if nm == 'ActorControlSelf']
check('potion 847: ACS 16 {58, 0, 2500}', acs and struct.unpack_from('<HxxIII', acs[-1], 0) == (16, 58, 0, 2500))
b.r_item_result({'accepted': True, 'seq': 2, 'item': 4551, 'actionType': 847, 'amount': 160, 'recastSeconds': 25, 'hq': True, 'inv': {}})
acs = [pl for (nm, op, src), pl in zip(b.c.sent, b.c.payloads) if nm == 'ActorControlSelf']
check('HQ potion: total 2250 (-10 %)', struct.unpack_from('<HxxIII', acs[-1], 0) == (16, 58, 0, 2250))
f = {'accepted': True, 'seq': 3, 'item': 4650, 'actionType': 844, 'statusId': 48, 'param': 173, 'seconds': 1800, 'recastSeconds': 0, 'inv': {}}
b.r_item_result(dict(f)); u1 = b.front_status[48]['until'] - time.time()
b.r_item_result(dict(f, seq=4)); u2 = b.front_status[48]['until'] - time.time()
b.r_item_result(dict(f, seq=5)); u3 = b.front_status[48]['until'] - time.time()
check('food 30 min, re-eat -> 60 min, again stays at the 2x cap', 1795 < u1 <= 1800 and 3595 < u2 <= 3600 and 3595 < u3 <= 3600)

# ---- owner item 1: PlayerSetup +0x86 class, +0x87 first class
c = dict(content_id=1, actor_id=0x10000001, name='T', race=1, tribe=1, gender=0, class_id=7, first_class=7, level=6, pos=(0, 0, 0))
try:
    ps = zone_c.p_player_setup(c)
    check('PlayerSetup +0x86 class 7 (THM), +0x87 first class 7 (was the exp index 5 = ARC)', ps[0x86] == 7 and ps[0x87] == 7)
except KeyError as e:
    check('PlayerSetup builds with the test chara (missing key %s)' % e, False)

# ---- owner item 3: sprint is a wall-clock front store, untouched by a zone change
b = t19.bridge(); b.sprint = dict(status=50, param=30, until=time.time() + 20)
check('sprint store is not reset by _events_reset (zone change path)', (b._events_reset() or True) and b.sprint is not None)

bad = [n for n, ok in res if not ok]
print('%d passed, %d failed' % (len(res) - len(bad), len(bad)))
sys.exit(1 if bad or any(not ok for _, ok in t19.res) else 0)
