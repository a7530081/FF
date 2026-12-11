"""Instanced duty flow for the TC 7.3 client: the client-visible sequence from unlock to the reward after return.

Pure functions only (no sockets, no files except the optional data loader). ENGINEERING CHECK ONLY: nothing here was accepted by a running client.
Builds on travel_flow (zone change) and travel_packets / event_packets / e3_exp (packet builders already in the repo); it does not duplicate them.

Every FlowStep carries a status:
  documented  = the opcode AND the layout needed here are documented in the repo docs (MEASURED from the TC exe, or a repo builder exists)
  reference   = only a community name/number (Kawari / Sapphire / ClientStructs) is recorded in the repo docs; never trust without a live check
  rules       = not a packet: a decision of the rules host (implementation_choice / INFERRED sheet reading). Excluded from the packet tally.
  unknown     = nothing local backs the packet or its layout: `payload` is None and the step lists the fields it must carry
                (these go on MEASUREMENT_LIST; do not guess layouts)
and a tier label (MEASURED / REFERENCE / INFERRED / implementation_choice / UNKNOWN) so the evidence level is never lost.

Where the project differs from retail (AGENTS.md amendments): the queue pops immediately and the party is filled with recruited AI members;
no multi-human synchronisation. That is `implementation_choice`.
"""
from __future__ import annotations
import json
import os
import sys
from collections import namedtuple

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:  # E16 merge: the live tree is HERE (the lane copy pointed at an absolute path)
    sys.path.insert(0, HERE)
import travel_flow as tf  # noqa: E402
import travel_packets as tp  # noqa: E402
import event_packets as ep  # noqa: E402
import e3_exp as e3  # noqa: E402  (quant_rot: the rotation mapping event_flow._rot16 uses)

Step = tf.Step
FlowStep = namedtuple("FlowStep", "phase direction name opcode fields status tier note payload", defaults=(None,))

DOCUMENTED, REFERENCE, UNKNOWN, RULES = "documented", "reference", "unknown", "rules"
STATUSES = (DOCUMENTED, REFERENCE, UNKNOWN, RULES)
PHASES = ["unlock", "register", "commence", "recruit", "zone", "director", "room", "boss", "clear", "coffer", "leave", "return", "reward", "failure"]

# ---------------------------------------------------------------- constants (all from docs/original-client-travel-packets.md / event-packets.md / e3.md)
INIT_ZONE_INSTANCED = 0x0080       # MEASURED flag name from the InitZone doc row (u16 instance @4 only read when set)
CFC_NOTIFY_OPCODE = 388            # CFNotify, TW verified NAME (opcodes json label 'verified'); layout NOT documented
SYSTEM_LOG_MESSAGE = 488           # opcode verified; duty LogMessage ids are unknown
ACS_ZONE_IN = 200
ACS_HELPER_SLOT, ACS_BUDDY = 276, 257        # MEASURED handlers (e3 doc); p3 DataId row meaning unverified
OBJECT_KIND_TREASURE = 4           # REFERENCE only (ClientStructs enum recorded in event-packets.md)
OBJECT_KIND_AREA = 0xB             # MEASURED branch exists in the TC handler; name REFERENCE
EOBJ_EXIT = 2000139                # EObjName 2000139 = 退出點 (TC sheet, read)
SYSTEM_LEAVE_PROMPTS = {"confirm": 1, "alone": 2, "all": 3, "cancel": 4}   # InstanceContentTextData rows 1-4 (TC text read: 要離開〔…〕嗎？/單獨離開/全體離開/取消); how the client asks for them is unknown

# ContentMemberType by TOTAL players (sheet): per-party roles tank/healer/melee/ranged (order INFERRED)
SHEET_ROLES = {4: [(1, 1, 1, 1)], 8: [(2, 2, 2, 2)], 24: [(1, 2, 3, 2)] * 3}


