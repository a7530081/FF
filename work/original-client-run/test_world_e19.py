"""E19 world tasks 1-6 engineering checks (no client, no rules host, no sockets): weather, mount unlock list, mount speed gate, trait quests, flight default,
Sprint refusal. Engineering checks only: what the client does with these packets is the live measurement listed in the report.
Run: python -B test_world_e19.py"""
import argparse, json, os, struct, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
for k in ('OF_FLIGHT', 'OF_DIVE', 'OF_PILLION', 'OF_FLIGHT_TEST_ZONES', 'OF_WEATHER', 'OF_MOUNT_LIST', 'OF_TRAIT_QUESTS', 'OF_MOUNT_SPEED_LINK',
          'OF_MOUNT_SPEED', 'OF_CLASSINFO_REFRESH', 'OF_TEST_503_EXTRA', 'OF_EVENTS', 'OF_NPC_SPAWN'):
    os.environ.pop(k, None)
import inventory_flow as flow  # noqa: E402
import bridge_front as bf  # noqa: E402
import zone_c as zc  # noqa: E402
import travel_flow as tfl  # noqa: E402
import travel_packets as tp  # noqa: E402
import level_packets as lp  # noqa: E402
import flight_front as ffl  # noqa: E402
import weather_front as wf  # noqa: E402
import event_packets as ep  # noqa: E402
import e3_exp as e3  # noqa: E402

res = []
def check(n, c): res.append((n, bool(c))); print(('PASS ' if c else 'FAIL ') + n)


class Conn:
    def __init__(self, level=1):
        self.sent = []; self.zs = argparse.Namespace(chara={'level': level, 'hp': 1000, 'pos': (0.0, 0.0, 0.0), 'rot': 0.0})
    def ipc(self, name, payload, opcode=None, src=None):
        self.sent.append((name, opcode, payload))


class Link:
    def __init__(self): self.msgs = []; self.conn = None
    def send(self, **m): self.msgs.append(m)


def bridge(territory=141, char_class=25, level=70):
    b = object.__new__(bf.BridgeConn)
    b.c = Conn(level); b.lock = threading.RLock(); b.logs = []; b.L = b.logs.append
    b.link = Link(); b.link.conn = b
    b.a = argparse.Namespace(char_class=char_class, territory=territory, weather=2, e3_party='none')
    b.inv_pending = {}; b.inv_alloc = flow.CtxAllocator(); b.evflow = None; b.evmirror = None
    b.in_world = True; b.zoning = False; b.actors = {}; b.party_ids = []; b.player = 0x10000005
    b.pending = []; b.status_lists = {}; b.status_sent = {}; b.player_mp = 10000
    return b


def acs(payload):
    return struct.unpack_from('<HxxIIIIII', payload)


# ================================================================== 1. weather
sys.path.insert(0, os.path.normpath(os.path.join(HERE, '..', 'e19', 're-world')))
import weather_calc as wc  # noqa: E402  (the e19 port, its own 19-territory table)
times = [1.70e9 + i * 7919.3 for i in range(300)]
check('weather: same draw as work/e19/re-world/weather_calc.py (19 territories x 300 times)',
      all(tuple(wf.weather_for(int(t), u)) == wc.weather_for(int(t), u) for t in wc.RATES if not t.startswith('_') and wc.RATES[t] for u in times))
check('weather: table covers every TerritoryType with a WeatherRate (>= 500 rows, source fingerprints kept)',
      len(wf.table()['territories']) >= 500 and wf.table()['source']['WeatherRate'][0]['sha256'])
check('weather: period = 1400 s = 8 ET hours (unix // 175 hours), weather constant inside a period',
      wf.period_start(1400 * 1000 + 5) == 1400 * 1000 and wf.next_boundary(1400 * 1000 + 5) == 1400 * 1001 and
      all(wf.weather_for(141, 1400 * 1234567 + d) == wf.weather_for(141, 1400 * 1234567) for d in (0, 1, 700, 1399)))
check('weather: Eorzea time from unix (IPC header time.time(), lobby_b.build_ipc +0xc) = unix*144/7',
      tp.eorzea_time(175 * 24 * 3 + 175 * 5)[0] == 5 and struct.unpack_from('<I', __import__('lobby_b').build_ipc(1, b''), 12)[0] - int(time.time()) in (0, 1, -1))
