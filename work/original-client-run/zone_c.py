# Stage C: loopback zone + chat server for the private offline E1 experiment, started together with the stage-B lobby.
#
# Binds 127.0.0.1 only. Never forwards anything, never connects anywhere. Python 3.12 stdlib only (+ lobby_b.py).
# One entry point:  python -B zone_c.py --duration 900      (lobby on 54994 + zone/chat on --zone-port, default 54995)
#
# Provenance. MEASURED = read from the TC exe copy (work/original-client-study/ffxiv_dx11.exe, sha256 D0A0673B...);
# TW = FFXIVOpcodes TW 7.3 name cross-checked against the TC dispatcher (data/original-client/opcodes-tc-7.3.json);
# KAWARI = layout/values from Kawari d6b7f9b (AGPL-3.0, 7.3 era; read for behaviour, code written independently);
# INFERRED = ours. Details and evidence: docs/original-client-e1.md "Stage C".
import argparse, json, math, os, socket, struct, sys, threading, time, traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lobby_b as lb  # noqa: E402
import e3_exp as e3  # noqa: E402  (stage E3 experiments, docs/original-client-e3.md)
import bridge_front as bf  # noqa: E402  (stage E4 rules bridge, docs/original-client-play.md)
import inventory_flow as flow  # noqa: E402  (items lane, work/lane-items/PATCH.md)
import level_packets as lp  # noqa: E402  (stage E5 level-scaled PlayerStats / level-up, docs/original-client-play.md)
import travel_packets as tp  # noqa: E402  (E12 item 4: optional login list / discovery replies)
import weather_front as wf  # noqa: E402  (E19 world task 1: per-territory weather)

# ---------------------------------------------------------------- opcodes (TC 7.3) and payload sizes
# name: (opcode, payload size, source of the opcode, source of the size)
OPS = {
    'InitZone':        (916, 112,  'TW',   'MEASURED recorder (=KAWARI)'),
    'PlayerSpawn':     (159, 664,  'TW',   'MEASURED recorder (=KAWARI)'),
    'ActorControlSelf': (522, 32,  'TW',   'MEASURED recorder (=KAWARI)'),
    'PrepareZoning':   (474, 16,   'TW',   'MEASURED recorder (=KAWARI)'),
    'WeatherChange':   (233, 8,    'TW',   'MEASURED recorder (=KAWARI)'),
    'PlayerSetup':     (483, 2848, 'TW',   'KAWARI (exe handler reads up to >=0x3ea; name @0x323 matches)'),
    'PlayerStats':     (337, 144,  'TW',   'KAWARI'),
    'UpdateClassInfo': (126, 16,   'TW',   'KAWARI'),
    'ContainerInfo':   (103, 16,   'TW',   'KAWARI'),
    'InitResponse':    (0,   16,   'none', 'KAWARI'),        # no TC opcode known: sent only with --opcode InitResponse=N
    'UnkZoneLoad1':    (0,   56,   'none', 'KAWARI'),
    'UnkZoneLoad2':    (0,   8,    'none', 'KAWARI'),
}
for _k, _v in list(e3.E3_OPS.items()) + list(bf.E4_OPS.items()):   # stage E3 packets (opcode, size, sources) are defined in e3_exp.py
    OPS.setdefault(_k, _v)
SCRAMBLED = {136, 142, 147, 159, 166, 175, 186, 198, 335, 385, 420, 438, 619, 737, 816, 851, 872, 921, 985}  # MEASURED (E2 §4c)
CHAT_LOGIN_REPLY = (2, 8)     # chat opcodes unshuffled in Kawari d6b7f9b and Sapphire 3.x (TC chat dispatcher not traced)
# Container ids for empty ContainerInfo (INFERRED from Kawari ContainerType / ClientStructs InventoryType)
CONTAINERS = [0, 1, 2, 3, 1000, 2000, 2001, 2003, 2004, 2005, 2007,
              3200, 3201, 3202, 3203, 3205, 3206, 3207, 3208, 3209, 3300, 3400, 3500]

def u16(b, o): return struct.unpack_from('<H', b, o)[0]

# ---------------------------------------------------------------- segment payloads (sizes MEASURED in all three client parsers:
# 0x1be8a2c, 0x1bf1f1c, 0x1c3260c accept type 1/2 only with segment size 0x38, type 7/8 with 0x18)
def seg_initialize(actor_id):
    return lb.build_segment(2, struct.pack('<II', actor_id, int(time.time())) + b'\0' * 32)     # KAWARI: actor u32, ts u32, 32 pad

def seg_keepalive_req():
    return lb.build_segment(7, struct.pack('<II', 0xE0037603, int(time.time())))

def parse_setup(d):
    # KAWARI: 4 pad bytes, then the actor id as a decimal string in 36 bytes
    return lb.cstr(d[4:40])

# ---------------------------------------------------------------- zone payload builders
def quant_rot(r):
    return int(((r + math.pi) / (2 * math.pi)) * 65535) & 0xFFFF

# E7 (static analysis 2026-12-06, work/original-client-study/e7p_*.py): InitZone u16 @0x12 is tested by the UIModule zone-init
# case (0x81fdf0 -> HandlePacket(5) at 0x8203ac -> 0x755c60). Bit 0x0002 (path A, 0x755cd9) resets the info module and sets bit 0
# of the Blacklist InfoProxy byte +0x19f6 ("list loaded"). While that bit is clear, every PartyList member except the local player
# gets the name override Addon 14831 「其他遊戲角色」 (0x17c6600 -> 0x91fa00 returns 0). MEASURED branch; the bit's meaning (login)
# is INFERRED. Sent on the first InitZone of a session only.
INITZONE_FLAG_LOGIN = 0x0002
BRIDGE_LOAD_GATE = ('quests', 'daily')   # E12: always sent in bridge mode (see zone_args)
# E12 item 4: client opcodes this front reads (positions, ping, trigger, actions, zone jump, chat, InitZone ack, FinishLoading
# candidates) or answers with --client-replies; any other one is logged once per opcode ("UNHANDLED").
CLIENT_HANDLED = {632, 911, 603, 316, 119, 473, 117, 115, 527, 674, 499, 866, 133}   # 632 InitRequest starts the login burst
CLIENT_REPLIED = {677, 386, 580, 510, 646, 479}
# events lane: Talk 766 and the scene return / yield families are handled by bridge_front._events_client (this set only silences the 'UNHANDLED' log)
CLIENT_HANDLED |= {383}   # E24: chest click (bridge_front._duty_treasure_click)
CLIENT_HANDLED |= {766, 710, 486, 702, 921, 522, 791, 589, 872, 512, 147, 335, 175, 619, 186, 737, 438, 385}
# TerritoryType.Map (local TC sheet TerritoryType via tools/story/_msq_schema.py, read 2026-12-06) for LocationDiscovered 614
TERRITORY_MAP = {128: 11, 129: 12, 130: 13, 131: 14, 132: 2, 133: 3, 138: 18, 140: 20, 141: 21, 145: 22, 146: 23, 147: 24,
                 181: 11, 182: 13, 183: 2,     # E21: the opening territories (TerritoryType Column10 Map, territories-supplement.json, client-sheet)
                 148: 4, 152: 5}