def party_plan(total_players, leader_role="damage"):
    """Role slots of the recruited party for a duty. The player takes one slot of their own role (a role the sheet does not list is a damage slot).
    Sheet value per party; 24 = three parties of 8 (sheet T1/H2/M3/R2 per party, meaning INFERRED because it sums to 8).
    Returns a list of parties; each party is a list of slot dicts {party, slot, role, player}. The leader is party 0 slot 0 of its role."""
    if total_players not in SHEET_ROLES:
        raise ValueError("unsupported party size %r" % total_players)
    parties = []
    for pi, (t, h, m, r) in enumerate(SHEET_ROLES[total_players]):
        slots = [("tank", t), ("healer", h), ("melee", m), ("ranged", r)]
        row = []
        for role, n in slots:
            row += [{"party": pi, "role": role, "player": False} for _ in range(n)]
        parties.append(row)
    # the leader replaces one slot of the leader's own role in party 0 (4-man sheet roles are 1/1/1/1: damage = melee or ranged)
    want = {"tank": ("tank",), "healer": ("healer",), "damage": ("melee", "ranged"), "melee": ("melee",), "ranged": ("ranged",)}[leader_role]
    for s in parties[0]:
        if s["role"] in want and not s["player"]:
            s["player"] = True
            break
    for pi, row in enumerate(parties):
        for si, s in enumerate(row):
            s["slot"] = si
    return parties


def recruit_count(total_players):
    return total_players - 1


def alliance_party_list_blocks(total_players):
    """How many PartyList 136 payloads a member count needs. PartyList 136 holds 8 entries (documented). 24 players need 3 lists
    (alliance list packets are UNKNOWN: the client has separate alliance structures; no opcode recorded)."""
    return {"partyList136": 1 if total_players <= 8 else 1, "allianceListPackets": 0 if total_players <= 8 else 2,
            "status": DOCUMENTED if total_players <= 8 else UNKNOWN,
            "note": "<=8 members fit in one PartyList 136 (8 x 456 B, MEASURED). 24 players: parties 2 and 3 need an alliance list packet whose opcode/layout is not recorded (measure)."}


def helper_slots_needed(total_players):
    """ACS 276 duty-helper slots: 7 (MEASURED block 'DutyHelperInfo: 7 members'), enough for an 8-player party; 24 players exceed it."""
    return {"slots": 7, "needed": min(total_players - 1, 23), "fits": total_players - 1 <= 7}


# ---------------------------------------------------------------- packet-level steps (documented only)
def instance_init_zone(territory, cfc, instance_id, pos, weather=tf.DEFAULT_WEATHER, pop_range=0, extra_flags=0, init_base=None):
    """InitZone for an instanced duty: flags 0x80 (instanced) so the client reads instance @4 and CFC @6. Weather @0x10, PopRange @0xc.
    The time limit is NOT in InitZone as far as the doc records (no field): it is sent by the director (unknown)."""
    flags = INIT_ZONE_INSTANCED | extra_flags
    if init_base is not None:   # keep zone_c.p_init_zone proven bytes, then patch the instance fields (same offsets as the doc)
        b = bytearray(tf.patch_init_zone(init_base, pop_range, flags, weather))
        b[2:4] = territory.to_bytes(2, "little")
        b[4:6] = instance_id.to_bytes(2, "little")
        b[6:8] = cfc.to_bytes(2, "little")
        return bytes(b)
    return tp.p_init_zone(territory, weather, pos, pop_range, flags, instance_id, cfc)


def zone_into_duty_steps(territory, cfc, pos, instance_id=1, pop_range=0, weather=tf.DEFAULT_WEATHER, init_base=None):
    """PrepareZoning + InitZone(instanced). Same Step tuples as travel_flow.zone_change_steps; the client then sends 866 + 499 and CT 201 (documented)."""
    steps = tf.zone_change_steps(territory, pos, weather, pop_range, None, None)
    steps[1] = Step("InitZone", tp.S_INIT_ZONE, instance_init_zone(territory, cfc, instance_id, pos, weather, pop_range, 0, init_base))
    return steps


