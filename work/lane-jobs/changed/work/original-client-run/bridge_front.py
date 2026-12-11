# Original-client route, stage E4: the Python protocol front as a thin translator for the existing .NET rules.
# docs/original-client-play.md. Python 3.12 stdlib only. 127.0.0.1 only.
#
#   zone_c.py --bridge 54996 ...   connects to src/Reimagined.OriginalFront (the .NET host running FieldWorlds/CombatWorld/RunService)
#
# The .NET host is authoritative for monsters (field spawn tables, BNpcName verbatim), companions (recruited on demand), the
# player's automatic rotation, damage, HP and death. This module only maps rules events to TC packets and client packets to
# rules messages. Packet layouts: e3_exp.py (E3, MEASURED/REFERENCE labels there) plus the E4 additions below.
#
# Provenance of the E4 additions (static analysis of the exe copy, 2026-12-06):
#   ActorMove 222 (16 B, MEASURED handler 0xa73120 -> 0xa8ac00 -> 0x16feab0): u16 rot, u16 flags (0x80), u8 speed/10, u8 0,
#     u16 x,y,z (v/32.767 - 1000), u32 0. Segment source = the moving actor.
#   ActorSetPos 937 (24 B, MEASURED 0xa73100 -> 0x8209a0): u16 rot, u8 warp type, u8 flags, u32, f32 xyz, u32.
#   ZoneJump client 527 (24 B, MEASURED sender 0x81f2ed): u32 exit instance id, f32 xyz, i32 -1, u32.
#   SendChatMessage client 674 (1056 B, MEASURED sender 0x1bc6970): u32, u32 actor, f32 xyz, f32 rot, u16 channel @0x18, text @0x1a.
#   CommonSpawn equipment (MEASURED consumer 0x889880): u64 main @0x10, off @0x18, u32[10] gear @0x1fc (id | variant<<16 | dye<<24),
#     customize 26 B @0x252; ModelChara Type 1 (row 0) = human (customize + gear).
#   Party rows (MEASURED 0xe3cfc0, INFERRED conclusion): helper slot 0 gets HUD index 0 (the player's) and is hidden, so slot 0
#     carries the player itself and the allies use slots 1..n.
#   Native cast (E4_CAST_QUEUE patch in launch_mem.py): ActorControlSelf 0x750 (p1 type 1, p2 action, p3 target) fills the
#     client's own action queue; the client then runs UseAction itself and sends ActionRequest 473.
import json, math, os, socket, struct, threading, time

import e3_exp as e3
import level_packets as lp
import gauge_packets as gp
import e5_party_mp as pm
try:   # events lane (work/lane-events/PATCH.md): NPC spawns and quest/shop/aetheryte event flows; the front runs unchanged without event_flow.py
    import event_flow as evf
except ImportError:
    evf = None
import inventory_flow as flow      # items lane (work/lane-items/PATCH.md)
import inventory_packets as ip
try:   # travel lane (work/lane-travel/PATCH.md, merged E14): zone lines, teleport, mount; the front runs without it
    import travel_flow as tfl
    import travel_packets as tpk
except ImportError:
    tfl = tpk = None

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, '..', '..', 'data', 'original-client')
INVALID = e3.INVALID

E4_OPS = {
    'ActorMove':   (222, 16, 'TW slot (MEASURED handler 0xa73120)', 'MEASURED 0x16feab0'),
    'ActorSetPos': (937, 24, 'MEASURED case 0x17c1e8f', 'MEASURED 0x8209a0'),
    # E6 (static analysis, docs/original-client-play.md E6)
    'StatusEffectList': (pm.STATUS_EFFECT_LIST[0], pm.STATUS_EFFECT_LIST[1], 'TW/opcodes-tc-7.3.json (scrambled family)', 'MEASURED handler 0xa71a00'),
}
for _k, _v in gp.GAUGE_OPS.items():       # ActorGauge 987 (16 B, MEASURED handler 0x8b4bd0)
    E4_OPS.setdefault(_k, _v)
C_ZONEJUMP, C_CHAT = 527, 674
CAT_CAST_QUEUE = 0x750
CAT_MOVE_TO = 0x751            # E10 launch_mem E10_AUTOMOVE: p1..p4 = x, y, z, rotation as float bits
CAT_MOVE_STOP = 0x752
# E5: the client's own request follows the queue by 0.1-0.95 s in e5d (it waits for its recast); 2.0 s < one GCD.
QUEUE_FALLBACK_S = 2.0
# E7 queue pacing (static analysis 2026-12-06, work/original-client-study/e7_*.py, MEASURED unless noted):
#  - the client's action queue is ONE slot (ActionManager +0x68..+0x88); our 0x750 stub writes it unconditionally, so a second
#    0x750 before the update consumed the first overwrote it (INFERRED cause of the lost oGCDs in e6e).
#  - the update keeps the entry while the client casts ([AM+0x24]) or is animation-locked ([AM+8]); then 0x8a5de0 drops it
#    SILENTLY when the action's recast group has > 0.5 s left (float 0x1fdbfa8), else UseAction(mode 1) runs once and the slot is
#    cleared whether it succeeds or not.
#  - so: one outstanding 0x750 at a time (released by its 473 or after Q_HOLD_S), and a GCD is only queued when the client's own
#    GCD has <= GCD_EARLY_S left (client GCD start = its 473 for that GCD; recast 2.5 s at haste 100, TC Action Recast100ms 25).
Q_HOLD_S = 1.6
Q_STALE_S = 4.0
CLIENT_GCD_S = 2.5
GCD_EARLY_S = 0.45
CAST_END_MARGIN_S = 0.1       # E7: a player Effect (seq > 0) is held until the client cast end + this (e7d)
READY_FALLBACK_S = 120         # E8: `ready` without a FinishZoning trigger only after this long (was 15 s)
SPAWN_SETTLE_S = 1.5          # E7: no queue send at an actor spawned less than this ago (e7f: refused 「無法指定目標。」; E10 e10b intent 1: 0.6 s was not enough, 1.5 s)
# E7 (MEASURED 0x89ba60 -> 0x89cffc): Thunder's PrimaryCostType 10 / value 3870 = the client needs status 3870 雲砧 (Thunderhead)
# on the player, else UseAction prints LogMessage 572 and sends nothing. The rules track Thunderhead themselves (ActorSnapshot);
# the shown status list keeps 3870 until the client's own request for the queued Thunder arrived.
REQUIRED_STATUS = {144: 3870, 7447: 3870}
STATUS_THUNDERHEAD = 3870
# TC ClassJob rows (THM 7 is SHEET-checked in E1; the others are the standard ClassJob numbering, INFERRED for TC)
CLASSJOB = {'GLA': 1, 'PGL': 2, 'MRD': 3, 'LNC': 4, 'ARC': 5, 'CNJ': 6, 'THM': 7, 'PLD': 19, 'MNK': 20, 'WAR': 21, 'DRG': 22,
            'BRD': 23, 'WHM': 24, 'BLM': 25, 'ACN': 26, 'SMN': 27, 'SCH': 28, 'ROG': 29, 'NIN': 30,
            # lane-jobs: SMN/SCH/NIN were missing, so CLASSJOB.get(job, 0) sent class 0 (no party-list icon) for them;
            # ids from the TC ClassJob catalogue (data/original-client/catalogue/job-quests.json)
            'MCH': 31, 'DRK': 32, 'AST': 33, 'SAM': 34, 'RDM': 35, 'BLU': 36, 'GNB': 37, 'DNC': 38, 'RPR': 39, 'SGE': 40,
            'VPR': 41, 'PCT': 42}
# Generic-adventurer looks for recruited companions (data/original-client/appearance-tc.json, ENpcBase rows; the companions are
# project AI adventurers with project pool names, so a generic look is used, labelled, not a story character).
LOOK_BY_JOB = {'GLA': '1010355', 'PLD': '1010355', 'MRD': '1002296', 'WAR': '1002296', 'CNJ': '1010356', 'WHM': '1010356',
               'ARC': '1010357', 'BRD': '1010357', 'THM': '1010358', 'BLM': '1010358'}
# E5 party-row class icon (MEASURED 0xa23bb0/0xe409fb: icon = 62000 + DawnMember[DataId].Column1 or Column0; DawnMember has
# no name or level column used by the row: name = the spawned character's name, level = CommonSpawn+0x76). DataId per base
# class = a DawnMember row whose Column0 is that ClassJob and Column1 0 (local TC sheet): implementation_choice, the row is
# used only for its class byte; no story character is implied (the shown name is the companion's own).
DAWN_ROW_BY_CLASSJOB = {1: 10020, 2: 10049, 3: 10000, 4: 10001, 5: 10047, 6: 10003, 7: 10002}
BASE_CLASS = {19: 1, 20: 2, 21: 3, 22: 4, 23: 5, 24: 6, 25: 7, 27: 26, 28: 26, 30: 29}   # lane-jobs: + SMN SCH NIN
# E5 ally nameplate/row name (MEASURED spawn init 0x889d69): BattleNpc subkind 3 with bnpc_name 0 copies the spawn's own name
# string (CommonSpawn+0x232); subkind 9 always reads BNpcName[bnpc_name] (row 0 = empty -> the nameless e4 rows).
ALLY_SUBKIND_NAMED = 3
GEAR_SLOTS = ('Head', 'Body', 'Hands', 'Legs', 'Feet', 'Ears', 'Neck', 'Wrists', 'RightRing', 'LeftRing')
# THM Lv1 start (appearance-tc.json thmStart: ClassJob 7 starting weapon Item 2055 風化咒杖; Race 1 male RSE* Items 2983/3520/3296/3750)
PLAYER_MAIN = 38655689605           # Item 2055 ModelMain (901, base 15, variant 9)
PLAYER_GEAR = {'Body': 131156, 'Hands': 131156, 'Legs': 131156, 'Feet': 131156}   # Items 2983/3520/3296/3750 ModelMain (84, v2)


def load_json(name):
    with open(os.path.join(DATA, name), encoding='utf-8') as f:
        return json.load(f)


def gear_u32(entry):
    if not entry:
        return 0
    d = entry.get('decoded') or {}
    return (d.get('id', 0) & 0xFFFF) | ((d.get('variant', 0) & 0xFF) << 16) | ((entry.get('dye', 0) & 0xFF) << 24)


def weapon_u64(entry):
    if not entry:
        return 0
    return (entry.get('raw', 0) & 0xFFFFFFFFFFFF) | ((entry.get('dye', 0) & 0xFF) << 48)


# lane-jobs: per-job weapon and class-specific gear for companions from data/original-client/progression/<CLASS>.json
# (companionLook: real TC item rows; armour u32 packing INFERRED, items.json modelNote). Falls back to the generic look.
JOB_CLASS = {'PLD': 'GLA', 'MNK': 'PGL', 'WAR': 'MRD', 'DRG': 'LNC', 'BRD': 'ARC', 'WHM': 'CNJ', 'BLM': 'THM', 'SMN': 'ACN',
             'SCH': 'ACN', 'NIN': 'ROG'}
_PROGRESSION = {}


def look_gear(job, level):
    cls = JOB_CLASS.get(job, job)
    if cls not in _PROGRESSION:
        try:
            _PROGRESSION[cls] = load_json(os.path.join('progression', cls + '.json'))
        except (OSError, ValueError):
            _PROGRESSION[cls] = None
    prog = _PROGRESSION[cls]
    looks = prog and (prog['companionLook'].get(job) or prog['companionLook'].get(cls))
    if not looks:
        return None
    bucket = max((b for b in map(int, looks) if b <= max(1, int(level or 1))), default=1)
    return looks[str(bucket)]


def look(job, level=None):
    """(customize26, main, off, gear[10], source label) for a companion job."""
    cands = load_json('appearance-tc.json')['companionCandidates']
    row = LOOK_BY_JOB.get(job, '1002296')
    c = cands[row]; eq = c['equipment']
    main, off = weapon_u64(eq.get('MainHand')), weapon_u64(eq.get('OffHand'))
    gear = [gear_u32(eq.get(s)) for s in GEAR_SLOTS]
    label = 'ENpcBase %s %s (generic adventurer look)' % (row, c['enpcResidentName'])
    g = look_gear(job, level)
    if g and g.get('main'):
        main, off = g['main'] & 0xFFFFFFFFFFFF, (g.get('off') or 0) & 0xFFFFFFFFFFFF      # the job's own weapon; no foreign shield
        gear = [g['gear'].get(s, gear[i]) for i, s in enumerate(GEAR_SLOTS)]
        label += ' + %s weapon/gear (progression companionLook, bucket Lv%s)' % (g['equipAs'], level)
    return (list(c['customize26']), main, off, gear, label)


def dress(common, main=0, off=0, gear=None):
    """Write weapons and gear into a CommonSpawn byte view (MEASURED offsets)."""
    struct.pack_into('<QQ', common, 0x10, main, off)
    for i, g in enumerate((gear or [0] * 10)[:10]):
        struct.pack_into('<I', common, 0x1fc + 4 * i, g)


def p_actor_move(pos, rot, speed=60, flags=0x80):
    return struct.pack('<HHBBHHHI', e3.quant_rot(rot), flags, speed, 0, e3.f2u16(pos[0]), e3.f2u16(pos[1]), e3.f2u16(pos[2]), 0)


def p_actor_set_pos(pos, rot, warp=0):
    return struct.pack('<HBBIfffI', e3.quant_rot(rot), warp, 0, 0, pos[0], pos[1], pos[2], 0)


def effect_heal(amount):
    return struct.pack('<BBBBBBH', 4, 0, 0, 0, 0, 0, min(amount, 0xFFFF))    # KAWARI ActionEffect kind 4 = heal (REFERENCE)


