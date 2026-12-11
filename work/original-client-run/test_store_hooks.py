"""Store hooks in bridge_front (work/lane-store-impl/HOOKS.md section 1), against the HOOKED bridge_front (no sockets, no client).
Runs in the final tree or in work/lane-store-impl/build/hooked/work/original-client-run (tools/check_front_hooks.py). Run: python -B test_store_hooks.py"""
import argparse, os, struct, sys, threading
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import inventory_flow as flow  # noqa: E402
import bridge_front as bf  # noqa: E402
import e3_exp as e3  # noqa: E402
import event_packets as ep  # noqa: E402
import store_flow as sf  # noqa: E402

res = []
def check(n, c, info=''): res.append((n, bool(c))); print(('PASS ' if c else 'FAIL ') + n + ('' if c else ' ' + str(info)))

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
    b.in_world = True; b.zoning = False; b.actors = {}; b.party_ids = []; b.player = 0x10000005
    b.rules_player = 'p1'; b.status_lists = {}; b.status_sent = {}; b.pending = []; b.global_seq = 0; b.rot = 0.0
    b.player_mp = 5000; b.player_mp_max = 10000
    b.inv_mirror = flow.InventoryMirror({'slots': [{'c': 0, 's': 3, 'item': 6003, 'qty': 1}, {'c': 0, 's': 0, 'item': 36656, 'qty': 1000}]})
    b._conditions_release = lambda *a, **k: None
    return b

def ct(cmd, p1=0, p2=0, p3=0, p4=0):
    return struct.pack('<HxxIIIIxxxxQ', cmd, p1, p2, p3, p4, 0)

def ret(handler, scene, params=()):
    b = bytearray(16); struct.pack_into('<IHBB', b, 0, handler, scene, 0, len(params))
    for i, p in enumerate(params): struct.pack_into('<I', b, 8 + 4 * i, p)
    return 710, bytes(b)

def names(b): return [n for n, _, _ in b.c.sent]

ENV = ('OF_STORE', 'OF_STORE_FITTING_PATCH', 'OF_STORE_CONFIRM', 'OF_STORE_MAIL')
def env(**kw):
    for k in ENV: os.environ.pop(k, None)
    for k, v in kw.items(): os.environ[k] = v

check('hooked module imports store_flow', bf.stf is not None)

# switches off: nothing is consumed
env(); b = bridge()
check('off: CT 102 not consumed', b._store_client(e3.C_TRIGGER, ct(102, 12)) is False and b.c.sent == [])

# minion
env(OF_STORE='1'); b = bridge(); b.store_state = {'minions': [12], 'glassesStyles': [2]}
check('CT 102 owned -> AC 270', b._store_client(e3.C_TRIGGER, ct(102, 12)) and names(b) == ['ActorControl'] and struct.unpack_from('<HxxI', b.c.payloads[0], 0) == (270, 12))
b.c.sent.clear(); b.c.payloads.clear()
check('CT 102 not owned -> consumed, nothing sent', b._store_client(e3.C_TRIGGER, ct(102, 13)) and b.c.sent == [])
check('CT 103 -> AC 270 {0}', b._store_client(e3.C_TRIGGER, ct(103)) and struct.unpack_from('<HxxI', b.c.payloads[-1], 0) == (270, 0))
b.c.sent.clear(); b.c.payloads.clear()
check('CT 455 owned style -> AC 944', b._store_client(e3.C_TRIGGER, ct(455, 0, 25)) and struct.unpack_from('<HxxII', b.c.payloads[-1], 0) == (944, 0, 25))
check('CT 455 style not unlocked -> nothing', b._store_client(e3.C_TRIGGER, ct(455, 0, 37)) and len(b.c.sent) == 1)
check('other CT not consumed', b._store_client(e3.C_TRIGGER, ct(500, 1)) is False)
check('client 352 -> claim', b._store_client(sf.C_MAIL_CLAIM, bytes(8)) and b.link.msgs[-1]['op'] == 'claim')

# 0xF100 needs the patch switch and an open window
b = bridge()
check('0xF100 without OF_STORE_FITTING_PATCH: not consumed', b._store_client(e3.C_TRIGGER, ct(0xF100, 6003)) is False)
env(OF_STORE='1', OF_STORE_FITTING_PATCH='1'); b = bridge()
check('0xF100 with the window closed: consumed, no buy', b._store_client(e3.C_TRIGGER, ct(0xF100, 6003)) and b.link.msgs == [])
b._store_chat('store open')
check('store open -> EventStart, 281, EventPlay scene 3', names(b) == ['EventStart', 'FittingDisplayIds', 'EventPlay'] and b.c.sent[1][1] == 281
      and ep.decode_event_play(b.c.payloads[2])['scene'] == 3)
