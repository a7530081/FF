"""Event / shop / aetheryte / quest packet encode-decode for the TC 7.3 client (build 2026.11.05).

Pure functions only: no sockets, no game state, no imports outside the standard library.
Every layout here is described, with confidence labels and exe addresses, in docs/original-client-event-packets.md.
  MEASURED  = read from the TC exe handler or send site (RVA cited in the doc)
  REFERENCE = taken from Kawari / Sapphire / FFXIVClientStructs (emulator behaviour, not truth)
  INFERRED  = deduced from slot order or code shape; still needs a live owner check
Server -> client payloads are returned WITHOUT the 0x20-byte segment/IPC headers (caller frames them).
"""
import struct

# ---------------------------------------------------------------- handler ids
HANDLER_TYPE = {  # handler id = (type << 16) | row; MEASURED against TC sheet row ranges
    'Quest': 0x01, 'Warp': 0x02, 'GilShop': 0x04, 'Aetheryte': 0x05, 'GuildleveAssignment': 0x06,
    'DefaultTalk': 0x09, 'CustomTalk': 0x0B, 'SpecialShop': 0x1B,
    'SwitchTalk': 0x1F,   # E19: SwitchTalk sheet row ids 0x1F0000+ (docs/territory-npcs.md; MEASURED live: 766 handler 0x1f000b at 雅雅凱)
}


def handler_id(kind, row):
    return (HANDLER_TYPE[kind] << 16) | (row & 0xFFFF)


def handler_kind(hid):
    t = hid >> 16
    for k, v in HANDLER_TYPE.items():
        if v == t:
            return k
    return 'type%#x' % t


# EventStart type byte (REFERENCE Kawari EventType; Talk confirmed by the 766 send site choosing type 1, MEASURED)
EVENT_TYPE = {'Talk': 1, 'Emote': 2, 'WithinRange': 10, 'OutsideRange': 11, 'EnterTerritory': 15,
              'ActionResult': 18, 'Say': 23, 'TableGame': 24}

# EventPlay scene flags (REFERENCE Kawari SceneFlags)
SCENE_FLAGS = {'NO_DEFAULT_CAMERA': 0x1, 'CONDITION_CUTSCENE': 0x400, 'HIDE_UI': 0x800, 'HIDE_HOTBAR': 0x2000,
               'DISABLE_SKIP': 0x80000}

INVALID_ACTOR = 0xE0000000

# GameObject ObjectKind (REFERENCE FFXIVClientStructs GameObject.cs; Kawari uses the same numbering).
# Used by NpcSpawn kind byte (common +0x71, packet +0x81) and ObjectSpawn +1. TC 0xa84570 takes a separate branch
# for kind 0xb (= AreaObject in this enum, MEASURED branch / REFERENCE name).
OBJECT_KIND = {'Pc': 1, 'BattleNpc': 2, 'EventNpc': 3, 'Treasure': 4, 'Aetheryte': 5, 'GatheringPoint': 6,
               'EventObj': 7, 'Mount': 8, 'Companion': 9, 'Retainer': 10, 'AreaObject': 11}


def game_object_id(object_id, obj_type=0):
    """GameObjectId u64: low dword = entity/base id, byte 4 = type (REFERENCE ClientStructs).
    Server-spawned actors: (entity id, 0). Client-local ENpc: (ENpcBase id, 1)."""
    return (object_id & 0xFFFFFFFF) | ((obj_type & 0xFF) << 32)


# ---------------------------------------------------------------- server -> client: event control
# EventPlay family (dispatch 0x17c2ee6, handler 0xa6d130). (param capacity, opcode, wire payload size) MEASURED
# from recorder 0x808210, except the 255-capacity size (1048 recorder vs 1052 Kawari).
EVENT_PLAY = [(2, 502, 40), (4, 221, 48), (8, 647, 64), (16, 588, 96), (32, 764, 160), (64, 349, 288),
              (128, 626, 544), (255, 946, 1048)]