check('weather: unknown territory -> the fixed --weather byte', wf.zone_weather(999999, 2) [0] == 2)
os.environ['OF_WEATHER'] = '0'
check('weather: OF_WEATHER=0 -> the fixed --weather byte', wf.zone_weather(141, 2) == (2, 'fixed --weather (OF_WEATHER=0)'))
os.environ.pop('OF_WEATHER')
check('weather: 233 payload = travel_packets.p_weather_change (u8 weather, u8 flags, f32 20 s)', wf.p_weather_change(7) == tp.p_weather_change(7, 20.0))

# login burst: InitZone weather byte from the table at the injected time
T0 = 1400 * 1285000 + 300
wf.clock = lambda: T0


class FakeZS:
    def __init__(self, a, chara): self.a = a; self.chara = chara; self.overrides = {}; self.stop = threading.Event()
    def opcode(self, name): return zc.OPS[name][0]


class FakeE3:
    def before_burst(self): pass
    def after_initzone(self): pass
    def set_inventory(self, inv): pass


class FakeLink:
    def __init__(self, travel=None, flight=None): self.travel = travel; self.flight = flight; self.asked = []
    def request_inventory(self, t=30): return None
    def request_flight(self, t=10): self.asked.append('flight'); return self.flight
    def request_travel(self, t=10, *, receiver=None): self.asked.append('travel'); self.receiver = receiver; return self.travel


def chara():
    import lobby_b as lb
    cz = lb.DEFAULT_CUSTOMIZE
    return dict(name='T', content_id=1, actor_id=0x10000005, world_id=4033, class_id=25, exp_index=5, level=50, race=cz[0], tribe=cz[4], gender=cz[1],
                customize=cz, hp=1000, mp=10000, pos=(1.0, 2.0, 3.0), rot=0.0, gear=False, unlock_links=(1, 4))


def burst(territory=141, link=None):
    z = object.__new__(zc.ZoneConn)
    a = argparse.Namespace(skip=set(), territory=territory, weather=2, initzone_flags=zc.INITZONE_FLAG_LOGIN, bridge=1, spawn_timeout=0, finish_opcodes={866})
    z.zs = FakeZS(a, chara()); z.a = a; z.stage = 'init_sent'; z.actor = 0x10000005; z.e3 = FakeE3(); z.kind = 'zone'; z.n = 1
    out = []; z.ipc = lambda name, payload, opcode=None, src=None: out.append((name, payload)); z.send = lambda segs, what: None; z.L = lambda s: None
    old = bf.LINK; bf.LINK = link or FakeLink()
    try:
        z.burst_a('test')
    finally:
        bf.LINK = old
    return dict(out), z


out, z = burst(141)
want = wf.weather_for(141, T0)[0]
check('weather: login InitZone @0x10 = WeatherRate draw for 141 at the login time (%d)' % want, out['InitZone'][0x10] == want and z.e3.weather_sent == (141, want))
os.environ['OF_WEATHER'] = '0'
out0, _ = burst(141)
os.environ.pop('OF_WEATHER')
check('weather: OF_WEATHER=0 login InitZone @0x10 = --weather 2', out0['InitZone'][0x10] == 2)

# timer: fires after the boundary, sends 233 only when the weather changed; cancelled by zone change / close
b = bridge(141); b.weather_sent = (141, want)
check('weather: after_spawn check sends nothing when the InitZone weather is still current', not b._weather_send_if_changed('t') and not b.c.sent)
# move the clock to the first later period whose weather differs
T1 = next(T0 + k * 1400 for k in range(1, 200) if wf.weather_for(141, T0 + k * 1400)[0] != want)
wf.clock = lambda: T1 + 1
check('weather: timer callback after a boundary -> 233 {new weather} and log WEATHER', b._weather_fire() is True and b.c.sent and b.c.sent[-1][1] == 233
      and b.c.sent[-1][2][0] == wf.weather_for(141, T1)[0] and any(l.startswith('WEATHER 233') for l in b.logs))
