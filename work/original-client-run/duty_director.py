"""Duty Director chain for the front (OF_DUTY=1 only). Pure packet builders + a small per-duty state object; bridge_front.py owns the sends.

ENGINEERING ONLY until the zero-input batch (work/e16/live-batch.ps1 id 'xdir') has run. Nothing here is accepted by the client yet.

Evidence tags used below:
  MEASURED-STATIC  read from the TC 7.3 exe (work/lane-instance-wire/findings.md, opcodes.json, asm_*.asm)
  REF              Kawari (work/world-evidence-pack/.../redstrate__Kawari) / FFXIVClientStructs source (local copies), not verified on this build
  SHEET            TC sheet values already extracted to data/original-client/duties/cfc-<n>.json (client_sheet tier)
  INFERRED         our choice where nothing above decides it
  UNKNOWN          field meaning not known; value is a placeholder to be measured

Chain (findings.md section A, steps 2-9):
  zone-in InitZone -> ACS 100 InitDirector {handler, contentId, flags} -> client CT 801 -> 834 DirectorVars
  client FinishZoning -> ACS 109 {handler, 0x40000001, timeLimitSec}
  clear -> ACS 109 {handler, 0x40000002, WinBGM} (or 0x40000003 {1}) -> ACS 130 -> ACS 131
  coffer -> 240 CreateTreasure ... 926 TreasureFadeOut
  wipe -> ACS 109 0x40000005 -> (delay) ACS 109 0x40000006
  leave -> ACS 101 TerminateDirector before PrepareZoning/InitZone of the return
"""
import json, math, os, struct

HERE = os.path.dirname(os.path.abspath(__file__))
DUTY_DATA = os.path.normpath(os.path.join(HERE, '..', '..', 'data', 'original-client', 'duties'))

# ---- carrier. MEASURED-STATIC: ActorControl 921 / ActorControlSelf 522 / ActorControlTarget 791 all enter 0xa73d80 and share the
# 0xa811a4 category switch. REF: Kawari sends every director category as ActorControlSelf (actor_control.rs / director.rs), so do we.
CARRIER = 'ActorControlSelf'

# ---- ActorControl categories (MEASURED-STATIC ids in the shared switch; names REF)
CAT_INIT_DIRECTOR = 100          # 0xb6a240 -> 0xb49810(handler, contentId, flags)
CAT_TERMINATE_DIRECTOR = 101     # 0xb6a270
CAT_DIRECTOR_UPDATE = 109        # 0xb6a8e0; p1 handler, p2 category, p3/p4 args (0x1895300(this, cat, r8, r9))
CAT_SET_CONTENT_CLEAR_FLAG = 130 # 0xb6a0c0; params UNKNOWN (no asm read)
CAT_UNLOCK_INSTANCE_CONTENT = 131  # 0xb69fc0; REF Kawari {id = InstanceContent row, unlocked u32 bool}

HANDLER_INSTANCE_CONTENT = 0x8003  # MEASURED-STATIC: 0x8003/0x8004/0x800C become the content director (+0x98)
HANDLER_QUEST_BATTLE = 0x8006      # MEASURED-STATIC: not a content director (measurement 6)

# DirectorUpdate categories for InstanceContent (MEASURED-STATIC handler 0x1895300; Kawari names in brackets)
EV_COMMENCE = 0x40000001         # p1 = time limit s, starts the timer UI [DutyCommence]
EV_COMPLETE2 = 0x40000002        # p1 = BGM, then vfunc 0xbb0(p2) [DutyCompletedFlyText]
EV_COMPLETE3 = 0x40000003        # p1 == 1 -> UI event 0x5a [DutyCompleted]
EV_WIPE = 0x40000005             # wipe curtain [PartyWipe]
EV_RESTART = 0x40000006          # recommence [DutyRecommence]
EV_SET_BGM = 0x80000001          # shared handler 0xb5b890

# ---- server opcodes (opcodes.json; confidence there)
OP_DIRECTOR_VARS = 834           # high: 0xa6d5d0 -> SetDirectorData 0xb69c70, 24 B
OP_CREATE_TREASURE = 240         # medium: 0xa84920, 112 B
OP_OPEN_TREASURE = 940           # medium: 0xa84b90, 24 B
OP_TREASURE_FADE_OUT = 926       # medium: 0xa84e40 takes an actor id, 8 B

