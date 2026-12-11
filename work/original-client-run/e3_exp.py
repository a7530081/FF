# Stage E3: switchable, server-scripted experiments on top of zone_c.py (movement, monster, NPC allies, combat display,
# client action requests, loading wait). Python 3.12 stdlib only; everything goes through ZoneConn (127.0.0.1 only).
#
# Every experiment is off unless its flag is given, so a failure isolates to one flag. No key press is needed: a timed
# script (--e3-script) and an optional control file (--e3-control) drive recruit / disband / spawn / fight / despawn.
#
# Provenance labels used below (details: docs/original-client-e3.md):
#   MEASURED  = read from the TC exe copy (sha256 D0A0673B...), handler RVA given
#   REFERENCE = Kawari d6b7f9b / HEAD 21c70a5 or Sapphire develop (AGPL; read for behaviour, code written independently)
#   SHEET     = local TC sheet row (named_tables/exd), checked by test_e3.py
#   INFERRED  = ours
import math, os, struct, threading, time
_PROC_T0 = time.time()     # E18: control-file lines written after this moment are never treated as stale
_CONTROL_DONE = {}         # E18: control path -> lines consumed in this process

# ---------------------------------------------------------------- packets (name: opcode, payload size, source)
E3_OPS = {
    # name                 (opcode, size, opcode source,                     size/layout source)
    'NpcSpawn':            (198, 656, 'TW (scrambled)',                 'MEASURED recorder 656; handler 0xa71480 reads spawn idx +0x7e, subkind +0x82, owner +0x54; rest KAWARI'),
    'DeleteActor':         (706, 8,   'slot 274 (likely)',              'MEASURED recorder 8; handler 0xa71670 reads u8 spawn idx +0; actor id +4 KAWARI'),
    'ActorCast':           (166, 32,  'TW (scrambled)',                 'MEASURED handler 0xa73400'),
    'Effect':              (872, 120, 'TW (scrambled)',                 'MEASURED handler 0xa73b20 -> 0x8b9220; entry layout KAWARI'),
    'AoeEffect8':          (335, 632, 'slot 234 (likely, scrambled)',   'MEASURED recorder; header = Effect, targets +0x230 (0xa73b80)'),
    'AoeEffect16':         (175, 1208, 'slot 235 (likely, scrambled)',  'MEASURED recorder; layout INFERRED from AoE8'),
    'AoeEffect24':         (619, 1784, 'slot 236 (likely, scrambled)',  'MEASURED recorder; layout INFERRED from AoE8'),
    'AoeEffect32':         (186, 2360, 'slot 237 (likely, scrambled)',  'MEASURED recorder; layout INFERRED from AoE8'),
    'UpdateHpMpTp':        (589, 8,   'TW',                             'MEASURED handler 0xa718a0: u32 hp, u16 mp, u16 tp'),
    'ActorControl':        (921, 24,  'TW (scrambled)',                 'MEASURED 0x17c215b/0xa73d80: u16 cat, p1..p4 @4..@0x10'),
    'ActorControlTarget':  (791, 32,  'TW',                             'MEASURED: + u64 target @0x18'),
    'PingReply':           (499, 32,  'slot 5, MEASURED zone loop 0x1bcbf96', 'MEASURED reads to +0xc; size REFERENCE Kawari PingSyncReply'),
    'QuestActiveList':     (398, 480, 'slot 362 (likely)',              'MEASURED 30 entries (0xa8bbf0); size KAWARI'),
    'QuestCompleteList':   (503, 816, 'slot 364 (likely)',              'MEASURED 0x2ef + 0x40 bytes (0xa8c070); size KAWARI'),
    'DailyQuests':         (682, 56,  'slot 522 (MEASURED handler; name REFERENCE)', 'MEASURED u8 @0, 12 x 4 B from +4 (0xa8c4d0)'),
    'DailyQuestRepeatFlags': (698, 8, 'slot 524 (MEASURED handler; name REFERENCE)', 'MEASURED u8 @0, u16 @1 (0xa8c5a0)'),
    'PartyList':           (136, 3672, 'slot 283 (likely, scrambled)',  'MEASURED handler 0xa83a80 (8 x 456 B, ids @0xE40..)'),
    'UpdateHate':          (801, 72,  'slot 286 (likely)',              'MEASURED handler 0xa84460: u8 count, 8 x {u32 id, u8 pct}'),
    'UpdateHater':         (984, 264, 'slot 287 (likely)',              'MEASURED handler 0xa844c0: u8 count, 32 x {u32 id, u8 pct}'),
}
INVALID = 0xE0000000

# Client opcodes (TC zone; MEASURED send sites in e2_client.json, names from payload content / sender function)
C_POS, C_PING, C_TRIGGER = 911, 316, 119            # UpdatePosition (TW), ping (live log + 0x1bcc499 timer), ClientTrigger (live: 0xC9 FinishZoning)
C_ACTION, C_ACTION_POS, C_ACTION_TGT_POS = 473, 117, 115   # MEASURED senders 0xa709c0 / 0xa70ac0 / 0xa70bd0 (all from ActionManager 0x89948d)
C_POS_INSTANCE = 603                                # likely UpdatePositionInstance (40 B)
TRIGGER_FINISH_ZONING = 0xC9                        # KAWARI client_trigger.rs; seen live at the end of loading

