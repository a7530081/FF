# E17 flight / diving / pillion seats for the original-client front. CODE ONLY, NEVER RUN LIVE (2026-12-07: no display, no client started).
# E19: OF_FLIGHT is now default ON (see on() below; OF_FLIGHT=0 = off); the others stay opt-in. Read at call time:
#   OF_FLIGHT     InitZone flag 0x10 in open zones, ACS 165 on a mid-zone unlock, MountFlyingCondition quests in 503, aether-current bits in
#                 PlayerSetup, CT 616 logged and Condition 47 (InFlight) held while companions ride pillion.
#   OF_DIVE=1     UnlockLink 340 in PlayerSetup, client 599 (dive) / 220 action 0x25f (surface) answered with PrepareZoning 474 (warp 26) +
#                 ActorSetPos 937, Condition 51 (Diving) held while submerged; 5 s safety release.
#   OF_PILLION=1  companions take 0-based pillion seats with work/lane-flight/flight_packets.board_steps; alight reverses.
#   OF_FLIGHT_TEST_ZONES=140,141  TEST AID (labelled, only with OF_FLIGHT=1): treat these territories as open in the front (measurement 1).
# With OF_FLIGHT=0 and the others unset nothing in this module is called by bridge_front / zone_c (test_e17_flight.py checks those bytes).
#
# Evidence tags: MEASURED-STATIC = exe RVA / sheet row (work/lane-flight/findings.md); REF-unverified = Kawari layout never seen in TC;
# INFERRED; implementation_choice. Sources: work/lane-flight/{findings.md,proposal.md,flight_packets.py}, data/original-client/travel/flight-e17.json.
import json, math, os, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
LANE = os.path.normpath(os.path.join(HERE, '..', 'lane-flight'))
if LANE not in sys.path:
    sys.path.append(LANE)
import flight_packets as fp  # noqa: E402  (pure builders, stdlib only)
import travel_packets as tpk  # noqa: E402

DATA = os.path.join(HERE, '..', '..', 'data', 'original-client', 'travel', 'flight-e17.json')

C_DIVE = fp.C_DIVE                         # 599, 32 B (sender 0x1720bf0, MEASURED-STATIC)
C_WORLD_INTERACTION = fp.C_WORLD_INTERACTION   # 220, 32 B (sender 0xa6eee0, MEASURED-STATIC)
WI_SURFACE = 0x25f                         # 220 action id of surfacing (0xa6eee0 caller 0x1720e10, MEASURED-STATIC)
CT_START_FLYING = 616                      # client trigger sent at take-off (0x1722280, MEASURED-STATIC); no reply known (INFERRED)
WARP_DIVE = 26                             # REF-unverified (Kawari WarpType::Dive)
LOADING_VFX_DIVE, LOADING_VFX_SURFACE = 474, 483   # REF-unverified
DIVE_SAFETY_S = 5.0                        # implementation_choice: unverified reply -> release after 5 s
DIVE_SETTLE_M = 3.0                        # a client position within this distance of the target counts as 'arrived' (INFERRED)
SEAT_LIMIT = 7                             # client seat index < 7 (0x865c35 / 0x8664ac, MEASURED-STATIC)
# Conditions 792 server bits (MEASURED-STATIC lane-e15-re cond_server_bits): byte index -> mask
COND_IN_FLIGHT = (5, 0x80)                 # bit 47 = Condition 77 InFlight
COND_SWIMMING = (6, 0x04)                  # bit 50 = Condition 80
COND_DIVING = (6, 0x08)                    # bit 51 = Condition 81 Diving
HELD_MASK = {5: 0x80, 6: 0x0C}             # the bits _conditions_release preserves (47, 50, 51)


# E19 world task 5 (implementation_choice, owner measurement: flight worked in 141 with a test-aid zone): OF_FLIGHT is DEFAULT ON. A zone is flyable
# only when the rules' flight state opens it (FlightUnlock milestone quests / FlightZones; adaptation, see RunService.FlightSync); OF_FLIGHT=0 turns
# every flight path off (the E16 bytes). OF_DIVE / OF_PILLION stay opt-in (their replies are REF-unverified). OF_FLIGHT_TEST_ZONES stays a labelled test aid.
DEFAULT_ON = ('OF_FLIGHT',)


def on(name):
    v = os.environ.get(name)
    return v != '0' if name in DEFAULT_ON else v == '1'


