"""E19 engineering checks of the client-request hooks in bridge_front (no sockets, no client): CT 3/104/105/306/500/1 and item use
(473 type 2 -> item-use -> item-result -> Effect + 835 + food status). Run: python -B test_e19_front.py"""
import argparse, os, struct, sys, threading
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import inventory_flow as flow  # noqa: E402
import bridge_front as bf  # noqa: E402
import e3_exp as e3  # noqa: E402

res = []
def check(n, c): res.append((n, bool(c))); print(('PASS ' if c else 'FAIL ') + n)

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

b = bridge()
b._e19_trigger(ct(3, 0x40000010)); m = b.link.msgs[-1]
check('CT 3 on a rules actor -> player-target', m == {'type': 'player-target', 'target': 'm1'})
n = len(b.link.msgs); b._e19_trigger(ct(3, 0x40000010))
check('CT 3 repeated for the same target is sent again (a new choice after a rules retarget)', len(b.link.msgs) == n + 1)
b2 = bridge(); b2.last_q_target = 0x40000010; b2.last_q_target_t = __import__('time').time()
b2._e19_trigger(ct(3, 0x40000010))
check('CT 3 equal to the last queued target is ignored (client follows its own queue)', not b2.link.msgs)
b._e19_trigger(ct(104, 48, 0, 0x10000005))
check('CT 104 -> status-off', b.link.msgs[-1] == {'type': 'status-off', 'statusId': 48})
b.sprint = dict(status=50, param=30, until=1e12); n = len(b.link.msgs)
b._e19_trigger(ct(104, 50))
check('CT 104 on the front-held sprint clears it and still tells the rules (owner session: food came back)', b.sprint is None and b.link.msgs[-1] == {'type': 'status-off', 'statusId': 50})
b.status_lists['p1'] = [{'statusId': 48, 'seconds': 100}, {'statusId': 7, 'seconds': 5}]; b._e19_trigger(ct(104, 48))
check('CT 104 drops the local rules copy at once', [s['statusId'] for s in b.status_lists['p1']] == [7])
b._e19_trigger(ct(105, 142))
check('CT 105 -> ACS 15 {538,1,action,1} + rules cast-cancel', b.c.sent[-1][0] == 'ActorControlSelf' and
      struct.unpack_from('<HxxIIII', b.c.payloads[-1], 0) == (15, 538, 1, 142, 1) and b.link.msgs[-1]['type'] == 'cast-cancel')
b._e19_trigger(ct(306, 41))
check('CT 306 -> howto-seen id', b.link.msgs[-1] == {'type': 'howto-seen', 'id': 41})
b._e19_trigger(ct(500, 5, 0, 1, 0, 0x40000010))
nm, pl, src = b.sent_named[-1]
check('CT 500 -> ActorControlTarget 290 echo from the player with the target', nm == 'ActorControlTarget' and src == b.player and
      struct.unpack_from('<HxxIII', pl, 0) == (290, 5, 0, 1) and struct.unpack_from('<Q', pl, 0x18)[0] == 0x40000010)
check('CT 500 -> rules emote', b.link.msgs[-1] == {'type': 'emote', 'emote': 5, 'target': 'm1'})
n = len(b.link.msgs); b._e19_trigger(ct(1, 1))
check('CT 1 -> no reply, no rules message', len(b.link.msgs) == n)