def p_init_zone(territory, weather, pos, mode=0, seeds=(0, 0, 0), flags=0):
    # KAWARI InitZone; MEASURED: mode @0x15, seeds @0x16/@0x17/@0x18 (dispatcher prologue 0x17c0c04). mode != 0xFA => no unscrambling.
    if mode == 0xFA:
        raise ValueError('mode 0xFA would enable opcode obfuscation')
    b = bytearray(112)
    struct.pack_into('<HHHHIIHHBBBBI', b, 0, 0, territory, 0, 0, 0, 0, weather, flags & 0xFFFF, 0, mode, seeds[0], seeds[1], seeds[2])
    struct.pack_into('<fff', b, 0x50, *pos)
    return bytes(b)

def p_player_stats(hp, mp, level=1, class_job=7):
    # E5 (2026-12-06): level-scaled values from level_packets.player_stats (ParamGrow/ClassJob, index map MEASURED from
    # BaseParam.PacketIndex: Crit is index 18, not 20). Speeds = ParamGrow BaseSpeed[level], Haste 100: the client's own cast
    # factor stays exactly 1000 at any level. The E4 values below are kept only as the documented history.
    return lp.player_stats(level, hp, mp, class_job)


def p_player_stats_e4(hp, mp):
    v = [20, 20, 20, 20, 20, 20, hp, mp, 0, 0, 0] + [0] * 25          # KAWARI field order: str..pie, hp, mp, tp, gp, cp, ...
    # E4 (2026-12-06, MEASURED exe 0x895180/0xa72d60 + local BaseParam.exd): the client's own cast time is
    # base * (1000 + 130*(sub - SpellSpeed)/div)/1000 * Haste/100, attributes taken from this packet. Haste 0 made every
    # spell instant on the client, so its UseAction never opened the central cast bar. Index 25 = Haste (100),
    # 24 = Spell Speed, 23 = Skill Speed, 22 Determination, 20 Critical Hit, 15 Direct Hit, 12 Tenacity = ParamGrow sub
    # at level 1 (56).
    for i in (12, 15, 20, 22, 23, 24):
        v[i] = 56
    v[25] = 100
    return struct.pack('<36I', *v)

def p_update_class_info(class_id, level):
    return struct.pack('<BxHHHII', class_id, level, level, level, 0, 0)  # KAWARI

def p_container_info(seq, container):
    return struct.pack('<IIII', seq, 0, container, 0)                 # KAWARI: sequence, num_items, container, start_or_finish

def p_prepare_zoning(territory):
    return struct.pack('<IHHBBBBBBH', 0, territory, 0, 0, 0, 1, 1, 1, 8, 0)   # KAWARI values (fade_out 1, param_7 1, time 1, unk1 8)

def p_player_setup(c):
    # KAWARI PlayerStatus offsets (computed from the field list; partly corroborated by exe reads @0x2b4, @0x2c9, @0x323, @0x3de)
    b = bytearray(2848)
    struct.pack_into('<Q', b, 0x00, c['content_id'])
    struct.pack_into('<I', b, 0x18, c['actor_id'])
    b[0x7e] = 100; b[0x7f] = 5                                   # max_level, expansion
    b[0x83] = c['race']; b[0x84] = c['tribe']; b[0x85] = c['gender']
    # E20: +0x87 is the character's FIRST class (ClassJob row; REF Kawari PlayerSetup.first_class, the field after current_classjob_id).
    # Up to E19 this byte carried the ExpArrayIndex (THM 5 = ClassJob ARC), so the client took a THM for an archer: 雅雅凱 offered only
    # 65719 「如何加入咒術士行會」 and its Lua took the other-class branch (owner photo 2026-12-08, line 「若想學習其他職業的本領…」).
    b[0x86] = c['class_id']; b[0x87] = c.get('first_class') or c['class_id']
    # deity, nameday month/day, city-state (KAWARI order). Charamake (docs/original-client-charamake.md): the lobby record's
    # GuardianDeity/BirthMonth/Birthday and the class's ClassJob.StartingTown (Town row: 1 Limsa, 2 Gridania, 3 Ul'dah).
    b[0x88] = c.get('guardian', 1); b[0x89] = c.get('birth_month', 1); b[0x8a] = c.get('birth_day', 1); b[0x8b] = c.get('city_state', 3)
    for i in range(32):
        struct.pack_into('<H', b, 0x160 + 2 * i, c['level'])     # levels[32]
    b[0x323:0x343] = lb.fixed(c['name'], 32)
    # E7 (MEASURED handler 0x9ddf90: packet 0x865..0x867 -> PlayerState +0x50d..+0x50f): byte 0x866 bit 7 (PlayerStateFlag 15).
    # With it set, the job-manual notice path 0xeeb00 only marks the next manual id seen (0x97e3d0) and opens nothing; with it
    # clear the notice (「「元素量譜」開放了！」, agent 0x116 -> 0xeab020) opens and only a click (0xeab3e0) or a class change hides
    # it, so it stayed in every e6 frame. The flag's other readers (0x8e4980/0x8e5650 Lua-facing, 0x975504..) are not analysed.
    if c.get('tutorial_seen', 1):
        b[0x866] |= 0x80
    # E13 (INFERRED offset): HowTo seen bits. Kawari's PlayerStatus has howto[36] right after the discovery arrays; in TC the
    # discovery arrays end at 0x5e6 (0x3ea u16[160] + 0x52a u32[47], docs/original-client-travel-packets.md) and minions start at
    # 0x60b, so howto = 0x5e6..0x609. --howto-seen 1 marks every HowTo seen (the new-guide "?" notice over the character).
    # E19: the bitmap is 37 bytes (0x5e6..0x60a, work/e19/re-triggers MEASURED-STATIC); per-id bits from the rules' howtoSeen list
    # (CT 306 stores them), bit = id LSB-first (INFERRED, same order as the unlock-link mask).
    if c.get('howto_seen', 0):
        b[0x5e6:0x5e6 + 37] = bytes([0xff]) * 37
    for hid in c.get('howto_list') or ():
        hid = int(hid)
        if 0 <= hid < 37 * 8:
            b[0x5e6 + (hid >> 3)] |= 1 << (hid & 7)
    # E15 (work/lane-e15-re Q3, MEASURED): payload 0x363 (92 B) -> UIState+0x19e2c, the unlock-link bitmask GetActionStatus 0x8a0f20 tests
    # LSB-first (0xa4c310/0xa4c340); Action 5 Teleport = UnlockLink 4, Action 6 Return = UnlockLink 1 (TC Action sheet). Clear -> LogMessage
    # 573 「該技能還沒有學會。」. Default unlock links 1 and 4 (byte 0x363 |= 0x12); --unlock-links '' sends none.
    for link in c.get('unlock_links', (1, 4)):
        if 0 <= link < 92 * 8:
            b[0x363 + (link >> 3)] |= 1 << (link & 7)
    return bytes(b)