# Resume family, slots 354..361 (handler 0xa6d220 -> 0xb67ea0). Opcodes MEASURED; capacity/size INFERRED.
EVENT_RESUME = [(2, 399, 16), (4, 958, 24), (8, 752, 40), (16, 168, 72), (32, 759, 136), (64, 184, 264),
                (128, 879, 520), (255, 574, 1032)]
EVENT_START = 721     # 24 B, MEASURED (0xa6d360 -> 0xb67ff0)
EVENT_FINISH = 177    # 16 B, MEASURED (0xa6d3c0 -> 0xb687b0)
OBJECT_SPAWN = 786    # 64 B, MEASURED (0xa84570)


def _pick(table, n):
    for cap, op, size in table:
        if n <= cap:
            return cap, op, size
    raise ValueError('too many params: %d' % n)


def event_start(target, handler, ev_type=1, flags=0, arg=0):
    """721: +0 target u64, +8 handler u32, +0xc type u8, +0xd flags u8, +0x10 arg u32."""
    b = bytearray(24)
    struct.pack_into('<QIBBxxI', b, 0, target, handler, ev_type, flags, arg)
    return EVENT_START, bytes(b)


def event_play(target, handler, scene, params=(), flags=0):
    """EventPlay family: +0 target u64, +8 handler, +0xc scene u16, +0x10 flags u64, +0x18 count u8,
    +0x1c params u32[]. Client ignores it unless an EventStart for the same handler is current (0xb67d90)."""
    params = list(params)
    cap, op, size = _pick(EVENT_PLAY, len(params))
    b = bytearray(size)
    struct.pack_into('<QIH', b, 0, target, handler, scene)
    struct.pack_into('<QB', b, 0x10, flags, len(params))
    for i, p in enumerate(params):
        struct.pack_into('<I', b, 0x1c + 4 * i, p & 0xFFFFFFFF)
    return op, bytes(b)


def event_finish(handler, ev_type=1, result=1, arg=0):
    """177: +0 handler, +4 type u8, +5 result u8, +8 arg u32. handler/type/arg must echo the EventStart."""
    b = bytearray(16)
    struct.pack_into('<IBBxxI', b, 0, handler, ev_type, result, arg)
    return EVENT_FINISH, bytes(b)


def event_resume(handler, scene, resume_id, params=()):
    """Resume family: +0 handler, +4 scene u16, +6 yield id u8, +7 count u8, +8 params. Only acts while the
    handler's scene is yielded (handler+0x90 mask 0x01, set by 0xb41e00), i.e. as an answer to a client EventYield."""
    params = list(params)
    cap, op, size = _pick(EVENT_RESUME, len(params))
    b = bytearray(size)
    struct.pack_into('<IHBB', b, 0, handler, scene, resume_id, len(params))
    for i, p in enumerate(params):
        struct.pack_into('<I', b, 8 + 4 * i, p & 0xFFFFFFFF)
    return op, bytes(b)


def decode_event_play(payload):
    target, handler, scene = struct.unpack_from('<QIH', payload, 0)
    flags, count = struct.unpack_from('<QB', payload, 0x10)
    params = list(struct.unpack_from('<%dI' % count, payload, 0x1c))
    return dict(target=target, handler=handler, scene=scene, flags=flags, params=params)


def decode_event_start(payload):
    target, handler, ev_type, flags, arg = struct.unpack_from('<QIBBxxI', payload, 0)
    return dict(target=target, handler=handler, type=ev_type, flags=flags, arg=arg)


