"""E13 engineering checks of the labelled test aids and front changes (no sockets): invtest server-side change, questop/questgrant,
the NPC spawn default, the HowTo-seen PlayerSetup bytes. Run: python -B test_e13_aids.py"""
import argparse, os, struct, sys, threading
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.environ.pop('OF_NPC_SPAWN', None)
import inventory_packets as ip  # noqa: E402
import inventory_flow as flow  # noqa: E402
import bridge_front as bf  # noqa: E402
import zone_c as zc  # noqa: E402

res = []
def check(n, c): res.append((n, bool(c))); print(('PASS ' if c else 'FAIL ') + n)

class Conn:
    actor = 0x10000005
    def __init__(self): self.sent = []
    def ipc(self, name, payload, opcode=None, src=None): self.sent.append(name)
class Link:
    def __init__(self): self.msgs = []
    def send(self, **m): self.msgs.append(m)

def bridge():
    b = object.__new__(bf.BridgeConn)
    b.c = Conn(); b.lock = threading.RLock(); b.logs = []; b.L = b.logs.append
    b.link = Link(); b.a = argparse.Namespace(char_class=7)
    b.inv_pending = {}; b.inv_alloc = flow.CtxAllocator(); b.evflow = None
    b.inv_mirror = flow.InventoryMirror({'slots': [{'c': 1000, 's': 3, 'item': 2983, 'qty': 1}], 'gil': 0})
    return b

b = bridge()
b.command('invtest move 1000 3 3202 5', 'control')
m = b.link.msgs[-1]
check('invtest sends an inv-op move with the mirror item', m['type'] == 'inv-op' and m['op'] == 'move' and m['srcItem'] == 2983 and m['dstC'] == 3202)
b.r_inv_result({'type': 'inv-result', 'ctx': m['ctx'], 'accepted': True, 'equippedChanged': True, 'itemLevel': 5, 'level': 1, 'job': 'THM',
                'changed': [{'c': 1000, 's': 3, 'item': 0, 'qty': 0, 'primary': True}, {'c': 3202, 's': 5, 'item': 2983, 'qty': 1, 'primary': True}],
                'equipped': []})
check('server-side result: 835 for primary slots, ModelEquip, ACS, no 836 ack',
      b.c.sent == ['UpdateInventorySlot', 'UpdateInventorySlot', 'ModelEquip', 'ActorControlSelf'])
check('server-side refusal sends nothing', flow.reply_to_server_change({'accepted': False, 'reason': 'x'}) == [])
b = bridge(); os.environ.pop('OF_QUEST_TEST_AID', None)
b.command('questop accept 65881 1002279', 'control')
check('questop refused without OF_QUEST_TEST_AID', not b.link.msgs)
os.environ['OF_QUEST_TEST_AID'] = '1'
b.command('questop accept 65881 1002279', 'control'); m = b.link.msgs[-1]
check('questop accept -> quest-op', m['type'] == 'quest-op' and m['op'] == 'accept' and m['questId'] == 65881 and m['npc'] == 1002279)
b.command('questgrant 65880 65881', 'control')
check('questgrant -> quest-grant', b.link.msgs[-1] == {'type': 'quest-grant', 'quests': [65880, 65881]})
os.environ.pop('OF_QUEST_TEST_AID', None)
b = bridge(); b.evflow = object()
b._events_spawn()
check('NPC spawn batch is off by default (U1 duplicates)', b.c.sent == [])
c = dict(content_id=1, actor_id=2, race=1, tribe=1, gender=0, class_id=7, exp_index=5, level=1, name='T')
p0 = zc.p_player_setup(dict(c)); p1 = zc.p_player_setup(dict(c, howto_seen=1))
check('howto_seen sets 0x5e6..0x60a only (E19: 37 bytes)', p1[0x5e6:0x60b] == b'\xff' * 37 and p0[:0x5e6] == p1[:0x5e6] and p0[0x60b:] == p1[0x60b:])
p2 = zc.p_player_setup(dict(c, howto_list=[0, 9, 295]))
check('howto_list sets per-id bits (E19)', p2[0x5e6] == 1 and p2[0x5e7] == 2 and p2[0x5e6 + 36] == 0x80 and p2[:0x5e6] == p0[:0x5e6] and p2[0x60b:] == p0[0x60b:])
check('howto range clear of minions 0x60b and name 0x323', 0x5e6 + 36 <= 0x60b and 0x5e6 > 0x343)
f = sum(1 for _, ok in res if not ok)
print('E13 AID CHECKS %d/%d' % (len(res) - f, len(res))); sys.exit(1 if f else 0)