def p_player_spawn(c):
    # KAWARI PlayerSpawn (664 = MEASURED recorder size) with CommonSpawn at +0x20 (626 bytes).
    b = bytearray(664)
    struct.pack_into('<I4xQHHHH', b, 0, 1, c['content_id'], 0, 0, c['world_id'], c['world_id'])
    b[0x1b] = 47                                                 # online_status Online
    o = 0x20
    INVALID = 0xE0000000
    struct.pack_into('<I', b, o + 0x00, INVALID)                 # target_id
    struct.pack_into('<III', b, o + 0x40, c.get('director', 0), INVALID, INVALID)   # director (E26-duty: key only set by duty_wire spawnid, INFERRED), spawner, parent
    struct.pack_into('<II', b, o + 0x4c, c['hp'], c['hp'])
    struct.pack_into('<HH', b, o + 0x5a, c['mp'], c['mp'])
    struct.pack_into('<HH', b, o + 0x60, 0, quant_rot(c['rot']))  # model_chara 0 (player), rotation
    b[o + 0x6e] = 0                                              # spawn_index
    b[o + 0x6f] = 1                                              # mode Normal
    b[o + 0x71] = 1; b[o + 0x72] = 4                             # object kind Player / sub kind 4
    b[o + 0x73] = c.get('voice', 1) & 0xFF                       # voice (charamake: the CharaMake Voice value)
    b[o + 0x76] = c['level']; b[o + 0x77] = c['class_id']
    struct.pack_into('<fff', b, o + 0x1f0, *c['pos'])
    b[o + 0x232:o + 0x252] = lb.fixed(c['name'], 32)
    b[o + 0x252:o + 0x26c] = bytes(c['customize'])
    if c.get('gear') and c.get('gear_list') is not None:          # charamake: the selected record's TC starter weapon + race clothes
        bf.dress(memoryview(b)[0x20:0x20 + 626], c['gear_main'], c['gear_off'], c['gear_list'])
    elif c.get('gear'):                                          # E4: THM Lv1 start gear (bridge_front.dress_player)
        b = bytearray(bf.dress_player(bytes(b)))
    return bytes(b)