def decode_chat(p):
    if len(p) < 0x1b:
        return None
    ch, = struct.unpack_from('<H', p, 0x18)
    text = p[0x1a:].split(b'\0', 1)[0].decode('utf-8', 'replace')
    return ch, text


def decode_zonejump(p):
    if len(p) < 16:
        return None
    exit_id, x, y, z = struct.unpack_from('<Ifff', p, 0)
    return exit_id, (x, y, z)


# ---------------------------------------------------------------------------------------------------------------- rules link
class Link:
    """One loopback JSON-lines connection to the .NET rules host; messages are dispatched to the active zone connection."""

    def __init__(self, port, log=print, host='127.0.0.1'):
        if host != '127.0.0.1':
            raise ValueError('loopback only')
        self.port, self.log = port, log
        self.s = None; self.lock = threading.Lock(); self.conn = None; self.entered = None; self.ev = threading.Event()
        self.closed = False
        self.inventory = None; self.inv_ev = threading.Event()      # items lane: the last `inv` message

    def request_inventory(self, timeout=30):
        """Items lane: ask the rules host for the whole inventory (the first call of a character seeds its starter gear). Returns the
        `inv` message, or None when the rules host does not answer (the caller then keeps the old empty login)."""
        self.inventory = None; self.inv_ev.clear()
        self.send(type='inv-sync')
        if not self.inv_ev.wait(timeout):
            self.log('RULES sent no inventory within %ss' % timeout)
            return None
        return self.inventory

    def connect(self, timeout=90):
        t0 = time.time()
        while True:
            try:
                s = socket.socket()
                while True:          # an ephemeral source port must not take a port the lobby/zone listeners bind later
                    s.bind(('127.0.0.1', 0))
                    if s.getsockname()[1] not in (54992, 54993, 54994, 54995, 54996, 17431):
                        break
                    s.close(); s = socket.socket()
                s.settimeout(5); s.connect(('127.0.0.1', self.port)); s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1); self.s = s; break
            except OSError:
                if time.time() - t0 > timeout:
                    raise
                time.sleep(0.5)
        self.s.settimeout(None)
        threading.Thread(target=self._reader, daemon=True, name='rules-link').start()
        self.send(type='hello')
        if not self.ev.wait(timeout):
            raise TimeoutError('rules host sent no "entered"')
        return self.entered

    def select(self, timeout=90, **m):
        """Charamake: ask the rules host to attach (or create) the selected character and wait for its new "entered"."""
        prev = self.entered; self.entered = None; self.select_error = None; self.ev.clear()
        self.send(type='select', **m)
        if not self.ev.wait(timeout):
            raise TimeoutError('rules host sent no "entered" after select')
        if self.select_error is not None:
            self.entered = prev                          # the previous character stays active on the rules host
            raise RuntimeError('rules host refused the select: %s' % self.select_error.get('reason'))
        return self.entered

    def send(self, **m):
        data = (json.dumps(m, ensure_ascii=False) + '\n').encode('utf-8')
        with self.lock:
            if self.s and not self.closed:
                try:
                    self.s.sendall(data)
                except OSError as e:
                    self.log('RULES send failed %r' % e)

    def _reader(self):
        buf = b''
        while True:
            try:
                d = self.s.recv(65536)
            except OSError:
                break
            if not d:
                break
            buf += d
            while b'\n' in buf:
                line, buf = buf.split(b'\n', 1)
                if not line.strip():
                    continue
                try:
                    m = json.loads(line)
                except ValueError:
                    self.log('RULES bad line %r' % line[:200]); continue
                if m.get('type') == 'entered' and self.entered is None:
                    self.entered = m; self.ev.set()
                elif m.get('type') == 'inv':                 # items lane: answers request_inventory, never goes to a zone connection
                    self.inventory = m; self.inv_ev.set()
                    continue
                elif m.get('type') == 'select-failed':          # charamake: Link.select raises, the lobby refuses the login
                    self.select_error = m; self.log('RULES select refused %s' % json.dumps(m, ensure_ascii=False)); self.ev.set()
                    continue
                c = self.conn
                if c is not None:
                    try:
                        c.on_rules(m)
                    except Exception:
                        import traceback
                        self.log('RULES HANDLER ERROR %s' % traceback.format_exc().replace('\n', ' | '))
                elif m.get('type') == 'log':
                    self.log('RULES log %s' % m.get('text'))
        self.log('RULES link closed')

    def close(self):
        if self.s and not self.closed:
            self.send(type='bye')
            self.closed = True
            try:
                self.s.close()
            except OSError:
                pass


LINK = None
ELEMENTAL_GAUGE_CLASSES = (7, 25)     # THM, BLM: gauge_packets.actor_gauge_blm refuses any other ClassJob


def start_link(za, log=print):
    """Called by zone_c.main before the lobby starts: connect, take the entry point from the rules."""
    global LINK
    LINK = Link(za.bridge, log)
    m = LINK.connect()
    za.territory = m['territory']
    za.pos = (m['x'], m['y'], m['z'])
    za.rot = m['rot']
    za.hp = max(1, int(m.get('hp') or za.hp))
    za.mp = int(m.get('mp') or za.mp)
    za.char_level = max(1, int(m.get('level') or 1))     # E5: the saved career level drives PlayerSetup/PlayerStats/spawn
    log('RULES entered %s' % json.dumps(m, ensure_ascii=False))
    LINK.request_inventory()        # items lane: seeds the starter gear; zone_c.burst_a asks again for the fresh state
    return m


def select_character(za, z, log=print, hp0=100, mp0=10000):
    """Charamake (docs/original-client-charamake.md): called by zone_c.ZoneServer.select when the lobby's GameLogin picked a record.
    The rules host attaches the record's career (creating it with the class's starter weapon if new) and answers "entered"
    with the entry point, exactly as start_link does for the first character."""
    m = LINK.select(careerId=z['career_id'], name=z['name'], job=z['job'], classJob=z['class_id'],
                    startTerritory=z['start_territory'], startPos=list(z['start_pos']) if z['start_pos'] else None,
                    weaponItem=z.get('weapon_item'))
    za.territory = m['territory']
    za.pos = (m['x'], m['y'], m['z'])
    za.rot = m['rot']
    za.hp = max(1, int(m.get('hp') or hp0))         # town: the rules have no actor (hp 0): defaults, never the previous character's
    za.mp = int(m.get('mp') or mp0)
    za.char_level = max(1, int(m.get('level') or 1))
    log('RULES selected %s' % json.dumps(m, ensure_ascii=False))
    LINK.request_inventory()        # items lane: zone_c.ZoneServer.select dresses the spawn from LINK.inventory['equipped']
    return m


def dress_player(payload):
    """PlayerSpawn (CommonSpawn at +0x20) with the THM Lv1 start gear."""
    b = bytearray(payload)
    common = memoryview(b)[0x20:0x20 + 626]
    gear = [PLAYER_GEAR.get(s, 0) for s in GEAR_SLOTS]
    dress(common, PLAYER_MAIN, 0, gear)
    return bytes(b)


class _SpawnAlloc:
    """events lane: the NPC spawn batch takes spawn indices and entity ids from the same pools as the rules actors (BridgeConn.free / next_id)."""

    def __init__(self, conn):
        self.c = conn

    def take(self):
        c = self.c
        if not c.free:
            return None
        idx = min(c.free); c.free.remove(idx)
        aid = c.next_id; c.next_id += 1
        return idx, aid


