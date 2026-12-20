# Original-client route, stage E4: the Python protocol front as a thin translator for the existing .NET rules.
# docs/original-client-play.md. Python 3.12 stdlib only. 127.0.0.1 only.
#
#   zone_c.py --bridge 54996 ...   connects to src/Reimagined.OriginalFront (the .NET host running FieldWorlds/CombatWorld/RunService)
#
# The .NET host is authoritative for monsters (field spawn tables, BNpcName verbatim), companions (recruited on demand), the
# player's automatic rotation, damage, HP and death. This module only maps rules events to TC packets and client packets to
# rules messages. Packet layouts: e3_exp.py (E3, MEASURED/REFERENCE labels there) plus the E4 additions below.
#
# Provenance of the E4 additions (static analysis of the exe copy, 2026-12-06):
#   ActorMove 222 (16 B, MEASURED handler 0xa73120 -> 0xa8ac00 -> 0x16feab0): u16 rot, u16 flags (0x80), u8 speed/10, u8 0,
#     u16 x,y,z (v/32.767 - 1000), u32 0. Segment source = the moving actor.
#   ActorSetPos 937 (24 B, MEASURED 0xa73100 -> 0x8209a0): u16 rot, u8 warp type, u8 flags, u32, f32 xyz, u32.
#   ZoneJump client 527 (24 B, MEASURED sender 0x81f2ed): u32 exit instance id, f32 xyz, i32 -1, u32.
#   SendChatMessage client 674 (1056 B, MEASURED sender 0x1bc6970): u32, u32 actor, f32 xyz, f32 rot, u16 channel @0x18, text @0x1a.
#   CommonSpawn equipment (MEASURED consumer 0x889880): u64 main @0x10, off @0x18, u32[10] gear @0x1fc (id | variant<<16 | dye<<24),
#     customize 26 B @0x252; ModelChara Type 1 (row 0) = human (customize + gear).
#   Party rows (MEASURED 0xe3cfc0, INFERRED conclusion): helper slot 0 gets HUD index 0 (the player's) and is hidden, so slot 0
#     carries the player itself and the allies use slots 1..n.
#   Native cast (E4_CAST_QUEUE patch in launch_mem.py): ActorControlSelf 0x750 (p1 type 1, p2 action, p3 target) fills the
#     client's own action queue; the client then runs UseAction itself and sends ActionRequest 473.
import json, math, os, socket, struct, threading, time
from types import SimpleNamespace

import local_services
local_services.apply(os.environ)

import e3_exp as e3
import level_packets as lp
import gauge_packets as gp
import gauge_wire as gw    # E19: table-driven ActorGauge 987 for every gauge ClassJob
import e5_party_mp as pm
import hit_timing as ht      # E26-hittiming: OF_HIT_TMB / OF_HIT_RESULT / OF_MOB_CASTBAR (all default off = never called)
try:   # events lane (work/lane-events/PATCH.md): NPC spawns and quest/shop/aetheryte event flows; the front runs unchanged without event_flow.py
    import event_flow as evf
except ImportError:
    evf = None
import inventory_flow as flow      # items lane (work/lane-items/PATCH.md)
import e27_glamour_wire as e27g   # noqa: E402  (E27 c5-sys-glamour, inert unless OF_E27_GLAMOUR=1)
import inventory_packets as ip
try:   # travel lane (work/lane-travel/PATCH.md, merged E14): zone lines, teleport, mount; the front runs without it
    import travel_flow as tfl
    import travel_packets as tpk
except ImportError:
    tfl = tpk = None
try:
    import e27_teleport_wire as e27tp
except ImportError:
    e27tp = None
try:   # E16 duty lane merge (work/lane-duty): instanced InitZone builder; used only with OF_DUTY=1
    import duty_flow as dfl
except ImportError:   # pragma: no cover
    dfl = None
try:   # E20 duty director chain (InitDirector / DirectorVars / DirectorUpdate / treasure); used only with OF_DUTY=1
    import duty_director as ddr
except ImportError:   # pragma: no cover
    ddr = None
try:   # E26-duty (duty_wire.py / duty_finder.py): every use is behind OF_DUTY_WIRE tokens read at call time (default unset = no effect)
    import duty_wire as dwr
except ImportError:   # pragma: no cover
    dwr = None
try:   # E27 quest-battle (qb_front.py / qb_director.py): every hook below is inert unless OF_QUEST_BATTLE=instance and OF_DUTY=1
    import qb_front as qbf
except ImportError:   # pragma: no cover
    qbf = None
import e27_mounts_minions_front as e27mm   # E27 wire-mounts-minions: inert unless OF_E27_MOUNTS_MINIONS=1 (read per call)
try:   # E17 flight / dive / pillion (work/lane-flight); every use is behind OF_FLIGHT (default on since E19) / OF_DIVE / OF_PILLION read at call time
    import flight_front as ffl
except ImportError:   # pragma: no cover
    ffl = None
mkf = __import__('e27_adapt_market_flow') if os.environ.get('OF_E27_MARKET') == '1' else None   # E27 adapt-market (改編): NPC-simulated market board, default off
try:   # store lane (work/lane-store-impl): 水晶商城 (改編); every use is behind OF_STORE* (default off), read at call time
    import store_flow as stf
except ImportError:   # pragma: no cover
    stf = None
try:   # store lane DELTA 2026-12-08b: 商城 page (InclusionShop window + injected rows); OF_STORE_PAGE=1 only
    import store_page as stp
except ImportError:   # pragma: no cover
    stp = None
try:   # store lane DELTA 2026-12-08c: 商城 web front (loopback HTTP, same rules); OF_STORE_WEB=1 only
    import store_web as stw
except ImportError:   # pragma: no cover
    stw = None
try:   # E26-testplay: trial quests (OF_QUEST_TRIAL=<ids>, default off); every use below tests qtr.enabled() first
    import quest_trial as qtr
except ImportError:   # pragma: no cover
    qtr = None
try:   # E26-testplay: scene test-play TEST AID (OF_SCENE_PROBE=1, default off); every use below tests spr.on() first
    import scene_probe as spr
except ImportError:   # pragma: no cover
    spr = None
try:   # E26-cutflags: opening exit after the accept event's EventFinish (OF_OPENING_EXIT=1 with OF_OPENING=1, default off); every use tests oex.on() first
    import opening_exit as oex
except ImportError:
    oex = None
try:   # E26-ranges: quest range events 434/364 (OF_QUEST_RANGE=1, default off); every use below tests rgf.on() / rgf.fallback_on() first
    import range_flow as rgf
except ImportError:   # pragma: no cover
    rgf = None
try:   # E27 wire-gathering (HOOKS.md P1): inert unless OF_GATHER=1 and OF_GATHER_HANDLER_TYPE are set; the front runs without it
    import e27_gathering_wire as e27gather
except ImportError:   # pragma: no cover
    e27gather = None
try:   # E26-ranges: indoor room doors (OF_ROOM_WARP=1, default off); every use below tests rwp.on() / rwp.spawn_on() first
    import room_warp as rwp
except ImportError:   # pragma: no cover
    rwp = None
try:   # E27 wire-gold-saucer: Triple Triad talk -> rules host (OF_SAUCER=1, default off); every use below tests gsf.on() first
    import e27_gold_saucer_front as gsf
except ImportError:   # pragma: no cover
    gsf = None
try:   # E27 wire-repair-materia (OF_REPAIR=1, default off): every use below tests e27rm.on() first
    import e27_repair_materia_front as e27rm
except ImportError:   # pragma: no cover
    e27rm = None
try:
    import e27_treasure_hunt_front as thf
except ImportError:
    thf = None
try:
    import e27_beast_tribes_front as btf
except ImportError:
    btf = None
import e27_housing_front as ehs   # E27 wire-housing (OF_HOUSING=1, default off): ehs.on_client tests the switch itself
try:   # E26-stations: quest event objects / battle prompt / event enemies / emote trials (each its own default-off switch); every use below tests stn.on(...) / stn.any_on() first
    import station_flow as stn
except ImportError:   # pragma: no cover
    stn = None
try:   # E27-eobj: log-only probe of every candidate EObj click carrier (OF_SCENE_PROBE=1, default off); every use below tests eop.on() first
    import eobj_probe as eop
except ImportError:   # pragma: no cover
    eop = None
try:   # E28 qb-entry-ct9003: CT 9003 answer of the quest-battle prompt (OF_QB_PROMPT=1, default off); every hook below returns at once when off
    import qb_prompt as qbp
except ImportError:   # pragma: no cover
    qbp = None
try:   # E28 event-abort-cleanup: close the events the front drops (OF_EVENT_ABORT, default off); every hook below returns at once when off
    import event_abort as eab
except ImportError:   # pragma: no cover
    eab = None
import weather_front as wf
try:   # E27 wire-crafting (work/e27/lanes/wire-crafting/HOOKS.md P1): every hook tests e27c is not None, then e27c.on() = OF_CRAFT=1
    import e27_crafting_flow as e27c
except ImportError:   # pragma: no cover
    e27c = None
import service_queries as sq
import adapt_mail as amf          # adapt-mail HOOK (work/e27/lanes/adapt-mail): every use is behind OF_ADAPT_MAIL* (default off)
import e27_emotes_gate as e27em
import e27_weather_time_duty as e27wt
import duty_sastasha as dsas        # E25-A Sastasha director state machine (OF_DUTY_DIRECTOR=0 = off)         # E19 world task 1: InitZone weather + WeatherChange 233 at each 1400 s period (OF_WEATHER=0 = off)

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, '..', '..', 'data', 'original-client')
INVALID = e3.INVALID

E4_OPS = {
    'ActorMove':   (222, 16, 'TW slot (MEASURED handler 0xa73120)', 'MEASURED 0x16feab0'),
    'ActorSetPos': (937, 24, 'MEASURED case 0x17c1e8f', 'MEASURED 0x8209a0'),
    # E6 (static analysis, docs/original-client-play.md E6)
    'StatusEffectList': (pm.STATUS_EFFECT_LIST[0], pm.STATUS_EFFECT_LIST[1], 'TW/opcodes-tc-7.3.json (scrambled family)', 'MEASURED handler 0xa71a00'),
}
for _k, _v in gp.GAUGE_OPS.items():       # ActorGauge 987 (16 B, MEASURED handler 0x8b4bd0)
    E4_OPS.setdefault(_k, _v)
C_ZONEJUMP, C_CHAT = 527, 674
S_CONDITIONS = 792   # E15 (work/lane-e15-re, MEASURED case 0x17c267f -> 0xa72f00 -> 0xc87240): Conditions, 16 B, LSB-first server bits
# E17 task 1 (work/lane-flight/findings.md, MEASURED-STATIC): server-held condition bits every 792 must keep: 47 InFlight (cond 77, byte 5 0x80),
# 50 (cond 80, byte 6 0x04), 51 Diving (cond 81, byte 6 0x08). Held in BridgeConn.cond_held only by the opt-in E17 paths; empty by default.
COND_HELD_MASK = {5: 0x80, 6: 0x0C, 1: 0x02, 3: 0x10}
# E24: BoundByDuty (server bit 9 = byte 1 0x02) and BoundByDuty56 (bit 28 = byte 3 0x10), REF Kawari condition.rs + zone.rs (toggled on
# entering instanced content, with value_to_flag_byte_index_value = byte n/8, bit 1<<(n%8)). Held while in the duty instance (OF_DUTY=1) so
# the client has its in-duty state (Duty Finder leave / ClientTrigger 819). OF_DUTY_BOUND=0 turns it off.
COND_BOUND_BY_DUTY = ((1, 0x02), (3, 0x10))
CAT_CAST_QUEUE = 0x750
CAT_MOVE_TO = 0x751            # E10 launch_mem E10_AUTOMOVE: p1..p4 = x, y, z, rotation as float bits
CAT_MOVE_STOP = 0x752
# E5: the client's own request follows the queue by 0.1-0.95 s in e5d (it waits for its recast); 2.0 s < one GCD.
QUEUE_FALLBACK_S = 2.0
# E7 queue pacing (static analysis 2026-12-06, work/original-client-study/e7_*.py, MEASURED unless noted):
#  - the client's action queue is ONE slot (ActionManager +0x68..+0x88); our 0x750 stub writes it unconditionally, so a second
#    0x750 before the update consumed the first overwrote it (INFERRED cause of the lost oGCDs in e6e).
#  - the update keeps the entry while the client casts ([AM+0x24]) or is animation-locked ([AM+8]); then 0x8a5de0 drops it
#    SILENTLY when the action's recast group has > 0.5 s left (float 0x1fdbfa8), else UseAction(mode 1) runs once and the slot is
#    cleared whether it succeeds or not.
#  - so: one outstanding 0x750 at a time (released by its 473 or after Q_HOLD_S), and a GCD is only queued when the client's own
#    GCD has <= GCD_EARLY_S left (client GCD start = its 473 for that GCD; recast 2.5 s at haste 100, TC Action Recast100ms 25).
Q_HOLD_S = 1.6
Q_STALE_S = 4.0
CLIENT_GCD_S = 2.5
GCD_EARLY_S = 0.45
# E24 timing audit item 1/3 (work/lane-timing-audit/audit.md): the HP of a hit target follows the hit, not the rules' settlement.
# REFERENCE FFXIVClientStructs ActionEffectHandler: the client queues each Effect (32 entries) and marks it confirmed when the
# EffectResult for that action/target arrives; the per-action hit frame is in the ActionTimeline .tmb (not parsed yet).
# implementation_choice until a per-action source is found: one conservative delay for every hit; OF_HIT_DELAY_S=0 = old behaviour.
# E24 (owner click in e24-dsas, MEASURED: 23 x op 383, 8 B, payload 0100f040 00000000 = u32 0x40f00001, the entity of the
# 240 CreateTreasure sent at the clear; +4 u32 0): the client's request to open a treasure coffer
C_TREASURE_OPEN = 383
HIT_DELAY_S = max(0.0, float(os.environ.get('OF_HIT_DELAY_S', '0.6') or 0))
AUTO_EFFECT_RETRY_S = 1.5     # E24 item 4: a player auto-attack Effect that cannot go out now is retried this long
CAST_END_MARGIN_S = 0.1       # E7: a player Effect (seq > 0) is held until the client cast end + this (e7d)
READY_FALLBACK_S = 120         # E8: `ready` without a FinishZoning trigger only after this long (was 15 s)
SPAWN_SETTLE_S = 1.5          # E7: no queue send at an actor spawned less than this ago (e7f: refused 「無法指定目標。」; E10 e10b intent 1: 0.6 s was not enough, 1.5 s)
# E7 (MEASURED 0x89ba60 -> 0x89cffc): Thunder's PrimaryCostType 10 / value 3870 = the client needs status 3870 雲砧 (Thunderhead)
# on the player, else UseAction prints LogMessage 572 and sends nothing. The rules track Thunderhead themselves (ActorSnapshot);
# the shown status list keeps 3870 until the client's own request for the queued Thunder arrived.
REQUIRED_STATUS = {144: 3870, 7447: 3870}
STATUS_THUNDERHEAD = 3870
# TC ClassJob rows (THM 7 is SHEET-checked in E1; the others are the standard ClassJob numbering, INFERRED for TC)
CLASSJOB = {'GLA': 1, 'PGL': 2, 'MRD': 3, 'LNC': 4, 'ARC': 5, 'CNJ': 6, 'THM': 7, 'PLD': 19, 'MNK': 20, 'WAR': 21, 'DRG': 22,
            'BRD': 23, 'WHM': 24, 'BLM': 25, 'ACN': 26, 'SMN': 27, 'SCH': 28, 'ROG': 29, 'NIN': 30,
            # lane-jobs: SMN/SCH/NIN were missing, so CLASSJOB.get(job, 0) sent class 0 (no party-list icon) for them;
            # ids from the TC ClassJob catalogue (data/original-client/catalogue/job-quests.json)
            'MCH': 31, 'DRK': 32, 'AST': 33, 'SAM': 34, 'RDM': 35, 'BLU': 36, 'GNB': 37, 'DNC': 38, 'RPR': 39, 'SGE': 40,
            'VPR': 41, 'PCT': 42}
# Generic-adventurer looks for recruited companions (data/original-client/appearance-tc.json, ENpcBase rows; the companions are
# project AI adventurers with project pool names, so a generic look is used, labelled, not a story character).
LOOK_BY_JOB = {'GLA': '1010355', 'PLD': '1010355', 'MRD': '1002296', 'WAR': '1002296', 'CNJ': '1010356', 'WHM': '1010356',
               'ARC': '1010357', 'BRD': '1010357', 'THM': '1010358', 'BLM': '1010358'}
# E5 party-row class icon (MEASURED 0xa23bb0/0xe409fb: icon = 62000 + DawnMember[DataId].Column1 or Column0; DawnMember has
# no name or level column used by the row: name = the spawned character's name, level = CommonSpawn+0x76). DataId per base
# class = a DawnMember row whose Column0 is that ClassJob and Column1 0 (local TC sheet): implementation_choice, the row is
# used only for its class byte; no story character is implied (the shown name is the companion's own).
DAWN_ROW_BY_CLASSJOB = {1: 10020, 2: 10049, 3: 10000, 4: 10001, 5: 10047, 6: 10003, 7: 10002}
BASE_CLASS = {19: 1, 20: 2, 21: 3, 22: 4, 23: 5, 24: 6, 25: 7, 27: 26, 28: 26, 30: 29}   # lane-jobs: + SMN SCH NIN
# E5 ally nameplate/row name (MEASURED spawn init 0x889d69): BattleNpc subkind 3 with bnpc_name 0 copies the spawn's own name
# string (CommonSpawn+0x232); subkind 9 always reads BNpcName[bnpc_name] (row 0 = empty -> the nameless e4 rows).
ALLY_SUBKIND_NAMED = 3
GEAR_SLOTS = ('Head', 'Body', 'Hands', 'Legs', 'Feet', 'Ears', 'Neck', 'Wrists', 'RightRing', 'LeftRing')
# THM Lv1 start (appearance-tc.json thmStart: ClassJob 7 starting weapon Item 2055 風化咒杖; Race 1 male RSE* Items 2983/3520/3296/3750)
PLAYER_MAIN = 38655689605           # Item 2055 ModelMain (901, base 15, variant 9)
PLAYER_GEAR = {'Body': 131156, 'Hands': 131156, 'Legs': 131156, 'Feet': 131156}   # Items 2983/3520/3296/3750 ModelMain (84, v2)


# E20 C1: ItemAction.Type -> recast group sent in ACS 16 (Action.CooldownGroup - 1; 847 CooldownGroup 59 MS lane-attune; 848 INFERRED same
# potion group). Food (844) has no cooldown group: no ACS 16.
ITEM_RECAST_GROUP = {847: 58, 848: 58}
_STATUS_FLAGS = None


def status_flags():
    """E20: data/original-client/status-flags.json (work/e20/gen_status_flags.py from the TC Status sheet, EXDSchema field order)."""
    global _STATUS_FLAGS
    if _STATUS_FLAGS is None:
        try:
            with open(os.path.join(DATA, 'status-flags.json'), encoding='utf-8') as f:
                _STATUS_FLAGS = {int(k): v for k, v in json.load(f)['rows'].items()}
        except (OSError, ValueError, KeyError):
            _STATUS_FLAGS = {}
    return _STATUS_FLAGS


def status_removable(sid):
    """E20 owner item 2 (implementation_choice over sheet columns): a client right-click (CT 104) removes a status only when the TC Status
    row is CanStatusOff, or is beneficial (StatusCategory 1) and not IsPermanent. Detrimental rows (衰弱 43, 瀕死 44, DoTs), permanent rows
    and unknown ids are refused, the original's "nothing happens". Returns (ok, reason)."""
    if os.environ.get('OF_STATUS_OFF_GATE', '1') == '0':
        return True, 'gate off'
    row = status_flags().get(int(sid))
    if row is None:
        return False, 'no Status row'
    if row.get('canStatusOff'):
        return True, 'CanStatusOff'
    if row.get('category') == 1 and not row.get('isPermanent'):
        return True, 'beneficial, not permanent'
    return False, 'category %s permanent %s CanStatusOff 0' % (row.get('category'), row.get('isPermanent'))


def load_json(name):
    with open(os.path.join(DATA, name), encoding='utf-8') as f:
        return json.load(f)


def trial_bnpc_models(models, env, load):
    """Add only the actors selected for this local trial. A duplicate must not override a normal model."""
    selected = {s.strip() for s in env.get('OF_QUEST_TRIAL', '').split(',')}
    need = {}
    if '70057' in selected and env.get('OF_QB5060') == '1':
        need.update({1439: (546, 596), 1872: (0, 379)})
    if '69421' in selected and env.get('OF_DUTY_THUNDER_TRIAL') == '1':
        need[2987] = (345, 795)
        if env.get('OF_THUNDER_PHASES') == '1':
            need[2989] = (418, None)
    if ('66726' in selected and env.get('OF_DUTY_MOOGLE_TRIAL') == '1'
            and env.get('OF_MOOGLE_ESCORT') == env.get('OF_DAWN') == '1'):
        extra = qtr.moogle_models(load('bnpc-models-moogle.json'))
        if models.keys() & extra.keys():
            raise ValueError('conflicting CFC 66 model')
        models = {**models, **extra}
    if qtr is not None and qtr.leviathan_enabled(env):
        extra = qtr.leviathan_models(load('bnpc-models-leviathan.json'))
        if models.keys() & extra.keys():
            raise ValueError('conflicting CFC 72 model')
        models = {**models, **extra}
    if not need:
        return models
    rows = load('bnpc-models-trials.json')['bases']
    if (not isinstance(rows, dict) or not set(map(str, need)).issubset(rows) or
            not set(rows).issubset({'1439', '1872', '2987', '2989'})):
        raise ValueError('unexpected trial actor set')

    def valid_array(values, count, maximum):
        return isinstance(values, list) and len(values) == count and all(
            type(n) is int and 0 <= n <= maximum for n in values)

    out = dict(models)
    for key, (model, equipment) in need.items():
        row = rows[str(key)]
        # This local actor has neither NpcEquip nor a customization record.
        if key == 2989:
            if (key in out or row != {'modelChara': model, 'scale': 1.0, 'modelType': 3} or
                    type(row['scale']) not in (int, float)):
                raise ValueError('invalid or conflicting trial guardian')
            out[key] = row
            continue
        if (key in out or not isinstance(row, dict) or
                type(row.get('modelChara')) is not int or row['modelChara'] != model or
                type(row.get('npcEquip')) is not int or row['npcEquip'] != equipment or
                not valid_array(row.get('gear'), 10, 0xffffffff) or
                not valid_array([row.get('main'), row.get('off')], 2, 0xffffffffffffffff) or
                (model == 0 and not valid_array(row.get('customize26'), 26, 255))):
            raise ValueError('invalid or conflicting trial actor %d' % key)
        out[key] = row
    return out


def gear_u32(entry):
    if not entry:
        return 0
    d = entry.get('decoded') or {}
    return (d.get('id', 0) & 0xFFFF) | ((d.get('variant', 0) & 0xFF) << 16) | ((entry.get('dye', 0) & 0xFF) << 24)


def weapon_u64(entry):
    if not entry:
        return 0
    return (entry.get('raw', 0) & 0xFFFFFFFFFFFF) | ((entry.get('dye', 0) & 0xFF) << 48)


# lane-jobs: per-job weapon and class-specific gear for companions from data/original-client/progression/<CLASS>.json
# (companionLook: real TC item rows; armour u32 packing INFERRED, items.json modelNote). Falls back to the generic look.
JOB_CLASS = {'PLD': 'GLA', 'MNK': 'PGL', 'WAR': 'MRD', 'DRG': 'LNC', 'BRD': 'ARC', 'WHM': 'CNJ', 'BLM': 'THM', 'SMN': 'ACN',
             'SCH': 'ACN', 'NIN': 'ROG'}
_PROGRESSION = {}


def look_gear(job, level):
    cls = JOB_CLASS.get(job, job)
    if cls not in _PROGRESSION:
        try:
            _PROGRESSION[cls] = load_json(os.path.join('progression', cls + '.json'))
        except (OSError, ValueError):
            _PROGRESSION[cls] = None
    prog = _PROGRESSION[cls]
    looks = prog and (prog['companionLook'].get(job) or prog['companionLook'].get(cls))
    if not looks:
        return None
    bucket = max((b for b in map(int, looks) if b <= max(1, int(level or 1))), default=1)
    return looks[str(bucket)]


def look(job, level=None):
    """(customize26, main, off, gear[10], source label) for a companion job."""
    cands = load_json('appearance-tc.json')['companionCandidates']
    row = LOOK_BY_JOB.get(job, '1002296')
    c = cands[row]; eq = c['equipment']
    main, off = weapon_u64(eq.get('MainHand')), weapon_u64(eq.get('OffHand'))
    gear = [gear_u32(eq.get(s)) for s in GEAR_SLOTS]
    label = 'ENpcBase %s %s (generic adventurer look)' % (row, c['enpcResidentName'])
    g = look_gear(job, level)
    if g and g.get('main'):
        main, off = g['main'] & 0xFFFFFFFFFFFF, (g.get('off') or 0) & 0xFFFFFFFFFFFF      # the job's own weapon; no foreign shield
        gear = [g['gear'].get(s, gear[i]) for i, s in enumerate(GEAR_SLOTS)]
        label += ' + %s weapon/gear (progression companionLook, bucket Lv%s)' % (g['equipAs'], level)
    return (list(c['customize26']), main, off, gear, label)


def dress(common, main=0, off=0, gear=None):
    """Write weapons and gear into a CommonSpawn byte view (MEASURED offsets)."""
    struct.pack_into('<QQ', common, 0x10, main, off)
    for i, g in enumerate((gear or [0] * 10)[:10]):
        struct.pack_into('<I', common, 0x1fc + 4 * i, g)


def p_actor_move(pos, rot, speed=60, flags=0x80):
    return struct.pack('<HHBBHHHI', e3.quant_rot(rot), flags, speed, 0, e3.f2u16(pos[0]), e3.f2u16(pos[1]), e3.f2u16(pos[2]), 0)


def p_actor_set_pos(pos, rot, warp=0):
    return struct.pack('<HBBIfffI', e3.quant_rot(rot), warp, 0, 0, pos[0], pos[1], pos[2], 0)


def effect_heal(amount):
    return struct.pack('<BBBBBBH', 4, 0, 0, 0, 0, 0, min(amount, 0xFFFF))    # KAWARI ActionEffect kind 4 = heal (REFERENCE)


def decode_chat(p):
    if len(p) < 0x1b:
        return None
    ch, = struct.unpack_from('<H', p, 0x18)
    text = p[0x1a:].split(b'\0', 1)[0].decode('utf-8', 'replace')
    return ch, text


def decode_zonejump(p):
    if len(p) < 16:
        return None
    exit_id, x, y, z = struct.unpack_from('<Ifff', p, 0)
    return exit_id, (x, y, z)


def zoneline_rescue_on():
    """E26-enter F3 switch OF_ZONELINE_RESCUE=1 (default off), read per packet: rescue a client 527 that gets no zone change."""
    return os.environ.get('OF_ZONELINE_RESCUE') == '1'


# ---------------------------------------------------------------------------------------------------------------- rules link
# E22: seconds a freed NpcSpawn index rests before reuse (implementation_choice; see r_spawn)
INDEX_COOL_S = 3.0

class Link:
    """One loopback JSON-lines connection to the .NET rules host; messages are dispatched to the active zone connection."""

    def __init__(self, port, log=print, host='127.0.0.1'):
        if host != '127.0.0.1':
            raise ValueError('loopback only')
        self.port, self.log = port, log
        self.s = None; self.lock = threading.Lock(); self.conn = None; self.entered = None; self.ev = threading.Event()
        self.closed = False
        self.inventory = None; self.inv_ev = threading.Event()      # items lane: the last `inv` message
        self.flight = None; self.flight_ev = threading.Event()       # E17 (OF_FLIGHT, default on since E19): the last `flight-state` message
        self._travel_lock = threading.RLock()
        self._travel_ticket = None
        self._travel_serial = 0
        self._content_serial = 0
        self._content_ticket = None
        self.store = None; self.store_ev = threading.Event()         # store lane: the last `store-state` message (login unlock lists)

    def _cancel_travel(self):
        # Caller holds _travel_lock. Never wake another request's waiter.
        ticket, self._travel_ticket = self._travel_ticket, None
        if ticket is not None:
            ticket.done.set()

    def request_travel(self, timeout=10, *, receiver=None):
        """One login snapshot per selection. A timed-out reply may still reach its own zone."""
        with self._travel_lock:
            if self.entered is None or self.closed:
                return None
            self._cancel_travel()
            self._travel_serial = self._travel_serial % 2147483647 + 1
            ticket = SimpleNamespace(id=self._travel_serial, owner=self.entered, done=threading.Event(), result=None)
            self._travel_ticket = ticket
            if receiver is not None:
                receiver._travel_login_ticket = ticket
            self.send(type='travel-sync', requestId=ticket.id)
        if not ticket.done.wait(timeout):
            self.log('RULES sent no travel-state within %ss' % timeout)
            return None
        with self._travel_lock:
            if self._travel_ticket is ticket and ticket.owner is self.entered:
                return ticket.result
        return None

    def _travel_reply(self, m):
        with self._travel_lock:
            ticket = self._travel_ticket
            ident = m.get('requestId')
            if (ticket is None or type(ident) is not int or ident != ticket.id
                    or ticket.owner is not self.entered or ticket.done.is_set()):
                return False
            if m['type'] == 'travel-state':
                ticket.result = m
            ticket.done.set()
            return True

    # Use the existing duty-op list response. Its ctx is echoed even on refusal,
    # unlike duty-sync. Never block the reader for a mid-session refresh.
    def _cancel_content(self):
        old, self._content_ticket = self._content_ticket, None
        if old is not None:
            old.done.set()

    def request_content(self, receiver, timeout=None):
        if dwr is None or not dwr.on('finder'):
            return None
        with self._travel_lock:
            if self.entered is None or self.closed:
                return None
            if timeout is None and (self.conn is not receiver or
                                    getattr(receiver, '_content_owner', None) is not self.entered):
                return None
            self._cancel_content()
            self._content_serial += 1
            ticket = SimpleNamespace(ctx=0x434600000000 + self._content_serial, owner=self.entered,
                                     done=threading.Event(), message=None, live=timeout is None, receiver=receiver)
            self._content_ticket = ticket
            if not ticket.live:
                receiver._content_owner = self.entered
                receiver._content_rows = frozenset()
            self.send(type='duty-op', op='list', ctx=ticket.ctx)
        if ticket.live:
            return None
        ok = ticket.done.wait(timeout)
        with self._travel_lock:
            if self._content_ticket is not ticket or ticket.owner is not self.entered:
                return None
            self._content_ticket = None
            if not ok or ticket.message is None:
                self.log('DUTY login list unavailable; retry after zoning')
                return None
            rows = dwr.content_rows(ticket.message)
            if rows is not None:
                receiver._content_rows = rows
            return rows

    def _route_content(self, m):
        ctx = m.get('ctx')
        if type(ctx) is not int or not 0x434600000000 < ctx < 0x434700000000:
            return False
        with self._travel_lock:
            t = self._content_ticket
            if not t or t.ctx != ctx or t.owner is not self.entered or t.done.is_set():
                return True
            t.message = m
            t.done.set()
            if not t.live:
                return True
            self._content_ticket = None
        # No link lock while taking the zone lock. Late results cannot cross
        # character selection, a zone transition or a replaced connection.
        b = t.receiver
        with b.lock:
            if (self.conn is b and self.entered is t.owner and not self.closed
                    and getattr(b, '_content_owner', None) is t.owner and b.in_world and not b.zoning
                    and dwr is not None and dwr.on('finder')):
                b._apply_content_list(m)
        return True

    def request_store(self, timeout=10):
        """store lane (OF_STORE=1, called by zone_c.burst_a before PlayerSetup): StoreHost.Sync (minions, orchestrion, glassesStyles,
        unlockLinks, mountOrders, balance, mailbox). None when it does not answer; the login then has no store bits."""
        self.store = None; self.store_ev.clear()
        self.send(type='store-sync')
        if not self.store_ev.wait(timeout):
            self.log('RULES sent no store-state within %ss' % timeout)
            return None
        return self.store

    def request_flight(self, timeout=10):
        """E17 (OF_FLIGHT=1 only, called by zone_c.burst_a before PlayerSetup/InitZone): ask the rules host for the flight state
        (TravelHost.FlightSync). None when it does not answer; the login then goes out without flight (the default bytes)."""
        self.flight = None; self.flight_ev.clear()
        self.send(type='flight-sync')
        if not self.flight_ev.wait(timeout):
            self.log('RULES sent no flight-state within %ss' % timeout)
            return None
        return self.flight

    def request_inventory(self, timeout=30):
        """Items lane: ask the rules host for the whole inventory (the first call of a character seeds its starter gear). Returns the
        `inv` message, or None when the rules host does not answer (the caller then keeps the old empty login)."""
        self.inventory = None; self.inv_ev.clear()
        self.send(type='inv-sync')
        if not self.inv_ev.wait(timeout):
            self.log('RULES sent no inventory within %ss' % timeout)
            return None
        return self.inventory

    def connect(self, timeout=90):
        t0 = time.time()
        while True:
            try:
                s = socket.socket()
                while True:          # an ephemeral source port must not take a port the lobby/zone listeners bind later
                    s.bind(('127.0.0.1', 0))
                    if s.getsockname()[1] not in (54992, 54993, 54994, 54995, 54996, 17431):
                        break
                    s.close(); s = socket.socket()
                s.settimeout(5); s.connect(('127.0.0.1', self.port)); s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1); self.s = s; break
            except OSError:
                if time.time() - t0 > timeout:
                    raise
                time.sleep(0.5)
        self.s.settimeout(None)
        threading.Thread(target=self._reader, daemon=True, name='rules-link').start()
        self.send(type='hello')
        if not self.ev.wait(timeout):
            raise TimeoutError('rules host sent no "entered"')
        return self.entered

    def select(self, timeout=90, **m):
        """Charamake: ask the rules host to attach (or create) the selected character and wait for its new "entered"."""
        with self._travel_lock:
            self._cancel_travel()
            self._cancel_content()
            prev = self.entered; self.entered = None; self.select_error = None; self.ev.clear()
        self.send(type='select', **m)
        if not self.ev.wait(timeout):
            raise TimeoutError('rules host sent no "entered" after select')
        if self.select_error is not None:
            self.entered = prev                          # the previous character stays active on the rules host
            raise RuntimeError('rules host refused the select: %s' % self.select_error.get('reason'))
        return self.entered

    def send(self, **m):
        data = (json.dumps(m, ensure_ascii=False) + '\n').encode('utf-8')
        with self.lock:
            if self.s and not self.closed:
                try:
                    self.s.sendall(data)
                except OSError as e:
                    self.log('RULES send failed %r' % e)

    def _reader(self):
        buf = b''
        while True:
            try:
                d = self.s.recv(65536)
            except OSError:
                break
            if not d:
                break
            buf += d
            while b'\n' in buf:
                line, buf = buf.split(b'\n', 1)
                if not line.strip():
                    continue
                try:
                    m = json.loads(line)
                except ValueError:
                    self.log('RULES bad line %r' % line[:200]); continue
                if m.get('type') == 'entered' and self.entered is None:
                    self.entered = m; self.ev.set()
                elif m.get('type') == 'duty-result' and self._route_content(m):
                    continue
                elif m.get('type') == 'inv':                 # items lane: answers request_inventory, never goes to a zone connection
                    self.inventory = m; self.inv_ev.set()
                    continue
                elif m.get('type') == 'flight-state':        # E17: answers request_flight; also goes on to the zone connection (mid-zone unlock)
                    self.flight = m; self.flight_ev.set()
                elif m.get('type') == 'store-state':         # store lane: answers request_store; also goes on to the zone connection
                    self.store = m; self.store_ev.set()
                elif m.get('type') == 'travel-state' and 'requestId' in m:
                    if not self._travel_reply(m):
                        continue
                elif m.get('type') == 'travel-result' and m.get('reason') == 'travel-not-attached' and not m.get('op'):
                    if 'requestId' in m:
                        self._travel_reply(m)
                        continue
                    self.flight_ev.set()
                elif m.get('type') == 'select-failed':          # charamake: Link.select raises, the lobby refuses the login
                    self.select_error = m; self.log('RULES select refused %s' % json.dumps(m, ensure_ascii=False)); self.ev.set()
                    continue
                c = self.conn
                if m.get('type') == 'stats':
                    self.last_stats = m      # E21: a login's stats arrive before the zone connection exists (MEASURED e21-estore2 batch 8)
                if c is not None:
                    try:
                        c.on_rules(m)
                    except Exception:
                        import traceback
                        self.log('RULES HANDLER ERROR %s' % traceback.format_exc().replace('\n', ' | '))
                elif m.get('type') == 'log':
                    self.log('RULES log %s' % m.get('text'))
        with self._travel_lock:
            self._cancel_travel()
            self._cancel_content()
        self.log('RULES link closed')

    def close(self):
        if self.s and not self.closed:
            self.send(type='bye')
            self.closed = True
            with self._travel_lock:
                self._cancel_travel()
                self._cancel_content()
            try:
                self.s.close()
            except OSError:
                pass


LINK = None
ELEMENTAL_GAUGE_CLASSES = (7, 25)     # THM, BLM: gauge_packets.actor_gauge_blm refuses any other ClassJob


def start_link(za, log=print):
    """Called by zone_c.main before the lobby starts: connect, take the entry point from the rules."""
    global LINK
    LINK = Link(za.bridge, log)
    m = LINK.connect()
    za.territory = m['territory']
    za.pos = (m['x'], m['y'], m['z'])
    # E19 TEST AID (labelled): the rules apply OF_TEST_TOWN_POS only on character select; a run without a lobby file (careers copy only,
    # e19c-xq1 stood 80 m from 雅雅凱) gets the same town point here. Town only (the rules have no actor there); never set by Play-Original.
    tp = os.environ.get('OF_TEST_TOWN_POS', '')
    if tp and m.get('hp') in (None, 0) and len(tp.split(',')) == 3:
        za.pos = tuple(float(x) for x in tp.split(','))
        log('TEST AID OF_TEST_TOWN_POS (front, no select): town position %s' % (za.pos,))
    za.rot = m['rot']
    za.hp = max(1, int(m.get('hp') or za.hp))
    za.mp = int(m.get('mp') or za.mp)
    za.char_level = max(1, int(m.get('level') or 1))     # E5: the saved career level drives PlayerSetup/PlayerStats/spawn
    za.first_class = CLASSJOB.get(str(m.get('startingJobId') or ''), 0)    # E20: PlayerSetup +0x87 first class (zone_c.p_player_setup)
    log('RULES entered %s' % json.dumps(m, ensure_ascii=False))
    LINK.request_inventory()        # items lane: seeds the starter gear; zone_c.burst_a asks again for the fresh state
    return m


def select_character(za, z, log=print, hp0=100, mp0=10000):
    """Charamake (docs/original-client-charamake.md): called by zone_c.ZoneServer.select when the lobby's GameLogin picked a record.
    The rules host attaches the record's career (creating it with the class's starter weapon if new) and answers "entered"
    with the entry point, exactly as start_link does for the first character."""
    # E26-opening: the key exists only with OF_OPENING=1 for a record without a career (chara_lobby.zone_chara); otherwise the message is unchanged
    extra = {'openingTerritory': z['opening_territory']} if z.get('opening_territory') else {}
    if extra:
        log('OPENING select: new character -> opening territory %s (OF_OPENING=1; the rules host decides)' % z['opening_territory'])
    if os.environ.get('OF_STARTER_APPEARANCE') == '1':
        extra.update({k: z[k] for k in ('race', 'tribe', 'gender') if k in z})
    m = LINK.select(careerId=z['career_id'], name=z['name'], job=z['job'], classJob=z['class_id'],
                    startTerritory=z['start_territory'], startPos=list(z['start_pos']) if z['start_pos'] else None,
                    weaponItem=z.get('weapon_item'), **extra)
    za.territory = m['territory']
    za.pos = (m['x'], m['y'], m['z'])
    za.rot = m['rot']
    za.hp = max(1, int(m.get('hp') or hp0))         # town: the rules have no actor (hp 0): defaults, never the previous character's
    za.mp = int(m.get('mp') or mp0)
    za.char_level = max(1, int(m.get('level') or 1))
    za.first_class = CLASSJOB.get(str(m.get('startingJobId') or ''), 0)    # E20: PlayerSetup +0x87 first class
    log('RULES selected %s' % json.dumps(m, ensure_ascii=False))
    LINK.request_inventory()        # items lane: zone_c.ZoneServer.select dresses the spawn from LINK.inventory['equipped']
    return m


def dress_player(payload):
    """PlayerSpawn (CommonSpawn at +0x20) with the THM Lv1 start gear."""
    b = bytearray(payload)
    common = memoryview(b)[0x20:0x20 + 626]
    gear = [PLAYER_GEAR.get(s, 0) for s in GEAR_SLOTS]
    dress(common, PLAYER_MAIN, 0, gear)
    return bytes(b)


class _SpawnAlloc:
    """events lane: the NPC spawn batch takes spawn indices and entity ids from the same pools as the rules actors (BridgeConn.free / next_id)."""

    def __init__(self, conn):
        self.c = conn

    def take(self):
        c = self.c
        if not c.free:
            return None
        idx = min(c.free); c.free.remove(idx)
        aid = c.next_id; c.next_id += 1
        return idx, aid

    def take_id(self):
        """E25: an entity id only (duty EObjs use their own object index pool)."""
        aid = self.c.next_id; self.c.next_id += 1
        return aid


# ---------------------------------------------------------------------------------------------------------------- per zone connection
class BridgeConn(e3.E3):
    """Same hook interface as e3_exp.E3 (load packets, ping reply and LOADWAIT are inherited)."""

    def __init__(self, conn):
        super().__init__(conn)
        self.link = LINK
        self.models = trial_bnpc_models({int(k): v for k, v in load_json('bnpc-models.json')['bases'].items()},
                                        os.environ, load_json)
        from field_model_lookup import FieldModelLookup
        self.field_models = FieldModelLookup()
        self.actors = {}          # rules id -> dict(id, index, kind, pos, rot, name, job, hp, hp_max)
        self.free = list(range(1, 200))
        self.next_id = 0x40000001
        self.rules_player = (LINK.entered or {}).get('characterId') if LINK else None
        self.player_cast = getattr(self.a, 'bridge_player_cast', 'queue')
        self.pending = []         # auto casts waiting for the client's own 473: dict(action, instance, t, target)
        self.seq_by_instance = {}
        self.manual = {}          # seq -> dict(action, t)
        self.last_pos_sent = 0.0
        self.in_world = False
        self.hate = set()
        self.zoning = False
        self.party_ids = []
        # E7: queue pacing and the client's own timers (taken from its 473s)
        self.qslot = None; self.qwait = []; self.held = []; self.client_gcd_ready = 0.0; self.client_cast_end = 0.0; self.q_timer_at = 0.0
        self.last_client_req = None      # (t, action, gcd) of the previous native request, for the oGCD -> GCD delay log
        # E7: status lists (rules actor id -> [(status_id, seconds, source rules id)])
        self.status_lists = {}; self.status_sent = {}
        self.player_hp_max = None; self.player_mp_max = 10000
        self.shot_last = 0.0; self.shot_count = 0
        self.intent_targets = {}; self.confirm_by_intent = {}      # E8: rules intent id -> client seq (confirm sent, `confirmed` not yet back)
        self.seq0_sent = 0               # E8 item 5: seq-0 player Effects actually sent (counted for the run report)
        self.evflow = None; self.evmirror = None      # events lane: EventFlow / QuestMirror of this connection
        # items lane: client InventoryModify 355 waiting for the rules answer (client ctx -> decoded op), the front's copy of the
        # inventory (set by zone_c.burst_a through set_inventory) and the server-side ctx ids of 596/464 pairs
        self.inv_pending = {}; self.inv_mirror = None; self.inv_alloc = flow.CtxAllocator()

    # ---- hooks from zone_c
    def after_spawn(self):
        self.quest_states = 0             # E19 world task 4: quest-state answers since this zone-in (the first one, asked below, is the zone-in sync)
        super().after_spawn()
        self._finish_zone_level()
        if dwr is not None and self.__dict__.get('duty_init_pending') is not None: dwr.after_spawn(self)   # E26-duty acs-late
        if self.inv_mirror is not None:      # items lane: the real item level wins over the E3 --e3-load itemlevel placeholder (ACS 521 p1 1)
            self._inv_send(flow.item_level_packets({'itemLevel': self.inv_mirror.item_level}))
        if self.link:
            self.link.conn = self
            self._finish_login_travel()
            if self.link.__dict__.get('last_stats') and not self.__dict__.get('stats_msg'):
                self.r_stats(self.link.last_stats)   # E21: held until FinishZoning (see _send_stats)
            self.link.send(type='sync')      # everything visible is re-sent to this connection
            self._events_start()             # events lane: quest log, then NPC spawns
            self._arm_ready()
        # E6: an empty BLM-family gauge for the local ClassJob (the HUD opens it when the manager's ClassJob equals the player's)
        if getattr(self.a, 'bridge_gauge', 1):     # E19: an empty gauge for any gauge ClassJob ([] for BLU/DoH/DoL)
            for name, payload in gp.gauge_init_packets(self.a.char_class, self.c.zs.chara.get('level', 1)):
                self.c.ipc(name, payload)
        self.gauge_key = None
        self._weather_start('zone-in')    # E19 world task 1
        self.L('BRIDGE in world: rules link %s, player cast mode %s' % ('up' if self.link else 'MISSING', self.player_cast))

    # ---- E19 world task 1: weather (weather_front.py; InitZone carries the zone-in weather, 233 at each 1400 s period boundary while in world)
    def _weather_start(self, why):
        if not wf.on():
            return
        t = self.__dict__.get('weather_timer')
        if t is None:
            t = self.weather_timer = wf.Timer(self._weather_fire, self.L)
        self._weather_send_if_changed('%s check: a boundary may have passed since the InitZone' % why)
        delay = t.arm(why)
        self.L('WEATHER timer armed (%s): next period in %.0f s, territory %s' % (why, delay, self.a.territory))

    def _weather_cancel(self, why):
        t = self.__dict__.get('weather_timer')
        if t is not None:
            t.cancel()
            self.L('WEATHER timer cancelled (%s)' % why)

    def _weather_send_if_changed(self, why, force=False):
        """233 {weather, 0, 20.0 s} when the territory's current weather differs from the last one the client got (InitZone or 233). Never in a duty
        instance (its InitZone keeps the fixed duty weather)."""
        if self.__dict__.get('in_duty_zone'):
            return False
        terr = int(self.a.territory)
        try:
            w = wf.weather_for(terr, wf.clock())
        except (OSError, ValueError, KeyError) as e:
            self.L('WEATHER table unavailable: %r' % e); return False
        if w is None:
            return False
        if not force and self.__dict__.get('weather_sent') == (terr, w[0]):
            return False
        self.weather_sent = (terr, w[0])
        self.c.ipc('WeatherChange', wf.p_weather_change(w[0]), opcode=wf.OP_WEATHER_CHANGE)
        self.L('WEATHER 233 territory %d -> %d %s (%s)' % (terr, w[0], w[1], why))
        return True

    def _weather_fire(self):
        """Timer callback just after a period boundary. False stops the timer (left the world; after_spawn re-arms it)."""
        with self.lock:
            if not wf.on() or not self.in_world or self.zoning or (self.link is not None and self.link.conn is not self):
                return False
            if not self._weather_send_if_changed('period boundary %d' % wf.period_start(wf.clock())):
                self.L('WEATHER period boundary %d: territory %s weather unchanged %s (no 233)' % (wf.period_start(wf.clock()), self.a.territory,
                                                                                          self.__dict__.get('weather_sent')))
            return True

    def _cancel_ready_locked(self):
        timer = self.__dict__.pop('_ready_timer', None)
        if timer is not None:
            timer.cancel()

    def _arm_ready(self):
        # Auto-engage waits for FinishZoning. A fallback belongs to one spawn only.
        with self.lock:
            self._cancel_ready_locked()
            if self.zoning or not self.in_world or not self.link or self.link.conn is not self:
                return
            self.ready_sent = False; self.zone_finished = False
            timer = threading.Timer(READY_FALLBACK_S, lambda: self._send_ready('timeout %d s' % READY_FALLBACK_S, timer))
            timer.daemon = True
            self._ready_timer = timer
            timer.start()

    def _send_ready(self, why, timer=None):
        with self.lock:
            if timer is not None and self.__dict__.get('_ready_timer') is not timer:
                return
            if self.zoning or not self.in_world or not self.link or self.link.conn is not self or getattr(self, 'ready_sent', True):
                return
            self._cancel_ready_locked()
            self.ready_sent = True
            self.link.send(type='ready')
            self.L('BRIDGE ready -> rules (%s)' % why)

    def close(self):
        if os.environ.get('OF_COMBAT_CLOSE_GUARD') == '1':
            with self.lock:
                self.combat_closed = True
                self.combat_end_pending = False
        with self.lock:
            self._cancel_ready_locked()
        self._weather_cancel('disconnect')       # E19
        if dwr is not None: dwr.on_close(self)   # E26-duty: no stale director handler / open finder registration across connections
        if eab is not None: eab.on_close(self)   # E28 event-abort-cleanup: the abort registry never outlives the connection
        if self.link and self.link.conn is self and self.__dict__.get('scene_hold'):
            self._scene_hold(False, 'disconnect')     # E26 review fix: never leave the world paused
        with self.lock:
            if self.link and self.link.conn is self:
                self.link.conn = None
            sq.cancel(self)
            self._reset_travel_sync()
        # Serialize E3 shutdown with the timer. Join worker threads outside the lock.
        with self.lock:
            self.stop_ev.set()
            self.combat_end_pending = False
        return super().close()

    def _forward_pos(self, pos, now):
        # E11 (e11-c2): the client reports in pairs ~1 ms apart; the 0.1 s limit dropped the second one (the final stop point of a
        # MoveTo), so the rules later saw the standing client 0.15 m away and took it for a manual walk. A changed position is always
        # forwarded; only repeats of the same point are rate-limited. Compared with the last FORWARDED point: the base handler has
        # already set self.pos to this report, so the first version (comparing with self.pos) never differed (e11-p1).
        if now - self.last_pos_sent >= 0.1 or pos['src'] != 'move' or tuple(pos['pos']) != getattr(self, 'last_pos_fwd', None):
            self.last_pos_sent = now
            self.last_pos_fwd = tuple(pos['pos'])
            self.pos = pos['pos']; self.rot = pos['rot']
            self.link.send(type='pos', x=pos['pos'][0], y=pos['pos'][1], z=pos['pos'][2], rot=pos['rot'])
            self._duty_exit_proximity(pos['pos'], now)
            if rgf is not None and rgf.fallback_on():     # E26-ranges: position fallback for range steps (no packets, rules op only)
                rgf.on_pos(self, pos['pos'], now)
            flow = getattr(self, 'evflow', None)
            batch = getattr(getattr(flow, 'plans', None), 'msq_runtime', None)
            if (batch is not None and flow.table.territory in batch.range_zones and self._events_on()
                    and getattr(self, 'in_world', False) and not getattr(self, 'zoning', False)
                    and getattr(self, 'evmirror', None) is flow.mirror):
                flow.attune_position = self.pos
                started = batch.arrival(flow, within=True)
                if started is not None:
                    self._events_apply(started)

    def on_client_ipc(self, op, p):
        super().on_client_ipc(op, p)       # load wait, ping reply, POS log (with --e3-move); action decode is overridden below
        if amf.on_client_packet(self, op, p): return   # adapt-mail HOOK (OF_ADAPT_MAIL + OF_ADAPT_MAIL_352 for 352)
        if stf is not None and self._store_client(op, p):
            return
        if self._duty_event(op, p):        # E24 duty director EnterTerritory + duty EObj gimmicks (OF_DUTY=1)
            return
        if qbp is not None: qbp.tap(self, op, p)   # E28 qb-entry-ct9003 (OF_QB_PROMPT=1 only): EventReturns awaited by a prompt unlock
        if e27gather is not None and e27gather.bridge_client(self, op, p): return   # E27 wire-gathering (HOOKS.md P2): False unless OF_GATHER=1 + OF_GATHER_HANDLER_TYPE
        self._events_client(op, p)         # events lane: Talk 766, scene returns/yields, teleport trigger
        if op == e3.C_TRIGGER and len(p) >= 2 and struct.unpack_from('<H', p, 0)[0] == e3.TRIGGER_FINISH_ZONING:
            self.zone_finished = True
            self._finish_party_return()
            self._refresh_content()
            self._send_ready('client FinishZoning')
            if eab is not None: eab.after_finish_zoning(self)   # E28 event-abort-cleanup (OF_EVENT_ABORT only): deferred 792, reopen recovery
            self._travel_arrived()
            # E20 (owner 2026-12-08: 衝刺 vanished after a map change): the new zone's actor starts with no statuses; the front-held ones
            # (衝刺, food) and the rules list (re-sent after `sync`) with their remaining seconds go out again once the client has loaded
            if self.rules_player is not None:
                self._player_status(force=True)
                self.L('STATUS zone-in resend after FinishZoning (E20 status persistence)')
            self._send_stats('FinishZoning')     # E21: the rules' stat pipeline (tribe, gear, food) after the zone's level-only PlayerStats
            if self.__dict__.get('store_minion') and stf is not None and self._store_on():
                try:      # E21 store gap 6: the summoned minion survives a zone change (INFERRED: the original keeps it out)
                    steps, row = stf.minion_steps(self.store_minion[0], self.store_minion[1], (self.__dict__.get('store_state') or {}).get('minions') or [])
                    if row is not None:
                        self._store_send(steps, 'minion re-summon after zoning')
                        self.L('STORE minion %d re-sent after FinishZoning' % self.store_minion[1])
                except Exception as e:
                    self.L('STORE minion re-send failed: %r' % (e,))
        if op == e3.C_TRIGGER:
            if eab is not None: eab.ct9003(self, p)   # E28 event-abort-cleanup (OF_EVENT_ABORT prompt= only): arms the prompt watchdog, never consumes
            if qbp is not None and qbp.on_client_trigger(self, p): return   # E28 qb-entry-ct9003 (OF_QB_PROMPT=1 only): CT 9003 kind 10/11
            self._travel_trigger(p)
            self._e19_trigger(p)
            self._duty_client_trigger(p)   # E20 duty director chain (OF_DUTY=1 only): CT 801 -> 834, FinishZoning -> commence
        if dwr is not None and op in dwr.FINDER_OPS and self._duty_on(): dwr.on_client(self, op, p)   # E26-duty finder tokens (no effect without them)
        if op == C_TREASURE_OPEN:
            self._duty_treasure_click(p)
        if op == self.C_LOGOUT and len(p) >= 8:
            # E19 (work/e19/re-triggers logout, MEASURED-STATIC): the dialog's Yes sends 196 (8 B) and sets a pending flag; server 550
            # (payload ignored; Kawari sends {1, 0..}) makes the client hand over to its Lobby agent. Without it the client gives up after 20 s.
            # A return to the lobby reuses this rules link. Queue the position save before reselect.
            if self.link and self.link.conn is self and self.in_world and not self.zoning:
                self.link.send(type='city-logout')
            self.L('LOGOUT client 196 -> server 550 LogoutComplete')
            self.c.ipc('LogoutComplete', b'\x01' + bytes(7), opcode=self.S_LOGOUT_COMPLETE)
        elif op == self.C_LOGOUT_CANCEL:
            self.L('LOGOUT client 260 cancel (no reply)')
        self._e17_client(op, p)            # E17: CT 616 / 599 / 220 0x25f, only with OF_FLIGHT=1 / OF_DIVE=1 (returns at once otherwise)
        pos = e3.decode_position(op, p)
        if pos and self.link and self.in_world and not self.zoning:
            self._forward_pos(pos, time.time())
            self._travel_cast_moved(pos['pos'])
            flow = getattr(self, 'evflow', None)
            if flow and getattr(flow, '_attune_alarm', None):
                self._attune_update(flow, pos['pos'])
        if pos and zoneline_rescue_on():
            self._zoneline_pos(pos)            # E26-enter F3 (OF_ZONELINE_RESCUE=1 only): position ring for the pull-back point
        if op == C_ZONEJUMP:
            zj = decode_zonejump(p)
            self.L('ZONEJUMP %s' % (zj,))
            if zj and zoneline_rescue_on():
                self._zoneline_arm(zj)         # E26-enter F3: rescue if no zone change follows
            if zj and self._zoneline_refuse_take(zj):
                pass                           # E26-enter TEST AID `travel refusezone`: the rules never see this 527
            elif zj and self.link:
                self.link.send(type='zonejump', exitId=zj[0])
        elif op == C_CHAT:
            ch = decode_chat(p)
            if ch and ch[0] == 10 and getattr(self, 'evflow', None) and self._msq_signal('say', ch[1], ch[0]): return
            if ch and self.link and sq.on_chat(self, ch[1]): return
            self.L('CHAT %s' % (ch,))
            if ch and self.link:
                text = ch[1].strip().lstrip('!/').lower()
                if stw is not None and self._store_on() and stw.enabled('OF_STORE_WEB') and text == 'store web':
                    self._store_web_open()
                    return
                if stp is not None and self._store_on() and stp.enabled('OF_STORE_PAGE') and stp.parse_open(ch[1].strip().lstrip('!/')):
                    self._store_page_open('chat')
                    return
                if amf.on_chat(self, ch[1]): return   # adapt-mail HOOK (`mail ...` chat, OF_ADAPT_MAIL=1)
                if mkf is not None and text.split()[:1] == ['market']: m_ = mkf.parse_chat(ch[1], self.inv_alloc.next()); (self.link.send(**m_) if m_ else self.L('MARKET usage: ' + mkf.USAGE)); return   # E27 adapt-market
                if stf is not None and self._store_on() and text.split()[:1] == ['store']:
                    self._store_chat(ch[1].strip().lstrip('!/'))
                    return
                # E16: 'recruit pld sch nin' (E11 field-companion-choice-v1) was only reachable from the control file; /say dropped it
                # E24 TEST AID: 'blmstatus on|off' = element orbs as Status 173-178 (rules OF_BLM_ELEMENT_STATUS switch, owner check pending)
                if text in ('recruit', 'disband', 'auto', 'auto on', 'auto off', 'manual', 'engage', 'blmstatus on', 'blmstatus off') or text.startswith('goto ') or text.startswith('recruit '):
                    self.link.send(type='command', name=text)
                elif text == 'duty inspect' and self._duty_on():
                    if not self._inspect_duty_target():
                        self.L('DUTY TESTAID inspect refused: no nearby eligible selection or busy')
                elif text.startswith('duty ') and os.environ.get('OF_DUTY') == '1':     # E16 TEST AID: duty list|start <cfc>|clear|coffer <n>|wipe|leave
                    self.link.send(type='command', name=text)
                elif text.startswith('director ') and os.environ.get('OF_DUTY') == '1':     # E20 TEST AID: single director packets (front only)
                    self.command(text, 'owner /say TEST AID')
                elif text.split()[:1] in (['grant'], ['gil'], ['setlevel']) and os.environ.get('OF_OWNER_TEST') == '1':     # E19 TEST AID (owner click tests)
                    self.link.send(type='command', name=text)
                elif text.split()[:2] in (['travel', 'unlock-mount'], ['travel', 'mount'], ['travel', 'dismount']) and os.environ.get('OF_OWNER_TEST') == '1':
                    self.command(text, 'owner /say TEST AID')      # E19: the owner's save may have no mount unlocked (mount list not wired yet)
                elif text.startswith('questgrant ') and os.environ.get('OF_QUEST_TEST_AID') == '1':     # events lane TEST AID: mark quests completed (no reward)
                    self.link.send(type='quest-grant', quests=[int(x) for x in text.split()[1:] if x.isdigit()])
                elif spr is not None and spr.on() and text.split()[:1] == ['scenetest']:     # E26-testplay TEST AID (OF_SCENE_PROBE=1)
                    spr.command(self, text, 'owner /say TEST AID')
                elif text == 'unstick' and eab is not None and eab.cmd_on():     # E28 event-abort-cleanup `cmd`: finish all + the L5 recovery
                    eab.unstick(self, 'owner chat')
        elif op == ip.OP_INVENTORY_MODIFY:
            self._on_inventory_modify(p)

    # ---- items lane (docs/original-client-inventory-packets.md; engineering check only, not accepted by the client)
    def set_inventory(self, inv):
        """Called by zone_c.burst_a with the `inv` message sent in the login batches."""
        self.inv_mirror = flow.InventoryMirror(inv)
        if e27g.on(): e27g.remember(inv)   # E27 c5-sys-glamour (TEST AID overlay reset at login)
        self.inv_pending.clear()

    def _inv_send(self, seq):
        for name, opc, payload in seq:
            self.c.ipc(name, payload, opcode=opc)

    def _on_inventory_modify(self, p):
        try:
            op = ip.decode_item_operation(p)
        except ValueError as e:
            self.L('INVENTORY bad 355: %s' % e)
            return
        self.L('INVENTORY 355 %s' % (op,))
        with self.lock:
            if op['kind'] == ip.KIND['ContainerRequest']:      # no pending op exists: answer with the whole container, never an ack
                if self.inv_mirror is not None:
                    self._inv_send(flow.reply_to_container_request(op['src_container'], self.inv_mirror, self.inv_alloc, self.L))
                return
            msg = flow.rules_message(op)
            if msg is None or not self.link or self.inv_mirror is None:
                self._inv_send(flow.reply_without_rules(op, self.L))      # never leave the client's slot locked
                return
            self.inv_pending[op['ctx']] = op
        self.link.send(**msg)

    # ---- events lane (work/lane-events/PATCH.md): NPC spawns, Talk/quest/shop/aetheryte flows. Engineering check only; not accepted by the client yet.
    def _msq_signal(self, mode, value, channel=None):
        flow = getattr(self, 'evflow', None)
        runtime = getattr(getattr(flow, 'plans', None), 'msq_runtime', None)
        if (runtime is None or not self._events_on() or not getattr(self, 'in_world', False)
                or getattr(self, 'zoning', False) or getattr(self, 'evmirror', None) is not flow.mirror):
            return False
        flow.attune_position = getattr(self, 'pos', None)
        step = runtime.signal(flow, mode, value, channel)
        if step is None:
            return False
        self._events_apply(step)
        return True

    def _events_on(self):
        return evf is not None and self.link is not None and os.environ.get('OF_EVENTS', '1') != '0'

    def _events_start(self):
        """After PlayerSpawn: ask the rules host for the quest log. The answer (r_quest_state) builds the flow, sends 398/503/820 and spawns the NPCs."""
        self.evflow = None
        if self._events_on():
            self.link.send(type='quest-sync')

    def _events_build(self):
        terr = int(self.a.territory)
        path = evf.NpcTable.runtime_path(DATA, terr)
        if path is None or not os.path.exists(path):
            self.L('EVENTS no NPC placement file for territory %d: no NPC spawn, no event flow' % terr)
            return None
        shops = evf.load_shops(os.path.join(DATA, 'items', 'shops.json'))
        plans = evf.QuestPlans.load(os.path.join(DATA, 'quests', 'playable.json'))
        if qtr is not None and qtr.enabled():      # E26-testplay: trial quests, in memory only (INFERRED scene order, see quest_trial.py)
            qtr.apply(plans, self.L)
        if stn is not None and stn.any_on():       # E26-stations: waive the switched-on closed capabilities of the allow-listed quests, in memory only
            stn.apply(plans, evf.served_capabilities(), self.L)   # E28: quest-var-sync only while OF_QUEST_VARS=1
        # E16: OF_SCENES_NEW=1 also plays quest interactions through scene_flow.SceneRun (scene maps in quests/scenes); default: E14 lists
        docs = evf.sf.SceneDocs(os.path.join(DATA, 'quests', 'scenes')) if plans.scenes_new and getattr(evf, 'sf', None) is not None else None
        if docs is not None and qtr is not None and qtr.enabled():
            docs = qtr.scene_docs(docs)
        table = evf.NpcTable.load(path)
        issuer = (plans.get(66391) or {}).get('banquetIssuer') if terr == 137 else None
        if issuer and issuer['instanceId'] not in table.by_instance:
            table = evf.NpcTable(dict(table.doc, npcs=table.npcs + [issuer]))
        flow = evf.EventFlow(table, plans, self.evmirror, shops,
                             shop_reply=os.environ.get('OF_SHOP_REPLY', 'play'), log=self.L, scene_docs=docs)
        # The rules link can outlive both a zone and its front connection.
        owner = getattr(self, 'link', None)
        if owner is None:
            owner = self
        flow._ctx = owner.__dict__.setdefault('_event_contexts', flow._ctx)
        flow.player_id = getattr(self, 'player', 0) or 0
        # Query the current mirror on each conversation, including after an equipment update.
        flow.equipped_item = lambda slot: (getattr(getattr(self, 'inv_mirror', None), 'slots', {})
                                           .get((1000, slot), {}).get('item', 0))
        flow.unlock_inventory = lambda: getattr(self, 'inv_mirror', None)
        flow.current_mount = lambda: getattr(self, 'ride_mount', 0)
        self.L('EVENTS flow for territory %d: %d placed NPCs, %d shops; SCENES mode %s; SceneRun %s; hand-over %s' % (
            terr, len(flow.table.npcs), len(shops), flow.plans.mode, 'on' if flow.scene_docs is not None else 'off', 'on' if evf.handover_allowed() else 'off'))
        if getattr(evf, 'sft', None) is not None and evf.sft.mode():      # E26-cutflags: per-scene flag table (OF_QUEST_SCENE_FLAGS=1/2, default off)
            self.L('EVENTS ' + evf.sft.describe())
        if qbp is not None and qbp.on():           # E28 qb-entry-ct9003
            self.L('EVENTS ' + qbp.describe())
        if eab is not None and eab.on():           # E28 event-abort-cleanup
            self.L('EVENTS ' + eab.describe())
        if oex is not None and oex.on():
            self.L('EVENTS opening exit: OF_OPENING_EXIT=1, accepts ask the rules host to hold the opening exit until the event is finished; code only, never run live')
        if rgf is not None and rgf.on():           # E26-ranges
            self.L('EVENTS ' + rgf.describe())
        if rwp is not None and rwp.on():
            self.L('EVENTS ' + rwp.describe(terr))
        if stn is not None and stn.any_on():       # E26-stations
            stn.attach(flow, self)
            self.L('EVENTS ' + stn.describe())
        if getattr(plans, 'leviathan_enabled', None):
            flow.station_front = self  # Position checks without enabling any station trials.
        if getattr(evf, 'qv', None) is not None and evf.qv.on():   # E28 quest-var-sync (OF_QUEST_VARS=1, default off)
            self.L('EVENTS ' + evf.qv.describe())
        return flow

    def _events_spawn(self):
        if self.__dict__.get('_escort'):
            self._escort_view()
        f = self.evflow
        if f is not None and stn is not None and stn.eobj_spawn_on():      # E26-stations: OF_QUEST_EOBJ=1 + OF_QUEST_EOBJ_SPAWN=1 only (current-step quest objects)
            stn.spawn_objects(self)
        # E13 (MEASURED e13-n1/e13-q3): the client places the standing ENpcs of 130 itself (U1) and also accepts kind-3 NpcSpawn (U2), so
        # server spawns duplicate them. Default is now OFF; OF_NPC_SPAWN=1 turns the batch back on (e.g. for NPCs the client does not place).
        if f is None or os.environ.get('OF_NPC_SPAWN', '0') != '1':
            return
        env = os.environ
        sup = tuple(int(x) for x in env.get('OF_NPC_SUPPRESS_BASE', '').split(',') if x.strip().isdigit())
        left = int(env.get('OF_NPC_BUDGET', '60')) - sum(1 for k, _ in f.table.spawned.values() if k == 'npc')    # the budget caps the NPCs of this connection, not each call
        if left <= 0:
            return
        res = evf.spawn_batch(f.table, self.evmirror, _SpawnAlloc(self), plans=f.plans, budget=left,
                              origin=(self.pos[0], self.pos[2]) if self.pos else None,
                              radius=float(env['OF_NPC_RADIUS']) if env.get('OF_NPC_RADIUS') else None,
                              include_aetherytes=env.get('OF_NPC_AETHERYTE') == '1', include_eobjs=env.get('OF_NPC_EOBJ') == '1',
                              suppress_base=sup, decor=env.get('OF_NPC_DECOR') == '1', enpc_event_id=env.get('OF_ENPC_EVENTID') == '1')
        for (name, op, payload), (kind, aid, n) in zip(res.packets, res.spawned):
            if kind == 'eobj' and env.get('OF_NPC_EOBJ_BYTE2') in ('0', '1'):
                # E26-ranges (default off = byte 2 stays 1 as before): quest EObj ObjectSpawn byte 2. INFERRED not_targetable (REF Kawari;
                # work/e26/ref/eobj-area.md 3b: a 1 made the duty exit unclickable), so 0 is the value to try for a clickable quest object
                payload = payload[:2] + bytes([int(env['OF_NPC_EOBJ_BYTE2'])]) + payload[3:]
            self.c.ipc(name, payload, opcode=op, src=aid)
            self.L('SPAWN %s %r base %s instance %s id %#x' % (kind, n.get('name') or n.get('eobjBaseId') or n.get('aetheryteId'), n.get('enpcBaseId', '-'), n['instanceId'], aid))
        for kind, why, n in res.skipped:
            self.L('SPAWN skipped %s %r: %s' % (kind, n.get('name'), why))

    def _conditions_release(self, why, byte0=None, hold_update=False):
        """E15 never-stuck (static lane work/lane-e15-re, MEASURED): a client Talk 766 sets Condition 32 OccupiedInQuestEvent locally
        (0xb7183a) and EventFinish 0xb6ba40 clears it only when the EventStart flags byte has bit 1; Permission rows 98/99 (walk/turn)
        deny 32. So after every EventFinish the server sends Conditions 792 (16 B, server bit k = byte[k>>3] bit k&7; bit 7 = cond 32)
        with every server-controlled condition clear except InCombat (bit 1) and Casting (bit 2) mirrored from our own state. Never while
        zoning (792 overwrites BetweenAreas). OF_EVENT_COND_RELEASE=0 turns it off.
        E17: the server-held bits 47/50/51 (self.cond_held, set only by the opt-in flight/dive paths) are kept in every 792 instead of being
        cleared by a byte-0 rebuild; with nothing held the payload is byte-identical to E15. hold_update=True (a held bit changed) is sent
        even with OF_EVENT_COND_RELEASE=0."""
        if self.zoning or not self.in_world or (os.environ.get('OF_EVENT_COND_RELEASE', '1') == '0' and not hold_update):
            return
        if byte0 is None:
            byte0 = (0x02 if getattr(self, 'hate', None) else 0) | (0x04 if time.time() < getattr(self, 'client_cast_end', 0.0) else 0)
        payload = bytearray([byte0 & 0xFF]) + bytearray(15)
        held = self.__dict__.get('cond_held') or {}
        for i, mask in held.items():
            payload[i] |= mask & COND_HELD_MASK.get(i, 0)
        self.c.ipc('Conditions', bytes(payload), opcode=S_CONDITIONS)
        self.L('CONDITIONS 792 sent byte0=%#04x (%s)%s' % (byte0, why, (' held %s' % {i: '%#04x' % v for i, v in held.items()}) if held else ''))
        # E24 (MEASURED e24-orboff50/orbon50): 792 overwrites the client's conditions, so a Casting bit (0x04) sent in the last ms of a
        # cast (the kill tick: combat end/start flip) stayed set after the cast; the client then refused every action ("目前狀態無法使用")
        # and the rules saw client:no-request-1.6s. Clear it again once the client's cast is over.
        if byte0 & 0x04:
            gen = self.__dict__['cast_cond_gen'] = self.__dict__.get('cast_cond_gen', 0) + 1
            tm = threading.Timer(max(0.0, getattr(self, 'client_cast_end', 0.0) - time.time()) + 0.05, self._cast_cond_clear, args=(gen,))
            tm.daemon = True; tm.start()

    def _cast_cond_clear(self, gen):
        if gen != self.__dict__.get('cast_cond_gen'):
            return
        left = getattr(self, 'client_cast_end', 0.0) - time.time()
        if left > 0:      # a new cast started meanwhile: try again after it
            tm = threading.Timer(left + 0.05, self._cast_cond_clear, args=(gen,)); tm.daemon = True; tm.start()
            return
        self._conditions_release('cast over: clear the mirrored Casting bit', hold_update=True)

    def _events_apply(self, step):
        flow = getattr(self, 'evflow', None)
        if flow and hasattr(flow, 'attune_tick'):
            deadline = next((s.ctx['attune_pending'][0] for s in flow.open.values() if 'attune_pending' in s.ctx), None)
            if deadline != getattr(flow, '_attune_alarm', None):
                flow._attune_alarm = deadline
                if deadline is not None:
                    tm = threading.Timer(max(0., deadline-time.monotonic())+.01, self._attune_alarm, (flow, deadline))
                    tm.daemon = True
                    tm.start()
        quest_hold = bool(getattr(self, 'evflow', None) is not None and getattr(self.evflow, 'using_cutscene_hold', lambda: False)())
        if quest_hold:
            self._scene_hold(True, 'quest cutscene')
        was_quest_hold = self.__dict__.get('quest_scene_hold', False)
        self.quest_scene_hold = quest_hold
        for name, op, payload in step.packets:
            if name == 'QuestCompleteList':
                payload = self._patch_503(payload)     # E17 fly quests (adaptation b) + E19 trait quests (改編), packet only
            self.c.ipc(name, payload, opcode=op)
        if getattr(step, 'learned', None) and os.environ.get('OF_LOGIN_ATTUNE') == 'acs':
            self.__dict__.setdefault('_attuned_sent', set()).update(step.learned)
        if any(name == 'EventFinish' for name, _, _ in step.packets) and not (getattr(self, 'evflow', None) is not None and self.evflow.open):
            # only when no event stays open (a repeated Talk finishes the old session and starts a new one in the same step)
            self._conditions_release('after EventFinish %s' % step.finished)
        if was_quest_hold and not quest_hold and not self.__dict__.get('duty_intro'):
            self._scene_hold(False, 'quest cutscene finished/aborted')
        if oex is not None and oex.on():           # E26-cutflags: ask the host to hold the opening exit until this event is finished
            oex.tag_rules(step)
        for r in step.rules:
            if r.get('type') == 'trial-duty-guide':
                if dwr is not None and dwr.dfn is not None:
                    dwr.dfn.register_guide(self,r['cfc'],dwr.tokens())
                continue
            self.link.send(**r)
        for n in step.notes:
            self.L('EVENTS %s' % n)
        for t in getattr(step, 'travel', ()):
            # E14 Bug B: aethernet / set home chosen in the aetheryte menu; the event is already finished, the rules move the character
            if self._travel_on():
                t = dict(t); op = t.pop('op')
                self._travel_op(op, 'aetheryte menu', {}, **t)
            else:
                self.L('EVENTS travel request %s dropped: travel lane off' % (t,))
        if getattr(self, 'evflow', None) is not None and getattr(self.evflow, 'waiting_scene_return', lambda: False)():
            tm = threading.Timer(evf.SCENE_RETURN_WAIT_S + 0.5, self._events_expire); tm.daemon = True; tm.start()
            if evf.CUTSCENE_HARD_LIMIT_S > evf.SCENE_RETURN_WAIT_S:
                tm = threading.Timer(evf.CUTSCENE_HARD_LIMIT_S + 0.5, self._events_expire); tm.daemon = True; tm.start()
        if step.rules and self.evflow is not None:
            # E14 Bug B safety net: a session that never gets its rules answer is finished after RULES_WAIT_S
            tm = threading.Timer(evf.RULES_WAIT_S + 0.5, self._events_expire); tm.daemon = True; tm.start()
        if getattr(step, 'intro_release_s', None) is not None:     # E26-fix (set only by intro_tour.on_yield with OF_QUEST_INTRO=1): release a yielded trade session
            tm = threading.Timer(step.intro_release_s + 0.5, self._events_expire); tm.daemon = True; tm.start()
        if oex is not None and oex.on():           # E26-cutflags: the accept event is closed -> tell the host it may move the character
            oex.after_step(self)
        if eab is not None: eab.after_apply(self, step)   # E28 event-abort-cleanup (OF_EVENT_ABORT only): last EventStart, prompt watchdog

    def r_opening_exit(self, m):
        # E26-cutflags: sent only by a host with OF_OPENING_EXIT=1, and only after this front asked for it (opening_exit.tag_rules)
        if oex is not None:
            oex.on_host(self, m)

    def _attune_update(self, flow, pos):
        if self.evflow is not flow or self.zoning or not self.in_world:
            return
        step = flow.attune_tick(time.monotonic(), pos)
        if step.rules or step.packets:
            self._events_apply(step)

    def _attune_alarm(self, flow, deadline):
        with self.lock:
            if self.evflow is flow and flow._attune_alarm == deadline:
                flow._attune_alarm = None
                self._attune_update(flow, self.pos)

    def _events_expire(self):
        with self.lock:
            if self.evflow is not None and self.in_world and not self.zoning:
                self._events_apply(self.evflow.expire())
            if qbp is not None: qbp.tick(self)       # E28 qb-entry-ct9003 timers (OF_QB_PROMPT=1 only)
            if eab is not None: eab.tick(self)       # E28 event-abort-cleanup timers (OF_EVENT_ABORT only; retry also runs while zoning)

    def _events_client(self, op, p):
        """Every client packet passes here; EventFlow.on_client returns None for non-event packets."""
        if spr is not None and spr.on():           # E26-testplay: log-only tap (OF_SCENE_PROBE=1), never consumes the packet
            spr.tap(self, op, p)
        if eop is not None and eop.on():           # E27-eobj: log-only carrier probe (OF_SCENE_PROBE=1), never consumes the packet
            eop.tap(self, op, p)
        if rwp is not None and op == rwp.C_TALK and rwp.on():      # E26-ranges: door click -> room-warp to the rules host; the answer below is unchanged
            rwp.on_client(self, op, p)
        if gsf is not None and op == gsf.C_TALK and gsf.on(): gsf.on_client(self, op, p)   # E27 wire-gold-saucer: log + rules message only; the answer below is unchanged
        ehs.on_client(self, op, p)   # E27 wire-housing: a housing Warp click -> housing-warp to the rules host; never answers the client
        if eab is not None and eab.stale_return(self, op, p):      # E28 event-abort-cleanup (OF_EVENT_ABORT only): a return for a dropped event
            return
        if e27rm is not None and e27rm.on(): e27rm.on_client(self, op, p)   # E27 wire-repair-materia: Talk 766 at a repair NPC -> rules (observe only)
        if self.evflow is None and evf is not None and self.in_world and not self.zoning:
            # E14 Bug B safety net: no flow for this territory (no placement file, OF_EVENTS=0, quest-sync not answered yet): a client event
            # start would otherwise stay unanswered and the player locked. Answer it with start + finish.
            try:
                d = evf.ep.decode_client(op, p)
            except Exception:
                d = None
            if d is not None and (d['kind'] == 'Talk' or d['kind'] in evf.ep.CLIENT_START_KINDS):
                with self.lock:
                    st = evf.unhandled_start_step(d, getattr(self, 'player', 0) or 0, int(getattr(self.a, 'territory', 0) or 0))
                    if d['kind'].startswith('EnterTerritory') and evf.opening_enter_mode() in ('scene40', 'scene0'):
                        # E26-enter known gap: the scene modes need the EventFlow (its return path); before the quest-sync answer has
                        # built it, this 506 gets the arg-only answer. `travel rezone` again once the flow is built.
                        st.notes.append('opening-enter scene mode %s not applied: no event flow yet (arg-only answer)' % evf.opening_enter_mode())
                    self._events_apply(st)
            return
        if self.evflow is None or not self.in_world or self.zoning:
            return
        if op == e3.C_TRIGGER and len(p) >= 2 and self._travel_on() and tfl is not None and struct.unpack_from('<H', p, 0)[0] == tpk.CT_TELEPORT_QUERY:
            return   # E15: CT 202 goes to the travel lane (ACS 203 only after the rules checked attune/gil), not to EventFlow.on_teleport
        with self.lock:
            if qtr is not None and qtr.enabled():  # E26-testplay: trial guard (an empty return of a trial YesNo scene is not a Yes)
                qtr.before_client(self, op, p)
            if rgf is not None and op in rgf.OPS and rgf.on():     # E26-ranges: 434/364 -> rules op only; the safety-net answer below is unchanged
                rgf.on_client(self, op, p)
            if stn is not None and op == e3.C_TRIGGER and stn.carrier_on('select'):   # E27-eobj C7 TEST AID (OF_QUEST_EOBJ_CARRIER=select)
                try:
                    st = stn.on_select(self.evflow, p)
                except Exception as e:
                    st = None
                    self.L('STATION select route error %r (ignored)' % (e,))
                if st is not None:
                    self._events_apply(st)
            try:
                self.evflow.attune_position = getattr(self, "pos", None)
                step = self.evflow.on_client(op, p)
            except Exception:
                import traceback
                self.L('EVENTS client packet %d error %s' % (op, traceback.format_exc().replace('\n', ' | ')))
                return
            if step is not None:
                self._events_apply(step)

    def _events_rules(self, m):
        if self.evflow is None:
            return
        # EventFlow already emits loot packets. Mirror the accepted disguise grant without sending it twice.
        if (m.get('type')=='quest-result' and m.get('questId')==66110 and m.get('op')=='accept'
                and m.get('accepted') and (self.evflow.plans.get(66110) or {}).get('trial')
                and self.inv_mirror is not None):
            loot=(m.get('reward') or {}).get('loot') or {}
            if loot.get('accepted',True):
                # Quest grants carry a placeholder itemLevel=0. Nothing was equipped.
                self.inv_mirror.apply(loot.get('changed',[]))
        step = self.evflow.on_rules(m)
        self._events_apply(step)
        if step.ignored_reply:
            return
        # Only a matched, finished lesson or affirmative re-loan can arm a
        # temporary ride. The host sends the actual mount separately.
        if (m.get('type') == 'quest-result' and m.get('questId') == 68020 and m.get('accepted') is True
                and m.get('op') in ('talk', 'remount') and 68020 in step.finished
                and 68020 in getattr(self.evflow.plans, 'msq_runtime', ())
                and self.evmirror.active.get(68020, {}).get('seq') == 255 and self._ruby_owner(self.rules_player)):
            self._ruby_loan = SimpleNamespace(owner=self.rules_player, ctx=m['ctx'], frame=None,
                                              phase='zone' if m['op'] == 'talk' else 'foot')
        if m.get('type') == 'quest-result' and m.get('op') == 'complete' and m.get('accepted') is True:
            for prop in ('unlock_routes', 'artisan_routes', 'msq_runtime', 'arr_events', 'hw_quests'):
                routes = getattr(self.evflow.plans, prop, None)
                if routes is not None and m.get('questId') in routes:
                    routes.sync_inventory(self.evflow, m)
                    break
        if qtr is not None and qtr.enabled():      # E26-testplay: trial after-step move (after the EventFinish release)
            qtr.after_rules(self, m, step)
        if m.get('type') in ('quest-result', 'quest-update'):
            self._events_spawn()           # quest-gated NPCs that became visible (NPCs that should vanish are not despawned: gap)
        if m.get('type') == 'quest-result' and m.get('completeFlag') and self.link is not None:
            self.link.send(type='quest-sync')      # experience may have raised the level: refresh the mirror (answer resends 398/503/820)
            if ffl is not None and ffl.on('OF_FLIGHT'):
                self.link.send(type='flight-sync')  # E17: a milestone quest may open flight here (answer -> r_flight_state, ACS 165)

    def _events_reset(self):
        self.__dict__.pop('_escort', None)
        self.__dict__.pop('_escort_retired', None)
        self.evflow = None                 # zone change: actors are deleted by the caller; the next after_spawn builds a new flow

    def command(self, cmd, why):
        if e27c is not None and e27c.on_command(self, cmd): return   # E27 wire-crafting TEST AID (craft start <recipe>|complete|cancel|sync; OF_CRAFT=1 only)
        # control file / script: rules commands go to the .NET host; the E3 free-form probes (ac/acs/raw) still work
        if cmd.split()[0] in ('ac', 'acs', 'raw', 'rawop'):
            return super().command(cmd, why)
        if cmd.split()[0] == 'shop' and len(cmd.split()) >= 5 and cmd.split()[1] == 'bbfake' and self.evflow is not None:
            # E20 TEST AID (labelled): put one buy-back line into the flow so the next shop window opens with the 221/222-param form
            # (the 255-capacity EventPlay) without a client sale; zero-input check of the buy-back tab
            w = cmd.split()
            self.evflow.buyback = [dict(shopId=0, item=int(w[2]), qty=int(w[3]), price=int(w[4]), hq=False, cond=30000)]
            self.L('SHOP TESTAID buy-back list %s' % self.evflow.buyback); return
        if cmd.split()[0] == 'glamtest' and e27g.on(): self._inv_send(e27g.testaid_packets(cmd, self.inv_mirror.slots if self.inv_mirror else {}, self.a.char_class, self.L)); return   # E27 c5-sys-glamour TEST AID
        if cmd.split()[0] == 'invtest':
            return self._inv_test(cmd)
        if cmd.split()[:2] == ['event', 'unstick']:     # E28 event-abort-cleanup `cmd` (control file): finish all + the L5 recovery
            if eab is None or not eab.cmd_on():
                self.L('EVENTS abort unstick refused: OF_EVENT_ABORT has no cmd token'); return
            eab.unstick(self, 'control %s' % why); return
        if cmd.split()[0] == 'mountact' and len(cmd.split()) >= 2:
            # E21 TEST AID (labelled, control file only): 'mountact <actionId>' = the decoded 473 type 1 a mount-hotbar press is INFERRED to
            # send (seq 0); runs the same handler, so the reply (Effect / ActorCast / ACS 700) and its animation are seen without a key press
            d = dict(kind='target', type=1, action=int(cmd.split()[1]), seq=0, target=self.player)
            self.L('MOUNTACT TESTAID %r' % cmd)
            if not self._mount_action(e3.C_ACTION, b'', d):
                self.L('MOUNTACT TESTAID %s is not a mount action' % cmd.split()[1])
            return
        if cmd.strip() == 'storeweb' and stw is not None and self._store_on() and stw.enabled('OF_STORE_WEB'):
            # E21 TEST AID (labelled, control file only): the chat `store web` path (overlay toggle with OF_STORE_OVERLAY=1); V2
            self.L('STORE web TESTAID toggle'); return self._store_web_open()
        if cmd.split()[0] in ('webbuy', 'webstate') and stw is not None and stw._SERVER is not None:
            # E21 TEST AID (labelled, control file only): a real loopback HTTP request to our own store web server (same gates as the
            # browser page: Host, token path, Origin, X-Store-Token, JSON confirm) without opening a browser; measurement W3/W4
            threading.Thread(target=self._store_web_testaid, args=(cmd,), daemon=True).start(); return
        if cmd.strip() == 'storepage' and stp is not None and stf is not None and self._store_on() and stp.enabled('OF_STORE_PAGE'):
            # E21 TEST AID (labelled, control file only): the chat route of the 商城 page (HOOKS.md 8.4) without typing; measurement P2
            self.L('STORE TESTAID page open'); return self._store_page_open('test aid chat')
        if cmd.split()[0] == 'store' and stf is not None and self._store_on():
            # E21 TEST AID (labelled, control file only): the owner's chat line `store ...` without typing (buy / mail / balance / open)
            self.L('STORE TESTAID chat %r' % cmd); return self._store_chat(cmd)
        if cmd.split()[0] == 'itemuse' and len(cmd.split()) >= 2 and self.link is not None:
            # E21 TEST AID: 'itemuse <itemId>' = the client's 473 item use of the first bag stack of that item (same item-use message)
            item = int(cmd.split()[1]); c = s = -1
            for (cc, ss), sl in sorted((self.inv_mirror.slots.items() if self.inv_mirror is not None else [])):
                if cc in (0, 1, 2, 3) and int(sl.get('item', 0)) == item:
                    c, s = cc, ss; break
            self.item_use_seq = self.__dict__.get('item_use_seq', 900) + 1
            self.item_uses = getattr(self, 'item_uses', {}); self.item_uses[self.item_use_seq] = dict(item=item, c=c, s=s)
            self.L('ITEM TESTAID use item %d slot (%d,%d) seq %d' % (item, c, s, self.item_use_seq))
            self.link.send(type='item-use', seq=self.item_use_seq, item=item, hq=False, c=c, s=s, ctx=self.inv_alloc.next()); return
        if cmd.split()[0] == 'storect' and stf is not None and len(cmd.split()) >= 3:
            # E21 TEST AID: 'storect <cmd> <p1> [p2 p3 p4]' = a client trigger 119 as the client would send it (minion 102/103, facewear 455,
            # 0xF100 try-on press) through the same _store_client path; measures the server answer packets with zero input
            w = [int(x, 0) for x in cmd.split()[1:]] + [0, 0, 0]
            pl = bytearray(0x20); struct.pack_into('<H', pl, 0, w[0]); struct.pack_into('<IIII', pl, 4, w[1], w[2], w[3], w[4])
            self.L('STORE TESTAID trigger %s -> consumed=%s' % (w[:5], self._store_client(e3.C_TRIGGER, bytes(pl)))); return
        if cmd.split()[0] == 'director' and self._duty_on():     # E20 TEST AID: director init|vars|commence|complete2|complete3|wipe|...
            return self._director_test(cmd)
        if cmd.split()[0] == 'gauge':      # E19 TEST AID: 'gauge <hex payload>' sends a raw 987 and mutes r_gauge; 'gauge off' unmutes
            arg = cmd.split()[1] if len(cmd.split()) > 1 else ''
            if arg == 'off':
                self.gauge_raw_mute = False; self.gauge_key = None; self.L('GAUGE TESTAID raw off'); return
            try:
                payload = bytes.fromhex(arg)
            except ValueError:
                self.L('GAUGE TESTAID bad hex %r' % arg); return
            self.gauge_raw_mute = True
            self.c.ipc(gp.PKT_ACTOR_GAUGE, payload.ljust(16, bytes(1))[:16])
            self.L('GAUGE TESTAID raw %s (r_gauge muted)' % payload.hex()); return
        if cmd.split()[0] == 'status' and len(cmd.split()) >= 3:     # E19 TEST AID: 'status <id> <secs>' front-held player status
            sid, secs = int(cmd.split()[1]), float(cmd.split()[2])
            self.front_status = self.__dict__.get('front_status', {})
            self.front_status[sid] = dict(status=sid, param=0, until=time.time() + secs)
            self._player_status(force=True); self.L('STATUS TESTAID %d for %.0f s' % (sid, secs)); return
        if cmd.split()[0] == 'weather':
            # E19 TEST AID (labelled, control file only; a live batch cannot wait up to 1400 s for a boundary): 'weather <id> [seconds]' sends one
            # WeatherChange 233 with that weather; 'weather now' re-sends the computed weather of this territory now (forced)
            w = cmd.split()
            if len(w) >= 2 and w[1] == 'now':
                self._weather_send_if_changed('TESTAID weather now', force=True); return
            try:
                wid = int(w[1], 0); secs = float(w[2]) if len(w) >= 3 else wf.TRANSITION_S
            except (IndexError, ValueError):
                self.L('WEATHER TESTAID usage: weather <id> [seconds] | weather now: %r' % cmd); return
            self.c.ipc('WeatherChange', wf.p_weather_change(wid, secs), opcode=wf.OP_WEATHER_CHANGE)
            self.weather_sent = (int(self.a.territory), wid)
            self.L('WEATHER TESTAID 233 weather %d transition %.1f s' % (wid, secs)); return
        if cmd.split()[0] in ('questop', 'questgrant'):
            return self._quest_test(cmd)
        if cmd.split()[0] in ('flight', 'dive') and ffl is not None and (ffl.on('OF_FLIGHT') or ffl.on('OF_DIVE') or ffl.on('OF_PILLION')):
            return self._flight_test(cmd)
        if cmd.split()[0] == 'travel' and len(cmd.split()) >= 2 and cmd.split()[1] in ('teleport', 'mount', 'dismount', 'seat', 'alight', 'state', 'walkto', 'aethernet', 'evpair', 'cond', 'evmenu', 'evfinish', 'evscene', 'evtalk', 'evreturn', 'setpos', 'evopen', 'openmode', 'rezone', 'refusezone'):
            return self._travel_test(cmd)
        if spr is not None and spr.on() and cmd.split()[0] == 'scenetest':     # E26-testplay TEST AID (OF_SCENE_PROBE=1)
            return spr.command(self, cmd, why)
        self.L('CMD %s (%s) -> rules' % (cmd, why))
        if self.link:
            self.link.send(type='command', name=cmd)

    # ---- travel lane (E14 merge of work/lane-travel; travel_flow.py builds the packets; rules side TravelHost.cs)
    def _travel_on(self):
        return tfl is not None and self.link is not None and os.environ.get('OF_TRAVEL', '1') != '0'

    def _tsteps(self, steps, why):
        for s in steps:
            self.c.ipc(s.name, s.payload, opcode=s.opcode, src=s.src)
        self.L('TRAVEL %s: sent %s' % (why, [(s.name, s.opcode, len(s.payload), s.payload.hex() if len(s.payload) <= 32 else '', None if s.src is None else '%#x' % s.src)
                                             for s in steps]))

    def _travel_op(self, op, why, meta=None, **kw):
        tr = self.__dict__.setdefault('travel_ctx', {})
        ctx = self.inv_alloc.next()
        tr[ctx] = dict(op=op, why=why, **(meta or {}))
        self.L('TRAVEL -> rules travel-op %s ctx %#x %s (%s)' % (op, ctx, kw, why))
        self.link.send(type='travel-op', ctx=ctx, op=op, **kw)
        return ctx

    def _travel_trigger(self, p):
        """Client 119: CT 202 teleport query (only when the events flow does not answer it), 204 cancel, 101 dismount, 608/609/616."""
        if not self._travel_on() or not self.in_world or self.zoning or len(p) < 2:
            return
        cmd = struct.unpack_from('<H', p, 0)[0]
        if self._column_profile() and cmd in (tfl.CT_BEGIN_SWIMMING, tfl.CT_END_SWIMMING) and len(p) < 32:
            return
        m = tfl.client_message(tpk.C_CLIENT_TRIGGER, p)
        if m is None:
            return
        if m['op'] == 'water' and self._column_profile():
            self._column_request(m['mode'])
            return
        if m['op'] == 'teleport-cancel' and self.__dict__.get('travel_cast') is not None:
            self.travel_cast_cancel('client CT %d' % cmd)       # E16: the client ended its own cast; no ACS 700 needed
            return
        if m['op'] == 'teleport-cancel' and self.__dict__.get('travel_tp_timer') is not None:
            # E14 (e14-t2, MEASURED): after a server-initiated ACS 203 code 0 the client answered CT 204 15 ms later, i.e. its own
            # UseAction(1,5) failed (no teleport started from its own map/teleport window). TESTAID only: commit server-side now.
            self.travel_tp_timer.cancel(); self.travel_tp_timer = None
            # (e14-t3: the query is still pending because this 204 is not forwarded, so a re-query is refused 'teleport-in-progress')
            self.L('TRAVEL TESTAID: client CT 204 after the server-initiated ACS 203 (its UseAction(1,5) failed: 「該技能還沒有學會。」 in '
                   'e14-t2 frame 17); server-side commit of the pending query')
            self._travel_op('teleport-commit', 'TESTAID server-side commit after CT 204 (no client cast)', {}, startedCast=False)
            return
        meta = {}
        if m['op'] == 'teleport-query':
            meta = dict(reply=True, aeth=m['aetheryte']); self.travel_query_aeth = m['aetheryte']
        if m['op'] == 'dismount':
            meta = dict(seq=m['seq'])
        kw = {k: v for k, v in m.items() if k not in ('type', 'ctx', 'op')}
        self._travel_op(m['op'], 'client CT %d' % cmd, meta, **kw)

    def _travel_action(self, op, p):
        """Client 473 for teleport (type 1 id 5), return (id 6) or a mount (type 13): taken out of the combat path. The rules commit after the
        client's own cast (5 s teleport/return, 1 s mount: Action sheet Cast100ms, MEASURED); True when handled here."""
        if not self._travel_on() or op != tpk.C_ACTION_REQUEST:
            return False
        try:
            d = tpk.decode_action_request(p)
        except Exception:
            return False
        kind = tpk.classify_action_request(d)
        if kind not in ('teleport', 'return', 'mount'):
            return False
        self.L('TRAVEL client 473 %s %s' % (kind, d))
        tq = self.__dict__.get('travel_tp_timer')
        if tq is not None:
            tq.cancel(); self.travel_tp_timer = None; self.L('TRAVEL TESTAID teleport fallback cancelled: the client sent its own 473')
        if kind in ('teleport', 'return'):
            # E16: the 5 s commit timer is kept (with a generation token) so a cast cancel / interruption can stop it (travel_cast_cancel)
            gen = self.__dict__.get('travel_cast_gen', 0) + 1; self.travel_cast_gen = gen
            if kind == 'teleport':
                args = ('teleport-commit', 'client 473 teleport + %.1f s cast' % tfl.CAST_TELEPORT_S,
                        dict(aeth=self.__dict__.get('travel_query_aeth', 0)), dict(startedCast=True, seq=d['seq']), gen)
            else:
                args = ('return', 'client 473 return', {}, dict(commit=True, seq=d['seq']), gen)
            tm = threading.Timer(tfl.CAST_TELEPORT_S, self._travel_later, args=args)
            self.travel_cast = dict(kind=kind, gen=gen, timer=tm, seq=d['seq'], action=d['id'], pos=tuple(getattr(self, 'pos', None) or (0.0, 0.0, 0.0)),
                                    t=time.time())
            tm.start()
        else:
            threading.Timer(tfl.CAST_MOUNT_S, self._travel_later, args=('mount', 'client 473 mount', dict(seq=d['seq']), dict(mount=d['id'], seq=d['seq']))).start()
        return True

    def _travel_later(self, op, why, meta, kw, gen=None):
        if self.link is None or self.link.conn is not self:
            return
        if gen is not None:
            tc = self.__dict__.get('travel_cast')
            if tc is None or tc['gen'] != gen:
                self.L('TRAVEL %s commit skipped: the cast was cancelled (gen %s)' % (op, gen)); return
            self.travel_cast = None
        self._travel_op(op, why, meta, **kw)

    # E16 teleport/return cast cancel (implementation_choice + INFERRED triggers; what the client sends when its own teleport cast is
    # interrupted is NOT measured: no e14/e15 run moved during a cast, measurement T1 in docs E16). Entry point for every trigger:
    #   - client CT 204 (teleport cancel, MEASURED opcode use in e14-t2) while a cast is pending
    #   - the client's own position moving more than OF_TP_MOVE_CANCEL_M (default 1.0 m; 0 = off) from the cast start (INFERRED: movement
    #     interrupts a cast in the client)
    #   - a zone change during the cast
    TP_MOVE_CANCEL_M = 1.0

    def travel_cast_cancel(self, why, end_client_cast=False, tell_rules=True):
        tc = self.__dict__.get('travel_cast')
        if tc is None:
            return False
        self.travel_cast = None
        tc['timer'].cancel()
        self.L('TRAVEL %s cast cancelled (%s): server %.1f s commit stopped' % (tc['kind'], why, tfl.CAST_TELEPORT_S))
        if end_client_cast:
            self.c.ipc('ActorControlSelf', e3.p_acs(700, 0, 1, tc['action'], 0, 0, int(tc['seq'] or 0)))
        if tell_rules and tc['kind'] == 'teleport' and self.link is not None:
            self._travel_op('teleport-cancel', 'cast cancelled: ' + why, {})
        return True

    def _travel_cast_moved(self, pos):
        tc = self.__dict__.get('travel_cast')
        if tc is None or not pos:
            return
        lim = float(os.environ.get('OF_TP_MOVE_CANCEL_M', self.TP_MOVE_CANCEL_M))
        if lim <= 0:
            return
        d = ((pos[0] - tc['pos'][0]) ** 2 + (pos[2] - tc['pos'][2]) ** 2) ** 0.5
        if d > lim:
            self.travel_cast_cancel('client moved %.2f m during the cast' % d, end_client_cast=True)

    # ---- E17 flight / dive / pillion. Every entry point returns at once unless flight_front.on(OF_FLIGHT / OF_DIVE / OF_PILLION) (read at call time;
    # E19: OF_FLIGHT default ON, OF_FLIGHT=0 = off; dive / pillion opt-in). Packet layouts and evidence tags: flight_front.py, work/lane-flight/findings.md. State lives in self.__dict__ so the
    # object.__new__ test harness and older connections need no new __init__ fields.
    def _set_held(self, bit, value, why):
        """Set/clear one server-held condition bit (47/50/51) and send one 792 when it changed."""
        old = dict(self.__dict__.get('cond_held') or {})
        new = ffl.set_held(old, bit, value)
        if new != old:
            self.cond_held = new
            self._conditions_release(why, hold_update=True)

    def _flight_complete_list(self, payload):
        fs = self.__dict__.get('flight_state') or {}
        quests = list(fs.get('flyQuests') or [])           # the rules send them only when a zone is open
        if not quests and ffl.test_zones():
            quests = ffl.fly_quests()                      # TEST AID zones: the flight-e17.json fly quests (66060)
        if not quests:
            return payload
        self.L('FLIGHT 503: MountFlyingCondition quests %s marked complete in the packet only (adaptation b)' % quests)
        return ffl.patch_complete_list(payload, quests)

    # ---- E19 world tasks 3/4: client unlock gates (level_packets.unlock_gates: TC Trait.Quest, MountSpeed; client check 0xa4c340 MEASURED-STATIC)
    ACS_UNLOCK_LINK = 41          # ACS 41 {link, 1} -> UnlockLinks bit (0xa4c290, MEASURED-STATIC lane-quest-wire section 3)

    def _patch_503(self, payload):
        """Every QuestCompleteList the client gets passes here (r_quest_state and _events_apply): packet only, the quest mirror and the save never
        change. E17 fly quests (OF_FLIGHT, adaptation b); E19 trait quests of the character's job at its level (改編, OF_TRAIT_QUESTS=0 = off)."""
        if ffl is not None and ffl.on('OF_FLIGHT'):
            payload = self._flight_complete_list(payload)
        tq = self.__dict__.get('trait_quests') or []
        if tq and os.environ.get('OF_TRAIT_QUESTS', '1') != '0':
            import event_packets as ep
            b = bytearray(payload)
            for q in tq:
                if 0 <= q - 0x10000 < ep.COMPLETE_BYTES * 8:
                    ep.set_bit(b, q - 0x10000)
            payload = bytes(b)
            self.L('TRAITS 503: Trait.Quest %s marked complete in the packet only (改編: granted by level %s)' % (tq, self.__dict__.get('trait_level')))
        return payload

    def _world_gates(self, m):
        """After every quest-state (zone-in sync, quest-grant, the refresh after a quest completion or level-up):
          - traits (default on, 改編): Trait.Quest (>= 0x10000) of the ClassJob and its base class with Trait.Level <= level -> self.trait_quests,
            set in every 503 by _patch_503. The TC sheet has no Trait.Quest below 0x10000 (no UnlockLink branch needed).
          - mount speed UnlockLink (default on, 改編 'link follows quest'; OF_MOUNT_SPEED_LINK=0 = off): the rules track no UnlockLinks (riding-map style
            items are not modelled), so a MountSpeed row's UnlockLink is granted by ACS 41 when its quest is really complete (the quest bit itself is
            already in the real 503). Only rows whose quest column is a quest (>= 0x10000).
          - ACS 928 mount speed (OPT-IN OF_MOUNT_SPEED=<m/s>, REF value: Sapphire 'retail sends 12 for star 1, 15 for star 2'; never the sheet
            column 2, which is not a speed): the value when the current territory's row is met, else 0, sent when it changes (PlayerSetup reset it to 0)."""
        self.quest_states = self.__dict__.get('quest_states', 0) + 1
        completed = {int(q) for q in m.get('completed') or []}
        # TC 66538 rewards emote 59 (UnlockLink 23). Rebuild on each new connection
        # from the completed list; an active lookout alone never grants the salute.
        if (66538 in completed and qtr is not None and qtr.enabled()
                and 66538 in qtr.ids() and 23 not in self.__dict__.setdefault('links_sent', set())):
            self.c.ipc('ActorControlSelf', e3.p_acs(self.ACS_UNLOCK_LINK, 23, 1))
            self.links_sent.add(23)
            self.L('TRIAL 66538 imperial salute 59 UnlockLink 23')
        zs = getattr(self.c, 'zs', None)
        level = int(m.get('level') or (zs.chara.get('level', 1) if zs is not None else 1) or 1)
        cls = int(getattr(self.a, 'char_class', 0) or 0)
        try:
            gates = lp.unlock_gates()
        except (OSError, ValueError) as e:
            self.L('GATES data/original-client/travel/unlock-gates.json unavailable: %r' % e); return
        if os.environ.get('OF_TRAIT_QUESTS', '1') != '0':
            try:
                job = int(m.get('jobId') or 0)        # the rules' selected ClassJob (quest-state jobId, int as QuestMirror reads it)
            except (TypeError, ValueError):
                job = 0
            self.trait_level = level; self.trait_classes = sorted({c for c in (cls, BASE_CLASS.get(cls, 0), job, BASE_CLASS.get(job, 0)) if c})
            self.trait_quests = lp.trait_quests(self.trait_classes, level, gates)
        links = set()
        if os.environ.get('OF_MOUNT_SPEED_LINK', '1') != '0':
            links = {r['link'] for r in gates['mountSpeed'].values() if r['link'] and r['quest'] >= 0x10000 and r['quest'] in completed}
            sent = self.__dict__.setdefault('links_sent', set())
            for link in sorted(links - sent):
                self.c.ipc('ActorControlSelf', e3.p_acs(self.ACS_UNLOCK_LINK, link, 1))
                sent.add(link)
                self.L('MOUNTSPEED ACS 41 UnlockLink %d (改編: its MountSpeed quest is complete in the rules)' % link)
        terr = int(getattr(self.a, 'territory', 0) or 0)
        g = lp.mount_speed_gate(terr, gates)
        met = bool(g) and g['quest'] >= 0x10000 and g['quest'] in completed and (not g['link'] or g['link'] in links)
        if g:
            self.L('MOUNTSPEED territory %d row %d quest %d %s (in the real 503: %s) link %d %s -> tier %s' % (
                terr, g['row'], g['quest'], 'complete' if g['quest'] in completed else 'not complete', g['quest'] in completed, g['link'],
                'granted' if g['link'] in links else 'not granted', 'MET' if met else 'not met'))
        spd = os.environ.get('OF_MOUNT_SPEED', '')
        if spd.isdigit():
            value = int(spd) if met else 0
            if value != self.__dict__.get('mount_speed_sent'):
                self.mount_speed_sent = value
                self._tsteps(tfl.mount_speed_steps(value), 'MOUNTSPEED ACS 928 {%d} territory %d (OF_MOUNT_SPEED, REF value)' % (value, terr))

    def _refresh_class_info(self, why, synced=None):
        """E19 world task 4: after a mid-session quest-state (quest-grant, quest completion, level-up refresh) UpdateClassInfo 126 makes the client
        re-evaluate level-gated actions and traits (0x9e7810 / 0xa50f70, lane-quest-wire section 4). The EXP is the client's own last value
        (self.client_exp from r_level; the login UpdateClassInfo sent 0), never a fresh 0 over a known value."""
        zs = getattr(self.c, 'zs', None)
        cls = int(getattr(self.a, 'char_class', 0) or 0); lvl = int((zs.chara.get('level', 1) if zs is not None else 0) or self.__dict__.get('trait_level') or 1)
        ce = self.__dict__.get('client_exp')
        exp = ce[1] if ce and ce[0] == lvl else 0
        if synced is None:
            synced = self.__dict__.get('level_synced') or None      # keep a duty sync across mid-duty refreshes
        self.c.ipc(lp.PKT_UPDATE_CLASS_INFO, lp.update_class_info(cls, lvl, exp, synced=synced))
        self.L('CLASSINFO UpdateClassInfo resent class %d Lv%d exp %d synced %s (%s)' % (cls, lvl, exp, synced, why))

    def r_flight_state(self, m):
        """E17 OF_FLIGHT=1: the rules' flight state (after a milestone quest or unlock-flight). The current zone opening or closing mid-zone is
        sent as ACS 165 {1|0} (MEASURED-STATIC 0x9e46a0; the next InitZone recomputes the flag anyway) and the 503 is refreshed (quest-sync)."""
        if ffl is None or not ffl.on('OF_FLIGHT'):
            return
        self.flight_state = m
        was = self.__dict__.get('flight_open_now', False)
        now = ffl.flight_open(m, int(self.a.territory), duty=self.__dict__.get('in_duty_zone', False))
        self.L('FLIGHT state territory %s open-here %s (was %s) zones %s sets %s flyQuests %s added %s%s' % (
            self.a.territory, now, was, m.get('zones'), m.get('sets'), m.get('flyQuests'), m.get('added'), (' error %s' % m['error']) if m.get('error') else ''))
        if now != was:
            self.flight_open_now = now
            self.c.ipc('ActorControlSelf', ffl.acs_can_fly(now))
            self.L('FLIGHT ACS 165 {%d} sent (mid-zone %s)' % (1 if now else 0, 'unlock' if now else 'lock'))
            if now and self.link is not None:
                self.link.send(type='quest-sync')       # the answer resends 503 with the fly quests (_events_apply)

    def _ruby_owner(self, owner):
        return (ffl is not None and ffl.on('OF_DIVE') and self._travel_on() and self.link.conn is self
                and not getattr(self.link, 'closed', False) and not self.__dict__.get('in_duty_zone')
                and self.a.territory == 613 and owner and self.rules_player == owner
                and (getattr(self.link, 'entered', None) or {}).get('characterId', owner) == owner)

    def _ruby_mount(self, m):
        loan = self.__dict__.get('_ruby_loan')
        if not loan or loan.phase == 'zone':
            return
        if not self._ruby_owner(loan.owner) or self.evmirror.active.get(68020, {}).get('seq') != 255:
            del self._ruby_loan
            return
        dive = loan.phase != 'foot'
        if (m.get('type') != 'travel-result' or m.get('op') != 'mount' or m.get('accepted') is not True
                or m.get('waterMode') != 'loan' or m.get('waterState') != ('dive' if dive else 'foot')
                or m.get('diving') is not dive or m.get('characterId') != loan.owner
                or any(type(m.get(k)) is not int or m[k] != value for k, value in
                       (('ctx', loan.ctx), ('territory', 613), ('mounted', 118), ('order', -1), ('unlockedMount', 0)))):
            return
        if loan.phase == 'loading':
            loan.frame = dict(m)
            return
        if self.zoning or not self.in_world:
            return
        # The context belongs to quest-op. Never consume an ordinary travel
        # request with the same number, unlock a mount, or auto-seat a party.
        del self._ruby_loan
        if dive:
            self.c.ipc('ActorControlSelf', ffl.fp.acs_unlock_link(ffl.fp.UNLOCK_LINK_DIVE, True))
        self.ride_mount = 118
        self._tsteps(tfl.mount_steps(118, self.player), 'Ruby Sea quest loan')
        self._column_conditions(m['waterState'])

    # The two column maps project every water transition on the host. Older
    # water replies carry town coordinates and lack waterMode / waterState.
    def _column_profile(self):
        return (ffl is not None and ffl.on('OF_DIVE') and
                getattr(getattr(self, 'a', None), 'territory', None) in (813, 957))

    def _column_active(self, owner, territory):
        return (self._column_profile() and self._travel_on() and self.link.conn is self
                and not getattr(self.link, 'closed', False) and self.in_world and not self.zoning
                and not self.__dict__.get('in_duty_zone') and self.__dict__.get('ready_sent')
                and owner and owner == self.rules_player and territory == self.a.territory
                and (getattr(self.link, 'entered', None) or {}).get('characterId', owner) == owner)

    def _column_clear(self):
        pending = self.__dict__.pop('_column_pending', None)
        if pending is not None:
            pending.timer.cancel()
            self.travel_ctx.pop(pending.ctx, None)

    def _column_conditions(self, state):
        # Apply the field's single movement state together, preserving other held bits.
        old = self.__dict__.get('cond_held') or {}
        held = ffl.set_held(old, ffl.COND_SWIMMING, state == 'swim')
        held = ffl.set_held(held, ffl.COND_DIVING, state == 'dive')
        if held != old:
            self.cond_held = held
            self._conditions_release('field water ' + state, hold_update=True)

    def _column_request(self, mode):
        with self.lock:
            owner = self.__dict__.get('rules_player')
            if not self._column_active(owner, self.a.territory):
                self.L('WATER %s unavailable: no ready field link' % mode)
                return
            previous = self.__dict__.get('_column_pending')
            if previous is not None:
                if previous.target is None or previous.mode == mode:
                    return  # no overlapping requests or repeats during a transition
                self._column_clear()
            ctx = self._travel_op('water', 'field ' + mode, mode=mode)
            req = SimpleNamespace(ctx=ctx, mode=mode, owner=owner, territory=self.a.territory, target=None)
            req.timer = threading.Timer(ffl.DIVE_SAFETY_S, self._column_timeout, args=(req,))
            req.timer.daemon = True
            self._column_pending = req
            req.timer.start()

    def _column_release(self, req, why):
        self._column_clear()
        self.L('WATER %s: %s' % (req.mode, why))
        # A denied surface (or lost response) never implies a dry character.
        # End only the fade. Do not warp to a client-supplied origin or clear bits.
        if req.mode in ('dive', 'surface') and self._column_active(req.owner, req.territory):
            self.c.ipc('ActorControlSelf', tpk.acs_zone_in(1, 0, 0, 0), opcode=tpk.S_ACTOR_CONTROL_SELF)
            self._conditions_release('field water release', hold_update=True)

    def _column_timeout(self, req):
        with self.lock:
            if self.__dict__.get('_column_pending') is req:
                self._column_release(req, 'no host result' if req.target is None else 'client did not settle')

    @staticmethod
    def _column_coordinates(m):
        return all(type(m.get(k)) in (int, float) and abs(m[k]) < 10000 and math.isfinite(m[k])
                   for k in ('x', 'y', 'z', 'rot'))

    def _column_result(self, m):
        req = self.__dict__.get('_column_pending')
        if req is None or req.target is not None or type(m.get('ctx')) is not int or m['ctx'] != req.ctx:
            return
        if not self._column_active(req.owner, req.territory):
            self._column_clear()
            return
        if m.get('accepted') is not True:
            self._column_release(req, 'refused: %s' % m.get('reason'))
            return
        state = {'swim': 'swim', 'shore': 'foot', 'dive': 'dive', 'surface': 'swim'}[req.mode]
        if (m.get('type') != 'travel-result' or m.get('waterMode') != req.mode or m.get('waterState') != state
                or m.get('territory') != req.territory or m.get('characterId') != req.owner
                or m.get('diving') is not (state == 'dive') or m.get('flying') is not False
                or m.get('mounted') != 0 or not self._column_coordinates(m)):
            self._column_release(req, 'unconfirmed field position or mode')
            return
        self.travel_ctx.pop(req.ctx, None)
        # The ready fallback can precede FinishZoning. A more recent host
        # transition supersedes the movement announced in that zone frame.
        self.__dict__.pop('_column_entry', None)
        req.target = (m['x'], m['y'], m['z'])
        self.flying = False
        self.ride_mount = 0
        self.c.zs.chara['rot'] = m['rot']
        if m.get('released') and os.environ.get(e27mm.SWITCH) == '1':
            steps = e27mm.water_result_steps(m, self.player, self._travel_actor_ids(),
                                            self.__dict__.setdefault('pillion_seats', {}),
                                            ffl if ffl.on('OF_PILLION') else None)
            if steps:
                self._tsteps(steps, e27mm.describe(m))
        if req.mode in ('swim', 'shore'):
            self._column_clear()
            self.r_warp(m)
        else:
            # Keep the E17 packet builders; only the field chooses the destination.
            self.pos = self.c.zs.chara['pos'] = req.target
            self.rot = m['rot']
            if req.mode == 'dive':
                steps = ffl.dive_reply(req.territory, dict(rot=self.rot, target=req.target))
            else:
                steps = ffl.surface_reply(req.territory, dict(pos=req.target, p=[e3.quant_rot(self.rot)]))
            for name, op, payload in steps:
                self.c.ipc(name, payload, opcode=op)
        self._column_conditions(state)
        self.L('WATER %s confirmed by field at %s' % (req.mode, req.target))

    def _e17_zone_change(self, m, iz):
        """Called by zone_change before the InitZone goes out: the zone change lands everything (held bits, seats, dive) and, with OF_FLIGHT=1,
        recomputes InitZone flag 0x10 for the destination (never for a duty instance: m['_initZone'])."""
        self.cond_held = {}; self.pillion_seats = {}; self.flying = False
        loan = self.__dict__.pop('_ruby_loan', None)
        if (loan and loan.phase == 'zone' and m.get('type') == 'zone' and not m.get('_initZone')
                and m.get('characterId') == loan.owner and m.get('territory') == 613 and self._ruby_owner(loan.owner)):
            loan.phase = 'loading'
            self._ruby_loan = loan
        self._column_clear()
        self.__dict__.pop('_column_entry', None)
        if (self._column_profile() and m.get('type') == 'zone' and not m.get('_initZone')
                and m.get('waterMode') == 'zone' and m.get('waterState') in ('dive', 'swim')
                and m.get('characterId') and m['characterId'] == self.rules_player
                and m.get('territory') == self.a.territory and self._column_coordinates(m)):
            self._column_entry = (m['characterId'], m['territory'], m['waterState'])
        d = self.__dict__.pop('dive', None)
        if d is not None:
            self.L('DIVE pending %s dropped by the zone change' % d.get('kind'))
        self.in_duty_zone = bool(m.get('_initZone'))
        if ffl is None or not ffl.on('OF_FLIGHT'):
            return iz
        now = ffl.flight_open(self.__dict__.get('flight_state'), int(m['territory']), duty=self.in_duty_zone)
        self.flight_open_now = now
        if now:
            iz = ffl.initzone_with_flight(iz, True)
        self.L('FLIGHT InitZone %d flag 0x10 %s%s' % (m['territory'], 'SET' if now else 'clear', ' (duty instance)' if self.in_duty_zone else ''))
        return iz

    def _e17_client(self, op, p):
        if ffl is None or not self.in_world or self.zoning:
            return
        fl, dv = ffl.on('OF_FLIGHT'), ffl.on('OF_DIVE')
        if not (fl or dv):
            return
        if fl and op == e3.C_TRIGGER and len(p) >= 2 and struct.unpack_from('<H', p, 0)[0] == ffl.CT_START_FLYING:
            # CT 616 at take-off (MEASURED-STATIC send 0x1722280); the travel lane already turned it into travel-op fly. No reply is known.
            self.flying = True
            self.L('FLIGHT client CT 616 take-off: %s (passengers %s)' % (p[:16].hex(), self.__dict__.get('pillion_seats')))
            if self.__dict__.get('pillion_seats'):
                self._set_held(ffl.COND_IN_FLIGHT, True, 'InFlight for pillion passengers (CT 616)')
        if dv and op == ffl.C_DIVE and len(p) >= 28:
            self._dive_request('dive', fp_decode=ffl.fp.decode_dive(p), raw=p)
        elif dv and op == ffl.C_WORLD_INTERACTION and len(p) >= 32 and struct.unpack_from('<I', p, 0)[0] == ffl.WI_SURFACE:
            self._dive_request('surface', fp_decode=ffl.fp.decode_world_interaction(p), raw=p)
        req = self.__dict__.get('_column_pending')
        if req is not None and req.target is not None and op in (e3.C_POS, e3.C_POS_INSTANCE):
            pos = e3.decode_position(op, p)
            if pos and math.dist(pos['pos'], req.target) <= ffl.DIVE_SETTLE_M:
                with self.lock:
                    if self.__dict__.get('_column_pending') is req:
                        self._column_clear()
        if dv and self.__dict__.get('dive') and op in (e3.C_POS, e3.C_POS_INSTANCE):
            d = self.dive; pos = e3.decode_position(op, p)
            if pos and d.get('replied') and not d.get('settled') and math.dist(pos['pos'], d['target']) <= ffl.DIVE_SETTLE_M:
                d['settled'] = True
                self.L('DIVE %s settled: client at %s (target %s)' % (d['kind'], tuple(round(v, 1) for v in pos['pos']), d['target']))

    def _dive_request(self, kind, fp_decode, raw):
        """OF_DIVE=1: client 599 (dive) / 220 0x25f (surface). The rules decide (travel-op water, dive from flight allowed); the reply is sent on
        acceptance. A 5 s safety timer is armed NOW, so no answer, a refusal or an unverified reply never leaves the character in a transition."""
        if self._column_profile():
            self._column_request(kind)
            return
        gen = self.__dict__.get('dive_gen', 0) + 1; self.dive_gen = gen
        if kind == 'dive':
            d = dict(kind=kind, gen=gen, rot=fp_decode['rot'], target=tuple(fp_decode['target']), origin=tuple(fp_decode['origin']), replied=False, settled=False, w=None)
        else:
            here = tuple(getattr(self, 'pos', None) or fp_decode['pos'])
            d = dict(kind=kind, gen=gen, rot=ffl.rot_from_u16(fp_decode['p'][0] & 0xFFFF), target=tuple(fp_decode['pos']), origin=here, replied=False, settled=False, w=fp_decode)
        self.dive = d
        self.L('DIVE client %s %s (%s) gen %d: rot %.3f target %s origin %s' % (599 if kind == 'dive' else 220, kind, raw[:32].hex(), gen, d['rot'], d['target'], d['origin']))
        t = threading.Timer(ffl.DIVE_SAFETY_S, self._dive_timeout, args=(gen,)); t.daemon = True; t.start()
        if self._travel_on():
            mode = 'dive' if kind == 'dive' else 'surface'
            self._travel_op('water', 'client %s' % kind, dict(dive=gen), mode=mode, diveAllowed=True, fromFlight=bool(self.__dict__.get('flying')))
        else:
            self._dive_answer(dict(op='water', accepted=True, reason='no travel lane: reply without rules'), dict(dive=gen))

    def _dive_answer(self, m, meta):
        d = self.__dict__.get('dive')
        if d is None or d['gen'] != meta.get('dive') or not ffl.on('OF_DIVE'):
            self.L('DIVE answer for an old request ignored: %s' % m); return
        if not m.get('accepted'):
            self.L('DIVE %s refused by the rules: %s' % (d['kind'], m.get('reason')))
            self._dive_release('refused: %s' % m.get('reason')); return
        t = int(self.a.territory)
        pk = ffl.dive_reply(t, dict(rot=d['rot'], target=d['target'])) if d['kind'] == 'dive' else ffl.surface_reply(t, d['w'])
        for name, op, payload in pk:
            self.c.ipc(name, payload, opcode=op)
        d['replied'] = True
        if d['kind'] == 'dive':
            self.flying = False
        self.L('DIVE %s reply UNVERIFIED (REF layout): %s' % (d['kind'], [(n, o, pl.hex()) for n, o, pl in pk]))
        self._set_held(ffl.COND_DIVING, d['kind'] == 'dive', 'Diving %s' % ('set' if d['kind'] == 'dive' else 'cleared'))

    def _dive_timeout(self, gen):
        with self.lock:
            d = self.__dict__.get('dive')
            if d is None or d['gen'] != gen or not self.in_world or self.zoning:
                return
            if d.get('settled'):
                self.L('DIVE %s gen %d: client reported the target position; no release needed' % (d['kind'], gen))
                self.dive = None
                return
            self._dive_release('no client position at the target within %.0f s' % ffl.DIVE_SAFETY_S)

    def _dive_release(self, why):
        """INFERRED safety release: back to the origin (937 warp 0), ACS 200 fade-in, Diving cleared, one 792."""
        d = self.__dict__.get('dive') or {}
        self.dive = None
        for name, op, payload in ffl.safety_release(d.get('origin') or tuple(getattr(self, 'pos', (0.0, 0.0, 0.0))), d.get('rot', 0.0)):
            self.c.ipc(name, payload, opcode=op)
        held = dict(self.__dict__.get('cond_held') or {})
        self.cond_held = ffl.set_held(held, ffl.COND_DIVING, False)
        self._conditions_release('DIVE safety release (%s)' % why, hold_update=True)
        self.L('DIVE safety release %s: %s' % (d.get('kind'), why))

    def _e17_after_result(self, op, m):
        """Held InFlight for pillion passengers: set when a companion boards while flying; cleared when the owner dismounts / leaves by travel or no
        passenger is left. Landing has no known packet (gap): the bit stays until one of these."""
        if not self.__dict__.get('cond_held') and not ffl.on('OF_PILLION') and not ffl.on('OF_FLIGHT'):
            return
        if op == 'mount' and m.get('accepted') and ffl.on('OF_PILLION'):
            ids = [x for x in self.party_ids if x in self.actors]
            if ids and self._travel_on():
                self._travel_op('seat', 'OF_PILLION auto-seat after mount (party order)', {}, companions=ids)
            return
        ends = op in ('dismount', 'force-dismount', 'teleport-commit', 'zone-line', 'return', 'aethernet') and (m.get('accepted') or op == 'force-dismount')
        if ends:
            self.flying = False
        if ends or not self.__dict__.get('pillion_seats'):
            if (self.__dict__.get('cond_held') or {}).get(ffl.COND_IN_FLIGHT[0], 0) & ffl.COND_IN_FLIGHT[1]:
                self._set_held(ffl.COND_IN_FLIGHT, False, 'InFlight cleared (%s)' % op)
        elif op == 'seat' and self.__dict__.get('flying') and ffl.on('OF_FLIGHT'):
            self._set_held(ffl.COND_IN_FLIGHT, True, 'InFlight for pillion passengers (boarded while flying)')

    def _flight_test(self, cmd):
        """E17 TEST AIDS (labelled, control file only, never acceptance play; only with OF_FLIGHT/OF_DIVE/OF_PILLION=1):
          flight canfly 0|1           ACS 165 {p1} (measurement 2: PlayerState+0x5e9 toggles)
          flight current [row] [set]  ACS 164 {row, 1, set<<24, 1} (measurement 3; default 2818308 / set 19)
          flight state                flight-sync to the rules (answer logged; ACS 165 if this zone changed)
          flight cond47 0|1           hold / release Condition 47 InFlight in 792
          dive unlock                 ACS 41 {340, 1} (measurement 7: UnlockLink 340)"""
        w = cmd.split()
        self.L('FLIGHT TESTAID %s' % cmd)
        if w[0] == 'dive' and len(w) >= 2 and w[1] == 'unlock':
            self.c.ipc('ActorControlSelf', ffl.fp.acs_unlock_link(ffl.fp.UNLOCK_LINK_DIVE, True)); return
        if len(w) < 2:
            return
        if w[1] == 'canfly':
            on_ = len(w) < 3 or w[2] != '0'
            self.c.ipc('ActorControlSelf', ffl.acs_can_fly(on_)); self.flight_open_now = on_
        elif w[1] == 'current':
            row = int(w[2], 0) if len(w) >= 3 else 2818308
            st = int(w[3], 0) if len(w) >= 4 else 19
            self.c.ipc('ActorControlSelf', ffl.fp.acs_aether_current(row, st, True, True))
        elif w[1] == 'state' and self.link is not None:
            self.link.send(type='flight-sync')
        elif w[1] == 'cond47':
            self._set_held(ffl.COND_IN_FLIGHT, len(w) < 3 or w[2] != '0', 'TESTAID cond47')

    def _travel_actor_ids(self):
        return {rid: a['id'] for rid, a in self.actors.items()}

    def r_travel_result(self, m):
        if m.get('waterMode') == 'loan':
            self._ruby_mount(m)
            return
        req = self.__dict__.get('_column_pending')
        if req is not None and m.get('ctx') == req.ctx and m.get('op') != 'water':
            return
        if m.get('op') == 'water' and (self._column_profile() or 'waterState' in m or req is not None):
            self._column_result(m)
            return
        if m.get('op') == 'city-fare' or (m.get('op') == 'city-flight' and not m.get('accepted')):
            # A quote or refusal carries no movement and must not reset the mount/arrival context.
            self.L('TRAVEL city desk %s accepted=%s fee=%s reason=%s' %
                   (m.get('op'),m.get('accepted'),m.get('fee'),m.get('reason')))
            return
        meta = self.__dict__.setdefault('travel_ctx', {}).pop(m.get('ctx'), {})
        op = m.get('op')
        if op == 'set-home' and m.get('accepted') and os.environ.get('OF_HOMEPOINT_ACS', '1') != '0':
            hid = int(meta.get('aeth') or m.get('aetheryte') or 0) or int((self.__dict__.get('travel_state') or {}).get('home') or 0)
            if hid:
                self.c.ipc('ActorControlSelf', e3.p_acs(self.ACS_SET_HOMEPOINT, hid, 0, 0, 0)); self.home_sent = hid
                self.L('TRAVEL set-home accepted -> ACS 507 %d (REFERENCE)' % hid)
        self.L('TRAVEL result %s accepted=%s reason=%s code=%s territory=%s pos=(%s,%s,%s) mounted=%s passengers=%s companionMounts=%s released=%s notes=%s (%s)' % (
            op, m.get('accepted'), m.get('reason'), m.get('code'), m.get('territory'), m.get('x'), m.get('y'), m.get('z'), m.get('mounted'),
            m.get('passengers'), m.get('companionMounts'), m.get('released'), m.get('notes'), meta.get('why', 'ctx %s' % m.get('ctx'))))
        self.travel_kind = op
        if m.get('mounted') is not None:
            self.ride_mount = int(m.get('mounted') or 0)     # E21 mount actions: the mount the rules say the player rides (0 = none)
        if op == 'teleport-query':
            if meta.get('commit_after') and m.get('accepted'):
                self._travel_op('teleport-commit', 'TESTAID server-side commit (no client cast)', {}, startedCast=False)
                return
            if meta.get('reply') and not meta.get('testaid') and e27tp is not None and e27tp.on(): self._tsteps(e27tp.teleport_reply_steps(m, meta.get('aeth', 0)), 'teleport-query reply (ACS 203, E27 code guard)'); return
            if meta.get('reply'):
                self._tsteps(tfl.teleport_reply_steps(m, meta.get('aeth', 0)), 'teleport-query reply (ACS 203)')
            if meta.get('testaid') and m.get('accepted'):
                # TESTAID fallback: if the client does not start its own cast (473 type 1 id 5) after the server-initiated ACS 203, commit anyway
                self.travel_tp_timer = threading.Timer(8.0, self._travel_later, args=('teleport-commit', 'TESTAID fallback: no client 473 within 8 s',
                                                                                     {}, dict(startedCast=False)))
                self.travel_tp_timer.start()
            return
        if op in ('aethernet', 'teleport-commit', 'return') and not m.get('accepted') and not m.get('pending'):
            # E15 never-stuck: a refused move after the menu (the event is already finished) or after the client's own 5 s cast. The client
            # gets its own refusal line through ACS 203 {code} (MEASURED 0xa1cb50: 2 gil 1669, 5 not attuned 1663, 6 in progress 1665,
            # other 1661) and a Conditions 792 release; nothing else is pending on the client side (lane-e15-re Q2, INFERRED: no warp-wait field).
            code = int(m.get('code') or 4)
            self._tsteps(tfl.teleport_reply_steps(dict(accepted=False, code=code if code in (2, 4, 5, 6) else 4), int(m.get('to') or meta.get('aeth', 0) or 0)),
                         'refused %s (%s): client refusal line' % (op, m.get('reason')))
            self._conditions_release('refused %s' % op)
        if op == 'zone-line' and not m.get('accepted') and not m.get('pending') and zoneline_rescue_on() and self.__dict__.get('zj_pending'):
            # E26-enter F3 (OF_ZONELINE_RESCUE=1 only, and only for a client 527 still waiting): the client stays in BetweenAreas after a
            # refused zone line (docs/original-client-travel-packets.md:44); rescue at once instead of waiting for the timer
            self._zoneline_rescue('refused: %s' % m.get('reason'))
        if op == 'water' and os.environ.get(e27mm.SWITCH) == '1' and (e27s := e27mm.water_result_steps(m, self.player, self._travel_actor_ids(), self.__dict__.setdefault('pillion_seats', {}), ffl if ffl is not None and ffl.on('OF_PILLION') else None)): self._tsteps(e27s, e27mm.describe(m))   # E27 wire-mounts-minions
        if op == 'water' and meta.get('dive') is not None and ffl is not None:
            self._dive_answer(m, meta)            # E17 OF_DIVE=1
            return
        if op == 'unlock-flight' and m.get('accepted') and ffl is not None and ffl.on('OF_FLIGHT') and self.link is not None:
            self.link.send(type='flight-sync')    # E17: TESTAID unlock-flight -> refresh (ACS 165 if this zone opened)
        if op == 'unlock-mount':
            # E19 world task 2: an accepted rules unlock -> ACS 903 {Mount.Order, 1, Mount row} (case 0xa7d6f9: LogMessage 610 when new, then the
            # PlayerState+0x2ed bit, MEASURED-STATIC). `order` = the unlocked row's Order (RunService.UnlockMount), `unlockedMount` = its row (TravelHost).
            row = int(m.get('unlockedMount') or meta.get('mount') or 0); order = m.get('order')
            if not m.get('accepted') or not row or order is None or not 0 <= int(order) <= tpk.MOUNT_ORDER_MAX:
                self.L('MOUNTS unlock-mount not sent to the client: accepted=%s row=%s order=%s' % (m.get('accepted'), row, order))
            elif os.environ.get('OF_MOUNT_LIST', '1') == '0':
                self.L('MOUNTS unlock-mount row %d order %s: ACS 903 off (OF_MOUNT_LIST=0)' % (row, order))
            else:
                self._tsteps(tfl.mount_unlock_steps(int(order), row), 'MOUNTS unlock-mount row %d order %d (%s)' % (
                    row, int(order), 'new' if m.get('code') == 1 else 'already unlocked in the rules'))
            return
        if op in ('mount', 'dismount', 'seat', 'alight', 'force-dismount', 'teleport-commit', 'zone-line', 'return', 'aethernet'):
            if ffl is not None and ffl.on('OF_PILLION'):
                seats = self.__dict__.setdefault('pillion_seats', {})
                steps = ffl.pillion_result_steps(m, self.player, self._travel_actor_ids(), seats, tfl, meta.get('seq', 0))
            else:
                steps = tfl.result_steps(m, self.player, self._travel_actor_ids(), meta.get('seq', 0))
            if steps:
                self._tsteps(steps, 'result %s' % op)
            if ffl is not None:
                self._e17_after_result(op, m)
            if op == 'seat':
                missing = [c for c in list((m.get('passengers') or {}).keys()) + list((m.get('companionMounts') or {}).keys()) if c not in self.actors]
                if missing:
                    self.L('TRAVEL seat: companions without a spawned actor here: %s' % missing)

    def r_travel_failed(self, m):
        """E15 never-stuck: the rules accepted a move (fee taken) but the arrival itself was refused (e15-a2: teleport-commit accepted, then
        'arrival at 141 refused: field-unavailable' because the copied save still had an active field run). Nothing else reaches the client,
        so end a client cast (ACS 700, as a zone change does), show the client's own teleport refusal line (ACS 203 code 4 -> LogMessage 1661)
        and release the conditions (792)."""
        self.L('TRAVEL arrival failed after %s: %s' % (m.get('op'), m.get('reason')))
        if m.get('op') in ('teleport-commit', 'return'):
            self.c.ipc('ActorControlSelf', e3.p_acs(700, 0, 1, 5 if m.get('op') == 'teleport-commit' else 6, 0, 0, int(m.get('seq') or 0)))
        self._tsteps(tfl.teleport_reply_steps(dict(accepted=False, code=4), int(m.get('aetheryte') or 0)), 'arrival refused: client refusal line')
        self._conditions_release('arrival refused')

    ACS_SET_HOMEPOINT = 507   # REFERENCE Kawari actor_control.rs SetHomepoint {id}; E20 (e20-edr frame: Revive dialog showed an empty 「目前返回點：」)

    def _owns_travel_ticket(self, ticket):
        return (ticket is not None and self.link.conn is self and ticket is self.link._travel_ticket
                and ticket.owner is self.link.entered and self.rules_player is not None
                and ticket.owner.get('characterId') == self.rules_player)

    def _finish_login_travel(self):
        # The reply can precede link.conn attachment. Only its intended zone may consume it.
        with self.lock:
            ticket = self.__dict__.get('_travel_login_ticket')
            if self._owns_travel_ticket(ticket) and ticket.result is not None:
                self.__dict__.pop('_travel_login_ticket', None)
                self.r_travel_state(ticket.result)

    def _reset_travel_sync(self):
        self.__dict__.pop('_ruby_loan', None)
        self._column_clear()
        self.__dict__.pop('_column_entry', None)
        self.__dict__.pop('_content_owner', None)
        self.__dict__.pop('_content_rows', None)
        for key in ('_travel_login_ticket', '_held_travel', 'travel_state', 'home_sent', '_attuned_sent'):
            self.__dict__.pop(key, None)

    def r_travel_state(self, m):
        if m.get('error'):
            self.L('TRAVEL state unavailable')
            return
        self.travel_state = m
        self.L('TRAVEL state %s' % {k: m.get(k) for k in ('territory', 'home', 'attuned', 'mounts', 'mountOrders', 'flightZones', 'gil', 'error')})
        home = int(m.get('home') or 0)
        if home and os.environ.get('OF_HOMEPOINT_ACS', '1') != '0' and self.in_world and not self.zoning and home != self.__dict__.get('home_sent'):
            self.c.ipc('ActorControlSelf', e3.p_acs(self.ACS_SET_HOMEPOINT, home, 0, 0, 0))
            self.home_sent = home
            self.L('TRAVEL home point %d -> ACS 507 (REFERENCE)' % home)
        if (self.in_world and not self.zoning and tfl is not None and os.environ.get('OF_TRAVEL', '1') != '0'
                and os.environ.get('OF_LOGIN_ATTUNE') == 'acs'):
            known = self.__dict__.setdefault('_attuned_sent', set())
            values = m.get('attuned')
            if isinstance(values, list):
                fresh = [i for i in dict.fromkeys(a for a in values if type(a) is int and 0 < a < 240)
                         if i not in known]
                if fresh:
                    self.r_travel_attuned({'ids': fresh})

    def r_travel_update(self, m):
        if m.get('mounted') == 0:
            self.__dict__.pop('_ruby_loan', None)
            self.ride_mount = 0
        self.L('TRAVEL update %s' % m)
        steps = []
        seats = self.__dict__.get('pillion_seats') or {}
        for cid in m.get('released', []) or []:
            if cid in seats and ffl is not None and ffl.on('OF_PILLION'):      # E17: a pillion passenger gets the reverse sequence
                seat0 = seats.pop(cid)
                if cid in self.actors:
                    steps += [tfl.Step(n, o, pl, src) for n, o, pl, src in ffl.pillion_alight(self.player, self.actors[cid]['id'], seat0)]
            elif cid in self.actors:
                steps += tfl.alight_steps(self.actors[cid]['id'])
        if m.get('mounted') == 0:
            # E19 (owner session F:30770): the rules dismounted on combat but the rider got nothing and stayed mounted: AC 930 from the player
            steps.append(tfl.Step('ActorControl', tpk.S_ACTOR_CONTROL, tpk.ac_dismount_anim(), self.player))
        if steps:
            self._tsteps(steps, 'update %s' % m.get('reason'))
        if ffl is not None and m.get('released') is not None:
            self._e17_after_result('force-dismount', m)

    def r_travel_attuned(self, m):
        values = m.get('ids')
        if not isinstance(values, list):
            return
        ids = list(dict.fromkeys(a for a in values if type(a) is int and 0 < a < 240))
        steps = [step for aid in ids for step in tfl.attune_steps(aid)]
        self._tsteps(steps, 'attune (ACS 509) %s' % ids)
        if os.environ.get('OF_LOGIN_ATTUNE') == 'acs':
            self.__dict__.setdefault('_attuned_sent', set()).update(ids)

    def _travel_arrived(self):
        """After the client's CT 201 of a travel zone change: ACS 200 ZoneIn (REFERENCE) and LocationDiscovered for the new map.
        OF_TRAVEL_ZONEIN=0 skips it (the E12/E13 zone change sent nothing here and the client faded in by itself)."""
        with self.lock:
            loan = self.__dict__.get('_ruby_loan')
            if loan and loan.phase == 'loading' and self.in_world and not self.zoning:
                loan.phase = 'dive'
                if loan.frame:
                    self._ruby_mount(loan.frame)
        # The scripted 957 entry has no client dive request. Wait for actual
        # FinishZoning before setting conditions, never the readiness timeout.
        entry = self.__dict__.pop('_column_entry', None)
        if entry and self._column_active(entry[0], entry[1]):
            self._column_conditions(entry[2])
        # E19 (owner session F:29352/R:351): the front opened flight in a TEST AID zone (InitZone 0x10) while the rules' FlightZones did not
        # have it, so take-off was refused 'flight-locked' and dismount never matched. The test-aid zone is unlocked in the rules too.
        terr = int(getattr(self.a, 'territory', 0) or 0)
        if ffl is not None and ffl.on('OF_FLIGHT') and terr in ffl.test_zones() and self.link is not None and \
                terr not in self.__dict__.setdefault('flight_testaid_sent', set()):
            self.flight_testaid_sent.add(terr)
            self.L('FLIGHT TESTAID rules unlock-flight %d (OF_FLIGHT_TEST_ZONES)' % terr)
            self.link.send(type='command', name='travel unlock-flight %d' % terr)
        kind = self.__dict__.pop('travel_arrival', None)
        if kind is None or not self._travel_on() or os.environ.get('OF_TRAVEL_ZONEIN', '1') == '0':
            return
        maps = self.__dict__.get('travel_maps')
        if maps is None:
            try:
                maps = self.travel_maps = tfl.load_territory_maps()
            except (OSError, ValueError, KeyError):
                maps = self.travel_maps = {}
        self._tsteps(tfl.after_finish_steps(kind, int(self.a.territory), maps), 'arrival after CT 201 (%s)' % kind)

    def _travel_test(self, cmd):
        """E14 TEST AID (labelled, control file only, never acceptance play): front-driven travel ops that a client packet would start.
          travel teleport <aetheryte>   teleport-query as a CT 202 would; ACS 203 to the client; commit after its 473 (fallback 8 s)
          travel mount <mountId>        mount op as a 473 type 13 would; Mount 814 on acceptance
          travel dismount               dismount op as a CT 101 would; AC 930 + ACS 915
          travel seat                   seat every spawned party member (rules SeatCompanions); AC 89/400 (REFERENCE) or companion Mount 814
          travel alight <companionId>
          travel state                  travel-sync (log the rules travel state)
          travel walkto <x> <y> <z>     the client's own MoveTo (ACS 0x751) to a point, e.g. into a zone-line box (4d)
          travel openmode <off|arg|scene40|scene0>   E26-enter TEST AID: set OF_OPENING_ENTER in this front (read at the next 506);
                                        unset = arg (arg = territory id, MEASURED-live 2026-12-12), off = the old arg-0 answer
          travel rezone                 E26-enter TEST AID: same-territory reload (PrepareZoning + InitZone + PlayerSpawn) at the current point
          travel refusezone <silent|refuse|off> [count]   E26-enter TEST AID: the next [count] client 527 get no zone change: silent = no answer,
                                        refuse = the front's own refused zone-line result (needs OF_ZONELINE_RESCUE=1 to be rescued)
        Other `travel ...` forms go to the rules host (TravelTestAid in Program.cs)."""
        w = cmd.split()
        if w[1] in ('openmode', 'rezone', 'refusezone'):
            # E26-enter TEST AIDs (control file only, never acceptance play): need neither the travel lane nor the rules link
            if w[1] == 'refusezone':
                self._zoneline_refuse_set(w, cmd)
            elif w[1] == 'openmode':
                if evf is None:
                    self.L('TRAVEL TESTAID openmode refused: event_flow is not loaded'); return
                if len(w) != 3 or w[2] not in evf.OPENING_ENTER_MODES:
                    self.L('TRAVEL TESTAID openmode usage: travel openmode <%s> (got %r); unchanged %s' % (
                        '|'.join(evf.OPENING_ENTER_MODES), cmd, evf.opening_enter_mode()))
                    return
                os.environ['OF_OPENING_ENTER'] = w[2]
                self.L('TRAVEL TESTAID openmode %s (OF_OPENING_ENTER, read at the next client 506)' % w[2])
            else:
                if self.zoning or not self.in_world:
                    self.L('TRAVEL TESTAID rezone refused: a zone change is still loading (zoning %s, in world %s); send it again after the spawn' % (
                        self.zoning, self.in_world))
                    return
                if self.evflow is not None and self.evflow.open:
                    if eab is not None and eab.on() and eab.tokens()['pre']:
                        self.L('TRAVEL TESTAID rezone: events %s closed before the rezone (OF_EVENT_ABORT pre)' % (['%#x' % h for h in self.evflow.open],))
                    else:
                        self.L('TRAVEL TESTAID rezone warning: events still open %s (dropped with the flow; the client may keep them)' % (
                            ['%#x' % h for h in self.evflow.open],))
                self.L('TRAVEL TESTAID rezone')
                self._rezone_here('TESTAID travel rezone')
            return
        if not self._travel_on():
            self.L('TRAVELTEST refused: no travel lane or no rules link: %r' % cmd); return
        self.L('TRAVEL TESTAID %s' % cmd)
        if w[1] == 'teleport' and len(w) >= 3:
            self.travel_query_aeth = int(w[2])
            self._travel_op('teleport-query', 'TESTAID', dict(reply=True, aeth=int(w[2]), testaid=True), aetheryte=int(w[2]), ticket=False, sub=0)
        elif w[1] == 'mount' and len(w) >= 3:
            self._travel_op('mount', 'TESTAID', dict(seq=0), mount=int(w[2]), seq=0)
        elif w[1] == 'dismount':
            self._travel_op('dismount', 'TESTAID', dict(seq=0), seq=0, onGround=True)
        elif w[1] == 'seat':
            ids = [x for x in self.party_ids if x in self.actors] if len(w) < 3 else w[2:]
            self._travel_op('seat', 'TESTAID', {}, companions=ids)
        elif w[1] == 'alight' and len(w) >= 3:
            self._travel_op('alight', 'TESTAID', {}, companion=w[2])
        elif w[1] == 'state':
            self.link.send(type='travel-sync')
        elif w[1] == 'aethernet' and len(w) >= 4:
            # E14 Bug B: the same travel-op the aetheryte menu return [4, dest] sends (event_flow._aetheryte_return), without the click
            self._travel_op('aethernet', 'TESTAID', {}, **{'from': int(w[2]), 'to': int(w[3])})
        elif w[1] == 'evpair' and evf is not None:
            # E14 Bug B: the exact EventStart + EventFinish pair the safety net sends for an unhandled start (target = the player, handler
            # default 0x50022), to see whether the client stays free to move afterwards
            h = int(w[2], 0) if len(w) >= 3 else 0x50022
            self._events_apply(evf.unhandled_start_step(dict(kind='Talk', handler=h, target=0), getattr(self, 'player', 0) or 0))
        elif w[1] == 'cond':
            # E15: set the client's Conditions with one 792 (byte 0 only; 0x80 = cond 32 OccupiedInQuestEvent, the lock a client Talk leaves),
            # to measure that cond 32 blocks movement and that the post-finish release frees it, without a click
            self._conditions_release('TESTAID travel cond', byte0=int(w[2], 0) if len(w) >= 3 else 0)
        elif w[1] == 'evmenu' and evf is not None:
            # E15: the aetheryte-menu event as the server plays it after a Talk (EventStart + EventPlay scene 0 flags 0x2000 params [0]) on
            # handler <h> (default 0x50022), target = the player; the client opens its window; 'travel evpair' or a timeout finishes it
            h = int(w[2], 0) if len(w) >= 3 else 0x50022
            tgt = int(w[3], 0) if len(w) >= 4 else (getattr(self, 'player', 0) or 0)   # e.g. 0x1003f9ac0 = the shard 咒術士行會前 (e14-t3 766)
            s = evf.Session('Aetheryte', h, tgt)
            st = evf.Step(); s.ctx['aetheryte'] = h & 0xFFFF
            if self.evflow is not None:
                self.evflow._start(s, st); self.evflow._aetheryte_menu(s, st)
                self._events_apply(st)
        elif w[1] == 'evscene' and len(w) >= 4 and self.evflow is not None:
            # E15 (lane-scenes M1): 'travel evscene <handler> <scene> [flags] [target]': EventStart (Talk) + one EventPlay of that scene
            # with the given scene flags (e.g. 0xC01, the REFERENCE cutscene candidate), target = the player unless given. The client's
            # EventReturn then finishes it through the normal flow (scene list empty -> EventFinish + 792); 'travel evfinish' ends it otherwise.
            h, scene = int(w[2], 0), int(w[3], 0)
            flags = int(w[4], 0) if len(w) >= 5 else 0
            tgt = int(w[5], 0) if len(w) >= 6 else (getattr(self, 'player', 0) or 0)
            s = evf.Session('TESTAID', h, tgt)
            st = evf.Step(); self.evflow._start(s, st)
            s.scenes = [dict(scene=scene, flags=flags, params=[])]
            self.evflow._play_next(s, st)
            self._events_apply(st)
        elif w[1] == 'evtalk' and len(w) >= 4 and self.evflow is not None:
            # E16: 'travel evtalk <ENpcBase> <handler>': the exact path of a client Talk 766 on a client-placed ENpc (target = base id, type 1)
            # through EventFlow.on_talk (quest route, scene plan of the current SCENES mode); the offer still waits for the player's click
            base, h = int(w[2], 0), int(w[3], 0)
            # E19 (owner session play-1796683808): the real client targets the LAYOUT instance id (instanceId | 1<<32), not the base id
            tgt = base if base >= (1 << 32) else evf.ep.game_object_id(base, 1)
            try:
                inst = self.evflow.table.by_base.get(base)
                if base < (1 << 32) and inst:
                    tgt = (1 << 32) | int((inst[0] if isinstance(inst, list) else inst)['instanceId'])
            except Exception as e:
                self.L('TRAVEL TESTAID evtalk: no instance id for %s (%r); base-id target kept' % (base, e))
            with self.lock:
                self._events_apply(self.evflow.on_talk(tgt, h))
        elif w[1] == 'evopen' and len(w) >= 4 and self.evflow is not None:
            # E21 probe (TEST AID): 'travel evopen <handler> <scene> [flags] [evtype]': EventStart with event type <evtype> (default 15,
            # REFERENCE Kawari EnterTerritory, the type an opening script is started with) on the player + one EventPlay; e.g. the Ul'dah
            # opening 0x130003 (Opening row 1245187, client-sheet) scene 0. The client's EventReturn finishes it through the normal flow.
            h, scene = int(w[2], 0), int(w[3], 0)
            flags = int(w[4], 0) if len(w) >= 5 else 0
            evtype = int(w[5], 0) if len(w) >= 6 else 15
            s = evf.Session('TESTAID', h, getattr(self, 'player', 0) or 0, ev_type=evtype, arg=0)
            st = evf.Step(); self.evflow._start(s, st)
            s.scenes = [dict(scene=scene, flags=flags, params=[])]
            self.evflow._play_next(s, st)
            self.L('TRAVEL TESTAID evopen handler %#x scene %d flags %#x type %d' % (h, scene, flags, evtype))
            with self.lock:
                self._events_apply(st)
        elif w[1] == 'setpos' and len(w) >= 5:
            # E21 TEST AID: place the player at x y z [rot] in the current territory (ActorSetPos, the same packet as the rules 'warp'),
            # to stand next to the next quest NPC without walking; the rules learn the position from the client's next move/ping.
            with self.lock:
                self.r_warp(dict(x=float(w[2]), y=float(w[3]), z=float(w[4]), rot=float(w[5]) if len(w) > 5 else self.rot, reason='TESTAID setpos'))
            # E25: in a duty the exit-circle proximity runs on the new position too (the client may send no move after ActorSetPos)
            if self._duty_on() and self.__dict__.get('duty_eobjs'):
                self._duty_exit_proximity(self.pos, time.time())
        elif w[1] == 'evreturn' and len(w) >= 3 and self.evflow is not None:
            # E21: 'travel evreturn <scene> [p0 p1]': inject the EventReturn (op 710) the client sends when the player clicks through
            # scene <scene> (params = the choice, e.g. 1 = accept / take reward), on the innermost open event. The bytes go through the
            # same _events_client path as a real client packet, so the rules answer and every follow-up packet (718/419/820/EventPlay/
            # EventFinish/792) is the real one; only the click itself is replaced. TEST AID, labelled in the log.
            scene = int(w[2], 0); params = [int(x, 0) for x in w[3:5]]
            open_ = [s for s in self.evflow.open.values() if getattr(s, 'waiting', None) != 'child']
            if not open_:
                self.L('TRAVEL TESTAID evreturn: no open event'); return
            h = open_[-1].handler
            if (h >> 16) == 1:
                params = params + [0, 0]   # E21 quest-wire P3 (MS): quest handlers append the handler+0x5c8 qword (Lua count + 2)
            op, size = (710, 16) if len(params) <= 2 else (486, 24)
            self.L('TRAVEL TESTAID evreturn handler %#x scene %d params %s (op %d, the click is injected)' % (h, scene, params, op))
            payload = struct.pack('<IHBB', h, scene, 0, len(params)) + b''.join(struct.pack('<I', p) for p in params)
            self._events_client(op, payload + bytes(size - len(payload)))     # takes self.lock itself
        elif w[1] == 'evfinish' and self.evflow is not None:
            # E15: finish every open event the way a menu close does (EventFinish result 1, then the 792 release in _events_apply)
            st = evf.Step()
            for s in list(self.evflow.open.values()):
                self.evflow._finish(s, st)
            self._events_apply(st)
        elif w[1] == 'walkto' and len(w) >= 5:
            # 4d: the client's own automove (E10 ACS 0x751) to a point, e.g. inside a zone-line box: does the client send 527 itself?
            self.r_moveto(dict(x=float(w[2]), y=float(w[3]), z=float(w[4]), rot=float(w[5]) if len(w) > 5 else 0.0, reason='TESTAID walkto'))

    def _quest_test(self, cmd):
        """E13 TEST AID (labelled, control file only, needs OF_QUEST_TEST_AID=1): 'questop <accept|talk|complete> <questId> <ENpcBase> [choice]'
        sends the same quest-op the Talk flow would send, without a client event (the answer applies 718/419/rewards/820 only; no
        721/EventPlay/177 because no event is open). 'questgrant <ids>' = the events lane quest-grant (completed without reward)."""
        if os.environ.get('OF_QUEST_TEST_AID') != '1' or not self.link:
            self.L('QUESTTEST refused: OF_QUEST_TEST_AID is not 1 or no rules link: %r' % cmd)
            return
        w = cmd.split()
        if w[0] == 'questgrant':
            self.L('QUESTTEST TESTAID %s' % cmd)
            self.link.send(type='quest-grant', quests=[int(x) for x in w[1:] if x.isdigit()])
            return
        try:
            op, qid, npc = w[1], int(w[2]), int(w[3]); choice = int(w[4]) if len(w) > 4 else 0
        except (IndexError, ValueError):
            self.L('QUESTTEST usage: questop <accept|talk|complete> <questId> <ENpcBase> [choice]: %r' % cmd)
            return
        ctx = self.inv_alloc.next()
        self.L('QUESTTEST TESTAID %s ctx %#x' % (cmd, ctx))
        self.link.send(type='quest-op', ctx=ctx, op=op, questId=qid, npc=npc, choice=choice)

    def _inv_test(self, cmd):
        """E13 TEST AID (labelled, control file only, never acceptance play): 'invtest <move|exchange|discard> srcC srcS [dstC dstS]'
        runs a server-side inventory operation through the same rules path as a client 355, answered by reply_to_server_change."""
        w = cmd.split()
        if len(w) == 3 and w[1] == 'equip' and w[2].isdigit() and self.inv_mirror is not None:
            # E21: 'invtest equip <itemId>' = exchange the first stack of that item with equipped main hand (1000, 0) (class change by weapon)
            hit = next(((c, s) for (c, s), v in sorted(self.inv_mirror.slots.items()) if int(v.get('item', 0)) == int(w[2]) and c != 1000), None)
            if hit is None:
                self.L('INVTEST equip: item %s not in the inventory mirror' % w[2])
                return
            w = ['invtest', 'exchange', str(hit[0]), str(hit[1]), '1000', '0']
            cmd = ' '.join(w) + ' (equip %s)' % hit[0]
        try:
            kind = ip.KIND[{'move': 'Move', 'exchange': 'Exchange', 'discard': 'Discard'}[w[1]]]
            sc, ss = int(w[2]), int(w[3]); dc, ds = (int(w[4]), int(w[5])) if len(w) >= 6 else (0xFFFF, 0xFFFF)
        except (IndexError, KeyError, ValueError):
            self.L('INVTEST usage: invtest <move|exchange|discard> srcC srcS [dstC dstS]: %r' % cmd)
            return
        with self.lock:
            if not self.link or self.inv_mirror is None:
                self.L('INVTEST no rules link or no inventory mirror')
                return
            src = self.inv_mirror.slots.get((sc, ss), {}); dst = self.inv_mirror.slots.get((dc, ds), {})
            op = {'ctx': self.inv_alloc.next(), 'kind': kind, 'kind_name': ip.KIND_NAME.get(kind), 'server_side': True,
                  'src_actor': self.c.actor, 'src_container': sc, 'src_slot': ss, 'src_qty': int(src.get('qty', 0)), 'src_item': int(src.get('item', 0)),
                  'dst_actor': self.c.actor, 'dst_container': dc, 'dst_slot': ds, 'dst_qty': int(dst.get('qty', 0)), 'dst_item': int(dst.get('item', 0))}
            msg = flow.rules_message(op)
            self.inv_pending[op['ctx']] = op
        self.L('INVTEST TESTAID %s -> %s' % (cmd, msg))
        self.link.send(**msg)

    # ---- client action requests (E3.5 decode) validated by the rules
    def on_action(self, op, p):
        if thf is not None and thf.on(): thf.on_client(self, op, p)   # E27 c5-sys-treasure-hunt: observe only (log + rules message); the 473 still goes down the existing path
        if self._travel_action(op, p):
            return
        if self._sprint_action(op, p):
            return
        if self._mount_action(op, p):
            return
        if self._item_action(op, p):
            return
        d = e3.decode_action(op, p)
        self.L('ACTIONREQ op=%d %s' % (op, d))
        if d is None or not self.link:
            return
        now = time.time()
        with self.lock:
            # E7 (e7f 437.556): the client keeps one queue slot and the latest send replaces it, so a 473 answers the NEWEST
            # sent entry with that action (the oldest-first match gave :20's echo to the refused :19)
            for k in range(len(self.pending) - 1, -1, -1):
                pc = self.pending[k]
                if pc['action'] == d['action'] and pc.get('sent') and now - pc['t'] < max(3.0, pc.get('hold', 0) + 0.5):
                    del self.pending[k]
                    if pc.get('intent'):
                        # E8 item 1 (client-timed): the client really starts this action now; the rules start their cast at this
                        # request (range/LOS checked there) and answer with `confirmed` (instance, cast seconds)
                        if self.qslot is pc:
                            self.qslot = None
                        self._client_request(pc, d, now)
                        self.confirm_by_intent[pc['instance']] = d['seq']; self.intent_targets[pc['instance']] = pc['target']
                        self.link.send(type='confirm', seq=d['seq'], actionId=d['action'], target=self.rules_id(d['target']) or pc.get('rules_target'),
                                       intent=pc['instance'], clientT=now)
                        self.L('ACTIONREQ seq=%d is the client request for rules intent %s -> confirm (t=%.3f)' % (d['seq'], pc['instance'], now))
                        return
                    self.seq_by_instance[pc['instance']] = d['seq']
                    self._client_request(pc, d, now)
                    self.L('ACTIONREQ seq=%d is the native echo of rules cast %s' % (d['seq'], pc['instance']))
                    if pc.get('secs', 0) > 0 and getattr(self.a, 'bridge_echo_cast', 1):
                        # REFERENCE (Sapphire/Kawari server behaviour): a hard cast accepted from a request is
                        # answered with ActorCast to everyone in range, the caster included. e4c frames showed the
                        # queued request alone (473 sent, hotbar GCD sweep) without the central bar.
                        self.send('ActorCast', e3.p_actor_cast(d['action'], pc['secs'], pc['target'], self.rot, self.pos), src=self.player)
                    if pc.get('effect'):          # the rules effect already arrived
                        self._player_effect_after_cast(pc["effect"], d["seq"])
                    return
            self.manual[d['seq']] = dict(action=d['action'], t=now)
        target = self.rules_id(d['target'])
        if getattr(self, 'client_timed', False):
            # E8: a request with no queued intent (a late echo or the owner's own key press): the rules take it as the client's own
            # choice at this moment (ConfirmIntent without an intent); answered by the rules' confirmed message
            self.manual.pop(d['seq'], None)
            self.link.send(type='confirm', seq=d['seq'], actionId=d['action'], target=target, intent=None, clientT=now)
            self.L('ACTIONREQ seq=%d has no queued intent: sent to the rules as the client own request (t=%.3f)' % (d['seq'], now))
            return
        self.link.send(type='request', seq=d['seq'], actionId=d['action'], target=target)

    # ---- E18 衝刺 (Sprint). MEASURED (e14-t3 owner key press, lobby-b-1796574268-e14-t3.log line 1027): the client sends ActionRequest 473
    # kind target, type 1, action 3, target = the player; before E18 the rules answered no-rule-ability -> ACS 700 (nothing happened).
    # TC sheets: Action 3 衝刺 Recast100ms 600 (60 s), GeneralAction 4 衝刺 text: 10 s in combat / 20 s out of combat; Status 50 衝刺
    # 「移動速度提高」 icon 210101. Action 3 -> Status 50 with param 30: REF-unverified (Kawari Sprint_00003.lua EFFECT_SPRINT = 50,
    # gain_effect_self(50, 30, 20.0) and its retail capture action_result_sprint.bin: GainEffect kind 14, unk2 48, param 30, effect 50).
    SPRINT_ACTION, SPRINT_STATUS, SPRINT_PARAM = 3, 50, 30

    def _sprint_action(self, op, p):
        if op not in (e3.C_ACTION, e3.C_ACTION_POS, e3.C_ACTION_TGT_POS) or not self.link:
            return False
        d = e3.decode_action(op, p)
        if d is None or d.get('type') != 1 or d.get('action') != self.SPRINT_ACTION:
            return False
        self.L('SPRINT client 473 %s -> rules' % d)
        self.link.send(type='sprint', seq=d['seq'], clientT=time.time())
        return True

    # ---- E21 坐騎技能 (mount actions). data/original-client/mounts/mount-actions.json (TC Mount col 38 -> MountAction Action0-5 -> Action,
    # ActionCategory 12 坐騎; work/e21/mounts/NOTES.md). Request INFERRED (Sapphire/Kawari: 473 type 1 id = Action row, ground-targeted ones
    # on 117); reply REFERENCE (Sapphire EffectPacket1 / Kawari action.rs): Effect from the rider, animation = action id, no entries,
    # 0.6 s lock; a cast-time action gets ActorCast first. Recast held here per cooldown group (Action Recast100ms). Not a combat action:
    # never sent to the rules. OF_MOUNT_ACTIONS=0 turns it off.
    def _mount_action_table(self):
        t = self.__dict__.get('mount_actions')
        if t is None:
            t = {}
            try:
                path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'data', 'original-client', 'mounts', 'mount-actions.json')
                for mt in json.load(open(path, encoding='utf-8'))['mounts']:
                    for a in mt.get('actions') or []:
                        t.setdefault(int(a['id']), dict(a, mounts=set()))['mounts'].add(int(mt['id']))
            except Exception as e:
                self.L('MOUNTACT table not loaded: %r' % e)
            self.mount_actions = t
        return t

    def _mount_action(self, op, p, d=None):
        if op not in (e3.C_ACTION, e3.C_ACTION_POS, e3.C_ACTION_TGT_POS) or os.environ.get('OF_MOUNT_ACTIONS', '1') == '0':
            return False
        d = d or e3.decode_action(op, p)
        if d is None or d.get('type') != 1:
            return False
        a = self._mount_action_table().get(int(d.get('action') or 0))
        if a is None:
            return False
        ride = int(self.__dict__.get('ride_mount') or 0)
        seq = d['seq']; now = time.time()
        rec = self.__dict__.setdefault('mount_recast', {})
        grp = int(a.get('cooldownGroup') or 0) or -int(a['id'])
        if ride and ride not in a['mounts']:
            self.L('MOUNTACT %d %s refused: mount %d does not list it (op %d)' % (a['id'], a.get('name'), ride, op))
            self.c.ipc('ActorControlSelf', e3.p_acs(700, 0, 1, a['id'], 0, 0, seq)); return True
        if rec.get(grp, 0) > now:
            self.L('MOUNTACT %d %s refused: recast %.1f s left' % (a['id'], a.get('name'), rec[grp] - now))
            self.c.ipc('ActorControlSelf', e3.p_acs(700, 0, 1, a['id'], 0, 0, seq)); return True
        rec[grp] = now + int(a.get('recast100ms') or 0) / 10.0
        cast = int(a.get('cast100ms') or 0) / 10.0

        def fire():
            with self.lock:
                self.global_seq += 1
                self.send('Effect', e3.p_effect(self.player, a['id'], self.global_seq, [], self.rot, src_seq=seq, anim_lock=0.6), src=self.player)
            self.L('MOUNTACT %d %s Effect sent (mount %s, op %d, cast %.1f s, recast %.1f s)' % (a['id'], a.get('name'), ride or '?', op, cast, int(a.get('recast100ms') or 0) / 10.0))
        if cast > 0:
            self.send('ActorCast', e3.p_actor_cast(a['id'], cast, self.player, self.rot, self.pos), src=self.player)
            threading.Timer(cast, fire).start()
        else:
            fire()
        return True

    def r_sprint_result(self, m):
        seq = int(m.get('seq') or 0)
        if not m.get('accepted'):
            self.c.ipc('ActorControlSelf', e3.p_acs(700, 0, 1, self.SPRINT_ACTION, 0, 0, seq))
            self.L('SPRINT seq=%d refused by the rules: %s (ACS 700)' % (seq, m.get('reason'))); return
        secs = float(m.get('seconds') or 20.0); param = int(m.get('param') or self.SPRINT_PARAM); sid = int(m.get('statusId') or self.SPRINT_STATUS)
        with self.lock:
            self.sprint = dict(status=sid, param=param, until=time.time() + secs)
            self.global_seq += 1
            eff = [struct.pack('<BBBHBH', 14, 0, 48, param, 0, sid)]
            self.send('Effect', e3.p_effect(self.player, self.SPRINT_ACTION, self.global_seq, eff, self.rot, src_seq=seq, anim_lock=0.6), src=self.player)
        self._player_status(force=True)
        gen = self.sprint['until']
        threading.Timer(secs + 0.05, self._sprint_over, args=(gen,)).start()
        self.L('SPRINT seq=%d accepted: status %d param %d for %.1f s (recast %s s, %s)' % (seq, sid, param, secs, m.get('recastSeconds'), m.get('why')))

    def _sprint_over(self, gen):
        sp = self.__dict__.get('sprint')
        if not sp or sp['until'] != gen or self.link is None or self.link.conn is not self:
            return
        self.sprint = None
        self._player_status(force=True)
        self.L('SPRINT over: status %d removed' % sp['status'])

    # ---- E19 client requests (work/e19/re-triggers/findings.json; ClientTrigger 119: +0 u16 cmd, +4 p1, +8 p2, +0xc p3, +0x10 p4,
    # +0x18 u64 target; +0x14 is garbage). Tags: CT ids/fields MEASURED-STATIC (exe handlers), replies REF (Sapphire/Kawari) unless noted.
    CT_SET_TARGET, CT_WEAPON, CT_STATUS_OFF, CT_CAST_CANCEL, CT_HOWTO, CT_EMOTE = 3, 1, 104, 105, 306, 500
    CT_REVIVE, CT_RAISE_CANCEL, REVIVE_HOME, REVIVE_ACCEPT_RAISE = 0xC8, 0xCD, 8, 5     # E10 findings (MEASURED sender/handler)
    C_LOGOUT, C_LOGOUT_CANCEL, S_LOGOUT_COMPLETE = 196, 260, 550
    CT_QUIET = (4, 420, 108, 830, 1011, 1002, 816)        # soft target, inventory ack, missing actor, inventory notice, achievements, zone event

    def _e19_trigger(self, p):
        if len(p) < 0x20 or not self.in_world or self.zoning:
            return
        cmd, = struct.unpack_from('<H', p, 0)
        p1, p2, p3, p4 = struct.unpack_from('<IIII', p, 4)
        tgt, = struct.unpack_from('<Q', p, 0x18)
        if cmd == self.CT_REVIVE and p1 == self.REVIVE_HOME:
            # E20 owner item 8 (work/e10/deathraise/findings.txt, MEASURED handler 0xa0fee0): the Revive dialog's yes = return to the home point
            if self.link is not None and getattr(self, 'player_native_dead', False):
                self.L('DEATH client CT 200 arg 8: return to the home point -> rules death-return')
                self.link.send(type='death-return', why='client CT 200 arg 8')
            else:
                self.L('DEATH client CT 200 arg 8 while not dead (ignored)')
            return
        if cmd == self.CT_REVIVE and p1 == self.REVIVE_ACCEPT_RAISE or cmd == self.CT_RAISE_CANCEL:
            if self.__dict__.get('pending_raise'):
                self._raise_answer(cmd == self.CT_REVIVE, 'client CT %d arg %d' % (cmd, p1)); return
            self.L('DEATH client CT %d arg %d (raise answer; the companion raise is applied at once, 改編)' % (cmd, p1)); return
        if cmd == self.CT_SET_TARGET:
            obj = p1 & 0xFFFFFFFF
            self._duty_target(obj)
            if obj in (0xE0000000, 0):
                self.L('CT3 target cleared'); return
            lq = self.__dict__.get('last_q_target')
            if lq == obj and time.time() - self.__dict__.get('last_q_target_t', 0) < 10:
                return                                  # the client re-targets the queued action's target itself: not a choice
            rid = self.rules_id(obj)
            if rid is None or rid == self.rules_player or not self.link:
                self.L('CT3 target %#x (not a rules actor)' % obj); return
            self.L('CT3 player target %#x -> rules player-target %s' % (obj, rid))
            self.link.send(type='player-target', target=rid)
        elif cmd == self.CT_STATUS_OFF:
            sid = p1 & 0xFFFF
            sp = self.__dict__.get('sprint')
            self.L('CT104 status off %d (source %#x)' % (sid, p3))
            ok, why = status_removable(sid)
            if not ok:
                # E20 owner item 2: only what the TC Status sheet lets the player remove; the refused status stays (list re-sent, icon kept)
                self.L('CT104 status off %d REFUSED (%s): status kept' % (sid, why))
                self._player_status(force=True)
                return
            # owner session play-1796683808 (F:34828): the food status 48 came back at once because the rules' own copy was never told
            if sp and sp['status'] == sid:
                self.sprint = None
            self.__dict__.get('front_status', {}).pop(sid, None)
            rid = self.rules_player
            if rid in self.status_lists:          # drop the local copy now; the rules answer with a fresh list
                self.status_lists[rid] = [st for st in self.status_lists[rid] if int(st.get('statusId') or 0) != sid]
            self._player_status(force=True)
            if self.link:
                self.link.send(type='status-off', statusId=sid)
        elif cmd == self.CT_CAST_CANCEL:
            act = p1
            self.L('CT105 cast cancel action %s' % act)
            tc = self.__dict__.get('travel_cast')
            if tc is not None and act in (5, 6):          # teleport / return cast: stop the 5 s server commit (E16 path)
                self.travel_cast_cancel('client CT 105')
                return
            # REF (Sapphire interruptAction): ACS 15 {538, 1, action, 1} ends the client cast bar
            self.c.ipc('ActorControlSelf', e3.p_acs(15, 538, 1, act, 1))
            if self.link:
                self.link.send(type='cast-cancel', actionId=act)
        elif cmd == self.CT_HOWTO:
            self.L('CT306 howto seen %d' % p1)
            if self.link:
                self.link.send(type='howto-seen', id=p1)
        elif cmd == self.CT_EMOTE:
            emote = p1 & 0xFFFF
            self.L('CT500 emote %d flags %#x target %#x' % (emote, p3, tgt))
            if e27em.on(): self.L(e27em.log_line(emote, tgt))   # E27 c5-sys-emotes (log only)
            # REF (Sapphire/Kawari): ActorControlTarget cat 290 {emote, 0, flags} with the target id echoes the emote (the client plays it on
            # the server's answer; without it the emote does not play)
            self.send('ActorControlTarget', e3.p_act(290, emote, 0, p3, 0, target=tgt or INVALID), src=self.player)
            if self.link:
                self.link.send(type='emote', emote=emote, target=stn.emote_target(self, tgt) if stn is not None and stn.on('emote')   # E26-stations
                               else self.rules_id(tgt & 0xFFFFFFFF) if tgt else None)
        elif cmd == self.CT_WEAPON:
            self.L('CT1 weapon %s (client-local; no reply)' % p1)
        elif cmd in self.CT_QUIET:
            self.L('CT%d %#x %#x %#x %#x (no reply needed)' % (cmd, p1, p2, p3, p4))

    # ---- E19 item use (473 type 2: +4 item id (+1,000,000 HQ), +8 seq, +0x18 (container<<16)|slot or 0xFFFF.. from a hotbar)
    ITEM_EFFECT_KIND = 2

    def _item_action(self, op, p):
        if op != e3.C_ACTION or not self.link:
            return False
        d = e3.decode_action(op, p)
        if (d and d['action']==2001214 and os.environ.get('OF_SCOUTS')=='1'
                and getattr(self,'evflow',None) and (self.evflow.plans.get(66894) or {}).get('trial')):
            self.L('SCOUTS 473 type=%d event item observed' % d['type'])
            if d['type']==2:
                return True  # Never treat quest medicine as an HQ stack of 1214.
        if d and d['action']==2003006 and os.environ.get('OF_TAVERN')=='1':
            # Observe without interpreting the event item as an HQ stack of 3006.
            self.L('TAVERN 473 type=%d event item observed' % d['type'])
            if d['type']==2:
                return True
        if d is None or d.get('type') != 2:
            return False
        raw = d['action']
        # Key items are event inputs. Never turn one into an ordinary bag
        # item by stripping its high digits, including while out of range.
        if 2000000 <= raw < 3000000:
            if getattr(self, 'evflow', None):
                flow = self.evflow
                runtime = getattr(getattr(flow, 'plans', None), 'msq_runtime', None)
                if (runtime is not None and self._events_on() and getattr(self, 'in_world', False)
                        and not getattr(self, 'zoning', False) and getattr(self, 'evmirror', None) is flow.mirror
                        and d.get('target') and getattr(self, 'actors', None)):
                    rid = self.rules_id(d['target'])
                    if rid and self.actors[rid].get('kind') == 'enemy':
                        frame = runtime.subdue(flow, raw, rid)
                        if frame:
                            self.link.send(**frame)
                            return True
                self._msq_signal('probe', raw)
            return True
        item = raw % 1000000; arg = d.get('arg', 0) & 0xFFFFFFFF
        c, s = arg >> 16, arg & 0xFFFF
        held = self.inv_mirror.slots.get((c, s)) if self.inv_mirror is not None else None
        if c == 0xFFFF or c > 10000 or held is None or int(held.get('item', 0)) != item:     # e19-own: a queued use sends arg 0 (bag 0 slot 0)
            c = s = -1
            if self.inv_mirror is not None:        # a hotbar use names no slot: the first bag slot holding the item (bags 0..3)
                for (cc, ss), sl in sorted(self.inv_mirror.slots.items()):
                    if cc in (0, 1, 2, 3) and int(sl.get('item', 0)) == item:
                        c, s = cc, ss; break
        self.L('ITEM client 473 use %s item %d hq %s slot (%d,%d) seq %d' % (d, item, raw >= 1000000, c, s, d['seq']))
        self.item_uses = getattr(self, 'item_uses', {}); self.item_uses[d['seq']] = dict(item=raw, c=c, s=s)
        self.link.send(type='item-use', seq=d['seq'], item=raw, hq=raw >= 1000000, c=c, s=s, ctx=self.inv_alloc.next())
        return True

    def r_item_result(self, m):
        seq = int(m.get('seq') or 0); use = getattr(self, 'item_uses', {}).pop(seq, {})
        raw = int(use.get('item') or m.get('item') or 0)
        if not m.get('accepted'):
            self.c.ipc('ActorControlSelf', e3.p_acs(700, 0, 2, raw, 0, 0, seq))
            self.L('ITEM seq=%d refused: %s (ACS 700)' % (seq, m.get('reason')))
            if stf is not None and m.get('unlock') is not None:
                self._store_send(stf.item_refusal_steps(m), 'item refused')
            return
        atype = int(m.get('actionType') or 0); amount = int(m.get('amount') or 0)
        self.global_seq += 1
        eff = [effect_heal(amount)] if atype in (847, 848) and amount > 0 else []
        b = bytearray(e3.p_effect(self.player, raw, self.global_seq, eff, self.rot, src_seq=seq, anim_lock=0.6))
        struct.pack_into('<H', b, 0x1c, atype & 0xFFFF); b[0x1f] = self.ITEM_EFFECT_KIND      # REF: item effects name ItemAction.Type, kind 2
        self.send('Effect', bytes(b), src=self.player)
        inv = m.get('inv') or {}
        if self.inv_mirror is not None and inv.get('accepted'):
            self.inv_mirror.apply(inv.get('changed', []), inv.get('itemLevel'))
        self._inv_send(flow.reply_to_server_change(inv, class_job=self.a.char_class, log=self.L))
        rc = float(m.get('recastSeconds') or 0)
        grp = ITEM_RECAST_GROUP.get(atype)
        if rc > 0 and grp is not None and os.environ.get('OF_ITEM_RECAST', '1') != '0':
            # E20 C1 (work/lane-attune 3, MS 0xa75852 -> 0x8a6440): ACS 16 {recast group, elapsed, total} in 1/100 s; group = Action
            # [ItemAction.Type].CooldownGroup - 1 (847: 59 -> 58); HQ -10 % (Item+0x90 x 0.9). Owner photo: tooltip 冷卻時間 25s.
            total = int(round(rc * (0.9 if m.get('hq') else 1.0) * 100))
            self.c.ipc('ActorControlSelf', e3.p_acs(16, grp, 0, total, 0, 0, 0))
            self.L('ITEM seq=%d recast ACS 16 {%d, 0, %d}' % (seq, grp, total))
        if atype == 844 and int(m.get('statusId') or 0):
            sid = int(m['statusId']); secs = float(m.get('seconds') or 1800)
            self.front_status = self.__dict__.get('front_status', {})
            now = time.time()
            old = self.front_status.get(sid)
            # E20 (owner photo: 「持續時間可疊加延長至 2 倍」): re-eating the same food adds its duration, capped at twice the base
            base = max(now, old['until']) if old and old.get('param') == int(m.get('param') or 0) else now
            until = min(now + 2 * secs, base + secs)
            self.front_status[sid] = dict(status=sid, param=int(m.get('param') or 0), until=until)
            self._player_status(force=True)
        if atype == 848 and amount:
            self.player_mp = min(self.player_mp_max or self.player_mp + amount, self.player_mp + amount)
        self.L('ITEM seq=%d accepted: item %d type %d amount %d status %s recast %s s' % (seq, raw, atype, amount, m.get('statusId'), m.get('recastSeconds')))
        if stf is not None and m.get('unlock'):
            self._store_unlocked(m['unlock'])

    # ---- store lane (work/lane-store-impl/HOOKS.md; store_flow.py builds the packets; rules side StoreHost.cs). OF_STORE=1 only
    STORE_LIST_KEY = {'minion': 'minions', 'orchestrion': 'orchestrion', 'facewear': 'glassesStyles', 'unlock-link': 'unlockLinks', 'mount': 'mountOrders'}

    def _store_on(self):
        on = stf is not None and self.link is not None and stf.enabled('OF_STORE')
        if on and stw is not None and stw.CURRENT is not self and self.__dict__.get('in_world') and stw.enabled('OF_STORE_WEB'):
            try:
                stw.attach(self, self.L)
            except OSError as e:
                self.L('STORE web server not started: %r' % (e,))
        return on

    def _store_send(self, steps, why=''):
        for s in steps:
            self.c.ipc(s.name, s.payload, opcode=s.opcode, src=s.src)
        if steps:
            self.L('STORE %s: sent %s' % (why, [(s.name, s.opcode, len(s.payload)) for s in steps]))

    def _store_session(self):
        fs = self.__dict__.get('store_fitting')
        if fs is None:
            fs = self.store_fitting = stf.FittingSession(confirm=stf.enabled('OF_STORE_CONFIRM'), mail=stf.enabled('OF_STORE_MAIL'))
        return fs

    def _store_client(self, op, p):
        """True = a store packet, consumed: CT 0xF100 (try-on 購買, OF_STORE_FITTING_PATCH), CT 102/103 minion, CT 455 facewear, client 352
        mail claim, event packets of the inn bed handler 0xB0014 while the store runs it."""
        if not self._store_on() or not self.in_world or self.zoning:
            return False
        if op == e3.C_TRIGGER:
            t = stf.decode_trigger(p)
            if t is None:
                return False
            st = self.__dict__.get('store_state') or {}
            if stp is not None and stp.is_open_trigger(t) and stp.enabled('OF_STORE_PAGE_MENU'):
                self._store_page_open('main command')
                return True
            if t['cmd'] == stf.CT_STORE_BUY and stf.enabled('OF_STORE_FITTING_PATCH'):
                msg, steps = self._store_session().on_buy_press(t, self.inv_alloc.next())
                self.L('STORE CT 0xF100 p1=%d p2=%#x p3=%d p4=%d -> %s' % (t['p1'], t['p2'], t['p3'], t['p4'], msg))
                if msg:
                    self.link.send(**msg)
                self._store_send(steps, 'fitting press')
                return True
            if t['cmd'] in (stf.CT_SUMMON_MINION, stf.CT_DESPAWN_MINION):
                steps, row = stf.minion_steps(t['cmd'], t['p1'], st.get('minions') or [])
                self.L('STORE CT %d minion %d -> %s' % (t['cmd'], t['p1'], 'not unlocked' if row is None else row))
                self._store_send(steps, 'minion')
                if row is not None:   # E21: remembered so the summoned minion is re-sent after a zone change (AC 270 is not re-sent by the client)
                    self.store_minion = (t['cmd'], t['p1']) if t['cmd'] == stf.CT_SUMMON_MINION else None
                return True
            if t['cmd'] == stf.CT_EQUIP_GLASSES:
                if self.__dict__.get('store_glasses') is None:
                    self.store_glasses = stf.load_glasses_styles()
                steps = stf.glasses_steps(t['p1'], t['p2'], st.get('glassesStyles') or [], self.store_glasses)
                self.L('STORE CT 455 glasses slot %d row %d -> %s' % (t['p1'], t['p2'], 'sent' if steps else 'style not unlocked'))
                self._store_send(steps, 'glasses')
                return True
            return False
        if op == stf.C_MAIL_CLAIM:
            self.L('STORE client 352 mail claim')
            self.link.send(**stf.mail_claim_message(self.inv_alloc.next()))
            return True
        try:
            d = stf.ep.decode_client(op, p)
        except Exception:
            d = None
        if d and stp is not None and d.get('handler') == stp.SHOP_HANDLER and self.__dict__.get('store_page') is not None:
            return self._store_page_event(d)
        if d and d.get('handler') == stf.INN_BED_HANDLER:
            return self._store_bed(d)
        return False

    def _store_bed(self, d):
        bed = self.__dict__.get('store_bed')
        if d['kind'] == 'Talk':
            if not stf.enabled('OF_STORE_FITTING_PATCH'):
                return False                       # without the patch the window cannot buy: the bed stays with the events lane
            self.store_bed = stf.InnBedFlow(d['target'], self._store_session())
            op, pl = stf.ep.event_start(d['target'], stf.INN_BED_HANDLER, stf.ep.EVENT_TYPE['Talk'])
            self.c.ipc('EventStart', pl, opcode=op)
            self._store_send(self.store_bed.start(), 'inn bed menu')
            return True
        if d['kind'] in ('return', 'return_ext') and bed is not None:
            steps = bed.on_return(d['scene'], d.get('params') or [])
            self._store_send(steps, 'inn bed scene %d' % d['scene'])
            if any(s.name == 'EventFinish' for s in steps):
                self.store_bed = None
                self._conditions_release('store EventFinish')
            return True
        return False

    def _store_chat(self, raw):
        msg = stf.parse_chat(raw, self.inv_alloc.next(), mail=stf.enabled('OF_STORE_MAIL'))
        if msg is None:
            self.L('STORE chat: usage store buy <item id|TC name> [mail] | store mail | store balance | store open (%r)' % raw)
            return
        if isinstance(msg, tuple):
            if not stf.enabled('OF_STORE_FITTING_PATCH'):
                self.L('STORE open refused: OF_STORE_FITTING_PATCH=0 (the window could not buy)'); return
            tgt = stf.ep.game_object_id(self.player)
            sess = self._store_session(); sess.opened()
            self.store_bed = stf.InnBedFlow(tgt, sess, opened_by_server=True)
            self._store_send(stf.fitting_open_steps(tgt), 'store open (INF: measurement M2)')
            return
        self.L('STORE chat -> %s' % msg)
        self.link.send(**msg)

    def _store_unlocked(self, u):
        self._store_send(stf.unlock_steps(u), 'unlock %s %s' % (u.get('kind'), u.get('row')))
        st = self.__dict__.get('store_state') or {}
        key = self.STORE_LIST_KEY.get(u.get('kind'))
        val = (u.get('args') or [0])[0] if u.get('kind') == 'facewear' else u.get('order') if u.get('kind') == 'mount' else u.get('row')
        if key and val is not None and val not in st.setdefault(key, []):
            st[key].append(val)
        self.store_state = st

    def _store_web_testaid(self, cmd):
        import urllib.request
        url = stw._SERVER.url().split('?')[0].rstrip('/') + '/'
        base = url.split('/s/')[0]
        token = url.split('/s/')[1].strip('/')
        try:
            if cmd.split()[0] == 'webstate':
                req = urllib.request.Request(url + 'api/state')
            else:
                body = json.dumps(dict(entry=int(cmd.split()[1]), piece=int(cmd.split()[2]) if len(cmd.split()) > 2 else 0, confirm=True)).encode()
                req = urllib.request.Request(url + 'api/buy', data=body, method='POST', headers={
                    'Origin': base, 'X-Store-Token': token, 'Content-Type': 'application/json'})
            with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=15) as r:   # never a proxy
                self.L('STORE web TESTAID %s -> %d %s' % (cmd, r.status, r.read().decode('utf-8', 'replace')[:300]))
        except Exception as e:
            self.L('STORE web TESTAID %s failed: %r' % (cmd, e))

    def _store_web_open(self):
        srv = stw._SERVER
        if srv is None:
            self.L('STORE web: server not running'); return
        try:
            self.L('STORE web %s' % stw.open_store(srv))   # DELTA 2026-12-08d (HOOKS.md 10): overlay when OF_STORE_OVERLAY=1
        except (OSError, ValueError) as e:
            self.L('STORE web open failed: %r' % (e,))

    def r_store_state(self, m):
        self.store_state = m
        self.L('STORE state: balance %s minions %d mailbox %d' % (m.get('balance'), len(m.get('minions') or []), len(m.get('mailbox') or [])))

    def _store_page_open(self, why):
        if not stp.pages_ready():
            self.L('STORE page refused: pages missing, hash mismatch or not injected by launch_mem (OF_STORE_PAGE)'); return
        if self.__dict__.get('store_page') is not None and self.store_page.open:
            self.L('STORE page reopened (%s): previous session dropped' % why)   # a failed client-side open must not lock it
        self.store_page = stp.StorePageFlow(stf.ep.game_object_id(self.player), stp.load_map(), mail_fallback=stf.enabled('OF_STORE_MAIL'))
        self._store_send(self.store_page.start(), 'store page open via %s (INF: measurement P1/P2)' % why)

    def _store_page_event(self, d):
        pg = self.store_page
        if d['kind'] == 'yield':
            msg, steps = pg.on_yield(d['scene'], d.get('yield_id', 0), d.get('params') or [], self.inv_alloc.next())
            self.L('STORE page %s -> %s' % (pg.notes[-1] if pg.notes else d, msg))
            if msg:
                self.link.send(**msg)
            self._store_send(steps, 'store page refusal')
            return True
        if d['kind'] in ('return', 'return_ext'):
            steps = pg.on_return(d['scene'], d.get('params') or [])
            self.L('STORE page %s' % pg.notes[-1])
            if steps:
                self._store_send(steps, 'store page close')
                self.store_page = None
                self._conditions_release('store page EventFinish')
            return True
        return False

    def r_market_result(self, m): (m.get('accepted') and self.inv_mirror is not None and m.get('changed') and self.inv_mirror.apply(m['changed'], None)); self._store_send(mkf.result_steps(m, log=self.L) if mkf is not None else [], 'market-result %s' % m.get('op'))   # E27 adapt-market
    def r_store_result(self, m):
        pg = self.__dict__.get('store_page')
        if pg is not None and pg.pending is not None and m.get('ctx') == pg.pending['ctx']:
            if m.get('accepted') and self.inv_mirror is not None and m.get('changed'):
                self.inv_mirror.apply(m.get('changed', []), None)
            retry, steps = pg.on_result(m, self.inv_alloc.next)
            if retry:
                self.L('STORE page bag full -> mailbox'); self.link.send(**retry); return
            self._store_send(steps, 'store page result %s' % m.get('reason'))
            if m.get('state'):
                self.store_state = m['state']
            return
        if m.get('accepted') and self.inv_mirror is not None and m.get('changed'):
            self.inv_mirror.apply(m.get('changed', []), None)
        self._store_send(stf.store_result_steps(m, log=self.L), 'store-result %s' % m.get('op'))
        if m.get('op') == 'quote' and m.get('accepted'):
            self.L('STORE quote %s total %s (press again within %ss to buy)' % (m.get('bought'), m.get('total'), stf.CONFIRM_SECONDS))
        self.L('STORE %s %s -> %s balance %s' % (m.get('op'), m.get('entry'), 'accepted' if m.get('accepted') else 'refused: %s' % m.get('reason'), m.get('balance')))
        if m.get('state'):
            self.store_state = m['state']

    def r_mail_result(self, m): amf.on_result(self, m)   # adapt-mail HOOK
    def r_status_off_result(self, m):
        self.L('STATUSOFF rules removed %s of status %s' % (m.get('removed'), m.get('statusId')))
        self._player_status(force=True)

    def r_cast_cancel_result(self, m):
        self.L('CASTCANCEL rules accepted=%s' % m.get('accepted'))

    def rules_id(self, actor_id):
        for rid, a in self.actors.items():
            if a['id'] == actor_id:
                return None if a.get('kind') == 'escort' else rid
        return None

    def actor_id(self, rid):
        if rid is None:
            return INVALID
        if rid == self.rules_player:
            return self.player
        a = self.actors.get(rid)
        return a['id'] if a else INVALID

    # ---- rules -> client
    def _finish_zone_level(self):
        with self.lock:
            self.in_world = True; self.zoning = False
            held = self.__dict__.pop('_held_level', None)
            if held and held[0] == self.rules_player:
                self.r_level(held[1])
            pending = self.__dict__.pop('_held_travel', None)
            if pending and pending[0] == self.rules_player:
                _, state, ticket = pending
                if ticket is None or self._owns_travel_ticket(ticket):
                    self.r_travel_state(state)

    def on_rules(self, m):
        if sq.on_result(self, m): return
        t = m.get('type')
        if t in ('entered', 'zone'):
            with self.lock:
                player = m.get('characterId', self.rules_player)
                if player != self.rules_player:
                    if self.__dict__.get('_escort'):
                        self.r_despawn(self._escort)
                    self._reset_travel_sync()
                self.rules_player = player
            if m.get('hpMax'):
                self.player_hp_max = int(m['hpMax'])      # E21: town and field share the rules' level max HP
            if t == 'zone':
                self.zone_change(m)
            return
        if t == 'log':
            self.L('RULES %s' % m.get('text')); return
        if t == 'saucer-result' and gsf is not None and gsf.on(): gsf.on_host(self, m); return   # E27 wire-gold-saucer: log only (window / MGP display OPEN)
        if t == 'th-result' and thf is not None and thf.on(): thf.on_host(self, m); return   # E27 c5-sys-treasure-hunt: log + SystemLogMessage 488 only (chest/marker OPEN)
        if t == 'tribe-result' and btf is not None and btf.on(): btf.on_host(self, m); return   # E27 c5-sys-beast-tribes: log only (display OPEN)
        if t == 'mode':
            self.L('RULES mode auto=%s allies=%s' % (m.get('auto'), m.get('allies'))); return
        if t == 'level' and os.environ.get('OF_ZONE_LEVEL') == '1':
            with self.lock:
                if not self.in_world or self.zoning:
                    self.c.zs.chara['level'] = int(m['level'])
                    self._held_level = (self.rules_player, dict(m))
                else:
                    self.r_level(m)
            return
        if t == 'travel-state':
            with self.lock:
                if self.link is not None and self.link.conn is not self:
                    return
                ticket = None
                if 'requestId' in m:
                    ticket = self.__dict__.get('_travel_login_ticket')
                    if not self._owns_travel_ticket(ticket) or ticket.result is not m:
                        return
                    self.__dict__.pop('_travel_login_ticket', None)
                if not self.in_world or self.zoning:
                    if not m.get('error'):
                        self._held_travel = (self.rules_player, m, ticket)
                else:
                    self.r_travel_state(m)
            return
        if t == 'travel-result' and m.get('waterMode') == 'loan' and (not self.in_world or self.zoning):
            # The initial loan follows zone on the same stream, before the
            # client's FinishZoning. Most other messages are dropped here.
            with self.lock:
                self.r_travel_result(m)
            return
        if t == 'stats' and (not self.in_world or self.zoning):
            with self.lock:      # E21: stats sent before the world/zone is up are kept for FinishZoning (were dropped, MEASURED e21-ecc batch 5)
                self.r_stats(m)
            return
        if not self.in_world or self.zoning:
            return
        with self.lock:
            getattr(self, 'r_' + t.replace('-', '_'), self.r_unknown)(m)

    def r_inv_result(self, m):
        op = self.inv_pending.pop(m.get('ctx'), None)
        if op is None:
            self.L('INVENTORY result for an unknown ctx %s ignored' % m.get('ctx'))
            return
        if m.get('accepted') and self.inv_mirror is not None:
            self.inv_mirror.apply(m.get('changed', []), m.get('itemLevel'))
        if op.get('server_side'):      # E13 test aid: the client did not request it, so every slot is sent and nothing is acked
            seq = flow.reply_to_server_change(m, class_job=CLASSJOB.get(m.get('job'), self.a.char_class), log=self.L)
            self._inv_send(seq)
            self.L('INVTEST TESTAID result %s %s -> %s' % ('accepted' if m.get('accepted') else 'refused: %s' % m.get('reason'),
                                                         m.get('changed'), [n for n, _, _ in seq]))
            return
        seq = flow.reply_to_result(op, m, player_actor=self.c.actor, ctx_alloc=self.inv_alloc,
                                   class_job=CLASSJOB.get(m.get('job'), self.a.char_class), log=self.L)
        self._inv_send(seq)
        self.L('INVENTORY %s ctx %#x %s -> %s' % (op['kind_name'], op['ctx'], 'accepted' if m.get('accepted') else 'refused: %s' % m.get('reason'),
                                                 [n for n, _, _ in seq]))

    def r_e27_repair_result(self, m): e27rm is not None and e27rm.on_rules(self, m)   # E27 wire-repair-materia: 835 per repaired slot
    r_gather_result = lambda self, m: e27gather.bridge_host(self, m) if e27gather is not None else self.r_unknown(m)   # E27 wire-gathering (HOOKS.md P3): the rules host gather-result
    def r_inv_loot(self, m):
        if self.inv_mirror is not None and m.get('accepted', True):
            self.inv_mirror.apply(m.get('changed', []), m.get('itemLevel'))
        seq = flow.loot_packets_from(m, self.L)
        self._inv_send(seq)
        self.L('INVENTORY gain %s drops %s -> %s' % (m.get('source'), m.get('drops'), [n for n, _, _ in seq]))

    def r_inv(self, m):
        self.inv_mirror = flow.InventoryMirror(m)

    def r_quest_state(self, m):
        if not m.get('error'):
            if self.__dict__.get('quest_states', 0):
                self._refresh_content()
            self._world_gates(m)                    # E19 world tasks 3/4 (before any return: also in a territory without an NPC file)
        refresh = self.__dict__.get('quest_states', 0) > 1      # not the zone-in sync: a quest-grant / completion / level-up refresh
        if not self._events_on():
            return
        if self.evmirror is None:
            self.evmirror = evf.QuestMirror()
        self.evmirror.apply_sync(m)
        fresh_flow = self.evflow is None
        if self.evflow is None:
            self.evflow = self._events_build()
            if self.evflow is None:
                return
        if evf.e27gc.on():
            evf.e27gc.restore_membership(self.evflow, self.evmirror.completed)
        for name, op, payload in self.evmirror.login_packets():
            if name == 'QuestCompleteList':
                payload = self._patch_503(payload)     # E17 fly quests + E19 trait quests: the login / quest-sync 503 (the path the client actually gets)
            if name == 'QuestCompleteList' and os.environ.get('OF_TEST_503_EXTRA') and ffl is not None:
                # E18 TEST AID (labelled, measurement only, never Play-Original): extra quests marked complete in the 503 packet only, e.g. 66260
                # 「克拉克希奧的決心」 = TC MountSpeed rows 7/8/11/12 (141 TerritoryType MountSpeed 12), to measure whether the client raises the
                # ground mount speed from its own complete list (INFERRED, like MountFlyingCondition). The save and the quest mirror never change.
                extra = [int(x) for x in os.environ['OF_TEST_503_EXTRA'].split(',') if x.strip().isdigit()]
                payload = ffl.patch_complete_list(payload, extra)
                self.L('TEST AID OF_TEST_503_EXTRA: 503 marks %s complete (packet only)' % extra)
            self.c.ipc(name, payload, opcode=op)
        if refresh and os.environ.get('OF_CLASSINFO_REFRESH', '1') != '0':
            self._refresh_class_info('after quest-state #%d (503 resent)' % self.quest_states)      # E19 world task 4
        self._events_spawn()
        if rwp is not None and rwp.spawn_on():     # E26-ranges: OF_ROOM_WARP_SPAWN=1 only (door EObjs, in case the client does not place them)
            rwp.spawn_doors(self)
        if fresh_flow and not m.get('error') and (66282 in self.evmirror.active or 66337 in self.evmirror.active or 65620 in self.evmirror.active or 65611 in self.evmirror.active or 66050 in self.evmirror.active or 66053 in self.evmirror.active or 66488 in self.evmirror.active or 66055 in self.evmirror.active or 66057 in self.evmirror.active or 70057 in self.evmirror.active or 70058 in self.evmirror.active):
            arrival = self.evflow.letter_arrival() or self.evflow.manor_arrival() or self.evflow.toto_arrival() or (65611 in self.evmirror.active and self.evflow.snow_arrival()) or (65620 in self.evmirror.active and self.evflow.ice_arrival()) or self.evflow.sands_arrival() or self.evflow.vigil_arrival() or self.evflow.garuda_arrival() or self.evflow.escape_arrival() or (70057 in self.evmirror.active and self.evflow.archon_arrival()) or self.evflow.finale_arrival()
            if arrival is not None:
                self._events_apply(arrival)

        if fresh_flow and not m.get('error') and 66726 in self.evmirror.active and not self.evflow.open:
            arrival = self.evflow.moogle_arrival()
            if arrival is not None:
                self._events_apply(arrival)

        if fresh_flow and not m.get('error') and 69421 in self.evmirror.active and not self.evflow.open:
            arrival = self.evflow.thunder_arrival()
            if arrival is not None:
                self._events_apply(arrival)

        if fresh_flow and not m.get('error') and not self.evflow.open:
            batch = getattr(self.evflow.plans, 'msq_runtime', None)
            if batch is not None:
                arrival = batch.arrival(self.evflow)
                if arrival is not None:
                    self._events_apply(arrival)

    def r_quest_result(self, m):
        if m.get('accepted'):
            self._refresh_content()
        if qbp is not None and qbp.on_rules(self, m): return   # E28 qb-entry-ct9003 (OF_QB_PROMPT=1 only): the battle-check answer
        if (rgf is not None and self.evflow is not None and m.get('questId')==65589 and m.get('op')=='range'
                and (self.evflow.plans.get(65589) or {}).get('trial')):
            if self.evflow.table.territory==156:
                rgf.fourth_reply(self,m)
            return
        self._events_rules(m)
        if (rgf is not None and self.evflow is not None and m.get('questId') == 66541 and m.get('op') == 'range'
                and not m.get('accepted')):
            tracker = rgf.tracker_of(self.evflow)
            for tag in list(tracker.sent):
                if tag[0] == 66541:
                    tracker.sent.pop(tag)
        if (rgf is not None and self.evflow is not None and m.get('questId') in (66216,66217,66218)
                and m.get('op')=='range' and m.get('accepted') is False
                and (self.evflow.plans.get(m['questId']) or {}).get('trial')):
            tracker=rgf.tracker_of(self.evflow)
            for tag in list(tracker.sent):
                if tag[0]==m['questId']:
                    tracker.sent.pop(tag)
                    tracker.client_seen.discard(tag)
                    tracker.inside_since.pop(tag,None)
        if (rgf is not None and self.evflow is not None and m.get('questId')==66728
                and m.get('op')=='range' and self.evflow.table.territory==140
                and (self.evflow.plans.get(66728) or {}).get('trial')):
            tracker=rgf.tracker_of(self.evflow)
            active=self.evflow.mirror.active.get(66728) or {}
            seq=active.get('seq')
            if seq in (3,4,5,6):
                site,scene=rgf.WHITE_TRAIL[seq]
                key=(66728,seq,site)
                if tracker.sent.get(key)=='server-pos':
                    if (m.get('accepted') and (m.get('entry') or {}).get('quest')==66728
                            and active.get('trailStarted')==1):
                        tracker.sent[key]='confirmed'
                        if not self.evflow.open:
                            self._events_apply(self.evflow.ambush_notice(66728,site,scene))
                    else:
                        tracker.sent.pop(key,None)
        if (rgf is not None and self.evflow is not None and m.get('questId')==66895
                and m.get('op')=='range' and self.evflow.table.territory==138
                and (self.evflow.plans.get(66895) or {}).get('trial')):
            sent=rgf.tracker_of(self.evflow).sent
            active=self.evflow.mirror.active.get(66895) or {}
            seq=active.get('seq')
            for site,scene in rgf.GATE_SCENES.get(seq,{}).items():
                key=(66895,seq,site)
                if sent.get(key)!='server-pos':
                    continue
                if (m.get('accepted') and (m.get('entry') or {}).get('quest')==66895
                        and active.get('gateRange')==site):
                    sent[key]='confirmed'
                    if not self.evflow.open:
                        self._events_apply(self.evflow.ambush_notice(66895,site,scene))
                else:
                    sent.pop(key,None)
        if (rgf is not None and self.evflow is not None and m.get('questId')==65610
                and m.get('op')=='range' and self.evflow.table.territory==155
                and (self.evflow.plans.get(65610) or {}).get('trial')):
            sent=rgf.tracker_of(self.evflow).sent
            key=(65610,1,5099943)
            active=self.evflow.mirror.active.get(65610) or {}
            if sent.get(key)=='server-pos':
                if (m.get('accepted') and (m.get('entry') or {}).get('quest')==65610 and active.get('seq')==1
                        and active.get('strikeStarted')==active.get('strikeWave')==1 and active.get('strikeKills')==0):
                    sent[key]='confirmed'
                    if not self.evflow.open:
                        self._events_apply(self.evflow.ambush_notice(65610,5099943,2))
                else:
                    sent.pop(key,None)
        if (rgf is not None and self.evflow is not None and m.get('questId')==65613
                and m.get('op')=='range' and self.evflow.table.territory==155
                and (self.evflow.plans.get(65613) or {}).get('trial')):
            sent=rgf.tracker_of(self.evflow).sent
            key=(65613,5,5040702)
            active=self.evflow.mirror.active.get(65613) or {}
            if sent.get(key)=='server-pos':
                if (m.get('accepted') and (m.get('entry') or {}).get('quest')==65613 and active.get('seq')==5
                        and active.get('harriersStarted')==1 and active.get('harriersKills')==0):
                    sent[key]='confirmed'
                    if not self.evflow.open:
                        self._events_apply(self.evflow.ambush_notice(65613,5040702,25))
                else:
                    sent.pop(key,None)
        if (rgf is not None and self.evflow is not None and m.get('questId')==66995
                and m.get('op')=='range' and self.evflow.table.territory==155
                and (self.evflow.plans.get(66995) or {}).get('trial')):
            sent=rgf.tracker_of(self.evflow).sent
            key=(66995,3,4867918)
            active=self.evflow.mirror.active.get(66995) or {}
            if sent.get(key)=='server-pos':
                if (m.get('accepted') and (m.get('entry') or {}).get('quest')==66995 and active.get('seq')==3
                        and active.get('frostStarted')==1 and active.get('frostKills')==0):
                    sent[key]='confirmed'
                    if not self.evflow.open:
                        self._events_apply(self.evflow.ambush_notice(66995,4867918,6))
                else:
                    sent.pop(key,None)
        if (rgf is not None and self.evflow is not None and m.get('questId')==66894
                and m.get('op')=='range' and self.evflow.table.territory==138
                and (self.evflow.plans.get(66894) or {}).get('trial')):
            tracker=rgf.tracker_of(self.evflow)
            key=(66894,2,4628585)
            active=self.evflow.mirror.active.get(66894) or {}
            if (m.get('accepted') and (m.get('entry') or {}).get('quest')==66894
                    and active.get('seq')==2 and active.get('scoutsStarted')==1):
                if tracker.sent.get(key)=='server-pos':
                    tracker.sent[key]='confirmed'
                    if not self.evflow.open:
                        self._events_apply(self.evflow.ambush_notice(66894,4628585,5))
            else:
                tracker.sent.pop(key,None)
        if (rgf is not None and self.evflow is not None and m.get('questId')==69410
                and m.get('op')=='range' and self.evflow.table.territory==137
                and (self.evflow.plans.get(69410) or {}).get('trial')):
            tracker=rgf.tracker_of(self.evflow)
            key=(69410,5,8308399)
            active=self.evflow.mirror.active.get(69410) or {}
            if (m.get('accepted') and (m.get('entry') or {}).get('quest')==69410
                    and active.get('seq')==5 and active.get('chaseStarted')==1):
                if tracker.sent.get(key)=='server-pos':
                    tracker.sent[key]='confirmed'
                    if not self.evflow.open:
                        self._events_apply(self.evflow.ambush_notice(69410,8308399))
            else:
                tracker.sent.pop(key,None)
        if (rgf is not None and self.evflow is not None and m.get('questId')==66335
                and m.get('op')=='range' and self.evflow.table.territory==154
                and (self.evflow.plans.get(66335) or {}).get('trial')):
            tracker=rgf.tracker_of(self.evflow)
            key=(66335,1,4299594)
            active=self.evflow.mirror.active.get(66335) or {}
            if (m.get('accepted') and (m.get('entry') or {}).get('quest')==66335
                    and active.get('seq')==1 and active.get('joinStarted')==1):
                if tracker.sent.get(key)=='server-pos':
                    tracker.sent[key]='confirmed'
                    if not self.evflow.open:
                        self._events_apply(self.evflow.ambush_notice(66335,4299594))
            else:
                tracker.sent.pop(key,None)
        if (rgf is not None and self.evflow is not None and m.get('questId')==66255
                and m.get('op')=='range' and self.evflow.table.territory==152
                and (self.evflow.plans.get(66255) or {}).get('trial')):
            tracker=rgf.tracker_of(self.evflow)
            key=(66255,3,4289786)
            active=self.evflow.mirror.active.get(66255) or {}
            if (m.get('accepted') and (m.get('entry') or {}).get('quest')==66255
                    and active.get('seq')==3 and active.get('supplyStarted')==1):
                if tracker.sent.get(key)=='server-pos':
                    tracker.sent[key]='confirmed'
                    if not self.evflow.open:
                        self._events_apply(self.evflow.ambush_notice(66255,4289786))
            else:
                tracker.sent.pop(key,None)
        if (rgf is not None and self.evflow is not None and m.get('questId')==66157
                and m.get('op')=='range' and m.get('accepted') is False
                and (self.evflow.plans.get(66157) or {}).get('trial')):
            rgf.tracker_of(self.evflow).sent.pop((66157,2,4102016),None)
        if (rgf is not None and self.evflow is not None and m.get('questId') in rgf.AMBUSHES and m.get('op') == 'range'
                and self.evflow.table.territory == (156 if m['questId']==66538 else 155) and (self.evflow.plans.get(m['questId']) or {}).get('trial')):
            tracker = rgf.tracker_of(self.evflow)
            key = (m['questId'], 1, rgf.AMBUSHES[m['questId']][0])
            if m.get('accepted') and tracker.sent.get(key) == 'server-pos':
                tracker.sent[key] = 'confirmed'
                if not self.evflow.open:
                    self._events_apply(self.evflow.ambush_notice(key[0], key[2]))
            elif m.get('reason') in ('outside-rider-range', 'outside-cargo-range', 'outside-snow-range'):
                tracker.sent.pop(key, None)
        if qbp is not None: qbp.after_rules(self, m)           # E28: refusal line after a refused prompt Yes (OF_QB_PROMPT=1 only)

    def r_quest_update(self, m):
        if not m.get('error'):
            self._refresh_content()
        self._events_rules(m)

    def r_shop_result(self, m):
        self._events_rules(m)

    def r_aetheryte_result(self, m):
        self._events_rules(m)

    def r_craft_result(self, m): return e27c.on_result(self, m) if e27c is not None else self.r_unknown(m)   # E27 wire-crafting (off: r_unknown as before)
    def r_craft_state(self, m): return e27c.on_state(self, m) if e27c is not None else self.r_unknown(m)     # E27 wire-crafting (off: r_unknown as before)
    def r_unknown(self, m):
        self.L('RULES unhandled %s' % json.dumps(m, ensure_ascii=False)[:300])

    def r_quest_battle_enter(self, m):     # E27 quest-battle: the rules send it only with OF_QUEST_BATTLE=instance
        if qbf is None or not qbf.on_enter(self, m):
            # E28 (E27 review S5): the rules already moved the character into the battle; a front that cannot zone it (no qb lane, or not in
            # instance mode) asks for the return at once instead of leaving the player in a battle the client never entered
            self.r_unknown(m)
            if self.link is not None:
                self.L('QB enter not served by this front (qb_front %s): the rules are asked to return the character (quest-battle-op leave, mode front-off)'
                       % ('missing' if qbf is None else 'off'))
                self.link.send(type='quest-battle-op', ctx=0, op='leave', mode='front-off')

    def _qb60_pickup(self, st, m):
        import event_packets as ep
        if (st.qb != 60 or st.territory != 301 or st.completed or getattr(st, 'rosary', None)
                or m.get('questBattleId') != 60 or m.get('layout') != 4285063
                or m.get('eobj') != 2002279 or not m.get('battle')):
            return
        used = {e['index'] for e in (self.__dict__.get('duty_eobjs') or {}).values()}
        idx = next((i for i in range(39, self.DUTY_EOBJ_LOWEST-1, -1) if i not in used), None)
        if idx is None:
            self.L('QB60 no object slot for rosary')
            return
        aid = _SpawnAlloc(self).take_id()
        op, pl = ep.object_spawn(idx, ep.OBJECT_KIND['EventObj'], m['eobj'], aid, tuple(m['position']),
                                 rotation=e3.quant_rot(0.0), layout_id=m['layout'], event_id=0, targetable=0)
        self.c.ipc('ObjectSpawn', pl, opcode=op)
        st.rosary = (aid, m['battle'])
        self.L('QB60 rosary 4285063 entity %#x' % aid)

    def r_quest_battle_state(self, m):     # E27 quest-battle
        if qbf is None or not qbf.on_state(self, m): return self.r_unknown(m)

    # ---- E16 duty (lane-duty merge, OF_DUTY=1). CODE ONLY, never run live. The rules host (DutyHost) owns registration, party fill, bosses,
    # coffers and the return; the front only zones the client into the instance territory. "return" needs nothing here: the host's normal
    # travel arrival sends a 'zone' message. E20: the director chain is below (_duty_zone_in .. _director_test); the duty pop window and the
    # party list for NPC members stay measurement items.
    def _duty_on(self):
        return os.environ.get('OF_DUTY') == '1'

    def _refresh_content(self):
        link = self.__dict__.get('link')
        if (self.__dict__.get('_content_owner') is not None and hasattr(link, 'request_content')
                and self.in_world and not self.zoning and not self.__dict__.get('in_duty_zone')):
            link.request_content(self)

    def _apply_content_list(self, message):
        rows = dwr.content_rows(message)
        if rows is None:
            self.L('DUTY ignored unavailable or invalid list')
            return
        old = self._content_rows
        for row in sorted(rows ^ old):
            enabled = int(row in rows)
            self.c.ipc('ActorControlSelf', e3.p_acs(ddr.CAT_UNLOCK_INSTANCE_CONTENT, row, enabled))
            self.L('DUTY content update IC %d available %d' % (row, enabled))
        self._content_rows = rows

    def r_duty_state(self, m):
        if not self._duty_on():
            return self.r_unknown(m)
        self.L('DUTY state unlocked %s cleared %s active %s' % (m.get('unlocked'), m.get('cleared'), m.get('active')))

    def r_duty_update(self, m):
        self.r_duty_state(m)

    def r_duty_result(self, m):
        if not self._duty_on():
            return self.r_unknown(m)
        self.L('DUTY result %s' % json.dumps(m, ensure_ascii=False)[:400])
        if dwr is not None and dwr.on_result(self, m): return   # E26-duty: Duty Finder results (ctx 0x4446) with the finder token
        if m.get('action') == 'enter' and m.get('accepted', True):
            z = self.duty_enter_zone(m)
            if z is not None:
                if m.get('timeLimitMin') is not None:
                    z['_timeLimitMin'] = m['timeLimitMin']
                # zone_change takes self.lock and this handler runs under it: hand over to a timer thread (same pattern as the travel lane)
                tm = threading.Timer(0.0, self._duty_zone_in, args=(z,)); tm.daemon = True; tm.start()
            return
        if not m.get('accepted', True):
            # A refused inventory grant never goes through the successful award/fade path.
            if m.get('op') == 'coffer' and os.environ.get('OF_E27_LOOT_COFFERS') == '1':
                import e27_loot_coffers_front
                e27_loot_coffers_front.hold_chest(self, self.__dict__.get('duty_director'), m)
            return
        self._director_on_result(m)

    # ---- E20 duty Director chain (duty_director.py; work/lane-instance-wire/findings.md A). OF_DUTY=1 only. Every packet is logged 'DIRECTOR'.
    #   enter: InitZone -> ACS 100 | client CT 801 -> 834 | client FinishZoning in the instance -> ACS 109 0x40000001 {timeLimit s}
    #   clear award -> ACS 109 0x40000002 {WinBGM} (OF_DUTY_CLEAR_VARIANT=3: 0x40000003 {1}; 23: both) -> ACS 130 -> ACS 131 -> 240 chest
    #   coffer award -> 240 when no chest stands, then 926 after OF_DUTY_TREASURE_FADE_S (default 6 s; the award comes ~8 ms after the command)
    #   wipe -> ACS 109 0x40000005, OF_DUTY_WIPE_RESTART_S later (default 6 s) ACS 109 0x40000006 | leave return -> ACS 101 before the zone message
    def _dsend(self, pkts, why):
        for k in pkts:
            self.c.ipc(k.name, k.payload, opcode=k.opcode)
            self.L('DIRECTOR send %s %s(op %s, %d B) %s [%s] (%s)' % (k.tag, k.name, k.opcode if k.opcode is not None else 'own', len(k.payload),
                                                                      k.payload.hex(), k.label, why))

            sas = self.__dict__.get('duty_sas')
            st = self.__dict__.get('duty_director')
            if (sas is not None and getattr(st,'cfc',None)==4 and k.name=='ActorControlSelf'
                    and len(k.payload)>=12 and struct.unpack_from('<HxxII',k.payload)==(109,st.handler,0x40000001)):
                self._sas_do(sas.commence(), 'CFC4 entrance release after DutyCommence')

    def _duty_zone_in(self, z):
        if dwr is not None: dwr.pre_zone(self, z)   # E26-duty spawnid (never raises)
        self.zone_change(z)
        with self.lock:
            if ddr is None or not self._duty_on():
                return
            try:
                st = (qbf.state_for(self, z) if qbf is not None else None) or ddr.DirectorState(int(z.get('_duty') or 0), territory=int(z['territory']),
                                       time_limit_s=int(z['_timeLimitMin']) * 60 if z.get('_timeLimitMin') is not None else None)
            except (OSError, ValueError, KeyError) as e:
                self.L('DIRECTOR not started: %r' % e); return
            if getattr(st, 'cfc', None) == 72:
                st.host_instance = z.get('_trialInstance')
            self.duty_director = st
            self.L('DIRECTOR begin %s' % st.describe())
            if st.row <= 0:
                self.L('DIRECTOR no InstanceContent row for cfc %d: ACS 100 not sent' % st.cfc); return
            if dwr is not None and dwr.defer_init(self, st): return   # E26-duty acs-late: sent after the duty PlayerSpawn instead
            self._dsend(st.init(), 'after the instance InitZone (the client queues it until the map is ready: MEASURED-STATIC)')

    def _duty_client_trigger(self, p):
        if ddr is None or not self._duty_on() or len(p) < 0x14:
            return
        st = self.__dict__.get('duty_director')
        cmd, = struct.unpack_from('<H', p, 0)
        p1, p2, p3, p4 = struct.unpack_from('<IIII', p, 4)
        if cmd in ddr.CT_LOGGED:
            self.L('DIRECTOR client CT %d p1 %#x p2 %#x p3 %#x p4 %#x raw %s (director %s)' % (cmd, p1, p2, p3, p4, p[:0x20].hex(),
                                                                                                '%#x' % st.handler if st else 'none'))
        if cmd == e3.TRIGGER_FINISH_ZONING and self.__dict__.pop('lift_sync_pending', False):
            self._refresh_class_info('duty left: level sync lifted (REF Kawari zone change synced_level = None)', synced=0)
        if st is None:
            return
        with self.lock:
            if qbf is not None and qbf.on_trigger(self, cmd, p1, p2, st): return   # E27 quest-battle (QuestBattleDirector only)
            if cmd == ddr.CT_DIRECTOR_INIT_RETURN:
                self._dsend(st.on_init_return(p1), 'client CT 801 p1 %d' % p1)
            elif cmd == e3.TRIGGER_FINISH_ZONING:
                if int(self.a.territory) != st.territory:
                    self.L('DIRECTOR FinishZoning in territory %s, not the duty %d: director state dropped' % (self.a.territory, st.territory))
                    self.duty_director = None
                else:
                    if os.environ.get('OF_DUTY_BOUND', '1') != '0':
                        held = dict(self.__dict__.get('cond_held') or {})
                        for i, mask in COND_BOUND_BY_DUTY:
                            held[i] = held.get(i, 0) | mask
                        self.cond_held = held
                        self._conditions_release('duty instance: BoundByDuty 9 + BoundByDuty56 28 held (REF Kawari)', hold_update=True)
                    self._duty_spawn_eobjs(st)
                    self._duty_level_sync(st)
                    if not st.commenced and st.inited:
                        if os.environ.get('OF_DUTY_INTRO', '1') != '0':
                            # E24: DutyCommence follows the director intro's EventReturn (REF Kawari ReadyToCommence); fallback after 8 s
                            self._director_later(self.DUTY_INTRO_WATCHDOG_S, st, lambda: self._duty_intro_watchdog(st), 'intro watchdog')
                            self._director_later(self.DUTY_INTRO_FALLBACK_S, st, lambda: self._duty_intro_fallback(st),
                                                 'intro fallback: no intro return in %d s' % self.DUTY_INTRO_FALLBACK_S)
                        else:
                            if st.init_return is None:
                                self.L('DIRECTOR commence before any CT 801 (DirectorVars not sent yet)')
                            self._dsend(st.commence(), 'client FinishZoning in the instance')
            elif cmd == ddr.CT_LEAVE_DUTY and self.link is not None:
                # MEASURED-STATIC 0xb570e0 sends CT 819 from the client's own Leave Duty; p1 = forced, the UI confirm sends 0 (work/e26/ref/duty.md). Same rules op as the test aid.
                self.L('DIRECTOR client CT 819 -> rules duty-op leave')
                self.link.send(type='duty-op', ctx=0, op='leave', mode='alone')

    def _duty_treasure_click(self, p):
        """E24: the player clicked a chest (op 383 = entity of our 240 CreateTreasure). Once per chest: 940 OpenTreasure (lid opens,
        MEASURED-STATIC layout), then the rules `duty-op coffer` without an index (= the next unopened coffer row); the award
        answer sends 926 TreasureFadeOut after OF_DUTY_TREASURE_FADE_S (_director_on_result). Repeated clicks are logged only."""
        if len(p) < 4:
            return
        ent, = struct.unpack_from('<I', p, 0)
        with self.lock:
            st = self.__dict__.get('duty_director')
            t = st.treasures.get(ent) if st is not None else None
            if t is None:
                self.L('TREASURE click op 383 entity %#x: no chest of ours (director %s)' % (ent, 'on' if st else 'off')); return
            if t.get('faded') or t.get('opened'):
                self.L('TREASURE click op 383 entity %#x: already opened' % ent); return
            t['opened'] = True
            self._dsend(st.open_treasure(ent), 'client chest click op 383')
            if self.link is not None:
                self.link.send(type='duty-op', ctx=0, op='coffer')
            self.L('TREASURE click op 383 entity %#x -> 940 OpenTreasure + rules duty-op coffer (next unopened)' % ent)

    # ---- E24 duty EObj / director-event foundation (coordinator 2026-12-08: owner had nothing to click to leave). OF_DUTY=1 only.
    # Sources: EObj positions data/original-client/duties/cfc-<n>.json eventObjects (client_layout, LGB); EObj Data + GimmickAccessor type
    # data/original-client/duties/eobj-gimmicks.json (TC sheets, work/e24/tools/sheetq/gen_duty_eobjs.py); flow REF Kawari
    # events/gimmick.rs (Talk -> EventPlay scene 1 HIDE_HOTBAR; return params[0] == 0 = "yes" for DutyExit) and server/main.rs
    # PlayInitialCutscene (director EnterTerritory -> scene 1, flags 0xC53A401, params [0,0,0,5,14400,0,0,0,0,0,limit s,settings]).
    # Spawned now: gimmick types 5 Shortcut and 6 DutyExit (no director state needed). Walls, doors, keys, coral, switch, ripples need the
    # Sastasha director sequence (REF Kawari content/s1d1_re.lua): not spawned until that stage, because closed doors without the key flow
    # would block the route (OF_DUTY_EOBJS=all spawns every row for a look).
    DUTY_GIMMICK_SPAWN = (5, 6)
    DUTY_EOBJ_LOWEST = 8          # E25: object indices 39..8 for EObjs; 0..7 stay for the 240 treasures (implementation_choice)

    def _duty_eobj_state(self, gtypes, state, why):
        """E25: ActorControl 106 SetEventState (REF Kawari actor_control.rs:320, TC switch has 106: lane-instance-wire findings) from the
        object entity: 0 shows, 7 hides. Used to show the exit (and shortcut) on the duty clear (Kawari complete_duty -> ShowEObj)."""
        for aid, e in (self.__dict__.get('duty_eobjs') or {}).items():
            if e.get('gtype') in gtypes and e.get('shown') != (state == 0):
                self.send('ActorControl', e3.p_actor_control(106, state), src=aid)
                e['shown'] = state == 0
                self.L('DUTY EOBJ state %s %s -> %d (AC 106, %s)' % (e['base'], e['name'], state, why))
    DUTY_INTRO_FLAGS = 0xC53A401

    def _duty_gimmicks(self):
        g = self.__dict__.get('_duty_gimmick_doc')
        if g is None:
            try:
                with open(os.path.join(ddr.DUTY_DATA, 'eobj-gimmicks.json'), encoding='utf-8') as source:
                    g = json.load(source)['eobjs']
            except (OSError, ValueError, KeyError) as e:
                self.L('DUTY EOBJ gimmick table missing: %r' % e); g = {}
            self._duty_gimmick_doc = g
        return g

    def _duty_not_targetable(self, st, sas, base, meta):
        # ObjectSpawn byte 2 is inverted. In the live isolation run, the
        # dropped key inherited Target=false even though its accessor is Talk.
        override = os.environ.get('OF_DUTY_EOBJ_BYTE2')
        if override is not None:
            return int(override)
        if (st.cfc == 4 and st.territory == 1036 and sas is not None
                and os.environ.get('OF_DUTY_EOBJ_HANDLER') == 'coral'
                and base in sas.d['keys'].values()
                and meta.get('eventHandler') and (meta.get('gimmickAccessor') or {}).get('type') == 1):
            return 0
        return 0 if meta.get('target', True) else 1

    def _duty_spawn_eobjs(self, st):
        import event_packets as ep
        if getattr(st, 'eobjs_spawned', False):
            return
        st.eobjs_spawned = True
        try:
            with open(os.path.join(ddr.DUTY_DATA, 'cfc-%d.json' % st.cfc), encoding='utf-8') as source:
                doc = json.load(source)
        except (OSError, ValueError) as e:
            self.L('DUTY EOBJ no duty file for cfc %d: %r' % (st.cfc, e)); return
        gim = self._duty_gimmicks(); every = os.environ.get('OF_DUTY_EOBJS') == 'all'
        self.duty_eobjs = {}
        sas = self._sas_begin(st)
        skip_at_entry = sas.entry_skips() if sas is not None else set()
        every = every or sas is not None
        alloc = _SpawnAlloc(self); sent = skipped = 0
        # E25 (work/e25a/research/duty-client.md, REF Kawari zone.rs/spawn_object.rs + ClientStructs 40 EventObject slots): ObjectSpawn
        # indices are their own pool 0..39 (shared with the 240 treasures, which count up from 0), not the actor pool 1..199. E24 spawned
        # all 40 EObjs at actor indices up to ~45 and the client froze on the loading screen (cause INFERRED). EObjs now take 39 downwards,
        # at most DUTY_EOBJ_SLOTS of them; zone-in spawns only PopType 1 rows (TC EObj Column2, Kawari rule). OF_DUTY_EOBJ_POOL=actor = E24.
        pool = os.environ.get('OF_DUTY_EOBJ_POOL', 'object')
        hidden_exit = os.environ.get('OF_DUTY_EXIT_HIDDEN', '1') != '0'
        for o in doc.get('eventObjects') or []:
            g = gim.get(str(o['eobjBase'])) or {}
            ga = g.get('gimmickAccessor') or {}
            if not every and ga.get('type') not in self.DUTY_GIMMICK_SPAWN:
                skipped += 1; continue
            if o['eobjBase'] in skip_at_entry:
                self.L('DUTY EOBJ skip %s: no EObjName and no director use (director-%d.json skipAtEntry)' % (o['eobjBase'], st.cfc))
                skipped += 1; continue
            if every and int(g.get('popType') or 1) != 1:
                self.L('DUTY EOBJ skip %s %s: PopType %s (spawned later by the director, Kawari)' % (o['eobjBase'], o.get('tcName'), g.get('popType')))
                skipped += 1; continue
            if pool == 'actor':
                got = alloc.take()
            else:
                idx = 39 - len(self.duty_eobjs)
                got = (idx, alloc.take_id()) if idx >= self.DUTY_EOBJ_LOWEST else None
            if got is None:
                self.L('DUTY EOBJ no spawn index for %s (%s pool full)' % (o['eobjBase'], pool)); skipped += 1; continue
            idx, aid = got
            rot = e3.quant_rot(float(o.get('rotationRad') or 0.0))
            # E24 (batch 8, MEASURED): the owner clicked the exit circle but the client never selected it (ClientTrigger 3 target set named
            # the chest and other actors, never 0x40000010). Byte 2 is `not_targetable` in REF Kawari SpawnObject (= !EObj.Target); we sent 1.
            # E25 Kawari fidelity (each a switch): handler 0 (the client takes the EObj's own Data; OF_DUTY_EOBJ_HANDLER=1 = E24 handler id),
            # bind_layout_id = LGB boundInstanceId, not_targetable = !Target (TC EObj Column16; OF_DUTY_EOBJ_BYTE2 overrides), exit and
            # shortcut spawned hidden (event_state 7) and shown with ActorControl 106 state 0 by the director (exit on clear).
            not_targetable = self._duty_not_targetable(st, sas, o['eobjBase'], g)
            if sas is not None and sas.gate_enabled and o['eobjBase'] == 2000182:
                not_targetable = 1
            ripple = sas is not None and o['eobjBase'] in sas.ripples
            hide = ripple or (hidden_exit and ga.get('type') in (5, 6))
            handler = int(g.get('eventHandler') or 0)
            # Live4: selection only, no Talk for memo or coral. Limit the handler probe to the current puzzle.
            probe = (st.cfc == 4 and sas is not None and os.environ.get('OF_DUTY_EOBJ_HANDLER') == 'coral'
                     and (ripple or o['eobjBase'] == sas.d['memo'][sas.color] or o['eobjBase'] in sas.d['coral'].values()))
            wire_id = handler if probe or os.environ.get('OF_DUTY_EOBJ_HANDLER') == '1' else 0
            if probe:
                self.L('DIRECTOR coral probe layout %d base %d event %#x' % (o['instanceId'],o['eobjBase'],wire_id))
            op, pl = ep.object_spawn(idx, ep.OBJECT_KIND['EventObj'], o['eobjBase'], aid, tuple(o['position']), rotation=rot,
                                     layout_id=o['instanceId'], event_id=wire_id,
                                     targetable=not_targetable, gimmick=int(o.get('boundInstanceId') or 0), event_state=7 if hide else 0)
            self.c.ipc('ObjectSpawn', pl, opcode=op)
            self.duty_eobjs[aid] = dict(base=o['eobjBase'], name=o.get('tcName'), layout=o['instanceId'], handler=handler,
                                        gtype=ga.get('type'), params=ga.get('params'), pos=o['position'], shown=not hide, index=idx)
            sent += 1
            self.L('DUTY EOBJ spawn %s %s layout %d at %s handler %#x gimmick type %s (index %d entity %#x, not_targetable %d, state %d, wire handler %#x)' % (
                o['eobjBase'], o.get('tcName'), o['instanceId'], [round(x, 2) for x in o['position']], handler,
                ga.get('type'), idx, aid, not_targetable, 7 if hide else 0, wire_id))
        self.L('DUTY EOBJ %d spawned, %d left for the director stage (gimmick types %s only%s)' % (
            sent, skipped, self.DUTY_GIMMICK_SPAWN, '; OF_DUTY_EOBJS=all' if every else ''))
        if sas is not None:
            self._sas_do(sas.setup(), 'director setup (REF Kawari s1d1_re.lua onSetup/beginSequence0)')
            # An intro return can send DutyCommence before FinishZoning creates the entrance.
            # Reuse the one-shot gate action only after setup; never resend DutyCommence.
            if getattr(st, 'commenced', False):
                self._sas_do(sas.commence(), 'CFC4 entrance release after early DutyCommence')
            self._sas_auto_arm()
        # TEST AID (zero-input frames of the exit prompt): OF_DUTY_EXIT_PROMPT_S=<s> plays the exit EObj's Talk as if the player had clicked it.
        # The answer is the client's own; nobody clicks in a zero-input batch, so the "yes" path stays engineering-checked (test_e24_timing.py).
        delay = os.environ.get('OF_DUTY_EXIT_PROMPT_S')
        exits = [aid for aid, e in self.duty_eobjs.items() if e.get('gtype') == 6]
        if delay and exits:
            aid = exits[0]; e = self.duty_eobjs[aid]
            def fire():
                self.L('DUTY TESTAID exit prompt: Talk to %s %s played by the server (OF_DUTY_EXIT_PROMPT_S)' % (e['base'], e['name']))
                with self.lock:
                    self._duty_event(766, struct.pack('<IIII', aid, 1, e['handler'], 0))
            tm = threading.Timer(float(delay), fire); tm.daemon = True; tm.start()

    # ---- E25-A Sastasha duty director (duty_sastasha.py; data/original-client/duties/director-<cfc>.json). OF_DUTY_DIRECTOR=0 = off.
    def _sas_begin(self, st):
        self.duty_sas = None; self.duty_shortcut = None; self.sas_living = set()
        if os.environ.get('OF_DUTY_DIRECTOR', '1') == '0':
            return None
        doc = dsas.load(st.cfc)
        if doc is None:
            return None
        colour = os.environ.get('OF_DUTY_CORAL_COLOUR')
        self.duty_sas = dsas.Sastasha(doc, color=colour)
        self.L('DIRECTOR %s for cfc %d: coral colour %s%s (memo shows it)' % (dsas.Sastasha.RULE, st.cfc, self.duty_sas.color,
                                                                          ' (OF_DUTY_CORAL_COLOUR TEST AID)' if colour else ' (random, REF Kawari lua:125)'))
        if self.link is not None:
            self.link.send(type='duty-director', op='hello', cfc=st.cfc)
        return self.duty_sas

    def _sas_end(self, why):
        if self.__dict__.get('duty_sas') is not None:
            self.L('DIRECTOR sequence ended (%s): var0 %d flags %s dead %s' % (why, self.duty_sas.var0, sorted(self.duty_sas.flags), sorted(self.duty_sas.dead)))
        self.duty_sas = None; self.duty_shortcut = None

    def _sas_entity(self, base):
        for aid, e in (self.__dict__.get('duty_eobjs') or {}).items():
            if e.get('base') == base:
                return aid, e
        return None, None

    def _sas_spawn(self, base, pos, why):
        """Spawn one EObj row of the duty layout (cfc-<n>.json eventObjects) at pos (None = layout position) at the next free object index."""
        import event_packets as ep
        st = self.__dict__.get('duty_director')
        if st is None:
            return None
        try:
            with open(os.path.join(ddr.DUTY_DATA, 'cfc-%d.json' % st.cfc), encoding='utf-8') as source:
                doc = json.load(source)
        except (OSError, ValueError):
            return None
        o = next((x for x in doc.get('eventObjects') or [] if x['eobjBase'] == base), None)
        if o is None:
            self.L('DIRECTOR spawn %d: no layout row' % base); return None
        used = {e.get('index') for e in self.duty_eobjs.values()}
        idx = next((i for i in range(39, self.DUTY_EOBJ_LOWEST - 1, -1) if i not in used), None)
        if idx is None:
            self.L('DIRECTOR spawn %d: object pool full' % base); return None
        aid = _SpawnAlloc(self).take_id()
        g = self._duty_gimmicks().get(str(base)) or {}
        ga = g.get('gimmickAccessor') or {}
        where = tuple(pos) if pos else tuple(o['position'])
        nt = self._duty_not_targetable(st, self.__dict__.get('duty_sas'), base, g)
        op, pl = ep.object_spawn(idx, ep.OBJECT_KIND['EventObj'], base, aid, where, rotation=e3.quant_rot(float(o.get('rotationRad') or 0.0)),
                                 layout_id=o['instanceId'], event_id=0, targetable=nt,
                                 gimmick=int(o.get('boundInstanceId') or 0), event_state=0)
        self.c.ipc('ObjectSpawn', pl, opcode=op)
        self.duty_eobjs[aid] = dict(base=base, name=o.get('tcName'), layout=o['instanceId'], handler=int(g.get('eventHandler') or 0),
                                    gtype=ga.get('type'), params=ga.get('params'), pos=list(where), shown=True, index=idx)
        self.L('DIRECTOR spawn EObj %d %s at %s index %d entity %#x not_targetable=%d (%s)' %
               (base, o.get('tcName'), [round(x, 2) for x in where], idx, aid, nt, why))
        return aid

    def _sas_do(self, actions, why, talk=None):
        """Execute duty_sastasha actions (caller holds self.lock)."""
        import event_packets as ep
        import inventory_packets as ip
        sas, st = self.__dict__.get('duty_sas'), self.__dict__.get('duty_director')
        if sas is None or st is None:
            return
        for a in actions:
            k = a[0]
            if k in ('show', 'hide'):
                aid, e = self._sas_entity(a[1])
                if aid is None:
                    if k == 'show':
                        self._sas_spawn(a[1], None, why)
                    continue
                state = 0 if k == 'show' else 7
                if state and a[1] in sas.ripples:
                    pending = self.__dict__.get('duty_gimmick_talk')
                    if pending and pending[2] == aid:
                        # This object might be shown again by the *next* wave in the same tick.
                        self._sas_do([('finish',)], 'ripple closed', talk=pending)
                if e.get('shown') != (state == 0):
                    self.send('ActorControl', e3.p_actor_control(106, state), src=aid)
                    e['shown'] = state == 0
                    self.L('DIRECTOR EObj %s %s %s (AC 106 state %d, %s)' % (a[1], e.get('name'), k, state, why))
            elif k == 'spawn':
                aid, e = self._sas_entity(a[1])
                if aid is not None and a[2]:
                    self.send('ActorControl', e3.p_actor_control(106, 7), src=aid); e['shown'] = False
                self._sas_spawn(a[1], a[2], why)
            elif k in ('release', 'guards'):
                if k == 'release':
                    self.sas_living.update(a[1])
                if self.link is not None:
                    args = {'stage': sas.ripple_stage} if k == 'guards' else {}
                    self.link.send(type='duty-director', op=k, layouts=list(a[1]), **args)
                self.L('DIRECTOR %s %s (%s)' % (k, a[1], why))
            elif k == 'ripple_later':
                def expire_wave(generation=a[1], sas=sas, st=st):
                    with self.lock:
                        if (self.__dict__.get('duty_sas') is sas and self.__dict__.get('duty_director') is st
                                and not self.zoning and not st.completed):
                            self._sas_do(sas.ripple_due(generation), 'ripple timeout %d' % generation)
                tm = threading.Timer(a[2], expire_wave); tm.daemon = True; tm.start()
            elif k == 'afflict':
                if self.link is not None:
                    self.link.send(type='duty-director', op='afflict', status=a[1], name=a[2], seconds=a[3])
                self.L('DIRECTOR afflict status %d %s %d s (%s)' % (a[1], a[2], a[3], why))
            elif k == 'log':
                op, pl = ip.system_log_message(a[1], a[2], handler_id=st.handler)
                self.c.ipc('SystemLogMessage', pl, opcode=op)
                self.L('DIRECTOR log %d %s handler %#x (op %d, %s)' % (a[1], a[2], st.handler, op, why))
            elif k == 'vars':
                self._dsend(st.vars(None, 0, bytes([a[1] & 0xFF])), 'director var0 %d (%s)' % (a[1], why))
            elif k == 'bgm':
                self._dsend(st.update(ddr.EV_SET_BGM, a[1]), 'SetBGM %d (%s)' % (a[1], why))
            elif k == 'event_action':
                aid, e = self._sas_entity(a[1])
                self.send('ActorControlTarget', e3.p_act(3, 1, a[2], 0, 0, target=aid or INVALID), src=self.player)
                self.L('DIRECTOR EventAction %d on %s (ActorControlTarget cat 3 {1, %d}, REF Kawari BeginEventAction; cast %.1f s)' % (a[2], a[1], a[2], a[3]))
                self._gimmick_cast = talk
                def cast(base=a[1], talk=talk, sas=sas, generation=sas.ripple_generation):
                    with self.lock:
                        if talk is not None and self.__dict__.get('duty_gimmick_talk') is not talk:
                            return
                        if self.__dict__.get('duty_sas') is sas:
                            if base in sas.ripples and (generation != sas.ripple_generation or talk is None
                                    or self._invalid_sas_puzzle(self.duty_eobjs.get(talk[2], {}), talk[1])):
                                self._sas_do([('finish',)], 'interrupted ripple', talk=talk)
                                return
                            self._sas_do(sas.cast_done(base), 'EventAction cast on %d' % base, talk=talk)
                tm = threading.Timer(a[3], cast); tm.daemon = True; tm.start()
            elif k == 'finish':
                if talk is not None and self.__dict__.get('duty_gimmick_talk') is talk:
                    self.duty_gimmick_talk = None
                    o9, s9 = ep.event_finish(talk[1], ep.EVENT_TYPE['Talk'])
                    self.c.ipc('EventFinish', s9, opcode=o9)
                    self._conditions_release('duty gimmick finished (director)')
                    self.L('DIRECTOR gimmick EventFinish handler %#x (%s)' % (talk[1], why))
            elif k == 'shortcut':
                self.duty_shortcut = a[2]
                self.L('DIRECTOR shortcut target pop range %d %s (%s)' % (a[1], a[2], why))
            elif k == 'cutscene':
                self.L('DIRECTOR cutscene %d not played (OPEN: cutscene playback for duty scenes; %s)' % (a[1], why))
            elif k == 'seal_later':
                layout = sas.wall_of[a[1]]['layout']
                def seal(wall=a[1], sas=sas, layout=layout, pull=sas.pull.get(layout, 0), delay=a[2]):
                    with self.lock:
                        if (self.__dict__.get('duty_sas') is sas and not self.zoning
                                and pull == sas.pull.get(layout, 0)):
                            self._sas_do(sas.seal_due(wall), 'seal %d after %d s' % (wall, delay))
                tm = threading.Timer(a[2], seal); tm.daemon = True; tm.start()
        for n in sas.log:
            self.L('DIRECTOR %s' % n)
        del sas.log[:]
        row = sas.objective_row()
        if row != self.__dict__.get('sas_objective'):
            self.sas_objective = row
            self.L('DIRECTOR objective var0 %d -> InstanceContentTextData %s (client-side text, INFERRED mapping)' % (sas.var0, row))

    def r_duty_mob(self, m):
        sas = self.__dict__.get('duty_sas')
        if sas is None:
            return
        lay = int(m.get('layout') or 0)
        if m.get('ev') == 'dead':
            self.sas_living.discard(lay)
        pos = [m.get('x'), m.get('y'), m.get('z')] if m.get('x') is not None else None
        self._sas_do(sas.mob(m.get('ev'), lay, float(m.get('pct') or 0), pos), 'rules %s layout %d' % (m.get('ev'), lay))

    def _sas_auto_arm(self):
        """TEST AID (labelled; OF_DUTY_DIRECTOR_AUTO=1, zero-input batches only): every OF_DUTY_DIRECTOR_AUTO_S (8 s) the next step of the
        sequence is played: an EObj gimmick = the party is moved next to it, its Talk and a "yes" return are injected as if the player had
        clicked; a placement to kill = the party is moved next to it (auto battle fights). Never on by default."""
        if os.environ.get('OF_DUTY_DIRECTOR_AUTO') != '1':
            return
        period = float(os.environ.get('OF_DUTY_DIRECTOR_AUTO_S', '8'))
        sas = self.duty_sas
        state = {'last': None, 'since': 0.0}
        def tick():
            with self.lock:
                if self.__dict__.get('duty_sas') is not sas or self.zoning:
                    return
                if not self.__dict__.get('duty_gimmick_talk') and not self.__dict__.get('duty_intro') and getattr(self.duty_director, 'commenced', False):
                    step = sas.next_step(self.sas_living)
                    now = time.time()
                    if step is None:
                        ex = next(((a, e) for a, e in self.duty_eobjs.items() if e.get('gtype') == 6 and e.get('shown')), None)
                        if ex is None or state.get('exit'):
                            self.L('DIRECTOR TESTAID auto: sequence complete%s' % ('' if ex is None else '; exit already used'))
                            if ex is None:
                                tm = threading.Timer(period, tick); tm.daemon = True; tm.start()
                            return
                        state['exit'] = True
                        step = ('gimmick', ex[1]['base'])
                    if step == ('gimmick', sas.d['coral'][sas.color]) and os.environ.get('OF_DUTY_DIRECTOR_AUTO_WRONG') == '1' and not state.get('wrong'):
                        state['wrong'] = True
                        step = ('gimmick', next(v for c, v in sas.d['coral'].items() if c != sas.color))
                        self.L('DIRECTOR TESTAID auto: a wrong coral first (OF_DUTY_DIRECTOR_AUTO_WRONG=1)')
                    again = step == state['last'] and now - state['since'] < 25
                    if not again:
                        state['last'], state['since'] = step, now
                        if step[0] == 'kill':
                            self.link.send(type='duty-director', op='goto', layout=step[1])
                            self.L('DIRECTOR TESTAID auto: goto layout %d (kill step)' % step[1])
                        else:
                            aid, e = self._sas_entity(step[1])
                            if aid is None or not e.get('shown'):
                                self.L('DIRECTOR TESTAID auto: gimmick %d not shown yet' % step[1])
                            else:
                                self.link.send(type='duty-director', op='goto', x=e['pos'][0], y=e['pos'][1], z=e['pos'][2])
                                def silent(e=e):
                                    # E25 dsasdir (MEASURED frames 19-30+): an injected "yes" leaves the client's GimmickYesNo dialog open,
                                    # and every later EventPlay is answered -1 at once; the dsas25 exit freeze followed the same open
                                    # dialog. Silent mode (default) answers the director without opening a client prompt; the prompt
                                    # itself is MEASURED in e25-dsas25-111 / e25-dsasdir-019 and is the owner's click to verify.
                                    with self.lock:
                                        if self.__dict__.get('duty_sas') is not sas:
                                            return
                                        gt = e.get('gtype')
                                        self.L('DIRECTOR TESTAID auto (silent): %s %s type %s answered yes without a client prompt' % (e['base'], e.get('name'), gt))
                                        if gt == 6:
                                            if self.link is not None:
                                                self.link.send(type='duty-op', ctx=0, op='leave', mode='alone')
                                        elif e['base'] in sas.gimmick_bases():
                                            self._sas_do(sas.answer(e['base'], gt, e.get('params') or [], True), 'TESTAID silent %s %s' % (e['base'], e.get('name')))
                                if os.environ.get('OF_DUTY_DIRECTOR_AUTO_MODE', 'silent') == 'silent':
                                    t1 = threading.Timer(2.0, silent); t1.daemon = True; t1.start()
                                    self.L('DIRECTOR TESTAID auto: goto gimmick %d %s' % (step[1], e.get('name')))
                                    tm = threading.Timer(period, tick); tm.daemon = True; tm.start()
                                    return
                                def click(aid=aid, e=e):
                                    with self.lock:
                                        if self.__dict__.get('duty_sas') is not sas or self.__dict__.get('duty_gimmick_talk'):
                                            return
                                        self.L('DIRECTOR TESTAID auto: Talk to %s %s injected (the click)' % (e['base'], e.get('name')))
                                        self._duty_event(766, struct.pack('<IIII', aid, 0, e['handler'], 0))
                                        talk = self.__dict__.get('duty_gimmick_talk')
                                    if talk is not None:
                                        def answer(talk=talk):
                                            with self.lock:
                                                if self.__dict__.get('duty_gimmick_talk') is talk:
                                                    pl = struct.pack('<IHBB', talk[1], 1, 0, 1) + struct.pack('<I', 0)
                                                    self.L('DIRECTOR TESTAID auto: "yes" return injected for %#x' % talk[1])
                                                    self._duty_event(710, pl + bytes(1) * (16 - len(pl)))
                                        t2 = threading.Timer(2.5, answer); t2.daemon = True; t2.start()
                                t1 = threading.Timer(2.0, click); t1.daemon = True; t1.start()
                                self.L('DIRECTOR TESTAID auto: goto gimmick %d %s' % (step[1], e.get('name')))
            tm = threading.Timer(period, tick); tm.daemon = True; tm.start()
        tm = threading.Timer(period, tick); tm.daemon = True; tm.start()
        self.L('DIRECTOR TESTAID auto armed every %.0f s (OF_DUTY_DIRECTOR_AUTO=1)' % period)

    def _duty_level_sync(self, st):
        """E24 level sync on the client: UpdateClassInfo 126 u16 @6 synced level (MEASURED-STATIC lobby_packets.update_class_info: nonzero
        below the class level prints LogMessage 618 and shows the sync icon; REF Kawari SyncMaxLevel -> update_class_info + send_stats). The
        rules run plays at min(level, sync) (FieldWorld.LevelSync). Lifted (synced = level, LogMessage 619) on the next zone change."""
        sync = int((st.info or {}).get('level_sync') or 0) if hasattr(st, 'info') else 0
        zs = getattr(self.c, 'zs', None)
        lvl = int((zs.chara.get('level', 1) if zs is not None else 0) or self.__dict__.get('trait_level') or 1)
        if os.environ.get('OF_DUTY_SYNC', '1') == '0' or sync <= 0 or lvl <= sync:
            self.L('DUTY SYNC none (level %d, ClassJobLevelSync %d)' % (lvl, sync)); return
        self.level_synced = sync
        self._refresh_class_info('duty level sync %d (ClassJobLevelSync, REF Kawari SyncMaxLevel)' % sync, synced=sync)

    # E24 (owner, e24-dsas6 batch 7): an 8 s fallback sent EventFinish while the client was still playing the opening cutscene; when the
    # cutscene ended the screen stayed black (the client's own scene end had no event left to return to). The fallback now waits for
    # the client's EventReturn (REF Kawari: EventFinish only in the director's on_return) and only closes the event after
    # DUTY_INTRO_FALLBACK_S; DUTY_INTRO_WATCHDOG_S logs a scene that is still open. Both implementation_choice (OF_DUTY_INTRO_FALLBACK_S).
    DUTY_INTRO_WATCHDOG_S = 45.0
    DUTY_INTRO_FALLBACK_S = float(os.environ.get('OF_DUTY_INTRO_FALLBACK_S', '150'))

    def _scene_hold(self, on, why):
        """Tell the rules the player is (no longer) watching a cutscene: the world is paused meanwhile (Program 'scene on/off')."""
        if self.__dict__.get('scene_hold') == on:
            return
        self.scene_hold = on
        self.scene_since = time.time() if on else None
        if self.link is not None:
            self.link.send(type='command', name='scene on' if on else 'scene off')
        self.L('SCENE hold %s (%s)' % ('on' if on else 'off', why))

    def _duty_intro_watchdog(self, st):
        if self.__dict__.get('duty_intro'):
            self.L('SCENE watchdog: director intro scene still open after %d s (no EventReturn yet)' % self.DUTY_INTRO_WATCHDOG_S)
        return []

    def _duty_intro_fallback(self, st):
        """8 s after FinishZoning: if the intro scene never returned (or never started), close it so the player is not left inside the
        event (hotbar hidden, conditions held) and commence. Returns the director packets for _director_later."""
        import event_packets as ep
        if self.__dict__.get('duty_intro'):
            self.duty_intro = False
            o, s = ep.event_finish(st.handler, ep.EVENT_TYPE['EnterTerritory'], 1, self._duty_enter_arg())
            self.c.ipc('EventFinish', s, opcode=o)
            self._conditions_release('director intro fallback EventFinish')
            self._scene_hold(False, 'intro fallback')
            self.L('DIRECTOR intro fallback: no EventReturn in %d s -> EventFinish + conditions released' % self.DUTY_INTRO_FALLBACK_S)
        return [] if st.commenced else st.commence()

    DUTY_GIMMICK_TIMEOUT_S = float(os.environ.get('OF_DUTY_GIMMICK_TIMEOUT_S', '60'))   # implementation_choice: never leave the hotbar hidden
    DUTY_EXIT_RADIUS = float(os.environ.get('OF_DUTY_EXIT_RADIUS', '2.0'))

    def _duty_exit_proximity(self, pos, now):
        """E24 (owner, e24-dsas6 batch 8, MEASURED): the owner stood on the exit circle 退出點 2000139 at (-314.3, 5.6, 348.8) and
        clicked; the client sent no Talk 766 or range event at all (only UpdatePosition and one 492). Until the client-side trigger is
        found, the server plays the exit's GimmickAccessor scene when the player stands within DUTY_EXIT_RADIUS (implementation_choice,
        2 m, OF_DUTY_EXIT_RADIUS) of a DutyExit EObj; once per entry into the circle. OF_DUTY_EXIT_PROXIMITY=0 turns it off."""
        sas = self.__dict__.get('duty_sas')
        if sas is not None and sas.in_denn_range(pos):
            acts = sas.enter_range(sas.d['dennCutsceneRange']['instanceId'])
            if acts:
                with self.lock:
                    self._sas_do(acts, 'player in EventRange %d' % sas.d['dennCutsceneRange']['instanceId'])
        if os.environ.get('OF_DUTY_EXIT_PROXIMITY', '1') == '0':
            return
        eobjs = self.__dict__.get('duty_eobjs') or {}
        if not eobjs or self.__dict__.get('duty_gimmick_talk') or self.__dict__.get('duty_intro'):
            return
        inside = None
        for aid, e in eobjs.items():
            if e.get('gtype') == 6 and e.get('pos') and e.get('shown', True):
                dx, dz = pos[0] - e['pos'][0], pos[2] - e['pos'][2]
                if dx * dx + dz * dz <= self.DUTY_EXIT_RADIUS ** 2 and abs(pos[1] - e['pos'][1]) < 3.0:
                    inside = aid; break
        was = self.__dict__.get('duty_exit_inside')
        self.duty_exit_inside = inside
        if inside is None or inside == was:
            return
        e = eobjs[inside]
        self.L('DUTY EOBJ proximity: player within %.1f m of %s %s -> GimmickAccessor scene (no client Talk was sent, batch 8)' % (
            self.DUTY_EXIT_RADIUS, e['base'], e['name']))
        with self.lock:
            self._duty_event(766, struct.pack('<IIII', inside, 0, e['handler'], 0))

    def _duty_enter_arg(self):
        """E26-live2: arg of the director EnterTerritory EventStart / EventFinish. 0 (unchanged, UNMEASURED) unless OF_DUTY_ENTER_ARG=1, which sends
        the territory id as the opening handler does (MEASURED-live there only). Candidate cause of the open "duty exit circle sends no Talk"."""
        if os.environ.get('OF_DUTY_ENTER_ARG', '').strip() != '1':
            return 0
        return int(getattr(self.a, 'territory', 0) or 0)

    def _duty_target(self, obj):
        # CT3 indicates selection only. It can never open a prompt or mutate progress.
        self._selected_gimmick = None
        e = (self.__dict__.get('duty_eobjs') or {}).get(obj)
        sas = self.__dict__.get('duty_sas')
        if not e or sas is None or not e.get('shown'):
            return
        self._selected_gimmick = (sas, obj, e)
        self.L('DUTY selection only base %d layout %d entity %#x' % (e['base'], e['layout'], obj))

    def _inspect_duty_target(self):
        """Local test fallback. Explicit input only, never simulate confirmation or a clear."""
        with self.lock:
            st = self.__dict__.get('duty_director')
            sel = self.__dict__.get('_selected_gimmick')
            if (not self._duty_on() or os.environ.get('OF_DUTY_EOBJ_HANDLER') != 'coral'
                    or not sel or not st or st.cfc != 4 or st.territory != 1036
                    or self.a.territory != st.territory or not st.commenced or st.completed
                    or self.zoning or not self.in_world or not self.__dict__.get('zone_finished')
                    or any(self.__dict__.get(key) for key in ('duty_intro', 'duty_gimmick_talk',
                            'scene_hold', 'player_native_dead', 'hate', 'combat_end_pending', 'duty_in_combat'))
                    or getattr(self.__dict__.get('evflow'), 'open', None)):
                return False
            sas, aid, e = sel
            if (sas is not self.__dict__.get('duty_sas') or self.duty_eobjs.get(aid) is not e
                    or not e.get('shown') or not e.get('handler')):
                return False
            base = e['base']
            if base in sas.d['coral'].values() or base == sas.d['memo'][sas.color]:
                if sas.var0 != 0:
                    return False
            elif base not in sas.gimmick_bases() or sas.next_step(self.sas_living) != ('gimmick', base):
                return False
            pos = self.__dict__.get('pos')
            if not pos or not e.get('pos') or not math.dist(pos, e['pos']) <= 4.0:
                return False
            self.L('DUTY TESTAID inspect requested for %d (not native Talk)' % base)
            return self._duty_event(766, struct.pack('<IIII', aid, 0, e['handler'], 0))

    def _duty_talk_entity(self, d, eobjs):
        # Native quest-object evidence: work/e28/live3.md, type 1 carries a
        # layout id. Preserve the full original target in the response.
        if d.get('object_type') == 0:
            return d['object_id'] if d['object_id'] in eobjs else None
        if d.get('object_type') != 1 or not d.get('object_id') or not d.get('handler'):
            return None
        matches = [aid for aid, e in eobjs.items() if e.get('layout') == d['object_id']
                   and e.get('shown') and e.get('handler') == d['handler']]
        return matches[0] if len(matches) == 1 else None

    def _invalid_sas_puzzle(self, entry, handler):
        sas = self.__dict__.get('duty_sas')
        if sas is None or self.duty_director.cfc != 4:
            return False
        base = entry.get('base')
        memo = sas.d['memo']
        if base in sas.ripples:
            pos = self.__dict__.get('pos')
            return (not entry.get('shown') or not handler or handler != entry.get('handler')
                    or base not in sas.active_ripples or self.duty_director.completed or self.zoning
                    or self.__dict__.get('player_native_dead') or not pos or not entry.get('pos')
                    or not math.dist(pos, entry['pos']) <= 4.0)
        if base not in memo.values() and base not in sas.d['coral'].values() and base not in sas.d['keys'].values():
            return False
        return (not entry.get('shown') or not handler or handler != entry.get('handler')
                or (base in memo.values() and base != memo[sas.color]))

    def _duty_event(self, op, p):
        """Director EnterTerritory (op 506) and duty EObj Talk / returns. True = consumed."""
        if ddr is None or not self._duty_on():
            return False
        st = self.__dict__.get('duty_director')
        if st is None:
            return False
        import event_packets as ep
        try:
            d = ep.decode_client(op, p)
        except Exception:
            return False
        if not d:
            return False
        if qbf is not None and qbf.on_event(self, d, st): return True   # E27 quest-battle (QuestBattleDirector, intro=progress|none only)
        me = ep.game_object_id(self.player) if hasattr(ep, 'game_object_id') else self.player
        if d['kind'] == 'EnterTerritory?' and d.get('handler') == st.handler and os.environ.get('OF_DUTY_INTRO', '1') != '0':
            darg = self._duty_enter_arg()
            o1, s1 = ep.event_start(me, st.handler, ep.EVENT_TYPE['EnterTerritory'], 0, darg)
            if darg:
                self.L('DIRECTOR enter arg %d (OF_DUTY_ENTER_ARG=1, UNMEASURED; default 0)' % darg)
            secs = int(st.time_limit_s or 0)
            o2, s2 = ep.event_play(me, st.handler, 1, [0, 0, 0, 5, 14400, 0, 0, 0, 0, 0, secs, 0], flags=self.DUTY_INTRO_FLAGS)
            self.c.ipc('EventStart', s1, opcode=o1); self.c.ipc('EventPlay', s2, opcode=o2)
            self.duty_intro = True
            self._scene_hold(True, 'director intro scene 1')
            self.L('DIRECTOR intro: client EnterTerritory %#x -> EventStart type 15 + EventPlay scene 1 flags %#x limit %d s (REF Kawari '
                   'PlayInitialCutscene)' % (st.handler, self.DUTY_INTRO_FLAGS, secs))
            return True
        if d['kind'] in ('return', 'return_ext') and d.get('handler') == st.handler and self.__dict__.get('duty_intro'):
            self.duty_intro = False
            o, s = ep.event_finish(st.handler, ep.EVENT_TYPE['EnterTerritory'], 1, self._duty_enter_arg())
            self.c.ipc('EventFinish', s, opcode=o)
            self._conditions_release('director intro EventFinish')
            self._scene_hold(False, 'director intro returned')
            self.L('DIRECTOR intro returned (scene %s params %s): EventFinish%s' % (d.get('scene'), d.get('params'),
                                                                                  '' if st.commenced else ' + DutyCommence'))
            if not st.commenced:
                self._dsend(st.commence(), 'director intro returned (REF Kawari ReadyToCommence)')
            return True
        eobjs = self.__dict__.get('duty_eobjs') or {}
        aid = self._duty_talk_entity(d, eobjs) if d['kind'] == 'Talk' else None
        if aid is not None:
            if self.__dict__.get('duty_gimmick_talk'):
                self.L('DUTY ignored duplicate Talk while a prompt is open')
                return True
            e = eobjs[aid]
            if self._invalid_sas_puzzle(e, d['handler']):
                self.L('DIRECTOR refused puzzle target %s handler %#x shown=%s' %
                       (e.get('base'), d['handler'], e.get('shown')))
                if not self.__dict__.get('duty_gimmick_talk'):
                    op9, pl9 = ep.event_finish(d['handler'], ep.EVENT_TYPE['Talk'])
                    self.c.ipc('EventFinish', pl9, opcode=op9)
                    self._conditions_release('invalid puzzle target')
                return True
            o1, s1 = ep.event_start(d['target'], d['handler'], ep.EVENT_TYPE['Talk'])
            o2, s2 = ep.event_play(d['target'], d['handler'], 1, [], flags=ep.SCENE_FLAGS['HIDE_HOTBAR'])
            self.c.ipc('EventStart', s1, opcode=o1); self.c.ipc('EventPlay', s2, opcode=o2)
            self.duty_gimmick_talk = (d['target'], d['handler'], aid)
            self._gimmick_cast = None
            talk = self.duty_gimmick_talk
            def expire():
                with self.lock:
                    if self.__dict__.get('duty_gimmick_talk') is talk:
                        self.duty_gimmick_talk = None
                        o9, s9 = ep.event_finish(talk[1], ep.EVENT_TYPE['Talk'])
                        self.c.ipc('EventFinish', s9, opcode=o9)
                        self._conditions_release('duty gimmick talk timeout')
                        self.L('DUTY EOBJ talk timeout: no return in %d s -> EventFinish + conditions released' % self.DUTY_GIMMICK_TIMEOUT_S)
            tm = threading.Timer(self.DUTY_GIMMICK_TIMEOUT_S, expire); tm.daemon = True; tm.start()
            self.L('DUTY EOBJ talk %s %s handler %#x type %s -> EventStart + EventPlay scene 1 (REF Kawari GimmickAccessor)' % (
                e['base'], e['name'], d['handler'], e['gtype']))
            return True
        talk = self.__dict__.get('duty_gimmick_talk')
        sas = self.__dict__.get('duty_sas')
        if sas is not None and d['kind'] in ('return', 'return_ext') and talk is not None and d.get('handler') == talk[1]:
            e = eobjs.get(talk[2]) or {}
            if self._invalid_sas_puzzle(e, talk[1]):
                self._sas_do([('finish',)], 'stale puzzle return', talk=talk)
                return True
            if e.get('base') in sas.gimmick_bases():
                if self.__dict__.get('_gimmick_cast') is talk:
                    return True
                params = d.get('params') or []
                gt = e.get('gtype')
                yes = (bool(params) and params[0] == 0) if gt in (2, 3) else True     # REF Kawari director.rs: prompts read params[0] == 0
                self.L('DIRECTOR gimmick return %s %s type %s params %s -> %s' % (e.get('base'), e.get('name'), gt, params, 'yes' if yes else 'no'))
                self._sas_do(sas.answer(e['base'], gt, e.get('params') or [], yes), 'gimmick %s %s' % (e.get('base'), e.get('name')), talk=talk)
                return True
        if d['kind'] in ('return', 'return_ext') and talk is not None and d.get('handler') == talk[1]:
            self.duty_gimmick_talk = None
            e = eobjs.get(talk[2]) or {}
            params = d.get('params') or []
            o, s = ep.event_finish(talk[1], ep.EVENT_TYPE['Talk'])
            self.c.ipc('EventFinish', s, opcode=o)
            self._conditions_release('duty gimmick EventFinish')
            yes = bool(params) and params[0] == 0      # REF Kawari director.rs GimmickAccessor DutyExit: params[0] == 0 = "Yes" (no result = no)
            self.L('DUTY EOBJ return %s %s scene %s params %s -> %s' % (e.get('base'), e.get('name'), d.get('scene'), params,
                   'leave (DutyExit yes)' if e.get('gtype') == 6 and yes else 'shortcut: teleport OPEN (pop range param unread)' if e.get('gtype') == 5 else 'finish'))
            if e.get('gtype') == 6 and yes and self.link is not None:
                # E25: dret1-3 (control 'duty leave', no open prompt) all returned (FinishLoading + pings at the return point);
                # dsas25 (leave sent in the same ms as the prompt's EventFinish) stalled after ZoneInitAck. The leave now waits
                # OF_DUTY_EXIT_DELAY_S (default 1.5 s, implementation_choice / INFERRED cause) so the client closes the prompt first.
                delay = float(os.environ.get('OF_DUTY_EXIT_DELAY_S', '1.5'))
                def leave():
                    if self.link is not None:
                        self.link.send(type='duty-op', ctx=0, op='leave', mode='alone')
                        self.L('DUTY EOBJ exit: leave sent %.1f s after EventFinish (OF_DUTY_EXIT_DELAY_S)' % delay)
                if delay > 0:
                    tm = threading.Timer(delay, leave); tm.daemon = True; tm.start()
                else:
                    leave()
            dest = self.__dict__.get('duty_shortcut')
            if e.get('gtype') == 5 and yes and dest and self.link is not None:
                def jump(dest=dest):
                    self.link.send(type='duty-director', op='goto', x=dest[0], y=dest[1], z=dest[2])
                    self.L('DIRECTOR shortcut -> %s (REF Kawari update_shortcut pop range)' % (dest,))
                tm = threading.Timer(2.0, jump); tm.daemon = True; tm.start()
            return True
        return False

    def _director_on_result(self, m):
        st = self.__dict__.get('duty_director')
        if st is None:
            return
        op, act = m.get('op'), m.get('action')
        if act == 'award' and (getattr(st, 'cfc', None) == 72 or m.get('cfc') == 72):
            # A delayed clear from another attempt must not reveal this attempt's exit.
            if (getattr(st, 'cfc', None) != 72 or m.get('cfc') != 72 or m.get('accepted') is not True
                    or m.get('territory') != 281 or st.territory != 281 or self.a.territory != 281
                    or m.get('state') != 'cleared' or type(m.get('instance')) is not int
                    or m['instance'] <= 0 or m['instance'] != getattr(st, 'host_instance', None)):
                self.L('DIRECTOR ignored unpaired CFC 72 award')
                return
        if op == 'event' and act == 'award':       # the last of the clear results (each boss-down answers 'state' first)
            if st.completed:
                return
            sas = self.__dict__.get('duty_sas')
            if sas is not None and sas.encounters:
                self._sas_do(sas._close_ripples(), 'clear closes all ripples')
            var = os.environ.get('OF_DUTY_CLEAR_VARIANT', '2')
            self._dsend(st.complete(var if var in ('2', '3', '23') else '2'), 'duty cleared (variant %s)' % var)
            self._duty_eobj_state((5, 6), 0, 'duty cleared (REF Kawari complete_duty -> ShowEObj exit)')
            if int(m.get('coffers') or 0) > 0:
                self._director_chest('clear award: %s coffers' % m.get('coffers'))
        elif op == 'coffer' and act == 'award':
            ent = st.live_treasure()
            if ent is None:
                ent = self._director_chest('coffer award without a standing chest')
            delay = float(os.environ.get('OF_DUTY_TREASURE_FADE_S', '6'))
            self.L('DIRECTOR coffer award %s: 926 for %#x in %.1f s (inventory flow unchanged)' % (m.get('items'), ent, delay))
            st.treasures[ent]['faded'] = True      # the next coffer award gets its own chest
            self._director_later(delay, st, lambda: st.fade_treasure(ent), 'coffer award + %.1f s' % delay)
        elif op == 'wipe' and act == 'state':
            sas = self.__dict__.get('duty_sas')
            if sas is not None and sas.encounters:
                self._sas_do(sas.reset_encounters(), 'wipe resets encounter')
            self._dsend(st.wipe(), 'duty wipe (%s)' % m.get('wipes'))
            delay = float(os.environ.get('OF_DUTY_WIPE_RESTART_S', '6'))
            self._director_later(delay, st, st.restart, 'wipe + %.1f s' % delay)
        elif op in ('leave', 'abandon') and act == 'return':
            # E25 (MEASURED log survey: every return with ACS 101 before the zone change froze on the loading screen, e19d and all
            # e24/e25 duty runs; e19c without a director returned): OF_DUTY_TERMINATE=none (default, INFERRED) | acs (E20-E24) | ac (921).
            mode = os.environ.get('OF_DUTY_TERMINATE', 'after')
            if st.inited and mode == 'after':
                # E25 dsasdir2 / dret1 frames (MEASURED): without TerminateDirector the client is back in the field but keeps the duty
                # HUD (任務情報 duty name and the time limit); dret2 (ACS 101 before the zone change) also kept it and E24 froze.
                # 'after' (default, INFERRED): ACS 101 once the return zone has loaded (OF_DUTY_TERMINATE_AFTER_S, default 3 s).
                delay = float(os.environ.get('OF_DUTY_TERMINATE_AFTER_S', '3'))
                def late(st=st):
                    with self.lock:
                        if self.__dict__.get('duty_director') is not None:
                            self.L('DIRECTOR TerminateDirector after the return: skipped (a new director is active)'); return
                        self._dsend(st.terminate(), 'duty %s: TerminateDirector %.1f s after the return zone change (OF_DUTY_TERMINATE=after)' % (op, delay))
                tm = threading.Timer(delay, late); tm.daemon = True; tm.start()
                self.L('DIRECTOR TerminateDirector scheduled %.1f s after the return zone change (OF_DUTY_TERMINATE=after)' % delay)
            elif st.inited and mode == 'acs':
                self._dsend(st.terminate(), 'duty %s before the return zone change' % op)
            elif st.inited and mode == 'ac':
                self.send('ActorControl', e3.p_actor_control(101, st.handler), src=self.player)
                self.L('DIRECTOR TerminateDirector as ActorControl 921 cat 101 handler %#x (OF_DUTY_TERMINATE=ac)' % st.handler)
            else:
                self.L('DIRECTOR no TerminateDirector before the return zone change (OF_DUTY_TERMINATE=%s)' % mode)
            if os.environ.get('OF_DUTY_RETURN_COND', 'clear') == 'clear' and self.__dict__.get('cond_held'):
                self.cond_held = {}
                self._conditions_release('duty %s: BoundByDuty cleared before the return zone change' % op, hold_update=True)
            self.duty_director = None
            self._sas_end('duty %s' % op)

    def _director_chest(self, why):
        st = self.duty_director
        where = os.environ.get('OF_DUTY_TREASURE_AT', 'player')
        kind, count = int(os.environ.get('OF_DUTY_TREASURE_KIND', '0'), 0), int(os.environ.get('OF_DUTY_TREASURE_ITEMS', '0'), 0)
        ent, pk = st.treasure(tuple(getattr(self, 'pos', None) or (0.0, 0.0, 0.0)), float(getattr(self, 'rot', 0.0) or 0.0), where=where,
                              kind=kind, item_count=count)
        self._dsend(pk, why)
        return ent

    def _director_later(self, delay, st, make, why):
        def fire():
            with self.lock:
                if self.__dict__.get('duty_director') is not st or self.zoning:
                    self.L('DIRECTOR %s: skipped (director gone or zoning)' % why); return
                self._dsend(make(), why)
        tm = threading.Timer(delay, fire); tm.daemon = True; tm.start()

    def _director_test(self, cmd):
        """E20 TEST AIDS (labelled; control file or /say with OF_DUTY=1). One packet each, for findings 'zero-input' measurements 1-8:
          director init [handler] [contentId] [flags]   ACS 100 (default: the current director; handler e.g. 0x80060001 for measurement 6)
          director vars [seq] [flags] [hexvars]          834
          director commence [seconds] | complete2 [bgm] | complete3 | wipe | restart | terminate | clearflag (130+131)
          director update <category> [a1] [a2]          raw ACS 109
          director treasure [player|marker] [kind] [itemCount] | treasure open | treasure fade   (240 kind/count default 0 = Kawari LGB path)
          director state
        Without a duty director one is made for OF_DUTY_DIRECTOR_CFC (default 4) and the current territory (marked TEST)."""
        w = cmd.split()
        sub = w[1] if len(w) > 1 else 'state'
        num = lambda i, d=None: int(w[i], 0) if len(w) > i else d
        with self.lock:
            st = self.__dict__.get('duty_director')
            if st is None:
                st = self.duty_director = ddr.DirectorState(int(os.environ.get('OF_DUTY_DIRECTOR_CFC', '4')), territory=int(self.a.territory))
                self.L('DIRECTOR TESTAID new director (no duty entered) %s' % st.describe())
            why = 'TESTAID %s' % cmd
            try:
                if sub == 'gimmickreturn':
                    # E25 TEST AID: 'director gimmickreturn <p0>' injects the client's EventReturn (op 710, scene 1, params [p0]) for the
                    # open duty EObj talk, i.e. the owner's "yes" (0) / "no" (1) on the exit prompt; bytes go through _duty_event.
                    talk = self.__dict__.get('duty_gimmick_talk')
                    if talk is None:
                        self.L('DIRECTOR TESTAID gimmickreturn: no open EObj talk'); return
                    pl = struct.pack('<IHBB', talk[1], 1, 0, 1) + struct.pack('<I', num(2, 0))
                    self.L('DIRECTOR TESTAID gimmickreturn handler %#x params [%d] (the click is injected)' % (talk[1], num(2, 0)))
                    self._duty_event(710, pl + bytes(1) * (16 - len(pl)))
                    return
                if sub == 'exitstate':
                    self._duty_eobj_state((5, 6), num(2, 0), why); return
                if sub == 'init':
                    if len(w) > 2:
                        st.handler = num(2)
                    self._dsend(st.init(content_id=num(3), flags=num(4)), why)
                elif sub == 'vars':
                    self._dsend(st.vars(num(2), num(3, 0), bytes.fromhex(w[4]) if len(w) > 4 else b''), why)
                elif sub == 'commence':
                    self._dsend(st.commence(num(2)), why)
                elif sub == 'complete2':
                    st.completed = True; self._dsend(st.complete('2', num(2))[:1], why)
                elif sub == 'complete3':
                    st.completed = True; self._dsend(st.complete('3')[:1], why)
                elif sub == 'clearflag':
                    self._dsend(st.clear_flags(), why)
                elif sub == 'wipe':
                    self._dsend(st.wipe(), why)
                elif sub == 'restart':
                    self._dsend(st.restart(), why)
                elif sub == 'terminate':
                    self._dsend(st.terminate(), why)
                elif sub == 'update' and len(w) > 2:
                    self._dsend(st.update(num(2), num(3, 0), num(4, 0)), why)
                elif sub == 'treasure':
                    arg = w[2] if len(w) > 2 else 'player'
                    if arg in ('open', 'fade'):
                        ent = st.live_treasure() or (max(st.treasures) if st.treasures else ddr.TREASURE_ENTITY_BASE)
                        self._dsend(st.open_treasure(ent) if arg == 'open' else st.fade_treasure(ent), why)
                    else:
                        ent, pk = st.treasure(tuple(getattr(self, 'pos', None) or (0.0, 0.0, 0.0)), float(getattr(self, 'rot', 0.0) or 0.0), where=arg,
                                              kind=num(3, 0), item_count=num(4, 0))
                        self._dsend(pk, why)
                elif sub == 'state':
                    self.L('DIRECTOR state %s inited %s initReturn %s vars %d commenced %s completed %s wipes %d treasures %s' % (
                        st.describe(), st.inited, st.init_return, st.vars_sent, st.commenced, st.completed, st.wipes, st.treasures))
                else:
                    self.L('DIRECTOR TESTAID usage: director init|vars|commence|complete2|complete3|clearflag|wipe|restart|terminate|update|treasure|state: %r' % cmd)
            except (ValueError, IndexError) as e:
                self.L('DIRECTOR TESTAID bad arguments %r: %r' % (cmd, e))

    def duty_enter_zone(self, m):
        """The zone message for a duty 'enter' result: the instance territory at the entrance (INFERRED position) with an instanced InitZone
        (duty_flow.instance_init_zone: flags 0x80, instance @4, CFC @6; REFERENCE layout, MEASURE D-Z1). None when the lane is missing."""
        if dfl is None or m.get('territory') is None:
            self.L('DUTY enter not zoned: duty_flow missing or no territory in %s' % (m,))
            return None
        pos = (float(m.get('x', 0.0)), float(m.get('y', 0.0)), float(m.get('z', 0.0)))
        terr, cfc = int(m['territory']), int(m.get('cfc', 0))
        weather = getattr(self.a, 'weather', None) or 1
        weather = e27wt.duty_weather(terr, weather, self.L)
        try:   # keep the proven zone_c bytes (U-Z1) and patch the instance fields, as duty_flow.instance_init_zone does with init_base
            from zone_c import p_init_zone
            base = p_init_zone(terr, weather, pos, 0)
        except Exception:   # noqa: BLE001  (tests without zone_c: the travel_packets layout)
            base = None
        # E25 duty-name experiment (work/e25a/research/duty-client.md Q3): OF_DUTY_INITZONE_EXTRA adds InitZone flags (e.g. 0x20, Kawari's duty
        # bits 0x22 minus the TC login bit 0x02). Default 0 = E24 bytes.
        extra = int(os.environ.get('OF_DUTY_INITZONE_EXTRA', '0'), 0)
        init = dfl.instance_init_zone(terr, cfc, int(m.get('instance', 1)), pos, weather, init_base=base, extra_flags=extra)
        if extra:
            self.L('DUTY InitZone extra flags %#x (OF_DUTY_INITZONE_EXTRA, duty-name experiment)' % extra)
        zone = dict(territory=terr, x=pos[0], y=pos[1], z=pos[2], rot=float(m.get('rot', 0.0)), _initZone=init, _duty=cfc)
        if cfc == 72:
            zone['_trialInstance'] = m.get('instance')
        return zone

    # The escort is a friendly field actor, independent of both the static
    # quest NPC and the recruited party. Only a live server attempt can show it.
    def _escort_origin(self):
        flow = self.evflow
        if (os.environ.get('OF_MOOGLE_ESCORT') != '1' or os.environ.get('OF_DAWN') != '1'
                or '66726' not in (q.strip() for q in os.environ.get('OF_QUEST_TRIAL', '').split(','))
                or self.a.territory != 152 or flow is None or flow.table.territory != 152
                or not (flow.plans.get(66726) or {}).get('trial')
                or (flow.mirror.active.get(66726) or {}).get('seq') != 4):
            return None
        start = flow.table.by_instance.get(4491855)
        if start and start['enpcBaseId'] == 1008276:
            return start['position']

    @staticmethod
    def _escort_position(m):
        return all(type(m.get(k)) in (float, int) and -10000 <= m[k] <= 10000 for k in ('x', 'y', 'z', 'rot'))

    def _escort_view(self):
        # The client can own the stationary NPC. Never delete or move it.
        # A 1.25 m visual separation is a local choice, not a quest condition.
        entry = self._escort
        rid = entry['id']
        origin = self._escort_origin()
        if origin is None:
            self.r_despawn(entry)
        elif math.dist((entry['x'], entry['y'], entry['z']), origin) <= 1.25:
            if rid in self.actors:
                self._remove_actor(rid)
        elif rid not in self.actors:
            self._spawn_actor(entry)
        else:
            return True
        return False

    def r_spawn(self, m):
        rid = m.get('id')
        if m.get('kind') == 'escort':
            identity = dict(quest=66726, territory=152, placement=4515258, bnpcBase=2482, bnpcName=2358, level=50)
            if (not isinstance(rid, str) or not rid.startswith('escort-') or len(rid) != 39
                    or any(c not in '0123456789abcdef' for c in rid[7:])
                    or rid in self.__dict__.get('_escort_retired', ()) or rid in self.actors
                    or any(type(m.get(k)) is not int or m[k] != v for k, v in identity.items())
                    or not self._escort_position(m) or not isinstance(m.get('name'), str)
                    or not m['name'].strip() or '\x00' in m['name']
                    or type(m.get('hp')) is not int or type(m.get('hpMax')) is not int
                    or not 0 < m['hp'] <= m['hpMax'] <= 0x7fffffff or self._escort_origin() is None):
                return
            model = self.models.get(2482)
            if (not model or model.get('modelChara') != 8 or model.get('npcEquip') != 466
                    or model.get('gear') != [0, 65537, 0, 0, 0, 0, 0, 0, 0, 0]):
                self.L('ESCORT 66726 omitted: model 2482 mismatch')
                return
            old = self.__dict__.get('_escort')
            if old:
                if old['id'] == rid:
                    return
                self.r_despawn(old)
            self._escort = dict(m)
            self._escort_view()
            return
        if isinstance(rid, str) and len(rid) == 39 and rid.startswith('escort-'):
            return
        self._spawn_actor(m)

    def _spawn_actor(self, m):
        rid = m['id']
        if rid in self.actors or not self.free:
            return
        # E5: always the lowest free spawn index (e5b: after a few teleports indices passed ~130 and those NpcSpawns never
        # rendered, nor did the allies' party rows; the client-side index limit itself is not measured)
        # E22 (e22-pthm1 batch 2, MEASURED: m140.3927737 deleted from idx 49 and spawned again into idx 49 0.48 s later; the client never
        # sent a request for that target, 47 intents) implementation_choice: an index freed less than INDEX_COOL_S ago is used last
        cool = getattr(self, 'freed_at', {}); now_t = time.time()
        warm = [i for i in self.free if now_t - cool.get(i, 0.0) >= INDEX_COOL_S]
        idx = min(warm) if warm else min(self.free); self.free.remove(idx); aid = self.next_id; self.next_id += 1
        if idx >= 100:
            self.L('SPAWN index %d >= 100 (%d actors shown): may not render' % (idx, len(self.actors)))
        pos = (m['x'], m['y'], m['z']); rot = m.get('rot', 0.0)
        a = dict(rid=rid, id=aid, index=idx, kind=m['kind'], pos=pos, rot=rot, name=m['name'], job=m.get('jobId'), hp=m['hp'], hp_max=m['hpMax'],
                 mp=m.get('mp', 0), mp_max=m.get('mpMax', 0), level=m.get('level', 1), t_spawn=time.time())
        self.actors[rid] = a
        if m['kind'] == 'escort':
            model = self.models[2482]
            payload = bytearray(e3.p_npc_spawn(aid, idx, 2, ALLY_SUBKIND_NAMED, pos, rot, m['name'], m['hpMax'], m['level'],
                                               model_chara=model['modelChara'], bnpc_base=2482, bnpc_name=2358,
                                               battalion=0, aggression=0))
            struct.pack_into('<I', payload, 0x10 + 0x50, m['hp'])
            dress(memoryview(payload)[0x10:0x10 + 626], gear=model['gear'])
            self.send('NpcSpawn', bytes(payload), src=aid)
            self.L('SPAWN escort %s 66726/4515258 BNpcName 2358 BNpcBase 2482 idx %d id %#x' % (rid, idx, aid))
        elif m['kind'] == 'enemy':
            info = self.models.get(m.get('bnpcBase', 0), {})
            if not info and getattr(self, 'field_models', None) is not None:
                info = self.field_models.lookup(self.models, int(self.a.territory), m.get('bnpcBase'), m.get('bnpcName'))
            mdl = info.get('modelChara', 0)
            if not info:      # E24: a base without a model row spawns as a bare human (ModelChara 0, no NpcEquip): say so
                self.L('MODEL missing for BNpcBase %s (%r): not in bnpc-models.json, spawned as ModelChara 0 without equipment' % (m.get('bnpcBase'), m.get('name')))
            payload = e3.p_npc_spawn(aid, idx, 2, 5, pos, rot, m['name'], m['hpMax'], m.get('level', 1), model_chara=mdl,
                                     bnpc_base=m.get('bnpcBase', 0), bnpc_name=m.get('bnpcName', 0), battalion=4,
                                     aggression=0 if m.get('aggro') == 'passive' else 1,
                                     # E8 item 6: human monsters (ModelChara 0) take their look from TC BNpcBase.BNpcCustomize
                                     customize=info.get('customize26') if mdl == 0 else None)
            b = bytearray(payload); struct.pack_into('<I', b, 0x10 + 0x50, m['hp'])
            if info.get('gear') or info.get('main'):
                # E7: TC BNpcBase.NpcEquip -> NpcEquip models. Demihuman/human models draw their parts from these slots;
                # e7c giants (ModelChara 12, Type 2) without them were invisible and the client refused them as targets.
                dress(memoryview(b)[0x10:0x10 + 626], info.get('main', 0), info.get('off', 0), info.get('gear'))
            payload = bytes(b)
            self.send('NpcSpawn', payload, src=aid)
            self.L('SPAWN enemy %s %r BNpcName %s BNpcBase %s ModelChara %s NpcEquip %s customize %s idx %d id %#x' % (rid, m['name'], m.get('bnpcName'), m.get('bnpcBase'), mdl, info.get('npcEquip', 0), info.get('bnpcCustomize', 0) if mdl == 0 and info.get('customize26') else '-', idx, aid))
        else:
            cz, main, off, gear, src = look(m.get('jobId', ''), m.get('level'))
            subkind = ALLY_SUBKIND_NAMED if getattr(self.a, 'bridge_ally_names', 1) else self.a.e3_ally_subkind
            payload = bytearray(e3.p_npc_spawn(aid, idx, 2, subkind, pos, rot, m['name'], m['hpMax'], m.get('level', 1),
                                               class_job=CLASSJOB.get(m.get('jobId', ''), 0), model_chara=0, battalion=0, aggression=0,
                                               owner=self.player, customize=cz, mp=0))
            struct.pack_into('<HH', payload, 0x10 + 0x5a, a['mp'] & 0xFFFF, a['mp_max'] & 0xFFFF)   # MEASURED 0x88a0af: +0x5a MP, +0x5c max MP
            dress(memoryview(payload)[0x10:0x10 + 626], main, off, gear)
            self.send('NpcSpawn', bytes(payload), src=aid)
            self.L('SPAWN ally %s %r job %s Lv%s subkind %d look %s idx %d id %#x' % (rid, m['name'], m.get('jobId'), m.get('level'), subkind, src, idx, aid))

    def r_despawn(self, m):
        rid = m['id']
        if (self.__dict__.get('_escort') or {}).get('id') == rid:
            self.__dict__.pop('_escort', None)
            self.__dict__.setdefault('_escort_retired', set()).add(rid)
        self._remove_actor(rid)

    def _remove_actor(self, rid):
        a = self.actors.pop(rid, None)
        if not a:
            return
        self.send('DeleteActor', e3.p_delete_actor(a['index'], a['id']), src=a['id'])
        self.free.append(a['index'])
        self._change_hate(a, False)
        if not hasattr(self, 'freed_at'): self.freed_at = {}
        self.freed_at[a['index']] = time.time()
        self.status_lists.pop(rid, None); self.status_sent.pop(rid, None)
        for k in ('hp_q', 'death_q', 'hit_at'):      # E24 timing: nothing held for a removed actor
            self.__dict__.get(k, {}).pop(rid, None)
        self.__dict__.get('ht', {}).pop(rid, None)      # E26-hittiming state (absent when off); own line, outside the context of Codex's pending fifo-gauge hunk

    def r_move(self, m):
        entry = self.__dict__.get('_escort')
        if entry and entry['id'] == m['id']:
            if not self._escort_position(m):
                return
            entry.update({k: m[k] for k in ('x', 'y', 'z', 'rot')})
            if not self._escort_view():
                return
        a = self.actors.get(m['id'])
        if not a:
            return
        a['pos'] = (m['x'], m['y'], m['z']); a['rot'] = m.get('rot', a['rot'])
        self.send('ActorMove', p_actor_move(a['pos'], a['rot']), src=a['id'])

    def r_stats(self, m):
        """E21 original-front-player-stats-v1: the rules' stat pipeline (level, class, tribe, gear, food). Stored for every later
        PlayerStats (zone entry, level-up) and sent now: the character window shows the rules' numbers, equip changes them live."""
        vals = m.get('values') or {}
        try:
            cls = int(self.c.zs.chara.get('class_id') or 0) if getattr(self, 'c', None) is not None and getattr(self.c, 'zs', None) else 0
        except Exception:
            cls = 0
        lp.STAT_OVERRIDE.clear()
        lp.STAT_OVERRIDE.update(level=int(m.get('level') or 1), classJob=cls or None, values=vals)
        self.player_hp_max = int(vals.get('HP') or getattr(self, 'player_hp_max', 0) or 0) or getattr(self, 'player_hp_max', 0)
        self.stats_msg = m
        self._send_stats('rules stats')

    def _send_stats(self, why):
        """Send the stored rules stats as PlayerStats now (in a zone); before the zone is up it waits for FinishZoning."""
        m = self.__dict__.get('stats_msg')
        if not m:
            return
        vals = m.get('values') or {}
        try:
            if getattr(self, 'c', None) is None or getattr(self.c, 'zs', None) is None or not getattr(self, 'zone_finished', False):
                self.L('STATS held until FinishZoning (%s)' % why); return
            ch = self.c.zs.chara
            if ch.get('class_id'):
                lp.STAT_OVERRIDE['classJob'] = int(ch['class_id'])   # the class the zone now shows (after a class change re-zone)
            self.c.ipc(lp.PKT_PLAYER_STATS, lp.player_stats(int(m.get('level') or ch['level']), int(vals.get('HP') or ch['hp']), int(vals.get('MP') or 10000),
                                                           int(ch.get('class_id') or 7)))
            self.L(f"STATS PlayerStats sent ({why}): {m.get('jobId')} Lv{m.get('level')} " + ' '.join(f"{k}={vals[k]}" for k in ('HP', 'STR', 'DEX', 'VIT', 'INT', 'MND', 'Defense', 'MagicDefense', 'CriticalHit', 'Determination', 'DirectHit') if k in vals))
        except Exception as e:
            self.L(f"STATS PlayerStats not sent: {e!r}")

    def r_hp(self, m):
        """E24 timing audit item 1: an hp message the host marks reason=effect (this diff carried a hit on that actor) is applied
        HIT_DELAY_S later; a later hp for the same actor never overtakes a held one. MP is not held (intents need MP first):
        the player's and allies' MP go out now with the HP still shown. StatusEffectList keeps using the shown HP (a['hp'])."""
        rid = m['id']; now = time.time()
        entry = self.__dict__.get('_escort')
        if entry and entry['id'] == rid:
            if type(m.get('hp')) is not int or not 0 <= m['hp'] <= entry['hpMax']:
                return
            entry['hp'] = m['hp']
            if not m['hp']:
                self.r_despawn(m)
                return
            if rid not in self.actors:
                return
        q = self.__dict__.setdefault('hp_q', {})
        held = q.get(rid)
        if HIT_DELAY_S > 0 and (m.get('reason') == 'effect' or held):
            due = now + ((ht.hp_due_delay(self, m, HIT_DELAY_S) if ht.ACTIVE else HIT_DELAY_S) if m.get('reason') == 'effect' else 0.0)
            if held:
                due = max(due, held[-1][0])
            q.setdefault(rid, []).append((due, m))
            if rid == self.rules_player and m.get('mp') is not None and m.get('mp') != self.player_mp and not getattr(self, 'player_native_dead', False):
                self.player_mp = m['mp']
                self.send('UpdateHpMpTp', e3.p_update_hp(getattr(self, 'player_hp', m['hp']), self.player_mp), src=self.player)
            else:
                a = self.actors.get(rid)
                if a and a['kind'] == 'ally' and m.get('mp') is not None and m.get('mp') != a['mp']:
                    a['mp'] = m['mp']
                    self.send('UpdateHpMpTp', e3.p_update_hp(a['hp'], a['mp']), src=a['id'])
            self.L('HPSEND %s hp=%s reason=%s inst=%s held %.2f s' % (rid, m.get('hp'), m.get('reason') or 'follow', m.get('inst'), due - now))
            threading.Timer(max(0.0, due - now) + 0.001, self._hp_release, args=(rid,)).start()
            return
        self._apply_hp(m)

    def _hp_release(self, rid):
        with self.lock:
            q = self.__dict__.setdefault('hp_q', {})
            items = q.get(rid) or []
            now = time.time()
            while items and items[0][0] <= now + 0.002:
                due, m = items.pop(0)
                if self.in_world and not self.zoning:
                    self.L('HPSEND %s hp=%s reason=%s inst=%s released' % (rid, m.get('hp'), m.get('reason') or 'follow', m.get('inst')))
                    self._apply_hp(m)
            if not items:
                q.pop(rid, None)
            else:      # a timer may fire a little early, or the due was pushed (_push_hp): come back at the next due
                threading.Timer(max(0.0, items[0][0] - now) + 0.001, self._hp_release, args=(rid,)).start()
            hit_due = ht.fall_due(self, rid, HIT_DELAY_S) if ht.ON else self.__dict__.get('hit_at', {}).get(rid, 0.0) + HIT_DELAY_S
            for d in list(self.__dict__.get('death_q', {}).get(rid, [])):
                if not items and hit_due <= now + 0.002:
                    self.death_q[rid].remove(d); self._apply_death(d)
            if not self.__dict__.get('death_q', {}).get(rid):
                self.__dict__.get('death_q', {}).pop(rid, None)

    def _hp_held_until(self, rid):
        items = self.__dict__.get('hp_q', {}).get(rid)
        return items[-1][0] if items else 0.0

    def _apply_hp(self, m):
        if m['id'] == self.rules_player:
            self.player_mp = m.get('mp', self.player_mp)
            if self.__dict__.get('pending_raise') and getattr(self, 'player_native_dead', False):
                self.pending_raise['hp'] = max(1, int(m['hp'] or 1)); return     # E22 OF_RAISE_PROMPT: stand up only on the client's accept
            if getattr(self, 'player_native_dead', False) and m['hp'] > 0:
                # E10: the field revive (FieldWorlds.ReviveTicks, no healer raise message) also stands the player up natively
                self.player_native_dead = False
                order = self._native_raise_order()
                order = 'a' if order == 'off' else order
                hp = m['hp']

                def done_revive():
                    self.player_hp = hp
                    self.send('UpdateHpMpTp', e3.p_update_hp(hp, self.player_mp), src=self.player)
                    self._player_status(force=True)
                    self.L('REVIVE player native order %s done: SetMode 1, hp %d' % (order, hp))
                self._raise_native(self.player, order, done_revive)
                self.L('REVIVE player (rules field revive, hp %d): native order %s started' % (hp, order))
                return
            if getattr(self, 'player_native_dead', False):
                return
            self.player_hp = m['hp']
            if m.get('hpMax'):
                self.player_hp_max = m['hpMax']
            if m.get('mpMax'):
                self.player_mp_max = m['mpMax']
            if ht.RESULT: ht.result(self, m)
            self.send('UpdateHpMpTp', e3.p_update_hp(m['hp'], m.get('mp', 0)), src=self.player)
            return
        a = self.actors.get(m['id'])
        if a:
            a['hp'] = m['hp']
            if a['kind'] == 'ally':
                a['mp'] = m.get('mp', a['mp'])
                if m.get('hpMax', a['hp_max']) != a['hp_max'] or m.get('mpMax', a['mp_max']) != a['mp_max']:
                    a['hp_max'] = m.get('hpMax', a['hp_max']); a['mp_max'] = m.get('mpMax', a['mp_max'])
                    self._ally_status(a)
                if ht.RESULT: ht.result(self, m)
                self.send('UpdateHpMpTp', e3.p_update_hp(m['hp'], a['mp']), src=a['id'])
                # E15 (lane-jobs 5.3): the party list rows carry their own hp/hpMax (PartyList +0x44/+0x48) and were refreshed only on
                # party/status messages; refresh them on an ally HP change too, at most every 1.0 s (implementation_choice)
                now = time.time()
                if (a['rid'] in getattr(self, 'party_ids', ()) and self.a.e3_party in ('partylist', 'both')
                        and now - getattr(self, 'partylist_hp_at', 0.0) >= 1.0):
                    self.partylist_hp_at = now
                    self._send_partylist(self.party_ids)
                return
            if ht.RESULT and ht.result(self, m) and ht.RESULT == 2:
                return          # OF_HIT_RESULT=2 diagnostic: the 280 just sent stands in for this monster UpdateHpMpTp
            self.send('UpdateHpMpTp', e3.p_update_hp(m['hp'], 0), src=a['id'])

    def _ally_status(self, a):
        """E6 (MEASURED 0xa71a00 / 0xa243d0): StatusEffectList from the ally sets Character HP/max HP/MP/max MP and the helper
        (Buddy) entry's HP/max HP, which ACS 257 zeroes. No statuses are shown on allies yet (the list replaces them)."""
        self.send('StatusEffectList', pm.p_status_effect_list(CLASSJOB.get(a.get('job') or '', 0), a.get('level', 1), a['hp'], a['hp_max'],
                                                              a['mp'], a['mp_max'], statuses=self._status_entries(a['rid'])), src=a['id'])

    # ---- E7: native status icons from the rules' status lists (StatusEffectList 851, MEASURED 0xa71a00: 30 x {u16 id, u16 param,
    # f32 seconds, u32 source} from @0x14; the list REPLACES the actor's statuses, so the whole rules list is sent on every change)
    def _status_entries(self, rid, extra=()):
        out = []
        fsp = self.__dict__.get('front_status', {}) if rid == self.rules_player else {}
        for st in self.status_lists.get(rid, []):
            sid = int(st['statusId'])     # E19: a front-held copy (food) carries the param (ItemFood row) the rules list lacks
            param = int(st.get('param') or 0) or int(fsp.get(sid, {}).get('param') or 0)
            seconds = float(st.get('seconds') or 0)
            if '_weak_deadline' in st:
                seconds = round(st['_weak_deadline'] - time.monotonic(), 1)
                if seconds <= 0:
                    continue
            out.append((sid, param, seconds, self.actor_id(st.get('source'))))
        have = {e[0] for e in out}
        sp = self.__dict__.get('sprint')       # E18: the front-held 衝刺 status of the player (rules accepted it; see _sprint_action)
        if sp and rid == self.rules_player and sp['status'] not in have and sp['until'] > time.time():
            out.append((sp['status'], sp['param'], round(sp['until'] - time.time(), 1), self.player)); have.add(sp['status'])
        if rid == self.rules_player:
            for fs in list(self.__dict__.get('front_status', {}).values()):     # E19: food (item use) held by the front
                if fs['status'] not in have and fs['until'] > time.time():
                    out.append((fs['status'], fs['param'], round(fs['until'] - time.time(), 1), fs.get('source') or self.player)); have.add(fs['status'])
        for sid in extra:
            if sid not in have:
                out.append((sid, 0, 0.0, self.player)); have.add(sid)
        return out[:30]

    def _player_status(self, force_extra=None, force=False):
        if self.rules_player is None:
            return
        extra = set()
        if force_extra:
            extra.add(force_extra)
        for p in self.pending:             # keep a required status until the client's own request for that action arrived
            if p['action'] in REQUIRED_STATUS and not p.get('fallback'):
                extra.add(REQUIRED_STATUS[p['action']])
        ents = self._status_entries(self.rules_player, sorted(extra))
        key = tuple((e[0], e[3]) for e in ents)
        if key == self.status_sent.get('player') and not force_extra and not force:
            return
        self.status_sent['player'] = key
        c = self.c.zs.chara
        hp = getattr(self, 'player_hp', c['hp']); hp_max = self.player_hp_max or c['hp']
        self.send('StatusEffectList', pm.p_status_effect_list(self.a.char_class, c.get('level', 1), hp, hp_max, self.player_mp,
                                                              self.player_mp_max, statuses=ents), src=self.player)
        self.L('STATUS player %s' % [(e[0], round(e[2], 1)) for e in ents])

    def r_status(self, m):
        rid = m['id']
        rows = list(m.get('statuses') or [])
        if rid == self.rules_player and os.environ.get('OF_WEAKNESS_CLOCK') == '1':
            now = time.monotonic()
            rows = [dict(st, _weak_deadline=now + float(st.get('seconds') or 0))
                    if int(st['statusId']) in (43, 44) else st for st in rows]
        self.status_lists[rid] = rows
        if self.a.e3_party in ('partylist', 'both') and self.party_ids and (rid == self.rules_player or rid in self.party_ids):
            self._send_partylist(self.party_ids)       # party rows carry their own status icons
        if rid == self.rules_player:
            self._player_status(force=True); return      # the rules send a list only when it (or an expiry) changed: refreshes go out too
        a = self.actors.get(rid)
        if not a:
            return
        self.status_sent[rid] = tuple((int(st['statusId']), st.get('source')) for st in self.status_lists[rid])
        if a['kind'] == 'ally':
            self._ally_status(a)
        else:
            self.send('StatusEffectList', pm.p_status_effect_list(0, a.get('level', 1), a['hp'], a['hp_max'], 0, 0,
                                                                  statuses=self._status_entries(rid)), src=a['id'])
        self.L('STATUS %s %r %s' % (a['kind'], a['name'], [(int(st['statusId']), round(float(st.get('seconds') or 0), 1)) for st in self.status_lists[rid]]))

    def r_cast(self, m):
        src = m['source']; act = m.get('actionId') or 0; secs = m.get('castSeconds') or 0.0
        tgt = self.actor_id(m.get('target'))
        if src == self.rules_player:
            if m.get('instance') in self.seq_by_instance:
                return          # E8 client-timed: already confirmed and echoed (r_confirmed)
            for k, pc in enumerate(self.pending):
                if pc.get('manual_seq') is not None and pc['action'] == act:
                    # the rules accepted a key press: the client already runs its own cast for this request
                    del self.pending[k]
                    self.seq_by_instance[m.get('instance')] = pc['manual_seq']
                    self.L('CAST player manual seq=%d is rules cast %s' % (pc['manual_seq'], m.get('instance')))
                    return
            if self.player_cast == 'queue':
                # E4_CAST_QUEUE: the client runs its own UseAction (central cast bar, animation, recast, request 473)
                pc = dict(action=act, instance=m.get('instance'), t=time.time(), target=tgt, secs=secs,
                          client_secs=m.get('sheetCastSeconds') if m.get('sheetCastSeconds') is not None else secs, gcd=True)
                self.pending.append(pc)
                self.L('CAST player rules action %d target %#x (rules %s, %.2fs): to the queue' % (act, tgt, m.get('instance'), secs))
                self._q_submit(pc)
            elif self.player_cast == 'actorcast' and secs > 0:
                self.send('ActorCast', e3.p_actor_cast(act, secs, tgt, self.rot, self.pos), src=self.player)
                self.c.ipc('ActorControlSelf', e3.p_acs(16, e3.GCD_RECAST_INDEX, 0, int(max(secs, 2.5) * 100)))
            return
        a = self.actors.get(src)
        if a and act and secs > 0:
            # E25 monster skills: the rules footprint (origin, direction) is what the client draws from the Action sheet omen
            if a['kind'] == 'enemy' and m.get('rot') is not None:
                a['rot'] = float(m['rot'])
                pos = tuple(m.get('castPos') or a['pos'])
                self.send('ActorCast', e3.p_actor_cast(act, ht.bar(self, a, act, secs) if ht.CASTBAR else secs, tgt, a['rot'], pos), src=a['id'])
                self.L('MOBCAST %r id %#x action %d %.2fs %s at %s rot %.2f -> %#x' % (a.get('name'), a['id'], act, secs, m.get('shape'),
                                                                                   [round(x, 1) for x in pos], a['rot'], tgt))
                return
            self.send('ActorCast', e3.p_actor_cast(act, ht.bar(self, a, act, secs) if ht.CASTBAR else secs, tgt, a['rot'], a['pos']), src=a['id'])
            if a['kind'] == 'ally':
                self.L('CAST ally %r id %#x action %d %.2fs -> %#x' % (a['name'], a['id'], act, secs, tgt))
                self._shot('ally-cast-%s-%d' % (a.get('job'), act))

    # ---- E8 item 1: client-timed player casts (rules: src/Reimagined.Combat/ClientTimed.cs)
    def r_intent(self, m):
        """The rules decided the player's next action but do not start it: the client is asked to perform it (0x750 queue). Its
        own 473 confirms it to the rules, which start the cast at that moment (one timeline for bar, damage, MP, gauge, recast)."""
        if m.get('source') != self.rules_player:
            return
        self.client_timed = True
        act = m.get('actionId') or 0; tgt = self.actor_id(m.get('target'))
        if m.get('target') == self.rules_player or not m.get('gcd') and m.get('target') is None:
            tgt = self.player
        pc = dict(action=act, instance=m.get('instance'), t=time.time(), target=tgt, rules_target=m.get('target'), secs=0,
                  client_secs=m.get('sheetCastSeconds') or 0, gcd=bool(m.get('gcd')), intent=True, utility=not m.get('gcd'))
        self.pending.append(pc)
        self.L('INTENT player rules %s action %d target %#x (%s): to the queue' % (pc['instance'], act, tgt, 'GCD' if pc['gcd'] else 'oGCD'))
        self._q_submit(pc)

    def r_confirmed(self, m):
        seq = m.get('seq'); intent = m.get('intent')
        self.confirm_by_intent.pop(intent, None)
        if m.get('accepted') and m.get('fizzled'):
            # E10 (rules client-confirm-retarget-v1): the request named an enemy that is gone and no other is in reach: the rules
            # accept it without effect; the client's action is answered with an Effect without entries (no ACS 700)
            self.intent_targets.pop(intent, None)
            self._player_effect(dict(actionId=m.get('actionId'), target=None, amount=0), seq)
            self.L('CONFIRM seq=%s intent %s FIZZLED in the rules (target gone, none in reach): empty Effect' % (seq, intent))
            return
        if not m.get('accepted'):
            # the rules refused at the client's request time (target gone, out of range/sight): end the client's own cast
            self.c.ipc('ActorControlSelf', e3.p_acs(700, 0, 1, m.get('actionId') or 0, 0, 0, seq))
            self.L('CONFIRM seq=%s intent %s REFUSED by the rules (%s): client cast ended (ACS 700)' % (seq, intent, m.get('reason')))
            return
        inst = m.get('instance')
        if inst:
            self.seq_by_instance[inst] = seq
        secs = float(m.get('castSeconds') or 0)
        if secs > 0 and getattr(self.a, 'bridge_echo_cast', 1):
            self.send('ActorCast', e3.p_actor_cast(m['actionId'], secs, self.intent_targets.pop(intent, INVALID), self.rot, self.pos), src=self.player)
        self.L('CONFIRM seq=%s intent %s -> rules cast %s %.2fs (TC sheet base %.2fs, not the client-modified cast) at host t=%.3f' % (seq, intent, inst, secs, float(m.get('sheetCastSeconds') or 0), float(m.get('hostT') or 0)))
        for p in list(self.pending):           # a rules effect that arrived before `confirmed` (instants resolve at once)
            if p.get('effect_for') == inst:
                self.pending.remove(p); self._player_effect_after_cast(p['effect'], seq)

    def _target_of(self, inst):
        return getattr(self, 'confirm_targets', {}).get(inst, INVALID)

    def r_intent_expired(self, m):
        inst = m.get('instance')
        left = [p for p in self.pending if p.get('instance') == inst]
        self.pending = [p for p in self.pending if p.get('instance') != inst]
        if self.qslot is not None and self.qslot.get('instance') == inst:
            self.qslot = None
        self.L('INTENT %s expired in the rules (%s)%s' % (inst, m.get('reason'), ' (still queued here: dropped)' if left else ''))
        if any(p.get('sent') for p in left):
            self._q_clear('intent %s expired in the rules (%s)' % (inst, m.get('reason')))
            threading.Timer(0.05, self._q_timer).start()

    def _q_clear(self, why):
        """E10 (launch_mem.py E10_STUB, MEASURED 0x8a0206): 0x750 with type 0 sets the client's queued flag [AM+0x68] to 0, so an
        action the client has not requested yet is never requested (e9c: three Addle requests arrived after their intents expired and
        were refused by the rules). A request already sent is not affected (the rules answer it: retarget or fizzle)."""
        if not getattr(self.a, 'bridge_queue_clear', 1):
            return
        self.c.ipc('ActorControlSelf', e3.p_acs(CAT_CAST_QUEUE, 0, 0, 0, 0))
        self.queue_clears = getattr(self, 'queue_clears', 0) + 1
        self.L('QUEUE clear (%s)' % why)

    def _intent_failed(self, pc, why):
        if pc.get('intent') and self.link:
            self.link.send(type='intent-failed', intent=pc['instance'], reason=why)

    # ---- E7 queue pacing
    def _q_submit(self, pc):
        self.qwait.append(pc)
        self._q_pump()

    def _q_schedule(self, at):
        if self.q_timer_at and self.q_timer_at <= at:
            return
        self.q_timer_at = at
        threading.Timer(max(0.02, at - time.time()), self._q_timer).start()

    def _q_timer(self):
        with self.lock:
            self.q_timer_at = 0.0
            if self.in_world and not self.zoning:
                self._q_pump()

    def _q_pump(self):
        now = time.time()
        if self.qwait and self.qslot is None and not getattr(self, 'zone_finished', True):
            # E8 (e8b 320.291, frame e8b-19 「目前狀態無法使用。」): monsters that aggro the arrival spot make the rules decide
            # before the client's FinishZoning; a queue sent then is refused by the client. Wait for the client's own FinishZoning
            # (not the fallback `ready`); the host also holds the field until then (Bridge.FieldHeld).
            self._q_schedule(now + 0.25)
            return
        if self.qslot is not None:
            hold = self.qslot.get('hold', Q_HOLD_S)
            if now - self.qslot['t'] < hold:
                self._q_schedule(self.qslot['t'] + hold + 0.01)
                return
            self.L('QUEUE slot %s (action %d) got no client request within %.1f s: released' % (self.qslot['instance'], self.qslot['action'], hold))
            self._q_clear('slot %s released without a request' % self.qslot['instance'])
            self._intent_failed(self.qslot, 'no-request-%.1fs' % hold)
            if self.qslot in self.pending and self.qslot.get('intent'):
                self.pending.remove(self.qslot)
            self.qslot = None
        while self.qwait:
            pc = self.qwait[0]
            if pc not in self.pending:            # cancelled / answered meanwhile
                self.qwait.pop(0); continue
            if now - pc['t'] > Q_STALE_S:
                self.qwait.pop(0)
                self.L('QUEUE drop %s (action %d): waited %.1f s, the rules moved on' % (pc['instance'], pc['action'], now - pc['t']))
                pc['fallback'] = True
                self._intent_failed(pc, 'stale')
                continue
            if pc.get('gcd') and now < self.client_gcd_ready - GCD_EARLY_S:
                self._q_schedule(self.client_gcd_ready - GCD_EARLY_S)
                return
            fresh = self._spawned_at(pc['target']) + SPAWN_SETTLE_S
            if now < fresh:
                # E7 (e7f 435.040, frame e7f-66 「無法指定目標。」): a queue sent in the same ms as the target's NpcSpawn is
                # refused; the client has no such actor yet
                self._q_schedule(fresh)
                return
            self.qwait.pop(0)
            self._q_send(pc, now)
            return

    def _spawned_at(self, actor_id):
        for a in self.actors.values():
            if a['id'] == actor_id:
                return a.get('t_spawn', 0.0)
        return 0.0

    def _q_send(self, pc, now):
        act = pc['action']
        if act in REQUIRED_STATUS:
            self._player_status(force_extra=REQUIRED_STATUS[act])
        pc['t'] = now; pc['sent'] = True; self.qslot = pc
        self.last_q_target = pc.get('target'); self.last_q_target_t = now
        # E10 (e9c intent 34: Addle sent with 1.44 s of the client's Fire left, released at 1.6 s, 0.18 s after the cast ended): the
        # client keeps the entry through its cast and lock, so the hold covers the cast still running plus Q_HOLD_S
        pc['hold'] = Q_HOLD_S + max(0.0, self.client_cast_end - now)
        if getattr(self, 'move_active', False):
            self._move_stop('a queued action (the client does not cast while it runs)')
        self.c.ipc('ActorControlSelf', e3.p_acs(CAT_CAST_QUEUE, 1, act, pc['target'] & 0xFFFFFFFF, 0))
        self.L('QUEUE send %s action %d target %#x (%s; client gcd ready in %.2f s, client cast left %.2f s)' % (
            pc['instance'], act, pc['target'], 'GCD' if pc.get('gcd') else 'oGCD', max(0.0, self.client_gcd_ready - now), max(0.0, self.client_cast_end - now)))
        wait = max(QUEUE_FALLBACK_S, pc['hold'] + 0.4)
        if pc.get('utility'):
            threading.Timer(wait, self._utility_timeout, args=(pc['instance'],)).start()
        else:
            threading.Timer(wait, self._queue_fallback, args=(pc['instance'], act, pc.get('secs', 0), pc['target'])).start()
        self._q_schedule(now + pc['hold'] + 0.01)

    def _client_request(self, pc, d, now):
        """The client's own 473 for a queued action: free the slot, take the client's GCD/cast start, log the oGCD->GCD delay."""
        if self.qslot is pc:
            self.qslot = None
        gcd = bool(pc.get('gcd'))
        # E7 (e7e 737.179): the client executes a request only after its own cast has ended, so any 473 proves the previous
        # cast is over (the sheet-time estimate was 0.37 s late there): release the held Effects first, in order.
        self.client_cast_end = min(self.client_cast_end, now)
        self._release_held()
        if gcd:
            self.client_gcd_ready = now + CLIENT_GCD_S
            self.client_cast_end = now + float(pc.get('client_secs') or 0)
        prev = self.last_client_req
        if prev and not prev[2] and gcd:
            self.L('LOCK oGCD %d request -> GCD %d request %.3f s (GCD queued %.3f s after the oGCD request)' % (
                prev[1], d['action'], now - prev[0], pc['t'] - prev[0]))
        self.last_client_req = (now, d['action'], gcd)
        self.last_client_seq = (d['seq'], d['action'])       # E14: ended with ACS 700 when a zone change cuts the cast
        if d['action'] in REQUIRED_STATUS:
            threading.Timer(0.3, self._player_status_timer).start()
        threading.Timer(0.05, self._q_timer).start()

    def _player_status_timer(self):
        with self.lock:
            if self.in_world and not self.zoning:
                self._player_status()

    def _queue_fallback(self, instance, act, secs, tgt):
        with self.lock:
            left = [p for p in self.pending if p['instance'] == instance]
            if not left or not self.in_world:
                return
            # E5: no ActorCast / recast fallback any more. e5a and e5d showed that putting the local player into a server cast plus
            # a recast at this point makes the client skip its next queued actions too (no 473 for the rest of the run); the
            # rules' effect is still shown (seq 0) when it lands.
            self.L('CAST player queue: no ActionRequest for %s within %.1f s; effect will be sent with seq 0' % (instance, QUEUE_FALLBACK_S))
            for p in left:
                p['fallback'] = True
                if p.get('intent'):
                    self._intent_failed(p, 'no-request-%.1fs' % QUEUE_FALLBACK_S); self.pending.remove(p)

    def r_cancel(self, m):
        if m['source'] == self.rules_player:
            inst = m.get('instance')
            seq = self.seq_by_instance.pop(inst, None)
            self.pending = [p for p in self.pending if p['instance'] != inst]
            if seq is not None and m.get('reason') != 'client-cancel':
                # the client runs its own cast for this request: end it (MEASURED 0xa7b8f3 clears queued action and cast)
                self.c.ipc('ActorControlSelf', e3.p_acs(700, 0, 1, m.get('actionId') or 0, 0, 0, seq))
            self.L('CANCEL player cast %s (%s) seq %s' % (inst, m.get('reason'), seq))
            return
        a = self.actors.get(m['source'])
        if a:
            self.send('ActorControl', e3.p_actor_control(15, 0, m.get('actionId') or 0), src=a['id'])   # cat 15 CancelCast (REFERENCE)

    def r_effect(self, m):
        src = m['source']; act = m.get('actionId') or 7; tgt = self.actor_id(m.get('target'))
        amount = int(m.get('amount') or 0)
        eff = [effect_heal(amount)] if m.get('heal') else ([e3.effect_damage(amount)] if amount > 0 else [])
        if src == self.rules_player and m.get('instance') in self.seq_by_instance:
            # E8 client-timed: the rules cast started at the client's own request; its effect answers that request's seq.
            # (get, not pop: an area spell has one effect per target, all with the same seq)
            self._player_effect_after_cast(m, self.seq_by_instance[m.get('instance')])
            return
        if src == self.rules_player and m.get('utility'):
            mode = getattr(self.a, 'bridge_player_utility', 'queue')
            if mode == 'off':
                self.L('UTILITY player action %s (not shown: --bridge-player-utility off)' % act)
                return
            if mode == 'queue' and self.player_cast == 'queue':
                # E6: e6a showed a server Effect (seq 0) for the player's oGCD made the client refuse its next queued GCDs
                # ("目前狀態無法使用", no 473 for the rest of the run); e6c without it kept 7/9 native. The client runs the oGCD itself
                # (animation, recast on the hotbar) from the queue; its 473 is answered with this effect.
                pc = dict(action=act, instance=m.get('instance'), t=time.time(), target=tgt, secs=0, effect=m, utility=True, gcd=False)
                self.pending.append(pc)
                self.L('UTILITY player rules action %d target %#x (rules %s): to the queue' % (act, tgt, m.get('instance')))
                self._q_submit(pc)
                return
        hot = m.get('tick') == 'hot'
        if ':dot:' in str(m.get('instance') or '') or hot:
            # E7: a DoT/HoT tick is no action of its source: an Effect would replay Thunder/Regen every tick and (player, seq 0)
            # disturb the client's own cast state. REFERENCE (Sapphire ActorControlType HPFloatingText 0x17, CalcResultType
            # TypeDamageHp 3 / TypeRecoverHp 4): floating text from the target. HP bars follow the rules' hp messages either way.
            dst = self.player if m.get('target') == self.rules_player else (self.actors.get(m.get('target')) or {}).get('id')
            if dst and amount > 0:
                self.send('ActorControl', e3.p_actor_control(23, 0, 4 if hot else 3, amount), src=dst)
            self.L('%s tick %s %s -> %#x amount %d (ActorControl 23 from the target)' % ('HOT' if hot else 'DOT', m.get('source'), m.get('instance') or m.get('ability'), tgt, amount))
            return
        if src == self.rules_player and m.get('auto'):
            self._player_auto_effect(m, time.time())
            return
        if src == self.rules_player:
            inst = m.get('instance')
            seq = self.seq_by_instance.pop(inst, None)
            if seq is None:
                for p in self.pending:
                    if p['instance'] == inst and not p.get('fallback'):
                        p['effect'] = m           # the client's own request is still due: answer it then
                        threading.Timer(1.5, self._flush_effect, args=(inst,)).start()
                        return
                self.pending = [p for p in self.pending if p['instance'] != inst]
            if seq is None:
                self._seq0_effect(m, 'no client request for this rules action')
            else:
                self._player_effect_after_cast(m, seq)
            return
        a = self.actors.get(src)
        if not a:
            return
        self.global_seq += 1
        self.send('Effect', e3.p_effect(tgt, act, self.global_seq, eff, a['rot']), src=a['id'])
        if a['kind'] == 'enemy' and a.get('hp', 1) > 0:
            self._change_hate(a, True)
        self._note_hit(m)
        if a['kind'] == 'ally':
            self._shot('ally-hit-%s-%s' % (a.get('job'), act))
            self.L('EFFECT ally %r id %#x action %s -> %#x amount %d%s%s' % (a['name'], a['id'], act, tgt, amount, ' heal' if m.get('heal') else '',
                                                                       ' utility' if m.get('utility') else ''))

    def _shot(self, label, force=False):
        """E7: ask capture_window.py --trigger for a burst now (ally attack frames; at most one burst per 4 s, 40 per run)."""
        path = getattr(self.a, 'bridge_shot_trigger', '')
        now = time.time()
        if not path or now - self.shot_last < 4.0 or self.shot_count >= 40:
            return
        if not force and getattr(self.a, 'bridge_shot_on', 'ally') == 'move':
            return
        self.shot_last = now; self.shot_count += 1
        try:
            with open(path, 'a', encoding='utf-8') as f:
                f.write('%.3f %s\n' % (now, label))
            self.L('SHOT trigger %s' % label)
        except OSError as e:
            self.L('SHOT trigger failed %r' % e)

    def _utility_timeout(self, inst):
        with self.lock:
            left = [p for p in self.pending if p['instance'] == inst and p.get('utility')]
            if left:
                self.pending = [p for p in self.pending if p not in left]
                self.L('UTILITY %s: no client request within %.1f s; not shown (no seq-0 Effect, see e6a)' % (inst, QUEUE_FALLBACK_S))

    def _flush_effect(self, inst):
        with self.lock:
            for k, p in enumerate(self.pending):
                if p['instance'] == inst and p.get('effect'):
                    if p.get('sent') and not p.get('fallback') and time.time() - p['t'] < QUEUE_FALLBACK_S:
                        threading.Timer(0.3, self._flush_effect, args=(inst,)).start()   # its request may still come
                        return
                    del self.pending[k]
                    if self.qslot is p:
                        self.qslot = None
                    self._seq0_effect(p['effect'], 'no client request arrived')
                    return

    def _player_effect_after_cast(self, m, seq):
        """E7, opt-in (--bridge-effect-hold 1): hold a player Effect until the estimated client cast end (+0.1 s), the order a
        server keeps. Off by default: e7e showed the 579 lockups came from the seq-0 race (see _seq0_effect), not from an early
        seq>0 Effect (e7e 755.259 was held and still followed by 579); the sheet-time estimate was 0.37 s late and the hold
        lengthened the oGCD->GCD lock to 0.975 s."""
        if not getattr(self.a, 'bridge_effect_hold', 0):
            self._player_effect(m, seq)
            return
        wait = self.client_cast_end + CAST_END_MARGIN_S - time.time()
        if wait > 0:
            self.L('EFFECT seq %d held up to %.2f s until the client cast has ended (or its next request)' % (seq, wait))
            item = [m, seq]
            self.held.append(item)
            def later():
                with self.lock:
                    if item in self.held:
                        self.held.remove(item); self._player_effect(m, seq)
            threading.Timer(wait, later).start()
            return
        self._player_effect(m, seq)

    def _release_held(self):
        while self.held:
            m, seq = self.held.pop(0)
            self.L('EFFECT seq %d released: the client sent its next request' % seq)
            self._player_effect(m, seq)

    def _player_auto_effect(self, m, first):
        """E24 timing audit item 4: the player's auto-attack (Action 7/8, never a client request) as a seq-0 Effect when no client
        cast or queued request is outstanding (the _seq0_effect race), retried for AUTO_EFFECT_RETRY_S. The target's held HP is
        pushed to land HIT_DELAY_S after the Effect actually goes out. If it never can, the number is shown as floating text from
        the target (ActorControl 23, as DoT ticks) when the HP lands, so the bar never drops without a shown hit."""
        now = time.time()
        busy = (self.qslot is not None and self.qslot.get('sent')) or now < self.client_cast_end + 0.15
        tgt_rid = m.get('target'); amount = int(m.get('amount') or 0)
        if not busy:
            self.seq0_sent += 1
            self._player_effect(m, 0)
            self.L('AUTO shown seq 0 -> %s amount %d after %.2f s' % (tgt_rid, amount, now - first))
            return
        if now - first < AUTO_EFFECT_RETRY_S:
            self._push_hp(tgt_rid, now + 0.1 + HIT_DELAY_S)
            def again():
                with self.lock:
                    if self.in_world and not self.zoning:
                        self._player_auto_effect(m, first)
            threading.Timer(0.1, again).start()
            return
        self._hit_text_only(m)
        self.L('AUTO suppressed -> %s amount %d (client busy %.2f s): floating text from the target instead' % (tgt_rid, amount, now - first))

    def _note_hit(self, m, text_only=False):
        """E24 timing: an Effect with an amount went out for target rid now: its HP lands HIT_DELAY_S after this send (not after
        the rules' settlement), and a fall waits for it (r_death)."""
        rid = m.get('target')
        if not rid or HIT_DELAY_S <= 0 or not int(m.get('amount') or 0):
            return
        now = time.time()
        if ht.ACTIVE:       # E26-hittiming: per-action landing (OF_HIT_TMB) and the entry an EffectResultBasic answers (OF_HIT_RESULT)
            d = ht.note(self, m, now, HIT_DELAY_S, text_only, None if text_only else self.global_seq)
        else:
            d = HIT_DELAY_S
            self.__dict__.setdefault('hit_at', {})[rid] = now
            self._push_hp(rid, now + HIT_DELAY_S)
        self.L('HIT %s amount %s instance %s effect sent; HP due +%.2f s' % (rid, m.get('amount'), m.get('instance'), d))

    def _hit_text_only(self, m):
        """E24 timing: a player Effect that cannot be shown (seq-0 race) still shows its number as floating text from the target
        (ActorControl 23, as DoT ticks), so the HP bar never drops without a shown hit."""
        amount = int(m.get('amount') or 0)
        dst = self.player if m.get('target') == self.rules_player else (self.actors.get(m.get('target')) or {}).get('id')
        if dst and amount > 0:
            self.send('ActorControl', e3.p_actor_control(23, 0, 4 if m.get('heal') else 3, amount), src=dst)
            self._note_hit(m, True)       # text only: no Effect went out (E26-hittiming keeps HIT_DELAY_S for it)

    def _push_hp(self, rid, due):
        """Delay every held HP of rid to at least `due` (keeps order)."""
        items = self.__dict__.get('hp_q', {}).get(rid)
        if not items:
            return
        for k, (d, hm) in enumerate(items):
            if d < due:
                items[k] = (due, hm)
        threading.Timer(max(0.0, due - time.time()) + 0.001, self._hp_release, args=(rid,)).start()

    def _seq0_effect(self, m, why):
        """E7 (MEASURED 0x8b9220 -> 0x8b9bc5): a seq-0 Effect from the local player zeroes the player's cast-info; a local cast then
        never clears Conditions 0x1b/0x57 (cleared only at 0x8c49c8/0x8a59bc), so every later request fails with LogMessage 579
        「目前狀態無法使用」. Never send one while the client may be casting; the monster's HP bar still follows the rules."""
        now = time.time()
        if self.qslot is not None and self.qslot.get('sent'):
            # E7 (e7d 380.671/380.673, e7e 751.645/751.651): the fallback Effect left 2-6 ms after the next queue send; the
            # client started that cast at the same moment, its cast-info was zeroed and every later request got 579.
            self.L('EFFECT %s: %s; NOT shown (queued request %s outstanding: the client may be starting its cast)' % (
                m.get('instance'), why, self.qslot.get('instance')))
            self._hit_text_only(m)
            return
        if now < self.client_cast_end + 0.15:
            self.L('EFFECT %s: %s; NOT shown (client cast active for %.2f s; a seq-0 Effect would leave the client stuck in Casting)' % (
                m.get('instance'), why, self.client_cast_end - now))
            self._hit_text_only(m)
            return
        self.seq0_sent += 1
        self.L('EFFECT %s: %s; sent with seq 0 (no client cast active; seq-0 player Effects so far %d)' % (m.get('instance'), why, self.seq0_sent))
        self._player_effect(m, 0)

    def _player_effect(self, m, seq):
        tgt = self.actor_id(m.get('target')); amount = int(m.get('amount') or 0)
        eff = [effect_heal(amount)] if m.get('heal') else ([e3.effect_damage(amount)] if amount > 0 else [])
        self.global_seq += 1
        self.send('Effect', e3.p_effect(tgt, m.get('actionId') or 7, self.global_seq, eff, self.rot, src_seq=seq,
                                        flags=self.a.e3_effect_flags), src=self.player)
        self._note_hit(m)
        self.L('EFFECT player action %s -> %#x amount %d seq %d%s' % (m.get('actionId'), tgt, amount, seq, ' utility (oGCD, no queue)' if m.get('utility') else ''))

    def r_death(self, m):
        """E24 timing audit item 2: the fall waits for the lethal hit's HP (held by r_hp); released by _hp_release."""
        rid = m['id']; now = time.time()
        if (self.__dict__.get('_escort') or {}).get('id') == rid:
            self.r_despawn(m)
            return
        # a monster killed this diff is no longer in the view, so no hp message precedes its death: the hold is also time based
        # (last Effect with an amount to it + HIT_DELAY_S; a pending auto-attack retry counts through _push_hp/_hp_held_until)
        due = max(self._hp_held_until(rid), ht.fall_due(self, rid, HIT_DELAY_S) if ht.ON else self.__dict__.get('hit_at', {}).get(rid, 0.0) + HIT_DELAY_S) if HIT_DELAY_S > 0 else 0.0
        if due > now:
            self.__dict__.setdefault('death_q', {}).setdefault(rid, []).append(m)
            self.L('DEATH %s held until its lethal hit lands (%.2f s)' % (rid, due - now))
            threading.Timer(due - now + 0.002, self._death_release, args=(rid,)).start()
            return
        self._apply_death(m)

    def _death_release(self, rid):
        with self.lock:
            if os.environ.get('OF_HP_RELEASE_ORDER') == '1' and self.__dict__.get('hp_q', {}).get(rid):
                # A due timestamp does not guarantee the HP callback acquired the lock first.
                # Leave the death queued for that callback even when both timers are overdue.
                return
            if self._hp_held_until(rid) > time.time():
                return          # _hp_release sends it after the last held HP
            for d in self.__dict__.get('death_q', {}).pop(rid, []):
                if self.in_world and not self.zoning:
                    self._apply_death(d)

    def _apply_death(self, m):
        a = self.actors.get(m['id'])
        killer = self.actor_id(m.get('killer'))
        if a:
            a['hp'] = 0
            if ht.RESULT: ht.result_death(self, m['id'])
            self.send('UpdateHpMpTp', e3.p_update_hp(0), src=a['id'])      # the rules' view drops dead monsters; show the empty bar
            self.send('ActorControl', e3.p_actor_control(6, killer), src=a['id'])
            self.send('ActorControl', e3.p_actor_control(14, 0, 0), src=a['id'])
            self.send('ActorControl', e3.p_actor_control(2, 2), src=a['id'])
            self._change_hate(a, False)
            self.L('DEATH %s %r killer %#x' % (m['id'], a['name'], killer))
        elif m['id'] == self.rules_player:
            if getattr(self.a, 'bridge_native_player_death', 0) or os.environ.get('OF_NATIVE_DEATH', '1') != '0':
                # E10 (research work/e10/deathraise/findings.txt, MEASURED dispatcher 0xa73d80; opt-in): the player falls like an NPC:
                # HP 0, Kill (cat 14, default timeline) and SetMode 2 (Dead). After 3.0 s dead the client's own Revive state shows the
                # home-point dialog (it needs a click; the rules revive the player after 5 s, see r_raise). The client's queue slot and
                # cast-end estimate are reset: a dead character's queued action is never requested.
                self.player_hp = 0
                self.send('UpdateHpMpTp', e3.p_update_hp(0, self.player_mp), src=self.player)
                self.send('ActorControl', e3.p_actor_control(14, 0, 0), src=self.player)
                self.send('ActorControl', e3.p_actor_control(2, 2, 0), src=self.player)
                self.qslot = None; self.client_cast_end = 0.0; self.player_native_dead = True
                self._q_clear('player down')
                self.L('DEATH player: native fall (AC 14, SetMode 2); the client shows its Revive dialog after 3 s (return: CT 200 arg 8)')
            else:
                self.L('DEATH player (rules revive in 5 s)')
            if eab is not None: eab.on_death(self)   # E28 event-abort-cleanup `death` (OF_EVENT_ABORT only): open events finished after the fall

    RAISE_VFX = 113          # REFERENCE only (Sapphire GM Raise / Kawari Resurrection pass 113 in AC 200 p4); not verified in TC data
    RAISE_STAND_S = 2.2      # INFERRED: ActionTimeline 77 normal/revive length is not measured; SetMode 1 earlier cuts it (0x8bfeb3)

    def r_death_return_result(self, m):
        self.L('DEATH return result %s' % m)
        if m.get('moved'):
            self.player_native_dead = False       # the zone change spawns the player standing (PlayerSpawn after the client's 866)
            # e20b-edh frame 68: the spawn after the return showed HP 0 (cached from the fall); the rules restored full HP, so spawn with max
            self.player_hp = self.player_hp_max or self.c.zs.chara.get('hp') or 1
            # the rules' 衰弱 lives in the field world; a return lands in a town, so the front holds it (shown by the FinishZoning resend)
            self.front_status = self.__dict__.get('front_status', {})
            self.front_status[43] = dict(status=43, param=0, until=time.time() + 100)

    def _native_raise_order(self):
        mode = getattr(self.a, 'bridge_native_raise', 'off')
        if mode == 'off' and os.environ.get('OF_NATIVE_DEATH', '1') != '0':
            mode = 'a'       # E20: the native fall needs a native stand-up (AC 200 p2 1: timeline 77 + LogMessage 560, E10 MEASURED)
        if mode == 'cycle':
            self.raise_n = getattr(self, 'raise_n', 0) + 1
            return 'abc'[(self.raise_n - 1) % 3]
        return mode

    def _raise_native(self, src, order, finish):
        """E10 native stand-up (findings.txt, MEASURED handlers; which order the client shows best is what the run checks):
        a = AC 200 (p2 1 plays ActionTimeline 77 normal/revive and LogMessage 560, p4 VFX 113 REFERENCE), then SetMode 1 after the
            animation; b = AC 81 (timeline 77 only), then SetMode 1; c = SetMode 1 first, then AC 81."""
        if order == 'a':
            self.send('ActorControl', e3.p_actor_control(200, 0, 1, 0, self.RAISE_VFX), src=src)
        elif order == 'b':
            self.send('ActorControl', e3.p_actor_control(81, 0, 0), src=src)
        else:
            self.send('ActorControl', e3.p_actor_control(2, 1, 0), src=src)
            self.send('ActorControl', e3.p_actor_control(81, 0, 0), src=src)
            finish(); return

        def later():
            with self.lock:
                self.send('ActorControl', e3.p_actor_control(2, 1, 0), src=src)
                finish()
        threading.Timer(self.RAISE_STAND_S, later).start()

    # ---- E22 OF_RAISE_PROMPT (opt-in; work/lane-wf/attune-raise/first-pass.md (7) and patch P1, MS from the exe): the original
    # accept/decline dialog. Status 148 復活 on the dead player opens dialog kind 2 (raiser name from entry+8, countdown from the
    # status time); accept = CT 200 {5}, decline = CT 205 {0}; while 148 stays after a decline no dialog shows, so it is removed at once.
    RAISE_OFFER_S = 60.0      # INF (offer length not in the sheets)
    RAISE_STATUS = 148

    def _raise_offer(self, m, order):
        src = self.actor_id(m.get('source')) or 0xE0000000
        self.pending_raise = dict(hp=max(1, int(m.get('hp') or 1)), order=order, source=src, until=time.time() + self.RAISE_OFFER_S,
                                  ability=m.get('ability'))
        self.front_status = self.__dict__.get('front_status', {})
        self.front_status[self.RAISE_STATUS] = dict(status=self.RAISE_STATUS, param=0, until=time.time() + self.RAISE_OFFER_S, source=src)
        self._player_status(force=True)
        self.L('RAISE offer to the player from %#x (%s): status 148 for %.0f s, waiting for CT 200 {5} / CT 205' % (src, m.get('ability'), self.RAISE_OFFER_S))
        pr = self.pending_raise

        def expire():
            with self.lock:
                if self.__dict__.get('pending_raise') is pr:
                    self._raise_answer(False, 'offer expired')
        t = threading.Timer(self.RAISE_OFFER_S, expire); t.daemon = True; t.start()

    def _raise_answer(self, accepted, why):
        pr = self.__dict__.pop('pending_raise', None)
        self.__dict__.get('front_status', {}).pop(self.RAISE_STATUS, None)
        if not pr:
            return
        if pr.get('rules'):
            # E23: the rules wait for the answer; accept -> the rules send 'raise' (no offer) and r_raise stands the player up
            self.link.send(type='raise-answer', accepted=bool(accepted), why=why)
            if not accepted:
                self._player_status(force=True)
            self.L('RAISE %s (%s): answer sent to the rules' % ('accepted' if accepted else 'declined', why))
            return
        if not accepted:
            self._player_status(force=True)       # 148 gone: the client's return dialog comes back on its own
            self.L('RAISE declined (%s): status 148 removed; the return dialog (CT 200 arg 8) is the way out' % why)
            return
        self.player_native_dead = False
        hp = pr['hp']

        def done_player():
            self.player_hp = hp
            self.send('UpdateHpMpTp', e3.p_update_hp(hp, self.player_mp), src=self.player)
            self._player_status(force=True)
            self.L('RAISE player accepted, native order %s done: SetMode 1, hp %d' % (pr['order'], hp))
        self._raise_native(self.player, pr['order'], done_player)
        self.L('RAISE accepted (%s): stand-up started' % why)

    def r_raise(self, m):
        """E7 (RoleRotation healers): a raised ally stands up. implementation_choice: the client keeps a dead NPC lying after
        ActorControl 14 and no revive packet for NPCs is measured on this route, so the actor is deleted and spawned again
        (same rules id, new actor id) standing with the rules' HP; the party rows are rebuilt with it."""
        a = self.actors.get(m.get('id'))
        if a and a['kind'] == 'escort':
            return  # Only a new attempt can replace a lost escort.
        order = self._native_raise_order()
        if m.get('offer') and m.get('id') == self.rules_player:
            # E23: rules-side prompt (default on): the rules hold the raise until the client answers
            if getattr(self, 'player_native_dead', False) and order != 'off':
                self._raise_offer(m, order); self.pending_raise['rules'] = True
            else:
                self.link.send(type='raise-answer', accepted=True, why='player not shown dead (no prompt possible)')
            return
        if not a and m.get('id') == self.rules_player and getattr(self, 'player_native_dead', False) and order != 'off':
            hp = max(1, int(m.get('hp') or 1))
            self.player_native_dead = False

            def done_player():
                self.player_hp = hp
                self.send('UpdateHpMpTp', e3.p_update_hp(hp, self.player_mp), src=self.player)
                self._player_status(force=True)
                self.L('RAISE player native order %s done: SetMode 1, hp %d' % (order, hp))
            self._raise_native(self.player, order, done_player)
            self.L('RAISE player native order %s started (%s)' % (order, m.get('ability')))
            return
        if not a:
            self.L('RAISE %s (%s): %s' % (m.get('id'), m.get('ability'), 'the player: rules revive' if m.get('id') == self.rules_player else 'not shown'))
            return
        if order != 'off':
            hp = max(1, int(m.get('hp') or 1))

            def done():
                a['hp'] = hp
                self.send('UpdateHpMpTp', e3.p_update_hp(hp, a.get('mp', 0)), src=a['id'])
                if a['kind'] == 'ally':
                    self._ally_status(a)
                if a['rid'] in self.party_ids:
                    self.r_party(dict(members=[dict(id=x) for x in self.party_ids]))
                self.L('RAISE %s %r native order %s done: SetMode 1, hp %d' % (a['rid'], a['name'], order, hp))
            self._raise_native(a['id'], order, done)
            self.L('RAISE %s %r by %s (%s): native order %s started (same actor %#x)' % (a['rid'], a['name'], m.get('source'), m.get('ability'), order, a['id']))
            return
        self.r_despawn(dict(id=a['rid']))
        self.r_spawn(dict(id=a['rid'], kind=a['kind'], x=a['pos'][0], y=a['pos'][1], z=a['pos'][2], rot=a.get('rot', 0.0), name=a['name'],
                          jobId=a.get('job'), hp=max(1, int(m.get('hp') or 1)), hpMax=a['hp_max'], mp=a.get('mp', 0), mpMax=a.get('mp_max', 0),
                          level=a.get('level', 1)))
        b = self.actors.get(a['rid'])
        if b and a['rid'] in self.party_ids:
            self.r_party(dict(members=[dict(id=x) for x in self.party_ids]))     # rows point at the new actor id
        self.L('RAISE %s %r by %s (%s): respawned standing as %#x hp %s' % (a['rid'], a['name'], m.get('source'), m.get('ability'), b['id'] if b else 0, m.get('hp')))

    COMBAT_END_GRACE_S = float(os.environ.get('OF_COMBAT_END_GRACE_S', '1.5'))

    def r_combat(self, m):
        """E24 (owner, e24-dsas6 MEASURED): the rules' combat end and the next pull's start came within ~30 ms when the party chains
        pulls, so the client's InCombat (792 byte 0 0x02), battle BGM and hate list flapped every few seconds. A combat end is now held
        for COMBAT_END_GRACE_S (implementation_choice 1.5 s, OF_COMBAT_END_GRACE_S; 0 = at once); a start inside the grace cancels
        it and the client simply stays in combat."""
        on = bool(m.get('on'))
        grace = self.COMBAT_END_GRACE_S
        with self.lock:
            if self.__dict__.get('combat_closed') or ('stop_ev' in self.__dict__ and self.stop_ev.is_set()):
                return
            gen = self.__dict__['combat_gen'] = self.__dict__.get('combat_gen', 0) + 1
            if on and self.__dict__.get('combat_end_pending'):
                self.combat_end_pending = False
                self.L('COMBAT start inside the end grace: stays in combat (no 792 flap)')
                self._send_hate(True)
                return
            if not on and grace > 0 and not self.zoning:
                self.combat_end_pending = True
                def later():
                    with self.lock:
                        if self.__dict__.get('combat_gen') != gen or not self.__dict__.get('combat_end_pending'):
                            return
                        self.combat_end_pending = False
                        self._combat_apply(False)
                tm = threading.Timer(grace, later); tm.daemon = True; tm.start()
                return
            self.combat_end_pending = False
            self._combat_apply(on)

    def _send_hate(self, on):
        ents = [(h, 100) for h in sorted(self.hate)] if on else []
        self.send('UpdateHater', e3.p_hate_list(ents, 264, 32))
        self.send('UpdateHate', e3.p_hate_list(ents, 72, 8))

    def _change_hate(self, actor, present):
        # The first effect often arrives after combat start. Publish a change
        # once per membership change, without toggling combat or its grace timer.
        aid = actor['id']
        if (aid in self.hate) == present:
            return
        if present:
            self.hate.add(aid)
        else:
            self.hate.discard(aid)
        if (self.__dict__.get('duty_director') is not None and self.__dict__.get('duty_in_combat')
                and not self.__dict__.get('combat_closed') and self.in_world and not self.zoning):
            self._send_hate(True)
            self.L('DUTY enemy list %s %#x count=%d' % ('add' if present else 'remove', aid, len(self.hate)))

    def _combat_apply(self, on):
        self.duty_in_combat = bool(on)
        self.send('ActorControl', e3.p_actor_control(4, 1 if on else 0), src=self.player)
        self._send_hate(on)
        if not on:
            self.hate.clear()
        # E20 owner item 7: the server-held InCombat condition (792 byte 0 bit 1, mirrored from the hate list) follows the rules' combat
        # state on both edges, so leaving combat clears the client's InCombat (battle BGM, sprint/mount refusals) without waiting for
        # the next EventFinish. OF_COMBAT_COND=0 restores the E19 behaviour.
        if os.environ.get('OF_COMBAT_COND', '1') != '0' and not self.zoning:
            cast = 0x04 if time.time() < getattr(self, 'client_cast_end', 0.0) else 0
            self._conditions_release('combat %s' % ('start' if on else 'end'), byte0=(0x02 if on else 0) | cast, hold_update=True)
        self.L('COMBAT %s' % on)

    def r_party(self, m):
        # Party rows may follow an existing spawn with the same rules id. Local
        # respawn refreshes send only ids, so keep every omitted field unchanged.
        ids = []
        rows = m.get('members')
        if not isinstance(rows, list):
            return
        for member in rows:
            rid = member.get('id') if isinstance(member, dict) else None
            if not isinstance(rid, str) or rid in ids:
                continue
            ally = self.actors.get(rid)
            if not ally or ally.get('kind') != 'ally' or ally.get('rid') != rid:
                continue
            name, job, level = member.get('name'), member.get('jobId'), member.get('level')
            if isinstance(name, str) and name.strip() and '\x00' not in name:
                ally['name'] = name
            if isinstance(job, str) and job in CLASSJOB:
                ally['job'] = job
            if type(level) is int and 1 <= level <= 100:
                ally['level'] = level
            ids.append(rid)
        if rows and not ids:
            return  # Only a deliberate empty list should clear a valid roster.
        old = self.party_ids
        if self.a.e3_party in ('helpers', 'both'):
            # slot 0 = the player (HUD index 0 is the player's own row), allies in slots 1..n.
            # E5 (MEASURED 0xa239f5): every 276 rewrites the global HasHelpers byte with (p2 == 1), so stale slots are cleared
            # FIRST and the live slots are written last.
            for k in range(len(ids) + 1 if ids else 0, len(old) + 1):
                self.c.ipc('ActorControlSelf', e3.p_acs(276, k, 0, 0))
                self.c.ipc('ActorControlSelf', e3.p_acs(257, self.player, k, INVALID, 1, 2))
            if ids:
                self.c.ipc('ActorControlSelf', e3.p_acs(276, 0, 1, self.dataid(self.a.char_class)))
                self.c.ipc('ActorControlSelf', e3.p_acs(257, self.player, 0, self.player, 1, 2))
            for k, rid in enumerate(ids, start=1):
                a = self.actors.get(rid)
                if a:
                    self.c.ipc('ActorControlSelf', e3.p_acs(276, k, 1, self.dataid(CLASSJOB.get(a.get('job') or '', 0))))
                    self.c.ipc('ActorControlSelf', e3.p_acs(257, self.player, k, a['id'], 1, 2))
        if self.a.e3_party in ('helpers', 'both'):
            for rid in ids:
                if rid in self.actors:
                    self._ally_status(self.actors[rid])
        if self.a.e3_party in ('partylist', 'both'):
            # E6 (MEASURED 0xa83a80 -> PartyMember +0x40c HP, +0x414 MP; HUD 0xe3fc30 writes the row MP slots): the real-party
            # route, the only one whose rows show MP. Untested before E6; entries carry content id 0 and the NPC actor id.
            members = self._send_partylist(ids)
            for rid in ids:
                if rid in self.actors:
                    self._ally_status(self.actors[rid])
            self.L('PARTY PartyList count=%d' % len(members))
        self.party_ids = ids
        self.L('PARTY %d allies %s' % (len(ids), [self.actors.get(i, {}).get('name') for i in ids]))

    def _send_partylist(self, ids):
        """E6/E7 real-party rows (PartyList 136): own names (E7 InitZone login flag), level, class, HP, MP and the statuses of each
        member (entry @0x5c, 30 x 12 B, MEASURED 0xa83deb..0xa83f9d; same element layout as StatusEffectList, INFERRED)."""
        c = self.c.zs.chara
        members = []
        if ids:
            members = [dict(name=c['name'], content_id=c['content_id'], actor_id=self.player, hp=getattr(self, 'player_hp', c['hp']),
                            hp_max=self.player_hp_max or c['hp'], mp=self.player_mp, mp_max=self.player_mp_max, class_job=c['class_id'],
                            level=c['level'], world_id=c['world_id'], zone=self.a.territory,
                            statuses=self._status_entries(self.rules_player, self._required_extra()))]
            for rid in ids:
                a = self.actors.get(rid)
                if a:
                    # E6: a local nonzero content id per ally (implementation_choice, never a real account id). E7: the name mask
                    # was the blacklist-not-loaded override (InitZone flag), not the content id.
                    members.append(dict(name=a['name'], content_id=0x7E00000000000000 | (a['id'] & 0xFFFFFF), actor_id=a['id'], hp=a['hp'],
                                        hp_max=a['hp_max'], mp=a['mp'], mp_max=a['mp_max'], class_job=CLASSJOB.get(a.get('job') or '', 0),
                                        level=a.get('level', 1), world_id=c['world_id'], zone=self.a.territory, statuses=self._status_entries(rid)))
        self.send('PartyList', e3.p_party_list(members))
        if members and self.__dict__.get('in_duty_zone'):
            self._duty_party_owner = self.rules_player
        return members

    def _required_extra(self):
        return sorted({REQUIRED_STATUS[p['action']] for p in self.pending if p['action'] in REQUIRED_STATUS and not p.get('fallback')})

    def dataid(self, class_job):
        return DAWN_ROW_BY_CLASSJOB.get(BASE_CLASS.get(class_job, class_job), self.a.e3_helper_dataid)

    def _finish_party_return(self):
        with self.lock:
            if self.zoning or not self.in_world:
                return
            owner = self.__dict__.pop('_party_return_owner', None)
            if (owner is None or owner != self.rules_player or self.party_ids
                    or not self.link or self.link.conn is not self or self.__dict__.get('in_duty_zone')
                    or self.a.e3_party not in ('partylist', 'both')):
                return
            self.send('PartyList', e3.p_party_list([]))
            self.L('PARTY PartyList count=0 after duty return FinishZoning')

    def clear_party_rows(self):
        # A zone change clears the bridge cache before a late empty party update can arrive.
        if self.party_ids and self.a.e3_party in ('partylist', 'both'):
            self.send('PartyList', e3.p_party_list([]))
            self.L('PARTY PartyList count=0 before zone change')
        if self.party_ids and self.a.e3_party in ('helpers', 'both'):
            for k in range(len(self.party_ids), -1, -1):
                self.c.ipc('ActorControlSelf', e3.p_acs(276, k, 0, 0))
                self.c.ipc('ActorControlSelf', e3.p_acs(257, self.player, k, INVALID, 1, 2))
        self.party_ids = []

    # ---- E5: player warp (revive -> start point), career EXP / level for the client
    # ---- E10 native movement of the local player (launch_mem.py E10_AUTOMOVE, work/e10/automove/findings.txt): ACS 0x751 calls
    # the client's own Character::MoveTo 0x8c1ed0 -> MoveController.MoveTo 0x1717020 (MEASURED chain): the character runs to the
    # point with its run animation and camera, and reports its own UpdatePosition; ACS 0x752 calls the native stop 0x1704b00.
    # Replaces the E10 roaming stream of ActorSetPos snaps (e10c: 853 snaps, every 0.104 s mean, 0.34 m each, no run animation).
    def r_moveto(self, m):
        f = lambda v: struct.unpack('<I', struct.pack('<f', float(v)))[0]
        self.c.ipc('ActorControlSelf', e3.p_acs(CAT_MOVE_TO, f(m['x']), f(m['y']), f(m['z']), f(m.get('rot', 0.0))))
        self.move_active = True; self.move_sent = getattr(self, 'move_sent', 0) + 1
        if getattr(self.a, 'bridge_shot_on', 'ally') in ('move', 'both') and str(m.get('reason') or '').endswith(' seg 1'):
            self._shot('player-moveto-%d' % self.move_sent, force=True)     # E11: continuity frames of the native run
        self.L('MOVETO player -> (%.2f, %.2f, %.2f) rot %.2f (%s; native MoveTo #%d)' % (m['x'], m['y'], m['z'], m.get('rot', 0.0), m.get('reason'), self.move_sent))

    def r_movestop(self, m):
        self._move_stop(m.get('reason') or 'rules')

    def _move_stop(self, why):
        self.c.ipc('ActorControlSelf', e3.p_acs(CAT_MOVE_STOP, 0, 0, 0, 0))
        self.move_active = False
        self.L('MOVESTOP player (%s)' % why)

    def r_warp(self, m):
        gate = m.get('waterMode') == 'gate'
        if gate:
            if (m.get('type') != 'warp' or m.get('territory') != 613 or not self._ruby_owner(m.get('characterId'))
                    or not self.in_world or self.zoning or not self._column_coordinates(m)
                    or m.get('waterState') not in ('foot', 'dive') or type(m.get('mounted')) is not int
                    or m['mounted'] not in (0, 118) or m['mounted'] != self.__dict__.get('ride_mount', 0)):
                return
            self.__dict__.pop('_ruby_loan', None)
            self.__dict__.pop('dive', None)
            self.c.zs.chara['rot'] = m['rot']
        self.pos = (m['x'], m['y'], m['z']); self.rot = m.get('rot', self.rot)
        self.c.zs.chara['pos'] = self.pos
        self.send('ActorSetPos', p_actor_set_pos(self.pos, self.rot), src=self.player)
        if gate:
            self._column_conditions(m['waterState'])
        self.L('WARP player -> %s (%s)' % (self.pos, m.get('reason')))

    def r_class_change(self, m):
        """E21 scope E: the rules switched the class (weapon of an unlocked class equipped). The front updates the class it reports
        (PlayerSetup +0x86, PlayerSpawn, gauge class) and sends UpdateClassInfo; the rules' following 'zone' message re-zones in place so
        the new PlayerSpawn carries the class (no in-session ClassJob write is known, work/lane-gauges gauge-wire.md 694)."""
        cls = CLASSJOB.get(str(m.get('jobId') or ''), 0)
        if not cls:
            self.L('CLASS change ignored: unknown job %r' % m.get('jobId')); return
        lvl = int(m.get('level') or 1)
        old = self.a.char_class
        self.a.char_class = cls; self.a.char_level = lvl
        z = self.c.zs.chara; z['class_id'] = cls; z['level'] = lvl
        try:
            import chara_lobby as _cl
            if _cl.EXP_INDEX.get(cls) is not None:
                z['exp_index'] = self.a.exp_index = _cl.EXP_INDEX[cls]
        except Exception:
            pass
        from zone_c import p_update_class_info
        self.c.ipc('UpdateClassInfo', p_update_class_info(cls, lvl))
        self.L('CLASS change %d -> %d (%s Lv%d): UpdateClassInfo, re-zone follows' % (old, cls, m.get('jobId'), lvl))

    def r_level(self, m):
        """Rules career EXP (project curve RunService.CareerExperienceToNext = 100*level) shown on the client's EXP bar scaled
        onto the TC ParamGrow ExpToNext of the same level (implementation_choice: the bar position matches the rules' progress;
        the client's EXP number is not the rules' number). Level up: level_packets.levelup_packets order (MEASURED handlers)."""
        cls = self.a.char_class; lvl = int(m['level']); old = int(m.get('oldLevel') or lvl)
        if lvl != old:
            self._refresh_content()
        to_next = max(1, int(m.get('expToNext') or 1))
        cexp = min(lp.exp_to_next(lvl) - 1, int(int(m.get('exp') or 0) * lp.exp_to_next(lvl) / to_next))
        if lvl != old:
            # E6: the level-up kill also prints its own EXP line first (ACS 7 before the level-up), like any other kill: the client
            # EXP left in the old level(s) plus the EXP into the new one (scaled values; the rules' per-kill EXP is the source)
            last = getattr(self, 'client_exp', None)
            gained = 0
            if last is not None and last[0] == old and lvl > old:
                gained = (lp.exp_to_next(old) - last[1]) + sum(lp.exp_to_next(l) for l in range(old + 1, lvl)) + cexp
            pk = lp.levelup_packets(cls, old, lvl, cexp, self.c.zs.chara['hp'], self.player_mp, gained_exp=max(0, gained))
            self.c.zs.chara['level'] = lvl
        else:
            gained = int(int(m.get('gained') or 0) * lp.exp_to_next(lvl) / to_next)
            pk = lp.exp_gain_packets(cls, lvl, cexp, gained) if gained > 0 else [(lp.PKT_UPDATE_CLASS_INFO, lp.update_class_info(cls, lvl, cexp))]
        self.client_exp = (lvl, cexp)
        sync = self.__dict__.get('level_synced')
        if sync and lvl > sync:
            # E24 (e24-dsas6 batch 7, MEASURED frame: 18級 -> 44級 after a kill): keep the duty sync in the EXP UpdateClassInfo
            pk = [(n, lp.update_class_info(cls, lvl, cexp, synced=sync) if n == lp.PKT_UPDATE_CLASS_INFO else p) for n, p in pk]
        for name, payload in pk:
            self.c.ipc(name, payload)
        if lvl != old and os.environ.get('OF_TRAIT_QUESTS', '1') != '0' and self._events_on():
            # E19 world task 4: a level that crosses a Trait.Level with a Trait.Quest: refresh the quest log (the answer resends 503 with the trait
            # quests via _patch_503, then UpdateClassInfo via _refresh_class_info)
            try:
                newq = lp.trait_quests(self.__dict__.get('trait_classes') or [int(cls), BASE_CLASS.get(int(cls), 0)], lvl)
            except (OSError, ValueError):
                newq = []
            if newq != (self.__dict__.get('trait_quests') or []):
                self.L('TRAITS level %d -> %d crosses trait quests %s: quest-sync' % (old, lvl, sorted(set(newq) - set(self.__dict__.get('trait_quests') or []))))
                self.link.send(type='quest-sync')
        self.L('LEVEL %s Lv%d (was %d) rules exp %s/%s -> client exp %d/%d; packets %s' % (m.get('jobId'), lvl, old, m.get('exp'), to_next, cexp,
                                                                                      lp.exp_to_next(lvl), [n for n, _ in pk]))

    def r_gauge(self, m):
        """E6/E19: ActorGauge 987 for any gauge ClassJob from the rules 'gauge' message (gauge_wire.encode, table-driven;
        byte0 = the character's ClassJob, compared exactly by the HUD). Timer-only changes are not resent (the client ticks)."""
        if not getattr(self.a, 'bridge_gauge', 1) or not gw.has_gauge(self.a.char_class) or self.__dict__.get('gauge_raw_mute'):
            return
        payload = gw.encode(self.a.char_class, m)
        key = gw.dedupe_key(self.a.char_class, payload)
        if key == getattr(self, 'gauge_key', None):
            return
        self.gauge_key = key
        self.c.ipc(gp.PKT_ACTOR_GAUGE, payload)
        self.L('GAUGE class %d job %s payload %s' % (self.a.char_class, m.get('jobId'), payload.hex()))

    def r_result(self, m):
        seq = m['seq']; info = self.manual.pop(seq, None)
        if m.get('accepted'):
            self.L('ACTIONREQ seq=%d accepted by the rules (%s)' % (seq, m.get('ability')))
            # the rules' cast-started for this ability follows; map it to this seq
            self.pending.append(dict(action=m['actionId'], instance=None, t=time.time(), target=INVALID, manual_seq=seq))
            return
        self.c.ipc('ActorControlSelf', e3.p_acs(700, 0, 1, m['actionId'], 0, 0, seq))
        self.L('ACTIONREQ seq=%d rejected by the rules: %s' % (seq, m.get('reason')))

    # ---- zone change (rules moved the character to another territory)
    # ---- E26-enter F3: zone-line rescue (OF_ZONELINE_RESCUE=1 only; unset = nothing armed, nothing recorded, nothing sent)
    ZONELINE_PULLBACK_Y = 12.0     # implementation_choice: the pull-back point is the last ring sample at least this far from the 527 point
    ZONELINE_RING_STEP_Y = 1.0     # a sample is kept only when it is this far from the last kept one (a standing player adds nothing)
    ZONELINE_RESCUE_LIMIT = 3      # consecutive rescues for the same exit before the front stops (loop guard)

    def _zoneline_pos(self, pos):
        """UpdatePosition samples only: a client stuck in BetweenAreas still sends pings (316), which must not count as 'moving again'."""
        if pos.get('src') == 'ping':
            return
        p = tuple(pos['pos'])
        ring = self.__dict__.get('zj_ring')
        if ring is None:
            import collections
            ring = self.zj_ring = collections.deque(maxlen=48)
        self.zj_last_pos_t = time.time()
        if not ring or math.dist(ring[-1], p) >= self.ZONELINE_RING_STEP_Y:
            ring.append(tuple(p))

    def _zoneline_arm(self, zj):
        with self.lock:
            if os.environ.get('OF_ZONE_RESCUE_GUARD') == '1' and (self.zoning or not self.in_world):
                self.L('ZONELINE late exit %d during transition: no rescue timer' % zj[0])
                return
            self._zoneline_cancel(None)
            try:
                secs = max(0.0, float(os.environ.get('OF_ZONELINE_RESCUE_S', '3')))
            except ValueError:
                self.L('ZONELINE OF_ZONELINE_RESCUE_S=%r is not a number: 3 s used' % os.environ.get('OF_ZONELINE_RESCUE_S'))
                secs = 3.0
            gen = self.__dict__['zj_gen'] = self.__dict__.get('zj_gen', 0) + 1
            self.zj_pending = (time.time(), int(zj[0]), tuple(zj[1]), gen)
            tm = self.zj_timer = threading.Timer(secs, self._zoneline_rescue, args=('no answer after %.1f s' % secs, gen))
            tm.daemon = True; tm.start()
            self.L('ZONELINE armed exit %d at %s: rescue after %.1f s without a zone change (OF_ZONELINE_RESCUE)' % (zj[0], zj[1], secs))

    def _zoneline_cancel(self, why):
        """Called first in zone_change (and before re-arming). No-op (no log line) when nothing is armed: zero change with the switch off."""
        tm = self.__dict__.pop('zj_timer', None)
        pend = self.__dict__.pop('zj_pending', None)
        for t in (tm, self.__dict__.pop('zj_escalate', None)):
            if t is not None:
                t.cancel()
        if why == 'zone change' and self.__dict__.get('zj_ring'):
            self.zj_ring.clear()           # samples of the map being left must never become a pull-back point in the next one
        if pend is not None and why:
            self.L('ZONELINE exit %d: rescue cancelled (%s)' % (pend[1], why))
            if why == 'zone change':
                self.zj_streak = None      # the 527 was answered by a real zone change: the run of rescues for that exit ends

    def _zoneline_pullback(self, origin):
        ring = list(self.__dict__.get('zj_ring') or [])
        for p in reversed(ring):
            if math.dist(p, origin) >= self.ZONELINE_PULLBACK_Y:
                return p, 'last sample >= %.0f y from the 527 point' % self.ZONELINE_PULLBACK_Y
        if ring:
            return ring[0], 'oldest sample (none >= %.0f y away)' % self.ZONELINE_PULLBACK_Y
        return tuple(self.pos), 'no sample: current position'

    def _zoneline_rescue(self, why, gen=None):
        with self.lock:
            pend = self.__dict__.get('zj_pending')
            if pend is None or (gen is not None and pend[3] != gen) or not self.in_world or self.zoning:
                return
            tm = self.__dict__.pop('zj_timer', None)
            if tm is not None:
                tm.cancel()
            self.zj_pending = None
            _, exit_id, origin, _ = pend
            streak = self.__dict__.get('zj_streak') or (exit_id, 0)
            streak = (exit_id, streak[1] + 1 if streak[0] == exit_id else 1)
            self.zj_streak = streak
            if streak[1] > self.ZONELINE_RESCUE_LIMIT:
                self.L('ZONELINE rescue stopped exit %d: %s (%d rescues in a row for this exit, limit %d; use travel rezone / setpos by hand)' % (
                    exit_id, why, streak[1] - 1, self.ZONELINE_RESCUE_LIMIT))
                return
            mode = os.environ.get('OF_ZONELINE_RESCUE_MODE', 'rezone').strip().lower()
            if mode not in ('release', 'rezone'):
                mode = 'rezone'
            p, src = self._zoneline_pullback(origin)
            self.L('ZONELINE rescue %s exit %d: %s (pull-back %s, %s)' % (mode, exit_id, why, tuple(round(v, 3) for v in p), src))
            if mode == 'release':
                # R1: 792 release + ActorSetPos to the pull-back point + the client refusal line (ACS 203 code 4); what clears BetweenAreas is OPEN
                self._conditions_release('zone line refused')
                self.r_warp(dict(x=p[0], y=p[1], z=p[2], rot=self.rot, reason='zone-line rescue release'))
                if tfl is not None:
                    self._tsteps(tfl.teleport_reply_steps(dict(accepted=False, code=4), 0), 'zone-line rescue: client refusal line')
                t0 = time.time()
                tm = self.zj_escalate = threading.Timer(3.0, self._zoneline_escalate, args=(exit_id, t0, p))
                tm.daemon = True; tm.start()
                return
            self._zoneline_rezone(exit_id, p, why)

    def _zoneline_escalate(self, exit_id, t0, p):
        with self.lock:
            if self.__dict__.get('zj_escalate') is None or not self.in_world or self.zoning:
                return
            self.zj_escalate = None
            if (self.__dict__.get('zj_last_pos_t') or 0.0) > t0:
                self.L('ZONELINE rescue release exit %d: UpdatePosition resumed, no escalation' % exit_id)
                return
            self.L('ZONELINE rescue rezone exit %d: no UpdatePosition within 3 s after the release (escalated)' % exit_id)
            self._zoneline_rezone(exit_id, p, 'escalated from release')

    def _zoneline_rezone(self, exit_id, p, why):
        self._rezone_here('zone-line rescue exit %d: %s' % (exit_id, why), pos=p, turn=True)

    ZONELINE_REFUSE_MODES = ('silent', 'refuse', 'off')

    def _zoneline_refuse_set(self, w, cmd):
        """TEST AID `travel refusezone <silent|refuse|off> [count]` (control file only, never acceptance play)."""
        if len(w) not in (3, 4) or w[2] not in self.ZONELINE_REFUSE_MODES:
            self.L('TRAVEL TESTAID refusezone usage: travel refusezone <%s> [count] (got %r); unchanged %s' % (
                '|'.join(self.ZONELINE_REFUSE_MODES), cmd, self.__dict__.get('zj_refuse')))
            return
        try:
            left = int(w[3]) if len(w) == 4 else 1
        except ValueError:
            left = 0
        if w[2] != 'off' and left < 1:
            self.L('TRAVEL TESTAID refusezone usage: count must be an integer >= 1 (got %r); unchanged %s' % (cmd, self.__dict__.get('zj_refuse')))
            return
        with self.lock:
            if w[2] == 'off':
                self.__dict__.pop('zj_refuse', None)
            else:
                self.zj_refuse = (w[2], left)
        if w[2] == 'off':
            self.L('TRAVEL TESTAID refusezone off')
            return
        self.L('TRAVEL TESTAID refusezone %s x%d armed (OF_ZONELINE_RESCUE=%s, S=%s)%s' % (
            w[2], left, '1' if zoneline_rescue_on() else 'off', os.environ.get('OF_ZONELINE_RESCUE_S', '3'),
            '' if zoneline_rescue_on() else ' WARNING rescue switch off: nothing will rescue the client (baseline stuck-client check)'))

    def _zoneline_refuse_take(self, zj):
        """True = this 527 is swallowed (not forwarded to the rules). Runs after _zoneline_arm, so zj_pending/timer already exist when
        the rescue switch is on. Creates no state, logs nothing and takes no lock unless `travel refusezone` was used."""
        if not self.__dict__.get('zj_refuse'):
            return False
        with self.lock:
            st = self.__dict__.get('zj_refuse')
            if not st:
                return False
            mode, left = st
            left -= 1
            if left <= 0:
                self.__dict__.pop('zj_refuse', None)
            else:
                self.zj_refuse = (mode, left)
        if mode == 'refuse':
            self.L('ZONELINE TESTAID refusezone refuse: 527 exit %d not forwarded; refusal in 0.1 s (%d left)' % (zj[0], left))
            tm = threading.Timer(0.1, self.r_travel_result, args=(dict(type='travel-result', op='zone-line', accepted=False,
                                                                        reason='TESTAID refusezone', ctx=None),))
            tm.daemon = True; tm.start()
        else:
            self.L('ZONELINE TESTAID refusezone silent: 527 exit %d not forwarded to the rules (%d left)' % (zj[0], left))
        return True

    def _rezone_here(self, reason, pos=None, turn=False):
        """Same-territory reload through the known-good zone_change path (PrepareZoning + InitZone; PlayerSpawn after the client's
        FinishLoading). The rules host is not told (its territory does not change; it learns the position from the next move).
        pos = None: the current point; turn = True: facing reversed (away from the zone line)."""
        p = tuple(self.pos) if pos is None else tuple(pos)
        rot = float(self.rot or 0.0)
        if turn:
            rot = math.atan2(math.sin(rot + math.pi), math.cos(rot + math.pi))
        terr = int(self.a.territory)
        self.L('REZONE same territory %d at %s rot %.3f (%s)' % (terr, p, rot, reason))
        self.zone_change(dict(territory=terr, x=p[0], y=p[1], z=p[2], rot=rot))

    def zone_change(self, m):
        with self.lock:
            self._cancel_ready_locked()
            if qbp is not None: qbp.before_zone(self, 'zone change -> %s' % m.get('territory'))   # E28 (OF_QB_PROMPT=1 only): unlock an open prompt first
            self._zoneline_cancel('zone change')    # E26-enter F3: no-op unless OF_ZONELINE_RESCUE armed a rescue
            # E14 (e14-z2, MEASURED): the zone change to 130 came 1.3 s into the client's own 2.5 s Fire (473 seq 16); back in 140 every
            # queued request got 579 「目前狀態無法使用。」 (12 no-request refusals), the E6 symptom of a cast condition that was never
            # cleared. End a running client cast first with the same ACS 700 the rules cancel uses (MEASURED 0xa7b8f3).
            if time.time() < getattr(self, 'client_cast_end', 0.0) and getattr(self, 'last_client_seq', None):
                seq, act = self.last_client_seq
                self.c.ipc('ActorControlSelf', e3.p_acs(700, 0, 1, act, 0, 0, seq))
                self.L('ZONE change during the client cast of %d (seq %d): ACS 700 sent first' % (act, seq))
            self.client_cast_end = 0.0
            self.travel_cast_cancel('zone change', tell_rules=False)    # E16: a pending teleport/return commit never fires into the new zone
            if eab is not None: eab.zone_out(self, m)    # E28 event-abort-cleanup (OF_EVENT_ABORT only): pre = EventFinish + 792 before PrepareZoning
            self.zoning = True; self.in_world = False
            for rid, a in list(self.actors.items()):
                self.send('DeleteActor', e3.p_delete_actor(a['index'], a['id']), src=a['id'])
            # The host resets its roster cache on sync, so a solo destination need not
            # receive an empty roster. Preserve the old owner even if leave cleared IDs first.
            owner = self.__dict__.pop('_duty_party_owner', None)
            self._selected_gimmick = self._gimmick_cast = None
            self.duty_in_combat = False
            if 'hate' in self.__dict__:
                self.hate.clear()
            self._party_return_owner = owner if self.__dict__.get('in_duty_zone') and not m.get('_initZone') else None
            self.clear_party_rows()
            self.actors.clear(); self.free = list(range(1, 200)); self.pending.clear(); self.party_ids = []; self.duty_eobjs = {}; self.duty_gimmick_talk = None; self.duty_intro = False; self.duty_sas = None
            if self.__dict__.get('scene_hold'):
                self._scene_hold(False, 'zone change')
            if self.__dict__.pop('level_synced', None):
                self.lift_sync_pending = True        # the sync is lifted after the next zone-in (UpdateClassInfo synced = level)
            self.qslot = None; self.qwait = []; self.held = []; self.status_lists.clear(); self.status_sent.clear()
            for k in ("hp_q", "death_q", "hit_at", "ht"): self.__dict__.get(k, {}).clear()   # E24 timing: zone reset drops held HP/falls
            self._events_reset()
            z = self.c.zs.chara
            z['pos'] = (m['x'], m['y'], m['z']); z['rot'] = m['rot']; self.pos = z['pos']; self.rot = m['rot']
            if os.environ.get('OF_ZONE_LEVEL') == '1' and m.get('level'):
                z['level'] = int(m['level'])
                if self.__dict__.get('client_exp') and self.client_exp[0] != z['level']:
                    self.client_exp = None
            if dwr is not None: dwr.zone_chara(self, m)   # E26-duty: director handler in the spawn data for this zone only; finder cleanup
            if m.get('hpMax'):       # E21: the spawn shows the rules' level max HP in towns too (was the 100 placeholder)
                z['hp'] = int(m['hpMax']); self.player_hp = int(m.get('hp') or m['hpMax'])
            self.a.territory = m['territory']
            self.L('ZONE change -> %d at %s' % (m['territory'], z['pos']))
            from zone_c import p_prepare_zoning, p_init_zone
            self._weather_cancel('zone change')          # E19: after_spawn re-arms it for the new territory
            if m.get('_initZone') is None:               # E19 world task 1: the destination's weather now (OF_WEATHER=0 = --weather); duties keep theirs
                wz, wsrc = wf.zone_weather(m['territory'], self.a.weather)
                self.weather_sent = (int(m['territory']), wz)
                self.L('WEATHER zone change InitZone territory %s weather %s (%s)' % (m['territory'], wz, wsrc))
            else:
                wz = self.a.weather; self.weather_sent = None
            pz = p_prepare_zoning(m['territory']); iz = m.get('_initZone') or p_init_zone(m['territory'], wz, z['pos'], 0)   # E16: duty instance InitZone
            aeth_fx = self.__dict__.get('travel_kind') == 'aethernet' and os.environ.get('OF_AETHERNET_FX', '0') == '1'
            if aeth_fx:
                # E21 B1 (lane-attune findings 2, opt-in probe): city aethernet out VFX 112 pop_tlep1t0h on PrepareZoning (u16 @6), hide byte
                # OF_AETHERNET_FX_HIDE (default 0); arrival then uses the teleport ACS 200 {1, 0, 0, 110}. Warp type stays the login value.
                b = bytearray(pz); struct.pack_into('<H', b, 6, 112); b[0xb] = int(os.environ.get('OF_AETHERNET_FX_HIDE', '0'), 0); pz = bytes(b)
                self.L('ZONE aethernet FX probe: PrepareZoning vfx 112 hide %d' % b[0xb])
            # Duty membership and held conditions must reset even without the flight module.
            iz = self._e17_zone_change(m, iz)
            # E14 U-Z1: the exact bytes of a zone change after login (PrepareZoning 16 B, InitZone 112 B, flags 0 = no login bit)
            self.L('ZONE U-Z1 PrepareZoning %s InitZone %s' % (pz.hex(), iz.hex()))
            self.c.ipc('PrepareZoning', pz)
            self.c.ipc('InitZone', iz)
            kind = self.__dict__.pop('travel_kind', None)
            self.travel_arrival = 'teleport' if kind in ('teleport-commit', 'return') or aeth_fx else 'zone'
            self.c.stage = 'zone_sent'        # the client's 866 (FinishLoading) triggers PlayerSpawn again (zone_c burst_b)
