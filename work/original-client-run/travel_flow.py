"""Travel flow for the TC 7.3 client: zone change, teleport, return, attune, mount/dismount, passengers, flight, diving, discovery, weather.

Pure functions only (no sockets, no files except the optional data loader). Packet builders are the ones of travel_packets.py (not duplicated).
Every flow returns `Step` tuples (name, opcode, payload, src): `src` None = the player is the source actor, otherwise the actor id of the rider /
passenger; they are ready for `zone_c.ZoneConn.ipc(name, payload, opcode=opcode, src=src)`. Rules-host messages are plain dicts for the Link.
ENGINEERING CHECK ONLY: nothing here was accepted by a running client.

Tiers: MEASURED = TC exe (docs/original-client-travel-packets.md); REFERENCE = Kawari/Sapphire (never official); INFERRED; implementation_choice.
Messages (work/lane-travel/PATCH.md section 4): front -> rules {"type":"travel-op","ctx":n,"op":...}; rules -> front {"type":"travel-result",...}.

WHAT zone_c.py's LOGIN BURST (ZoneConn.burst_a / burst_b) MUST BECOME REUSABLE (see PATCH.md 3.3): a zone change after login needs only
PrepareZoning + InitZone (+ the client's own 866/499 acks, CT 201) + PlayerSpawn (burst_b) + the actor spawn batches, NOT the inventory / PlayerStats /
PlayerSetup / UpdateClassInfo part. Today bridge_front.zone_change does exactly that with three hard-wired values: weather (self.a.weather, static),
PopRange 0 (zone_c.p_init_zone has no PopRange parameter), warp type 1 / fade 1 / hide 1 / flags 8 (zone_c.p_prepare_zoning). This module makes those
three inputs parameters and adds the pieces the burst never needed (ACS 200 after CT 201, per-territory map for 614, attune/mount packets).
"""
import json
import os
import struct
import sys
from collections import namedtuple

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import travel_packets as tp  # noqa: E402

Step = namedtuple('Step', 'name opcode payload src', defaults=(None,))

# ---------------------------------------------------------------- constants
# zone_c.p_prepare_zoning (the login value the live client accepted): u32 0, u16 territory, u16 0, u16 0, warp 1, hide 1, fade 1, flags 8.
# tp.p_prepare_zoning defaults differ at @0xb (hide 0) and @0xd (flags 0). The login bytes win until a zone change is seen live (unknown U-Z1).
PREPARE_LOGIN_VALUES = dict(warp_type=tp.WARP_NORMAL, hide_character=1, fade_delay=1, flags=8)
VFX_TELEPORT_ARRIVAL = 110          # REFERENCE Kawari ZoneIn p4 after a teleport (unknown U-T8: watch the arrival effect)
DEFAULT_WEATHER = 2                 # zone_c --weather default. E19: field/town zone-ins take weather_front.zone_weather (WeatherRate draw); this fixed
                                    # value remains only for duty instances (duty_flow) and OF_WEATHER=0

CAST_TELEPORT_S = 5.0               # Action 5 cast (MEASURED sheet); Return (Action 6) is also 5.0
CAST_MOUNT_S = 1.0                  # Action 4 (Cast100ms 10)
CT_BEGIN_SWIMMING, CT_END_SWIMMING, CT_MOUNT_PROHIBITED, CT_START_FLYING = 608, 609, 612, 616    # send sites MEASURED (travel-re/m_ctscan.txt); names REFERENCE
CT_RIDE_PILLION_REQUEST = 106       # REFERENCE only (no immediate-scan site found): not needed, AI passengers are server-driven
AC_RIDE_PILLION, AC_PILLION_DRIVER = 89, 400   # dispatcher cases EXIST in TC (e3_acs_live.json 0xa764d7/0xa7458a); args REFERENCE
# E19 world task 3: category 928 (case 0xa7f2b9) is the MOUNT SPEED setter, MEASURED-STATIC (work/e19/re-world/findings.json mountSpeed):
# PlayerState+0x768 = (float)p1 (integer m/s), no actor check, reset to 0 by PlayerSetup (0x9e1f14); read by the move controller when mounted.
# Kawari's name 'PillionPassengerRelatedUnk' (REF) was the old AC_PILLION_PASSENGER here: it was never sent, and must NOT be sent for pillion
# (any 928 overwrites the player's mount speed). test_travel_flow.py checks that no pillion / board step carries 928.
AC_MOUNT_SPEED = 928
AC_SET_MODE_RIDING_PILLION = 10     # Kawari CharacterMode::RidingPillion (param = seat); the SetMode category number is not identified here
CONDITION_MOUNTED, CONDITION_SWIMMING, CONDITION_DIVING, CONDITION_FLYING = 4, 50, 51, 47   # REFERENCE Kawari Condition numbers; the Conditions packet opcode is UNKNOWN