n = len(b.c.sent)
check('weather: same period again -> no 233, logged unchanged', b._weather_fire() is True and len(b.c.sent) == n and any('unchanged' in l for l in b.logs))
b.zoning = True
check('weather: timer callback while zoning stops the timer (after_spawn re-arms)', b._weather_fire() is False)
b.zoning = False; b.in_duty_zone = True
check('weather: never a 233 inside a duty instance', not b._weather_send_if_changed('t', force=True))
b.in_duty_zone = False
fired = []
wf.clock = lambda: T0
t = wf.Timer(lambda: fired.append(1), b.L)
d = t.arm('t')
check('weather: Timer arms a daemon timer just after the next boundary', abs(d - (wf.next_boundary(T0) - T0 + 1.0)) < 1e-6 and t.t.daemon)
t.cancel()
check('weather: Timer.cancel stops it (generation token)', t.t is None and not fired)
b.weather_timer = wf.Timer(lambda: True, b.L); b.weather_timer.arm('x'); b._weather_cancel('disconnect')
check('weather: _weather_cancel cancels the connection timer', b.weather_timer.t is None)
b.command('weather 5 3', 'control')
check('weather TEST AID: "weather 5 3" -> 233 {5, 0, 3.0}', b.c.sent[-1][1] == 233 and b.c.sent[-1][2] == tp.p_weather_change(5, 3.0))

# zone change InitZone weather + duty untouched
b = bridge(141); b.a.weather = 2; b.c.zs.chara.update(pos=(0, 0, 0))
b.clear_party_rows = lambda: None
b.c.stage = 'spawned'
wf.clock = lambda: T0
b.zone_change({'territory': 140, 'x': 1.0, 'y': 2.0, 'z': 3.0, 'rot': 0.0})
iz = [p for n_, o, p in b.c.sent if n_ == 'InitZone'][0]
check('weather: zone change InitZone @0x10 = draw for the destination 140', iz[0x10] == wf.weather_for(140, T0)[0] and b.weather_sent == (140, iz[0x10]))
b = bridge(141); b.clear_party_rows = lambda: None; b.c.zs.chara.update(pos=(0, 0, 0))
duty_iz = bytes(112)
b.zone_change({'territory': 1036, 'x': 1.0, 'y': 2.0, 'z': 3.0, 'rot': 0.0, '_initZone': duty_iz})
check('weather: a duty InitZone (_initZone) is sent unchanged', [p for n_, o, p in b.c.sent if n_ == 'InitZone'][0] == duty_iz and b.weather_sent is None)

# Exercise the actual zone reset and list publisher with a synthetic ally.
def party_bridge(mode):
    b = bridge(1036)
    b.a.e3_party = mode
    b.a.e3_helper_dataid = 1
    b.in_duty_zone = True
    b.rules_player = 'p'
    b.player_hp_max = 1000
    b.player_mp_max = 10000
    b.c.zs.chara.update(name='test', content_id=1, class_id=25, world_id=1)
    b.actors['a'] = dict(rid='a', kind='ally', index=1, id=0x40000101, name='ally', hp=100,
                         hp_max=100, mp=100, mp_max=100, level=18)
    b.r_party(dict(members=[dict(id='a')]))
    return b


def party_lists(b):
    return [p for n, _, p in b.c.sent if n == 'PartyList']


for mode in ('off', 'helpers', 'partylist', 'both'):
    b = party_bridge(mode)
    b.c.sent.clear()
    b._apply_hp(dict(id='a', hp=70))
    check('HP refresh respects party display '+mode, len(party_lists(b)) == int(mode in ('partylist','both')))

for early in (False, True):
    b = party_bridge('partylist')
    b.c.sent.clear()
    if early:
        b.r_party(dict(members=[]))
    b.zone_change(dict(territory=141, x=1., y=2., z=3., rot=0.))
    check('party cleared before return '+str(early), party_lists(b)==[bytes(3672)] and not b.party_ids)
    b._finish_zone_level()
    b.a.e3_load = set()
    b.spawn_t = None
    b.ready_sent = False
    b._player_status = lambda **kw: None
    b._send_stats = lambda why: None
    for _ in range(2):
        b.on_client_ipc(e3.C_TRIGGER, struct.pack('<H', e3.TRIGGER_FINISH_ZONING)+bytes(30))
    check('ready sent once on return '+str(early), b.link.msgs.count(dict(type='ready')) == 1)
    check('party reset once after return '+str(early), party_lists(b)==[bytes(3672)]*2)

