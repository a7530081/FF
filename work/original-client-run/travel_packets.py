"""Travel / mount / zone-line / discovery packet codecs for the TC 7.3 client (ffxiv_dx11.exe
sha256 d0a0673b3869f208b786fdc4741174b8ea27e6604d441df82c6b5fcd2d1ead10).

Pure encode/decode, stdlib only, no I/O, no imports from other project modules.  Evidence and labels:
docs/original-client-travel-packets.md.  Labels in comments:
  MEASURED  - read from the exe (address cited)
  REFERENCE - from Kawari/ClientStructs/FFXIVOpcodes/Sapphire, not confirmed in the exe
  INFERRED  - reasoning, not observed
Nothing here has been accepted in a live owner session unless the doc says so.
"""
import struct

# ---------------------------------------------------------------- opcodes (server -> client)
S_MOUNT = 814                 # 16 B, slot 403, handler 0xa87690 (MEASURED)
S_LOCATION_DISCOVERED = 614   # 8 B, slot 438, handler 0xa84ef0 -> 0x81d170 (MEASURED)
S_DISCOVERY_MAPS = 852        # read extent 0x1fc, slot 439, handler 0xa84f10 -> 0x81d040 (MEASURED extent; wire size INFERRED)
S_WEATHER_CHANGE = 233        # 8 B, handler 0xa84ed0 -> 0xc85610 (MEASURED)
S_PREPARE_ZONING = 474        # 16 B, handler 0xa87e40 -> 0x81dca0 (MEASURED)
S_INIT_ZONE = 916             # 112 B, handler 0xa842e0 -> 0x81fdf0 (MEASURED)
S_ACTOR_CONTROL = 921         # 24 B (scrambled), handler 0xa73d80
S_ACTOR_CONTROL_SELF = 522    # 32 B
S_EFFECT = 872                # 120 B (scrambled)
S_PLAYER_SETUP = 483          # 2848 B
# optional list replies (helper A, MEASURED handlers; sizes recorded or REFERENCE)
S_SOCIAL_LIST = 509           # 1136 B reply to client 677
S_BLACKLIST = 471             # 968 B reply to client 386
S_LINKSHELLS = 376            # 448 B reply to client 580
S_UPDATE_SEARCH_INFO = 646    # 216 B reply to client 510 (size REFERENCE)
S_FREE_COMPANY_INFO = 119     # 80 B reply to client 646 (size REFERENCE)

WIRE_SIZE = {S_MOUNT: 16, S_LOCATION_DISCOVERED: 8, S_DISCOVERY_MAPS: 512, S_WEATHER_CHANGE: 8,
             S_PREPARE_ZONING: 16, S_INIT_ZONE: 112, S_ACTOR_CONTROL: 24, S_ACTOR_CONTROL_SELF: 32,
             S_SOCIAL_LIST: 1136, S_BLACKLIST: 968, S_LINKSHELLS: 448, S_UPDATE_SEARCH_INFO: 216,
             S_FREE_COMPANY_INFO: 80}

# ---------------------------------------------------------------- opcodes (client -> server)
C_CLIENT_TRIGGER = 119        # 32 B, sender 0xa6ed60 / 0xa6ee20 (MEASURED)
C_ACTION_REQUEST = 473        # 32 B, sender 0xa709c0 (MEASURED)
C_NEW_DISCOVERY = 479         # 16 B, sender 0x81d450 (MEASURED)
C_ZONE_JUMP = 527             # 24 B, sent 0x81f2de (MEASURED)
C_INIT_ZONE_ACK = 499         # 8 B, network loop 0x1bcbfa4, no reply (MEASURED)
C_MOVE_STATE = 492            # 8 B, 0x5f9f70, no reply (MEASURED send; meaning INFERRED)
C_SOCIAL_LIST = 677           # 16 B
C_BLACKLIST = 386             # 8 B
C_LINKSHELLS = 580            # 8 B
C_SEARCH_INFO = 510           # 8 B
C_FREE_COMPANY = 646          # 8 B