# ---------------------------------------------------------------- data
def load_territory_maps(path=None):
    """TerritoryType.Map by territory (data/original-client/travel/territories.json, client-sheet). Replaces zone_c.TERRITORY_MAP (14 entries)."""
    path = path or os.path.join(HERE, '..', '..', 'data', 'original-client', 'travel', 'territories.json')
    with open(path, encoding='utf-8') as f:
        d = json.load(f)
    return {t['territory']: t['map'] for t in d['territories'] if t.get('map')}


# ---------------------------------------------------------------- PlayerSetup (login) patch
def playersetup_patch(buf, state, discover_all=True):
    """Apply a `travel-state` message to a PlayerSetup payload (bytearray, 2848 B): attune bits (index = Aetheryte row), mount bits (index = Mount.Order,
    not the row id), home point, favourites, optionally the whole map discovered (stops the 10 s 479 resend). Offsets MEASURED (copy routine 0x9ddf90)."""
    for a in state.get('attuned', []):
        if 0 <= a < 240:
            tp.ps_set_attuned(buf, a)
    for o in state.get('mountOrders', []):
        if 0 <= o <= tp.MOUNT_ORDER_MAX:
            tp.ps_set_mount(buf, o)
    if state.get('home'):
        tp.ps_set_home(buf, state['home'])
    if state.get('favourites'):
        tp.ps_set_favourites(buf, state['favourites'])
    if discover_all:
        tp.ps_discover_all(buf)
    return buf


# ---------------------------------------------------------------- zone change
def patch_init_zone(base, pop_range=0, flags=0, weather=None):
    """Patch PopRange @0xc, flags @0x12 and weather @0x10 into ANY 112-byte InitZone payload (zone_c.p_init_zone has no PopRange parameter)."""
    if len(base) != 112:
        raise ValueError('InitZone is 112 bytes')
    b = bytearray(base)
    struct.pack_into('<I', b, 0x0c, pop_range)
    struct.pack_into('<H', b, 0x12, flags)
    if weather is not None:
        b[0x10] = weather
    return bytes(b)


def zone_change_steps(territory, pos, weather=DEFAULT_WEATHER, pop_range=0, init_base=None, prepare_values=None, log_message=0):
    """What the client must receive to leave a territory and load another (after the old actors were deleted): PrepareZoning 474, InitZone 916.
    InitZone flags are 0 (0x0002 is the login flag, only on the first InitZone of a session: zone_c INITZONE_FLAG_LOGIN). `init_base` = zone_c.p_init_zone(...)
    bytes in the live front (keeps its proven bytes), else tp.p_init_zone. The client then sends 866 + 499 (acks) and later CT 201; the caller keeps
    ZoneConn.stage = 'zone_sent' so burst_b sends PlayerSpawn on 866 (as bridge_front.zone_change does)."""
    pv = dict(PREPARE_LOGIN_VALUES); pv.update(prepare_values or {})
    init = patch_init_zone(init_base, pop_range, 0, weather) if init_base is not None else tp.p_init_zone(territory, weather, pos, pop_range, 0)
    return [Step('PrepareZoning', tp.S_PREPARE_ZONING, tp.p_prepare_zoning(territory, log_message=log_message, **pv)),
            Step('InitZone', tp.S_INIT_ZONE, init)]


def after_finish_steps(kind, territory, maps=None, weather=None, discover=True):
    """After the client's CT 201 (zone loaded): ACS 200 ZoneIn (fade in; arrival VFX 110 only for teleport/return, REFERENCE), optional WeatherChange 233,
    and LocationDiscovered 614 for the new map so the client does not resend 479 (needs the Map row)."""
    vfx = VFX_TELEPORT_ARRIVAL if kind in ('teleport', 'return') else 0
    steps = [Step('ActorControlSelf', tp.S_ACTOR_CONTROL_SELF, tp.acs_zone_in(1, 0, 0, vfx))]
    if weather is not None:
        steps.append(Step('WeatherChange', tp.S_WEATHER_CHANGE, tp.p_weather_change(weather)))
    if discover and maps and maps.get(territory):
        steps.append(Step('LocationDiscovered', tp.S_LOCATION_DISCOVERED, tp.p_location_discovered(maps[territory])))
    return steps