for kind in ('reselected', 'new-party', 'new-zone', 'disconnect', 'field', 'another-duty'):
    b = party_bridge('partylist')
    if kind=='field':
        b.in_duty_zone=False
    b.zone_change(dict(territory=141, x=1., y=2., z=3., rot=0.,
                       _initZone=bytes(112) if kind=='another-duty' else None))
    b._finish_zone_level()
    if kind=='reselected': b.rules_player='other'
    if kind=='new-party': b.party_ids=['replacement']
    if kind=='new-zone': b.zone_change(dict(territory=140, x=1., y=2., z=3., rot=0.))
    if kind=='disconnect': b.link.conn=None
    b.c.sent.clear()
    b._finish_party_return()
    check('skip stale duty reset '+kind, not party_lists(b))

# Simulate a callback that was already queued when its timer was cancelled.
b = bridge()
b._arm_ready()
old = b._ready_timer
b.zone_change(dict(territory=140, x=1., y=2., z=3., rot=0.))
check('zoning cancels old fallback', old.finished.is_set())
b._finish_zone_level()
b._arm_ready()
current = b._ready_timer
old.function()
check('old fallback cannot start the next zone', not b.ready_sent and b._ready_timer is current and not b.link.msgs)
current.function()
b._send_ready('duplicate')
check('current fallback sends ready only once', current.finished.is_set() and b.link.msgs==[dict(type='ready')])

# ================================================================== 2. mount unlock list
tstate = {'type': 'travel-state', 'mounts': [1, 45], 'mountOrders': [0, 38]}
login_link = FakeLink(travel=tstate)
login_link.entered = {'characterId': 'synthetic'}
out, z = burst(141, login_link)
check('travel: login snapshot belongs to the selection that requested it',
      login_link.receiver is z.e3 and login_link.asked.count('travel') == 1)
ps = out['PlayerSetup']
check('mounts: login PlayerSetup 0x2cc bit = Mount.Order for the rules mountOrders (0, 38)',
      tp.ps_mount_unlocked(ps, 0) and tp.ps_mount_unlocked(ps, 38) and sum(bin(x).count('1') for x in ps[0x2cc:0x2cc + 41]) == 2)
os.environ['OF_MOUNT_LIST'] = '0'
lk = FakeLink(travel=tstate); out0, _ = burst(141, lk)
os.environ.pop('OF_MOUNT_LIST')
check('mounts: OF_MOUNT_LIST=0 -> no travel-sync, no mount bits', 'travel' not in lk.asked and not any(out0['PlayerSetup'][0x2cc:0x2cc + 41]))
check('mounts: PlayerSetup otherwise identical (only the mount bytes differ)', [i for i in range(len(ps)) if ps[i] != out0['PlayerSetup'][i]] == [0x2cc, 0x2cc + 4])
b = bridge(141)
b.r_travel_result({'type': 'travel-result', 'ctx': 0, 'op': 'unlock-mount', 'accepted': True, 'code': 1, 'order': 38, 'unlockedMount': 45, 'mounted': 0})
check('mounts: accepted unlock-mount -> ACS 522 cat 903 {Order 38, 1, row 45}', len(b.c.sent) == 1 and b.c.sent[0][1] == 522 and acs(b.c.sent[0][2])[:4] == (903, 38, 1, 45))
b = bridge(141)
b.r_travel_result({'type': 'travel-result', 'ctx': 0, 'op': 'unlock-mount', 'accepted': False, 'reason': 'mount-unknown', 'order': -1, 'unlockedMount': 0})
check('mounts: refused unlock-mount -> nothing sent', not b.c.sent)
check('mounts: ACS 903 shares dispatcher 0xa73d80 with AC 921: sent as ACS 522 (travel_flow.mount_unlock_steps)', tfl.mount_unlock_steps(1, 4)[0].opcode == tp.S_ACTOR_CONTROL_SELF)