# ---- client triggers (ClientTrigger 119: +0 u16 id, +4 p1, +8 p2, +0xc p3, +0x10 p4; MEASURED-STATIC ids)
CT_DIRECTOR_INIT_RETURN = 801    # p1 = 1 director already exists, p1 = 2 no factory for the type (MEASURED-STATIC 0xb49810)
CT_DIRECTOR_TRIGGER = 808
CT_ENTER_TERRITORY_EVENT_FINISHED = 816   # name REF
CT_LEAVE_DUTY = 819              # 0xb570e0, p1 u8 = forced; the UI confirm sends 0 (MEASURED-static, work/e26/ref/duty.md section 1; never received live)
CT_LOGGED = (CT_DIRECTOR_INIT_RETURN, CT_DIRECTOR_TRIGGER, CT_ENTER_TERRITORY_EVENT_FINISHED, CT_LEAVE_DUTY, 830, 832)

# ---- treasure fields (REF FFXIVClientStructs SpawnTreasurePacket + Kawari SpawnTreasure; +0, +4, +8, +0xe, +0x10 MEASURED-STATIC reads)
TREASURE_KIND_DUNGEON = 2        # REF Kawari TreasureKind::DungeonRaid (name only). Kawari's LGB duty path leaves kind 0 and item count 0,
TREASURE_KIND_DEFAULT = 0        # so the defaults are 0 / 0 (REF); OF_DUTY_TREASURE_KIND / OF_DUTY_TREASURE_ITEMS or the aid args A/B them
TREASURE_ENTITY_BASE = 0x40F00001  # INFERRED: an object id outside the player (0x1000xxxx) and the bridge's NPC ranges


def handler_id(row, kind=HANDLER_INSTANCE_CONTENT):
    """(type << 16) | row (MEASURED-STATIC: 0xb49810 shifts the handler right by 16 for the factory lookup; REF HandlerId::new)."""
    return ((kind & 0xFFFF) << 16) | (int(row) & 0xFFFF)


def p_acs(cat, p1=0, p2=0, p3=0, p4=0, p5=0, p6=0):
    """ActorControlSelf 522, 32 B: u16 cat, pad, p1..p6 u32, pad. Byte-identical to e3_exp.p_acs (MEASURED recorder)."""
    m = 0xFFFFFFFF
    return struct.pack('<HxxIIIIIII', cat, p1 & m, p2 & m, p3 & m, p4 & m, p5 & m, p6 & m, 0)


def p_init_director(handler, content_id, flags=0):
    """ACS 100: p1 handler, p2 contentId (REF Kawari: u16 + 2 pad = InstanceContent row for a content director, 0xFFFF otherwise),
    p3 flags (REF Kawari: 1 = explorer mode). MEASURED-STATIC: 0xb49810 compares p2 with Director+0x340 for 'already exists'."""
    return p_acs(CAT_INIT_DIRECTOR, handler, content_id & 0xFFFF, flags)


def p_director_update(handler, category, a1=0, a2=0):
    return p_acs(CAT_DIRECTOR_UPDATE, handler, category, a1, a2)


def p_director_vars(handler, seq=0, flags=0, vars_=b''):
    """834, 24 B (MEASURED-STATIC): +0 u32 handler, +4 u8 sequence (Director+0x348; a change calls vfunc 0x920), +5 u8 flags (+0x349),
    +6 var bytes (findings: 12; Kawari: 10 data + 4 u16 unk = same 24 B). Initial 0 / 0 / zeros: REF Kawari build_var_segment with a
    default DirectorData (Kawari names +4 'flag', +5 'branch'). Other sequence values only through the 'director vars' test aid."""
    v = bytes(vars_)[:18]
    return struct.pack('<IBB', handler & 0xFFFFFFFF, seq & 0xFF, flags & 0xFF) + v.ljust(18, b'\0')


def packed_float(f):
    """REF Kawari write_packed_float: u16 = ((f + 1000) * 100) * 0.327675."""
    return max(0, min(0xFFFF, int(((float(f) + 1000.0) * 100.0) * 0.327675)))


def unpacked_float(u):
    return ((u / 0.327675) / 100.0) - 1000.0


