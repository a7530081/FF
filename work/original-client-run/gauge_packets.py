# ActorGauge (job gauge) packet for the TC 7.3 original client: Thaumaturge / Black Mage elemental gauge (元素量譜).
#
# Pure functions, Python 3.12 stdlib only. The caller registers GAUGE_OPS (like e3_exp.E3_OPS / bridge_front.E4_OPS) so
# ZoneConn.ipc('ActorGauge', payload) can size-check it; this module does not touch the zone server.
#
# Provenance labels as in level_packets.py: MEASURED = read from the exe copy work/original-client-study/ffxiv_dx11.exe
# (RVAs below) or the local TC sheets; REFERENCE = pinned public source (read only, no code copied); INFERRED = ours.
#
# Exe facts (MEASURED):
# - Opcode 987 (0x3DB). Zone dispatcher B case 0x17c482d: recorder 0x808a40 logs it with size 0x10, then, unless the
#   byte 0x290e5a3 has bit 2 set (INFERRED: replay playback), calls JobGaugeManager::Set 0x8b4bd0(mgr 0x290de00, payload).
#   The segment source actor id is not used by the handler.
# - 0x8b4bd0: if mgr.CurrentGauge (+0) != 0 and mgr.ClassJobId (+0x58) == payload[0]: gauge->vf[3] (0x8adbe0 for THM/BLM),
#   which copies payload u32 @2 -> gauge+8 and u16 @6 -> gauge+0xc. Otherwise 0x8b4e00: destroy the old gauge, ClassJobId =
#   payload[0], build the gauge for that ClassJob (switch 0x8b4ff0 on ClassJob-1; THM 7 and BLM 25 share the same class,
#   vtable 0x2056570), then vf[1] 0x8adad0 (same copy + Action row 7419 pointer at +0x20) and vf[9] 0x8adc00(ClassJobId)
#   (registers trait ids 458, 459, 465, 174, 297, 615, 616 with PlayerState via 0x9e5b00/0x9e5d60). Among all rip-relative
#   references to the manager, 0x8b4e00 is the only code that writes +0x58; it has a single caller 0x8b4bd0, which is
#   called only from this packet case and from 0x80af70 (INFERRED: replay player). Without ActorGauge the manager stays
#   empty and no gauge addon opens. ActorControl forwards to gauge vf[4] (0x8b4c70 at 0xa81126); for THM/BLM vf[4..8]
#   are constant stubs (0x8bca00 returns false), so no ActorControl category changes this gauge.
# - Gauge field use: vf[10] 0x8adce0: query 1 = byte +0xd bit1, 2 = sbyte +0xa > 0, 3 = sbyte +0xa < 0. The filler
#   0xe7f170 (runs when mgr.ClassJobId is 7 or 25) writes, through 0x605130 (INFERRED: JobHud number array), indices:
#   [0] gauge enabled (1 unless the 0x9c7580 flag is set), [1] (+0xa != 0 || +0xb != 0), [2] +0xd bit0, [3] trait 174,
#   [4] trait 465, [5] movsx +0xa, [6] max stacks (0x8ad780), [9] +0xb, [10] u16 +8, [11] timer max (0x8ad7e0), [12] +0xc,
#   [13] polyglot max (0x8ad910), [14] +0xd bit1, [16] trait 616, [17] +0xa > 0, [18] (+0xd >> 2) & 7. These match
#   ClientStructs AddonJobHudBLM0.ElementalGaugeData one-to-one (Enabled, ElementActive, EnochianActive, PolyglotEnabled,
#   ParadoxEnabled, ElementStacks, ElementStackMax, ..., UmbralHearts, EnochianTimer, EnochianMaxTime, ...); indices 7/8
#   (ElementTimeLeft/ElementMaxTime) are never written: this build has no Astral Fire / Umbral Ice duration.
# - Timer: vf[2] 0x8adb40 (INFERRED: called every frame; it does nothing when its flag argument is 1) subtracts
#   Framework.FrameDeltaTimeMSInt (+0x16d8) * trunc(GameSpeedMultiplier (+0x17b8) * 100) / 100 from u16 +8, clamped at 0.
#   It writes nothing else, so stacks, hearts and polyglot only change when a new ActorGauge arrives.
#   Timer max 0x8ad7e0 = ActionParam (sheet 613) row 27 u16 @0 (PvE) / @2 (PvP) * 100 = 300 * 100 = 30000 ms (local sheet):
#   the Enochian/Polyglot timer.
# - Max element stacks 0x8ad780: 3 if trait 459 unlocked, else 2 if trait 458, else 1 (MEASURED). Local Trait sheet: 458
#   (極性精通II) ClassJob 7 level 20, 459 (極性精通III) ClassJob 7 level 35; that the client unlocks them from the level alone
#   is INFERRED (0x9e7f60 not read). Polyglot max 0x8ad910: 3 with trait 615 (BLM 98), 2 with trait 297 (BLM 80), else 1.
# - Gauge addon: opened by 0xef9bf0 from the HUD update 0xe2e934 when the controller (agent +0x58, created at 0xe2ca46 with
#   enabled byte +0x18 = 1; 0xe308b0 toggles it) is enabled, the agent is active (vf 0x45d8b0), no gauge addon is open,
#   gate 0xef37c0(ClassJob) passes and mgr.ClassJobId == the local character's ClassJob (0xef4520 -> 0x859f50:
#   CharacterData +0x2a, or 0 while TransformationId +0x24 is set; PlayerState ClassJob if there is no local character).
#   No level, quest or unlock flag is read by the predicates resolved. Which addon opens (JobHudBLM0 for THM) is INFERRED
#   from the registry order at 0x103438..0x1036b5.
#
# REFERENCE (field names and cross-check only):
# - karashiiro/FFXIVOpcodes ca02b5095300b841e7e3c4c38d302d29f0a2500d FFXIVOpcodes/Ipcs_tw.cs: ActorGauge = 0x03DB (7.3)
# - ravahn/machina d8ab5a3318cb8dac2a839ee097fa8d6a305bfd36 Machina.FFXIV/Headers/Opcodes/TraditionalChinese.txt
#   (ActorGauge|3db), Headers/TraditionalChinese/Server_ActorGauge.cs (16 bytes, first byte classjob) - GPL-3.0
# - aers/FFXIVClientStructs 296b9cb04ada288d4b4fc0f0376bc04695d22e3c FFXIV/Client/Game/Gauge/JobGauges.cs BlackMageGauge
#   (+8 EnochianTimer, +0xa ElementStance, +0xb UmbralHearts, +0xc PolyglotStacks, +0xd Enochian/Paradox/AstralSoul bits),
#   FFXIV/Client/Game/JobGaugeManager.cs (CurrentGauge +0, gauge +8, ClassJobId +0x58), FFXIV/Client/UI/AddonJobHudBLM.cs,
#   FFXIV/Client/System/Framework/Framework.cs (+0x16d8 FrameDeltaTimeMSInt, +0x17b8 GameSpeedMultiplier) - MIT
# - redstrate/Kawari 4d92fd3618e63861b8e924f147ec9cd6be4c721f core/src/ipc/zone/server/mod.rs (ActorGauge: classjob_id u8
#   + 15 data bytes), servers/world/src/zone_connection/stats.rs (sends it with zero data after class info) - AGPL-3.0,
#   behaviour only.
# Other jobs: gauge_wire.py (table-driven encoder for every gauge class, wire facts in data/original-client/gauge-wire.json);
# gauge_from_rules() / gauge_init_packets() below dispatch to it. actor_gauge_blm stays the THM/BLM reference encoder.
import struct