_data = None


def data():
    global _data
    if _data is None:
        with open(DATA, encoding='utf-8') as f:
            _data = json.load(f)
    return _data


def fly_quests():
    """MountFlyingCondition quests of the flying mounts (flight-e17.json; 66060 only in TC 7.3)."""
    return sorted({m['flyQuest'] for m in data()['mounts'].values() if m['canFly'] and m.get('flyQuest') and m['flyQuest'] != 65536})


def test_zones():
    """TEST AID OF_FLIGHT_TEST_ZONES (only meaningful with OF_FLIGHT=1)."""
    return {int(x) for x in os.environ.get('OF_FLIGHT_TEST_ZONES', '').split(',') if x.strip().isdigit()}


# ------------------------------------------------------------------ Conditions 792
def apply_held(payload, held):
    """OR the held server bits (47/50/51 only) into a 16-byte 792 payload."""
    b = bytearray(payload)
    for i, m in (held or {}).items():
        b[i] |= m & HELD_MASK.get(i, 0)
    return bytes(b)


def set_held(held, bit, value):
    i, m = bit
    held = dict(held or {})
    held[i] = (held.get(i, 0) | m) if value else (held.get(i, 0) & ~m & 0xFF)
    if not held[i]:
        held.pop(i)
    return held


# ------------------------------------------------------------------ flight
def flight_open(state, territory, duty=False):
    """Front decision for the InitZone flag: never for a duty InitZone; the rules' zones list or the TEST AID list."""
    if duty:
        return False
    zones = set((state or {}).get('zones') or []) | test_zones()
    return territory in zones


def initzone_with_flight(payload, can_fly):
    """InitZone u16 @0x12 |= 0x10 (MEASURED-STATIC 0x820130..0x820141 -> SetCanFly 0x9e46a0, recomputed on every InitZone)."""
    b = bytearray(payload)
    flags = struct.unpack_from('<H', b, 0x12)[0]
    struct.pack_into('<H', b, 0x12, fp.initzone_flags(flags, can_fly))
    return bytes(b)


def acs_can_fly(on_=True):
    return fp.acs_set_can_fly(on_)


def sets_currents(sets):
    d = data()['sets']
    return [c for s in sets for c in d.get(str(s), {}).get('currents', [])]


def patch_player_setup(payload, flight_state=None, dive=False):
    """PlayerSetup 483 (2848 B): comp-flag bits (0xa2 / 0x99c) and every aether current (0x99f) of the open sets (UI 'attunement complete'; not the
    flight gate, MEASURED-STATIC copy routine 0x9ddf90); UnlockLink 340 (dive gate 0x1721163) when dive."""
    b = bytearray(payload)
    for s in (flight_state or {}).get('sets') or []:
        if 1 <= int(s) <= 32:
            fp.ps_set_comp_flg_set(b, int(s))
    for c in sets_currents((flight_state or {}).get('sets') or []):
        try:
            fp.ps_set_aether_current(b, c)
        except ValueError:
            pass
    if dive:
        fp.ps_set_unlock_link(b, fp.UNLOCK_LINK_DIVE)
    return bytes(b)


def patch_complete_list(payload, quests):
    """503: set the MountFlyingCondition quests (adaptation (b): 66060 treated as complete once flight is open anywhere). Bit layout = event_packets
    (MSB first, row - 0x10000); only the packet changes, never the quest mirror or the save."""
    import event_packets as ep
    b = bytearray(payload)
    for q in quests or []:
        i = q - 0x10000 if q >= 0x10000 else q
        if 0 <= i < ep.COMPLETE_BYTES * 8:
            ep.set_bit(b, i)
    return bytes(b)


# ------------------------------------------------------------------ diving (REF-unverified replies)
def rot_from_u16(q):
    return q / 65535.0 * 2 * math.pi - math.pi


def dive_reply(territory, d):
    """Answer to client 599: PrepareZoning 474 {same territory, warp 26, loading vfx 474} + ActorSetPos 937 {rot, warp 26, arg 2, target xyz}.
    LAYOUT REF-unverified (Kawari); TC 937 rotation quantisation unverified. Returns [(name, opcode, payload)]."""
    pz = tpk.p_prepare_zoning(territory, warp_type=WARP_DIVE, loading_vfx=LOADING_VFX_DIVE, fade_delay=1, hide_character=0)
    return [('PrepareZoning', tpk.S_PREPARE_ZONING, pz), ('ActorSetPos', fp.S_ACTOR_SET_POS, fp.p_actor_set_pos(d['target'], d['rot'], WARP_DIVE, 2))]