def zone_change_message(result):
    """A `travel-result` that moved the character -> the `zone` message shape bridge_front.zone_change already consumes."""
    return {'type': 'zone', 'territory': result['territory'], 'x': result['x'], 'y': result['y'], 'z': result['z'], 'rot': result['rot']}


# ---------------------------------------------------------------- client -> rules
def client_message(op, payload, ctx=0, last_dismount_seq=None):
    """Decode one client packet into a rules message (dict) or None. Handles 119 (CT 101/202/204/608/609/616/612), 473 (mount / teleport / return) and 527.
    473 with type 1 id 5/6 and type 13 must be intercepted BEFORE the combat action path (bridge_front.on_client_ipc -> _honour): hook point named in PATCH.md."""
    if op == tp.C_CLIENT_TRIGGER:
        d = tp.decode_client_trigger(payload)
        c = d['cmd']
        if c == tp.CT_TELEPORT_QUERY:
            q = tp.decode_teleport_query(payload)
            return {'type': 'travel-op', 'ctx': ctx, 'op': 'teleport-query', 'aetheryte': q['aetheryte'], 'ticket': bool(q['use_ticket']), 'sub': q['sub_index']}
        if c == tp.CT_TELEPORT_CANCEL:
            return {'type': 'travel-op', 'ctx': ctx, 'op': 'teleport-cancel'}
        if c == tp.CT_DISMOUNT:
            return {'type': 'travel-op', 'ctx': ctx, 'op': 'dismount', 'seq': tp.decode_dismount(payload)['seq'], 'onGround': True}
        if c == CT_BEGIN_SWIMMING:
            return {'type': 'travel-op', 'ctx': ctx, 'op': 'water', 'mode': 'swim'}
        if c == CT_END_SWIMMING:
            return {'type': 'travel-op', 'ctx': ctx, 'op': 'water', 'mode': 'shore'}
        if c == CT_START_FLYING:
            return {'type': 'travel-op', 'ctx': ctx, 'op': 'fly'}
        return None
    if op == tp.C_ACTION_REQUEST:
        d = tp.decode_action_request(payload)
        kind = tp.classify_action_request(d)
        if kind == 'mount':
            return {'type': 'travel-op', 'ctx': ctx, 'op': 'mount', 'mount': d['id'], 'seq': d['seq']}
        if kind == 'teleport':
            return {'type': 'travel-op', 'ctx': ctx, 'op': 'teleport-commit', 'startedCast': True, 'seq': d['seq'], 'castSeconds': CAST_TELEPORT_S}
        if kind == 'return':
            return {'type': 'travel-op', 'ctx': ctx, 'op': 'return', 'commit': False, 'seq': d['seq'], 'castSeconds': CAST_TELEPORT_S}
        return None
    if op == tp.C_ZONE_JUMP:
        z = tp.decode_zone_jump(payload)
        return {'type': 'travel-op', 'ctx': ctx, 'op': 'zone-line', 'exitId': z['exit_id'], 'pos': list(z['pos'])}
    return None


# ---------------------------------------------------------------- rules -> client
def teleport_reply_steps(result, aetheryte=0):
    """Answer to CT 202: ACS 203 {code, aetheryte, party-offer 0}. Code 0 makes the client call UseAction(1,5) itself (MEASURED 0xa1cc68), i.e. 473 type 1 id 5
    and a 5 s cast bar; refusal codes 2/4/5/6 make the client print its own LogMessage (1669/1661/1663/1665). The aetheryte is echoed from the request."""
    return [Step('ActorControlSelf', tp.S_ACTOR_CONTROL_SELF, tp.acs_teleport_reply(result.get('code', 4) if not result.get('accepted') else 0, aetheryte))]