# item use
ar = bytearray(0x20); struct.pack_into('<BBxxIHHH', ar, 0, 0, 2, 4551, 9, 0, 0); struct.pack_into('<QI', ar, 0x10, 0xE0000000, (0 << 16) | 3)
check('473 type 2 taken out of the combat path', b._item_action(e3.C_ACTION, bytes(ar)))
m = b.link.msgs[-1]
check('item-use carries item, seq and bag slot', m['type'] == 'item-use' and m['item'] == 4551 and m['seq'] == 9 and (m['c'], m['s']) == (0, 3))
ar2 = bytearray(ar); struct.pack_into('<I', ar2, 0x18, 0xFFFFFFFF); struct.pack_into('<H', ar2, 8, 10)
b._item_action(e3.C_ACTION, bytes(ar2)); m = b.link.msgs[-1]
check('hotbar use (0xFFFF slot) resolves the bag slot from the mirror', (m['c'], m['s']) == (0, 3))
b.inv_mirror.slots[(0, 0)] = {'c': 0, 's': 0, 'item': 5594, 'qty': 1}
ar3 = bytearray(ar); struct.pack_into('<I', ar3, 0x18, 0)
b._item_action(e3.C_ACTION, bytes(ar3)); m = b.link.msgs[-1]
check('arg 0 (e19-own queued use) with another item in bag 0 slot 0 resolves the potion slot', (m['c'], m['s']) == (0, 3))
del b.inv_mirror.slots[(0, 0)]
b.c.sent.clear(); b.sent_named.clear()
inv = {'accepted': True, 'changed': [{'c': 0, 's': 3, 'item': 4551, 'qty': 4}]}
b.r_item_result({'type': 'item-result', 'seq': 9, 'item': 4551, 'accepted': True, 'actionType': 847, 'amount': 160, 'inv': inv})
eff = [x for x in b.sent_named if x[0] == 'Effect']
check('accepted potion -> Effect with item id, type 847 at +0x1c, kind 2, source seq', eff and struct.unpack_from('<I', eff[0][1], 8)[0] == 4551 and
      struct.unpack_from('<H', eff[0][1], 0x1c)[0] == 847 and eff[0][1][0x1f] == 2 and struct.unpack_from('<H', eff[0][1], 0x18)[0] == 9)
check('accepted potion -> 835 qty 4 and mirror updated', [x[0] for x in b.c.sent] == ['UpdateInventorySlot'] and b.inv_mirror.slots[(0, 3)]['qty'] == 4)
b.r_item_result({'type': 'item-result', 'seq': 11, 'item': 4650, 'accepted': True, 'actionType': 844, 'statusId': 48, 'seconds': 1800, 'inv': {'accepted': True, 'changed': []}})
check('food -> front-held status 48', 48 in b.front_status and ('status', None, None) in b.sent_named)
b.c.sent.clear(); b.r_item_result({'type': 'item-result', 'seq': 10, 'item': 4551, 'accepted': False, 'reason': 'recast'})
check('refused item -> ACS 700', b.c.sent == [('ActorControlSelf', None, None)])

b5 = bridge()
check('logout constants: client 196 / cancel 260 / server 550', (b5.C_LOGOUT, b5.C_LOGOUT_CANCEL, b5.S_LOGOUT_COMPLETE) == (196, 260, 550))

# E23 raise prompt (rules side waits, default on): the rules send 'raise' with offer -> status 148 (source = raiser); CT 205 -> raise-answer
# false; CT 200 {5} -> raise-answer true and NO local stand-up; the rules' following 'raise' (no offer) stands the player up
class _Link:
    def __init__(self): self.sent = []
    def send(self, **kw): self.sent.append(kw)
b6 = bridge(); b6.player_native_dead = True; b6.front_status = {}; b6.link = _Link()
b6.actors['a1'] = {'id': 0x40000020, 'kind': 'ally'}
b6._native_raise_order = lambda: 'a'
stood = []
b6._raise_native = lambda src, order, finish: stood.append((src, order))
b6.r_raise({'id': b6.rules_player, 'source': 'a1', 'ability': 'cnj.raise', 'hp': 120, 'offer': True})
check('E23 raise offer: status 148 held with the raiser as source, player still dead, no stand-up',
      b6.front_status.get(148, {}).get('source') == 0x40000020 and b6.player_native_dead and not stood)
b6._e19_trigger(ct(0xCD, 0))
check('E23 CT 205 (decline) removes 148 and the offer and tells the rules', 148 not in b6.front_status and not b6.__dict__.get('pending_raise') and not stood
      and b6.link.sent[-1].get('type') == 'raise-answer' and b6.link.sent[-1].get('accepted') is False)
b6.r_raise({'id': b6.rules_player, 'source': 'a1', 'ability': 'cnj.raise', 'hp': 120, 'offer': True})
b6._e19_trigger(ct(0xC8, 5))
check('E23 CT 200 {5} (accept) tells the rules and waits (no local stand-up yet)', not stood and 148 not in b6.front_status
      and b6.link.sent[-1].get('type') == 'raise-answer' and b6.link.sent[-1].get('accepted') is True)
b6.r_raise({'id': b6.rules_player, 'source': 'a1', 'ability': 'cnj.raise', 'hp': 120})
check('E23 the rules raise after the accept starts the native stand-up', stood == [(b6.player, 'a')] and not b6.player_native_dead)

print('E19 FRONT CHECKS %d/%d' % (sum(c for _, c in res), len(res)))
sys.exit(0 if all(c for _, c in res) else 1)