# ================================================================== 3. mount speed
steps = tfl.board_steps(1, 2, 1) + [tfl.Step(*s) for s in ffl.pillion_board(1, 2, 0, 151)] + tfl.alight_steps(2)
check('mount speed: no pillion / board / alight step carries category 928 (the mount speed setter)',
      all(struct.unpack_from('<H', s.payload, 0)[0] != 928 for s in steps) and not hasattr(tfl, 'AC_PILLION_PASSENGER') and tfl.AC_MOUNT_SPEED == 928)
g = lp.mount_speed_gate(141)
check('mount speed: TC MountSpeed 141 -> row 12 {quest 66260, link 349}; 140 -> link 348; 148 -> link 344; 130 -> none',
      (g['row'], g['quest'], g['link']) == (12, 66260, 349) and lp.mount_speed_gate(140)['link'] == 348 and lp.mount_speed_gate(148)['link'] == 344 and lp.mount_speed_gate(130) is None)
b = bridge(141)
b._world_gates({'completed': [66260], 'level': 70})
links = sorted(acs(p)[1] for n_, o, p in b.c.sent if n_ == 'ActorControlSelf' and acs(p)[0] == 41)
check('mount speed: quest 66260 complete -> ACS 41 UnlockLink for its MountSpeed rows (344, 345, 348, 349, 353, 354), tier MET in 141',
      links == [344, 345, 348, 349, 353, 354] and any('-> tier MET' in l for l in b.logs) and not any(acs(p)[0] == 928 for n_, o, p in b.c.sent))
n = len(b.c.sent); b._world_gates({'completed': [66260], 'level': 70})
check('mount speed: links are sent once per connection', len(b.c.sent) == n)
b = bridge(141); b._world_gates({'completed': [], 'level': 70})
check('mount speed: quest not complete -> no ACS 41, tier not met', not b.c.sent and any('not met' in l for l in b.logs))
os.environ['OF_MOUNT_SPEED'] = '12'
b = bridge(141); b._world_gates({'completed': [66260], 'level': 70})
sp = [acs(p)[1] for n_, o, p in b.c.sent if acs(p)[0] == 928]
b.a.territory = 130; b._world_gates({'completed': [66260], 'level': 70})
sp2 = [acs(p)[1] for n_, o, p in b.c.sent if acs(p)[0] == 928]
check('mount speed: OF_MOUNT_SPEED=12 -> ACS 928 {12} in 141 (tier met), {0} in 130 (no tier)', sp == [12] and sp2 == [12, 0])
os.environ.pop('OF_MOUNT_SPEED')
os.environ['OF_MOUNT_SPEED_LINK'] = '0'
b = bridge(141); b._world_gates({'completed': [66260], 'level': 70})
check('mount speed: OF_MOUNT_SPEED_LINK=0 -> no ACS 41', not b.c.sent)
os.environ.pop('OF_MOUNT_SPEED_LINK')

# ================================================================== 4. trait quests
check('traits: TC Trait.Quest rows for BLM (ClassJob 25): 66612 Lv45, 67217 Lv56, 68128 Lv70; none below 0x10000 in the sheet',
      lp.trait_quests([25, 7], 70) == [66612, 67217, 68128] and lp.trait_quests([25, 7], 55) == [66612] and lp.trait_quests([7], 100) == []
      and all(t['quest'] >= 0x10000 for t in lp.unlock_gates()['traits']) and len(lp.unlock_gates()['traits']) == 54)
b = bridge(141, char_class=25, level=60); b._world_gates({'completed': [], 'level': 60})
p503 = b._patch_503(bytes(816))
check('traits: BLM Lv60 -> 503 bits 66612 and 67217 (not 68128), packet only', ep.test_bit(p503, 66612 - 0x10000) and ep.test_bit(p503, 67217 - 0x10000)
      and not ep.test_bit(p503, 68128 - 0x10000) and sum(bin(x).count('1') for x in p503) == 2)