def teleport_flow(query_result, commit_result, aetheryte=0, weather=DEFAULT_WEATHER, init_base=None, effect_steps=None, maps=None):
    """Full teleport as ordered phases. phase 1 (after CT 202): ACS 203. phase 2 (473 type 1 id 5 arrived, 5 s later, rules `teleport-commit` accepted):
    optional Effect for Action 5 (`effect_steps`, built by e3_exp when the owner measures U-T11), then PrepareZoning + InitZone. phase 3 (CT 201): ACS 200 etc.
    Returns {'reply': [...], 'depart': [...], 'arrive': callable(maps) -> [...]}. A refused commit leaves only the reply (CT 204 is sent by the client)."""
    out = {'reply': teleport_reply_steps(query_result, aetheryte), 'depart': [], 'arrive': lambda: []}
    if query_result.get('accepted') and commit_result and commit_result.get('accepted'):
        out['depart'] = list(effect_steps or []) + zone_change_steps(commit_result['territory'], (commit_result['x'], commit_result['y'], commit_result['z']),
                                                                      weather, 0, init_base)
        out['arrive'] = lambda: after_finish_steps('teleport', commit_result['territory'], maps)   # InitZone already carries the weather
    return out


def attune_steps(aetheryte, unlocked=True):
    """ACS 509 {aetheryte (<240), unlocked}: sets the attune bit at runtime (MEASURED handler 0xa4c520). The accompanying screen text / LogMessage is UNKNOWN."""
    return [Step('ActorControlSelf', tp.S_ACTOR_CONTROL_SELF, tp.acs_aetheryte_unlock(aetheryte, 1 if unlocked else 0))]


def home_point_steps(aetheryte):
    return [Step('ActorControlSelf', tp.S_ACTOR_CONTROL_SELF, tp.acs_set_home(aetheryte))]


def mount_unlock_steps(order, mount_row, unlocked=True):
    """ACS 903 {Mount.Order, 1|0, Mount row} (case 0xa7d6f9 -> 0x9e30d0, MEASURED-STATIC; 921 and 522 share dispatcher 0xa73d80, so ACS 522 is used as
    for every other self category). E19: sent by bridge_front.r_travel_result after an accepted rules unlock-mount."""
    return [Step('ActorControlSelf', tp.S_ACTOR_CONTROL_SELF, tp.acs_mount_unlock(order, mount_row, 1 if unlocked else 0))]


def mount_speed_steps(speed):
    """ACS 928 {speed m/s} (0 = the sheet MoveControl speed). Only with OF_MOUNT_SPEED (value REF-only, see bridge_front._world_gates)."""
    return [Step('ActorControlSelf', tp.S_ACTOR_CONTROL_SELF, tp.p_acs(AC_MOUNT_SPEED, max(0, int(speed))))]


def mount_steps(mount_row, rider_actor, effect_steps=None):
    """After the 1 s cast (473 type 13 arrived at cast start, INFERRED): optional Effect (kind 0x27, REFERENCE, unknown U-M1), then Mount 814 from the rider.
    Whether 814 alone puts the rider on the mount, and whether a Conditions packet is also needed, is owner check 1 (unknown U-M1)."""
    return list(effect_steps or []) + [Step('Mount', tp.S_MOUNT, tp.p_mount(mount_row), rider_actor)]


def dismount_steps(seq, rider_actor, result=None):
    """Answer to CT 101: AC 930 (animation) from the rider, then ACS 915 {seq, 0}. Without 915 the client keeps its pending sequence (MEASURED).
    A refusal while flying (rules code 2) sends only ACS 915 mode 2 (client LogMessage 850, then release). 915 is sent in every case."""
    refused = result is not None and not result.get('accepted')
    # E19 (owner session play-1796683808 F:31945/34820): after a rules-side force dismount the client was still mounted and every CT 101
    # came back 'not-mounted' with 915 only, so it never got off. 'not-mounted' = already dismounted in the rules: send the full sequence.
    if refused and result.get('reason') == 'not-mounted':
        refused = False
    mode = 2 if refused and result.get('code') == 2 else 0
    steps = [] if refused else [Step('ActorControl', tp.S_ACTOR_CONTROL, tp.ac_dismount_anim(), rider_actor)]
    steps.append(Step('ActorControlSelf', tp.S_ACTOR_CONTROL_SELF, tp.acs_dismount_reply(seq, mode)))
    return steps