def quantized_rotation(r):
    """REF Kawari write_quantized_rotation: u16 = ((r + pi) / 2pi) * 65535."""
    return max(0, min(0xFFFF, int(((float(r) + math.pi) / (2.0 * math.pi)) * 65535.0)))


def p_create_treasure(base_id, entity, layout_id, pos, rot=0.0, index=0, item_count=0, event_state=0, kind=TREASURE_KIND_DEFAULT,
                      hidden=False, handler=0, sg_row=0, not_targetable=False, items=()):
    """240 CreateTreasure, 112 B. +0 base (Treasure row), +4 entity, +8 layout, +0xe spawn index, +0x10 event state: MEASURED-STATIC reads
    in 0xa84920. The rest REF (ClientStructs SpawnTreasurePacket / Kawari SpawnTreasure): +0xc u16 rotation, +0xf item count, +0x11 kind,
    +0x12 hidden, +0x14/+0x18/+0x1c countdown/start/claim f32, +0x20 handler (event id), +0x24 exported SG row, +0x28 not targetable,
    +0x2a 3 x u16 packed position, +0x30 16 x u32 lootable item ids."""
    b = bytearray(112)
    struct.pack_into('<III', b, 0, base_id, entity, layout_id)
    struct.pack_into('<HBBBBB', b, 0xc, quantized_rotation(rot), index & 0xFF, item_count & 0xFF, event_state & 0xFF, kind & 0xFF, 1 if hidden else 0)
    struct.pack_into('<II', b, 0x20, handler & 0xFFFFFFFF, sg_row)
    b[0x28] = 1 if not_targetable else 0
    struct.pack_into('<HHH', b, 0x2a, *(packed_float(c) for c in pos))
    for i, it in enumerate(list(items)[:16]):
        struct.pack_into('<I', b, 0x30 + 4 * i, it)
    return bytes(b)


def p_open_treasure(pos, entity):
    """940, 24 B (MEASURED-STATIC 0xa84b90 -> 0x1633ef0): +0..+8 xyz f32, +0x10 entity. +0xc / +0x14 UNKNOWN (0)."""
    return struct.pack('<fffIII', float(pos[0]), float(pos[1]), float(pos[2]), 0, entity, 0)


def p_treasure_fade_out(entity):
    """926, 8 B: +0 entity (MEASURED-STATIC: the handler takes an actor id; offset 0 INFERRED; Kawari names both u32 unk)."""
    return struct.pack('<II', entity, 0)


# ---- duty data (SHEET values already extracted by the lane-duty builder; no sheet re-read here)
_cache = {}


def load_duty_info(cfc, root=DUTY_DATA):
    """Director facts for one ContentFinderCondition row from data/original-client/duties/cfc-<n>.json, or None."""
    key = (int(cfc), root)
    if key in _cache:
        return _cache[key]
    path = os.path.join(root, 'cfc-%d.json' % int(cfc))
    if not os.path.exists(path):
        _cache[key] = None
        return None
    with open(path, encoding='utf-8') as f:
        d = json.load(f)
    du = d.get('duty', {}); ic = d.get('instanceContent', {}).get('readAndCrossChecked', {}); au = d.get('audio', {})
    info = dict(
        cfc=int(cfc), territory=int(du.get('territoryType', 0)), row=int(du.get('instanceContentRow', 0)),
        time_limit_s=int(ic.get('TimeLimitmin', du.get('timeLimitMin', 0)) or 0) * 60,
        win_bgm=int(ic.get('WinBGM', au.get('winBgm', 0)) or 0), bgm=int(ic.get('BGM', au.get('bgmOverride', 0)) or 0),
        level_sync=int(du.get('levelSync') or d.get('levelSync') or 0),      # ContentFinderCondition ClassJobLevelSync (SHEET T1)
        coffers=[dict(layout=int(m['instanceId']), base=int(m.get('treasureRow', 0)), pos=tuple(m['position']), observed=m.get('observed'))
                 for m in d.get('coffers', {}).get('markers', [])],
        source=os.path.relpath(path, os.path.join(HERE, '..', '..')).replace('\\', '/'))
    _cache[key] = info
    return info