# ---------------------------------------------------------------- connection
class ZoneConn:
    def __init__(self, zs, sock, addr, n):
        self.zs, self.s, self.addr, self.n = zs, sock, addr, n
        self.a = zs.a; self.log = zs.log
        self.rx = zs.log.binfile('z%d-p%d-rx' % (n, zs.a.zone_port)); self.tx = zs.log.binfile('z%d-p%d-tx' % (n, zs.a.zone_port))
        self.kind = None; self.actor = zs.a.dummy_actor_id; self.stage = 'new'; self.lock = threading.Lock()
        self.ipc_count = 0; self.spawn_by_timeout = False; self.respawned = False
        self.e3 = bf.BridgeConn(self) if getattr(zs.a, 'bridge', 0) else e3.E3(self)

    def L(self, s): self.log('[z%d %s] %s' % (self.n, self.kind or '?', s))

    def send(self, segs, what):
        conn_type = 2 if self.kind == 'chat' else 1
        b = lb.build_bundle(segs, conn_type)
        with self.lock:
            self.tx.write(b); self.tx.flush()
            self.L('SEND %s bundle size=%d segs=%d hex=%s' % (what, len(b), len(segs), b[:0x28 + 0x30].hex()))
            self.s.sendall(b)

    def ipc(self, name, payload, opcode=None, src=None):
        # src = segment source actor. MEASURED: every zone handler gets the source actor in ecx, so NPC packets must carry
        # the NPC's id here (Kawari spawn_actor does the same). Default: the player.
        op = opcode if opcode is not None and name not in self.zs.overrides else self.zs.opcode(name)
        exp = OPS[name][1] if name in OPS else None
        if exp is not None and len(payload) != exp:
            raise AssertionError('%s payload %d != %d' % (name, len(payload), exp))
        if op in SCRAMBLED and self.stage not in ('zone_sent', 'spawned'):
            raise AssertionError('%s (opcode %d) is in the scrambled set and InitZone has not been sent yet' % (name, op))
        src = self.actor if src is None else src
        seg = lb.build_segment(3, lb.build_ipc(op, payload, self.a.zone_ipc_option), src, self.actor)
        self.send([seg], '%s(op %d, %d B%s)' % (name, op, len(payload), '' if src == self.actor else ', src=%#x' % src))

    # -- protocol
    def on_setup(self, d, conn_type):
        # Stage B3 log: only the client's first bundle carries a connection type (3 on lobby), later ones are 0.
        # Anything but 2 is handled as zone so an unexpected value cannot dead-end the sequence.
        self.kind = 'chat' if conn_type == 2 else 'zone'
        sid = parse_setup(d)
        self.L('SETUP conn_type=%d%s actor_string=%r (lobby gave %d) raw=%s' % (
            conn_type, '' if conn_type in (1, 2) else ' (UNEXPECTED, treated as zone)', sid, self.a.dummy_actor_id, d.hex()))
        try:
            if int(sid) != self.a.dummy_actor_id:
                self.L('  note: Setup actor id differs from GameLoginReply actor id; using the lobby one')
        except ValueError:
            pass
        self.send([seg_keepalive_req()], 'KeepAliveRequest')
        self.send([seg_initialize(self.actor)], 'Initialize(actor=%#x)' % self.actor)
        if self.kind == 'chat':
            op, size = CHAT_LOGIN_REPLY
            seg = lb.build_segment(3, lb.build_ipc(op, bytes(size), self.a.zone_ipc_option), self.actor, self.actor)
            self.send([seg], 'ChatLoginReply(op %d)' % op)
        else:
            self.stage = 'init_sent'
            if self.a.eager:
                self.L('EAGER: sending login burst without waiting for the client InitRequest')
                self.burst_a('eager')

    def client_event(self, op, payload_len, why):
        """Called for every client IPC on the zone connection (op None = undecodable compressed bundle)."""
        if self.kind != 'zone':
            return
        if self.stage == 'init_sent':
            if self.a.init_opcode and op not in (None, self.a.init_opcode):
                return
            self.burst_a('client %s' % why)
        elif self.stage == 'zone_sent':
            if op is not None and (op in self.a.finish_opcodes or payload_len == 72):
                self.burst_b('FinishLoading candidate op=%s len=%s' % (op, payload_len))
        elif self.stage == 'spawned' and self.spawn_by_timeout and not self.respawned:
            if op is not None and (op in self.a.finish_opcodes or payload_len == 72):
                # the blind timeout spawn may have come before the client finished loading: send it once more
                self.respawned = True
                self.L('RESPAWN: FinishLoading candidate op=%s len=%s arrived after the timeout spawn' % (op, payload_len))
                self.ipc('PlayerSpawn', p_player_spawn(self.zs.chara))
                self.L('BURST-B done (respawn after FinishLoading)')

    def burst_a(self, why):
        if self.stage not in ('init_sent',):
            return
        z = self.zs; c = z.chara
        self.L('BURST-A (login data + InitZone) trigger: %s' % why)
        self.e3.before_burst()
        skip = self.a.skip
        if z.opcode('InitResponse') and 'InitResponse' not in skip:
            self.ipc('InitResponse', struct.pack('<QII', 0, self.actor, 0))
        inv = None
        if 'ContainerInfo' not in skip:
            # items lane: the real inventory of the rules host (taken now, so it is the state after the last zone). Without the rules
            # link, or when it does not answer, the old 23 empty ContainerInfo go out unchanged.
            inv = bf.LINK.request_inventory(10) if getattr(self.a, 'bridge', 0) and bf.LINK is not None else None
            if inv:
                for name, opc, payload in flow.login_batches(inv, CONTAINERS, log=self.L):
                    self.ipc(name, payload, opcode=opc)
                if hasattr(self.e3, 'set_inventory'):
                    self.e3.set_inventory(inv)
            else:
                for i, cont in enumerate(CONTAINERS):
                    self.ipc('ContainerInfo', p_container_info(i, cont))
        if 'PlayerStats' not in skip:
            self.ipc('PlayerStats', p_player_stats(c['hp'], c['mp'], c['level'], c['class_id']))
        # E17 (read now): the flight state (open zones, sets, fly quests) is asked for before PlayerSetup / InitZone; E19: DEFAULT ON (flight_front.on),
        # OF_FLIGHT=0 = no request and the E16 PlayerSetup / InitZone bytes (test_e17_flight.py). OF_DIVE=1 adds UnlockLink 340.
        e17_fly = bf.ffl is not None and bf.ffl.on('OF_FLIGHT')
        e17_dive = os.environ.get('OF_DIVE') == '1' and bf.ffl is not None
        fstate = None
        if e17_fly:
            fstate = bf.LINK.request_flight(10) if getattr(self.a, 'bridge', 0) and hasattr(bf.LINK, 'request_flight') else None
            self.e3.flight_state = fstate
            self.L('E17 flight state at login: %s' % (fstate,))
        # E19 world task 2: the mount unlock list (PlayerSetup 0x2cc, 41 B, bit = Mount.Order; MEASURED-STATIC copy 0x9df566 -> PlayerState+0x2ed) from
        # the rules' travel-state mountOrders (RunService.TravelSync: the unlocked Mount rows' Order). Default ON; OF_MOUNT_LIST=0 = none (E16 bytes).
        mount_orders = []
        want_orders = os.environ.get('OF_MOUNT_LIST', '1') != '0'
        # With the chapter host, the pilot enables movement. Only a completed
        # teaching or its persisted quest receipt enables the player's skill.
        lesson = e17_dive and os.environ.get('OF_MSQ_BATCH') == '1'
        tstate = None
        if (want_orders or lesson) and getattr(self.a, 'bridge', 0) and hasattr(bf.LINK, 'request_travel'):
            tstate = bf.LINK.request_travel(10, receiver=self.e3)
            if want_orders:
                mount_orders = [int(o) for o in (tstate or {}).get('mountOrders') or [] if 0 <= int(o) <= tp.MOUNT_ORDER_MAX]
                self.L('E19 MOUNTS login unlock list: rows %s orders %s' % ((tstate or {}).get('mounts'), mount_orders))
        if lesson:
            e17_dive = isinstance(tstate, dict) and tstate.get('diveUnlocked') is True
        if 'PlayerSetup' not in skip:
            ps = p_player_setup(c)
            if e17_fly or e17_dive:
                ps = bf.ffl.patch_player_setup(ps, fstate if e17_fly else None, dive=e17_dive)
            if mount_orders:
                b = bytearray(ps)
                for o in mount_orders:
                    tp.ps_set_mount(b, o)
                ps = bytes(b)
            # store lane (OF_STORE=1): minions 0x60b, glasses 0x2fd, unlock links 0x363, orchestrion 0x9dd, mounts 0x2cc from StoreHost.Sync
            if bf.stf is not None and bf.stf.enabled('OF_STORE') and getattr(self.a, 'bridge', 0) and hasattr(bf.LINK, 'request_store'):
                sstate = bf.LINK.request_store(10)
                self.e3.store_state = sstate
                ps = bf.stf.patch_player_setup(ps, sstate)
                self.L('STORE login unlock lists: %s' % ({k: (sstate or {}).get(k) for k in ('minions', 'orchestrion', 'glassesStyles', 'unlockLinks', 'balance')},))
            if (getattr(self.a, 'bridge', 0) and bf.dwr is not None and bf.dwr.on('finder')
                    and hasattr(bf.LINK, 'request_content')):
                rows = bf.LINK.request_content(self.e3, timeout=2)
                if rows is not None:
                    ps = bf.dwr.content_setup(ps, rows)
                    self.L('DUTY login PlayerSetup unlocked IC %s' % sorted(rows))
                else:
                    self.L('DUTY login content missing; defer to FinishZoning')
            self.ipc('PlayerSetup', ps)
        if 'UpdateClassInfo' not in skip:
            self.ipc('UpdateClassInfo', p_update_class_info(c['class_id'], c['level']))
        if 'PrepareZoning' not in skip:
            self.ipc('PrepareZoning', p_prepare_zoning(self.a.territory))
        if 'Initialize2' not in skip:
            self.send([seg_initialize(self.actor)], 'Initialize(again, as Kawari before InitZone)')
        # E19 world task 1: the territory's weather now (weather_front, WeatherRate draw, MEASURED-STATIC 0xc85b50 algorithm); OF_WEATHER=0 = --weather
        wz, wsrc = wf.zone_weather(self.a.territory, self.a.weather)
        self.e3.weather_sent = (int(self.a.territory), wz)
        self.L('WEATHER login InitZone territory %s weather %s (%s)' % (self.a.territory, wz, wsrc))
        iz = p_init_zone(self.a.territory, wz, c['pos'], 0, flags=self.a.initzone_flags)
        if e17_fly:
            can = bf.ffl.flight_open(fstate, int(self.a.territory))
            self.e3.flight_open_now = can
            iz = bf.ffl.initzone_with_flight(iz, can)
            self.L('E17 login InitZone flag 0x10 %s (territory %s)' % ('SET' if can else 'clear', self.a.territory))
        self.ipc('InitZone', iz)
        self.stage = 'zone_sent'
        self.e3.after_initzone()
        for nm in ('UnkZoneLoad1', 'UnkZoneLoad2'):
            if z.opcode(nm) and nm not in skip:
                self.ipc(nm, bytes(OPS[nm][1]))
        self.L('BURST-A done; waiting for FinishLoading (opcodes %s or 72-byte payload), timeout %ss' % (sorted(self.a.finish_opcodes), self.a.spawn_timeout))
        if self.a.spawn_timeout > 0:
            threading.Thread(target=self._spawn_timer, daemon=True).start()

    def _spawn_timer(self):
        t0 = time.time()
        while time.time() - t0 < self.a.spawn_timeout and not self.zs.stop.is_set():
            if self.stage != 'zone_sent':
                return
            time.sleep(0.2)
        if self.stage == 'zone_sent' and not self.zs.stop.is_set():
            try:
                self.spawn_by_timeout = True
                self.burst_b('TIMEOUT %ss after InitZone (no FinishLoading recognised)' % self.a.spawn_timeout)
            except OSError as e:
                self.L('spawn timer send failed %r' % e)

    def burst_b(self, why):
        if self.stage != 'zone_sent':
            return
        self.stage = 'spawned'
        self.L('BURST-B (PlayerSpawn) trigger: %s' % why)
        self.ipc('PlayerSpawn', p_player_spawn(self.zs.chara))
        self.L('BURST-B done: the player should now stand in territory %d' % self.a.territory)
        self.e3.after_spawn()

    def on_segment(self, sg, conn_type):
        t = sg['type']; d = sg['data']
        self.L('SEG type=%d(%s) size=%d src=%#x dst=%#x%s' % (t, lb.SEG_NAMES.get(t, '?'), sg['size'], sg['src'], sg['dst'], ' TRUNCATED' if sg['bad'] else ''))
        if t == 1:
            self.on_setup(d, conn_type)
        elif t == 7:
            self.send([lb.build_segment(8, d[:8])], 'KeepAliveResponse')
        elif t == 8:
            self.L('  KeepAliveResponse %s' % d[:8].hex())
        elif t == 3:
            self.ipc_count += 1
            op = u16(d, 2) if len(d) >= 4 else -1
            pay = d[16:]
            info = self.zs.client_info.get(op)
            self.L('IPC#%d op=%d len=%d known=%s hdr=%s' % (self.ipc_count, op, len(pay), info, d[:16].hex()))
            self.L('  hex=%s' % pay[:512].hex())
            self.client_event(op, len(pay), 'IPC op %d' % op)
            if self.kind == 'zone':
                self.e3.on_client_ipc(op, pay)
                self.client_reply(op, pay)
        else:
            self.L('  data=%s' % d.hex())

    def client_reply(self, op, pay):
        """E12 item 4: optional replies to the login list requests and map discovery (docs/original-client-travel-packets.md,
        builders in travel_packets.py; handlers MEASURED, live effect checked per run); unknown opcodes logged once each."""
        on = getattr(self.a, 'client_replies', 'off') == 'on'
        if op not in CLIENT_HANDLED and not (on and op in CLIENT_REPLIED):
            seen = self.zs.__dict__.setdefault('unhandled_seen', set())
            if op not in seen:
                seen.add(op)
                self.L('UNHANDLED client op=%d len=%d (first of its kind; later ones not logged here)' % (op, len(pay)))
            elif os.environ.get('OF_DUTY') == '1':
                # E24 (coordinator: owner chest click op 383 was logged once only): in duty runs every later unhandled op is logged with its payload
                self.L('UNHANDLED client op=%d len=%d hex=%s (repeat, OF_DUTY=1)' % (op, len(pay), pay[:64].hex()))
            return
        if not on or op not in CLIENT_REPLIED or self.stage not in ('zone_sent', 'spawned'):
            return
        try:
            if op == tp.C_SOCIAL_LIST:
                self.ipc('SocialList', tp.p_social_list_reply(tp.decode_social_list_request(pay)), opcode=tp.S_SOCIAL_LIST)
            elif op == tp.C_BLACKLIST:
                self.ipc('Blacklist', tp.p_blacklist_reply(pay[1] if len(pay) > 1 else 0), opcode=tp.S_BLACKLIST)
            elif op == tp.C_LINKSHELLS:
                self.ipc('Linkshells', tp.p_linkshells_reply(), opcode=tp.S_LINKSHELLS)
            elif op == tp.C_SEARCH_INFO:
                self.ipc('UpdateSearchInfo', tp.p_search_info_reply(), opcode=tp.S_UPDATE_SEARCH_INFO)
            elif op == tp.C_FREE_COMPANY:
                self.ipc('FreeCompanyInfo', tp.p_free_company_reply(), opcode=tp.S_FREE_COMPANY_INFO)
            elif op == tp.C_NEW_DISCOVERY:
                m = TERRITORY_MAP.get(self.a.territory)
                if m is None:
                    self.L('REPLY 479 -> none: no TerritoryType.Map for territory %d in TERRITORY_MAP' % self.a.territory); return
                self.ipc('LocationDiscovered', tp.p_location_discovered(m), opcode=tp.S_LOCATION_DISCOVERED)
            self.L('REPLY client op %d answered (--client-replies on)' % op)
        except Exception as e:      # a reply must never end the connection
            self.L('REPLY client op %d failed: %r' % (op, e))

    def run(self):
        self.L('ACCEPT from %s' % (self.addr,))
        buf = b''; self.s.settimeout(1.0)
        while not self.zs.stop.is_set():
            try:
                d = self.s.recv(65536)
            except socket.timeout:
                continue
            except OSError as e:
                self.L('RECV error %r' % e); break
            if not d:
                break
            self.rx.write(d); self.rx.flush(); buf += d
            while len(buf) >= lb.BUNDLE_HDR:
                h = lb.parse_bundle_header(buf)
                if not (lb.BUNDLE_HDR <= h['size'] <= lb.MAX_BUNDLE):
                    self.L('DESYNC size=%d hex=%s' % (h['size'], buf[:256].hex())); buf = b''; break
                if len(buf) < h['size']:
                    break
                b, buf = buf[:h['size']], buf[h['size']:]
                self.L('BUNDLE %s' % h)
                try:
                    body = self.body(b, h)
                    if body is None:
                        self.client_event(None, None, 'undecodable compressed bundle')
                        continue
                    segs, used = lb.split_segments(body, h['count'])
                    for sg in segs:
                        self.on_segment(sg, h['conn'])
                except Exception:
                    self.L('HANDLER ERROR ' + traceback.format_exc().replace('\n', ' | '))
        self.e3.close()
        self.L('CLOSE stage=%s ipc=%d' % (self.stage, self.ipc_count))

    def body(self, b, h):
        body = b[lb.BUNDLE_HDR:h['size']]
        if h['comp'] == 2 and h['usize'] == len(body):
            # MEASURED (0x1bed95b / 0x1c339fb): when Oodle does not shrink the data the client keeps it raw but still
            # marks +0x21 = 2 with +0x24 = raw size. Readable as-is.
            self.L('  comp=2 with usize == body size: raw fallback, parsed as plain')
            return body
        if h['comp'] == 2:
            self.L('  COMPRESSED comp=2 usize=%d body=%d: Oodle, cannot decode (is E1_NO_OODLE_SEND patch active?)' % (h['usize'], len(body)))
            return None
        return lb.bundle_body(b, h, self.L)