PKT_ACTOR_GAUGE = 'ActorGauge'
GAUGE_OPS = {
    # name: (opcode, payload size, opcode source, size/layout source) - same tuple shape as zone_c.OPS
    'ActorGauge': (987, 16, 'TW 0x3DB (FFXIVOpcodes Ipcs_tw.cs, machina TraditionalChinese.txt); MEASURED dispatch B case 0x17c482d',
                   'MEASURED recorder 0x808a40 size 0x10; handler 0x8b4bd0 / THM-BLM gauge 0x8adad0 reads bytes 0..7'),
}
PAYLOAD_SIZE = 16

THM, BLM = 7, 25
BLM_GAUGE_CLASSJOBS = (THM, BLM)            # MEASURED: switch 0x8b4ff0 gives both the same gauge class (vtable 0x2056570)

ENOCHIAN_TIMER_MAX_MS = 30000               # MEASURED 0x8ad7e0 + local ActionParam row 27 (300, PvP 150) * 100
ASPECT_MASTERY_LEVELS = ((35, 3), (20, 2))  # MEASURED 0x8ad780 + local Trait 459 / 458 (ClassJob 7, level 35 / 20)

# payload layout for the THM/BLM gauge (MEASURED 0x8adad0/0x8adbe0: payload @2..@7 -> gauge +8..+0xd)
OFF_CLASSJOB = 0       # u8   -> JobGaugeManager +0x58 (compared with the local character's ClassJob)
OFF_TIMER = 2          # u16  -> gauge +0x08, milliseconds, counts down on the client
OFF_STANCE = 4         # i8   -> gauge +0x0a, +1..+3 Astral Fire, -1..-3 Umbral Ice, 0 none
OFF_HEARTS = 5         # u8   -> gauge +0x0b, Umbral Hearts
OFF_POLYGLOT = 6       # u8   -> gauge +0x0c, Polyglot stacks
OFF_FLAGS = 7          # u8   -> gauge +0x0d, bit0 Enochian active, bit1 Paradox, bits 2..4 Astral Soul stacks
FLAG_ENOCHIAN, FLAG_PARADOX = 0x01, 0x02


def actor_gauge(class_job, data=b''):
    """Generic ActorGauge payload: u8 ClassJob, then up to 15 class-specific bytes (zero-filled)."""
    if not 0 < class_job < 256:
        raise ValueError(f'class_job {class_job}')
    if len(data) > PAYLOAD_SIZE - 1:
        raise ValueError('gauge data longer than 15 bytes')
    return bytes([class_job]) + bytes(data) + b'\0' * (PAYLOAD_SIZE - 1 - len(data))