# ---------------------------------------------------------------- ClientTrigger commands (MEASURED sites)
CT_DISMOUNT = 101             # p1 = u8 sequence (UIState+0x1a21d), p2 = 0       0xa4db30 / 0xa4dfa8
CT_SUMMON_MINION = 102        # p1 = Companion row                               0x89ac90
CT_DESPAWN_MINION = 103       #                                                    0x89ac90
CT_ZONE_LOADED = 201          # after loading; p2 = PrepareZoning warp type (MEASURED source; live sample below)
CT_TELEPORT_QUERY = 202       # p1 aetheryte, p2 use ticket, p3 sub index        0xa1c5b1/0xa1c7d0
CT_TELEPORT_CANCEL = 204      # sent if UseAction(1,5) fails after ACS 203 OK     0xa1cc68 path

# ---------------------------------------------------------------- ActorControl categories
ACS_ZONE_IN = 200             # p1 1 fade-in, p2 raise anim, p3 timeline?, p4 VFX (0x820cb0 MEASURED; values REFERENCE)
ACS_TELEPORT_REPLY = 203      # p1 result, p2 aetheryte id, p3 party-offer flag (0xa1cb50 MEASURED)
AC_SET_HOME_POINT = 507       # p1 aetheryte (low byte used, 0xa7c048)
AC_SET_FAVOURITE = 508        # p1 slot, p2 aetheryte (u8)  -> 0x9e2e80
AC_AETHERYTE_UNLOCK = 509     # p1 aetheryte (<240), p2 unlocked  -> 0xa4c520
AC_MINION_UNLOCK = 271        # p1 Companion row, p2 unlocked -> 0xa4d9c0
AC_MOUNT_UNLOCK = 903         # p1 Mount.Order (<0x148), p2 unlocked, p3 Mount row -> 0x9e30d0
AC_DISMOUNT_REPLY = 915       # p1 seq echo, p2 0 normal / 1 condition reset / 2 "cannot dismount while flying"
AC_DISMOUNT_ANIM = 930        # -> 0x867cf0(MountContainer, p1..p4)
AC_WARP_TO_POP = 702          # in-zone warp (0xa7bb5b MEASURED dispatch; args INFERRED)

TELEPORT_OK, TELEPORT_NO_GIL, TELEPORT_CANNOT, TELEPORT_NOT_ATTUNED, TELEPORT_BUSY = 0, 2, 4, 5, 6
TELEPORT_RESULT_LOGMESSAGE = {2: 1669, 4: 1661, 5: 1663, 6: 1665}   # other -> 1661 (MEASURED)

ACTION_TYPE_ACTION, ACTION_TYPE_ITEM, ACTION_TYPE_GENERAL, ACTION_TYPE_COMPANION, ACTION_TYPE_MOUNT = 1, 2, 5, 8, 13
ACTION_SPRINT, ACTION_MOUNT_CAST, ACTION_TELEPORT, ACTION_RETURN = 3, 4, 5, 6   # Action rows (MEASURED sheet)
STATUS_SPRINT = 50
EFFECT_KIND_MOUNT = 0x27      # REFERENCE Kawari
DISCOVER_ALL_REGIONS = 0xa2   # 614 region byte meaning "whole map" (0x81d170 MEASURED)

# PrepareZoning warp types (REFERENCE Kawari names; echoed in CT 201 p2 MEASURED)
WARP_NONE, WARP_NORMAL, WARP_NORMAL_POS, WARP_EXIT_RANGE = 0, 1, 2, 3

# InitZone flags @0x12 (MEASURED bits read by 0x81fdf0; names partly REFERENCE)
INITZONE_LOGIN = 0x0001
INITZONE_LOGIN_BLACKLIST = 0x0002
INITZONE_RESET_QUEUE = 0x0004
INITZONE_FLYING = 0x0010
INITZONE_INSTANCED = 0x0080
INITZONE_FORCED_WEATHER = 0x0200