# ---------------------------------------------------------------- server
DEFAULT_HP, DEFAULT_MP = 100, 10000      # = the --hp / --mp defaults; a selected character in a town (rules hp 0) starts here

class ZoneServer:
    def __init__(self, a, log, stop):
        self.a, self.log, self.stop = a, log, stop
        self.conn_no = 0; self.lock = threading.Lock()
        self.overrides = dict(a.opcode)
        self.client_info = load_client_info()
        cz = lb.DEFAULT_CUSTOMIZE
        self.chara = dict(name=a.character_name, content_id=a.dummy_content_id, actor_id=a.dummy_actor_id, world_id=a.world_id,
                          class_id=a.char_class, exp_index=a.exp_index, level=a.char_level, race=cz[0], tribe=cz[4], gender=cz[1],
                          customize=cz, hp=a.hp, mp=a.mp, pos=a.pos, rot=a.rot, gear=not getattr(a, 'no_player_gear', False),
                          first_class=getattr(a, 'first_class', 0) or a.char_class,
                          tutorial_seen=getattr(a, 'tutorial_seen', 1), howto_seen=getattr(a, 'howto_seen', 0),
                          unlock_links=tuple(int(x) for x in str(getattr(a, 'unlock_links', '1,4')).split(',') if x.strip().isdigit()))

    def opcode(self, name):
        return self.overrides.get(name, OPS[name][0])

    def select(self, v):
        """Charamake (docs/original-client-charamake.md): the lobby's GameLogin picked a lobby record (chara_lobby.CharaLobby.select,
        called before GameLoginReply is sent). This character is what the next zone connection shows. With --bridge the rules
        host attaches/creates the matching career and returns the entry point; without it the class's TC start city is used."""
        import chara_lobby as cl
        z = cl.zone_chara(v, DEFAULT_HP, DEFAULT_MP)
        a = self.a
        m = None
        if getattr(a, 'bridge', 0) and bf.LINK is not None:
            m = bf.select_character(a, z, hp0=DEFAULT_HP, mp0=DEFAULT_MP)    # raises before anything here changes: the lobby refuses the login
            inv = getattr(bf.LINK, 'inventory', None)
            if inv and inv.get('equipped'):      # items lane: the spawn wears what the inventory has equipped (same values as the charamake record for a new character)
                z['gear_main'], z['gear_off'], z['gear_list'] = flow.spawn_models(inv['equipped'])
        elif z['start_territory'] and z['start_pos'] and not v['career_exists']:
            a.territory = z['start_territory']; a.pos = tuple(z['start_pos'])
        a.dummy_actor_id, a.dummy_content_id = z['actor_id'], z['content_id']
        a.character_name, a.char_class, a.exp_index = z['name'], z['class_id'], z['exp_index']
        if m is None:
            a.char_level = z['level']; a.hp, a.mp = z['hp'], z['mp']
        self.chara['first_class'] = getattr(a, 'first_class', 0) or z['class_id']     # E20: PlayerSetup +0x87
        for k in ('name', 'content_id', 'actor_id', 'world_id', 'class_id', 'exp_index', 'race', 'tribe', 'gender', 'customize',
                  'voice', 'guardian', 'birth_month', 'birth_day', 'city_state', 'gear_main', 'gear_off', 'gear_list'):
            self.chara[k] = z[k]
        self.chara.update(pos=a.pos, rot=a.rot, hp=a.hp, mp=a.mp, level=a.char_level)
        self.chara['howto_list'] = list((m or {}).get('howtoSeen') or [])
        # E18: one world per server: PlayerSpawn home/current world (+0x14/+0x16, HUD top-right reads the TC World row) and the party list
        # use the lobby's world (default 4033 巴哈姆特), also for records saved with the old 63 (the lobby file is never rewritten for this)
        self.chara['world_id'] = getattr(a, 'world_id', self.chara['world_id'])
        self.log('CHARA SELECT %s class %s Lv%s -> territory %s pos %s (%s)' % (
            z['name'], z['class_id'], a.char_level, a.territory, a.pos, 'rules entered %s' % json.dumps(m, ensure_ascii=False) if m else 'no rules bridge'))

    def serve(self, ready=None):
        s = socket.socket()
        if hasattr(socket, 'SO_EXCLUSIVEADDRUSE'):
            s.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        try:
            s.bind((self.a.zone_host, self.a.zone_port))
        except OSError as e:
            self.log('BINDFAIL zone %d %r' % (self.a.zone_port, e)); return
        s.listen(8); s.settimeout(0.5)
        self.log('LISTEN %s:%d zone/chat' % (self.a.zone_host, s.getsockname()[1]))
        if ready: ready()
        while not self.stop.is_set():
            try:
                c, addr = s.accept()
                c.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)    # E10 stutter check: no Nagle delay on the zone stream
            except socket.timeout:
                continue
            except OSError:
                break
            with self.lock:
                self.conn_no += 1; n = self.conn_no
            def runner(c=c, addr=addr, n=n):
                try:
                    ZoneConn(self, c, addr, n).run()
                except Exception:
                    self.log('[z%d] CONN ERROR %s' % (n, traceback.format_exc().replace('\n', ' | ')))
                finally:
                    try: c.close()
                    except OSError: pass
            threading.Thread(target=runner, daemon=True).start()
        s.close()

