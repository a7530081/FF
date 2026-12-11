# lane-flight: pure packet builders for flight / diving / pillion seats (stdlib only, nothing imports this yet).
# Every layout below cites the TC 7.3 exe RVA it was read from (findings.md). Labels: MEASURED (exe/sheet), REFERENCE (Kawari),
# INFERRED. Run `python -I -B flight_packets.py` for the self-check (engineering check only, not client acceptance).
import struct

# ---- opcodes (data/original-client/opcodes-tc-7.3.json, MEASURED dispatcher/sender sites)
S_ACTOR_CONTROL = 921        # 24 B
S_ACTOR_CONTROL_SELF = 522   # 32 B
S_MOUNT = 814                # 16 B
S_PREPARE_ZONING = 474       # 16 B
S_ACTOR_SET_POS = 937        # 24 B (opcode 'verified' in the table; layout REFERENCE Kawari ActorSetPos)
S_CONDITIONS = 792           # 16 B
C_CLIENT_TRIGGER = 119       # 32 B
C_DIVE = 599                 # 32 B, sender 0x1720bf0 (MEASURED)
C_WORLD_INTERACTION = 220    # 32 B, sender 0xa6eee0 (MEASURED)

# ---- ActorControl categories (handler 0xa73d80, table 0xa811a4; MEASURED)
AC_SET_MODE = 2              # p1 mode -> chara+0x2354, p2 param -> +0x2355 (0x8bfc20)
AC_PILLION_DRIVER = 89       # p1 -> chara+0x88 (driver entity id read by 0xa335e0)
AC_AETHER_CURRENT = 164      # see acs_aether_current
AC_SET_CAN_FLY = 165         # p1 byte -> PlayerState+0x5e9 (0x9e46a0)
AC_SEAT_TABLE_SET = 400      # p1 seat (<7), p2 actor id -> [0x29444e8+4+seat*4] (0xa33190)
AC_SEAT_TABLE_CLEAR = 401    # p1 seat, p2 actor id -> clears [0x29444e8+0x20+seat*4] if equal (0xa33350)
AC_UNLOCK_LINK = 41          # p1 link, p2 1 (E15, 0xa7c0a7)
MODE_NORMAL, MODE_MOUNTED, MODE_RIDING_PILLION = 1, 4, 10   # 10 MEASURED (0x866ab9, 0xa335f1); 1/4 REFERENCE (4 = 0xa333b2)

# ---- PlayerSetup (483) payload offsets (copy routine 0x9ddf90, MEASURED via work/travel-re/m_psmap.txt)
PS_COMP_FLG_SET_1_8 = 0xA2          # 1 B -> PlayerState+0x5d1, bit (set-1)
PS_COMP_FLG_SET_9_32 = 0x99C        # 3 B -> PlayerState+0x5d2.., byte (set-9)>>3, bit (set-9)&7
PS_AETHER_CURRENTS = 0x99F          # 56 B -> PlayerState+0x599, bit index = AetherCurrent row - 0x2B0000
PS_AETHER_CURRENTS_LEN = 56
PS_UNLOCK_LINKS = 0x363             # 92 B -> UIState+0x19e2c (E15)
UNLOCK_LINK_DIVE = 340              # tested by the dive gate 0x1721163 (MEASURED)
INITZONE_FLAG_FLYING = 0x0010       # InitZone @0x12 bit4 -> SetCanFly 0x9e46a0 at 0x820141 (MEASURED)
AETHER_CURRENT_BASE = 0x2B0000      # AetherCurrent first row 2818048 (local sheet)


def p_actor_control(cat, p1=0, p2=0, p3=0, p4=0):
    return struct.pack('<HxxIIIII', cat, p1, p2, p3, p4, 0)


def p_acs(cat, p1=0, p2=0, p3=0, p4=0, p5=0, p6=0):
    return struct.pack('<HxxIIIIIII', cat, p1, p2, p3, p4, p5, p6, 0)


def p_mount(mount_id, arg2=1):
    return struct.pack('<HBBIII', mount_id, arg2, 0, 0, 0, 0)