def party_helper_steps(player_actor, members, joined=True, helper_dataid=1):
    """Recruit / disband companions for the party list: ACS 276 (helper slot, DataId) + ACS 257 (buddy entity), as e3_exp.party_update sends.
    members: list of {slot, id}. At most 7 slots (documented). DataId row meaning is unverified (default 1)."""
    out = []
    for m in members[:7]:
        out.append(Step("ActorControlSelf", tp.S_ACTOR_CONTROL_SELF, tp.p_acs(ACS_HELPER_SLOT, m["slot"], 1 if joined else 0, helper_dataid if joined else 0)))
        out.append(Step("ActorControlSelf", tp.S_ACTOR_CONTROL_SELF, tp.p_acs(ACS_BUDDY, player_actor, m["slot"], m["id"] if joined else 0xE0000000, 1, 2)))
    return out


def door_object_spawn(index, eobj_base, entity_id, pos, yaw_rad=0.0, layout_id=0, event_state=0, hidden=0, kind="EventObj"):
    """ObjectSpawn 786 for a door / switch / coffer. Offsets MEASURED (ep.object_spawn). `kind` is a name of ep.OBJECT_KIND:
    EventObj (7) for doors/exit, Treasure (4) for coffers; the numbers are REFERENCE (ClientStructs, recorded in event-packets.md), not measured.
    Rotation uses e3.quant_rot, the same mapping event_flow uses for layout EObjs (yaw in -pi..pi). The event_state byte value meaning is UNKNOWN (M5)."""
    op, payload = ep.object_spawn(index, ep.OBJECT_KIND[kind], eobj_base, entity_id, pos, rotation=e3.quant_rot(yaw_rad), layout_id=layout_id, event_state=event_state, hidden=hidden)
    return Step("ObjectSpawn", op, payload)


# ---------------------------------------------------------------- data loader
DUTY_DATA = os.path.normpath(os.path.join(HERE, "..", "..", "data", "original-client", "duties"))


def load_duty(cfc, root=DUTY_DATA):
    with open(os.path.join(root, "cfc-%d.json" % cfc), encoding="utf8") as f:
        return json.load(f)


# ---------------------------------------------------------------- the flow
def _fs(phase, direction, name, status, tier, note, opcode=None, fields=None, payload=None):
    return FlowStep(phase, direction, name, opcode, fields or {}, status, tier, note, payload)