b._store_client(e3.C_TRIGGER, ct(0xF100, 1000123, 2, 7, 6003))
m = b.link.msgs[-1]
check('0xF100 in the window -> store-op buy (set piece)', m['type'] == 'store-op' and m['op'] == 'buy' and m['entry'] == 1000123 and m['piece'] == 6003 and m['via'] == 'fitting')
op, pl = ret(sf.INN_BED_HANDLER, 3)
b.c.sent.clear()
check('scene 3 return -> EventFinish, window closed', b._store_client(op, pl) and names(b) == ['EventFinish'] and not b.store_fitting.open)
check('0xF100 after close: no buy', b._store_client(e3.C_TRIGGER, ct(0xF100, 6003)) and b.link.msgs[-1] is m)

# inn bed Talk
b = bridge(); tgt = ep.game_object_id(0x40001234)
talk = struct.pack('<QI', tgt, sf.INN_BED_HANDLER) + bytes(4)
check('bed Talk -> EventStart + menu', b._store_client(766, talk) and names(b) == ['EventStart', 'EventPlay'])
b._store_client(*ret(sf.INN_BED_HANDLER, 0, [2])); b._store_client(*ret(sf.INN_BED_HANDLER, 1, []))
check('bed menu 2 -> sleep -> window open', b.store_fitting.open and names(b)[-2:] == ['FittingDisplayIds', 'EventPlay'])

# chat
env(OF_STORE='1', OF_STORE_MAIL='1'); b = bridge()
b._store_chat('store buy 寶石獸')
check('chat buy by TC name, mail switch', b.link.msgs[-1] == dict(type='store-op', ctx=b.link.msgs[-1]['ctx'], op='buy', via='chat', mail=True, name='寶石獸'))
b._store_chat('store open')
check('store open refused without the patch switch', not b.c.sent)

# store-result / item-result
env(OF_STORE='1'); b = bridge()
b.r_store_result({'type': 'store-result', 'op': 'buy', 'accepted': True, 'entry': 6003, 'balance': 800, 'bought': [{'item': 6003, 'qty': 1, 'price': 200}],
                  'changed': [{'c': 0, 's': 0, 'item': 36656, 'qty': 800}, {'c': 0, 's': 4, 'item': 6003, 'qty': 1}]})
check('store-result -> 835 x2 + receipt', names(b) == ['UpdateInventorySlot', 'UpdateInventorySlot', 'SystemLogMessage'] and b.inv_mirror.slots[(0, 0)]['qty'] == 800)
b = bridge()
b.r_store_result({'type': 'store-result', 'op': 'buy', 'accepted': False, 'reason': 'not-enough-currency', 'log': 5282, 'changed': []})
check('refusal -> 5282 only', names(b) == ['SystemLogMessage'] and struct.unpack_from('<I', b.c.payloads[0], 4)[0] == 5282)
b = bridge(); b.item_uses = {4: dict(item=6003, c=0, s=3)}
b.r_item_result({'type': 'item-result', 'seq': 4, 'item': 6003, 'hq': False, 'accepted': True, 'actionType': 853, 'amount': 0, 'recastSeconds': 0,
                 'inv': {'accepted': True, 'changed': [{'c': 0, 's': 3, 'item': 0, 'qty': 0}]},
                 'unlock': {'kind': 'minion', 'row': 12, 'args': [12, 1], 'acs': 271, 'newly': True}})
check('unlock item use -> Effect, 835, ACS 271', 'Effect' in names(b) and 'UpdateInventorySlot' in names(b) and
      any(n == 'ActorControlSelf' and struct.unpack_from('<H', p, 0)[0] == 271 for (n, _, _), p in zip(b.c.sent, b.c.payloads)))
check('the minion list follows the unlock', 12 in b.store_state['minions'])
b = bridge(); b.item_uses = {5: dict(item=6003, c=0, s=3)}
b.r_item_result({'type': 'item-result', 'seq': 5, 'item': 6003, 'accepted': False, 'reason': 'already-unlocked', 'log': 1269,
                 'unlock': {'kind': 'minion', 'row': 12, 'args': [12, 1], 'newly': False}})
check('relearn refused -> ACS 700 + 1269', names(b) == ['ActorControlSelf', 'SystemLogMessage'] and struct.unpack_from('<I', b.c.payloads[1], 4)[0] == 1269)
b = bridge(); b.item_uses = {6: dict(item=4551, c=0, s=3)}
b.r_item_result({'type': 'item-result', 'seq': 6, 'item': 4551, 'accepted': False, 'reason': 'no-item-action'})
check('a non-store refusal is unchanged (ACS 700 only)', names(b) == ['ActorControlSelf'])

# Link
link = bf.Link(1)
check('Link has request_store and a store slot', hasattr(link, 'request_store') and link.store is None)

env()
print('STORE HOOK CHECKS %d/%d' % (sum(ok for _, ok in res), len(res)))
sys.exit(0 if all(ok for _, ok in res) else 1)