# ---------------------------------------------------------------- PlayerSetup (483) offsets, payload-relative (MEASURED 0x9ddf90)
PS_HOME_AETHERYTE = 0x8c        # u16 -> PlayerState+0x2c4
PS_FAVOURITE_COUNT = 0x96       # u8  -> PlayerState+0x2c6
PS_AETHERYTE_UNLOCK = 0x363     # 92 B -> UIState+0x19e2c
PS_AETHERYTE_ATTUNE = 0x3bf     # 30 B (240 bits, bit = Aetheryte row) -> UIState+0x19e88
PS_AETHERYTE_ATTUNE_LEN = 30
PS_FAVOURITES = 0x3de           # 4 x u16 -> PlayerState+0x2c8
PS_FREE_AETHERYTES = (0x3e6, 0x3e8)   # u16 each -> PlayerState+0x2d0 / +0x2d2
PS_DISCOVERY16 = 0x3ea          # u16[160]
PS_DISCOVERY32 = 0x52a          # u32[47]
PS_DISCOVERY_END = 0x52a + 47 * 4      # 0x5e6
PS_MOUNT_BITS = 0x2cc           # 41 B, bit = Mount.Order -> PlayerState+0x2ed
PS_MOUNT_BITS_LEN = 41
PS_MINION_BITS = 0x60b          # 71 B, bit = Companion row -> UIState+0x19ecb
PS_MINION_BITS_LEN = 71
PS_NAME = 0x323                 # (zone_c) must not be overlapped
PS_FLAG_866 = 0x866
PLAYER_SETUP_SIZE = 2848

MOUNT_ORDER_MAX = 0x147         # IsMountUnlocked 0x9e3060 rejects Order > 0x147


# ================================================================ helpers
def _bit_set(buf, base, length, index, on=True):
    if index < 0 or index >= length * 8:
        raise ValueError('bit %d outside %d-byte field' % (index, length))
    o = base + (index >> 3)
    m = 1 << (index & 7)            # LSB-first (MEASURED 0x9e3060 / 0xa1bdcd)
    buf[o] = (buf[o] | m) if on else (buf[o] & ~m & 0xFF)


def _bit_get(buf, base, length, index):
    if index < 0 or index >= length * 8:
        return False
    return bool(buf[base + (index >> 3)] & (1 << (index & 7)))


# ================================================================ client decoders
def decode_client_trigger(p):
    """119: u32 cmd @0, p1..p4 u32 @4..0x10, u32 @0x14, u64 target @0x18 (MEASURED 0xa6ed60 / 0xa6ee20)."""
    cmd, p1, p2, p3, p4, p5, tgt = struct.unpack_from('<IIIIIIQ', p, 0)
    return {'cmd': cmd, 'p1': p1, 'p2': p2, 'p3': p3, 'p4': p4, 'p5': p5, 'target': tgt}


def encode_client_trigger(cmd, p1=0, p2=0, p3=0, p4=0, p5=0, target=0):
    """Test helper only (the client is the real sender)."""
    return struct.pack('<IIIIIIQ', cmd, p1, p2, p3, p4, p5, target)


def decode_teleport_query(p):
    d = decode_client_trigger(p)
    if d['cmd'] != CT_TELEPORT_QUERY:
        raise ValueError('not CT 202')
    return {'aetheryte': d['p1'], 'use_ticket': d['p2'], 'sub_index': d['p3']}


def decode_dismount(p):
    d = decode_client_trigger(p)
    if d['cmd'] != CT_DISMOUNT:
        raise ValueError('not CT 101')
    return {'seq': d['p1'] & 0xFF, 'arg': d['p2']}