class Pkt:
    """One packet to send: name (zone_c name), opcode (None = the name's own opcode), payload, tag (DIRECTOR log tag), label (evidence)."""
    __slots__ = ('name', 'opcode', 'payload', 'tag', 'label')

    def __init__(self, name, opcode, payload, tag, label):
        self.name, self.opcode, self.payload, self.tag, self.label = name, opcode, payload, tag, label

    def __repr__(self):
        return 'Pkt(%s %s %s %s)' % (self.tag, self.name, self.opcode, self.payload.hex())


def _ctl(cat, p1, p2=0, p3=0, p4=0, tag='', label=''):
    return Pkt(CARRIER, None, p_acs(cat, p1, p2, p3, p4), tag, label)


class DirectorState:
    """The InstanceContent director of one duty entry. Every method returns a list of Pkt; the caller sends and logs them."""

    def __init__(self, cfc, territory=None, row=None, time_limit_s=None, win_bgm=None, root=DUTY_DATA, kind=HANDLER_INSTANCE_CONTENT, flags=0):
        info = load_duty_info(cfc, root) or {}
        self.info = info
        self.cfc = int(cfc)
        self.territory = int(territory if territory is not None else info.get('territory', 0))
        self.row = int(row if row is not None else info.get('row', 0))
        self.time_limit_s = int(time_limit_s if time_limit_s is not None else info.get('time_limit_s', 0))
        self.win_bgm = int(win_bgm if win_bgm is not None else info.get('win_bgm', 0))
        self.kind = kind
        self.handler = handler_id(self.row, kind)
        self.flags = flags
        self.seq = 0
        self.inited = False; self.init_return = None; self.vars_sent = 0
        self.commenced = False; self.completed = False; self.wipes = 0
        self.treasures = {}          # entity -> dict(base, layout, pos, faded)
        self.next_entity = TREASURE_ENTITY_BASE

    def describe(self):
        return 'cfc %d territory %d InstanceContent row %d handler %#x timeLimit %d s WinBGM %d (%s)' % (
            self.cfc, self.territory, self.row, self.handler, self.time_limit_s, self.win_bgm, self.info.get('source', 'no cfc file'))

    # -- chain
    def init(self, content_id=None, flags=None):
        self.inited = True
        cid = self.row if content_id is None else content_id
        return [Pkt('ActorControlSelf', None, p_init_director(self.handler, cid, self.flags if flags is None else flags), 'ACS100 InitDirector',
                    'MEASURED-STATIC cat/handler type; contentId=InstanceContent row REF Kawari; flags 0 REF Kawari (no explorer mode)')]

    def on_init_return(self, p1):
        self.init_return = p1
        return self.vars()

    def vars(self, seq=None, flags=0, vars_=b''):
        if seq is not None:
            self.seq = seq & 0xFF
        self.vars_sent += 1
        return [Pkt('DirectorVars', OP_DIRECTOR_VARS, p_director_vars(self.handler, self.seq, flags, vars_), '834 DirectorVars',
                    'MEASURED-STATIC layout; seq %d flags %d (0/0 = REF Kawari default)' % (self.seq, flags))]

    def commence(self, seconds=None):
        self.commenced = True
        s = self.time_limit_s if seconds is None else int(seconds)
        return [_ctl(CAT_DIRECTOR_UPDATE, self.handler, EV_COMMENCE, s, 0, 'ACS109 0x40000001 DutyCommence',
                     'MEASURED-STATIC p1=time limit s; %d s = SHEET TimeLimitmin*60' % s)]

    def complete(self, variant='2', bgm=None):
        """variant '2' (default): 0x40000002 {WinBGM}; '3': 0x40000003 {1}; '23': both. Then ACS 130 and ACS 131."""
        self.completed = True
        out = []
        if '2' in variant:
            b = self.win_bgm if bgm is None else int(bgm)
            out.append(_ctl(CAT_DIRECTOR_UPDATE, self.handler, EV_COMPLETE2, b, 0, 'ACS109 0x40000002 DutyComplete',
                            'MEASURED-STATIC p1=BGM; BGM %d = SHEET InstanceContent.WinBGM' % b))
        if '3' in variant:
            out.append(_ctl(CAT_DIRECTOR_UPDATE, self.handler, EV_COMPLETE3, 1, 0, 'ACS109 0x40000003 {1}',
                            'MEASURED-STATIC p1==1 -> UI event 0x5a; REF Kawari DutyCompleted'))
        out += self.clear_flags()
        return out

    def clear_flags(self):
        return [_ctl(CAT_SET_CONTENT_CLEAR_FLAG, self.row, 1, 0, 0, 'ACS130 SetContentClearFlag',
                     'MEASURED-STATIC category; params UNKNOWN (p1 InstanceContent row, p2 1 INFERRED)'),
                _ctl(CAT_UNLOCK_INSTANCE_CONTENT, self.row, 1, 0, 0, 'ACS131 UnlockInstanceContent',
                     'MEASURED-STATIC category; REF Kawari {InstanceContent row, unlocked 1}')]

    def wipe(self):
        self.wipes += 1
        return [_ctl(CAT_DIRECTOR_UPDATE, self.handler, EV_WIPE, 0, 0, 'ACS109 0x40000005 Wipe', 'MEASURED-STATIC; args 0 REF Kawari')]

    def restart(self):
        return [_ctl(CAT_DIRECTOR_UPDATE, self.handler, EV_RESTART, 0, 0, 'ACS109 0x40000006 Recommence', 'MEASURED-STATIC; args 0 REF Kawari')]

    def update(self, category, a1=0, a2=0):
        return [_ctl(CAT_DIRECTOR_UPDATE, self.handler, category, a1, a2, 'ACS109 %#x' % category, 'TEST AID raw DirectorUpdate')]

    def terminate(self):
        self.inited = False
        return [_ctl(CAT_TERMINATE_DIRECTOR, self.handler, 0, 0, 0, 'ACS101 TerminateDirector', 'MEASURED-STATIC category; p1 handler REF Kawari')]

    # -- treasure
    def nearest_coffer(self, pos):
        cs = self.info.get('coffers') or []
        if not cs:
            return None
        return min(cs, key=lambda c: sum((a - b) ** 2 for a, b in zip(c['pos'], pos)))

    def treasure(self, player_pos, player_rot=0.0, where='player', distance=2.5, kind=TREASURE_KIND_DEFAULT, item_count=0):
        """240 near the player (default) or at the nearest real coffer marker. Base (Treasure row) and layout id always come from the nearest
        LVD_treasure_00 marker of this territory (client_layout; base = NonpopInitZone row INFERRED by the lane-duty builder)."""
        c = self.nearest_coffer(player_pos) or dict(layout=0, base=0, pos=tuple(player_pos))
        if where == 'marker':
            pos = tuple(c['pos'])
        else:   # INFERRED facing convention: rot 0 faces +z (Kawari euler_to_direction); 2.5 m in front of the player
            pos = (player_pos[0] + distance * math.sin(player_rot), player_pos[1], player_pos[2] + distance * math.cos(player_rot))
        ent = self.next_entity; self.next_entity += 1
        idx = len(self.treasures) & 0xFF
        self.treasures[ent] = dict(base=c['base'], layout=c['layout'], pos=pos, faded=False, index=idx)
        payload = p_create_treasure(c['base'], ent, c['layout'], pos, player_rot, index=idx, item_count=item_count, kind=kind, handler=self.handler)
        return ent, [Pkt('CreateTreasure', OP_CREATE_TREASURE, payload, '240 CreateTreasure',
                         'base %d layout %d at %s (%s) kind %d count %d; +0..+0x10 MEASURED-STATIC, rest REF ClientStructs/Kawari' % (
                             c['base'], c['layout'], tuple(round(v, 2) for v in pos), where, kind, item_count))]

    def open_treasure(self, entity):
        t = self.treasures.get(entity)
        pos = t['pos'] if t else (0.0, 0.0, 0.0)
        return [Pkt('OpenTreasure', OP_OPEN_TREASURE, p_open_treasure(pos, entity), '940 OpenTreasure', 'MEASURED-STATIC xyz + entity; TEST AID')]

    def fade_treasure(self, entity):
        t = self.treasures.get(entity)
        if t is not None:
            t['faded'] = True
        return [Pkt('TreasureFadeOut', OP_TREASURE_FADE_OUT, p_treasure_fade_out(entity), '926 TreasureFadeOut', 'entity @0 INFERRED')]

    def live_treasure(self):
        live = [e for e, t in self.treasures.items() if not t['faded']]
        return live[0] if live else None