# ---------------------------------------------------------------- test placements and rows (SHEET; verified by test_e3.py)
# Monster: Western Thanalan (territory 140, next to Ul'dah) resident already bound in tools/engine_route/prepare_field_hunts.py
# (RESIDENTS[140] = BNpcBase 351, BNpcName 262, source Lodestone 1adfb316681). Placed in Ul'dah here as a PROTOCOL TEST, not content.
MONSTER = dict(bnpc_base=351, bnpc_name=262, name='星點栗鼠', model_chara=26, level=2, hp=120, battalion=4, aggression=1)
# Allies: protocol-test labels only. Names verbatim from TC BNpcName rows 4130 / 5239; NO BNpcBase/placement binding is verified
# (DawnGrowMember columns are not BNpcBase rows in TC). Appearance = player customize (model_chara 0). Gap recorded in the doc.
ALLIES = [dict(bnpc_base=0, bnpc_name=4130, name='阿爾菲諾', class_job=6, level=1, hp=90, action=7, cast_action=0),
          dict(bnpc_base=0, bnpc_name=5239, name='阿莉塞', class_job=1, level=1, hp=110, action=7, cast_action=142)]
BLIZZARD = dict(id=142, name='暴雪', cast_100ms=25, cooldown_group=58, class_job=7)   # SHEET Action 142 (Column37 cast, Column27 group)
AUTO_ATTACK = 7                                      # SHEET Action 7 攻擊
GCD_RECAST_INDEX = BLIZZARD['cooldown_group'] - 1    # INFERRED (ClientStructs: recast index = CooldownGroup - 1)

# ---------------------------------------------------------------- builders
def quant_rot(r):
    return int(((r + math.pi) / (2 * math.pi)) * 65535) & 0xFFFF

def f2u16(v):
    # REFERENCE Sapphire Util::floatToUInt16 (ActorCast position)
    return int(0x8000 + max(min(v, 1000.0), -1000.0) * 32.767) & 0xFFFF

def fixed(s, n):
    b = s.encode('utf-8')[:n - 1]
    return b + b'\0' * (n - len(b))

def p_npc_spawn(actor_id, spawn_index, kind, subkind, pos, rot, name, hp, level, class_job=0, model_chara=0, bnpc_base=0,
                bnpc_name=0, battalion=0, aggression=0, owner=INVALID, customize=None, mp=0):
    """NpcSpawn 656 B = 16-byte NPC head + CommonSpawn (626) at +0x10 + 14 pad. Offsets MEASURED where noted, rest KAWARI."""
    if not 1 <= spawn_index <= 0xFF:
        raise ValueError('spawn index must be 1..255 (0 is the player)')
    b = bytearray(656)
    b[8] = aggression                                   # KAWARI aggression_mode
    o = 0x10
    struct.pack_into('<II', b, o + 0x00, INVALID, 0)    # CommonSpawn target: both Kawari retail captures carry 0xE0000000
    struct.pack_into('<II', b, o + 0x30, bnpc_base, bnpc_name)
    struct.pack_into('<III', b, o + 0x40, 0, owner, INVALID)   # director, spawner/owner (MEASURED read @payload+0x54), parent
    struct.pack_into('<II', b, o + 0x4c, hp, hp)
    struct.pack_into('<HH', b, o + 0x5a, mp, mp)
    struct.pack_into('<HH', b, o + 0x60, model_chara, quant_rot(rot))
    b[o + 0x6e] = spawn_index                           # MEASURED payload +0x7e
    b[o + 0x6f] = 1                                     # mode Normal
    b[o + 0x71] = kind; b[o + 0x72] = subkind           # MEASURED subkind payload +0x82
    b[o + 0x75] = battalion; b[o + 0x76] = level; b[o + 0x77] = class_job
    struct.pack_into('<fff', b, o + 0x1f0, *pos)
    b[o + 0x232:o + 0x252] = fixed(name, 32)
    if customize:
        b[o + 0x252:o + 0x26c] = bytes(customize)
    return bytes(b)

def p_delete_actor(spawn_index, actor_id):
    return struct.pack('<BxxxI', spawn_index, actor_id)

def p_actor_cast(action, cast_time, target, rot, pos, action_type=1, interruptible=1):
    # MEASURED 0xa73400: u16 action +0, u8 type +2, u8 +3, u32 action +4, f32 cast +8, u32 target +0xc, u16 rot +0x10,
    # u8 interruptible +0x12, u32 +0x14 (only for cast type 0x11), u16 x/y/z +0x18/+0x1a/+0x1c
    b = bytearray(32)
    struct.pack_into('<HBBIfIHB', b, 0, action, action_type, 0, action, cast_time, target, quant_rot(rot), interruptible)
    struct.pack_into('<HHH', b, 0x18, f2u16(pos[0]), f2u16(pos[1]), f2u16(pos[2]))
    return bytes(b)

def effect_damage(amount, dmg_type=5, element=2, crit=False):
    # KAWARI ActionEffect: u8 kind 3 (damage), u8 damage kind, u8 type | element<<4, u8 bonus, u8, u8, u16 amount
    return struct.pack('<BBBBBBH', 3, 1 if crit else 0, (dmg_type & 0xF) | (element << 4), 0, 0, 0, min(amount, 0xFFFF))

