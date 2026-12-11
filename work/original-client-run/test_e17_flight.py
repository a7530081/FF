"""E17 engineering checks (no sockets to the client, no client, nothing live): flight / dive / pillion paths of bridge_front + zone_c + flight_front,
and DEFAULT-PATH IDENTITY: with OF_FLIGHT / OF_DIVE / OF_PILLION unset every checked packet is byte-identical to the E16 front (golden bytes from
work/e17/golden-default.json made before any E17 edit, plus a side-by-side run of the pre-E17 copies in work/e17/premerge).
Run: python -B test_e17_flight.py"""
import argparse, importlib.util, json, math, os, socket, struct, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
E17 = os.path.normpath(os.path.join(HERE, '..', 'e17')); sys.path.insert(0, E17)
ENV = ('OF_FLIGHT', 'OF_DIVE', 'OF_PILLION', 'OF_FLIGHT_TEST_ZONES', 'OF_EVENT_COND_RELEASE')
# E19 (deliberate change of the identity baseline): flight, weather, the mount list and the trait / mount-speed gates are DEFAULT ON since E19
# (flight_front.on, weather_front.on, zone_c / bridge_front). The E16/E17 identity below is therefore the identity of the OFF switches: every
# check runs with these set unless a section sets OF_FLIGHT itself; the new default (switches unset) is checked in section 0 and in
# test_world_e19.py. This keeps the old guarantee (OF_FLIGHT=0 etc. = the E16 bytes) instead of dropping the identity checks.
OFF = {'OF_FLIGHT': '0', 'OF_WEATHER': '0', 'OF_MOUNT_LIST': '0', 'OF_TRAIT_QUESTS': '0', 'OF_MOUNT_SPEED_LINK': '0', 'OF_CLASSINFO_REFRESH': '0'}
for k in ENV:
    os.environ.pop(k, None)
os.environ.update(OFF)
import inventory_flow as flow  # noqa: E402
import bridge_front as bf  # noqa: E402
import zone_c as zc  # noqa: E402
import travel_flow as tfl  # noqa: E402
import travel_packets as tp  # noqa: E402
import event_packets as ep  # noqa: E402
import event_flow as evf  # noqa: E402
import flight_front as ffl  # noqa: E402
import golden_cases as gc  # noqa: E402
fp = ffl.fp

res = []
def check(n, c): res.append((n, bool(c))); print(('PASS ' if c else 'FAIL ') + n)


def env(**kw):
    for k in ENV:
        os.environ.pop(k, None)
    os.environ.update(OFF)          # E19: the off switches (see OFF); a section's own OF_FLIGHT='1' overrides OF_FLIGHT='0'
    for k, v in kw.items():
        os.environ[k] = v