# ------------------------------------------------------------------ flight
def ps_set_comp_flg_set(payload, set_id, on=True):
    """PlayerSetup: mark AetherCurrentCompFlgSet `set_id` (1..32) complete (UI 'attunement complete'; not the flight gate)."""
    if 1 <= set_id <= 8:
        off, bit = PS_COMP_FLG_SET_1_8, set_id - 1
    elif 9 <= set_id <= 32:
        off, bit = PS_COMP_FLG_SET_9_32 + ((set_id - 9) >> 3), (set_id - 9) & 7
    else:
        raise ValueError(set_id)
    if on:
        payload[off] |= 1 << bit
    else:
        payload[off] &= ~(1 << bit) & 0xFF


def ps_set_aether_current(payload, row, on=True):
    idx = row - AETHER_CURRENT_BASE
    if not 0 <= idx < PS_AETHER_CURRENTS_LEN * 8:
        raise ValueError(row)
    off, bit = PS_AETHER_CURRENTS + (idx >> 3), idx & 7
    if on:
        payload[off] |= 1 << bit
    else:
        payload[off] &= ~(1 << bit) & 0xFF


def ps_set_unlock_link(payload, link):
    payload[PS_UNLOCK_LINKS + (link >> 3)] |= 1 << (link & 7)


def initzone_flags(base, can_fly):
    return (base | INITZONE_FLAG_FLYING) if can_fly else (base & ~INITZONE_FLAG_FLYING)


def acs_set_can_fly(on=True):
    """ACS 165 {p1}: PlayerState+0x5e9 = (p1 == 1). Takes effect in the current zone; the next InitZone overwrites it."""
    return p_acs(AC_SET_CAN_FLY, 1 if on else 0)


def acs_aether_current(row_or_ffff, set_id, zone_complete, can_fly_now, screen_image=0, show_help=False, remove=False):
    """ACS 164 (0xa7e3cf, MEASURED): p1 low word = bit index (row - 0x2B0000; 0xFFFF skips the per-current byte), p2 == 1 -> set
    comp-flag `set_id` (p3 bits 24..31), p3 bits 8..23 = ScreenImage shown (0x16b95d0), p5 == 1 -> help 0xcd,
    p6 == 1 -> remove (clears the current, clears the set, SetCanFly(p4)).
    p4 low byte -> SetCanFly ONLY on the p2 == 1 branch (0xa7e432 jne skips it otherwise) or the p6 remove path; with p2 == 0 the
    flight flag is untouched, so use ACS 165 {p1} (acs_set_can_fly) for an unconditional toggle."""
    p1 = 0xFFFFFFFF if row_or_ffff in (None, 0xFFFFFFFF) else row_or_ffff
    p3 = ((set_id & 0xFF) << 24) | ((screen_image & 0xFFFF) << 8)
    return p_acs(AC_AETHER_CURRENT, p1, 1 if zone_complete else 0, p3, 1 if can_fly_now else 0, 1 if show_help else 0, 1 if remove else 0)


# ------------------------------------------------------------------ diving
def acs_unlock_link(link, on=True):
    return p_acs(AC_UNLOCK_LINK, link, 1 if on else 0)


def decode_dive(p):
    """Client 599 (0x1720bf0): f32 rotation @0, f32 target xyz @4, f32 origin xyz @0x10 (MEASURED stores at rsp+0x70..+0x88)."""
    rot, tx, ty, tz, ox, oy, oz = struct.unpack_from('<f3f3f', p, 0)
    return dict(rot=rot, target=(tx, ty, tz), origin=(ox, oy, oz))


def decode_world_interaction(p):
    """Client 220 (0xa6eee0): u32 action @0, p1..p4 @4..@0x10, f32 xyz @0x14 (MEASURED). Surfacing = action 0x25f, p1 = rotation
    quantised u16, p2 = 1 when a landing point was found (0x1720e10)."""
    a, p1, p2, p3, p4, x, y, z = struct.unpack_from('<5I3f', p, 0)
    return dict(action=a, p=(p1, p2, p3, p4), pos=(x, y, z))


def p_prepare_zoning(territory, warp_type, loading_vfx=0, fade=1, hide=0, flags=0, logmsg=0, vfx=0):
    """474, 16 B (MEASURED layout, work/travel-re); warp type 26 = Dive (REFERENCE Kawari WarpType)."""
    return struct.pack('<IHHHBBBBH', logmsg, territory, vfx, loading_vfx, warp_type, hide, fade, flags, 0)


def p_actor_set_pos(pos, rot, warp_type=26, arg=2, filter_key=0):
    """937, 24 B: u16 rotation (quantised) @0, u8 warp @2, u8 arg @3, u32 filter @4, f32 xyz @8, pad (REFERENCE Kawari)."""
    import math
    q = int((rot + math.pi) / (2 * math.pi) * 65535) & 0xFFFF
    return struct.pack('<HBBI3fI', q, warp_type, arg, filter_key, *pos, 0)