# ---------------------------------------------------------------------------------------------------------------- per zone connection
class BridgeConn(e3.E3):
    """Same hook interface as e3_exp.E3 (load packets, ping reply and LOADWAIT are inherited)."""

    def __init__(self, conn):
        super().__init__(conn)
        self.link = LINK
        self.models = {int(k): v for k, v in load_json('bnpc-models.json')['bases'].items()}
        self.actors = {}          # rules id -> dict(id, index, kind, pos, rot, name, job, hp, hp_max)
        self.free = list(range(1, 200))
        self.next_id = 0x40000001
        self.rules_player = (LINK.entered or {}).get('characterId') if LINK else None
        self.player_cast = getattr(self.a, 'bridge_player_cast', 'queue')
        self.pending = []         # auto casts waiting for the client's own 473: dict(action, instance, t, target)
        self.seq_by_instance = {}
        self.manual = {}          # seq -> dict(action, t)
        self.last_pos_sent = 0.0
        self.in_world = False
        self.hate = set()
        self.zoning = False
        self.party_ids = []
        # E7: queue pacing and the client's own timers (taken from its 473s)
        self.qslot = None; self.qwait = []; self.held = []; self.client_gcd_ready = 0.0; self.client_cast_end = 0.0; self.q_timer_at = 0.0
        self.last_client_req = None      # (t, action, gcd) of the previous native request, for the oGCD -> GCD delay log
        # E7: status lists (rules actor id -> [(status_id, seconds, source rules id)])
        self.status_lists = {}; self.status_sent = {}
        self.player_hp_max = None; self.player_mp_max = 10000
        self.shot_last = 0.0; self.shot_count = 0
        self.intent_targets = {}; self.confirm_by_intent = {}      # E8: rules intent id -> client seq (confirm sent, `confirmed` not yet back)
        self.seq0_sent = 0               # E8 item 5: seq-0 player Effects actually sent (counted for the run report)
        self.evflow = None; self.evmirror = None      # events lane: EventFlow / QuestMirror of this connection
        # items lane: client InventoryModify 355 waiting for the rules answer (client ctx -> decoded op), the front's copy of the
        # inventory (set by zone_c.burst_a through set_inventory) and the server-side ctx ids of 596/464 pairs
        self.inv_pending = {}; self.inv_mirror = None; self.inv_alloc = flow.CtxAllocator()

    # ---- hooks from zone_c
    def after_spawn(self):
        super().after_spawn()
        self.in_world = True; self.zoning = False
        if self.inv_mirror is not None:      # items lane: the real item level wins over the E3 --e3-load itemlevel placeholder (ACS 521 p1 1)
            self._inv_send(flow.item_level_packets({'itemLevel': self.inv_mirror.item_level}))
        if self.link:
            self.link.conn = self
            self.link.send(type='sync')      # everything visible is re-sent to this connection
            self._events_start()             # events lane: quest log, then NPC spawns
            # E5: `ready` (rules auto-engage gate) goes out at the client's FinishZoning trigger (see on_client_ipc); e5a showed a
            # cast queued before the load finished got no native request and the fallback chain never recovered. 15 s fallback.
            self.ready_sent = False; self.zone_finished = False
            # E8 (e8c: the client took 46 s to load; the 15 s fallback let the rules fight unseen): fallback 120 s
            threading.Timer(READY_FALLBACK_S, self._send_ready, args=('timeout %d s' % READY_FALLBACK_S,)).start()
        # E6: an empty BLM-family gauge for the local ClassJob (the HUD opens it when the manager's ClassJob equals the player's)
        if getattr(self.a, 'bridge_gauge', 1) and self.a.char_class in ELEMENTAL_GAUGE_CLASSES:   # charamake: other classes have no gauge builder yet
            for name, payload in gp.gauge_init_packets(self.a.char_class, self.c.zs.chara.get('level', 1)):
                self.c.ipc(name, payload)
        self.gauge_key = None
        self.L('BRIDGE in world: rules link %s, player cast mode %s' % ('up' if self.link else 'MISSING', self.player_cast))

    def _send_ready(self, why):
        if self.link and not getattr(self, 'ready_sent', True) and self.link.conn is self:
            self.ready_sent = True
            self.link.send(type='ready')
            self.L('BRIDGE ready -> rules (%s)' % why)

    def close(self):
        if self.link and self.link.conn is self:
            self.link.conn = None
        return super().close()

    def _forward_pos(self, pos, now):
        # E11 (e11-c2): the client reports in pairs ~1 ms apart; the 0.1 s limit dropped the second one (the final stop point of a
        # MoveTo), so the rules later saw the standing client 0.15 m away and took it for a manual walk. A changed position is always
        # forwarded; only repeats of the same point are rate-limited. Compared with the last FORWARDED point: the base handler has
        # already set self.pos to this report, so the first version (comparing with self.pos) never differed (e11-p1).
        if now - self.last_pos_sent >= 0.1 or pos['src'] != 'move' or tuple(pos['pos']) != getattr(self, 'last_pos_fwd', None):
            self.last_pos_sent = now
            self.last_pos_fwd = tuple(pos['pos'])
            self.pos = pos['pos']; self.rot = pos['rot']
            self.link.send(type='pos', x=pos['pos'][0], y=pos['pos'][1], z=pos['pos'][2], rot=pos['rot'])

    def on_client_ipc(self, op, p):
        super().on_client_ipc(op, p)       # load wait, ping reply, POS log (with --e3-move); action decode is overridden below
        self._events_client(op, p)         # events lane: Talk 766, scene returns/yields, teleport trigger
        if op == e3.C_TRIGGER and len(p) >= 2 and struct.unpack_from('<H', p, 0)[0] == e3.TRIGGER_FINISH_ZONING:
            self.zone_finished = True
            self._send_ready('client FinishZoning')
            self._travel_arrived()
        if op == e3.C_TRIGGER:
            self._travel_trigger(p)
        pos = e3.decode_position(op, p)
        if pos and self.link and self.in_world and not self.zoning:
            self._forward_pos(pos, time.time())
        if op == C_ZONEJUMP:
            zj = decode_zonejump(p)
            self.L('ZONEJUMP %s' % (zj,))
            if zj and self.link:
                self.link.send(type='zonejump', exitId=zj[0])
        elif op == C_CHAT:
            ch = decode_chat(p)
            self.L('CHAT %s' % (ch,))
            if ch and self.link:
                text = ch[1].strip().lstrip('!/').lower()
                if text in ('recruit', 'disband', 'auto', 'auto on', 'auto off', 'manual', 'engage') or text.startswith('goto '):
                    self.link.send(type='command', name=text)
                elif text.startswith('questgrant ') and os.environ.get('OF_QUEST_TEST_AID') == '1':     # events lane TEST AID: mark quests completed (no reward)
                    self.link.send(type='quest-grant', quests=[int(x) for x in text.split()[1:] if x.isdigit()])
        elif op == ip.OP_INVENTORY_MODIFY:
            self._on_inventory_modify(p)

    # ---- items lane (docs/original-client-inventory-packets.md; engineering check only, not accepted by the client)
    def set_inventory(self, inv):
        """Called by zone_c.burst_a with the `inv` message sent in the login batches."""
        self.inv_mirror = flow.InventoryMirror(inv)
        self.inv_pending.clear()

    def _inv_send(self, seq):
        for name, opc, payload in seq:
            self.c.ipc(name, payload, opcode=opc)

    def _on_inventory_modify(self, p):
        try:
            op = ip.decode_item_operation(p)
        except ValueError as e:
            self.L('INVENTORY bad 355: %s' % e)
            return
        self.L('INVENTORY 355 %s' % (op,))
        with self.lock:
            if op['kind'] == ip.KIND['ContainerRequest']:      # no pending op exists: answer with the whole container, never an ack
                if self.inv_mirror is not None:
                    self._inv_send(flow.reply_to_container_request(op['src_container'], self.inv_mirror, self.inv_alloc, self.L))
                return
            msg = flow.rules_message(op)
            if msg is None or not self.link or self.inv_mirror is None:
                self._inv_send(flow.reply_without_rules(op, self.L))      # never leave the client's slot locked
                return
            self.inv_pending[op['ctx']] = op
        self.link.send(**msg)

    # ---- events lane (work/lane-events/PATCH.md): NPC spawns, Talk/quest/shop/aetheryte flows. Engineering check only; not accepted by the client yet.
    def _events_on(self):
        return evf is not None and self.link is not None and os.environ.get('OF_EVENTS', '1') != '0'

    def _events_start(self):
        """After PlayerSpawn: ask the rules host for the quest log. The answer (r_quest_state) builds the flow, sends 398/503/820 and spawns the NPCs."""
        self.evflow = None
        if self._events_on():
            self.link.send(type='quest-sync')

    def _events_build(self):
        terr = int(self.a.territory)
        path = os.path.join(DATA, 'npcs', '%d.json' % terr)
        if not os.path.exists(path):
            self.L('EVENTS no NPC placement file for territory %d: no NPC spawn, no event flow' % terr)
            return None
        shops = evf.load_shops(os.path.join(DATA, 'items', 'shops.json'))
        flow = evf.EventFlow(evf.NpcTable.load(path), evf.QuestPlans.load(os.path.join(DATA, 'quests', 'playable.json')), self.evmirror, shops,
                             shop_reply=os.environ.get('OF_SHOP_REPLY', 'play'), log=self.L)
        flow.player_id = getattr(self, 'player', 0) or 0
        self.L('EVENTS flow for territory %d: %d placed NPCs, %d shops' % (terr, len(flow.table.npcs), len(shops)))
        return flow

    def _events_spawn(self):
        f = self.evflow
        # E13 (MEASURED e13-n1/e13-q3): the client places the standing ENpcs of 130 itself (U1) and also accepts kind-3 NpcSpawn (U2), so
        # server spawns duplicate them. Default is now OFF; OF_NPC_SPAWN=1 turns the batch back on (e.g. for NPCs the client does not place).
        if f is None or os.environ.get('OF_NPC_SPAWN', '0') != '1':
            return
        env = os.environ
        sup = tuple(int(x) for x in env.get('OF_NPC_SUPPRESS_BASE', '').split(',') if x.strip().isdigit())
        left = int(env.get('OF_NPC_BUDGET', '60')) - sum(1 for k, _ in f.table.spawned.values() if k == 'npc')    # the budget caps the NPCs of this connection, not each call
        if left <= 0:
            return
        res = evf.spawn_batch(f.table, self.evmirror, _SpawnAlloc(self), plans=f.plans, budget=left,
                              origin=(self.pos[0], self.pos[2]) if self.pos else None,
                              radius=float(env['OF_NPC_RADIUS']) if env.get('OF_NPC_RADIUS') else None,
                              include_aetherytes=env.get('OF_NPC_AETHERYTE') == '1', include_eobjs=env.get('OF_NPC_EOBJ') == '1',
                              suppress_base=sup, decor=env.get('OF_NPC_DECOR') == '1', enpc_event_id=env.get('OF_ENPC_EVENTID') == '1')
        for (name, op, payload), (kind, aid, n) in zip(res.packets, res.spawned):
            self.c.ipc(name, payload, opcode=op, src=aid)
            self.L('SPAWN %s %r base %s instance %s id %#x' % (kind, n.get('name') or n.get('eobjBaseId') or n.get('aetheryteId'), n.get('enpcBaseId', '-'), n['instanceId'], aid))
        for kind, why, n in res.skipped:
            self.L('SPAWN skipped %s %r: %s' % (kind, n.get('name'), why))

    def _events_apply(self, step):
        for name, op, payload in step.packets:
            self.c.ipc(name, payload, opcode=op)
        for r in step.rules:
            self.link.send(**r)
        for n in step.notes:
            self.L('EVENTS %s' % n)
        for t in getattr(step, 'travel', ()):
            # E14 Bug B: aethernet / set home chosen in the aetheryte menu; the event is already finished, the rules move the character
            if self._travel_on():
                t = dict(t); op = t.pop('op')
                self._travel_op(op, 'aetheryte menu', {}, **t)
            else:
                self.L('EVENTS travel request %s dropped: travel lane off' % (t,))
        if step.rules and self.evflow is not None:
            # E14 Bug B safety net: a session that never gets its rules answer is finished after RULES_WAIT_S
            tm = threading.Timer(evf.RULES_WAIT_S + 0.5, self._events_expire); tm.daemon = True; tm.start()

    def _events_expire(self):
        with self.lock:
            if self.evflow is not None and self.in_world and not self.zoning:
                self._events_apply(self.evflow.expire())

    def _events_client(self, op, p):
        """Every client packet passes here; EventFlow.on_client returns None for non-event packets."""
        if self.evflow is None and evf is not None and self.in_world and not self.zoning:
            # E14 Bug B safety net: no flow for this territory (no placement file, OF_EVENTS=0, quest-sync not answered yet): a client event
            # start would otherwise stay unanswered and the player locked. Answer it with start + finish.
            try:
                d = evf.ep.decode_client(op, p)
            except Exception:
                d = None
            if d is not None and (d['kind'] == 'Talk' or d['kind'] in evf.ep.CLIENT_START_KINDS):
                with self.lock:
                    self._events_apply(evf.unhandled_start_step(d, getattr(self, 'player', 0) or 0))
            return
        if self.evflow is None or not self.in_world or self.zoning:
            return
        with self.lock:
            try:
                step = self.evflow.on_client(op, p)
            except Exception:
                import traceback
                self.L('EVENTS client packet %d error %s' % (op, traceback.format_exc().replace('\n', ' | ')))
                return
            if step is not None:
                self._events_apply(step)

    def _events_rules(self, m):
        if self.evflow is None:
            return
        self._events_apply(self.evflow.on_rules(m))
        if m.get('type') in ('quest-result', 'quest-update'):
            self._events_spawn()           # quest-gated NPCs that became visible (NPCs that should vanish are not despawned: gap)
        if m.get('type') == 'quest-result' and m.get('completeFlag') and self.link is not None:
            self.link.send(type='quest-sync')      # experience may have raised the level: refresh the mirror (answer resends 398/503/820)

    def _events_reset(self):
        self.evflow = None                 # zone change: actors are deleted by the caller; the next after_spawn builds a new flow

    def command(self, cmd, why):
        # control file / script: rules commands go to the .NET host; the E3 free-form probes (ac/acs/raw) still work
        if cmd.split()[0] in ('ac', 'acs', 'raw'):
            return super().command(cmd, why)
        if cmd.split()[0] == 'invtest':
            return self._inv_test(cmd)
        if cmd.split()[0] in ('questop', 'questgrant'):
            return self._quest_test(cmd)
        if cmd.split()[0] == 'travel' and len(cmd.split()) >= 2 and cmd.split()[1] in ('teleport', 'mount', 'dismount', 'seat', 'alight', 'state', 'walkto'):
            return self._travel_test(cmd)
        self.L('CMD %s (%s) -> rules' % (cmd, why))
        if self.link:
            self.link.send(type='command', name=cmd)

    # ---- travel lane (E14 merge of work/lane-travel; travel_flow.py builds the packets; rules side TravelHost.cs)
    def _travel_on(self):
        return tfl is not None and self.link is not None and os.environ.get('OF_TRAVEL', '1') != '0'

    def _tsteps(self, steps, why):
        for s in steps:
            self.c.ipc(s.name, s.payload, opcode=s.opcode, src=s.src)
        self.L('TRAVEL %s: sent %s' % (why, [(s.name, s.opcode, len(s.payload), s.payload.hex() if len(s.payload) <= 32 else '', None if s.src is None else '%#x' % s.src)
                                             for s in steps]))

    def _travel_op(self, op, why, meta=None, **kw):
        tr = self.__dict__.setdefault('travel_ctx', {})
        ctx = self.inv_alloc.next()
        tr[ctx] = dict(op=op, why=why, **(meta or {}))
        self.L('TRAVEL -> rules travel-op %s ctx %#x %s (%s)' % (op, ctx, kw, why))
        self.link.send(type='travel-op', ctx=ctx, op=op, **kw)
        return ctx

    def _travel_trigger(self, p):
        """Client 119: CT 202 teleport query (only when the events flow does not answer it), 204 cancel, 101 dismount, 608/609/616."""
        if not self._travel_on() or not self.in_world or self.zoning or len(p) < 2:
            return
        cmd = struct.unpack_from('<H', p, 0)[0]
        if cmd == tpk.CT_TELEPORT_QUERY and self.evflow is not None:
            self.L('TRAVEL CT 202 left to the events flow (ACS 203 + teleport message there)')
            self.travel_query_aeth = tpk.decode_teleport_query(p)['aetheryte']
            return
        m = tfl.client_message(tpk.C_CLIENT_TRIGGER, p)
        if m is None:
            return
        if m['op'] == 'teleport-cancel' and self.__dict__.get('travel_tp_timer') is not None:
            # E14 (e14-t2, MEASURED): after a server-initiated ACS 203 code 0 the client answered CT 204 15 ms later, i.e. its own
            # UseAction(1,5) failed (no teleport started from its own map/teleport window). TESTAID only: commit server-side now.
            self.travel_tp_timer.cancel(); self.travel_tp_timer = None
            # (e14-t3: the query is still pending because this 204 is not forwarded, so a re-query is refused 'teleport-in-progress')
            self.L('TRAVEL TESTAID: client CT 204 after the server-initiated ACS 203 (its UseAction(1,5) failed: 「該技能還沒有學會。」 in '
                   'e14-t2 frame 17); server-side commit of the pending query')
            self._travel_op('teleport-commit', 'TESTAID server-side commit after CT 204 (no client cast)', {}, startedCast=False)
            return
        meta = {}
        if m['op'] == 'teleport-query':
            meta = dict(reply=True, aeth=m['aetheryte']); self.travel_query_aeth = m['aetheryte']
        if m['op'] == 'dismount':
            meta = dict(seq=m['seq'])
        kw = {k: v for k, v in m.items() if k not in ('type', 'ctx', 'op')}
        self._travel_op(m['op'], 'client CT %d' % cmd, meta, **kw)

    def _travel_action(self, op, p):
        """Client 473 for teleport (type 1 id 5), return (id 6) or a mount (type 13): taken out of the combat path. The rules commit after the
        client's own cast (5 s teleport/return, 1 s mount: Action sheet Cast100ms, MEASURED); True when handled here."""
        if not self._travel_on() or op != tpk.C_ACTION_REQUEST:
            return False
        try:
            d = tpk.decode_action_request(p)
        except Exception:
            return False
        kind = tpk.classify_action_request(d)
        if kind not in ('teleport', 'return', 'mount'):
            return False
        self.L('TRAVEL client 473 %s %s' % (kind, d))
        tq = self.__dict__.get('travel_tp_timer')
        if tq is not None:
            tq.cancel(); self.travel_tp_timer = None; self.L('TRAVEL TESTAID teleport fallback cancelled: the client sent its own 473')
        if kind == 'teleport':
            threading.Timer(tfl.CAST_TELEPORT_S, self._travel_later, args=('teleport-commit', 'client 473 teleport + %.1f s cast' % tfl.CAST_TELEPORT_S,
                                                                     dict(aeth=self.__dict__.get('travel_query_aeth', 0)), dict(startedCast=True, seq=d['seq']))).start()
        elif kind == 'return':
            threading.Timer(tfl.CAST_TELEPORT_S, self._travel_later, args=('return', 'client 473 return', {}, dict(commit=True, seq=d['seq']))).start()
        else:
            threading.Timer(tfl.CAST_MOUNT_S, self._travel_later, args=('mount', 'client 473 mount', dict(seq=d['seq']), dict(mount=d['id'], seq=d['seq']))).start()
        return True

    def _travel_later(self, op, why, meta, kw):
        if self.link is None or self.link.conn is not self:
            return
        self._travel_op(op, why, meta, **kw)

    def _travel_actor_ids(self):
        return {rid: a['id'] for rid, a in self.actors.items()}

    def r_travel_result(self, m):
        meta = self.__dict__.setdefault('travel_ctx', {}).pop(m.get('ctx'), {})
        op = m.get('op')
        self.L('TRAVEL result %s accepted=%s reason=%s code=%s territory=%s pos=(%s,%s,%s) mounted=%s passengers=%s companionMounts=%s released=%s notes=%s (%s)' % (
            op, m.get('accepted'), m.get('reason'), m.get('code'), m.get('territory'), m.get('x'), m.get('y'), m.get('z'), m.get('mounted'),
            m.get('passengers'), m.get('companionMounts'), m.get('released'), m.get('notes'), meta.get('why', 'ctx %s' % m.get('ctx'))))
        self.travel_kind = op
        if op == 'teleport-query':
            if meta.get('commit_after') and m.get('accepted'):
                self._travel_op('teleport-commit', 'TESTAID server-side commit (no client cast)', {}, startedCast=False)
                return
            if meta.get('reply'):
                self._tsteps(tfl.teleport_reply_steps(m, meta.get('aeth', 0)), 'teleport-query reply (ACS 203)')
            if meta.get('testaid') and m.get('accepted'):
                # TESTAID fallback: if the client does not start its own cast (473 type 1 id 5) after the server-initiated ACS 203, commit anyway
                self.travel_tp_timer = threading.Timer(8.0, self._travel_later, args=('teleport-commit', 'TESTAID fallback: no client 473 within 8 s',
                                                                                     {}, dict(startedCast=False)))
                self.travel_tp_timer.start()
            return
        if op in ('mount', 'dismount', 'seat', 'alight', 'force-dismount', 'teleport-commit', 'zone-line', 'return', 'aethernet'):
            steps = tfl.result_steps(m, self.player, self._travel_actor_ids(), meta.get('seq', 0))
            if steps:
                self._tsteps(steps, 'result %s' % op)
            if op == 'seat':
                missing = [c for c in list((m.get('passengers') or {}).keys()) + list((m.get('companionMounts') or {}).keys()) if c not in self.actors]
                if missing:
                    self.L('TRAVEL seat: companions without a spawned actor here: %s' % missing)

    def r_travel_state(self, m):
        self.travel_state = m
        self.L('TRAVEL state %s' % {k: m.get(k) for k in ('territory', 'home', 'attuned', 'mounts', 'mountOrders', 'flightZones', 'gil', 'error')})

    def r_travel_update(self, m):
        self.L('TRAVEL update %s' % m)
        steps = []
        for cid in m.get('released', []) or []:
            if cid in self.actors:
                steps += tfl.alight_steps(self.actors[cid]['id'])
        if steps:
            self._tsteps(steps, 'update %s' % m.get('reason'))

    def r_travel_attuned(self, m):
        steps = []
        for a in m.get('ids', []):
            if 0 <= a < 240:
                steps += tfl.attune_steps(a)
        self._tsteps(steps, 'attune (ACS 509) %s' % m.get('ids'))

    def _travel_arrived(self):
        """After the client's CT 201 of a travel zone change: ACS 200 ZoneIn (REFERENCE) and LocationDiscovered for the new map.
        OF_TRAVEL_ZONEIN=0 skips it (the E12/E13 zone change sent nothing here and the client faded in by itself)."""
        kind = self.__dict__.pop('travel_arrival', None)
        if kind is None or not self._travel_on() or os.environ.get('OF_TRAVEL_ZONEIN', '1') == '0':
            return
        maps = self.__dict__.get('travel_maps')
        if maps is None:
            try:
                maps = self.travel_maps = tfl.load_territory_maps()
            except (OSError, ValueError, KeyError):
                maps = self.travel_maps = {}
        self._tsteps(tfl.after_finish_steps(kind, int(self.a.territory), maps), 'arrival after CT 201 (%s)' % kind)

    def _travel_test(self, cmd):
        """E14 TEST AID (labelled, control file only, never acceptance play): front-driven travel ops that a client packet would start.
          travel teleport <aetheryte>   teleport-query as a CT 202 would; ACS 203 to the client; commit after its 473 (fallback 8 s)
          travel mount <mountId>        mount op as a 473 type 13 would; Mount 814 on acceptance
          travel dismount               dismount op as a CT 101 would; AC 930 + ACS 915
          travel seat                   seat every spawned party member (rules SeatCompanions); AC 89/400 (REFERENCE) or companion Mount 814
          travel alight <companionId>
          travel state                  travel-sync (log the rules travel state)
          travel walkto <x> <y> <z>     the client's own MoveTo (ACS 0x751) to a point, e.g. into a zone-line box (4d)
        Other `travel ...` forms go to the rules host (TravelTestAid in Program.cs)."""
        w = cmd.split()
        if not self._travel_on():
            self.L('TRAVELTEST refused: no travel lane or no rules link: %r' % cmd); return
        self.L('TRAVEL TESTAID %s' % cmd)
        if w[1] == 'teleport' and len(w) >= 3:
            self.travel_query_aeth = int(w[2])
            self._travel_op('teleport-query', 'TESTAID', dict(reply=True, aeth=int(w[2]), testaid=True), aetheryte=int(w[2]), ticket=False, sub=0)
        elif w[1] == 'mount' and len(w) >= 3:
            self._travel_op('mount', 'TESTAID', dict(seq=0), mount=int(w[2]), seq=0)
        elif w[1] == 'dismount':
            self._travel_op('dismount', 'TESTAID', dict(seq=0), seq=0, onGround=True)
        elif w[1] == 'seat':
            ids = [x for x in self.party_ids if x in self.actors] if len(w) < 3 else w[2:]
            self._travel_op('seat', 'TESTAID', {}, companions=ids)
        elif w[1] == 'alight' and len(w) >= 3:
            self._travel_op('alight', 'TESTAID', {}, companion=w[2])
        elif w[1] == 'state':
            self.link.send(type='travel-sync')
        elif w[1] == 'walkto' and len(w) >= 5:
            # 4d: the client's own automove (E10 ACS 0x751) to a point, e.g. inside a zone-line box: does the client send 527 itself?
            self.r_moveto(dict(x=float(w[2]), y=float(w[3]), z=float(w[4]), rot=float(w[5]) if len(w) > 5 else 0.0, reason='TESTAID walkto'))

    def _quest_test(self, cmd):
        """E13 TEST AID (labelled, control file only, needs OF_QUEST_TEST_AID=1): 'questop <accept|talk|complete> <questId> <ENpcBase> [choice]'
        sends the same quest-op the Talk flow would send, without a client event (the answer applies 718/419/rewards/820 only; no
        721/EventPlay/177 because no event is open). 'questgrant <ids>' = the events lane quest-grant (completed without reward)."""
        if os.environ.get('OF_QUEST_TEST_AID') != '1' or not self.link:
            self.L('QUESTTEST refused: OF_QUEST_TEST_AID is not 1 or no rules link: %r' % cmd)
            return
        w = cmd.split()
        if w[0] == 'questgrant':
            self.L('QUESTTEST TESTAID %s' % cmd)
            self.link.send(type='quest-grant', quests=[int(x) for x in w[1:] if x.isdigit()])
            return
        try:
            op, qid, npc = w[1], int(w[2]), int(w[3]); choice = int(w[4]) if len(w) > 4 else 0
        except (IndexError, ValueError):
            self.L('QUESTTEST usage: questop <accept|talk|complete> <questId> <ENpcBase> [choice]: %r' % cmd)
            return
        ctx = self.inv_alloc.next()
        self.L('QUESTTEST TESTAID %s ctx %#x' % (cmd, ctx))
        self.link.send(type='quest-op', ctx=ctx, op=op, questId=qid, npc=npc, choice=choice)

    def _inv_test(self, cmd):
        """E13 TEST AID (labelled, control file only, never acceptance play): 'invtest <move|exchange|discard> srcC srcS [dstC dstS]'
        runs a server-side inventory operation through the same rules path as a client 355, answered by reply_to_server_change."""
        w = cmd.split()
        try:
            kind = ip.KIND[{'move': 'Move', 'exchange': 'Exchange', 'discard': 'Discard'}[w[1]]]
            sc, ss = int(w[2]), int(w[3]); dc, ds = (int(w[4]), int(w[5])) if len(w) >= 6 else (0xFFFF, 0xFFFF)
        except (IndexError, KeyError, ValueError):
            self.L('INVTEST usage: invtest <move|exchange|discard> srcC srcS [dstC dstS]: %r' % cmd)
            return
        with self.lock:
            if not self.link or self.inv_mirror is None:
                self.L('INVTEST no rules link or no inventory mirror')
                return
            src = self.inv_mirror.slots.get((sc, ss), {}); dst = self.inv_mirror.slots.get((dc, ds), {})
            op = {'ctx': self.inv_alloc.next(), 'kind': kind, 'kind_name': ip.KIND_NAME.get(kind), 'server_side': True,
                  'src_actor': self.c.actor, 'src_container': sc, 'src_slot': ss, 'src_qty': int(src.get('qty', 0)), 'src_item': int(src.get('item', 0)),
                  'dst_actor': self.c.actor, 'dst_container': dc, 'dst_slot': ds, 'dst_qty': int(dst.get('qty', 0)), 'dst_item': int(dst.get('item', 0))}
            msg = flow.rules_message(op)
            self.inv_pending[op['ctx']] = op
        self.L('INVTEST TESTAID %s -> %s' % (cmd, msg))
        self.link.send(**msg)

    # ---- client action requests (E3.5 decode) validated by the rules
    def on_action(self, op, p):
        if self._travel_action(op, p):
            return
        d = e3.decode_action(op, p)
        self.L('ACTIONREQ op=%d %s' % (op, d))
        if d is None or not self.link:
            return
        now = time.time()
        with self.lock:
            # E7 (e7f 437.556): the client keeps one queue slot and the latest send replaces it, so a 473 answers the NEWEST
            # sent entry with that action (the oldest-first match gave :20's echo to the refused :19)
            for k in range(len(self.pending) - 1, -1, -1):
                pc = self.pending[k]
                if pc['action'] == d['action'] and pc.get('sent') and now - pc['t'] < max(3.0, pc.get('hold', 0) + 0.5):
                    del self.pending[k]
                    if pc.get('intent'):
                        # E8 item 1 (client-timed): the client really starts this action now; the rules start their cast at this
                        # request (range/LOS checked there) and answer with `confirmed` (instance, cast seconds)
                        if self.qslot is pc:
                            self.qslot = None
                        self._client_request(pc, d, now)
                        self.confirm_by_intent[pc['instance']] = d['seq']; self.intent_targets[pc['instance']] = pc['target']
                        self.link.send(type='confirm', seq=d['seq'], actionId=d['action'], target=self.rules_id(d['target']) or pc.get('rules_target'),
                                       intent=pc['instance'], clientT=now)
                        self.L('ACTIONREQ seq=%d is the client request for rules intent %s -> confirm (t=%.3f)' % (d['seq'], pc['instance'], now))
                        return
                    self.seq_by_instance[pc['instance']] = d['seq']
                    self._client_request(pc, d, now)
                    self.L('ACTIONREQ seq=%d is the native echo of rules cast %s' % (d['seq'], pc['instance']))
                    if pc.get('secs', 0) > 0 and getattr(self.a, 'bridge_echo_cast', 1):
                        # REFERENCE (Sapphire/Kawari server behaviour): a hard cast accepted from a request is
                        # answered with ActorCast to everyone in range, the caster included. e4c frames showed the
                        # queued request alone (473 sent, hotbar GCD sweep) without the central bar.
                        self.send('ActorCast', e3.p_actor_cast(d['action'], pc['secs'], pc['target'], self.rot, self.pos), src=self.player)
                    if pc.get('effect'):          # the rules effect already arrived
                        self._player_effect_after_cast(pc["effect"], d["seq"])
                    return
            self.manual[d['seq']] = dict(action=d['action'], t=now)
        target = self.rules_id(d['target'])
        if getattr(self, 'client_timed', False):
            # E8: a request with no queued intent (a late echo or the owner's own key press): the rules take it as the client's own
            # choice at this moment (ConfirmIntent without an intent); answered by the rules' confirmed message
            self.manual.pop(d['seq'], None)
            self.link.send(type='confirm', seq=d['seq'], actionId=d['action'], target=target, intent=None, clientT=now)
            self.L('ACTIONREQ seq=%d has no queued intent: sent to the rules as the client own request (t=%.3f)' % (d['seq'], now))
            return
        self.link.send(type='request', seq=d['seq'], actionId=d['action'], target=target)

    def rules_id(self, actor_id):
        for rid, a in self.actors.items():
            if a['id'] == actor_id:
                return rid
        return None

    def actor_id(self, rid):
        if rid is None:
            return INVALID
        if rid == self.rules_player:
            return self.player
        a = self.actors.get(rid)
        return a['id'] if a else INVALID

    # ---- rules -> client
    def on_rules(self, m):
        t = m.get('type')
        if t in ('entered', 'zone'):
            self.rules_player = m.get('characterId', self.rules_player)
            if t == 'zone':
                self.zone_change(m)
            return
        if t == 'log':
            self.L('RULES %s' % m.get('text')); return
        if t == 'mode':
            self.L('RULES mode auto=%s allies=%s' % (m.get('auto'), m.get('allies'))); return
        if not self.in_world or self.zoning:
            return
        with self.lock:
            getattr(self, 'r_' + t.replace('-', '_'), self.r_unknown)(m)

    def r_inv_result(self, m):
        op = self.inv_pending.pop(m.get('ctx'), None)
        if op is None:
            self.L('INVENTORY result for an unknown ctx %s ignored' % m.get('ctx'))
            return
        if m.get('accepted') and self.inv_mirror is not None:
            self.inv_mirror.apply(m.get('changed', []), m.get('itemLevel'))
        if op.get('server_side'):      # E13 test aid: the client did not request it, so every slot is sent and nothing is acked
            seq = flow.reply_to_server_change(m, class_job=CLASSJOB.get(m.get('job'), self.a.char_class), log=self.L)
            self._inv_send(seq)
            self.L('INVTEST TESTAID result %s %s -> %s' % ('accepted' if m.get('accepted') else 'refused: %s' % m.get('reason'),
                                                         m.get('changed'), [n for n, _, _ in seq]))
            return
        seq = flow.reply_to_result(op, m, player_actor=self.c.actor, ctx_alloc=self.inv_alloc,
                                   class_job=CLASSJOB.get(m.get('job'), self.a.char_class), log=self.L)
        self._inv_send(seq)
        self.L('INVENTORY %s ctx %#x %s -> %s' % (op['kind_name'], op['ctx'], 'accepted' if m.get('accepted') else 'refused: %s' % m.get('reason'),
                                                 [n for n, _, _ in seq]))

    def r_inv_loot(self, m):
        if self.inv_mirror is not None and m.get('accepted', True):
            self.inv_mirror.apply(m.get('changed', []), m.get('itemLevel'))
        seq = flow.loot_packets_from(m, self.L)
        self._inv_send(seq)
        self.L('INVENTORY gain %s drops %s -> %s' % (m.get('source'), m.get('drops'), [n for n, _, _ in seq]))

    def r_inv(self, m):
        self.inv_mirror = flow.InventoryMirror(m)

    def r_quest_state(self, m):
        if not self._events_on():
            return
        if self.evmirror is None:
            self.evmirror = evf.QuestMirror()
        self.evmirror.apply_sync(m)
        if self.evflow is None:
            self.evflow = self._events_build()
            if self.evflow is None:
                return
        for name, op, payload in self.evmirror.login_packets():
            self.c.ipc(name, payload, opcode=op)
        self._events_spawn()

    def r_quest_result(self, m):
        self._events_rules(m)

    def r_quest_update(self, m):
        self._events_rules(m)

    def r_shop_result(self, m):
        self._events_rules(m)

    def r_aetheryte_result(self, m):
        self._events_rules(m)

    def r_unknown(self, m):
        self.L('RULES unhandled %s' % json.dumps(m, ensure_ascii=False)[:300])

    def r_spawn(self, m):
        rid = m['id']
        if rid in self.actors or not self.free:
            return
        # E5: always the lowest free spawn index (e5b: after a few teleports indices passed ~130 and those NpcSpawns never
        # rendered, nor did the allies' party rows; the client-side index limit itself is not measured)
        idx = min(self.free); self.free.remove(idx); aid = self.next_id; self.next_id += 1
        if idx >= 100:
            self.L('SPAWN index %d >= 100 (%d actors shown): may not render' % (idx, len(self.actors)))
        pos = (m['x'], m['y'], m['z']); rot = m.get('rot', 0.0)
        a = dict(rid=rid, id=aid, index=idx, kind=m['kind'], pos=pos, rot=rot, name=m['name'], job=m.get('jobId'), hp=m['hp'], hp_max=m['hpMax'],
                 mp=m.get('mp', 0), mp_max=m.get('mpMax', 0), level=m.get('level', 1), t_spawn=time.time())
        self.actors[rid] = a
        if m['kind'] == 'enemy':
            info = self.models.get(m.get('bnpcBase', 0), {})
            mdl = info.get('modelChara', 0)
            payload = e3.p_npc_spawn(aid, idx, 2, 5, pos, rot, m['name'], m['hpMax'], m.get('level', 1), model_chara=mdl,
                                     bnpc_base=m.get('bnpcBase', 0), bnpc_name=m.get('bnpcName', 0), battalion=4,
                                     aggression=0 if m.get('aggro') == 'passive' else 1,
                                     # E8 item 6: human monsters (ModelChara 0) take their look from TC BNpcBase.BNpcCustomize
                                     customize=info.get('customize26') if mdl == 0 else None)
            b = bytearray(payload); struct.pack_into('<I', b, 0x10 + 0x50, m['hp'])
            if info.get('gear') or info.get('main'):
                # E7: TC BNpcBase.NpcEquip -> NpcEquip models. Demihuman/human models draw their parts from these slots;
                # e7c giants (ModelChara 12, Type 2) without them were invisible and the client refused them as targets.
                dress(memoryview(b)[0x10:0x10 + 626], info.get('main', 0), info.get('off', 0), info.get('gear'))
            payload = bytes(b)
            self.send('NpcSpawn', payload, src=aid)
            self.L('SPAWN enemy %s %r BNpcName %s BNpcBase %s ModelChara %s NpcEquip %s customize %s idx %d id %#x' % (rid, m['name'], m.get('bnpcName'), m.get('bnpcBase'), mdl, info.get('npcEquip', 0), info.get('bnpcCustomize', 0) if mdl == 0 and info.get('customize26') else '-', idx, aid))
        else:
            cz, main, off, gear, src = look(m.get('jobId', ''), m.get('level'))
            subkind = ALLY_SUBKIND_NAMED if getattr(self.a, 'bridge_ally_names', 1) else self.a.e3_ally_subkind
            payload = bytearray(e3.p_npc_spawn(aid, idx, 2, subkind, pos, rot, m['name'], m['hpMax'], m.get('level', 1),
                                               class_job=CLASSJOB.get(m.get('jobId', ''), 0), model_chara=0, battalion=0, aggression=0,
                                               owner=self.player, customize=cz, mp=0))
            struct.pack_into('<HH', payload, 0x10 + 0x5a, a['mp'] & 0xFFFF, a['mp_max'] & 0xFFFF)   # MEASURED 0x88a0af: +0x5a MP, +0x5c max MP
            dress(memoryview(payload)[0x10:0x10 + 626], main, off, gear)
            self.send('NpcSpawn', bytes(payload), src=aid)
            self.L('SPAWN ally %s %r job %s Lv%s subkind %d look %s idx %d id %#x' % (rid, m['name'], m.get('jobId'), m.get('level'), subkind, src, idx, aid))

    def r_despawn(self, m):
        a = self.actors.pop(m['id'], None)
        if not a:
            return
        self.send('DeleteActor', e3.p_delete_actor(a['index'], a['id']), src=a['id'])
        self.free.append(a['index']); self.hate.discard(a['id'])
        self.status_lists.pop(m['id'], None); self.status_sent.pop(m['id'], None)

    def r_move(self, m):
        a = self.actors.get(m['id'])
        if not a:
            return
        a['pos'] = (m['x'], m['y'], m['z']); a['rot'] = m.get('rot', a['rot'])
        self.send('ActorMove', p_actor_move(a['pos'], a['rot']), src=a['id'])

    def r_hp(self, m):
        if m['id'] == self.rules_player:
            self.player_mp = m.get('mp', self.player_mp)
            if getattr(self, 'player_native_dead', False) and m['hp'] > 0:
                # E10: the field revive (FieldWorlds.ReviveTicks, no healer raise message) also stands the player up natively
                self.player_native_dead = False
                order = self._native_raise_order()
                order = 'a' if order == 'off' else order
                hp = m['hp']

                def done_revive():
                    self.player_hp = hp
                    self.send('UpdateHpMpTp', e3.p_update_hp(hp, self.player_mp), src=self.player)
                    self._player_status(force=True)
                    self.L('REVIVE player native order %s done: SetMode 1, hp %d' % (order, hp))
                self._raise_native(self.player, order, done_revive)
                self.L('REVIVE player (rules field revive, hp %d): native order %s started' % (hp, order))
                return
            if getattr(self, 'player_native_dead', False):
                return
            self.player_hp = m['hp']
            if m.get('hpMax'):
                self.player_hp_max = m['hpMax']
            if m.get('mpMax'):
                self.player_mp_max = m['mpMax']
            self.send('UpdateHpMpTp', e3.p_update_hp(m['hp'], m.get('mp', 0)), src=self.player)
            return
        a = self.actors.get(m['id'])
        if a:
            a['hp'] = m['hp']
            if a['kind'] == 'ally':
                a['mp'] = m.get('mp', a['mp'])
                if m.get('hpMax', a['hp_max']) != a['hp_max'] or m.get('mpMax', a['mp_max']) != a['mp_max']:
                    a['hp_max'] = m.get('hpMax', a['hp_max']); a['mp_max'] = m.get('mpMax', a['mp_max'])
                    self._ally_status(a)
                self.send('UpdateHpMpTp', e3.p_update_hp(m['hp'], a['mp']), src=a['id'])
                return
            self.send('UpdateHpMpTp', e3.p_update_hp(m['hp'], 0), src=a['id'])

    def _ally_status(self, a):
        """E6 (MEASURED 0xa71a00 / 0xa243d0): StatusEffectList from the ally sets Character HP/max HP/MP/max MP and the helper
        (Buddy) entry's HP/max HP, which ACS 257 zeroes. No statuses are shown on allies yet (the list replaces them)."""
        self.send('StatusEffectList', pm.p_status_effect_list(CLASSJOB.get(a.get('job') or '', 0), a.get('level', 1), a['hp'], a['hp_max'],
                                                              a['mp'], a['mp_max'], statuses=self._status_entries(a['rid'])), src=a['id'])

    # ---- E7: native status icons from the rules' status lists (StatusEffectList 851, MEASURED 0xa71a00: 30 x {u16 id, u16 param,
    # f32 seconds, u32 source} from @0x14; the list REPLACES the actor's statuses, so the whole rules list is sent on every change)
    def _status_entries(self, rid, extra=()):
        out = []
        for st in self.status_lists.get(rid, []):
            out.append((int(st['statusId']), int(st.get('param') or 0), float(st.get('seconds') or 0), self.actor_id(st.get('source'))))
        have = {e[0] for e in out}
        for sid in extra:
            if sid not in have:
                out.append((sid, 0, 0.0, self.player)); have.add(sid)
        return out[:30]

    def _player_status(self, force_extra=None, force=False):
        if self.rules_player is None:
            return
        extra = set()
        if force_extra:
            extra.add(force_extra)
        for p in self.pending:             # keep a required status until the client's own request for that action arrived
            if p['action'] in REQUIRED_STATUS and not p.get('fallback'):
                extra.add(REQUIRED_STATUS[p['action']])
        ents = self._status_entries(self.rules_player, sorted(extra))
        key = tuple((e[0], e[3]) for e in ents)
        if key == self.status_sent.get('player') and not force_extra and not force:
            return
        self.status_sent['player'] = key
        c = self.c.zs.chara
        hp = getattr(self, 'player_hp', c['hp']); hp_max = self.player_hp_max or c['hp']
        self.send('StatusEffectList', pm.p_status_effect_list(self.a.char_class, c.get('level', 1), hp, hp_max, self.player_mp,
                                                              self.player_mp_max, statuses=ents), src=self.player)
        self.L('STATUS player %s' % [(e[0], round(e[2], 1)) for e in ents])

    def r_status(self, m):
        rid = m['id']
        self.status_lists[rid] = list(m.get('statuses') or [])
        if self.a.e3_party in ('partylist', 'both') and self.party_ids and (rid == self.rules_player or rid in self.party_ids):
            self._send_partylist(self.party_ids)       # party rows carry their own status icons
        if rid == self.rules_player:
            self._player_status(force=True); return      # the rules send a list only when it (or an expiry) changed: refreshes go out too
        a = self.actors.get(rid)
        if not a:
            return
        self.status_sent[rid] = tuple((int(st['statusId']), st.get('source')) for st in self.status_lists[rid])
        if a['kind'] == 'ally':
            self._ally_status(a)
        else:
            self.send('StatusEffectList', pm.p_status_effect_list(0, a.get('level', 1), a['hp'], a['hp_max'], 0, 0,
                                                                  statuses=self._status_entries(rid)), src=a['id'])
        self.L('STATUS %s %r %s' % (a['kind'], a['name'], [(int(st['statusId']), round(float(st.get('seconds') or 0), 1)) for st in self.status_lists[rid]]))

    def r_cast(self, m):
        src = m['source']; act = m.get('actionId') or 0; secs = m.get('castSeconds') or 0.0
        tgt = self.actor_id(m.get('target'))
        if src == self.rules_player:
            if m.get('instance') in self.seq_by_instance:
                return          # E8 client-timed: already confirmed and echoed (r_confirmed)
            for k, pc in enumerate(self.pending):
                if pc.get('manual_seq') is not None and pc['action'] == act:
                    # the rules accepted a key press: the client already runs its own cast for this request
                    del self.pending[k]
                    self.seq_by_instance[m.get('instance')] = pc['manual_seq']
                    self.L('CAST player manual seq=%d is rules cast %s' % (pc['manual_seq'], m.get('instance')))
                    return
            if self.player_cast == 'queue':
                # E4_CAST_QUEUE: the client runs its own UseAction (central cast bar, animation, recast, request 473)
                pc = dict(action=act, instance=m.get('instance'), t=time.time(), target=tgt, secs=secs,
                          client_secs=m.get('sheetCastSeconds') if m.get('sheetCastSeconds') is not None else secs, gcd=True)
                self.pending.append(pc)
                self.L('CAST player rules action %d target %#x (rules %s, %.2fs): to the queue' % (act, tgt, m.get('instance'), secs))
                self._q_submit(pc)
            elif self.player_cast == 'actorcast' and secs > 0:
                self.send('ActorCast', e3.p_actor_cast(act, secs, tgt, self.rot, self.pos), src=self.player)
                self.c.ipc('ActorControlSelf', e3.p_acs(16, e3.GCD_RECAST_INDEX, 0, int(max(secs, 2.5) * 100)))
            return
        a = self.actors.get(src)
        if a and act and secs > 0:
            self.send('ActorCast', e3.p_actor_cast(act, secs, tgt, a['rot'], a['pos']), src=a['id'])
            if a['kind'] == 'ally':
                self.L('CAST ally %r id %#x action %d %.2fs -> %#x' % (a['name'], a['id'], act, secs, tgt))
                self._shot('ally-cast-%s-%d' % (a.get('job'), act))

    # ---- E8 item 1: client-timed player casts (rules: src/Reimagined.Combat/ClientTimed.cs)
    def r_intent(self, m):
        """The rules decided the player's next action but do not start it: the client is asked to perform it (0x750 queue). Its
        own 473 confirms it to the rules, which start the cast at that moment (one timeline for bar, damage, MP, gauge, recast)."""
        if m.get('source') != self.rules_player:
            return
        self.client_timed = True
        act = m.get('actionId') or 0; tgt = self.actor_id(m.get('target'))
        if m.get('target') == self.rules_player or not m.get('gcd') and m.get('target') is None:
            tgt = self.player
        pc = dict(action=act, instance=m.get('instance'), t=time.time(), target=tgt, rules_target=m.get('target'), secs=0,
                  client_secs=m.get('sheetCastSeconds') or 0, gcd=bool(m.get('gcd')), intent=True, utility=not m.get('gcd'))
        self.pending.append(pc)
        self.L('INTENT player rules %s action %d target %#x (%s): to the queue' % (pc['instance'], act, tgt, 'GCD' if pc['gcd'] else 'oGCD'))
        self._q_submit(pc)

    def r_confirmed(self, m):
        seq = m.get('seq'); intent = m.get('intent')
        self.confirm_by_intent.pop(intent, None)
        if m.get('accepted') and m.get('fizzled'):
            # E10 (rules client-confirm-retarget-v1): the request named an enemy that is gone and no other is in reach: the rules
            # accept it without effect; the client's action is answered with an Effect without entries (no ACS 700)
            self.intent_targets.pop(intent, None)
            self._player_effect(dict(actionId=m.get('actionId'), target=None, amount=0), seq)
            self.L('CONFIRM seq=%s intent %s FIZZLED in the rules (target gone, none in reach): empty Effect' % (seq, intent))
            return
        if not m.get('accepted'):
            # the rules refused at the client's request time (target gone, out of range/sight): end the client's own cast
            self.c.ipc('ActorControlSelf', e3.p_acs(700, 0, 1, m.get('actionId') or 0, 0, 0, seq))
            self.L('CONFIRM seq=%s intent %s REFUSED by the rules (%s): client cast ended (ACS 700)' % (seq, intent, m.get('reason')))
            return
        inst = m.get('instance')
        if inst:
            self.seq_by_instance[inst] = seq
        secs = float(m.get('castSeconds') or 0)
        if secs > 0 and getattr(self.a, 'bridge_echo_cast', 1):
            self.send('ActorCast', e3.p_actor_cast(m['actionId'], secs, self.intent_targets.pop(intent, INVALID), self.rot, self.pos), src=self.player)
        self.L('CONFIRM seq=%s intent %s -> rules cast %s %.2fs (TC sheet base %.2fs, not the client-modified cast) at host t=%.3f' % (seq, intent, inst, secs, float(m.get('sheetCastSeconds') or 0), float(m.get('hostT') or 0)))
        for p in list(self.pending):           # a rules effect that arrived before `confirmed` (instants resolve at once)
            if p.get('effect_for') == inst:
                self.pending.remove(p); self._player_effect_after_cast(p['effect'], seq)

    def _target_of(self, inst):
        return getattr(self, 'confirm_targets', {}).get(inst, INVALID)

    def r_intent_expired(self, m):
        inst = m.get('instance')
        left = [p for p in self.pending if p.get('instance') == inst]
        self.pending = [p for p in self.pending if p.get('instance') != inst]
        if self.qslot is not None and self.qslot.get('instance') == inst:
            self.qslot = None
        self.L('INTENT %s expired in the rules (%s)%s' % (inst, m.get('reason'), ' (still queued here: dropped)' if left else ''))
        if any(p.get('sent') for p in left):
            self._q_clear('intent %s expired in the rules (%s)' % (inst, m.get('reason')))
            threading.Timer(0.05, self._q_timer).start()

    def _q_clear(self, why):
        """E10 (launch_mem.py E10_STUB, MEASURED 0x8a0206): 0x750 with type 0 sets the client's queued flag [AM+0x68] to 0, so an
        action the client has not requested yet is never requested (e9c: three Addle requests arrived after their intents expired and
        were refused by the rules). A request already sent is not affected (the rules answer it: retarget or fizzle)."""
        if not getattr(self.a, 'bridge_queue_clear', 1):
            return
        self.c.ipc('ActorControlSelf', e3.p_acs(CAT_CAST_QUEUE, 0, 0, 0, 0))
        self.queue_clears = getattr(self, 'queue_clears', 0) + 1
        self.L('QUEUE clear (%s)' % why)

    def _intent_failed(self, pc, why):
        if pc.get('intent') and self.link:
            self.link.send(type='intent-failed', intent=pc['instance'], reason=why)

    # ---- E7 queue pacing
    def _q_submit(self, pc):
        self.qwait.append(pc)
        self._q_pump()

    def _q_schedule(self, at):
        if self.q_timer_at and self.q_timer_at <= at:
            return
        self.q_timer_at = at
        threading.Timer(max(0.02, at - time.time()), self._q_timer).start()

    def _q_timer(self):
        with self.lock:
            self.q_timer_at = 0.0
            if self.in_world and not self.zoning:
                self._q_pump()

    def _q_pump(self):
        now = time.time()
        if self.qwait and self.qslot is None and not getattr(self, 'zone_finished', True):
            # E8 (e8b 320.291, frame e8b-19 「目前狀態無法使用。」): monsters that aggro the arrival spot make the rules decide
            # before the client's FinishZoning; a queue sent then is refused by the client. Wait for the client's own FinishZoning
            # (not the fallback `ready`); the host also holds the field until then (Bridge.FieldHeld).
            self._q_schedule(now + 0.25)
            return
        if self.qslot is not None:
            hold = self.qslot.get('hold', Q_HOLD_S)
            if now - self.qslot['t'] < hold:
                self._q_schedule(self.qslot['t'] + hold + 0.01)
                return
            self.L('QUEUE slot %s (action %d) got no client request within %.1f s: released' % (self.qslot['instance'], self.qslot['action'], hold))
            self._q_clear('slot %s released without a request' % self.qslot['instance'])
            self._intent_failed(self.qslot, 'no-request-%.1fs' % hold)
            if self.qslot in self.pending and self.qslot.get('intent'):
                self.pending.remove(self.qslot)
            self.qslot = None
        while self.qwait:
            pc = self.qwait[0]
            if pc not in self.pending:            # cancelled / answered meanwhile
                self.qwait.pop(0); continue
            if now - pc['t'] > Q_STALE_S:
                self.qwait.pop(0)
                self.L('QUEUE drop %s (action %d): waited %.1f s, the rules moved on' % (pc['instance'], pc['action'], now - pc['t']))
                pc['fallback'] = True
                self._intent_failed(pc, 'stale')
                continue
            if pc.get('gcd') and now < self.client_gcd_ready - GCD_EARLY_S:
                self._q_schedule(self.client_gcd_ready - GCD_EARLY_S)
                return
            fresh = self._spawned_at(pc['target']) + SPAWN_SETTLE_S
            if now < fresh:
                # E7 (e7f 435.040, frame e7f-66 「無法指定目標。」): a queue sent in the same ms as the target's NpcSpawn is
                # refused; the client has no such actor yet
                self._q_schedule(fresh)
                return
            self.qwait.pop(0)
            self._q_send(pc, now)
            return

    def _spawned_at(self, actor_id):
        for a in self.actors.values():
            if a['id'] == actor_id:
                return a.get('t_spawn', 0.0)
        return 0.0

    def _q_send(self, pc, now):
        act = pc['action']
        if act in REQUIRED_STATUS:
            self._player_status(force_extra=REQUIRED_STATUS[act])
        pc['t'] = now; pc['sent'] = True; self.qslot = pc
        # E10 (e9c intent 34: Addle sent with 1.44 s of the client's Fire left, released at 1.6 s, 0.18 s after the cast ended): the
        # client keeps the entry through its cast and lock, so the hold covers the cast still running plus Q_HOLD_S
        pc['hold'] = Q_HOLD_S + max(0.0, self.client_cast_end - now)
        if getattr(self, 'move_active', False):
            self._move_stop('a queued action (the client does not cast while it runs)')
        self.c.ipc('ActorControlSelf', e3.p_acs(CAT_CAST_QUEUE, 1, act, pc['target'] & 0xFFFFFFFF, 0))
        self.L('QUEUE send %s action %d target %#x (%s; client gcd ready in %.2f s, client cast left %.2f s)' % (
            pc['instance'], act, pc['target'], 'GCD' if pc.get('gcd') else 'oGCD', max(0.0, self.client_gcd_ready - now), max(0.0, self.client_cast_end - now)))
        wait = max(QUEUE_FALLBACK_S, pc['hold'] + 0.4)
        if pc.get('utility'):
            threading.Timer(wait, self._utility_timeout, args=(pc['instance'],)).start()
        else:
            threading.Timer(wait, self._queue_fallback, args=(pc['instance'], act, pc.get('secs', 0), pc['target'])).start()
        self._q_schedule(now + pc['hold'] + 0.01)

    def _client_request(self, pc, d, now):
        """The client's own 473 for a queued action: free the slot, take the client's GCD/cast start, log the oGCD->GCD delay."""
        if self.qslot is pc:
            self.qslot = None
        gcd = bool(pc.get('gcd'))
        # E7 (e7e 737.179): the client executes a request only after its own cast has ended, so any 473 proves the previous
        # cast is over (the sheet-time estimate was 0.37 s late there): release the held Effects first, in order.
        self.client_cast_end = min(self.client_cast_end, now)
        self._release_held()
        if gcd:
            self.client_gcd_ready = now + CLIENT_GCD_S
            self.client_cast_end = now + float(pc.get('client_secs') or 0)
        prev = self.last_client_req
        if prev and not prev[2] and gcd:
            self.L('LOCK oGCD %d request -> GCD %d request %.3f s (GCD queued %.3f s after the oGCD request)' % (
                prev[1], d['action'], now - prev[0], pc['t'] - prev[0]))
        self.last_client_req = (now, d['action'], gcd)
        self.last_client_seq = (d['seq'], d['action'])       # E14: ended with ACS 700 when a zone change cuts the cast
        if d['action'] in REQUIRED_STATUS:
            threading.Timer(0.3, self._player_status_timer).start()
        threading.Timer(0.05, self._q_timer).start()

    def _player_status_timer(self):
        with self.lock:
            if self.in_world and not self.zoning:
                self._player_status()

    def _queue_fallback(self, instance, act, secs, tgt):
        with self.lock:
            left = [p for p in self.pending if p['instance'] == instance]
            if not left or not self.in_world:
                return
            # E5: no ActorCast / recast fallback any more. e5a and e5d showed that putting the local player into a server cast plus
            # a recast at this point makes the client skip its next queued actions too (no 473 for the rest of the run); the
            # rules' effect is still shown (seq 0) when it lands.
            self.L('CAST player queue: no ActionRequest for %s within %.1f s; effect will be sent with seq 0' % (instance, QUEUE_FALLBACK_S))
            for p in left:
                p['fallback'] = True
                if p.get('intent'):
                    self._intent_failed(p, 'no-request-%.1fs' % QUEUE_FALLBACK_S); self.pending.remove(p)

    def r_cancel(self, m):
        if m['source'] == self.rules_player:
            inst = m.get('instance')
            seq = self.seq_by_instance.pop(inst, None)
            self.pending = [p for p in self.pending if p['instance'] != inst]
            if seq is not None:
                # the client runs its own cast for this request: end it (MEASURED 0xa7b8f3 clears queued action and cast)
                self.c.ipc('ActorControlSelf', e3.p_acs(700, 0, 1, m.get('actionId') or 0, 0, 0, seq))
            self.L('CANCEL player cast %s (%s) seq %s' % (inst, m.get('reason'), seq))
            return
        a = self.actors.get(m['source'])
        if a:
            self.send('ActorControl', e3.p_actor_control(15, 0, m.get('actionId') or 0), src=a['id'])   # cat 15 CancelCast (REFERENCE)

    def r_effect(self, m):
        src = m['source']; act = m.get('actionId') or 7; tgt = self.actor_id(m.get('target'))
        amount = int(m.get('amount') or 0)
        eff = [effect_heal(amount)] if m.get('heal') else ([e3.effect_damage(amount)] if amount > 0 else [])
        if src == self.rules_player and m.get('instance') in self.seq_by_instance:
            # E8 client-timed: the rules cast started at the client's own request; its effect answers that request's seq.
            # (get, not pop: an area spell has one effect per target, all with the same seq)
            self._player_effect_after_cast(m, self.seq_by_instance[m.get('instance')])
            return
        if src == self.rules_player and m.get('utility'):
            mode = getattr(self.a, 'bridge_player_utility', 'queue')
            if mode == 'off':
                self.L('UTILITY player action %s (not shown: --bridge-player-utility off)' % act)
                return
            if mode == 'queue' and self.player_cast == 'queue':
                # E6: e6a showed a server Effect (seq 0) for the player's oGCD made the client refuse its next queued GCDs
                # ("目前狀態無法使用", no 473 for the rest of the run); e6c without it kept 7/9 native. The client runs the oGCD itself
                # (animation, recast on the hotbar) from the queue; its 473 is answered with this effect.
                pc = dict(action=act, instance=m.get('instance'), t=time.time(), target=tgt, secs=0, effect=m, utility=True, gcd=False)
                self.pending.append(pc)
                self.L('UTILITY player rules action %d target %#x (rules %s): to the queue' % (act, tgt, m.get('instance')))
                self._q_submit(pc)
                return
        hot = m.get('tick') == 'hot'
        if ':dot:' in str(m.get('instance') or '') or hot:
            # E7: a DoT/HoT tick is no action of its source: an Effect would replay Thunder/Regen every tick and (player, seq 0)
            # disturb the client's own cast state. REFERENCE (Sapphire ActorControlType HPFloatingText 0x17, CalcResultType
            # TypeDamageHp 3 / TypeRecoverHp 4): floating text from the target. HP bars follow the rules' hp messages either way.
            dst = self.player if m.get('target') == self.rules_player else (self.actors.get(m.get('target')) or {}).get('id')
            if dst and amount > 0:
                self.send('ActorControl', e3.p_actor_control(23, 0, 4 if hot else 3, amount), src=dst)
            self.L('%s tick %s %s -> %#x amount %d (ActorControl 23 from the target)' % ('HOT' if hot else 'DOT', m.get('source'), m.get('instance') or m.get('ability'), tgt, amount))
            return
        if src == self.rules_player:
            inst = m.get('instance')
            seq = self.seq_by_instance.pop(inst, None)
            if seq is None:
                for p in self.pending:
                    if p['instance'] == inst and not p.get('fallback'):
                        p['effect'] = m           # the client's own request is still due: answer it then
                        threading.Timer(1.5, self._flush_effect, args=(inst,)).start()
                        return
                self.pending = [p for p in self.pending if p['instance'] != inst]
            if seq is None:
                self._seq0_effect(m, 'no client request for this rules action')
            else:
                self._player_effect_after_cast(m, seq)
            return
        a = self.actors.get(src)
        if not a:
            return
        if a['kind'] == 'enemy':
            self.hate.add(a['id'])
        self.global_seq += 1
        self.send('Effect', e3.p_effect(tgt, act, self.global_seq, eff, a['rot']), src=a['id'])
        if a['kind'] == 'ally':
            self._shot('ally-hit-%s-%s' % (a.get('job'), act))
            self.L('EFFECT ally %r id %#x action %s -> %#x amount %d%s%s' % (a['name'], a['id'], act, tgt, amount, ' heal' if m.get('heal') else '',
                                                                       ' utility' if m.get('utility') else ''))

    def _shot(self, label, force=False):
        """E7: ask capture_window.py --trigger for a burst now (ally attack frames; at most one burst per 4 s, 40 per run)."""
        path = getattr(self.a, 'bridge_shot_trigger', '')
        now = time.time()
        if not path or now - self.shot_last < 4.0 or self.shot_count >= 40:
            return
        if not force and getattr(self.a, 'bridge_shot_on', 'ally') == 'move':
            return
        self.shot_last = now; self.shot_count += 1
        try:
            with open(path, 'a', encoding='utf-8') as f:
                f.write('%.3f %s\n' % (now, label))
            self.L('SHOT trigger %s' % label)
        except OSError as e:
            self.L('SHOT trigger failed %r' % e)

    def _utility_timeout(self, inst):
        with self.lock:
            left = [p for p in self.pending if p['instance'] == inst and p.get('utility')]
            if left:
                self.pending = [p for p in self.pending if p not in left]
                self.L('UTILITY %s: no client request within %.1f s; not shown (no seq-0 Effect, see e6a)' % (inst, QUEUE_FALLBACK_S))

    def _flush_effect(self, inst):
        with self.lock:
            for k, p in enumerate(self.pending):
                if p['instance'] == inst and p.get('effect'):
                    if p.get('sent') and not p.get('fallback') and time.time() - p['t'] < QUEUE_FALLBACK_S:
                        threading.Timer(0.3, self._flush_effect, args=(inst,)).start()   # its request may still come
                        return
                    del self.pending[k]
                    if self.qslot is p:
                        self.qslot = None
                    self._seq0_effect(p['effect'], 'no client request arrived')
                    return

    def _player_effect_after_cast(self, m, seq):
        """E7, opt-in (--bridge-effect-hold 1): hold a player Effect until the estimated client cast end (+0.1 s), the order a
        server keeps. Off by default: e7e showed the 579 lockups came from the seq-0 race (see _seq0_effect), not from an early
        seq>0 Effect (e7e 755.259 was held and still followed by 579); the sheet-time estimate was 0.37 s late and the hold
        lengthened the oGCD->GCD lock to 0.975 s."""
        if not getattr(self.a, 'bridge_effect_hold', 0):
            self._player_effect(m, seq)
            return
        wait = self.client_cast_end + CAST_END_MARGIN_S - time.time()
        if wait > 0:
            self.L('EFFECT seq %d held up to %.2f s until the client cast has ended (or its next request)' % (seq, wait))
            item = [m, seq]
            self.held.append(item)
            def later():
                with self.lock:
                    if item in self.held:
                        self.held.remove(item); self._player_effect(m, seq)
            threading.Timer(wait, later).start()
            return
        self._player_effect(m, seq)

    def _release_held(self):
        while self.held:
            m, seq = self.held.pop(0)
            self.L('EFFECT seq %d released: the client sent its next request' % seq)
            self._player_effect(m, seq)

    def _seq0_effect(self, m, why):
        """E7 (MEASURED 0x8b9220 -> 0x8b9bc5): a seq-0 Effect from the local player zeroes the player's cast-info; a local cast then
        never clears Conditions 0x1b/0x57 (cleared only at 0x8c49c8/0x8a59bc), so every later request fails with LogMessage 579
        「目前狀態無法使用」. Never send one while the client may be casting; the monster's HP bar still follows the rules."""
        now = time.time()
        if self.qslot is not None and self.qslot.get('sent'):
            # E7 (e7d 380.671/380.673, e7e 751.645/751.651): the fallback Effect left 2-6 ms after the next queue send; the
            # client started that cast at the same moment, its cast-info was zeroed and every later request got 579.
            self.L('EFFECT %s: %s; NOT shown (queued request %s outstanding: the client may be starting its cast)' % (
                m.get('instance'), why, self.qslot.get('instance')))
            return
        if now < self.client_cast_end + 0.15:
            self.L('EFFECT %s: %s; NOT shown (client cast active for %.2f s; a seq-0 Effect would leave the client stuck in Casting)' % (
                m.get('instance'), why, self.client_cast_end - now))
            return
        self.seq0_sent += 1
        self.L('EFFECT %s: %s; sent with seq 0 (no client cast active; seq-0 player Effects so far %d)' % (m.get('instance'), why, self.seq0_sent))
        self._player_effect(m, 0)

    def _player_effect(self, m, seq):
        tgt = self.actor_id(m.get('target')); amount = int(m.get('amount') or 0)
        eff = [effect_heal(amount)] if m.get('heal') else ([e3.effect_damage(amount)] if amount > 0 else [])
        self.global_seq += 1
        self.send('Effect', e3.p_effect(tgt, m.get('actionId') or 7, self.global_seq, eff, self.rot, src_seq=seq,
                                        flags=self.a.e3_effect_flags), src=self.player)
        self.L('EFFECT player action %s -> %#x amount %d seq %d%s' % (m.get('actionId'), tgt, amount, seq, ' utility (oGCD, no queue)' if m.get('utility') else ''))

    def r_death(self, m):
        a = self.actors.get(m['id'])
        killer = self.actor_id(m.get('killer'))
        if a:
            a['hp'] = 0
            self.send('UpdateHpMpTp', e3.p_update_hp(0), src=a['id'])      # the rules' view drops dead monsters; show the empty bar
            self.send('ActorControl', e3.p_actor_control(6, killer), src=a['id'])
            self.send('ActorControl', e3.p_actor_control(14, 0, 0), src=a['id'])
            self.send('ActorControl', e3.p_actor_control(2, 2), src=a['id'])
            self.hate.discard(a['id'])
            self.L('DEATH %s %r killer %#x' % (m['id'], a['name'], killer))
        elif m['id'] == self.rules_player:
            if getattr(self.a, 'bridge_native_player_death', 0):
                # E10 (research work/e10/deathraise/findings.txt, MEASURED dispatcher 0xa73d80; opt-in): the player falls like an NPC:
                # HP 0, Kill (cat 14, default timeline) and SetMode 2 (Dead). After 3.0 s dead the client's own Revive state shows the
                # home-point dialog (it needs a click; the rules revive the player after 5 s, see r_raise). The client's queue slot and
                # cast-end estimate are reset: a dead character's queued action is never requested.
                self.player_hp = 0
                self.send('UpdateHpMpTp', e3.p_update_hp(0, self.player_mp), src=self.player)
                self.send('ActorControl', e3.p_actor_control(14, 0, 0), src=self.player)
                self.send('ActorControl', e3.p_actor_control(2, 2, 0), src=self.player)
                self.qslot = None; self.client_cast_end = 0.0; self.player_native_dead = True
                self._q_clear('player down')
                self.L('DEATH player: native fall (AC 14, SetMode 2); rules revive in 5 s')
            else:
                self.L('DEATH player (rules revive in 5 s)')

    RAISE_VFX = 113          # REFERENCE only (Sapphire GM Raise / Kawari Resurrection pass 113 in AC 200 p4); not verified in TC data
    RAISE_STAND_S = 2.2      # INFERRED: ActionTimeline 77 normal/revive length is not measured; SetMode 1 earlier cuts it (0x8bfeb3)

    def _native_raise_order(self):
        mode = getattr(self.a, 'bridge_native_raise', 'off')
        if mode == 'cycle':
            self.raise_n = getattr(self, 'raise_n', 0) + 1
            return 'abc'[(self.raise_n - 1) % 3]
        return mode

    def _raise_native(self, src, order, finish):
        """E10 native stand-up (findings.txt, MEASURED handlers; which order the client shows best is what the run checks):
        a = AC 200 (p2 1 plays ActionTimeline 77 normal/revive and LogMessage 560, p4 VFX 113 REFERENCE), then SetMode 1 after the
            animation; b = AC 81 (timeline 77 only), then SetMode 1; c = SetMode 1 first, then AC 81."""
        if order == 'a':
            self.send('ActorControl', e3.p_actor_control(200, 0, 1, 0, self.RAISE_VFX), src=src)
        elif order == 'b':
            self.send('ActorControl', e3.p_actor_control(81, 0, 0), src=src)
        else:
            self.send('ActorControl', e3.p_actor_control(2, 1, 0), src=src)
            self.send('ActorControl', e3.p_actor_control(81, 0, 0), src=src)
            finish(); return

        def later():
            with self.lock:
                self.send('ActorControl', e3.p_actor_control(2, 1, 0), src=src)
                finish()
        threading.Timer(self.RAISE_STAND_S, later).start()

    def r_raise(self, m):
        """E7 (RoleRotation healers): a raised ally stands up. implementation_choice: the client keeps a dead NPC lying after
        ActorControl 14 and no revive packet for NPCs is measured on this route, so the actor is deleted and spawned again
        (same rules id, new actor id) standing with the rules' HP; the party rows are rebuilt with it."""
        a = self.actors.get(m.get('id'))
        order = self._native_raise_order()
        if not a and m.get('id') == self.rules_player and getattr(self, 'player_native_dead', False) and order != 'off':
            hp = max(1, int(m.get('hp') or 1))
            self.player_native_dead = False

            def done_player():
                self.player_hp = hp
                self.send('UpdateHpMpTp', e3.p_update_hp(hp, self.player_mp), src=self.player)
                self._player_status(force=True)
                self.L('RAISE player native order %s done: SetMode 1, hp %d' % (order, hp))
            self._raise_native(self.player, order, done_player)
            self.L('RAISE player native order %s started (%s)' % (order, m.get('ability')))
            return
        if not a:
            self.L('RAISE %s (%s): %s' % (m.get('id'), m.get('ability'), 'the player: rules revive' if m.get('id') == self.rules_player else 'not shown'))
            return
        if order != 'off':
            hp = max(1, int(m.get('hp') or 1))

            def done():
                a['hp'] = hp
                self.send('UpdateHpMpTp', e3.p_update_hp(hp, a.get('mp', 0)), src=a['id'])
                if a['kind'] == 'ally':
                    self._ally_status(a)
                if a['rid'] in self.party_ids:
                    self.r_party(dict(members=[dict(id=x) for x in self.party_ids]))
                self.L('RAISE %s %r native order %s done: SetMode 1, hp %d' % (a['rid'], a['name'], order, hp))
            self._raise_native(a['id'], order, done)
            self.L('RAISE %s %r by %s (%s): native order %s started (same actor %#x)' % (a['rid'], a['name'], m.get('source'), m.get('ability'), order, a['id']))
            return
        self.r_despawn(dict(id=a['rid']))
        self.r_spawn(dict(id=a['rid'], kind=a['kind'], x=a['pos'][0], y=a['pos'][1], z=a['pos'][2], rot=a.get('rot', 0.0), name=a['name'],
                          jobId=a.get('job'), hp=max(1, int(m.get('hp') or 1)), hpMax=a['hp_max'], mp=a.get('mp', 0), mpMax=a.get('mp_max', 0),
                          level=a.get('level', 1)))
        b = self.actors.get(a['rid'])
        if b and a['rid'] in self.party_ids:
            self.r_party(dict(members=[dict(id=x) for x in self.party_ids]))     # rows point at the new actor id
        self.L('RAISE %s %r by %s (%s): respawned standing as %#x hp %s' % (a['rid'], a['name'], m.get('source'), m.get('ability'), b['id'] if b else 0, m.get('hp')))

    def r_combat(self, m):
        on = bool(m.get('on'))
        self.send('ActorControl', e3.p_actor_control(4, 1 if on else 0), src=self.player)
        ents = [(h, 100) for h in sorted(self.hate)] if on else []
        self.send('UpdateHater', e3.p_hate_list(ents, 264, 32)); self.send('UpdateHate', e3.p_hate_list(ents, 72, 8))
        if not on:
            self.hate.clear()
        self.L('COMBAT %s' % on)

    def r_party(self, m):
        ids = [x['id'] for x in m.get('members', [])]
        old = self.party_ids
        if self.a.e3_party in ('helpers', 'both'):
            # slot 0 = the player (HUD index 0 is the player's own row), allies in slots 1..n.
            # E5 (MEASURED 0xa239f5): every 276 rewrites the global HasHelpers byte with (p2 == 1), so stale slots are cleared
            # FIRST and the live slots are written last.
            for k in range(len(ids) + 1 if ids else 0, len(old) + 1):
                self.c.ipc('ActorControlSelf', e3.p_acs(276, k, 0, 0))
                self.c.ipc('ActorControlSelf', e3.p_acs(257, self.player, k, INVALID, 1, 2))
            if ids:
                self.c.ipc('ActorControlSelf', e3.p_acs(276, 0, 1, self.dataid(self.a.char_class)))
                self.c.ipc('ActorControlSelf', e3.p_acs(257, self.player, 0, self.player, 1, 2))
            for k, rid in enumerate(ids, start=1):
                a = self.actors.get(rid)
                if a:
                    self.c.ipc('ActorControlSelf', e3.p_acs(276, k, 1, self.dataid(CLASSJOB.get(a.get('job') or '', 0))))
                    self.c.ipc('ActorControlSelf', e3.p_acs(257, self.player, k, a['id'], 1, 2))
        if self.a.e3_party in ('helpers', 'both'):
            for rid in ids:
                if rid in self.actors:
                    self._ally_status(self.actors[rid])
        if self.a.e3_party in ('partylist', 'both'):
            # E6 (MEASURED 0xa83a80 -> PartyMember +0x40c HP, +0x414 MP; HUD 0xe3fc30 writes the row MP slots): the real-party
            # route, the only one whose rows show MP. Untested before E6; entries carry content id 0 and the NPC actor id.
            members = self._send_partylist(ids)
            for rid in ids:
                if rid in self.actors:
                    self._ally_status(self.actors[rid])
            self.L('PARTY PartyList count=%d' % len(members))
        self.party_ids = ids
        self.L('PARTY %d allies %s' % (len(ids), [self.actors.get(i, {}).get('name') for i in ids]))

    def _send_partylist(self, ids):
        """E6/E7 real-party rows (PartyList 136): own names (E7 InitZone login flag), level, class, HP, MP and the statuses of each
        member (entry @0x5c, 30 x 12 B, MEASURED 0xa83deb..0xa83f9d; same element layout as StatusEffectList, INFERRED)."""
        c = self.c.zs.chara
        members = []
        if ids:
            members = [dict(name=c['name'], content_id=c['content_id'], actor_id=self.player, hp=getattr(self, 'player_hp', c['hp']),
                            hp_max=self.player_hp_max or c['hp'], mp=self.player_mp, mp_max=self.player_mp_max, class_job=c['class_id'],
                            level=c['level'], world_id=c['world_id'], zone=self.a.territory,
                            statuses=self._status_entries(self.rules_player, self._required_extra()))]
            for rid in ids:
                a = self.actors.get(rid)
                if a:
                    # E6: a local nonzero content id per ally (implementation_choice, never a real account id). E7: the name mask
                    # was the blacklist-not-loaded override (InitZone flag), not the content id.
                    members.append(dict(name=a['name'], content_id=0x7E00000000000000 | (a['id'] & 0xFFFFFF), actor_id=a['id'], hp=a['hp'],
                                        hp_max=a['hp_max'], mp=a['mp'], mp_max=a['mp_max'], class_job=CLASSJOB.get(a.get('job') or '', 0),
                                        level=a.get('level', 1), world_id=c['world_id'], zone=self.a.territory, statuses=self._status_entries(rid)))
        self.send('PartyList', e3.p_party_list(members))
        return members

    def _required_extra(self):
        return sorted({REQUIRED_STATUS[p['action']] for p in self.pending if p['action'] in REQUIRED_STATUS and not p.get('fallback')})

    def dataid(self, class_job):
        return DAWN_ROW_BY_CLASSJOB.get(BASE_CLASS.get(class_job, class_job), self.a.e3_helper_dataid)

    def clear_party_rows(self):
        if self.party_ids and self.a.e3_party in ('helpers', 'both'):
            for k in range(len(self.party_ids), -1, -1):
                self.c.ipc('ActorControlSelf', e3.p_acs(276, k, 0, 0))
                self.c.ipc('ActorControlSelf', e3.p_acs(257, self.player, k, INVALID, 1, 2))
        self.party_ids = []

    # ---- E5: player warp (revive -> start point), career EXP / level for the client
    # ---- E10 native movement of the local player (launch_mem.py E10_AUTOMOVE, work/e10/automove/findings.txt): ACS 0x751 calls
    # the client's own Character::MoveTo 0x8c1ed0 -> MoveController.MoveTo 0x1717020 (MEASURED chain): the character runs to the
    # point with its run animation and camera, and reports its own UpdatePosition; ACS 0x752 calls the native stop 0x1704b00.
    # Replaces the E10 roaming stream of ActorSetPos snaps (e10c: 853 snaps, every 0.104 s mean, 0.34 m each, no run animation).
    def r_moveto(self, m):
        f = lambda v: struct.unpack('<I', struct.pack('<f', float(v)))[0]
        self.c.ipc('ActorControlSelf', e3.p_acs(CAT_MOVE_TO, f(m['x']), f(m['y']), f(m['z']), f(m.get('rot', 0.0))))
        self.move_active = True; self.move_sent = getattr(self, 'move_sent', 0) + 1
        if getattr(self.a, 'bridge_shot_on', 'ally') in ('move', 'both') and str(m.get('reason') or '').endswith(' seg 1'):
            self._shot('player-moveto-%d' % self.move_sent, force=True)     # E11: continuity frames of the native run
        self.L('MOVETO player -> (%.2f, %.2f, %.2f) rot %.2f (%s; native MoveTo #%d)' % (m['x'], m['y'], m['z'], m.get('rot', 0.0), m.get('reason'), self.move_sent))

    def r_movestop(self, m):
        self._move_stop(m.get('reason') or 'rules')

    def _move_stop(self, why):
        self.c.ipc('ActorControlSelf', e3.p_acs(CAT_MOVE_STOP, 0, 0, 0, 0))
        self.move_active = False
        self.L('MOVESTOP player (%s)' % why)

    def r_warp(self, m):
        self.pos = (m['x'], m['y'], m['z']); self.rot = m.get('rot', self.rot)
        self.c.zs.chara['pos'] = self.pos
        self.send('ActorSetPos', p_actor_set_pos(self.pos, self.rot), src=self.player)
        self.L('WARP player -> %s (%s)' % (self.pos, m.get('reason')))

    def r_level(self, m):
        """Rules career EXP (project curve RunService.CareerExperienceToNext = 100*level) shown on the client's EXP bar scaled
        onto the TC ParamGrow ExpToNext of the same level (implementation_choice: the bar position matches the rules' progress;
        the client's EXP number is not the rules' number). Level up: level_packets.levelup_packets order (MEASURED handlers)."""
        cls = self.a.char_class; lvl = int(m['level']); old = int(m.get('oldLevel') or lvl)
        to_next = max(1, int(m.get('expToNext') or 1))
        cexp = min(lp.exp_to_next(lvl) - 1, int(int(m.get('exp') or 0) * lp.exp_to_next(lvl) / to_next))
        if lvl != old:
            # E6: the level-up kill also prints its own EXP line first (ACS 7 before the level-up), like any other kill: the client
            # EXP left in the old level(s) plus the EXP into the new one (scaled values; the rules' per-kill EXP is the source)
            last = getattr(self, 'client_exp', None)
            gained = 0
            if last is not None and last[0] == old and lvl > old:
                gained = (lp.exp_to_next(old) - last[1]) + sum(lp.exp_to_next(l) for l in range(old + 1, lvl)) + cexp
            pk = lp.levelup_packets(cls, old, lvl, cexp, self.c.zs.chara['hp'], self.player_mp, gained_exp=max(0, gained))
            self.c.zs.chara['level'] = lvl
        else:
            gained = int(int(m.get('gained') or 0) * lp.exp_to_next(lvl) / to_next)
            pk = lp.exp_gain_packets(cls, lvl, cexp, gained) if gained > 0 else [(lp.PKT_UPDATE_CLASS_INFO, lp.update_class_info(cls, lvl, cexp))]
        self.client_exp = (lvl, cexp)
        for name, payload in pk:
            self.c.ipc(name, payload)
        self.L('LEVEL %s Lv%d (was %d) rules exp %s/%s -> client exp %d/%d; packets %s' % (m.get('jobId'), lvl, old, m.get('exp'), to_next, cexp,
                                                                                      lp.exp_to_next(lvl), [n for n, _ in pk]))

    def r_gauge(self, m):
        """E6: ActorGauge 987 from the rules' element state (gauge_packets: MEASURED handler 0x8b4bd0; +n Astral Fire, -n Umbral
        Ice). This build has no element timer (MEASURED), so only stacks/hearts/polyglot/flags are carried."""
        if not getattr(self.a, 'bridge_gauge', 1) or self.a.char_class not in ELEMENTAL_GAUGE_CLASSES:   # charamake: THM/BLM gauge only
            return
        stance = int(m.get('astralFire') or 0) - int(m.get('umbralIce') or 0)
        key = (stance, m.get('umbralHearts'), m.get('polyglot'), m.get('paradox'), m.get('enochian'))
        if key == getattr(self, 'gauge_key', None):
            return
        self.gauge_key = key
        payload = gp.actor_gauge_blm(self.a.char_class, stance, 0, hearts=int(m.get('umbralHearts') or 0), polyglot=int(m.get('polyglot') or 0),
                                     enochian=bool(m.get('enochian')), paradox=bool(m.get('paradox')))
        self.c.ipc(gp.PKT_ACTOR_GAUGE, payload)
        self.L('GAUGE class %d stance %+d hearts %s polyglot %s (rules AF%s/UI%s)' % (self.a.char_class, stance, m.get('umbralHearts'), m.get('polyglot'),
                                                                               m.get('astralFire'), m.get('umbralIce')))

    def r_result(self, m):
        seq = m['seq']; info = self.manual.pop(seq, None)
        if m.get('accepted'):
            self.L('ACTIONREQ seq=%d accepted by the rules (%s)' % (seq, m.get('ability')))
            # the rules' cast-started for this ability follows; map it to this seq
            self.pending.append(dict(action=m['actionId'], instance=None, t=time.time(), target=INVALID, manual_seq=seq))
            return
        self.c.ipc('ActorControlSelf', e3.p_acs(700, 0, 1, m['actionId'], 0, 0, seq))
        self.L('ACTIONREQ seq=%d rejected by the rules: %s' % (seq, m.get('reason')))

    # ---- zone change (rules moved the character to another territory)
    def zone_change(self, m):
        with self.lock:
            # E14 (e14-z2, MEASURED): the zone change to 130 came 1.3 s into the client's own 2.5 s Fire (473 seq 16); back in 140 every
            # queued request got 579 「目前狀態無法使用。」 (12 no-request refusals), the E6 symptom of a cast condition that was never
            # cleared. End a running client cast first with the same ACS 700 the rules cancel uses (MEASURED 0xa7b8f3).
            if time.time() < getattr(self, 'client_cast_end', 0.0) and getattr(self, 'last_client_seq', None):
                seq, act = self.last_client_seq
                self.c.ipc('ActorControlSelf', e3.p_acs(700, 0, 1, act, 0, 0, seq))
                self.L('ZONE change during the client cast of %d (seq %d): ACS 700 sent first' % (act, seq))
            self.client_cast_end = 0.0
            self.zoning = True; self.in_world = False
            for rid, a in list(self.actors.items()):
                self.send('DeleteActor', e3.p_delete_actor(a['index'], a['id']), src=a['id'])
            self.clear_party_rows()
            self.actors.clear(); self.free = list(range(1, 200)); self.pending.clear(); self.party_ids = []
            self.qslot = None; self.qwait = []; self.held = []; self.status_lists.clear(); self.status_sent.clear()
            self._events_reset()
            z = self.c.zs.chara
            z['pos'] = (m['x'], m['y'], m['z']); z['rot'] = m['rot']; self.pos = z['pos']; self.rot = m['rot']
            self.a.territory = m['territory']
            self.L('ZONE change -> %d at %s' % (m['territory'], z['pos']))
            from zone_c import p_prepare_zoning, p_init_zone
            pz = p_prepare_zoning(m['territory']); iz = p_init_zone(m['territory'], self.a.weather, z['pos'], 0)
            # E14 U-Z1: the exact bytes of a zone change after login (PrepareZoning 16 B, InitZone 112 B, flags 0 = no login bit)
            self.L('ZONE U-Z1 PrepareZoning %s InitZone %s' % (pz.hex(), iz.hex()))
            self.c.ipc('PrepareZoning', pz)
            self.c.ipc('InitZone', iz)
            kind = self.__dict__.pop('travel_kind', None)
            self.travel_arrival = 'teleport' if kind in ('teleport-commit', 'return') else 'zone'
            self.c.stage = 'zone_sent'        # the client's 866 (FinishLoading) triggers PlayerSpawn again (zone_c burst_b)
