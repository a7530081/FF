"""E15 engineering checks (no sockets, no client): unlock-link bits in PlayerSetup, the Conditions 792 release, the lane-jobs tables.
Run: python -B test_e15.py"""
import argparse, os, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import zone_c  # noqa: E402
import bridge_front as bf  # noqa: E402
import inventory_flow as flow  # noqa: E402

res = []
def check(n, c): res.append((n, bool(c))); print(('PASS ' if c else 'FAIL ') + n)

base = dict(content_id=1, actor_id=0x10000001, race=1, tribe=1, gender=0, class_id=7, exp_index=5, level=5, name='Test Name')
ps = zone_c.p_player_setup(dict(base))
check('PlayerSetup default unlock links 1 (Return) and 4 (Teleport): byte 0x363 == 0x12 (LSB-first, lane-e15-re Q3)', ps[0x363] == 0x12)
check('unlock bitmask 0x363..0x3be clear apart from byte 0x363', not any(ps[0x364:0x363 + 92]))
ps0 = zone_c.p_player_setup(dict(base, unlock_links=()))
check('--unlock-links empty sends no unlock link', ps0[0x363] == 0)
check('unlock bytes clear of the name @0x323 and attune bits @0x3bf', 0x323 + 32 <= 0x363 and 0x363 + 92 <= 0x3bf)

class Conn:
    def __init__(self): self.sent = []
    def ipc(self, name, payload, opcode=None, src=None): self.sent.append((name, opcode, payload))
class Link:
    def __init__(self): self.msgs = []; self.conn = None
    def send(self, **m): self.msgs.append(m)
def bridge():
    b = object.__new__(bf.BridgeConn)
    b.c = Conn(); b.lock = threading.RLock(); b.logs = []; b.L = b.logs.append
    b.link = Link(); b.link.conn = b; b.a = argparse.Namespace(char_class=7, territory=130)
    b.inv_pending = {}; b.inv_alloc = flow.CtxAllocator(); b.evflow = None
    b.in_world = True; b.zoning = False; b.actors = {}; b.party_ids = []; b.player = 0x10000005
    return b

b = bridge(); b._conditions_release('test')
check('792 release: 16 bytes, all clear when idle', b.c.sent == [('Conditions', 792, bytes(16))])
b = bridge(); b.hate = {1}; b.client_cast_end = time.time() + 2; b._conditions_release('test')
check('792 release mirrors InCombat (bit 1) and Casting (bit 2)', b.c.sent[0][2][0] == 0x06)
b = bridge(); b.command('travel cond 0x80', 'control')
check('TESTAID travel cond 0x80 sets cond 32 (server bit 7)', b.c.sent and b.c.sent[0][2][0] == 0x80)
os.environ['OF_EVENT_COND_RELEASE'] = '0'; b = bridge(); b._conditions_release('off'); os.environ.pop('OF_EVENT_COND_RELEASE')
check('OF_EVENT_COND_RELEASE=0 turns the release off', not b.c.sent)

check('lane-jobs: SMN 27 SCH 28 NIN 30 in CLASSJOB', (bf.CLASSJOB.get('SMN'), bf.CLASSJOB.get('SCH'), bf.CLASSJOB.get('NIN')) == (27, 28, 30))
check('lane-jobs: base classes of SMN/SCH (ACN 26) and NIN (ROG 29)', (bf.BASE_CLASS.get(27), bf.BASE_CLASS.get(28), bf.BASE_CLASS.get(30)) == (26, 26, 29))
for job, weapon_hint in (('SCH', 'ACN'), ('NIN', 'ROG'), ('PLD', 'GLA')):
    cz, main, off, gear, label = bf.look(job, 30)
    check('lane-jobs: %s companion look takes its own weapon from progression/%s.json (%s)' % (job, weapon_hint, label[-60:]), 'companionLook' in label and main != 0)
import json  # noqa: E402
lh = json.load(open(os.path.join(HERE, '..', '..', 'data', 'original-client', 'level-health.json'), encoding='utf-8-sig'))
check('lane-jobs: level-health has SMN, SCH, NIN rows', all(j in lh['maxHp'] for j in ('SMN', 'SCH', 'NIN')))

f = sum(1 for _, ok in res if not ok)
print('E15 CHECKS %d/%d' % (len(res) - f, len(res))); sys.exit(1 if f else 0)