# ------------------------------------------------------------------ pillion
def board_steps(owner_actor, passenger_actor, seat_index, mount_row):
    """Seat a companion: seat_index 0-based (< Mount.ExtraSeats). Returns (opcode, payload, source actor) tuples in order.
    MEASURED handlers: AC 89 -> +0x88, AC 2 -> mode/param, AC 400 -> seat table, 814 -> CreateAndSetupMount (mode-10 branch 0x8668fe,
    seat = param-1 at 0x865c35/0x8664ac). Order and the need for each one: REFERENCE (Kawari party.rs) / INFERRED."""
    return [
        (S_ACTOR_CONTROL, p_actor_control(AC_PILLION_DRIVER, owner_actor), passenger_actor),
        (S_ACTOR_CONTROL_SELF, p_acs(AC_SEAT_TABLE_SET, seat_index, passenger_actor), owner_actor),
        (S_ACTOR_CONTROL, p_actor_control(AC_SET_MODE, MODE_RIDING_PILLION, seat_index + 1), passenger_actor),
        (S_MOUNT, p_mount(mount_row), passenger_actor),
    ]


def alight_steps(owner_actor, passenger_actor, seat_index):
    """INFERRED: Mount 814 {0} on the passenger takes the 0x866f00 unmount path; mode back to normal; seat table cleared."""
    return [
        (S_MOUNT, p_mount(0), passenger_actor),
        (S_ACTOR_CONTROL, p_actor_control(AC_SET_MODE, MODE_NORMAL, 0), passenger_actor),
        (S_ACTOR_CONTROL_SELF, p_acs(AC_SEAT_TABLE_CLEAR, seat_index, passenger_actor), owner_actor),
    ]


def conditions_byte_mask(in_flight=False, swimming=False, diving=False):
    """Server bits for 792 (lane-e15-re cond_server_bits): cond 77 InFlight = bit 47 (byte 5, 0x80), 80 Swimming = bit 50 (byte 6,
    0x04), 81 Diving = bit 51 (byte 6, 0x08). Returns {byte index: mask} to OR into any 792 sent while these states hold."""
    m = {}
    if in_flight:
        m[5] = m.get(5, 0) | 0x80
    if swimming:
        m[6] = m.get(6, 0) | 0x04
    if diving:
        m[6] = m.get(6, 0) | 0x08
    return m


if __name__ == '__main__':
    ok = 0
    b = bytearray(2848)
    ps_set_comp_flg_set(b, 19); assert b[0x99C + 1] == 0x04; ok += 1          # set 19 -> byte 1 bit 2
    ps_set_comp_flg_set(b, 8); assert b[0xA2] == 0x80; ok += 1
    ps_set_aether_current(b, 2818308); assert b[0x99F + (260 >> 3)] == 1 << (260 & 7); ok += 1
    ps_set_unlock_link(b, UNLOCK_LINK_DIVE); assert b[0x363 + 42] == 0x10; ok += 1
    assert len(acs_set_can_fly()) == 32 and len(acs_aether_current(2818308, 19, True, True)) == 32; ok += 1
    a = acs_aether_current(2818308, 19, True, True, 0x1234)
    cat, p1, p2, p3, p4, p5, p6 = struct.unpack_from('<HxxIIIIII', a); assert (cat, p1 & 0xFFFF, p2, p3 >> 24, (p3 >> 8) & 0xFFFF, p4) == (164, 260, 1, 19, 0x1234, 1); ok += 1
    assert initzone_flags(0x0002, True) == 0x0012 and initzone_flags(0x0012, False) == 0x0002; ok += 1
    assert [len(x[1]) for x in board_steps(0x10000001, 0x40000010, 0, 151)] == [24, 32, 24, 16]; ok += 1
    assert len(p_prepare_zoning(613, 26, 474)) == 16 and len(p_actor_set_pos((1, 2, 3), 0.0)) == 24; ok += 1
    d = decode_dive(struct.pack('<f3f3f4x', 1.0, 1, 2, 3, 4, 5, 6)); assert d['target'] == (1, 2, 3); ok += 1
    assert conditions_byte_mask(True, False, True) == {5: 0x80, 6: 0x08}; ok += 1
    print('flight_packets self-check', ok, 'ok')