def load_client_info():
    p = os.path.join(HERE, '..', '..', 'data', 'original-client', 'opcodes-tc-7.3.json')
    names = {911: 'UpdatePosition', 355: 'InventoryModify', 603: 'UpdatePositionInstance(likely)', 316: 'Ping(live)',
             119: 'ClientTrigger(live)', 632: 'InitRequest(live)', 866: 'FinishLoading(live)', 473: 'ActionRequest(E3)',
             117: 'ActionRequestPos(E3)', 115: 'ActionRequestTargetPos(E3)', 499: 'ZoneInitAck(E3 0x1bcbfc0)'}
    try:
        d = json.load(open(p, encoding='utf-8'))
    except OSError:
        return {}
    out = {}
    for e in d.get('client_zone', []):
        out.setdefault(e['opcode'], '%s%dB' % (names.get(e['opcode'], '') + ':' if e['opcode'] in names else '', e['payload_size']))
    for op, nm in names.items():          # opcodes seen live but absent from the static send-site table (e.g. 316, 632, 499)
        out.setdefault(op, nm)
    return out

# ---------------------------------------------------------------- entry point
def zone_args(argv):
    ap = argparse.ArgumentParser(description='Stage C: lobby (lobby_b) + zone/chat server, loopback only.', add_help=True)
    ap.add_argument('--zone-port', type=int, default=54995)
    ap.add_argument('--zone-ipc-option', type=int, default=0, help='IPC header u16 @+8 for zone/chat (Kawari 0)')
    ap.add_argument('--weather', type=int, default=2)
    ap.add_argument('--pos', default='-144.305,-3.155,-163.06', help="spawn x,y,z (Ul'dah aetheryte 9 pop range 3693863, data/territories/travel-index.json)")
    ap.add_argument('--rot', type=float, default=0.0)
    ap.add_argument('--hp', type=int, default=100)
    ap.add_argument('--mp', type=int, default=10000)
    ap.add_argument('--exp-index', type=int, default=5, help='ClassJob.ExpArrayIndex of --char-class (THM = 5: TC ClassJob row 7 physical Column4; BLM 25 also 5, CNJ 6, GLA 1)')
    ap.add_argument('--eager', action='store_true', help='send the login burst right after Initialize')
    ap.add_argument('--init-opcode', type=int, default=0, help='only this client opcode starts the login burst (0 = first client IPC)')
    ap.add_argument('--finish-opcodes', default='133,866', help='client opcodes treated as FinishLoading (also any 72-byte payload)')
    ap.add_argument('--spawn-timeout', type=float, default=20.0, help='send PlayerSpawn this long after InitZone if no FinishLoading; 0 = never')
    ap.add_argument('--opcode', action='append', default=[], help='NAME=N override/enable, e.g. InitResponse=632')
    ap.add_argument('--skip', default='', help='comma list of packets to leave out (ContainerInfo,PlayerStats,PlayerSetup,UpdateClassInfo,PrepareZoning,Initialize2,...)')
    e3.add_args(ap)
    ap.add_argument('--bridge', type=int, default=0, help='E4: port of the .NET rules host on 127.0.0.1 (src/Reimagined.OriginalFront); 0 = off')
    ap.add_argument('--bridge-gauge', type=int, default=1, help='E6: send ActorGauge 987 from the rules element state (0 = never)')
    ap.add_argument('--bridge-player-utility', default='queue', choices=('queue', 'effect', 'off'),
                    help='E6: the player oGCDs: queue = the client runs them itself via the native queue (0x750); effect = server Effect seq 0 (e6a: breaks the client queue); off = log only')
    ap.add_argument('--bridge-player-cast', default='queue', choices=('queue', 'actorcast', 'none'), help='E4: native cast via the E4_CAST_QUEUE patch, server ActorCast, or none')
    ap.add_argument('--initzone-flags', type=lambda v: int(v, 0), default=INITZONE_FLAG_LOGIN,
                    help='E7: InitZone u16 @0x12 on the login InitZone (0x0002 = login path: PartyList members show their own names)')
    ap.add_argument('--unlock-links', default='1,4', help='E15: unlock-link bits set in PlayerSetup 0x363 (1 Return, 4 Teleport); empty = none')
    ap.add_argument('--howto-seen', type=int, default=0, help='E13: PlayerSetup 0x5e6..0x609 (HowTo bits, INFERRED offset) all set')
    ap.add_argument('--tutorial-seen', type=int, default=1, help='E7: PlayerSetup byte 0x866 bit 7 (job-manual notices are marked seen, not opened)')
    ap.add_argument('--bridge-shot-trigger', default='', help='E7: file the front appends a line to when an ally acts (capture_window.py --trigger)')
    ap.add_argument('--bridge-shot-on', default='ally', choices=('ally', 'move', 'both'),
                    help='E11: what asks the capture loop for a burst: ally actions (E7), the start of each native player MoveTo walk, or both')
    ap.add_argument('--bridge-effect-hold', type=int, default=0, help='E7: hold a player Effect (seq > 0) until the estimated client cast end (e7e: estimate late, lengthens the lock; off by default)')
    ap.add_argument('--bridge-native-raise', default='off', choices=('off', 'a', 'b', 'c', 'cycle'),
                    help='E10: raised allies stand up in place (a = AC 200, b = AC 81, then SetMode 1; c = SetMode 1 then AC 81; cycle = a, b, c in turn) instead of the E7 respawn')
    ap.add_argument('--bridge-native-player-death', type=int, default=0,
                    help='E10 (opt-in): the player falls natively (AC 14 + SetMode 2) and, with --bridge-native-raise, stands up when the rules revive it; the client shows its home-point dialog after 3 s')
    ap.add_argument('--client-replies', default='off', choices=('off', 'on'),
                    help='E12: answer client 677/386/580/510/646 (login list requests) and 479 (map discovery -> 614); off by default')
    ap.add_argument('--no-player-gear', action='store_true', help='E4: leave the player undressed (no THM start gear)')
    za, rest = ap.parse_known_args(argv)
    e3.finish_args(za, ap)
    # E12 (MEASURED e12-a2..a7): without the four quest/daily gate packets (398/503/682/698) the client waits ~46 s at
    # loading and afterwards never requests a queued action ("無法指定目標。"); with them LOADWAIT is ~1 s and every intent
    # gets its 473. The rules bridge always needs a playable client, so bridge mode sends them whatever --e3-load says.
    za.load_gate_added = sorted(set(BRIDGE_LOAD_GATE) - za.e3_load) if za.bridge else []
    if za.bridge:
        za.e3_load = za.e3_load | set(BRIDGE_LOAD_GATE)
    za.pos = tuple(float(x) for x in za.pos.split(','))
    za.finish_opcodes = {int(x) for x in za.finish_opcodes.split(',') if x.strip()}
    za.skip = {x.strip() for x in za.skip.split(',') if x.strip()}
    ov = {}
    for o in za.opcode:
        k, v = o.split('=', 1)
        if k not in OPS: ap.error('unknown packet name %s' % k)
        ov[k] = int(v, 0)
    za.opcode = ov
    if za.zone_port in (54992, 54993, 54994, 80, 443, 17431):
        ap.error('zone port collides with a lobby/log-only port or the reserved 17431')
    return za, rest