def load_premerge(name, mod):
    path = os.path.join(E17, 'premerge', 'work_original-client-run_%s.py' % name)
    spec = importlib.util.spec_from_file_location(mod, path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def bridge(cls=None):
    b = object.__new__(cls or bf.BridgeConn)
    b.c = gc._Conn(); b.lock = threading.RLock(); b.logs = []; b.L = b.logs.append
    b.link = gc._Link(); b.link.conn = b; b.a = argparse.Namespace(char_class=7, territory=140, weather=2)
    b.inv_pending = {}; b.inv_alloc = flow.CtxAllocator(); b.evflow = None
    b.in_world = True; b.zoning = False; b.actors = {}; b.party_ids = []; b.player = 0x10000005
    return b


def ops(b):
    return [(x[0], x[1], x[2]) for x in b.c.sent]


# ================================================================== 0. E19: the new default (switches unset) = flight on, the others opt-in
for k in list(OFF) + list(ENV):
    os.environ.pop(k, None)
check('E19 default: OF_FLIGHT unset = on; OF_DIVE / OF_PILLION unset = off; OF_FLIGHT=0 = off',
      ffl.on('OF_FLIGHT') and not ffl.on('OF_DIVE') and not ffl.on('OF_PILLION') and (os.environ.__setitem__('OF_FLIGHT', '0') or not ffl.on('OF_FLIGHT')))

# ================================================================== 1. default-path identity (E19: with the OFF switches)
env()
gold = json.load(open(os.path.join(E17, 'golden-default.json'), encoding='utf-8'))
# E20 intended delta: PlayerSetup +0x87 is the first class (= the class here), no longer the exp index. Only that byte changes.
_ps = bytearray.fromhex(gold['player_setup']); _ps[0x87] = _ps[0x86]; gold['player_setup'] = _ps.hex()
now =gc.collect(zc, bf, tfl, ep, flow)
for k in sorted(gold):
    check('default identity (golden): %s' % k, now.get(k) == gold[k])

# side by side with the pre-E17 copies (same scenario on both classes)
bf_old = load_premerge('bridge_front', 'bridge_front_premerge')
zc_old = load_premerge('zone_c', 'zone_c_premerge')


def scenario(cls):
    b = bridge(cls); b.actors = {'ally-1': {'id': 0x40000001}, 'ally-2': {'id': 0x40000002}}; b.party_ids = ['ally-1', 'ally-2']
    b.command('travel mount 151', 'control'); m = b.link.msgs[-1]
    b.r_travel_result({'type': 'travel-result', 'ctx': m['ctx'], 'op': 'mount', 'accepted': True, 'mounted': 151})
    b.command('travel seat', 'control'); m = b.link.msgs[-1]
    b.r_travel_result({'type': 'travel-result', 'ctx': m['ctx'], 'op': 'seat', 'accepted': True, 'mounted': 151, 'passengers': {'ally-1': 1, 'ally-2': 2}, 'companionMounts': {}})
    ct = bytearray(32); struct.pack_into('<H', ct, 0, 616)
    b.on_client_ipc_e17_probe = True
    for op, p in ((119, bytes(ct)), (599, struct.pack('<f3f3f4x', 1.0, 1, 2, 3, 4, 5, 6)), (220, struct.pack('<5I3f', 0x25f, 0x8000, 1, 0, 0, 1.0, 2.0, 3.0))):
        if hasattr(b, '_e17_client'):
            b._e17_client(op, p)
    # (E19 adds AC 930 from the rider when 'mounted' is 0; the side-by-side identity scenario leaves 'mounted' out, checked separately below)
    b.r_travel_update({'type': 'travel-update', 'reason': 'combat', 'released': ['ally-1']})
    b.command('travel dismount', 'control'); m = b.link.msgs[-1]
    b.r_travel_result({'type': 'travel-result', 'ctx': m['ctx'], 'op': 'dismount', 'accepted': True, 'released': ['ally-2']})
    b._conditions_release('x'); b._conditions_release('y', byte0=0x80)
    b._events_apply(evf.Step(packets=[('QuestCompleteList', 503, ep.quest_complete_list([65564])[1])]))
    b.command('flight canfly 1', 'control')
    return [(x[0], x[1], x[2], x[3]) for x in b.c.sent], [{k: v for k, v in m.items() if k != 'ctx'} for m in b.link.msgs]


sent_new, msgs_new = scenario(bf.BridgeConn)
sent_old, msgs_old = scenario(bf_old.BridgeConn)
check('default identity (side by side with pre-E17 bridge_front): packets', sent_new == sent_old and len(sent_new) > 8)
check('default identity: rules messages (flight canfly goes to the rules as a command, no flight-sync, no auto-seat)', msgs_new == msgs_old
      and not any(m.get('type') == 'flight-sync' for m in msgs_new) and msgs_new[-1] == {'type': 'command', 'name': 'flight canfly 1'})


class FakeZS:
    def __init__(self, a, chara):
        self.a = a; self.chara = chara; self.overrides = {}; self.stop = threading.Event()
    def opcode(self, name):
        return zc.OPS[name][0]


class FakeE3:
    def __init__(self): self.calls = []
    def before_burst(self): self.calls.append('before')
    def after_initzone(self): self.calls.append('after')
    def set_inventory(self, inv): pass


class FakeLink:
    def __init__(self, fs): self.fs = fs; self.asked = 0
    def request_inventory(self, t=30): return None
    def request_flight(self, t=10): self.asked += 1; return self.fs


def burst(zmod, fs=None, territory=140):
    z = object.__new__(zmod.ZoneConn)
    a = argparse.Namespace(skip=set(), territory=territory, weather=2, initzone_flags=zmod.INITZONE_FLAG_LOGIN, bridge=1, spawn_timeout=0, finish_opcodes={866})
    z.zs = FakeZS(a, gc.chara()); z.a = a; z.stage = 'init_sent'; z.actor = 0x10000005; z.e3 = FakeE3(); z.kind = 'zone'; z.n = 1
    out = []
    z.ipc = lambda name, payload, opcode=None, src=None: out.append((name, payload.hex()))
    z.send = lambda segs, what: out.append(('SEG', what))
    z.L = lambda s: None
    old_link = bf.LINK; bf.LINK = FakeLink(fs)
    try:
        z.burst_a('test')
    finally:
        asked = bf.LINK.asked; bf.LINK = old_link
    return out, asked, z


b_new, asked_new, _ = burst(zc); b_old, _, _ = burst(zc_old)


def _e20_first_class(packets):   # E20 intended delta: PlayerSetup +0x87 = first class (the class in this fixture)
    res = []
    for n, h in packets:
        if n == 'PlayerSetup':
            p = bytearray.fromhex(h); p[0x87] = p[0x86]; h = p.hex()
        res.append((n, h))
    return res


b_old = _e20_first_class(b_old)
check('default identity: login burst_a (PlayerSetup, InitZone, ...) byte-identical to pre-E17 zone_c (except the E20 +0x87 first class), no flight request', b_new == b_old and asked_new == 0
      and any(n == 'PlayerSetup' for n, _ in b_new))

# zone change InitZone helper with no switch: same bytes, held state reset only
b = bridge(); iz = zc.p_init_zone(141, 2, (1.0, 2.0, 3.0), 0)
check('default identity: zone-change InitZone unchanged without OF_FLIGHT', b._e17_zone_change({'territory': 141}, iz) == iz)

# ================================================================== 2. task 1: 792 keeps the server-held bits
b = bridge(); b.cond_held = {5: 0x80, 6: 0x08, 7: 0xFF}
b._conditions_release('after EventFinish'); b._conditions_release('t', byte0=0x80)
p1 = bytes.fromhex(b.c.sent[0][3]); p2 = bytes.fromhex(b.c.sent[1][3])
check('task 1: a byte-0 rebuild keeps bit 47 (byte 5 0x80) and bit 51 (byte 6 0x08); unrelated bits never leak', p1[5] == 0x80 and p1[6] == 0x08 and p1[7] == 0 and p2[0] == 0x80 and p2[5] == 0x80)
os.environ['OF_EVENT_COND_RELEASE'] = '0'
b = bridge(); b._conditions_release('event'); b._conditions_release('held', hold_update=True)
check('task 1: OF_EVENT_COND_RELEASE=0 still blocks the event release but not a held-bit update', len(b.c.sent) == 1)
env()

# ================================================================== 3. OF_FLIGHT
env(OF_FLIGHT='1')
fs = {'type': 'flight-state', 'territory': 140, 'open': True, 'zones': [140, 141], 'sets': [19], 'flyQuests': [66060], 'added': []}
out, asked, z = burst(zc, fs)
ps = bytes.fromhex(dict(out)['PlayerSetup']); iz = bytes.fromhex(dict(out)['InitZone'])
check('OF_FLIGHT login: flight-state requested once before PlayerSetup', asked == 1)
check('OF_FLIGHT login: InitZone flags 0x0002 | 0x0010', struct.unpack_from('<H', iz, 0x12)[0] == 0x12)
check('OF_FLIGHT login: PlayerSetup comp-flag set 19 (0x99d bit 2) and current 2818308 (0x99f+32 bit 4)', ps[0x99C + 1] & 0x04 and ps[0x99F + (260 >> 3)] & (1 << (260 & 7)))
base = bytes.fromhex(gold['player_setup'])
diff = [i for i in range(len(ps)) if ps[i] != base[i]]
check('OF_FLIGHT login: PlayerSetup differs only at the two flight bytes', diff == [0x99D, 0x99F + 32])
out2, _, _ = burst(zc, dict(fs, zones=[141]), territory=140)
check('OF_FLIGHT login in a closed zone: InitZone flag stays 0x0002', struct.unpack_from('<H', bytes.fromhex(dict(out2)['InitZone']), 0x12)[0] == 0x02)
out3, asked3, _ = burst(zc, None)
check('OF_FLIGHT login without a rules answer: default InitZone bytes', dict(out3)['InitZone'] == dict(b_new)['InitZone'] and dict(out3)['PlayerSetup'] == dict(b_new)['PlayerSetup'])

b = bridge(); b.flight_state = fs
iz = b._e17_zone_change({'territory': 141}, zc.p_init_zone(141, 2, (1.0, 2.0, 3.0), 0))
check('OF_FLIGHT zone change into an open field: InitZone flags |= 0x10', struct.unpack_from('<H', iz, 0x12)[0] == 0x10)
iz = b._e17_zone_change({'territory': 141, '_initZone': b'x'}, zc.p_init_zone(141, 2, (1.0, 2.0, 3.0), 0))
check('OF_FLIGHT never inside a duty (instanced InitZone keeps its flags)', struct.unpack_from('<H', iz, 0x12)[0] == 0)
iz = b._e17_zone_change({'territory': 130}, zc.p_init_zone(130, 2, (1.0, 2.0, 3.0), 0))
check('OF_FLIGHT closed zone: no flag', struct.unpack_from('<H', iz, 0x12)[0] == 0)

b = bridge(); b.a.territory = 140; b.flight_open_now = False
b.r_flight_state(fs)
check('OF_FLIGHT mid-zone unlock: ACS 165 {1} + quest-sync (503 refresh)', b.c.sent[0][:2] == ['ActorControlSelf', None] and b.c.sent[0][3] == fp.acs_set_can_fly(True).hex()
      and b.link.msgs[-1] == {'type': 'quest-sync'})
b.r_flight_state(dict(fs, zones=[]))
check('OF_FLIGHT mid-zone lock: ACS 165 {0}', b.c.sent[-1][3] == fp.acs_set_can_fly(False).hex())
b.flight_state = fs
pl = ep.quest_complete_list([65564])[1]
b.c.sent = []; b._events_apply(evf.Step(packets=[('QuestCompleteList', 503, pl)]))
sent503 = bytes.fromhex(b.c.sent[0][3])
check('OF_FLIGHT 503: quest 66060 bit set in the packet, nothing else changed', ep.test_bit(sent503, 66060 - 0x10000) and ep.test_bit(sent503, 65564 - 0x10000)
      and sum(1 for i in range(len(pl)) if pl[i] != sent503[i]) == 1)
b.flight_state = dict(fs, zones=[], flyQuests=[])
b.c.sent = []; b._events_apply(evf.Step(packets=[('QuestCompleteList', 503, pl)]))
check('OF_FLIGHT 503 with no open zone: unchanged', b.c.sent[0][3] == pl.hex())
os.environ['OF_FLIGHT_TEST_ZONES'] = '140'
b.c.sent = []; b._events_apply(evf.Step(packets=[('QuestCompleteList', 503, pl)]))
check('TEST AID OF_FLIGHT_TEST_ZONES: 66060 in 503, zone counts as open', ep.test_bit(bytes.fromhex(b.c.sent[0][3]), 66060 - 0x10000) and ffl.flight_open({}, 140))
env(OF_FLIGHT='1')
b = bridge(); b.link.msgs = []
b.r_travel_result({'type': 'travel-result', 'ctx': 1, 'op': 'unlock-flight', 'accepted': True})
check('OF_FLIGHT unlock-flight result -> flight-sync', b.link.msgs == [{'type': 'flight-sync'}])

# CT 616 + pillion passengers -> Condition 47 held; dismount clears
env(OF_FLIGHT='1', OF_PILLION='1')
b = bridge(); b.actors = {'ally-1': {'id': 0x40000001}}; b.party_ids = ['ally-1']
b.r_travel_result({'type': 'travel-result', 'ctx': 0, 'op': 'seat', 'accepted': True, 'mounted': 151, 'passengers': {'ally-1': 1}, 'companionMounts': {}})
b.c.sent = []
ct = bytearray(32); struct.pack_into('<H', ct, 0, 616); b._e17_client(119, bytes(ct))
c = [x for x in b.c.sent if x[0] == 'Conditions']
check('CT 616 with a pillion passenger: one 792 with bit 47 (byte 5 0x80)', len(c) == 1 and bytes.fromhex(c[0][3])[5] == 0x80 and b.flying)
b._conditions_release('after EventFinish')
check('later event release keeps bit 47', bytes.fromhex(b.c.sent[-1][3])[5] == 0x80)
b.c.sent = []
b.r_travel_result({'type': 'travel-result', 'ctx': 0, 'op': 'dismount', 'accepted': True, 'released': ['ally-1']})
c = [x for x in b.c.sent if x[0] == 'Conditions']
check('dismount: passenger alight sequence then 792 with bit 47 cleared', len(c) == 1 and bytes.fromhex(c[0][3])[5] == 0 and not b.pillion_seats and not b.flying)
b2 = bridge(); ct = bytearray(32); struct.pack_into('<H', ct, 0, 616); b2._e17_client(119, bytes(ct))
check('CT 616 without passengers: logged, no 792', not b2.c.sent and any('CT 616' in l for l in b2.logs))

# the real 503 path: r_quest_state -> QuestMirror.login_packets (login and every quest-sync answer)
def quest_state_503(cls, fstate):
    b = bridge(cls); b.evflow = object(); b.evmirror = None; b._events_spawn = lambda: None
    if fstate is not None:
        b.flight_state = fstate
    b.r_quest_state({'type': 'quest-state', 'completed': [65564], 'active': [], 'attuned': []})
    return [x for x in b.c.sent if x[0] == 'QuestCompleteList']
env(OF_FLIGHT='1')
q = quest_state_503(bf.BridgeConn, fs)
check('OF_FLIGHT real 503 (r_quest_state / login_packets): 66060 bit set', len(q) == 1 and ep.test_bit(bytes.fromhex(q[0][3]), 66060 - 0x10000)
      and ep.test_bit(bytes.fromhex(q[0][3]), 65564 - 0x10000))
env()
check('default real 503 (r_quest_state): identical to the pre-E17 front, no 66060', quest_state_503(bf.BridgeConn, fs) == quest_state_503(bf_old.BridgeConn, fs)
      and not ep.test_bit(bytes.fromhex(quest_state_503(bf.BridgeConn, fs)[0][3]), 66060 - 0x10000))

# ================================================================== 4. OF_DIVE
env(OF_DIVE='1')
out, asked, _ = burst(zc, None)
ps = bytes.fromhex(dict(out)['PlayerSetup'])
diff = [i for i in range(len(ps)) if ps[i] != base[i]]
check('OF_DIVE login: UnlockLink 340 (byte 0x38d bit 0x10) is the only PlayerSetup change; no flight request', diff == [0x38D] and ps[0x38D] & 0x10 and asked == 0)
b = bridge(); b.a.territory = 613; b.flying = True
dive = struct.pack('<f3f3f4x', 0.5, 10.0, -20.0, 30.0, 11.0, 5.0, 31.0)
b._e17_client(599, dive)
m = b.link.msgs[-1]
check('599 -> travel-op water dive (fromFlight, diveAllowed) and nothing sent yet', m['op'] == 'water' and m['mode'] == 'dive' and m['fromFlight'] is True and not b.c.sent)
b.r_travel_result({'type': 'travel-result', 'ctx': m['ctx'], 'op': 'water', 'accepted': True, 'diving': True})
pz = fp.p_prepare_zoning(613, 26, 474)
check('accepted dive: PrepareZoning 474 (warp 26, vfx 474; travel_packets == flight_packets bytes) + ActorSetPos 937 {warp 26, arg 2, target}',
      [x[0] for x in b.c.sent[:2]] == ['PrepareZoning', 'ActorSetPos'] and b.c.sent[0][3] == pz.hex()
      and b.c.sent[1][3] == fp.p_actor_set_pos((10.0, -20.0, 30.0), 0.5, 26, 2).hex() and b.c.sent[1][1] == 937)
check('accepted dive: 792 with bit 51 (byte 6 0x08)', b.c.sent[2][0] == 'Conditions' and bytes.fromhex(b.c.sent[2][3])[6] == 0x08)
gen = b.dive['gen']
b._e17_client(911, struct.pack('<f4x3f4x', 0.5, 10.5, -20.0, 30.0))
b.c.sent = []; b._dive_timeout(gen)
check('client reached the target: the 5 s timer sends nothing, bit 51 stays', not b.c.sent and b.cond_held.get(6) == 0x08 and b.__dict__.get('dive') is None)
# no answer / no arrival -> release
b = bridge(); b.a.territory = 613; b.flying = True; b._e17_client(599, dive); gen = b.dive['gen']
b.r_travel_result({'type': 'travel-result', 'ctx': b.link.msgs[-1]['ctx'], 'op': 'water', 'accepted': True})
b.c.sent = []; b._dive_timeout(gen)
names = [x[0] for x in b.c.sent]
check('5 s safety release: 937 warp 0 to the origin, ACS 200 fade-in, 792 with bit 51 cleared', names == ['ActorSetPos', 'ActorControlSelf', 'Conditions']
      and bytes.fromhex(b.c.sent[0][3])[2] == 0 and struct.unpack_from('<3f', bytes.fromhex(b.c.sent[0][3]), 8) == (11.0, 5.0, 31.0)
      and bytes.fromhex(b.c.sent[2][3])[6] == 0)
b = bridge(); b.a.territory = 613; b._e17_client(599, dive)
b.r_travel_result({'type': 'travel-result', 'ctx': b.link.msgs[-1]['ctx'], 'op': 'water', 'accepted': False, 'reason': 'not-swimming'})
check('refused dive: immediate safety release, no 474', [x[0] for x in b.c.sent] == ['ActorSetPos', 'ActorControlSelf', 'Conditions'])
b.c.sent = []; b._dive_timeout(b.dive_gen)
check('the timer after a release does nothing (generation token)', not b.c.sent)
# surfacing
b = bridge(); b.a.territory = 613; b.cond_held = {6: 0x08}
surf = struct.pack('<5I3f', 0x25f, 0x8000, 1, 0, 0, 12.0, 0.5, 33.0)
b._e17_client(220, surf); m = b.link.msgs[-1]
check('220 action 0x25f -> travel-op water surface', m['op'] == 'water' and m['mode'] == 'surface')
b.r_travel_result({'type': 'travel-result', 'ctx': m['ctx'], 'op': 'water', 'accepted': True})
check('surface: 474 (vfx 483) + 937 at the 220 point + 792 bit 51 cleared', b.c.sent[0][3] == fp.p_prepare_zoning(613, 26, 483).hex()
      and struct.unpack_from('<3f', bytes.fromhex(b.c.sent[1][3]), 8) == (12.0, 0.5, 33.0) and bytes.fromhex(b.c.sent[2][3])[6] == 0)
b = bridge(); b._e17_client(220, struct.pack('<5I3f', 0x123, 0, 0, 0, 0, 1.0, 2.0, 3.0))
check('220 with another action: ignored', not b.link.msgs and not b.c.sent)
b = bridge(); b._e17_client(599, dive); b.zoning = False
iz = b._e17_zone_change({'territory': 614}, zc.p_init_zone(614, 2, (0.0, 0.0, 0.0), 0))
check('zone change drops a pending dive and the held bits', b.__dict__.get('dive') is None and b.cond_held == {})

# ================================================================== 5. OF_PILLION
env(OF_PILLION='1')
b = bridge(); b.actors = {'a': {'id': 0x40000001}, 'b': {'id': 0x40000002}, 'c': {'id': 0x40000003}, 'd': {'id': 0x40000004}}; b.party_ids = ['a', 'b', 'c', 'd']
b.r_travel_result({'type': 'travel-result', 'ctx': 0, 'op': 'mount', 'accepted': True, 'mounted': 151})
m = b.link.msgs[-1]
check('OF_PILLION: mount accepted -> auto seat in party order', m['op'] == 'seat' and m['companions'] == ['a', 'b', 'c', 'd'])
b.c.sent = []
b.r_travel_result({'type': 'travel-result', 'ctx': m['ctx'], 'op': 'seat', 'accepted': True, 'mounted': 151,
                   'passengers': {'a': 1, 'b': 2, 'c': 3}, 'companionMounts': {'d': 151}})
exp = []
for cid, aid, s0 in (('a', 0x40000001, 0), ('b', 0x40000002, 1), ('c', 0x40000003, 2)):
    exp += [(op, src, payload.hex()) for op, payload, src in fp.board_steps(b.player, aid, s0, 151)]
exp += [(tp.S_MOUNT, 0x40000004, tp.p_mount(151).hex())]
check('OF_PILLION seat: board_steps per passenger (AC 89 / ACS 400 / AC 2 {10, seat0+1} / 814 owner row), seat0 0..2; no seat -> own 814',
      [(x[1], x[2], x[3]) for x in b.c.sent] == exp and b.pillion_seats == {'a': 0, 'b': 1, 'c': 2})
a2 = struct.unpack_from('<HxxIIIII', bytes.fromhex(b.c.sent[2][3]))
check('AC 2 SetMode payload: mode 10, param seat0+1, from the passenger', a2[:3] == (2, 10, 1) and b.c.sent[2][2] == 0x40000001)
b2 = bridge(); b2.actors = {'a': {'id': 0x40000001}, 'b': {'id': 0x40000002}}
b2.r_travel_result({'type': 'travel-result', 'ctx': 0, 'op': 'seat', 'accepted': True, 'mounted': 34, 'passengers': {'a': 1, 'b': 2}, 'companionMounts': {}})
check('mount 34 (ExtraSeats 1): seat 0 boards, a rules seat beyond it keeps the existing own-mount 814', b2.pillion_seats == {'a': 0}
      and b2.c.sent[-1][:3] == ['Mount', tp.S_MOUNT, 0x40000002])
b.c.sent = []
b.r_travel_update({'type': 'travel-update', 'reason': 'combat', 'mounted': 0, 'released': ['a']})
check('travel-update release of a seated passenger: alight_steps reverse', [(x[1], x[2], x[3]) for x in b.c.sent] ==
      [(op, src, payload.hex()) for op, payload, src in fp.alight_steps(b.player, 0x40000001, 0)] + [(tp.S_ACTOR_CONTROL, b.player, tp.ac_dismount_anim().hex())]
      and 'a' not in b.pillion_seats)
b.c.sent = []
b.r_travel_result({'type': 'travel-result', 'ctx': 0, 'op': 'dismount', 'accepted': True, 'released': ['b', 'c', 'd']})
srcs = [(x[0], x[2]) for x in b.c.sent]
check('dismount: owner AC 930 + ACS 915, seated passengers reversed, own-mount companion AC 930', srcs[:2] == [('ActorControl', b.player), ('ActorControlSelf', None)]
      and ('ActorControl', 0x40000004) in srcs and ('Mount', 0x40000002) in srcs and ('Mount', 0x40000003) in srcs and not b.pillion_seats)
check('flight_front extra seats from the exe-read sheet: 151 -> 3, 233 -> 7 (client limit), 1 -> 0', ffl.extra_seats(151) == 3 and ffl.extra_seats(233) == 7 and ffl.extra_seats(1) == 0)

# ================================================================== 6. test aids
env(OF_FLIGHT='1', OF_DIVE='1')
b = bridge(); b.command('flight canfly 1', 'control'); b.command('flight current', 'control'); b.command('dive unlock', 'control'); b.command('flight state', 'control')
check('TESTAID flight canfly / current / dive unlock -> ACS 165, 164, 41 payloads; state -> flight-sync',
      [x[3] for x in b.c.sent] == [fp.acs_set_can_fly(True).hex(), fp.acs_aether_current(2818308, 19, True, True).hex(), fp.acs_unlock_link(340, True).hex()]
      and b.link.msgs[-1] == {'type': 'flight-sync'})
b.command('flight cond47 1', 'control')
check('TESTAID flight cond47 1 -> 792 bit 47', bytes.fromhex(b.c.sent[-1][3])[5] == 0x80)

# ================================================================== 7. Link: flight-state answer reaches request_flight and the connection
env(OF_FLIGHT='1')
s1, s2 = socket.socketpair()
lk = bf.Link.__new__(bf.Link); lk.port = 0; lk.log = lambda x: None; lk.s = s1; lk.lock = threading.Lock(); lk.closed = False
lk.entered = None; lk.ev = threading.Event(); lk.inventory = None; lk.inv_ev = threading.Event(); lk.flight = None; lk.flight_ev = threading.Event()
got = []
class C:
    def on_rules(self, m): got.append(m)
lk.conn = C()
threading.Thread(target=lk._reader, daemon=True).start()
def answer():
    data = s2.recv(4096)
    s2.sendall((json.dumps(dict(fs)) + '\n').encode())
threading.Thread(target=answer, daemon=True).start()
r = lk.request_flight(5)
time.sleep(0.2)
check('Link.request_flight sends flight-sync and returns the flight-state; the zone connection also gets it', r is not None and r['zones'] == [140, 141] and got and got[0]['type'] == 'flight-state')
s1.close(); s2.close()

env()
ok = sum(1 for _, c in res if c)
print('E17 flight checks %d/%d' % (ok, len(res)))
sys.exit(0 if ok == len(res) else 1)