def _effect_head(b, main_target, action, global_seq, src_seq, rot, anim_lock, flags, n_effects, anim=None, kind=1):
    # MEASURED 0x8b9220: u64 target +0, u32 action +8, u32 global seq +0xc, f32 lock +0x10, u32 +0x14 (samples 0xE0000000),
    # u16 source seq +0x18 (0 = server initiated: client assigns its own and plays the animation), u16 rot +0x1a,
    # u16 animation action +0x1c (row must exist), u8 variation +0x1e, u8 kind +0x1f, u8 flags +0x20, u8 count +0x21
    struct.pack_into('<QIIfIHHHBBBB', b, 0, main_target, action, global_seq, anim_lock, INVALID, src_seq, quant_rot(rot),
                     anim if anim is not None else action, 0, kind, flags, n_effects)

def p_effect(main_target, action, global_seq, effects, rot=0.0, src_seq=0, anim_lock=0.6, flags=0):
    """Effect 120 B: header, 8 x 8-byte effects at +0x2a, u64 target at +0x70 (upper half must stay 0; MEASURED/REFERENCE)."""
    if len(effects) > 8:
        raise ValueError('max 8 effects')
    b = bytearray(120)
    _effect_head(b, main_target, action, global_seq, src_seq, rot, anim_lock, flags, len(effects))
    for i, e in enumerate(effects):
        b[0x2a + 8 * i:0x32 + 8 * i] = e
    struct.pack_into('<Q', b, 0x70, main_target)
    return bytes(b)

def aoe_size(n):
    return 0x2a + n * 64 + 6 + n * 8 + 8        # = 56 + 72 n: 632/1208/1784/2360 for 8/16/24/32 (MEASURED recorder sizes)

def p_aoe_effect(n, main_target, action, global_seq, targets, rot=0.0, src_seq=0, anim_lock=0.6, flags=0):
    """targets: list of (target_id, [effect bytes,...]) up to n. Target ids at +0x2a+64n+6 (AoE8: +0x230 MEASURED)."""
    if n not in (8, 16, 24, 32) or len(targets) > n:
        raise ValueError('bad AoE size')
    b = bytearray(aoe_size(n))
    _effect_head(b, main_target, action, global_seq, src_seq, rot, anim_lock, flags, len(targets))
    for t, (tid, effs) in enumerate(targets):
        for i, e in enumerate(effs[:8]):
            o = 0x2a + 64 * t + 8 * i
            b[o:o + 8] = e
        struct.pack_into('<Q', b, 0x2a + 64 * n + 6 + 8 * t, tid)
    return bytes(b)

def p_update_hp(hp, mp=0, tp=0):
    return struct.pack('<IHH', max(hp, 0), mp, tp)

def p_actor_control(cat, p1=0, p2=0, p3=0, p4=0):
    return struct.pack('<HxxIIIII', cat, p1, p2, p3, p4, 0)

def p_acs(cat, p1=0, p2=0, p3=0, p4=0, p5=0, p6=0):
    return struct.pack('<HxxIIIIIII', cat, p1, p2, p3, p4, p5, p6, 0)

def p_act(cat, p1=0, p2=0, p3=0, p4=0, target=INVALID):
    return struct.pack('<HxxIIIIIQ', cat, p1, p2, p3, p4, 0, target)

def p_ping_reply(ts_ms):
    return struct.pack('<II', ts_ms & 0xFFFFFFFF, 333) + bytes(24)     # MEASURED echo @0, interval @4 (>=100); 333 KAWARI

def p_party_list(members, party_id=0x1234567, leader=0):
    """members: dicts(name, content_id, actor_id, hp, hp_max, mp, mp_max, class_job, level, world_id, zone). MEASURED 0xa83a80;
    E7 full entry layout (MEASURED 0xa83deb..0xa83f9d, stride 0x1c8): name @0, u64 @0x20, account id @0x28, content id @0x30,
    entity id @0x38, pet entity id @0x3c (E6 wrote the actor id twice; now INVALID), companion id @0x40, hp/max @0x44/0x48,
    mp/max u16 @0x4c/0x4e, home world @0x50, territory @0x52, flags @0x54, class @0x55, sex @0x56, level @0x57, statuses @0x5c."""
    b = bytearray(3672)
    for i, m in enumerate(members[:8]):
        o = 456 * i
        b[o:o + 32] = fixed(m['name'], 32)
        struct.pack_into('<QQIIIIIHHHHBBBB', b, o + 0x28, 0, m.get('content_id', 0), m['actor_id'], INVALID, INVALID,
                         m['hp'], m['hp_max'], m.get('mp', 0), m.get('mp_max', m.get('mp', 0)), m.get('world_id', 0), m.get('zone', 0),
                         0, m['class_job'], 0, m['level'])
        for k, (sid, param, secs, src) in enumerate((m.get('statuses') or [])[:30]):
            struct.pack_into('<HHfI', b, o + 0x5c + 12 * k, sid, param, float(secs), src & 0xFFFFFFFF)
    struct.pack_into('<QQBB', b, 0xE40, party_id if members else 0, 0, leader, len(members))
    return bytes(b)

def p_hate_list(entries, size, slots):
    b = bytearray(size)
    b[0] = min(len(entries), slots)
    for i, (aid, pct) in enumerate(entries[:slots]):
        struct.pack_into('<IB', b, 4 + 8 * i, aid, pct)
    return bytes(b)