def main(argv=None, ready=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    za, rest = zone_args(argv)
    if za.bridge:
        if za.bridge in (17431, 54994, 54995):
            raise SystemExit('bridge port reserved')
        bf.start_link(za, lambda s: print(s, flush=True))   # entry territory/position come from the rules
    lobby_argv = rest + ['--zone-port', str(za.zone_port)]
    holder = {}
    def lobby_ready(sh):
        a = sh.args
        for k, v in vars(za).items():
            setattr(a, k, v)
        a.zone_host = a.zone_host if hasattr(a, 'zone_host') else '127.0.0.1'
        zs = ZoneServer(a, sh.log, sh.stop); holder['zs'] = zs
        if getattr(sh, 'chara', None) is not None:      # charamake: GameLogin selects the lobby record this zone serves
            sh.chara.select_hooks.append(zs.select)
        sh.log('START stage C zone args=%r opcodes=%s' % (vars(za), {k: zs.opcode(k) for k in OPS}))
        try:    # E26-intro: the quest switches of this session, once per front start (the rules host prints the same line)
            import intro_tour; sh.log(intro_tour.switch_line())
        except ImportError:   # pragma: no cover
            pass
        if za.load_gate_added:
            sh.log('LOAD GATE bridge mode adds %s to --e3-load (E12: without them the client never requests queued actions)' % za.load_gate_added)
        ev = threading.Event()
        threading.Thread(target=zs.serve, args=(ev.set,), daemon=True).start()
        ev.wait(3)
        if ready: ready(sh, zs)
    sh = lb.main(lobby_argv, ready=lobby_ready)
    time.sleep(0.6)    # zone accept loop polls stop every 0.5 s
    return sh, holder.get('zs')

if __name__ == '__main__':
    main()