def max_element_stacks(level):
    """Astral Fire / Umbral Ice stack cap the client shows for a THM/BLM of this level (number-array index 6)."""
    for lv, n in ASPECT_MASTERY_LEVELS:
        if level >= lv:
            return n
    return 1


def actor_gauge_blm(class_job, fire_ice_stacks, timer_ms=0, hearts=0, polyglot=0, enochian=False, paradox=False,
                    astral_soul=0):
    """ActorGauge (opcode 987) payload, 16 bytes, for the THM/BLM elemental gauge.
    class_job       7 for a Thaumaturge, 25 for a Black Mage: must equal the local character's current ClassJob, or the
                    HUD controller never opens the gauge (MEASURED 0xef9bf0 compares exactly; no THM->BLM mapping).
    fire_ice_stacks +n Astral Fire, -n Umbral Ice, 0 none (|n| <= 3; the rules host must respect max_element_stacks).
    timer_ms        Enochian/Polyglot timer (0..65535 ms, the client shows it against 30000 ms). Not an element timer:
                    the 7.3 gauge has none. 0 for THM levels without Enochian.
    hearts, polyglot, enochian, paradox, astral_soul: BLM-level features; leave at defaults for a low-level THM."""
    if class_job not in BLM_GAUGE_CLASSJOBS:
        raise ValueError(f'class_job {class_job} does not use the elemental gauge')
    if not -3 <= fire_ice_stacks <= 3:
        raise ValueError(f'fire_ice_stacks {fire_ice_stacks}')
    if not 0 <= timer_ms <= 0xFFFF:
        raise ValueError(f'timer_ms {timer_ms}')
    if not 0 <= hearts <= 3 or not 0 <= polyglot <= 3 or not 0 <= astral_soul <= 7:
        raise ValueError('hearts/polyglot/astral_soul out of range')
    flags = (FLAG_ENOCHIAN if enochian else 0) | (FLAG_PARADOX if paradox else 0) | (astral_soul << 2)
    return struct.pack('<BxHbBBB8x', class_job, timer_ms, fire_ice_stacks, hearts, polyglot, flags)


def decode_actor_gauge_blm(payload):
    """Inverse of actor_gauge_blm, mirroring what the client stores and what 0xe7f170 derives from it."""
    if len(payload) != PAYLOAD_SIZE:
        raise ValueError('ActorGauge payload must be 16 bytes')
    cj, timer, stance, hearts, poly, flags = struct.unpack_from('<BxHbBBB', payload)
    return {'class_job': cj, 'timer_ms': timer, 'fire_ice_stacks': stance, 'hearts': hearts, 'polyglot': poly,
            'enochian': bool(flags & FLAG_ENOCHIAN), 'paradox': bool(flags & FLAG_PARADOX), 'astral_soul': (flags >> 2) & 7,
            'astral_fire': stance > 0, 'umbral_ice': stance < 0, 'element_active': stance != 0 or hearts > 0}


def client_timer_after(timer_ms, elapsed_ms, game_speed=1.0):
    """What the client's u16 timer shows after elapsed_ms without a new packet (mirror of 0x8adb40, per-frame steps
    summed; clamps at 0, never wraps, never touches stacks)."""
    step = int(elapsed_ms) * int(game_speed * 100) // 100
    return max(0, int(timer_ms) - step)


def thm_gauge_for_level(level, fire_ice_stacks, class_job=THM):
    """Low-level THM convenience: stacks clamped to the client's cap for this level, no timer, no BLM features."""
    cap = max_element_stacks(level)
    return actor_gauge_blm(class_job, max(-cap, min(cap, int(fire_ice_stacks))))


def gauge_init_packets(class_job, level=1):
    """Packets to send after the local PlayerSpawn (and after every later spawn / class change): an empty gauge for the
    current ClassJob. This is what creates the client gauge and lets the HUD open JobHudBLM0 (MEASURED path above;
    'the widget appears' is INFERRED until checked in the client). Every ClassJob with a gauge class (gauge_wire.CLASS_OF)
    gets the zeroed payload; a ClassJob without one (BLU 36, DoH/DoL) gets no packet."""
    import gauge_wire as gw
    if class_job in BLM_GAUGE_CLASSJOBS:
        return [(PKT_ACTOR_GAUGE, thm_gauge_for_level(level, 0, class_job))]
    if not gw.has_gauge(class_job):
        return []
    return [(PKT_ACTOR_GAUGE, gw.zeroed_init(class_job))]


def gauge_from_rules(class_job, msg):
    """ActorGauge payload for any gauge ClassJob from the rules 'gauge' message (table-driven, gauge_wire.encode); None for a
    ClassJob without a gauge class. Never raises on rules values (clamped)."""
    import gauge_wire as gw
    if not gw.has_gauge(class_job):
        return None
    return gw.encode(class_job, msg)