def object_spawn(index, kind, base_id, entity_id, pos, rotation=0, layout_id=0, event_id=0, owner=INVALID_ACTOR,
                 targetable=1, hidden=0, gimmick=0, radius=1.0, fate=0, event_state=0, arg1=0, arg2=0):
    """786 ObjectSpawn, 64 B. Offsets MEASURED from 0xa84570 reads (match ClientStructs SpawnObjectPacket)."""
    b = bytearray(64)
    struct.pack_into('<BBBBIII', b, 0, index, kind, targetable, hidden, base_id, entity_id, layout_id)
    struct.pack_into('<IIIf', b, 0x10, event_id, owner, gimmick, radius)
    struct.pack_into('<HHB', b, 0x22, rotation & 0xFFFF, fate, event_state)
    struct.pack_into('<II3f', b, 0x2c, arg1, arg2, *pos)
    return OBJECT_SPAWN, bytes(b)


# ---------------------------------------------------------------- client -> server
# Return (EventComplete) family, sender 0xa6c6f0. MEASURED.
EVENT_RETURN = [(2, 710, 16), (4, 486, 24), (8, 702, 40), (16, 921, 72), (32, 522, 136), (64, 791, 264),
                (128, 589, 520), (255, 872, 1032)]
EVENT_RETURN_EXT = 512   # 72 B: 8 params + 32-byte block at +0x28, MEASURED
# Yield family, sender 0xa6cb30. MEASURED.
EVENT_YIELD = [(2, 147, 16), (4, 335, 24), (8, 175, 40), (16, 619, 72), (32, 186, 136), (64, 737, 264),
               (128, 438, 520), (255, 385, 1032)]
# String yields: 0xa6cef0 (895/775/454, string from +7) and 0xa6d030 (639). MEASURED.
STRING_YIELD = {895: 16, 775: 24, 454: 40}
STRING_YIELD_EXT = 639

# event-start requests (each sender has a client-local branch instead when the target's event flag bit 2 is set)
CLIENT_START = {
    766: ('Talk', 16),            # MEASURED type 1 (0xb718ec / opcode at 0xb7190a)
    994: ('Emote?', 16),          # INFERRED
    434: ('WithinRange?', 24),    # INFERRED
    364: ('OutsideRange?', 24),   # INFERRED
    506: ('EnterTerritory?', 8),  # INFERRED
    280: ('handler+u8', 8),       # purpose unknown
    953: ('ActionResult?', 24),   # INFERRED
    246: ('Say?', 16),            # INFERRED
}
CLIENT_START_KINDS = frozenset(k for k, _ in CLIENT_START.values() if k != 'Talk')   # E14: answered by the safety net
CLIENT_TRIGGER = 119
TELEPORT_CMD = 0xCA   # 202, Telepo.Teleport 0xa1c4b0 -> 0xa6ed60, MEASURED
AETHERYTE_TICKET = 7569


def _params(payload, off, count):
    return list(struct.unpack_from('<%dI' % count, payload, off))