# ---------------------------------------------------------------- passengers (AI party members on the owner's mount) - REFERENCE, UNMEASURED
def board_steps(owner_actor, passenger_actor, seat):
    """Put a recruited NPC party member on seat `seat` (1..seats-1) of the owner's mount. REFERENCE (Kawari) ONLY: AC 89 RidePillion {target actor = owner,
    seat} sourced from the PASSENGER; AC 400 {seat, from actor} sourced from the OWNER. (Kawari also sends 928 on the passenger: NOT done, 928 is the mount speed setter, E19.)
    The TC dispatcher HAS cases 89 / 400 (e3_acs_live.json), but their handlers are not disassembled: the argument layouts below are NOT measured. Whether an NPC actor (not a
    player) accepts RidePillion is unknown (U-P1)."""
    return [Step('ActorControl', tp.S_ACTOR_CONTROL, tp.p_actor_control(AC_RIDE_PILLION, owner_actor, seat), passenger_actor),
            Step('ActorControl', tp.S_ACTOR_CONTROL, tp.p_actor_control(AC_PILLION_DRIVER, seat, passenger_actor), owner_actor)]


def alight_steps(passenger_actor):
    """Take a passenger off: the dismount animation on the passenger (AC 930, same category the rider uses). Unmeasured whether this releases a pillion seat (U-P2);
    the fallback is DeleteActor + NpcSpawn at the owner's position (the existing spawn path)."""
    return [Step('ActorControl', tp.S_ACTOR_CONTROL, tp.ac_dismount_anim(), passenger_actor)]


def result_steps(result, owner_actor, actor_ids=None, seq=0):
    """Packets for one `travel-result` (mount / dismount / seat / alight): the front's single entry point after the rules answered. actor_ids maps companion id -> actor id."""
    actor_ids = actor_ids or {}
    op = result.get('op')
    steps = []
    if op == 'mount' and result.get('accepted'):
        steps += mount_steps(result['mounted'], owner_actor)
    elif op == 'dismount':
        steps += dismount_steps(seq, owner_actor, result)
    if op in ('dismount', 'force-dismount', 'teleport-commit', 'zone-line', 'return', 'aethernet', 'alight'):
        for cid in result.get('released', []):
            if cid in actor_ids:
                steps += alight_steps(actor_ids[cid])
    if op == 'seat' and result.get('accepted'):
        for cid, seat in result.get('passengers', {}).items():
            if cid in actor_ids:
                steps += board_steps(owner_actor, actor_ids[cid], seat)
        # companions without a seat ride their own mount (implementation_choice): Mount 814 sourced from the companion
        for cid, row in result.get('companionMounts', {}).items():
            if cid in actor_ids:
                steps += mount_steps(row, actor_ids[cid])
    return steps


# ---------------------------------------------------------------- flight and diving (what the static analysis supports)
FLIGHT_NOTES = {
    'take-off': 'client CT 616 (REFERENCE name StartFlying; send site MEASURED 0x17222d7). The server answers nothing known; Condition 47 (InFlight, REFERENCE) via the Conditions packet (opcode UNKNOWN).',
    'permission': 'InitZone flag 0x0010 (name REFERENCE, bit read by 0x81fdf0 MEASURED) allows flying in the zone; whether the client also needs the aether-current bitmask in PlayerSetup (REFERENCE: ARR needs only the quest) is UNKNOWN (U-F1).',
    'position': 'while flying the client reports 3D position with the normal UpdatePosition 911 (y = altitude); a separate flight packet is not known (U-F2).',
    'landing': 'client ends flight itself; the server must see the y drop to the ground and clear the rules state (travel-op land). ACS 915 mode 2 refuses a dismount in the air (MEASURED).',
}


def water_steps(mode):
    """No server packet is known for swimming/diving: the client sends CT 608/609 and moves itself; Conditions 50/51 (REFERENCE) are the only server-side
    echo and their packet opcode is unknown. Returns [] on purpose (never guess a layout); the rules state is updated from client_message()."""
    return []


# ---------------------------------------------------------------- discovery
def discovery_steps(map_row, all_regions=True):
    """614 LocationDiscovered {0xa2, Map}: stops the 10 s 479 resend (MEASURED handler)."""
    return [Step('LocationDiscovered', tp.S_LOCATION_DISCOVERED, tp.p_location_discovered(map_row, tp.DISCOVER_ALL_REGIONS if all_regions else 0))]


def weather_steps(weather, seconds=20.0):
    return [Step('WeatherChange', tp.S_WEATHER_CHANGE, tp.p_weather_change(weather, seconds))]