def decode_action_request(p):
    """473: u8 exec @0, u8 type @1, u32 id @4, u16 seq @8, u16 @0xa, u16 @0xc, u64 target @0x10, u32 arg @0x18 (MEASURED 0xa709c0)."""
    ex, typ, aid, seq, a, b = struct.unpack_from('<BBxxIHHH', p, 0)
    tgt, = struct.unpack_from('<Q', p, 0x10)
    arg, = struct.unpack_from('<I', p, 0x18) if len(p) >= 0x1c else (0,)
    return {'exec': ex, 'type': typ, 'id': aid, 'seq': seq, 'u0a': a, 'u0c': b, 'target': tgt, 'arg': arg}


def classify_action_request(d):
    """Return 'mount', 'sprint', 'teleport', 'return' or None."""
    if d['type'] == ACTION_TYPE_MOUNT:
        return 'mount'
    if d['type'] == ACTION_TYPE_ACTION:
        return {ACTION_SPRINT: 'sprint', ACTION_TELEPORT: 'teleport', ACTION_RETURN: 'return'}.get(d['id'])
    if d['type'] == ACTION_TYPE_GENERAL:   # INFERRED fallback if the client sends GeneralAction rows
        return {4: 'sprint', 7: 'teleport', 8: 'return'}.get(d['id'])
    return None


def decode_new_discovery(p):
    """479: u32 MapRange layout instance id @0, f32 x,y,z @4 (MEASURED 0x81d450)."""
    lid, x, y, z = struct.unpack_from('<Ifff', p, 0)
    return {'layout_id': lid, 'pos': (x, y, z)}


def decode_zone_jump(p):
    """527: u32 exit range layout id @0, f32 x,y,z @4, i32 @0x10 (-1), @0x14 unwritten (MEASURED 0x81f2de)."""
    lid, x, y, z = struct.unpack_from('<Ifff', p, 0)
    extra, = struct.unpack_from('<i', p, 0x10) if len(p) >= 0x14 else (-1,)
    return {'exit_id': lid, 'pos': (x, y, z), 'extra': extra}


def decode_social_list_request(p):
    """677: u64 community @0, u16 next index @8, u8 type @0xa (1 party, 2 friends), u8 seq @0xb, u8 flag @0xc."""
    cid, idx, typ, seq, flag = struct.unpack_from('<QHBBB', p, 0)
    return {'community': cid, 'next_index': idx, 'type': typ, 'seq': seq, 'flag': flag}


# ================================================================ server encoders
def p_mount(mount_id, arg2=1, stain=0, top=0, body=0, legs=0):
    """814, 16 B, source actor = the rider (MEASURED 0xa87690): u16 mount @0, u8 @2, u8 @3, u32 @4/@8/@0xc
    (buddy equipment via 0x86db60). arg2=1 follows Kawari (REFERENCE)."""
    return struct.pack('<HBBIII', mount_id, arg2, stain, top, body, legs)


def decode_mount(p):
    m, a2, st, t, b, l = struct.unpack_from('<HBBIII', p, 0)
    return {'mount': m, 'arg2': a2, 'stain': st, 'top': t, 'body': b, 'legs': l}


def p_location_discovered(map_id, region=DISCOVER_ALL_REGIONS):
    """614, 8 B: u8 region @0 (0xa2 = all), u32 Map row @4 (MEASURED 0x81d170)."""
    return struct.pack('<BxxxI', region, map_id)


def p_discovery_maps(all_set=True):
    """852: u16[160] @0 then u32[47] @0x140; read extent 0x1fc, padded to 512 (padding INFERRED)."""
    b = bytearray(512)
    if all_set:
        struct.pack_into('<160H', b, 0, *([0xFFFF] * 160))
        struct.pack_into('<47I', b, 0x140, *([0xFFFFFFFF] * 47))
    return bytes(b)


def p_weather_change(weather, seconds=20.0, clear_forced=False):
    """233, 8 B: u8 weather @0, u8 flags @1 (bit0 clears forced weather), f32 transition @4 (MEASURED 0xc85610)."""
    return struct.pack('<BBxxf', weather, 1 if clear_forced else 0, seconds)