def decode_client(opcode, payload):
    """Decode a client -> server event packet (payload after the 0x10 IPC header). Returns dict or None."""
    if opcode == 766 or opcode == 994 or opcode == 246:
        target, handler = struct.unpack_from('<QI', payload, 0)
        d = dict(kind=CLIENT_START[opcode][0], target=target, handler=handler,
                 object_id=target & 0xFFFFFFFF, object_type=(target >> 32) & 0xFF)
        if opcode == 994:
            d['emote'] = struct.unpack_from('<H', payload, 0xc)[0]
        elif opcode == 246:
            d['arg'] = struct.unpack_from('<I', payload, 0xc)[0]
        return d
    if opcode in (434, 364):
        arg, handler, x, y, z = struct.unpack_from('<II3f', payload, 0)
        return dict(kind=CLIENT_START[opcode][0], arg=arg, handler=handler, pos=(x, y, z))
    if opcode == 506:
        return dict(kind=CLIENT_START[opcode][0], handler=struct.unpack_from('<I', payload, 0)[0])
    if opcode == 280:
        h, v = struct.unpack_from('<IB', payload, 0)
        return dict(kind=CLIENT_START[opcode][0], handler=h, value=v)
    if opcode == 953:
        target, handler, arg, v = struct.unpack_from('<QIIB', payload, 0)
        return dict(kind=CLIENT_START[opcode][0], target=target, handler=handler, arg=arg, value=v)
    for fam, name in ((EVENT_RETURN, 'return'), (EVENT_YIELD, 'yield')):
        for cap, op, size in fam:
            if op == opcode:
                handler, scene, b6, count = struct.unpack_from('<IHBB', payload, 0)
                count = min(count, cap)
                d = dict(kind=name, handler=handler, scene=scene, params=_params(payload, 8, count))
                d['status' if name == 'return' else 'yield_id'] = b6
                return d
    if opcode == EVENT_RETURN_EXT:
        handler, scene, b6, count = struct.unpack_from('<IHBB', payload, 0)
        return dict(kind='return_ext', handler=handler, scene=scene, status=b6,
                    params=_params(payload, 8, min(count, 8)), extra=bytes(payload[0x28:0x48]))
    if opcode in STRING_YIELD:
        handler, scene, y = struct.unpack_from('<IHB', payload, 0)
        s = bytes(payload[7:STRING_YIELD[opcode]]).split(b'\0', 1)[0]
        return dict(kind='string_yield', handler=handler, scene=scene, yield_id=y, text=s.decode('utf-8', 'replace'))
    if opcode == STRING_YIELD_EXT:
        handler, scene, y = struct.unpack_from('<IHB', payload, 0)
        v = struct.unpack_from('<Q', payload, 8)[0]
        s = bytes(payload[0x10:0x30]).split(b'\0', 1)[0]
        return dict(kind='string_yield_ext', handler=handler, scene=scene, yield_id=y, value=v,
                    text=s.decode('utf-8', 'replace'))
    if opcode == CLIENT_TRIGGER:
        cmd, p1, p2, p3, p4 = struct.unpack_from('<I4I', payload, 0)
        if cmd == TELEPORT_CMD:
            return dict(kind='teleport', aetheryte=p1, use_ticket=bool(p2), sub_index=p3)
        return None
    return None


def encode_client(opcode, payload_fields):
    """Test helper: build what the client would send for the return/yield families (MEASURED layout)."""
    handler, scene, b6, params = payload_fields
    for fam in (EVENT_RETURN, EVENT_YIELD):
        for cap, op, size in fam:
            if op == opcode:
                b = bytearray(size)
                struct.pack_into('<IHBB', b, 0, handler, scene, b6, len(params))
                for i, p in enumerate(params):
                    struct.pack_into('<I', b, 8 + 4 * i, p & 0xFFFFFFFF)
                return bytes(b)
    raise ValueError(opcode)


# ---------------------------------------------------------------- quests (all MEASURED handler reads)
QUEST_ACTIVE_LIST = 398     # 30 x 16 B = 480
UPDATE_QUEST = 718          # 24 B
QUEST_COMPLETE_LIST = 503   # 751 + 64 = 815 read, 816 sent
QUEST_COMPLETE_FLAG = 419   # 8 B
QUEST_TRACKER = 820         # 10 x 2 B = 20 read, 24 sent
QUEST_SLOTS = 30
COMPLETE_BYTES = 751
MARKER_BYTES = 64


def quest_entry(quest_row=0, sequence=0, flags=0, accept_classjob=0, marker_a=0, marker_b=0, variables=b''):
    """16-byte QuestWork entry: +0 quest u16 (row - 0x10000), +2 seq, +3 flags, +4 accept classjob,
    +6/+8 map marker ids, +0xa..+0xf six UI8 variable bytes."""
    q = quest_row - 0x10000 if quest_row >= 0x10000 else quest_row
    b = bytearray(16)
    struct.pack_into('<HBBBxHH', b, 0, q, sequence, flags, accept_classjob, marker_a, marker_b)
    v = bytes(variables)[:6]
    b[0xa:0xa + len(v)] = v
    return bytes(b)


