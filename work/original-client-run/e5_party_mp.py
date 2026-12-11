# E5 party-row HP/MP helper: StatusEffectList (opcode 851) payload builder. Python 3.12 stdlib only; builds bytes, sends nothing.
#
# MEASURED (TC 7.3 exe copy, read-only static analysis):
#   851 dispatch case 0x17c24cd -> recorder hook 0x8086f0 (opcode 0x353, size 0x180, no payload change) -> 0xa72060 -> 0xa71a00.
#   0xa71a00 (source = the packet's actor id):
#     Character: ClassJob <- @0 (0x85a040), Level +0x1cb <- @1, HP +0x1ac <- @4, MaxHP +0x1b0 <- @8,
#                MP +0x1b4 <- u16 @0xc, MaxMP +0x1b8 <- u16 @0xe (combat classes; DoH/DoL go to +0x1bc../+0x1c0..),
#                shield +0x1ce <- @0x10, statuses <- 30 x 12 B from @0x14 (u16 id, u16 param, f32 time, u32 source).
#     GroupManager PartyMember (if in the real party): +0x469 class, +0x46a level, +0x40c HP, +0x410 MaxHP, +0x414 MP, +0x416 MaxMP.
#     Buddy/duty-helper entry (0xa243d0 on Buddy 0x2941ab8, matched by entity): +4 HP <- @4, +8 MaxHP <- @8, +0xe <- (@3 != 0).
#   The helper party row (0xe3cfc0 -> 0xe40980 -> 0xe41020) shows HP/MaxHP from that Buddy entry only; it never writes the MP slots,
#   so 851 fixes the helper-row HP/MaxHP, not MP. MP in party rows needs the GroupManager route (PartyList 136 + 589/851).
# REFERENCE: Kawari core/src/ipc/zone/server/status_effect_list.rs (field order; AGPL, read for behaviour only).
# Obfuscated opcode family: like NpcSpawn 198 it may only be sent after InitZone (mode 0 -> sent plain).
import struct

STATUS_EFFECT_LIST = (851, 384)


def p_status_effect_list(class_job, level, hp, hp_max, mp=0, mp_max=0, shield=0, sync_flag=0, statuses=()):
    """StatusEffectList 384 B. statuses: up to 30 tuples (status_id, param, seconds, source_id)."""
    if len(statuses) > 30:
        raise ValueError('max 30 statuses')
    b = bytearray(STATUS_EFFECT_LIST[1])
    b[0] = class_job & 0xFF
    b[1] = level & 0xFF
    b[3] = 1 if sync_flag else 0
    struct.pack_into('<IIHHB', b, 4, max(hp, 0), max(hp_max, 0), mp & 0xFFFF, mp_max & 0xFFFF, shield & 0xFF)
    for i, (sid, param, secs, src) in enumerate(statuses):
        struct.pack_into('<HHfI', b, 0x14 + 12 * i, sid, param, float(secs), src & 0xFFFFFFFF)
    return bytes(b)


def _selftest():
    p = p_status_effect_list(6, 15, 812, 900, 7000, 10000, shield=5, statuses=[(148, 0, 15.0, 0x40000001)])
    assert len(p) == 384
    assert p[0] == 6 and p[1] == 15 and p[3] == 0
    assert struct.unpack_from('<I', p, 4)[0] == 812 and struct.unpack_from('<I', p, 8)[0] == 900
    assert struct.unpack_from('<H', p, 0xc)[0] == 7000 and struct.unpack_from('<H', p, 0xe)[0] == 10000
    assert p[0x10] == 5
    assert struct.unpack_from('<HHfI', p, 0x14) == (148, 0, 15.0, 0x40000001)
    assert p[0x14 + 12:] == bytes(384 - 0x14 - 12)
    assert p_status_effect_list(3, 1, -5, 100)[4:8] == bytes(4)
    try:
        p_status_effect_list(1, 1, 1, 1, statuses=[(1, 0, 0, 0)] * 31)
    except ValueError:
        pass
    else:
        raise AssertionError('31 statuses accepted')
    print('e5_party_mp selftest ok')


if __name__ == '__main__':
    _selftest()