os.environ['OF_TRAIT_QUESTS'] = '0'
b2 = bridge(141, char_class=25, level=60); b2._world_gates({'completed': [], 'level': 60})
check('traits: OF_TRAIT_QUESTS=0 -> 503 unchanged', b2._patch_503(bytes(816)) == bytes(816))
os.environ.pop('OF_TRAIT_QUESTS')
import event_flow as evf  # noqa: E402
b.c.sent.clear()
b._events_apply(evf.Step(packets=[('QuestCompleteList', 503, bytes(816))]))
check('traits: a 503 sent by the event flow is patched too', ep.test_bit(b.c.sent[0][2], 67217 - 0x10000))
# level-up crossing Lv70 -> quest-sync
b.c.sent.clear(); b.link.msgs.clear(); b._events_on = lambda: True
b.trait_quests = []; b.r_level({'level': 45, 'oldLevel': 44, 'exp': 0, 'expToNext': 100, 'jobId': 'BLM'})
check('traits: a level-up crossing Trait 171 (Lv45, quest 66612) asks quest-sync', {'type': 'quest-sync'} in b.link.msgs)
b.link.msgs.clear(); b.trait_quests = lp.trait_quests([25, 7], 46)
b.r_level({'level': 46, 'oldLevel': 45, 'exp': 0, 'expToNext': 100, 'jobId': 'BLM'})
check('traits: a level-up crossing no trait quest asks nothing', not b.link.msgs)
# refresh: the second quest-state of a zone-in resends UpdateClassInfo with the client's own EXP
b = bridge(140, char_class=25, level=60); b.quest_states = 0; b.client_exp = (60, 1234)
os.environ['OF_EVENTS'] = '1'
b.r_quest_state({'type': 'quest-state', 'active': [], 'completed': [], 'attuned': [], 'level': 60, 'job': 'BLM', 'jobId': 25})
first = [n_ for n_, o, p in b.c.sent]
b.c.sent.clear()
b.r_quest_state({'type': 'quest-state', 'active': [], 'completed': [65564], 'attuned': [], 'level': 60, 'job': 'BLM', 'jobId': 25})
uci = [p for n_, o, p in b.c.sent if n_ == 'UpdateClassInfo']
check('classinfo: zone-in quest-state sends 503 without UpdateClassInfo; the next (questgrant / completion) resends UpdateClassInfo after the 503',
      'QuestCompleteList' in first and 'UpdateClassInfo' not in first and len(uci) == 1 and uci[0] == lp.update_class_info(25, 60, 1234)
      and [n_ for n_, o, p in b.c.sent].index('UpdateClassInfo') > [n_ for n_, o, p in b.c.sent].index('QuestCompleteList'))
q503 = [p for n_, o, p in b.c.sent if n_ == 'QuestCompleteList'][0]
check('traits: the quest-sync 503 carries the real completed quest and the trait quests', ep.test_bit(q503, 65564 - 0x10000) and ep.test_bit(q503, 66612 - 0x10000))

# ================================================================== 5. flight default on
check('flight: OF_FLIGHT unset = on, =0 off; dive / pillion stay opt-in', ffl.on('OF_FLIGHT') and not ffl.on('OF_DIVE') and not ffl.on('OF_PILLION'))
fs = {'type': 'flight-state', 'zones': [141], 'sets': [], 'flyQuests': [66060]}
lk = FakeLink(flight=fs); out, z = burst(141, lk)
check('flight: default login asks flight-state and sets InitZone flag 0x10 in a rules-open zone', 'flight' in lk.asked and struct.unpack_from('<H', out['InitZone'], 0x12)[0] & 0x10)
lk = FakeLink(flight=fs); out, z = burst(140, lk)
check('flight: a zone the rules have not opened stays closed', not struct.unpack_from('<H', out['InitZone'], 0x12)[0] & 0x10)
os.environ['OF_FLIGHT'] = '0'
lk = FakeLink(flight=fs); out, z = burst(141, lk)
os.environ.pop('OF_FLIGHT')
check('flight: OF_FLIGHT=0 -> no request, no flag', 'flight' not in lk.asked and not struct.unpack_from('<H', out['InitZone'], 0x12)[0] & 0x10)
src = open(os.path.join(HERE, '..', '..', 'src', 'Reimagined.OriginalFront', 'Program.cs'), encoding='utf-8').read()
check('flight: the rules host attaches the flight data unless OF_FLIGHT=0 (Program.cs)', 'GetEnvironmentVariable("OF_FLIGHT") != "0"' in src)