def build_flow(duty, leader_role="damage", leader_actor=0x10000001, start_pos=None, instance_id=1, first_clear=True, init_base=None):
    """The whole client-visible sequence of one duty as an ordered list of FlowStep. `duty` is a data/original-client/duties/cfc-N.json document.
    The list is a SPECIFICATION of what must reach the client and what the rules host decides; it does not send anything."""
    d = duty["duty"]
    cfc, terr, total = d["cfc"], d["territoryType"], d["totalPlayers"]
    plan = party_plan(total, leader_role)
    pos = tuple(start_pos) if start_pos else _arrival_candidate(duty)
    texts = {t["id"]: t["text"] for t in duty["text"]["instanceContentTextData"]}
    boss_names = [b.get("tcName") for b in duty["bosses"] if b.get("tcName")]
    steps = []
    # 1 unlock ------------------------------------------------------------------------------
    mq = d["unlock"]["msqQuest"]
    steps.append(_fs("unlock", "rules", "duty-unlock", RULES, "INFERRED",
                     "MSQ quest %s (%s) has an INSTANCEDUNGEON# parameter naming this duty (catalogue); accepting it makes the duty selectable. CFC.UnlockQuest is empty." % (mq and mq["id"], mq and mq["tcName"]),
                     fields={"cfc": cfc, "quest": mq and mq["id"]}))
    steps.append(_fs("unlock", "S2C", "unlock-bit in PlayerSetup", UNKNOWN, "UNKNOWN",
                     "Where the client stores 'duty unlocked' (a bitmask in PlayerSetup 483 like mounts/aetherytes, or per-quest) is not recorded. Needed so the Duty Finder lists the duty.", opcode=tp.S_PLAYER_SETUP,
                     fields={"cfc": cfc}))
    # 2 register ----------------------------------------------------------------------------
    steps.append(_fs("register", "C2S", "open Duty Finder / select duty / register", UNKNOWN, "UNKNOWN",
                     "Client opcodes of the Duty Finder window and the register request are not recorded (features.md U12 asks for a scripted owner session). Duty Support register is ClientTrigger 2653/2654 (community name only).",
                     fields={"cfc": cfc, "mode": "duty-finder-or-duty-support"}))
    steps.append(_fs("register", "S2C", "Duty Support availability list (DawnContent)", UNKNOWN, "REFERENCE",
                     "Kawari duty_support_information (80 entries) is the recorded reference; TC opcode unknown. %s" % d["dawnNote"],
                     fields={"dawnContentRow": d["dawnContentRow"]}))
    steps.append(_fs("register", "rules", "queue pops immediately", RULES, "implementation_choice",
                     "no matching wait: the rules host answers the register request at once and forms the party from recruited AI members (AGENTS.md amendment).", fields={"cfc": cfc, "players": total}))
    # 3 commence ----------------------------------------------------------------------------
    steps.append(_fs("commence", "S2C", "CFNotify (duty ready / commence prompt)", REFERENCE, "UNKNOWN",
                     "opcode 388 is the TW-verified name; the payload layout is not documented. Fallback if the client shows nothing: skip the prompt and zone directly (implementation_choice).",
                     opcode=CFC_NOTIFY_OPCODE, fields={"cfc": cfc, "state": "ready"}))
    steps.append(_fs("commence", "C2S", "commence / withdraw answer", UNKNOWN, "UNKNOWN", "client reply opcode unknown (measure with the owner session)", fields={"answer": "commence"}))
    # 4 recruit -----------------------------------------------------------------------------
    steps.append(_fs("recruit", "rules", "recruit AI members", RULES, "implementation_choice",
                     "members = %d, plan by sheet roles %s; AI uses the same legal skill pools (AGENTS.md). Companions are present only while the duty needs a party." % (recruit_count(total), SHEET_ROLES[total]),
                     fields={"slots": [[s["role"] for s in row] for row in plan]}))
    blocks = alliance_party_list_blocks(total)
    steps.append(_fs("recruit", "S2C", "ACS 276/257 helper slots + PartyList 136", blocks["status"], "MEASURED handlers; row display UNPROVEN",
                     "helper slots hold 7 members (%s); PartyList holds 8. %s" % (helper_slots_needed(total), blocks["note"]), opcode=tp.S_ACTOR_CONTROL_SELF, fields=blocks))
    # 5 zone --------------------------------------------------------------------------------
    zs = zone_into_duty_steps(terr, cfc, pos, instance_id, 0, tf.DEFAULT_WEATHER, init_base)
    steps.append(_fs("zone", "S2C", "PrepareZoning", DOCUMENTED, "MEASURED", "warp type 1 fade 1 (login values; zone-change values unmeasured U-Z1)", opcode=zs[0].opcode, payload=zs[0].payload))
    steps.append(_fs("zone", "S2C", "InitZone (instanced)", DOCUMENTED, "MEASURED",
                     "flags 0x80: u16 instance @4, u16 CFC @6 (documented offsets). PopRange @0xc = arrival range: WHICH PopRange is the arrival is unknown; the position used here is the INFERRED entrance marker (data `entrance`). Time limit has no InitZone field in the doc.",
                     opcode=zs[1].opcode, fields={"territory": terr, "cfc": cfc, "instance": instance_id, "flags": INIT_ZONE_INSTANCED, "pos": pos}, payload=zs[1].payload))
    steps.append(_fs("zone", "C2S", "866 + 499 acks, CT 201 (zone loaded)", DOCUMENTED, "MEASURED", "client answers; then PlayerSpawn + actor spawns as in a normal zone change; ACS 200 ZoneIn after CT 201", fields={"acs": ACS_ZONE_IN}))
    steps.append(_fs("zone", "S2C", "ACS 200 ZoneIn (fade in)", DOCUMENTED, "REFERENCE values", "handler MEASURED, argument values REFERENCE", opcode=tp.S_ACTOR_CONTROL_SELF,
                     payload=tp.acs_zone_in(1, 0, 0, 0)))
    steps.append(_fs("zone", "S2C", "party members spawn (NpcSpawn 198, subkind 9) + party rows", DOCUMENTED, "MEASURED opcode; subkind-9 predicate needs a duty director (UNPROVEN)",
                     "e3.md: subkind 9 predicates 0x8533d0/0x8536d0 require an instanced-duty director (type 0x8003) - until the director packets exist, ally targeting/heals may be restricted", fields={"members": recruit_count(total)}))
    # 6 director ----------------------------------------------------------------------------
    steps.append(_fs("director", "S2C", "director init (ContentDirector 0x8003) + variables", UNKNOWN, "UNKNOWN",
                     "no director packet is recorded (protocol.md: 'Director vars' unnamed). Must carry: director id/type, duty start, time limit %d min, progress/objective ids." % d["timeLimitMin"],
                     fields={"timeLimitMin": d["timeLimitMin"], "objectiveTextIds": [t for t in texts]}))
    for tid in sorted(texts):
        linked = [x for t in duty["text"]["instanceContentTextData"] if t["id"] == tid for x in t["linkedAs"]]
        steps.append(_fs("director", "S2C", "objective/boss line %d" % tid, UNKNOWN, "UNKNOWN",
                         "text from TC InstanceContentTextData (verbatim): %r; linked as %s. Display packet unknown (log/banner/director)." % (texts[tid], linked or "range member"), fields={"textId": tid}))
    steps.append(_fs("director", "S2C", "duty timer start", UNKNOWN, "UNKNOWN", "countdown for %d min; wire form unknown" % d["timeLimitMin"], fields={"minutes": d["timeLimitMin"]}))
    # 7 rooms -------------------------------------------------------------------------------
    steps.append(_fs("room", "S2C", "monster groups: NpcSpawn 198 per BNpcName row", DOCUMENTED, "MEASURED opcode",
                     "placements from duty data monsterGroups (name verbatim from BNpcName); room entry/leave = server proximity rule (no client packet)", opcode=198,
                     fields={"rooms": [r["roomId"] for r in duty["rooms"]], "groups": len(duty["monsterGroups"])}))
    doors = [e for e in duty["eventObjects"] if e["tcName"]]
    steps.append(_fs("room", "S2C", "doors / switches / walls as EObj (ObjectSpawn 786)", DOCUMENTED, "MEASURED offsets",
                     "spawn is documented (offsets, kind byte, event_state @0x26). TC-named EObjs in this duty: %s. Whether layout EObjs are client-created (U1) is unmeasured." % sorted({e["tcName"] for e in doors}),
                     opcode=ep.OBJECT_SPAWN, fields={"named": len(doors), "all": len(duty["eventObjects"])}))
    steps.append(_fs("room", "S2C", "EObj state change (door opens, wall lowers, line-of-death on/off)", UNKNOWN, "UNKNOWN",
                     "state change packet (ActorControl category / director-managed SG ids) is not recorded; ContentDirectorManagedSG row %s exists in the sheet" % (duty["directorSheets"]["ContentDirectorManagedSG"] and "read"),
                     fields={"eobjBase": "from data", "state": "open|closed|on|off"}))
    steps.append(_fs("room", "S2C", "checkpoint / shortcut", UNKNOWN, "UNKNOWN",
                     "EObj 2000700/2011343 '捷徑' (shortcut) exist in the layouts; using one is an EObj interaction (EventStart on the EObj handler: documented generic event flow) with unknown director side effects", fields={"eobj": [2000700, 2011343]}))
    # 8 boss --------------------------------------------------------------------------------
    steps.append(_fs("boss", "S2C", "boss engage: combat packets", DOCUMENTED, "MEASURED opcodes", "ActorCast 166 / Effect 872 / AoE 175,335,619,186 / ActorControl; BGM change for boss cue unknown", fields={"bosses": boss_names}))
    steps.append(_fs("boss", "S2C", "arena lock / boss start line", UNKNOWN, "UNKNOWN",
                     "InstanceContentTextData BossStart line is known text; the packet that shows it and locks the arena (EObj wall) is unknown", fields={"bossStartTextId": next((t["id"] for t in duty["text"]["instanceContentTextData"] if "BossStart" in t["linkedAs"]), None)}))
    steps.append(_fs("boss", "S2C", "boss defeated: death + despawn", DOCUMENTED, "MEASURED opcodes", "ActorControl category 6 (death); boss end line text via director (unknown)", opcode=tp.S_ACTOR_CONTROL))
    # 9 clear -------------------------------------------------------------------------------
    steps.append(_fs("clear", "S2C", "duty complete banner + win BGM", UNKNOWN, "UNKNOWN",
                     "win BGM row %s (TC sheet, read); the packet for the 'Duty Complete' banner and for starting that BGM is unknown. BGM may be client-side from the director state." % duty["audio"]["winBgm"], fields={"winBgm": duty["audio"]["winBgm"]}))
    steps.append(_fs("clear", "S2C", "leave countdown / exit object appears", UNKNOWN, "UNKNOWN", "EObj %d (退出點) is in layouts; timer and activation unknown" % EOBJ_EXIT, fields={"eobj": EOBJ_EXIT}))
    # 10 coffers ----------------------------------------------------------------------------
    steps.append(_fs("coffer", "S2C", "treasure coffers spawn (ObjectSpawn kind 4)", REFERENCE, "REFERENCE kind number",
                     "kind 4 = Treasure is the ClientStructs enum (recorded in event-packets.md); layout markers: %d coffers (treasure row = NonpopInitZone INFERRED); open interaction and loot window packets unknown" % len(duty["coffers"]["markers"]),
                     opcode=ep.OBJECT_SPAWN, fields={"kind": OBJECT_KIND_TREASURE, "coffers": len(duty["coffers"]["markers"])}))
    steps.append(_fs("coffer", "rules", "open coffer -> direct award", RULES, "implementation_choice",
                     "single player: no roll window; the rules host awards the coffer pool items to the player (ItemInfo/UpdateInventorySlot/SystemLogMessage 488 as the items lane does). Pool = observed loot tables (community observation).",
                     fields={"tables": len(duty["coffers"]["observedLootTables"])}))
    # 11 leave ------------------------------------------------------------------------------
    steps.append(_fs("leave", "C2S", "use exit object / Leave Duty command", UNKNOWN, "UNKNOWN",
                     "exit EObj interaction = event on handler of EObj %d (generic event flow, documented); the confirm dialog rows are TC text 1-4 (%s); the answer opcode and the Leave Duty command are unknown" % (EOBJ_EXIT, SYSTEM_LEAVE_PROMPTS),
                     fields={"modes": ["alone", "all"]}))
    steps.append(_fs("leave", "rules", "dismiss recruited members", RULES, "implementation_choice", "companions leave with the zone change (existing LeaveParty rule)", fields={}))
    # 12 return -----------------------------------------------------------------------------
    steps.append(_fs("return", "S2C", "PrepareZoning + InitZone (previous territory, instance 0)", DOCUMENTED, "MEASURED",
                     "same zone-change steps as travel_flow; destination = the position saved at commence (FieldWorld.QuestBattle Launch model); flags without 0x80", opcode=tp.S_INIT_ZONE,
                     fields={"destination": "saved launch location"}))
    # 13 reward -----------------------------------------------------------------------------
    steps.append(_fs("reward", "rules", "first-clear flags and rewards", RULES, "INFERRED columns",
                     "sheet values (columns INFERRED): clear exp/gil %s; first clear: %s. Quest completion for the MSQ step is a rules event. The client-visible parts (exp bar, gil, items) use existing ACS 7/43, CurrencyCrystalInfo, ItemInfo." % (duty["rewards"]["exp_gil"], first_clear),
                     fields={"firstClear": first_clear, "msqQuest": mq and mq["id"]}))
    # 14 failure ----------------------------------------------------------------------------
    steps.append(_fs("failure", "rules", "wipe: restart from the room entrance or abandon", RULES, "implementation_choice",
                     "retail wipe handling (reset boss, revive at the last checkpoint / entrance, no time-limit reset) has no local source; the rules host resets the encounter and revives members (same raise path as the field).", fields={"policy": "reset-boss-revive-at-entrance"}))
    steps.append(_fs("failure", "S2C", "timeout: forced leave", UNKNOWN, "UNKNOWN", "time limit %d min; retail shows a countdown then ejects; packet unknown" % d["timeLimitMin"], fields={"minutes": d["timeLimitMin"]}))
    return steps