def p_prepare_zoning(territory, warp_type=WARP_NORMAL, log_message=0, vfx=0, loading_vfx=0,
                     hide_character=0, fade_delay=1, flags=0):
    """474, 16 B (MEASURED 0x81dca0): u32 LogMessage @0, u16 territory @4, u16 vfx @6, u16 loading vfx @8,
    u8 warp type @0xa, u8 hide @0xb, u8 fade delay @0xc (0xFF none), u8 flags @0xd (bit3 keep companion)."""
    return struct.pack('<IHHHBBBBxx', log_message, territory, vfx, loading_vfx, warp_type,
                       hide_character, fade_delay, flags)


def decode_prepare_zoning(p):
    lm, tt, vfx, lv, wt, hide, fade, fl = struct.unpack_from('<IHHHBBBB', p, 0)
    return {'log_message': lm, 'territory': tt, 'vfx': vfx, 'loading_vfx': lv, 'warp_type': wt,
            'hide': hide, 'fade_delay': fade, 'flags': fl}


def p_init_zone(territory, weather, pos, pop_range=0, flags=0, instance=0, cfc=0):
    """916, 112 B, travel-relevant fields only (MEASURED 0x81fdf0): u16 territory @2, u16 instance @4 (if flags&0x80),
    u16 CFC @6, u32 PopRange @0xc, u8 weather @0x10, u16 flags @0x12, f32 pos @0x50.  Festival fields left 0.
    Prefer zone_c.p_init_zone in the live server; this exists for tests and for a standalone bridge."""
    b = bytearray(112)
    struct.pack_into('<HHH', b, 2, territory, instance, cfc)
    struct.pack_into('<I', b, 0x0c, pop_range)
    b[0x10] = weather
    struct.pack_into('<H', b, 0x12, flags)
    struct.pack_into('<fff', b, 0x50, *pos)
    return bytes(b)


def p_actor_control(cat, p1=0, p2=0, p3=0, p4=0):
    """921, 24 B: u16 cat @0, p1..p4 @4..0x10 (MEASURED 0xa73d80)."""
    return struct.pack('<HxxIIIII', cat, p1, p2, p3, p4, 0)


def p_acs(cat, p1=0, p2=0, p3=0, p4=0, p5=0, p6=0):
    """522, 32 B."""
    return struct.pack('<HxxIIIIIII', cat, p1, p2, p3, p4, p5, p6, 0)


def acs_teleport_reply(result, aetheryte, party_offer=0):
    return p_acs(ACS_TELEPORT_REPLY, result, aetheryte, party_offer)


def acs_zone_in(fade_in=1, raise_anim=0, timeline=0, vfx=0):
    return p_acs(ACS_ZONE_IN, fade_in, raise_anim, timeline, vfx)


def acs_dismount_reply(seq, mode=0):
    return p_acs(AC_DISMOUNT_REPLY, seq & 0xFF, mode)


def ac_dismount_anim():
    return p_actor_control(AC_DISMOUNT_ANIM)


def acs_mount_unlock(order, mount_id, unlocked=1):
    if not 0 <= order <= MOUNT_ORDER_MAX:
        raise ValueError('Mount.Order out of range')
    return p_acs(AC_MOUNT_UNLOCK, order, unlocked, mount_id)


def acs_aetheryte_unlock(aetheryte, unlocked=1):
    if not 0 <= aetheryte < 240:
        raise ValueError('aetheryte id >= 240')
    return p_acs(AC_AETHERYTE_UNLOCK, aetheryte, unlocked)


def acs_minion_unlock(companion, unlocked=1):
    return p_acs(AC_MINION_UNLOCK, companion, unlocked)


def acs_set_home(aetheryte):
    return p_acs(AC_SET_HOME_POINT, aetheryte)


def acs_set_favourite(slot, aetheryte):
    return p_acs(AC_SET_FAVOURITE, slot, aetheryte & 0xFF)