# ================================================================== 6. Sprint refusal
b = bridge(141); b.global_seq = 0
b.r_sprint_result({'type': 'sprint-result', 'seq': 32, 'accepted': False, 'reason': 'recast 58.0 s'})
check('sprint: refusal -> ACS 700 {0, type 1, action 3, 0, 0, seq} (MEASURED 0xa7b8f3 layout, same as every refused 473)',
      len(b.c.sent) == 1 and acs(b.c.sent[0][2]) == (700, 0, 1, 3, 0, 0, 32))

from unittest.mock import patch
for mode in ('0', '1'):
    b = bridge()
    b.rules_player = 'p'
    b._player_status = lambda **kw: None
    for sid in (43, 44):
        rows = [dict(statusId=sid, seconds=99, source='p'), dict(statusId=48, seconds=300, source='p')]
        with patch.dict(os.environ, OF_WEAKNESS_CLOCK=mode), patch.object(time, 'monotonic', return_value=10) as clock:
            b.r_status(dict(id='p', statuses=rows))
            clock.return_value = 30
            check('weakness resend %s/%s' % (mode, sid),
                  [r[2] for r in b._status_entries('p')] == [79 if mode == '1' else 99, 300])
            clock.return_value = 109
            check('weakness expiry %s/%s' % (mode, sid),
                  [r[0] for r in b._status_entries('p')] == ([48] if mode == '1' else [sid, 48])
                  and '_weak_deadline' not in rows[0])

with patch.dict(os.environ, OF_ZONE_LEVEL='1', OF_ZONE_RESCUE_GUARD='1', OF_TRAIT_QUESTS='0'):
    b = bridge(level=7)
    b.rules_player = 'one'
    b.zoning, b.in_world = True, False
    b._zoneline_arm((2377064, (88, 4, -102)))
    check('late exit cannot arm a second rescue', not getattr(b, 'zj_timer', None))
    def level(old, new, xp=0):
        b.on_rules(dict(type='level', oldLevel=old, level=new, exp=xp, expToNext=100))
    level(7, 10)
    check('before spawn: level updated, no outbound message', b.c.zs.chara['level'] == 10 and not b.c.sent)
    b._finish_zone_level()
    n = len(b.c.sent)
    b._finish_zone_level()
    check('one flush on spawn even when repeated', n > 0 and len(b.c.sent) == n and b.client_exp[0] == 10)
    level(10, 21)
    check('normal delivery remains immediate', b.c.zs.chara['level'] == 21 and len(b.c.sent) > n)
    b.zoning = True
    level(21, 21, 23)
    b._finish_zone_level()
    check('same-level experience retained', b.client_exp[1] > 0)
    b.zoning = True
    level(21, 22)
    b.rules_player = 'two'
    n = len(b.c.sent)
    b._finish_zone_level()
    check('no held packets cross characters', len(b.c.sent) == n)

import chara_lobby as cl
def fresh():
    store = object.__new__(cl.CharaStore)
    store.lock = threading.RLock()
    store.d = dict(nextContentId=hex(cl.FIRST_CONTENT_ID), nextActorId=hex(cl.FIRST_ACTOR_ID),
                   characters=[], deleted=[dict(contentId=hex(cl.FIRST_CONTENT_ID + 1))])
    store.save = lambda: None
    return store

def make(store):
    mk = dict(race=1, tribe=1, gender=0, customize=[], voice=1, birth_month=1, birth_day=1, guardian=1, class_job=1)
    return int(store.create('test', 1, 'local', mk, '')['contentId'], 16)

with patch.dict(os.environ, OF_UNIQUE_CONTENT_ID='1'), patch('secrets.randbits', side_effect=[3, 7, 7, 8, 9]):
    s = fresh()
    check('avoid deleted, active and independent store reuse in fixture',
          [make(s), make(s), make(fresh())] == [cl.FIRST_CONTENT_ID + i for i in (5, 6, 7)])
with patch.dict(os.environ, OF_UNIQUE_CONTENT_ID='0'):
    check('off uses historical first id', make(fresh()) == cl.FIRST_CONTENT_ID)

wf.clock = time.time
print('\n%d/%d passed' % (sum(1 for _, c in res if c), len(res)))
sys.exit(0 if all(c for _, c in res) else 1)
