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
import level_packets as lp  # noqa: E402  (stage E5 level-scaled PlayerStats / level-up, docs/original-client-play.md)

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
    b[0x86] = c['class_id']; b[0x87] = c['exp_index']            # current_job (ClassJob row), current_class (exp array index)
    b[0x88] = 1; b[0x89] = 1; b[0x8a] = 1; b[0x8b] = 3           # deity, nameday month/day, city-state (3 = Ul'dah, INFERRED)
    for i in range(32):
        struct.pack_into('<H', b, 0x160 + 2 * i, c['level'])     # levels[32]
    b[0x323:0x343] = lb.fixed(c['name'], 32)
    # E7 (MEASURED handler 0x9ddf90: packet 0x865..0x867 -> PlayerState +0x50d..+0x50f): byte 0x866 bit 7 (PlayerStateFlag 15).
    # With it set, the job-manual notice path 0xeeb00 only marks the next manual id seen (0x97e3d0) and opens nothing; with it
    # clear the notice (「「元素量譜」開放了！」, agent 0x116 -> 0xeab020) opens and only a click (0xeab3e0) or a class change hides
    # it, so it stayed in every e6 frame. The flag's other readers (0x8e4980/0x8e5650 Lua-facing, 0x975504..) are not analysed.
    if c.get('tutorial_seen', 1):
        b[0x866] |= 0x80
    return bytes(b)

def p_player_spawn(c):
    # KAWARI PlayerSpawn (664 = MEASURED recorder size) with CommonSpawn at +0x20 (626 bytes).
    b = bytearray(664)
    struct.pack_into('<I4xQHHHH', b, 0, 1, c['content_id'], 0, 0, c['world_id'], c['world_id'])
    b[0x1b] = 47                                                 # online_status Online
    o = 0x20
    INVALID = 0xE0000000
    struct.pack_into('<I', b, o + 0x00, INVALID)                 # target_id
    struct.pack_into('<III', b, o + 0x40, 0, INVALID, INVALID)   # director, spawner, parent
    struct.pack_into('<II', b, o + 0x4c, c['hp'], c['hp'])
    struct.pack_into('<HH', b, o + 0x5a, c['mp'], c['mp'])
    struct.pack_into('<HH', b, o + 0x60, 0, quant_rot(c['rot']))  # model_chara 0 (player), rotation
    b[o + 0x6e] = 0                                              # spawn_index
    b[o + 0x6f] = 1                                              # mode Normal
    b[o + 0x71] = 1; b[o + 0x72] = 4                             # object kind Player / sub kind 4
    b[o + 0x73] = 1                                              # voice
    b[o + 0x76] = c['level']; b[o + 0x77] = c['class_id']
    struct.pack_into('<fff', b, o + 0x1f0, *c['pos'])
    b[o + 0x232:o + 0x252] = lb.fixed(c['name'], 32)
    b[o + 0x252:o + 0x26c] = bytes(c['customize'])
    if c.get('gear'):                                            # E4: THM Lv1 start gear (bridge_front.dress_player)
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
        if 'ContainerInfo' not in skip:
            for i, cont in enumerate(CONTAINERS):
                self.ipc('ContainerInfo', p_container_info(i, cont))
        if 'PlayerStats' not in skip:
            self.ipc('PlayerStats', p_player_stats(c['hp'], c['mp'], c['level'], c['class_id']))
        if 'PlayerSetup' not in skip:
            self.ipc('PlayerSetup', p_player_setup(c))
        if 'UpdateClassInfo' not in skip:
            self.ipc('UpdateClassInfo', p_update_class_info(c['class_id'], c['level']))
        if 'PrepareZoning' not in skip:
            self.ipc('PrepareZoning', p_prepare_zoning(self.a.territory))
        if 'Initialize2' not in skip:
            self.send([seg_initialize(self.actor)], 'Initialize(again, as Kawari before InitZone)')
        self.ipc('InitZone', p_init_zone(self.a.territory, self.a.weather, c['pos'], 0,
                                         flags=self.a.initzone_flags))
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
        else:
            self.L('  data=%s' % d.hex())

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
                          tutorial_seen=getattr(a, 'tutorial_seen', 1))

    def opcode(self, name):
        return self.overrides.get(name, OPS[name][0])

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
    ap.add_argument('--tutorial-seen', type=int, default=1, help='E7: PlayerSetup byte 0x866 bit 7 (job-manual notices are marked seen, not opened)')
    ap.add_argument('--bridge-shot-trigger', default='', help='E7: file the front appends a line to when an ally acts (capture_window.py --trigger)')
    ap.add_argument('--bridge-effect-hold', type=int, default=0, help='E7: hold a player Effect (seq > 0) until the estimated client cast end (e7e: estimate late, lengthens the lock; off by default)')
    ap.add_argument('--bridge-native-raise', default='off', choices=('off', 'a', 'b', 'c', 'cycle'),
                    help='E10: raised allies stand up in place (a = AC 200, b = AC 81, then SetMode 1; c = SetMode 1 then AC 81; cycle = a, b, c in turn) instead of the E7 respawn')
    ap.add_argument('--bridge-native-player-death', type=int, default=0,
                    help='E10 (opt-in): the player falls natively (AC 14 + SetMode 2) and, with --bridge-native-raise, stands up when the rules revive it; the client shows its home-point dialog after 3 s')
    ap.add_argument('--no-player-gear', action='store_true', help='E4: leave the player undressed (no THM start gear)')
    za, rest = ap.parse_known_args(argv)
    e3.finish_args(za, ap)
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
        sh.log('START stage C zone args=%r opcodes=%s' % (vars(za), {k: zs.opcode(k) for k in OPS}))
        ev = threading.Event()
        threading.Thread(target=zs.serve, args=(ev.set,), daemon=True).start()
        ev.wait(3)
        if ready: ready(sh, zs)
    sh = lb.main(lobby_argv, ready=lobby_ready)
    time.sleep(0.6)    # zone accept loop polls stop every 0.5 s
    return sh, holder.get('zs')

if __name__ == '__main__':
    main()