def quest_active_list(entries=()):
    entries = list(entries)
    if len(entries) > QUEST_SLOTS:
        raise ValueError('max 30 active quests')
    body = b''.join(entries) + bytes(16 * (QUEST_SLOTS - len(entries)))
    return QUEST_ACTIVE_LIST, body


def update_quest(slot, entry):
    """718: +0 u8 slot (<30), +4 16-byte entry. Entry quest id 0 clears the slot; a different id on an
    occupied slot is ignored by the client (clear first)."""
    if not 0 <= slot < QUEST_SLOTS:
        raise ValueError(slot)
    b = bytearray(24)
    b[0] = slot
    b[4:20] = entry
    return UPDATE_QUEST, bytes(b)


def set_bit(mask, i):
    """MSB-first bit order: byte i >> 3, mask 0x80 >> (i & 7) (MEASURED 0xa8c244)."""
    mask[i >> 3] |= 0x80 >> (i & 7)


def test_bit(mask, i):
    return bool(mask[i >> 3] & (0x80 >> (i & 7)))


def quest_complete_list(completed_rows=(), markers=()):
    m = bytearray(COMPLETE_BYTES)
    for r in completed_rows:
        set_bit(m, r - 0x10000 if r >= 0x10000 else r)
    k = bytearray(MARKER_BYTES)
    for i in markers:
        set_bit(k, i)
    return QUEST_COMPLETE_LIST, bytes(m) + bytes(k) + b'\0'


def quest_complete_flag(quest_row, complete=True, notify=1, marker_a=0, marker_b=0):
    """419: +0 quest u16, +2 u8 set/clear completed bit, +3 u8 (to 0xb69520), +4/+6 marker ids."""
    q = quest_row - 0x10000 if quest_row >= 0x10000 else quest_row
    return QUEST_COMPLETE_FLAG, struct.pack('<HBBHH', q, 1 if complete else 0, notify, marker_a, marker_b)


def quest_tracker(entries=()):
    """820: 10 x {u8 active, u8 index into the active list}."""
    entries = list(entries)[:10]
    b = bytearray(24)
    for i, (active, idx) in enumerate(entries):
        b[2 * i] = active
        b[2 * i + 1] = idx
    return QUEST_TRACKER, bytes(b)


def decode_quest_active_list(payload):
    out = []
    for i in range(QUEST_SLOTS):
        q, seq, fl, cj, ma, mb = struct.unpack_from('<HBBBxHH', payload, 16 * i)
        if q:
            out.append(dict(slot=i, quest=q + 0x10000, sequence=seq, flags=fl, accept_classjob=cj,
                            markers=(ma, mb), variables=bytes(payload[16 * i + 0xa:16 * i + 0x10])))
    return out


# ---------------------------------------------------------------- shop log rows (TC LogMessage, MEASURED)
LOG_BUY = 1687
LOG_SELL = 1688
LOG_BUYBACK = 1689
SHOP_SCENE_GREETING = 0     # REFERENCE Kawari
SHOP_SCENE_MAIN = 10        # REFERENCE Kawari
SHOP_SCENE_END = 255        # REFERENCE Kawari
SHOP_MODE_BUY = 1           # REFERENCE Kawari yield result[0]; client ExecuteBuy builds [1, index, count] MEASURED
SHOP_MODE_SELL = 2          # REFERENCE
SHOP_MODE_BUYBACK = 3       # REFERENCE Kawari shop.rs (results [3, index]); E20


def shop_scene_flags():
    return SCENE_FLAGS['NO_DEFAULT_CAMERA'] | SCENE_FLAGS['HIDE_HOTBAR']   # 0x2001 = 8193 REFERENCE


# ActorControlSelf categories (exist in the TC switch; meaning REFERENCE)
ACS_TELEPORT_START = 203    # (insufficient_gil, aetheryte_id) -> Telepo 0xa1cb50
ACS_LEARN_TELEPORT = 509    # (aetheryte_id, unlocked) -> 0xa4c520