def surface_reply(territory, w):
    pz = tpk.p_prepare_zoning(territory, warp_type=WARP_DIVE, loading_vfx=LOADING_VFX_SURFACE, fade_delay=1, hide_character=0)
    return [('PrepareZoning', tpk.S_PREPARE_ZONING, pz), ('ActorSetPos', fp.S_ACTOR_SET_POS, fp.p_actor_set_pos(w['pos'], rot_from_u16(w['p'][0] & 0xFFFF), WARP_DIVE, 2))]


def safety_release(origin, rot):
    """INFERRED release after an unanswered / refused dive: ActorSetPos 937 warp 0 back to the origin and ACS 200 ZoneIn (fade in, REFERENCE).
    The caller sends Conditions 792 with Condition 51 cleared afterwards."""
    return [('ActorSetPos', fp.S_ACTOR_SET_POS, struct.pack('<HBBIfffI', int((rot + math.pi) / (2 * math.pi) * 65535) & 0xFFFF, 0, 0, 0, *origin, 0)),
            ('ActorControlSelf', tpk.S_ACTOR_CONTROL_SELF, tpk.acs_zone_in(1, 0, 0, 0))]


# ------------------------------------------------------------------ pillion
def extra_seats(mount_row):
    m = data()['mounts'].get(str(mount_row))
    return min(int(m['extraSeats']), SEAT_LIMIT) if m else 0


def pillion_board(owner, passenger, seat0, mount_row):
    return [(n_of(op), op, payload, src) for op, payload, src in fp.board_steps(owner, passenger, seat0, mount_row)]


def pillion_alight(owner, passenger, seat0):
    return [(n_of(op), op, payload, src) for op, payload, src in fp.alight_steps(owner, passenger, seat0)]


def n_of(op):
    return {fp.S_ACTOR_CONTROL: 'ActorControl', fp.S_ACTOR_CONTROL_SELF: 'ActorControlSelf', fp.S_MOUNT: 'Mount'}[op]


def pillion_result_steps(result, owner, actor_ids, seats, tfl, seq=0):
    """OF_PILLION=1 replacement of travel_flow.result_steps. `seats` (dict companion id -> seat0) is updated in place.
    seat: rules seat s (1..Seats-1) -> seat0 = s-1 when seat0 < extra_seats(mount) (and < 7): board_steps (AC 89, ACS 400, AC 2 {10, seat0+1}, 814 owner's
    row); a rules seat beyond the exe-read ExtraSeats keeps the existing behaviour (own Mount 814). companionMounts: unchanged (own Mount 814).
    released: a seated companion gets alight_steps (reverse, REF-unverified), anyone else the E14 AC 930. Other ops: travel_flow.result_steps unchanged."""
    op = result.get('op')
    steps = []
    if op == 'seat' and result.get('accepted'):
        row = int(result.get('mounted') or 0)
        limit = extra_seats(row)
        for cid, s in (result.get('passengers') or {}).items():
            if cid not in actor_ids or cid in seats:
                continue
            seat0 = int(s) - 1
            if 0 <= seat0 < limit:
                seats[cid] = seat0
                steps += [tfl.Step(n, o, p, src) for n, o, p, src in pillion_board(owner, actor_ids[cid], seat0, row)]
            else:
                steps += tfl.mount_steps(row, actor_ids[cid])
        for cid, r in (result.get('companionMounts') or {}).items():
            if cid in actor_ids:
                steps += tfl.mount_steps(r, actor_ids[cid])
        return steps
    base = dict(result)
    rel = list(result.get('released') or [])
    seated = [c for c in rel if c in seats]
    base['released'] = [c for c in rel if c not in seats]
    steps = tfl.result_steps(base, owner, actor_ids, seq)
    if op in ('dismount', 'force-dismount', 'teleport-commit', 'zone-line', 'return', 'aethernet', 'alight'):
        for cid in seated:
            seat0 = seats.pop(cid)
            if cid in actor_ids:
                steps += [tfl.Step(n, o, p, src) for n, o, p, src in pillion_alight(owner, actor_ids[cid], seat0)]
    return steps