def effect_entry_mount(mount_id):
    """8-byte Effect entry, kind 0x27, value = mount id (REFERENCE Kawari layout: kind, param0..2, u8 flags?, u16 value)."""
    return struct.pack('<BBBBBBH', EFFECT_KIND_MOUNT, 1, 0, 0, 0, 0, mount_id)


# ---------------------------------------------------------------- optional list replies (helper A, MEASURED handlers)
def p_social_list_reply(req):
    """509, 1136 B: echoes type @0xc, seq @0xd, flag @0xe; next index @8 = 0; 10 x 112 B empty entries @0x10."""
    b = bytearray(1136)
    struct.pack_into('<Q', b, 0, req.get('community', 0))
    b[0xc], b[0xd], b[0xe] = req['type'] & 0xFF, req['seq'] & 0xFF, req.get('flag', 0) & 0xFF
    return bytes(b)


def p_blacklist_reply(seq):
    """471, 968 B: 20 x 48 B entries, @0x3c0 next index 0, @0x3c1 first page 0, @0x3c2 seq echo."""
    b = bytearray(968)
    b[0x3c2] = seq & 0xFF
    return bytes(b)


def p_linkshells_reply():
    return bytes(448)


def p_search_info_reply(result=0xFFFFFFFF):
    """646, 216 B: result @0x10 (0 prints LogMessage 80); 0xFFFFFFFF stays silent (INFERRED)."""
    b = bytearray(216)
    struct.pack_into('<I', b, 0x10, result)
    return bytes(b)


def p_free_company_reply():
    return bytes(80)


# ================================================================ PlayerSetup patches
def ps_set_mount(buf, order, on=True):
    """Unlock a mount in a PlayerSetup payload by Mount.Order (not row id)."""
    if order < 0 or order > MOUNT_ORDER_MAX:
        raise ValueError('Mount.Order %d not unlockable (Order -1 rows are never unlocked)' % order)
    _bit_set(buf, PS_MOUNT_BITS, PS_MOUNT_BITS_LEN, order, on)


def ps_mount_unlocked(buf, order):
    return _bit_get(buf, PS_MOUNT_BITS, PS_MOUNT_BITS_LEN, order)


def ps_set_attuned(buf, aetheryte, on=True):
    _bit_set(buf, PS_AETHERYTE_ATTUNE, PS_AETHERYTE_ATTUNE_LEN, aetheryte, on)


def ps_attuned(buf, aetheryte):
    return _bit_get(buf, PS_AETHERYTE_ATTUNE, PS_AETHERYTE_ATTUNE_LEN, aetheryte)


def ps_set_minion(buf, companion, on=True):
    _bit_set(buf, PS_MINION_BITS, PS_MINION_BITS_LEN, companion, on)


def ps_set_home(buf, aetheryte):
    struct.pack_into('<H', buf, PS_HOME_AETHERYTE, aetheryte)


def ps_set_favourites(buf, ids):
    ids = list(ids)[:4]
    buf[PS_FAVOURITE_COUNT] = len(ids)
    struct.pack_into('<4H', buf, PS_FAVOURITES, *(ids + [0] * (4 - len(ids))))


def ps_set_free_aetherytes(buf, a=0, b=0):
    struct.pack_into('<H', buf, PS_FREE_AETHERYTES[0], a)
    struct.pack_into('<H', buf, PS_FREE_AETHERYTES[1], b)


def ps_discover_all(buf):
    """Mark every map region discovered so the client never sends 479 (MEASURED copy 0x9df457)."""
    struct.pack_into('<160H', buf, PS_DISCOVERY16, *([0xFFFF] * 160))
    struct.pack_into('<47I', buf, PS_DISCOVERY32, *([0xFFFFFFFF] * 47))


# ================================================================ time
def eorzea_time(unix_seconds):
    """ET hours/minutes from real time (REFERENCE: 1 Eorzean hour = 175 s)."""
    et = int(unix_seconds * 3600 / 175)
    return (et // 3600) % 24, (et // 60) % 60