# ---------------------------------------------------------------- client decoders
def decode_position(op, p):
    """911 (24 B): f32 rot @0, u8 flags @4.., f32 xyz @8 (live log). 316 ping (32 B): u32 ms @0, xyz @0xc, rot @0x18.
    603 (40 B, likely instance variant): same head as 911 assumed (INFERRED)."""
    if op == C_POS and len(p) >= 20:
        rot, = struct.unpack_from('<f', p, 0); x, y, z = struct.unpack_from('<fff', p, 8)
        return dict(src='move', rot=rot, pos=(x, y, z), flags=p[4:8].hex())
    if op == C_POS_INSTANCE and len(p) >= 20:
        rot, = struct.unpack_from('<f', p, 0); x, y, z = struct.unpack_from('<fff', p, 8)
        return dict(src='move603', rot=rot, pos=(x, y, z), flags=p[4:8].hex())
    if op == C_PING and len(p) >= 0x1c:
        ts, = struct.unpack_from('<I', p, 0); x, y, z = struct.unpack_from('<fff', p, 0xc); rot, = struct.unpack_from('<f', p, 0x18)
        return dict(src='ping', ts=ts, rot=rot, pos=(x, y, z))
    return None

def decode_action(op, p):
    """MEASURED senders: 473 {u8 exec, u8 type, pad2, u32 action @4, u16 seq @8, u16 @0xa, u16 @0xc, pad, u64 target @0x10, u32 arg @0x18};
    117 same head with f32 xyz @0x10; 115 {u32 action @0, u8 @4, u8 type @5, u16 @6 seq(INFERRED), u16 @8, u16 @0xa, u64 target @0x10, xyz @0x18}."""
    if op == C_ACTION and len(p) >= 0x1c:
        ex, typ, act, seq, r1, r2 = struct.unpack_from('<BBxxIHHH', p, 0); tgt, arg = struct.unpack_from('<QI', p, 0x10)
        return dict(kind='target', exec=ex, type=typ, action=act, seq=seq, rot_q=r1, dir=r2, target=tgt, arg=arg)
    if op == C_ACTION_POS and len(p) >= 0x1c:
        ex, typ, act, seq = struct.unpack_from('<BBxxIH', p, 0); pos = struct.unpack_from('<fff', p, 0x10)
        return dict(kind='pos', exec=ex, type=typ, action=act, seq=seq, target=INVALID, pos=pos)
    if op == C_ACTION_TGT_POS and len(p) >= 0x24:
        act, b4, typ, seq = struct.unpack_from('<IBBH', p, 0); tgt, = struct.unpack_from('<Q', p, 0x10); pos = struct.unpack_from('<fff', p, 0x18)
        return dict(kind='target+pos', exec=b4, type=typ, action=act, seq=seq, target=tgt, pos=pos)
    return None

# ---------------------------------------------------------------- argument handling
LOAD_ITEMS = ('quests', 'daily', 'pong', 'itemlevel', 'zonein')

def add_args(ap):
    g = ap.add_argument_group('E3 experiments (all off by default)')
    g.add_argument('--e3-move', action='store_true', help='E3.1 decode 911/603/316, keep and log the player position')
    g.add_argument('--e3-monster', action='store_true', help='E3.2 enable monster spawn/despawn commands')
    g.add_argument('--e3-monster-rows', default='', help='override BNpcBase,BNpcName,ModelChara[,name] of the test monster (name must be the sheet text)')
    g.add_argument('--e3-allies', action='store_true', help='E3.3 enable recruit/disband of two NPC allies')
    g.add_argument('--e3-ally-subkind', type=int, default=9, help='BattleNpc subkind for allies (9 NpcPartyMember; 0 to test without)')
    g.add_argument('--e3-party', default='none', choices=('none', 'helpers', 'partylist', 'both'),
                   help='E3.3 party-list mechanism sent on recruit/disband: ActorControlSelf 276/257 duty helpers, PartyList 136, or both')
    g.add_argument('--e3-helper-dataid', type=int, default=1, help='p3 of ActorControlSelf 276 (DataId row; unverified)')
    g.add_argument('--e3-combat', action='store_true', help='E3.4 scripted fight: player auto-casts Blizzard, allies attack, monster dies')
    g.add_argument('--e3-player-cast', default='actorcast', choices=('actorcast', 'none'), help='send ActorCast for the player before each Blizzard')
    g.add_argument('--e3-recast', default='acs16', choices=('acs16', 'none'), help='GCD display: ActorControlSelf cat 16 group %d' % GCD_RECAST_INDEX)
    g.add_argument('--e3-effect-flags', type=int, default=0, help='Effect +0x20 flags (Kawari retail sample 0; bit 2 = apply animation lock for seq 0)')
    g.add_argument('--e3-aoe', action='store_true', help='allies hit with AoeEffect8 instead of Effect')
    g.add_argument('--e3-hate', action='store_true', help='send UpdateHate/UpdateHater + ActorControl cat 4 (combat) during the fight')
    g.add_argument('--e3-actions', default='off', choices=('off', 'log', 'honour', 'reject'), help='E3.5 client ActionRequest handling')
    g.add_argument('--e3-load', default='', help='E3.6 comma list: %s or all' % ','.join(LOAD_ITEMS))
    g.add_argument('--e3-load-when', default='initzone', choices=('burst', 'initzone', 'spawn'),
                   help='when quests/daily/itemlevel go out: start of the login burst, right after InitZone, or after PlayerSpawn')
    g.add_argument('--e3-script', default='', help='timed commands after PlayerSpawn, e.g. "3:spawn,5:recruit,7:fight,45:disband" (seconds)')
    g.add_argument('--e3-control', default='', help='file polled every 0.5 s; each new line is a command (spawn, despawn, recruit, disband, fight, stop)')
    g.add_argument('--e3-scale', type=float, default=1.0, help='multiply all E3 delays (self-test uses 0.05)')
    g.add_argument('--e3-gcd', type=float, default=2.5, help='auto-cast cadence in seconds (before --e3-scale)')