def _arrival_candidate(duty):
    """INFERRED arrival: the entrance marker (IC LGBEventRange EventRange, or EObj 2000182 for trials). Never the first PopRange of the list."""
    m = (duty.get("entrance") or {}).get("marker")
    if m and m.get("position"):
        return tuple(m["position"])
    ex = duty["exit"]["observedExitObjects"]
    return tuple(ex[0]["position"]) if ex else (0.0, 0.0, 0.0)


def summarize(steps):
    out = {}
    for s in steps:
        out.setdefault(s.phase, {k: 0 for k in STATUSES})
        out[s.phase][s.status] += 1
    return out


MEASUREMENT_LIST = [
    ("M1", "Duty Finder window client requests (open, select, register, withdraw, commence) and the server replies that make the window accept the duty", "owner session, 10 s per action (features.md U12)"),
    ("M2", "CFNotify 388 payload layout (state, CFC id, wait time, role counts)", "observe the packet when the real client is made to queue, or decode handler"),
    ("M3", "Director packets: init (type 0x8003), variable update, timer, objective/progress, boss start/end lines, clear banner, BGM start", "decode client handlers around the director object (0xb6db80 predicates) and capture"),
    ("M4", "Which PopRange is the arrival; instance id value; whether InitZone carries a time limit", "InitZone 0xc / 4 fields; owner run with the first duty"),
    ("M5", "EObj state change (door, wall, switch, line of death)", "ActorControl category for EObj animation / ContentDirectorManagedSG use"),
    ("M6", "Treasure coffer: spawn kind byte, open request opcode, loot window / direct-award packets", "ObjectSpawn kind 4 branch of handler 0xa84570"),
    ("M7", "Leave Duty command, exit object confirm answer opcodes, 'leave alone' vs 'leave all' semantics", "owner session"),
    ("M8", "Alliance list packets (parties 2 and 3) and Buddy/helper slot count above 7", "client structures; no opcode recorded"),
    ("M9", "Duty-complete state: unlock bit location in PlayerSetup and first-clear flags the client reads", "PlayerSetup diff before/after a clear"),
    ("M10", "Wipe: client-visible wipe state and revive/restart packets (no raise/wipe duty packet recorded)", "owner session"),
]