def finish_args(za, ap):
    items = {x.strip() for x in za.e3_load.split(',') if x.strip()}
    if 'all' in items:
        items = set(LOAD_ITEMS)
    bad = items - set(LOAD_ITEMS)
    if bad:
        ap.error('unknown --e3-load item(s) %s' % sorted(bad))
    za.e3_load = items
    script = []
    for part in [x.strip() for x in za.e3_script.split(',') if x.strip()]:
        t, cmd = part.split(':', 1)
        if cmd.split()[0] not in COMMANDS + BRIDGE_COMMANDS:
            ap.error('unknown --e3-script command %s' % cmd)
        script.append((float(t), cmd))
    za.e3_script = sorted(script)
    if za.e3_monster_rows:
        v = za.e3_monster_rows.split(',')
        if len(v) < 3:
            ap.error('--e3-monster-rows needs BNpcBase,BNpcName,ModelChara[,name]')
        MONSTER.update(bnpc_base=int(v[0]), bnpc_name=int(v[1]), model_chara=int(v[2]), name=v[3] if len(v) > 3 else MONSTER['name'])

COMMANDS = ('spawn', 'despawn', 'recruit', 'disband', 'fight', 'stop')
BRIDGE_COMMANDS = ('auto', 'manual', 'engage', 'goto', 'test')   # E9 'test hurt|down <JOB>' = labelled test aid; E5: forwarded to the .NET rules host by bridge_front (--bridge only)
# control-file only (free-form, for live isolation without code edits):
#   ac <src|player|monster|ally1|ally2> <cat> [p1..p4]     ActorControl 921
#   acs <cat> [p1..p6]                                    ActorControlSelf 522 (player)
#   raw <packet name> <src|player|monster|ally1|ally2> <hex payload>   any OPS packet, size-checked

# ---------------------------------------------------------------- per-connection experiment driver
class E3:
    def __init__(self, conn):
        self.c = conn; self.a = conn.a; self.L = lambda s: conn.L('E3 ' + s)
        z = conn.zs.chara
        self.pos = tuple(z['pos']); self.rot = z['rot']; self.player = conn.actor
        self.stop_ev = threading.Event(); self.threads = []; self.lock = threading.RLock()
        self.spawn_t = None; self.loadwait_done = False; self.global_seq = 0x100
        self.monster = None; self.allies = []; self.next_index = 1; self.next_id = 0x40000001
        self.fighting = False; self.fight_gen = 0; self.ping_seen = 0
        self.player_mp = z['mp']

    def on(self, flag):
        return bool(getattr(self.a, flag, None))

    def sleep(self, s):
        return self.stop_ev.wait(s * self.a.e3_scale) or self.c.zs.stop.is_set()

    def thread(self, fn, *args, name='e3'):
        t = threading.Thread(target=self._guard, args=(fn,) + args, daemon=True, name=name)
        self.threads.append(t); t.start(); return t

    def _guard(self, fn, *args):
        try:
            fn(*args)
        except OSError as e:
            self.L('thread %s ended: %r' % (fn.__name__, e))
        except Exception as e:  # keep the connection alive, log once
            import traceback
            self.L('THREAD ERROR %s %s' % (fn.__name__, traceback.format_exc().replace('\n', ' | ')))

    def close(self):
        self.stop_ev.set()
        for t in self.threads:
            t.join(2)
        alive = [t.name for t in self.threads if t.is_alive()]
        self.L('closed; threads still alive: %s' % (alive or 'none'))
        return alive

    def send(self, name, payload, src=None):
        op = E3_OPS[name][0] if name in E3_OPS else None
        self.c.ipc(name, payload, opcode=op, src=src)

    # ---- hooks from zone_c
    def before_burst(self):
        if self.a.e3_load_when == 'burst':
            self._load_packets('start of login burst')

    def after_initzone(self):
        if self.a.e3_load_when == 'initzone':
            self._load_packets('after InitZone')

    def _load_packets(self, when):
        ld = self.a.e3_load
        if 'quests' in ld:
            self.send('QuestActiveList', bytes(480)); self.send('QuestCompleteList', bytes(816))
        if 'daily' in ld:
            self.send('DailyQuests', bytes(56)); self.send('DailyQuestRepeatFlags', bytes(8))
        if 'itemlevel' in ld:
            self.c.ipc('ActorControlSelf', p_acs(521, 1))      # SetItemLevel (category exists in TC switch; REFERENCE value)
            self.c.ipc('ActorControlSelf', p_acs(608, 0))      # SetEquipDisplayFlags 0 (REFERENCE)
        if ld:
            self.L('E3.6 load packets sent %s: %s' % (when, sorted(ld)))

    def after_spawn(self):
        self.spawn_t = time.time()
        if self.a.e3_load_when == 'spawn':
            self._load_packets('after PlayerSpawn')
        # E14 (e14-z2, MEASURED): after_spawn runs again after every zone change; a second poller re-read the control file from its
        # own start count and ran 'travel zone-line 2372269' twice. Script and control poller start once per connection.
        if self.a.e3_script and not getattr(self, 'script_started', False):
            self.script_started = True
            self.thread(self._run_script, name='e3-script')
        if self.a.e3_control and not getattr(self, 'control_started', False):
            self.control_started = True
            self.thread(self._poll_control, name='e3-control')

    def on_client_ipc(self, op, p):
        if op == C_TRIGGER and len(p) >= 2:
            cmd = struct.unpack_from('<H', p, 0)[0]
            if cmd == TRIGGER_FINISH_ZONING:
                if self.spawn_t and not self.loadwait_done:
                    self.loadwait_done = True
                    self.L('LOADWAIT %.1fs from PlayerSpawn to ClientTrigger FinishZoning (load flags=%s)' % (time.time() - self.spawn_t, sorted(self.a.e3_load) or 'none'))
                if 'zonein' in self.a.e3_load:
                    self.c.ipc('ActorControlSelf', p_acs(200, 1, 0, 0, 0))   # ZoneIn: warp_finish_anim 1 (KAWARI; category present in TC)
        pos = decode_position(op, p)
        if pos:
            if pos['src'] == 'ping':
                self.ping_seen += 1
                if 'pong' in self.a.e3_load:
                    self.send('PingReply', p_ping_reply(pos['ts']))
            if self.on('e3_move'):
                moved = math.dist(pos['pos'], self.pos)
                self.pos = pos['pos']; self.rot = pos['rot']
                self.L('POS %s x=%.3f y=%.3f z=%.3f rot=%.3f%s moved=%.2f' % (pos['src'], *pos['pos'], pos['rot'],
                       (' flags=' + pos['flags']) if 'flags' in pos else '', moved))
        if op in (C_ACTION, C_ACTION_POS, C_ACTION_TGT_POS):
            self.on_action(op, p)

    # ---- E3.5
    def on_action(self, op, p):
        d = decode_action(op, p)
        mode = self.a.e3_actions
        self.L('ACTIONREQ op=%d %s mode=%s' % (op, d, mode))
        if mode in ('off', 'log') or d is None:
            return
        if mode == 'reject':
            # MEASURED 0xa7b8f3: ActorControlSelf 700 clears the queued action/cast; p6 = request sequence
            self.c.ipc('ActorControlSelf', p_acs(700, 0, d['type'], d['action'], 0, 0, d['seq']))
            self.L('ACTIONREQ rejected seq=%d' % d['seq'])
            return
        # honour: Effect echoing the sequence (MEASURED: non-zero seq = client already animated), after the cast time if any
        cast = BLIZZARD['cast_100ms'] / 10.0 if d['action'] == BLIZZARD['id'] else 0.0
        self.thread(self._honour, d, cast, name='e3-honour')

    def _honour(self, d, cast):
        if cast and self.stop_ev.wait(cast):     # real time: the client runs its own cast bar
            return
        with self.lock:
            m = self.monster
            tgt = d['target'] if d['target'] not in (0, INVALID) else (m['id'] if m else self.player)
            effs = []
            if m and tgt == m['id']:
                effs = [effect_damage(30)]
            self.global_seq += 1
            self.send('Effect', p_effect(tgt, d['action'], self.global_seq, effs, self.rot, src_seq=d['seq'], flags=self.a.e3_effect_flags),
                      src=self.player)
            if self.a.e3_recast == 'acs16' and d['action'] == BLIZZARD['id']:
                self.c.ipc('ActorControlSelf', p_acs(16, GCD_RECAST_INDEX, 0, 250))
            if effs:
                self._damage(m, 30, self.player)
        self.L('ACTIONREQ honoured seq=%d action=%d target=%#x' % (d['seq'], d['action'], tgt))

    # ---- scripting
    def _run_script(self):
        t0 = time.time()
        for t, cmd in self.a.e3_script:
            wait = t * self.a.e3_scale - (time.time() - t0)
            if wait > 0 and self.stop_ev.wait(wait):
                return
            if self.c.zs.stop.is_set():
                return
            self.command(cmd, 'script@%gs' % t)

    def _poll_control(self):
        # E18 (e16-a4, MEASURED): the old rule skipped every line present at PlayerSpawn, so a line written after the server started but
        # before the spawn was lost. Now: lines of a file last written before this server process started are stale (skipped); lines
        # written after it count; a later connection of the same process continues from the count already consumed (no replays).
        path = self.a.e3_control
        if path in _CONTROL_DONE:
            done = _CONTROL_DONE[path]; why = 'already consumed by an earlier connection'
        elif os.path.exists(path) and os.path.getmtime(path) < _PROC_T0:
            done = len(open(path, encoding='utf-8', errors='replace').read().splitlines()); why = 'stale: written before this server started'
        else:
            done = 0; why = 'written after this server started'
        _CONTROL_DONE[path] = done
        self.L('control file %s (skipping %d existing lines: %s)' % (path, done, why))
        while not self.stop_ev.wait(0.5) and not self.c.zs.stop.is_set():
            try:
                lines = open(path, encoding='utf-8', errors='replace').read().splitlines()
            except OSError:
                continue
            for ln in lines[done:]:
                if ln.strip():
                    self.command(ln.strip(), 'control')
            done = len(lines); _CONTROL_DONE[path] = done

    def command(self, cmd, why):
        self.L('CMD %s (%s)' % (cmd, why))
        try:
            if cmd == 'spawn':
                self.spawn_monster()
            elif cmd == 'despawn':
                self.despawn_monster()
            elif cmd == 'recruit':
                self.recruit()
            elif cmd == 'disband':
                self.disband()
            elif cmd == 'fight':
                if not self.on('e3_combat'):
                    self.L('fight ignored: --e3-combat off'); return
                if not self.monster:
                    self.spawn_monster()
                if self.monster and not self.fighting:
                    self.fight_gen += 1
                    self.thread(self._fight, self.fight_gen, name='e3-fight')
            elif cmd == 'stop':
                self.fighting = False
            elif cmd.split()[0] in ('ac', 'acs', 'raw', 'rawop'):
                self.free_form(cmd.split())
            else:
                self.L('unknown command %r' % cmd)
        except OSError as e:
            self.L('command %s failed: %r' % (cmd, e))

    def who(self, tok):
        if tok == 'player':
            return self.player
        if tok == 'monster':
            return self.monster['id'] if self.monster else None
        if tok.startswith('ally') and tok[4:].isdigit():
            k = int(tok[4:]) - 1
            return self.allies[k]['id'] if k < len(self.allies) else None
        return int(tok, 0)

    def free_form(self, t):
        nums = lambda xs: [int(x, 0) for x in xs]
        if t[0] == 'ac':
            src = self.who(t[1]); self.send('ActorControl', p_actor_control(*nums(t[2:7])), src=src)
        elif t[0] == 'acs':
            self.c.ipc('ActorControlSelf', p_acs(*nums(t[1:8])))
        elif t[0] == 'rawop':
            # E21 probe: 'rawop <opcode> <src> <hex>' sends one IPC by opcode number (e.g. the attune notice candidates 484/271/189)
            self.c.ipc('RawOp%d' % int(t[1], 0), bytes.fromhex(''.join(t[3:])), opcode=int(t[1], 0), src=self.who(t[2]))
        else:
            self.c.ipc(t[1], bytes.fromhex(''.join(t[3:])), src=self.who(t[2]))
        self.L('FREEFORM sent %s' % ' '.join(t))

    # ---- E3.2
    def new_actor(self):
        with self.lock:
            idx, aid = self.next_index, self.next_id
            self.next_index += 1; self.next_id += 1
        return idx, aid

    def spawn_monster(self):
        if not self.on('e3_monster'):
            self.L('spawn ignored: --e3-monster off'); return
        if self.monster:
            self.L('spawn ignored: monster %#x already present' % self.monster['id']); return
        idx, aid = self.new_actor(); M = MONSTER
        pos = (self.pos[0] + 4.0 * math.sin(self.rot), self.pos[1], self.pos[2] + 4.0 * math.cos(self.rot))  # INFERRED facing convention
        self.monster = dict(id=aid, index=idx, hp=M['hp'], hp_max=M['hp'], pos=pos, name=M['name'])
        self.send('NpcSpawn', p_npc_spawn(aid, idx, 2, 5, pos, self.rot + math.pi, M['name'], M['hp'], M['level'],
                                          model_chara=M['model_chara'], bnpc_base=M['bnpc_base'], bnpc_name=M['bnpc_name'],
                                          battalion=M['battalion'], aggression=M['aggression']), src=aid)
        self.L('MONSTER spawned id=%#x index=%d BNpcBase %d BNpcName %d %r ModelChara %d at %s (TEST PLACEMENT in Ul\'dah)'
               % (aid, idx, M['bnpc_base'], M['bnpc_name'], M['name'], M['model_chara'], tuple(round(v, 2) for v in pos)))

    def despawn_monster(self):
        m = self.monster
        if not m:
            return
        self.monster = None; self.fighting = False
        self.send('DeleteActor', p_delete_actor(m['index'], m['id']), src=m['id'])
        self.L('MONSTER despawned id=%#x index=%d' % (m['id'], m['index']))

    # ---- E3.3
    def recruit(self):
        if not self.on('e3_allies'):
            self.L('recruit ignored: --e3-allies off'); return
        if self.allies:
            self.L('recruit ignored: allies present'); return
        from lobby_b import DEFAULT_CUSTOMIZE
        for k, A in enumerate(ALLIES):
            idx, aid = self.new_actor()
            side = 1.5 if k == 0 else -1.5
            pos = (self.pos[0] + side * math.cos(self.rot), self.pos[1], self.pos[2] - side * math.sin(self.rot))
            ally = dict(id=aid, index=idx, hp=A['hp'], hp_max=A['hp'], pos=pos, slot=k, **{x: A[x] for x in ('name', 'class_job', 'level', 'action', 'cast_action', 'bnpc_name')})
            self.allies.append(ally)
            self.send('NpcSpawn', p_npc_spawn(aid, idx, 2, self.a.e3_ally_subkind, pos, self.rot, A['name'], A['hp'], A['level'],
                                              class_job=A['class_job'], model_chara=0, bnpc_base=A['bnpc_base'], bnpc_name=A['bnpc_name'],
                                              battalion=0, aggression=0, owner=self.player, customize=DEFAULT_CUSTOMIZE, mp=10000), src=aid)
            self.L('ALLY recruited id=%#x index=%d %r subkind=%d (protocol-test label, BNpcName %d)' % (aid, idx, A['name'], self.a.e3_ally_subkind, A['bnpc_name']))
        self.party_update(True)

    def disband(self):
        if not self.allies:
            return
        self.party_update(False)
        for al in self.allies:
            self.send('DeleteActor', p_delete_actor(al['index'], al['id']), src=al['id'])
            self.L('ALLY disbanded id=%#x' % al['id'])
        self.allies = []

    def party_update(self, joined):
        mode = self.a.e3_party
        if mode in ('helpers', 'both'):
            # MEASURED (0xa7518e / 0xa75497, p5 read at 0x17c2292): 276 = helper slot/HasHelpers/DataId, 257 mode 2 = Buddy entity
            for al in self.allies:
                self.c.ipc('ActorControlSelf', p_acs(276, al['slot'], 1 if joined else 0, self.a.e3_helper_dataid if joined else 0))
                self.c.ipc('ActorControlSelf', p_acs(257, self.player, al['slot'], al['id'] if joined else INVALID, 1, 2))
            self.L('PARTY helpers %s (ActorControlSelf 276/257)' % ('set' if joined else 'cleared'))
        if mode in ('partylist', 'both'):
            c = self.c.zs.chara
            members = []
            if joined:
                members = [dict(name=c['name'], content_id=c['content_id'], actor_id=self.player, hp=c['hp'], hp_max=c['hp'],
                                mp=self.player_mp, class_job=c['class_id'], level=c['level'], world_id=c['world_id'], zone=self.a.territory)]
                members += [dict(name=al['name'], actor_id=al['id'], hp=al['hp'], hp_max=al['hp_max'], mp=10000, class_job=al['class_job'],
                                 level=al['level'], world_id=c['world_id'], zone=self.a.territory) for al in self.allies]
            self.send('PartyList', p_party_list(members))
            self.L('PARTY PartyList count=%d' % len(members))

    # ---- E3.4
    def _damage(self, m, amount, killer):
        m['hp'] = max(0, m['hp'] - amount)
        self.send('UpdateHpMpTp', p_update_hp(m['hp']), src=m['id'])
        self.L('HP %s %d/%d (-%d)' % (m['name'], m['hp'], m['hp_max'], amount))
        if m['hp'] == 0:
            self.kill(m, killer)

    def kill(self, m, killer):
        # MEASURED categories: 6 defeat log (p1 killer), 14 death animation, 2 SetStatus p1=2 (dead, value REFERENCE)
        self.send('ActorControl', p_actor_control(6, killer), src=m['id'])
        self.send('ActorControl', p_actor_control(14, 0, 0), src=m['id'])
        self.send('ActorControl', p_actor_control(2, 2), src=m['id'])
        self.fighting = False
        self.L('DEATH %s id=%#x killer=%#x' % (m['name'], m['id'], killer))
        if self.on('e3_hate'):
            self.send('UpdateHater', p_hate_list([], 264, 32)); self.send('UpdateHate', p_hate_list([], 72, 8))
            self.send('ActorControl', p_actor_control(4, 0), src=self.player)

    def _fight(self, gen):
        m = self.monster; self.fighting = True; gcd = self.a.e3_gcd
        self.L('FIGHT start vs %#x (gcd %.2fs x scale %.2f)' % (m['id'], gcd, self.a.e3_scale))
        if self.on('e3_hate'):
            self.send('ActorControl', p_actor_control(4, 1), src=self.player)
            self.send('UpdateHater', p_hate_list([(m['id'], 100)], 264, 32)); self.send('UpdateHate', p_hate_list([(m['id'], 100)], 72, 8))
        cast = BLIZZARD['cast_100ms'] / 10.0
        rnd = 0
        while self.fighting and self.monster is m and gen == self.fight_gen and m['hp'] > 0:
            rnd += 1
            with self.lock:
                if self.a.e3_player_cast == 'actorcast':
                    self.send('ActorCast', p_actor_cast(BLIZZARD['id'], cast, m['id'], self.rot, self.pos), src=self.player)
                if self.a.e3_recast == 'acs16':   # a GCD starts with the cast, not when the effect lands
                    self.c.ipc('ActorControlSelf', p_acs(16, GCD_RECAST_INDEX, 0, int(gcd * 100)))
                for al in self.allies:     # NPC cast bar demo: the ally with cast_action casts first
                    if al['cast_action']:
                        self.send('ActorCast', p_actor_cast(al['cast_action'], cast, m['id'], self.rot, al['pos']), src=al['id'])
            if self.sleep(min(cast, gcd) * 0.96):
                break
            with self.lock:
                if self.monster is not m or m['hp'] <= 0:
                    break
                self.global_seq += 1
                self.send('Effect', p_effect(m['id'], BLIZZARD['id'], self.global_seq, [effect_damage(30)], self.rot,
                                             flags=self.a.e3_effect_flags), src=self.player)
                self.player_mp = max(0, self.player_mp - 400)
                self.send('UpdateHpMpTp', p_update_hp(self.c.zs.chara['hp'], self.player_mp), src=self.player)
                self._damage(m, 30, self.player)
                for al in list(self.allies):
                    if m['hp'] <= 0:
                        break
                    act = al['cast_action'] or al['action']
                    dmg = 12 if al['cast_action'] else 8
                    self.global_seq += 1
                    eff = [effect_damage(dmg, 5 if al['cast_action'] else 1, 2 if al['cast_action'] else 7)]
                    if self.on('e3_aoe'):
                        self.send('AoeEffect8', p_aoe_effect(8, m['id'], act, self.global_seq, [(m['id'], eff)]), src=al['id'])
                    else:
                        self.send('Effect', p_effect(m['id'], act, self.global_seq, eff), src=al['id'])
                    self._damage(m, dmg, al['id'])
            if m['hp'] <= 0 or self.sleep(max(gcd - cast * 0.96, 0.05)):
                break
        self.L('FIGHT end rounds=%d monster hp=%d' % (rnd, m['hp']))
        if m['hp'] <= 0 and not self.sleep(3.0) and self.monster is m:
            self.despawn_monster()
