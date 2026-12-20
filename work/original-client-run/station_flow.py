"""E26-stations: front side of the capabilities that block main-quest stations 5-16. Every part has its own default-off switch, read from
the environment on every call (never cached); with no switch set every function here returns before doing anything.

  OF_QUEST_EOBJ=1            click on a quest event object: Talk 766 whose target is a client-placed EObj (layout instance id) or an EObj
                             this front spawned -> the object's interaction is played through scene_flow.SceneRun and a completing one sends
                             quest-op `interact {questId, eobj, instance}` (the rules op exists since E24, QuestHost.cs).
  OF_QUEST_EOBJ_CAST=<s>[:<EventAction row>]   with OF_QUEST_EOBJ: an event-action cast bar before the object's scene (see cast_start).
  OF_QUEST_EOBJ_SPAWN=1      with OF_QUEST_EOBJ: ObjectSpawn 786 for the event objects of the CURRENT step of an active allow-listed quest,
                             in case the client does not draw them itself (byte 2 = 0; event id = quest id, or 0 with
                             OF_QUEST_EOBJ_SPAWN_HANDLER=0). Objects only, no NPC batch. They are not removed when the step ends (gap).
  OF_QUEST_BATTLE=prompt|aid-win   the quest-battle Yes/No prompt of an allow-listed quest is played; Yes sends quest-op `battle-enter`.
                             The rules host needs the same variable (StationTrial.cs): `prompt` = refused there (measurement of the window
                             only), `aid-win` = TEST AID, the battle is counted as won with NO fight. No quest battle is served.
  OF_QUEST_BATTLE=instance   (E27 quest-battle) Yes enters the solo instanced quest battle (qb_front.py; rules QuestBattleInstanceHost.cs). The
                             quests of data/original-client/quest-battles/instance-bindings.json count as allow-listed for the battle
                             capability only, and their prompt is also served when an NPC plays it (event_flow.scene_interaction hook).
  OF_QUEST_EVENT_ENEMIES=1   K1 event enemies. The spawn and the credit are the rules host's (same variable there); the front only waives the
                             capability for allow-listed quests. The monsters arrive on the ordinary enemy lane (`spawn` messages).
  OF_QUEST_EMOTE=1           ClientTrigger 500 (emote) at a client-placed NPC names the NPC by its ENpcBase id for the rules (QuestHost.OnEmote).
  OF_QUEST_EOBJ_CARRIER=<token>[,<token>...]   (E27-eobj, WP-B B-6) with OF_QUEST_EOBJ=1 only: other candidate click carriers on a quest
                             event object are routed to the SAME handler as a Talk 766 (route_quest_eobj). Tokens (`all` = 953, 994 and
                             handler-any; the TEST AID `select` is never part of `all` and must be named):
                               953          C3  ActionResult start (event type 18) whose target resolves to a quest EObj
                               994          C4  Emote start whose target resolves to a quest EObj (spec: only to rule it out)
                               handler-any  C2  Talk 766 on a quest EObj whose handler is NOT a quest id: the session is closed and the quest of
                                                the active step that has an interaction for the object is started by the server (EventStart)
                               select       C7  TEST AID: ClientTrigger 3 (target select) of a quest EObj starts that quest's event from the
                                                server (the `travel evtalk` precedent, MEASURED for NPCs in 182), so a select-only object can
                                                still be measured
                             C5 (EventItem), C6 (range) and C8 (nothing sent) have nothing to route. Logging of every candidate is
                             eobj_probe.py (OF_SCENE_PROBE=1).

A closed capability is waived only for the quests of data/original-client/quests/station-trial.json (generator
work/e26/tools/build_station_trials.py), only in memory, and only when the switch of EVERY closed capability of that quest is on. The two
capability lists (event_flow.SUPPORTED_CAPABILITIES, ClientQuests.FrontServedCapabilities) are not touched. Quests that are not in
playable.json are installed by the existing E26-testplay path (OF_QUEST_TRIAL=<ids>, quest_trial.py) from trial/<id>.json.

Labels. ENGINEERING CHECKS ONLY: nothing here was seen in the client (work/e26/live/stations.md has the owner steps).
  INFERRED  a click on a client-drawn quest EObj is Talk 766 with target (layout instance id, type 1) and handler = quest id (seen live only
            for NPCs and aetherytes; work/e26/ref/eobj-area.md 3c). EventStart type 1 / arg 0 for an object-started quest event.
  INFERRED  Yes of YesNoQuestBattle returns [1, ...] (scene_flow.SceneRun; the Lua returns the window result unchanged).
  INFERRED  the event-action cast bar: ActorControl category 3 {1, EventAction row, 0x4000004E} at start and {0, row} at the end
            (REFERENCE Sapphire master EventAction.cpp via docs/claude/research/05-eobj-range-enpc.md; category numbers are not measured on
            TC 7.3, and a server ActorCast was MEASURED to have no effect on the local player, docs/original-client-play.md E19 table row 4).
  OPEN      whether the client draws quest EObjs itself and when they are selectable; the interrupt of a cast; C2S 994.
"""
import copy
import json
import os
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
LIST_PATH = os.path.join(HERE, '..', '..', 'data', 'original-client', 'quests', 'station-trial.json')
QB_INSTANCE_PATH = os.path.join(HERE, '..', '..', 'data', 'original-client', 'quest-battles', 'instance-bindings.json')

SWITCH = {'eobj': 'OF_QUEST_EOBJ', 'battle': 'OF_QUEST_BATTLE', 'event-enemies': 'OF_QUEST_EVENT_ENEMIES', 'emote': 'OF_QUEST_EMOTE'}
CAST_SWITCH = 'OF_QUEST_EOBJ_CAST'
SPAWN_SWITCH, SPAWN_HANDLER = 'OF_QUEST_EOBJ_SPAWN', 'OF_QUEST_EOBJ_SPAWN_HANDLER'
CARRIER_SWITCH = 'OF_QUEST_EOBJ_CARRIER'
CARRIERS = ('953', '994', 'handler-any', 'select')
CARRIERS_ALL = ('953', '994', 'handler-any')      # `all`: the real carriers only; `select` (TEST AID) is named explicitly
ALL_SWITCHES = tuple(SWITCH.values()) + (CAST_SWITCH, SPAWN_SWITCH, SPAWN_HANDLER, CARRIER_SWITCH)
SELECT_REPEAT_S = 3.0      # a repeated select of the same object within this time is not a new start (the client re-sends CT 3)
BATTLE_MODES = ('prompt', 'aid-win', 'instance')
# closed capability string (quest data) -> token above
CAP_TOKEN = {'eobj-interact': 'eobj', 'quest-battle': 'battle', 'event-enemies': 'event-enemies', 'emote': 'emote'}
CAP_SWITCH = {c: SWITCH[t] for c, t in CAP_TOKEN.items()}

# INFERRED (REFERENCE Sapphire master EventAction.cpp; not measured on TC 7.3): ActorControl category and the third start parameter
CAST_CATEGORY = 3
CAST_START_PARAM = 0x4000004E
CAST_MAX_S = 30.0

_list_cache = {}
_qb_cache = {}


# ---------------------------------------------------------------- switches
def battle_mode():
    """'prompt' | 'aid-win' | None. Any other value (including 1) is off: the mode must be named."""
    v = (os.environ.get(SWITCH['battle']) or '').strip().lower()
    return v if v in BATTLE_MODES else None


def on(token):
    if token == 'battle':
        return battle_mode() is not None
    return os.environ.get(SWITCH[token]) == '1'


def any_on():
    return any(on(t) for t in SWITCH)


def cast_setting():
    """OF_QUEST_EOBJ_CAST=<seconds>[:<EventAction row>] -> (seconds, row or None), or None when unset / not a positive number."""
    v = (os.environ.get(CAST_SWITCH) or '').strip()
    if not v:
        return None
    a, _, b = v.partition(':')
    try:
        secs = float(a)
    except ValueError:
        return None
    if not (0 < secs <= CAST_MAX_S):
        return None
    return secs, (int(b) if b.strip().isdigit() and int(b) > 0 else None)


def eobj_spawn_on():
    return on('eobj') and os.environ.get(SPAWN_SWITCH) == '1'


def carriers():
    """E27-eobj: the carrier tokens of OF_QUEST_EOBJ_CARRIER (comma list; `all` = CARRIERS_ALL, `select` only when named), empty unless
    OF_QUEST_EOBJ=1 too."""
    if not on('eobj'):
        return frozenset()
    words = {w.strip().lower() for w in (os.environ.get(CARRIER_SWITCH) or '').split(',') if w.strip()}
    return frozenset(w for w in words if w in CARRIERS) | (frozenset(CARRIERS_ALL) if 'all' in words else frozenset())


def carrier_on(token):
    return token in carriers()


def describe():
    parts = ['%s=%s' % (SWITCH[t], os.environ.get(SWITCH[t])) for t in SWITCH if on(t)]
    if on('eobj') and cast_setting():
        parts.append('%s=%s' % (CAST_SWITCH, os.environ.get(CAST_SWITCH)))
    if eobj_spawn_on():
        parts.append('%s=1' % SPAWN_SWITCH + (' %s=0' % SPAWN_HANDLER if os.environ.get(SPAWN_HANDLER) == '0' else ''))
    if carriers():
        parts.append('%s=%s' % (CARRIER_SWITCH, ','.join(sorted(carriers()))))
    return 'stations trial switches on: %s; allow-list %s; code only, never run live' % (', '.join(parts), sorted(allow_list()))


# ---------------------------------------------------------------- allow-list
def allow_list(path=None):
    """{quest id: entry} of station-trial.json ({} when the file is missing or unreadable). Cached per path + mtime."""
    p = path or LIST_PATH
    try:
        key = (os.path.abspath(p), os.path.getmtime(p))
    except OSError:
        return {}
    if key not in _list_cache:
        try:
            with open(p, encoding='utf-8') as f:
                doc = json.load(f)
            _list_cache.clear()
            _list_cache[key] = {int(q['questId']): q for q in doc.get('quests', [])}
        except (OSError, ValueError, KeyError, TypeError):
            return {}
    return _list_cache[key]


def _cookie_enabled(b):
    import qb_prompt
    return qb_prompt.cookie_binding(b)


def instance_quests(path=None):
    """E27 quest-battle: {quest id: battle entry} of instance-bindings.json, only in OF_QUEST_BATTLE=instance ({} otherwise or when unreadable)."""
    if battle_mode() != 'instance':
        return {}
    p = path or QB_INSTANCE_PATH
    trials = []
    if os.path.basename(p) == 'instance-bindings.json':
        for qb, quest in ((11, 65981), (12, 65983), (13, 69398), (14, 65697), (24, 65950), (35, 66079), (36, 66080), (38, 66087), (39, 65872), (44, 66196), (45, 65879), (46, 66216), (47, 66218), (48, 66217), (57, 66260), (58, 66318), (60, 66448), (61, 66477), (62, 66519), (63, 66540), (64, 66541), (65, 66057), (86, 66503), (5060, 70057), (5061, 70058)):
            extra = os.path.join(os.path.dirname(p), 'instance-qb%d.json' % qb)
            if (os.environ.get('OF_QB%d' % qb) == '1' and os.path.isfile(extra)
                    and (qb not in (11,35,38,45,63,65,86,5060) or os.environ.get('OF_QUEST_EOBJ') == '1')):
                trials.append((qb, quest, extra))
        if os.environ.get('OF_QB59_CONTEST') == '1':
            extra = os.path.join(os.path.dirname(p), 'instance-qb59.json')
            if os.path.isfile(extra) and not os.path.islink(extra):
                trials.append((59, 66347, extra))
    try:
        key = (os.path.abspath(p), os.path.getmtime(p), tuple((qb, os.path.getmtime(f)) for qb, _, f in trials))
    except OSError:
        return {}
    if key not in _qb_cache:
        try:
            with open(p, encoding='utf-8') as f:
                doc = json.load(f)
            _qb_cache.clear()
            entries = {int(b['questId']): b for b in doc.get('battles', [])}
            entries.pop(70057, None)  # Only the separate opt-in rehearsal may supply this battle.
            for qb, quest, extra in trials:
                if quest in entries:
                    continue
                if qb in (59, 5060):
                    # A bad optional trial must not disable other battles.
                    if os.path.islink(extra):
                        continue
                    try:
                        import hashlib
                        with open(extra, 'rb') as f:
                            raw = f.read(65536).replace(b'\r\n', b'\n')
                        if qb == 59 and hashlib.sha256(raw).hexdigest() != 'ed18945897a8eacd18780e12430515c7214f9e8632ca28704cb965938724a1e6':
                            continue
                        rows = json.loads(raw)['battles']
                        if isinstance(rows, list) and len(rows) == 1 and isinstance(rows[0], dict) and (
                                rows[0].get('questId'), rows[0].get('questBattleId')) == (quest, qb):
                            entries[quest] = rows[0]
                    except (OSError, ValueError, KeyError, TypeError):
                        pass
                    continue
                with open(extra, encoding='utf-8') as f:
                    rows = json.load(f)['battles']
                if len(rows) == 1 and rows[0]['questId'] == quest and rows[0]['questBattleId'] == qb:
                    entries[quest] = rows[0]
            _qb_cache[key] = entries
        except (OSError, ValueError, KeyError, TypeError):
            return {}
    return _qb_cache[key]


def battle_quest(qid):
    """The quest may play its quest-battle prompt: allow-listed, or (instance mode only) one of the instance battles."""
    return qid in allow_list() or qid in instance_quests()


def instance_prompt(qid, st, it):
    """E27 quest-battle (event_flow.scene_interaction hook): True when interaction `it` of step `st` is the quest-battle prompt of an instance
    battle at its prompt sequence (instance mode only). Such a prompt is served for an NPC too (the route of an event object is route_quest_eobj)."""
    b = instance_quests().get(qid)
    if b is None or st is None or int(st.get('seq', -1)) != int(b['promptSeq']):
        return False
    import qb_prompt as _qbp     # E28 build-2: no prompt scene without the CT 9003 answer (OF_QB_PROMPT=1 + instance + OF_DUTY=1), else live3 item 3 lock
    if not _qbp.capability_on() or not _qbp.battle_entry_served(b):
        return False
    return any((sc.get('startsQuestBattle') or {}).get('questBattleId') == b['questBattleId'] for sc in it.get('scenes', []))


def waived(caps, supported):
    """The closed capabilities of `caps` when the switch of every one of them is on, else None (nothing is waived partially)."""
    closed = [c for c in (caps or []) if c not in supported]
    if not closed or not all(c in CAP_TOKEN and on(CAP_TOKEN[c]) for c in closed):
        return None
    return closed


def apply(plans, supported, log=None, path=None):
    """In-memory only, after the plans (and the E26-testplay trial quests) are loaded: for each allow-listed quest present in the plans whose
    closed capabilities are all switched on, replace the plan by a copy without those capabilities (kept as `stationTrial`) and clear the
    `scenesBlocked` mark of the steps the switched-on routes complete without a talk scene:
      interact-eobj step with a completing event-object interaction   (OF_QUEST_EOBJ)
      kill step without a target NPC                                  (completed by kills / K1)
      use-emote step                                                  (OF_QUEST_EMOTE)
    Returns the quest ids changed. Needs OF_SCENES_NEW=1 (the SceneRun path); otherwise nothing is changed and a line says so."""
    log = log or (lambda s: None)
    changed = []
    if not any_on():
        return changed
    if not getattr(plans, 'scenes_new', False):
        log('STATION switches ignored: the trial routes need OF_SCENES_NEW=1 (SceneRun path); nothing waived')
        return changed
    entries = dict(allow_list(path))
    for qid in (*SEARCH_SITES, *BAIT, *BANQUET, 65605, 65610, 65613, 65618, 65711, 65843, 66039, 66156, 66158, 66246, 66292, 69394, 66274, 66318, 66322, 66323, 66337, 66882, 66888, 66255, 65917, 65923, 65939, 65951, 66002, 66047, 69391, 66393, 66384, 66386, 66425, 66447, 66475, 66476, 66492, 66503, 66540, 66057, 66517, 66518, 66522, 66537, 66538, 69401, 69406, 70057, 66726):
        pilot = encounter_entry(plans, qid)
        if pilot:
            entries[qid] = pilot
    contact = plans.quests.get(66251)
    if contact and contact.get('trial') and on('emote') and os.environ.get('OF_CONTACT')=='1':
        entries[66251] = dict(questId=66251, listed=False)
    # Only the explicitly installed Medrod trial supports a targeted emote at report.
    morale = plans.quests.get(69408)
    if morale and morale.get('trial') and on('emote') and morale.get('capabilities') == ['emote']:
        entries[69408] = dict(questId=69408, listed=False)
    medrod = plans.quests.get(69399)
    if medrod and medrod.get('trial') and on('emote') and medrod.get('capabilities') == ['emote']:
        entries[69399] = dict(questId=69399, listed=False)
    for qid, b in instance_quests().items():     # E27 quest-battle (instance mode only): the battle capability of the instance quests
        if b.get('waive') is False and not (qid == 65856 and _cookie_enabled(b)):
            log('STATION quest %d: instance battle QB%d is marked waive:false (%s); its capability is not waived'
                % (qid, b['questBattleId'], b.get('waiveReason') or 'instance-bindings.json'))
            continue
        try:
            import qb_prompt as _qbp       # E28 build-2: the same enemy gate as the instance host (bound, or names=candidate); lazy import (no cycle)
        except ImportError:   # pragma: no cover
            _qbp = None
        if _qbp is not None and not _qbp.capability_on():   # E28 build-2: without the CT 9003 answer the prompt scene locks the player (live3 item 3)
            log('STATION quest %d: instance battle QB%d needs OF_QB_PROMPT=1 + OF_QUEST_BATTLE=instance + OF_DUTY=1 (the CT 9003 prompt answer); '
                'its capability is not waived' % (qid, b['questBattleId']))
            continue
        if _qbp is not None and not _qbp.battle_entry_served(b):
            log('STATION quest %d: instance battle QB%d does not pass the enemy gate (not every enemy bound%s); its capability is not waived'
                % (qid, b['questBattleId'], ', OF_QB_BIND=strict' if (os.environ.get('OF_QB_BIND') or '').strip().lower() == 'strict' else ''))
            continue
        entries.setdefault(qid, dict(questId=qid, listed=False, instanceBattle=b['questBattleId']))
    for qid, entry in sorted(entries.items()):
        q = plans.quests.get(qid)
        if q is None:
            if not entry.get('listed'):
                log('STATION quest %d is not installed: add it to OF_QUEST_TRIAL on both sides (trial/%d.json)' % (qid, qid))
            continue
        closed = waived(q.get('capabilities'), supported)
        if closed is None:
            missing = [CAP_SWITCH.get(c, c) for c in (q.get('capabilities') or []) if c not in supported and not (c in CAP_TOKEN and on(CAP_TOKEN[c]))]
            if missing and any(c in CAP_TOKEN and on(CAP_TOKEN[c]) for c in (q.get('capabilities') or [])):
                log('STATION quest %d stays closed: also needs %s' % (qid, ', '.join(missing)))
            continue
        q = copy.deepcopy(q)
        q['capabilities'] = [c for c in q['capabilities'] if c not in closed]
        q['stationTrial'] = closed
        cleared = []
        for st in q['steps']:
            if not st.get('scenesBlocked'):
                continue
            t = st.get('type')
            eobj_done = any(i.get('trigger') == 'interact-eobj' and i.get('completesStep') for i in st.get('interactions', []))
            if (t == 'interact-eobj' and 'eobj-interact' in closed and eobj_done) or (t == 'kill' and not st.get('targetEnpc')) or \
                    (t == 'use-emote' and 'emote' in closed):
                st['stationUnblocked'] = st.pop('scenesBlocked')
                cleared.append(st['seq'])
        plans.quests[qid] = q
        changed.append(qid)
        log('STATION quest %d %s: closed capabilities %s waived for this session (%s); steps unblocked %s; TRIAL, never played in the client'
            % (qid, q.get('name'), closed, ', '.join(CAP_SWITCH[c] for c in closed), cleared))
    return changed


# ---------------------------------------------------------------- event objects
def resolve_eobj(flow, target):
    """766 target u64 -> ('eobj', entry) or None, for a target EventFlow.NpcTable.resolve_target did not know.
    INFERRED: the low dword is the layout instance id of a client-placed object (type byte 1, as MEASURED for NPCs and aetherytes); the type
    byte is not required to be 1 here, so an unexpected type still reaches the log (entry['targetType']).
      1. the territory's placement table (npcs/<territory>.json eobjs, client-layout)
      2. a target EObj of the CURRENT step of an active quest whose definition names that Level row (objects that are in no table)
      3. (E27-eobj) an allow-listed event-object placement of this territory that station-trial.json took from the definition's Level row
         because no npcs table has it (build_station_trials.level_rows; none of today's pilots needs it)."""
    oid, typ = target & 0xFFFFFFFF, (target >> 32) & 0xFF
    for o in flow.table.doc.get('eobjs', []):
        if o.get('instanceId') == oid:
            return ('eobj', dict(o, targetType=typ, resolvedBy='placement table'))
    for qid, act in sorted(flow.mirror.active.items()):
        st = flow.plans.step(qid, act['seq']) if flow.plans.get(qid) is not None else None
        for e in (st or {}).get('targetEobj', []):
            if e.get('territoryId') and e['territoryId'] != flow.table.territory:
                continue
            if e.get('levelRow') == oid:
                return ('eobj', dict(eobjBaseId=e['eobjId'], name=e.get('name'), instanceId=oid, position=e.get('position'), questUses=[],
                                     targetType=typ, resolvedBy='quest %d seq %d targetEobj Level row' % (qid, act['seq'])))
    got = level_row_placement(flow, oid)
    if got is not None:
        return ('eobj', dict(got, targetType=typ))
    return None


def level_row_placement(flow, oid):
    """E27-eobj: the allow-list placement (station-trial.json) of layout instance `oid` in this territory that carries a definition Level-row
    position (no npcs table row), as a placement-table-like entry; None otherwise."""
    terr = int(getattr(flow.table, 'territory', 0) or 0)
    entries = allow_list()
    for qid in (65605,65610,65613,65618,65711,65843,66039,66156,66158,66246,66292,69394,66274,66318,66322,66323,66337,66882,66888,66255,65917,65923,65939,65951,65981,66002,66043,66047,66064,66082,66087,65879,69391,70057):
        if qid in flow.mirror.active:
            site = encounter_entry(flow.plans, qid)
            if site:
                entries = {**entries, qid: site}
    if 69401 in flow.mirror.active:
        egg = encounter_entry(flow.plans, 69401)
        if egg:
            entries = {**entries, 69401: egg}
    for qid, entry in sorted(entries.items()):
        active = flow.mirror.active.get(qid)
        for o in entry.get('eventObjects', []):
            if active is not None and o['seq'] != active['seq']:
                continue
            for p in o.get('placements', []):
                if p.get('instanceId') == oid and p.get('territoryId') == terr and p.get('position'):
                    return dict(eobjBaseId=o['eobjBaseId'], name=o.get('name'), instanceId=oid, position=list(p['position']), yaw=float(p.get('yaw') or 0), layer=p.get('layer'),
                                questUses=[], resolvedBy='quest %d seq %d definition Level row (%s)' % (qid, o['seq'], p.get('evidence') or 'station-trial.json'))
    return None


def name_object(flow, target):
    """Probe naming only (eobj_probe.py, never used for routing): resolve_eobj first; then any step of any quest in the plans whose
    targetEobj names this Level row. Returns the entry or None."""
    got = resolve_eobj(flow, target)
    if got is not None:
        return got[1]
    oid, typ = target & 0xFFFFFFFF, (target >> 32) & 0xFF
    for qid in sorted(flow.plans.quests):
        for st in flow.plans.quests[qid].get('steps', []):
            for e in st.get('targetEobj', []):
                if e.get('levelRow') == oid:
                    return dict(eobjBaseId=e['eobjId'], name=e.get('name'), instanceId=oid, position=e.get('position'), targetType=typ,
                                resolvedBy='quest %d seq %s targetEobj Level row (not the current step)' % (qid, st.get('seq')))
    return None


WILRED_CLUES={1006225:(4253205,2,1),1007616:(4322405,3,2),1007617:(4322409,4,4),
              2001980:(4272326,5,8),2001981:(4272327,6,16)}


def wilred_ready(flow,base):
    row=WILRED_CLUES.get(base)
    act=flow.mirror.active.get(66318) or {}
    mask=act.get('wilredMask')
    if (not row or flow.table.territory!=146 or os.environ.get('OF_QB58')!='1'
            or not (flow.plans.get(66318) or {}).get('trial') or act.get('seq')!=1
            or type(mask) is not int or not 0<=mask<31 or mask & row[2]):
        return False
    # Flags CH/CL are map/dagger, item amounts DH/DL are dagger/map.
    a,b,c,d,e=[(mask>>i)&1 for i in range(5)]
    return act['vars'][:4]==[16*mask.bit_count()+a,16*b+c,16*d+e,16*e+d]


FLOATING={2001982:(66322,1,4273283,3),2001983:(66323,1,4273290,2),
          **{2001984+i:(66323,2,site,scene) for i,(site,scene) in enumerate(
              zip((4273291,4273292,4273293,4273294,4273296),(4,5,6,12,13)))}}


LOOKOUTS={66882:(2003561,4620227,7),66888:(2003573,4622363,10)}


def lookout_ready(flow,qid):
    act=flow.mirror.active.get(qid) or {}
    if flow.table.territory!=140 or act.get('seq')!=2 or not encounter_entry(flow.plans,qid):
        return False
    if qid==66888:
        return act.get('caravanStarted')==0
    return qid==66882 and act.get('theftStarted')==0 and act.get('theftKills')==0


def floating_ready(flow,qid,base):
    row=FLOATING.get(base)
    act=flow.mirror.active.get(qid) or {}
    if (not row or row[:2]!=(qid,act.get('seq')) or flow.table.territory!=154
            or os.environ.get('OF_FLOATING')!='1' or not encounter_entry(flow.plans,qid)):
        return False
    if qid==66322:
        return act.get('floatingStarted')==0
    if row[1]==1:
        return act['vars'][1]==16
    mask=act.get('crystalMask')
    if type(mask)!=int or not 0<=mask<31 or mask & (1<<(base-2001984)):
        return False
    n=bin(mask).count('1')
    return act['vars'][:4]==[16*n+(mask&1),8*(mask&2)+((mask>>2)&1),2*(mask&8)+(mask>>4),n]


SURVEY={2001949+i:(4268899+i,scene,1<<i) for i,scene in enumerate((3,5,6,10,11))}


def survey_ready(flow,base):
    row=SURVEY.get(base)
    act=flow.mirror.active.get(66274) or {}
    mask,kills=act.get('surveyMask'),act.get('surveyKills')
    if (not row or flow.table.territory!=153 or os.environ.get('OF_SURVEY')!='1'
            or not (flow.plans.get(66274) or {}).get('trial') or act.get('seq')!=1
            or type(mask) is not int or not 0<=mask<=31 or mask & row[2]
            or type(kills) is not int or not 0<=kills<=7
            or (kills&1 and not mask&1) or (kills&6 and not mask&2)):
        return False
    cleared=(mask>>2).bit_count()+(kills&1)+int(kills&6==6)
    return act['vars'][:2]==[16*cleared+((mask>>2)&1),16*((mask>>3)&1)+(mask>>4)]


MUSHROOMS={2001913+i:(4268626+i,scene,1<<i) for i,scene in enumerate((3,4,8))}


def mushroom_ready(flow,base):
    row=MUSHROOMS.get(base)
    act=flow.mirror.active.get(69394) or {}
    mask=act.get('mushroomMask')
    return (row is not None and flow.table.territory==152 and os.environ.get('OF_MUSHROOMS')=='1'
            and bool((flow.plans.get(69394) or {}).get('trial')) and act.get('seq')==2
            and type(mask) is int and 0<=mask<=7 and not mask & row[2]
            and (act['vars'][0]&15)==(act['vars'][2]>>4)==mask.bit_count())


def spawn_objects(front):
    """OF_QUEST_EOBJ=1 + OF_QUEST_EOBJ_SPAWN=1 (bridge_front._events_spawn): 786 ObjectSpawn for the event objects of the current step of
    every active allow-listed quest placed in this territory and not spawned yet. INFERRED values: byte 2 = 0 (REFERENCE Kawari: the byte
    is not_targetable; work/e26/ref/eobj-area.md 3b), event id = the quest id (OF_QUEST_EOBJ_SPAWN_HANDLER=0 sends 0, the value that made the
    duty exit window appear, E25). Spawn index and entity id come from the same pools as every other actor of this connection. A spawned
    object is registered in the placement table, so its click (entity id target) takes the event-object route. Retire overlapping 66156 objects and collected trial mushrooms."""
    try:
        flow = getattr(front, 'evflow', None)
        if flow is None or not eobj_spawn_on() or not getattr(front, 'in_world', False) or getattr(front, 'zoning', False):
            return 0
        import event_packets as ep
        import e3_exp as e3
        table, terr, done = flow.table, int(front.a.territory), 0
        # Only retire allocations made on this table. Keep other spawns intact.
        def retire(inst,aid,idx):
            import time
            row=table.spawned.get(aid)
            if (table.entity_of.get(('eobj',inst))==aid and row and row[0]=='eobj'
                    and row[1].get('instanceId')==inst):
                front.send('DeleteActor',e3.p_delete_actor(idx,aid),src=aid)
                del table.spawned[aid]
                del table.entity_of[('eobj',inst)]
                if idx not in front.free:
                    front.free.append(idx)
                front.__dict__.setdefault('freed_at',{})[idx]=time.time()
        handoff = getattr(flow.plans, 'arr_events', None)
        if handoff is not None:
            done += handoff.spawn_objects(front, flow, retire)
        batch = getattr(flow.plans, 'msq_runtime', None)
        if batch is not None:
            done += batch.spawn_objects(front, flow, retire)
        tail = getattr(table, 'moogle_spawn', None)
        if tail and (terr != 152 or (flow.mirror.active.get(66726) or {}).get('seq') != tail[0]
                     or not encounter_entry(flow.plans, 66726)):
            retire(*tail[1:])
            table.moogle_spawn = None
        tail = getattr(table, 'archon_spawn', None)
        if tail and (terr != 140 or (flow.mirror.active.get(70057) or {}).get('seq') != 3
                     or not encounter_entry(flow.plans, 70057)):
            retire(*tail)
            table.archon_spawn = None
        tail=getattr(table,'scholar_spawn',None)
        if tail and ((flow.mirror.active.get(65618) or {}).get('seq')!=tail[0] or terr!=156 or not (flow.plans.get(65618) or {}).get('trial')):
            retire(*tail[1:])
            table.scholar_spawn=None
        tail=getattr(table,'harriers_spawn',None)
        if tail and ((flow.mirror.active.get(65613) or {}).get('seq')!=tail[0] or terr!=155 or not (flow.plans.get(65613) or {}).get('trial')):
            retire(*tail[1:])
            table.harriers_spawn=None
        tail=getattr(table,'strike_spawn',None)
        if tail and ((flow.mirror.active.get(65610) or {}).get('seq')!=tail[0] or terr!=155 or not (flow.plans.get(65610) or {}).get('trial')):
            retire(*tail[1:])
            table.strike_spawn=None
        tail=getattr(table,'traitor_spawn',None)
        if tail and ((flow.mirror.active.get(65605) or {}).get('seq')!=tail[0] or terr!=155 or not (flow.plans.get(65605) or {}).get('trial')):
            retire(*tail[1:])
            table.traitor_spawn=None
        current=(flow.mirror.active.get(66156) or {}).get('seq')
        burial=getattr(table,'burial_spawn',None)
        if burial and (current!=burial[0] or terr!=145 or not (flow.plans.get(66156) or {}).get('trial')):
            retire(*burial[1:])
            table.burial_spawn=None
        chest=getattr(table,'supply_spawn',None)
        if chest and (terr!=152 or (flow.mirror.active.get(66255) or {}).get('seq')!=3
                      or not (flow.plans.get(66255) or {}).get('trial')):
            retire(*chest)
            table.supply_spawn=None
        for base,allocation in list(getattr(table,'wilred_spawns',{}).items()):
            if terr!=146 or not wilred_ready(flow,base):
                retire(*allocation)
                del table.wilred_spawns[base]
        for qid,allocation in list(getattr(table,'trial_lookouts',{}).items()):
            if terr!=140 or not lookout_ready(flow,qid):
                retire(*allocation)
                del table.trial_lookouts[qid]
        if getattr(table,'manor_gate',None) and (terr!=148 or (flow.mirror.active.get(66337) or {}).get('seq')!=1):
            retire(*table.manor_gate)
            table.manor_gate=None
        for base,allocation in list(getattr(table,'floating_spawns',{}).items()):
            if terr!=154 or not floating_ready(flow,FLOATING[base][0],base):
                retire(*allocation)
                del table.floating_spawns[base]
        for base,allocation in list(getattr(table,'survey_spawns',{}).items()):
            if terr!=153 or not survey_ready(flow,base):
                retire(*allocation)
                del table.survey_spawns[base]
        for base,allocation in list(getattr(table,'mushroom_spawns',{}).items()):
            if terr!=152 or not mushroom_ready(flow,base):
                retire(*allocation)
                del table.mushroom_spawns[base]
        for base, allocation in list(getattr(table, 'patrol_spawns', {}).items()):
            import expansion_fields
            if terr != 401 or not expansion_fields.visible_site(flow, base):
                retire(*allocation)
                del table.patrol_spawns[base]
        rows = {o['instanceId']: o for o in table.doc.get('eobjs', [])}
        for qid, act in sorted(flow.mirror.active.items()):
            if qid==69391 and act['seq']==1 and int(act['vars'][0]) & 15:
                continue  # Already collected. The remaining kills stay active.
            ship = qid == 65951 and ship_trial(flow.plans.get(qid))
            entry = (None if ship else allow_list().get(qid)) or encounter_entry(flow.plans, qid)
            if entry is None or flow.plans.get(qid) is None:
                continue
            for o in entry.get('eventObjects', []):
                if o['seq'] != act['seq']:
                    continue
                if qid in LOOKOUTS and not lookout_ready(flow,qid):
                    continue
                if qid==66318 and not wilred_ready(flow,o['eobjBaseId']):
                    continue
                if qid in (66322,66323) and not floating_ready(flow,qid,o['eobjBaseId']):
                    continue
                if qid==66274 and not survey_ready(flow,o['eobjBaseId']):
                    continue
                if qid==69394 and not mushroom_ready(flow,o['eobjBaseId']):
                    continue
                if qid == 67128:
                    import expansion_fields
                    if not expansion_fields.visible_site(flow, o['eobjBaseId']):
                        continue
                if qid==66047:
                    import quest_vars
                    if quest_vars.target_done(act,qid,o['eobjBaseId']) is not False:
                        continue
                if ship:
                    row = SHIP_PARTS.get(o['eobjBaseId'])
                    if not row or act['vars'][row[4]] & (15 * row[5]):
                        continue
                for p in o['placements']:
                    inst = p['instanceId']
                    row = rows.get(inst)
                    if row is None and p.get('position') and p['territoryId'] == terr:     # E27-eobj: definition Level row (no npcs table row)
                        row = level_row_placement(flow, inst)
                    if p['territoryId'] != terr or row is None or ('eobj', inst) in table.entity_of:
                        continue
                    if not front.free:
                        front.L('STATION object spawn: no spawn index left for %r' % (row.get('name'),))
                        continue
                    idx = min(front.free); front.free.remove(idx)
                    aid = front.next_id; front.next_id += 1
                    event_id = 0 if os.environ.get(SPAWN_HANDLER) == '0' else qid
                    opc, pl = ep.object_spawn(idx, ep.OBJECT_KIND['EventObj'], row['eobjBaseId'], aid, tuple(row['position']),
                                              rotation=e3.quant_rot(float(row.get('yaw') or 0.0)), layout_id=inst, event_id=event_id, targetable=0)
                    front.c.ipc('ObjectSpawn', pl, opcode=opc, src=aid)
                    table.spawned[aid] = ('eobj', row)
                    table.entity_of[('eobj', inst)] = aid
                    if qid == 66726:
                        table.moogle_spawn = (act['seq'], inst, aid, idx)
                    if qid == 70057:
                        table.archon_spawn = (inst, aid, idx)
                    if qid==65618:
                        table.scholar_spawn=(act['seq'],inst,aid,idx)
                    if qid==65613:
                        table.harriers_spawn=(act['seq'],inst,aid,idx)
                    if qid==65610:
                        table.strike_spawn=(act['seq'],inst,aid,idx)
                    if qid==65605:
                        table.traitor_spawn=(act['seq'],inst,aid,idx)
                    if qid==66156:
                        table.burial_spawn=(act['seq'],inst,aid,idx)
                    if qid==66255:
                        table.supply_spawn=(inst,aid,idx)
                    if qid==66318:
                        table.__dict__.setdefault('wilred_spawns',{})[o['eobjBaseId']]=(inst,aid,idx)
                    if qid in LOOKOUTS:
                        table.__dict__.setdefault('trial_lookouts',{})[qid]=(inst,aid,idx)
                    if qid==66337:
                        table.manor_gate=(inst,aid,idx)
                    if qid in (66322,66323):
                        table.__dict__.setdefault('floating_spawns',{})[o['eobjBaseId']]=(inst,aid,idx)
                    if qid==66274:
                        table.__dict__.setdefault('survey_spawns',{})[o['eobjBaseId']]=(inst,aid,idx)
                    if qid==69394:
                        table.__dict__.setdefault('mushroom_spawns',{})[o['eobjBaseId']]=(inst,aid,idx)
                    if qid == 67128:
                        table.__dict__.setdefault('patrol_spawns', {})[o['eobjBaseId']] = (inst, aid, idx)
                    done += 1
                    front.L('STATION object spawn %r base %d layout %d for quest %d seq %d (index %d entity %#x, byte2 0, event id %d; %s=1, INFERRED values)'
                            % (row.get('name'), row['eobjBaseId'], inst, qid, act['seq'], idx, aid, event_id, SPAWN_SWITCH))
        return done
    except Exception as e:   # never break the spawn path
        try:
            front.L('STATION object spawn error %r (ignored)' % (e,))
        except Exception:
            pass
        return 0


# Territory, placement sequence, item, placement and waiting objects (base, Level).
BAIT = {66348: (137, 1, 2000636, (2002035, 4291559), (2002639, 4334884)),
        66357: (146, 1, 2000643, (2002044, 4293183), (2002045, 4293184)),
        66358: (146, 2, 2000645, (2002046, 4293189), (2002576, 4330140))}
CRYSTALS = {1: (2002327,4299848,2,2000742), 2: (2002501,4335308,4,2000837)}
SEARCH_SITES = {66463: (155, 2002158, 4293213), 66054: (145, 2002105, 4296977), 66345: (135, 2002033, 4286266), 66346: (135, 2002034, 4286899)}


# territory, sequence, base, placement, candidate scene
BANQUET = {66391: [(137, 2, 2002598, 4331560, 27)],
           66392: [(139, 1, 2002083+i, 4293527+i, head) for i, head in enumerate((2, 3, 7))]}


RELAY_SCENES = {2002231:2, 2002233:4, 2002230:6, 2002232:8, 2002234:10}


FOOTPRINTS = [(1,2002196,4301694,2),(2,2002197,4301697,10),(3,2002198,4301701,16),
              (4,2002199,4301704,22),(5,2002200,4301713,28)]


# SubSea118. ITEM0 is the canvas, ITEM1 the wheel and ITEM2 the rope.
# Match the placement, ambush, actual item and the phase-2 inventory nibble.
SHIP_PARTS = {2000769:(3781818,3781826,2000223,3,2,16),
              2000770:(3781824,3781831,2000224,9,2,1),
              2000771:(3781825,3781834,2000222,15,1,1)}


def ship_trial(plan):
    return (os.environ.get('OF_QUEST_SHIP_PARTS') == '1' and
            ((plan or {}).get('trial') or {}).get('shipParts') ==
            [[obj,*row[:3]] for obj,row in SHIP_PARTS.items()])


STONE_SITES = {2001368:(3951891,2),2001369:(3951893,5),2001735:(4161181,8)}


# 05-event-actions.json: CastTime 5/10. Seconds and wire timing are inferred.
TRAITOR_SITES={1:(2004652,5033626,[3,4],12,5),2:(2004653,5033627,[12],12,5),
               3:(2004654,5033628,[17],12,5),4:(2004655,5033631,[22],41,10)}


FIELD_CASTS={65605:TRAITOR_SITES,65610:{2:(2005002,5391928,[19],1,2)},65613:{3:(2004657,5040259,[12],1,2)},
             65618:{1:(2004661,5035253,[3],12,5)}}


def field_cast_ready(flow,s):
    seq=s.ctx.get('seq')
    row=FIELD_CASTS[s.handler].get(seq)
    active=flow.mirror.active.get(s.handler) or {}
    return (row and flow.table.territory==(156 if s.handler==65618 else 155) and active.get('seq')==seq
            and (s.handler!=65618 or not active['vars'][0]&15)
            and (s.ctx.get('eobj'),s.ctx.get('eobjInstance'))==row[:2] and encounter_entry(flow.plans,s.handler)
            and s.target in ((1<<32)|row[1],flow.table.entity_of.get(('eobj',row[1]))))


def encounter_entry(plans, qid):
    if qid == 66726:
        # The destinations overlap. The spawn loop filters by current stage and
        # retires its previous allocation before looking up the new target.
        if (not eobj_spawn_on() or not (plans.get(qid) or {}).get('trial')
                or not getattr(plans, 'moogle_enabled', None) or not plans.moogle_enabled()):
            return None
        return dict(questId=qid, listed=False, eventObjects=[
            dict(seq=seq, eobjBaseId=base, placements=[dict(territoryId=152, instanceId=site)])
            for seq, base, site in ((4, 2003347, 4550125), (6, 2003046, 4516242))])
    if qid == 70057:
        import qb_prompt
        q = plans.get(qid)
        if not q or not q.get('trial') or not eobj_spawn_on() or not qb_prompt.quest_served(qid):
            return None
        site = plans.step(qid, 3)['targetEobj'][0]
        placement = dict(territoryId=140, instanceId=4301817, position=site['position'])
        return dict(questId=qid, listed=False, eventObjects=[
            dict(seq=3, eobjBaseId=2002252, name=site['name'], placements=[placement])])
    if qid == 67128:
        import expansion_fields
        return expansion_fields.station_entry(plans)
    if qid in (65605,65610,65613,65618,65711,65843,66039,66156,66158,66246,66292,69394,66274,66318,66322,66323,66337,66882,66888,66255,65917,65923,65939,65951,65981,66002,66043,66047,66064,66082,66087,65879,69391):
        q = plans.get(qid)
        if not q or not q.get('trial') or not eobj_spawn_on() or (qid in (65981,66087,65879) and qid not in instance_quests()):
            return None
        if qid == 65951 and not (ship_trial(q) and on('event-enemies')):
            return None
        if qid in (65843,65939,66039,66255,66274,66292) and not on('event-enemies'):
            return None
        if qid == 66002 and not on('emote'):
            return None
        objects = [dict(seq=s['seq'], eobjBaseId=o['eobjId'], name=o['name'],
                        placements=[dict(territoryId=o['territoryId'], instanceId=o.get('layoutInstanceId') or o['levelRow'], position=o['position'],
                                         yaw=o['yaw'], layer=o.get('layer'))])
                   for s in q['steps'] if (qid!=66156 or s['seq'] in (2,3)) and (qid not in (66158,66246,69394) or s['seq']==2)
                   for o in s.get('targetEobj', [])
                   if qid not in LOOKOUTS or (s['seq']==2 and (o['eobjId'],o['levelRow'])==LOOKOUTS[qid][:2])
                   if qid!=66255 or (s['seq']==3 and o['eobjId']==2001918)]
        return dict(questId=qid, listed=False, eventObjects=objects)
    if qid == 66393:
        if not on('eobj') or not (plans.get(qid) or {}).get('trial') or os.environ.get('OF_DUTY_TITAN_TRIAL') != '1':
            return None
        return dict(questId=qid, listed=False, eventObjects=[
            dict(seq=1, eobjBaseId=2002086, placements=[dict(territoryId=139, instanceId=4293686)])])
    if qid in BANQUET:
        q = plans.get(qid)
        if not on('eobj') or not q or not q.get('trial'):
            return None
        return dict(questId=qid, listed=False, eventObjects=[
            dict(seq=seq, eobjBaseId=base, placements=[dict(territoryId=zone, instanceId=site)])
            for zone, seq, base, site, _ in BANQUET[qid]])
    if qid == 66540:
        q = plans.get(qid)
        if not q or not q.get('trial') or not on('eobj') or not on('emote') or qid not in instance_quests():
            return None
        return dict(questId=qid, listed=False, eventObjects=[
            dict(seq=2, eobjBaseId=2002329, placements=[dict(territoryId=156, instanceId=4302067)])])
    if qid == 66057:
        q = plans.get(qid)
        if not q or not q.get('trial') or not on('eobj') or qid not in instance_quests():
            return None
        return dict(questId=qid, listed=False, eventObjects=[
            dict(seq=5, eobjBaseId=2002376, placements=[dict(territoryId=335, instanceId=4305420)])])
    if qid == 66503:
        q = plans.get(qid)
        if not q or not q.get('trial') or not on('eobj') or qid not in instance_quests():
            return None
        return dict(questId=qid, listed=False, eventObjects=[
            dict(seq=3, eobjBaseId=2002189, placements=[dict(territoryId=138, instanceId=4300218)])])
    if qid not in (*SEARCH_SITES, *BAIT, 66384, 66386, 66425, 66447, 66475, 66476, 66492, 66517, 66518, 66522, 66537, 66538, 69401, 69406) or not on('eobj') or (qid not in (66384, 66447, 66476, 66492, 66517) and not on('event-enemies')):
        return None
    q = plans.get(qid)
    if not q or not q.get('trial'):
        return None
    if qid == 66538:
        return dict(questId=qid, listed=False, eventObjects=[
            dict(seq=1, eobjBaseId=2002238, placements=[dict(territoryId=156, instanceId=4300142)])])
    if qid == 66537:
        return dict(questId=qid, listed=False, eventObjects=[
            dict(seq=1, eobjBaseId=obj, placements=[dict(territoryId=156, instanceId=4300103+obj-2002230)])
            for obj in RELAY_SCENES])
    if qid == 66522:
        return dict(questId=qid, listed=False, eventObjects=[
            dict(seq=seq, eobjBaseId=obj, placements=[dict(territoryId=156, instanceId=site)])
            for seq,obj,site in ((1,2002201,4301936),(2,2002202,4301946))])
    if qid == 66518:
        return dict(questId=qid, listed=False, eventObjects=[
            dict(seq=2, eobjBaseId=2002265, placements=[dict(territoryId=155, instanceId=4301773)])])
    if qid == 69406:
        return dict(questId=qid, listed=False, eventObjects=[
            dict(seq=2, eobjBaseId=2002195, placements=[dict(territoryId=148, instanceId=4300667)])])
    if qid == 66492:
        return dict(questId=qid, listed=False, eventObjects=[
            dict(seq=seq, eobjBaseId=obj, placements=[dict(territoryId=145, instanceId=site)])
            for seq,(obj,site,_,_) in CRYSTALS.items()])
    if qid == 66476:
        if not on('emote'):
            return None
        return dict(questId=qid, listed=False, eventObjects=[
            dict(seq=seq, eobjBaseId=obj, placements=[dict(territoryId=155, instanceId=site)])
            for seq,obj,site in ((4,2002174,4297161),(5,2002175,4297163))])
    if qid == 66475:
        return dict(questId=qid, listed=False, eventObjects=[
            dict(seq=seq, eobjBaseId=obj, placements=[dict(territoryId=155, instanceId=site)])
            for seq,obj,site in ((1,2002170,4297129),(2,2002590,4330878))])
    if qid == 66517:
        return dict(questId=qid, listed=False, eventObjects=[
            dict(seq=seq, eobjBaseId=obj, placements=[dict(territoryId=155, instanceId=site)])
            for seq,obj,site,_ in FOOTPRINTS])
    if qid == 66447:
        return dict(questId=qid, listed=False, eventObjects=[
            dict(seq=3, eobjBaseId=2002139+i, placements=[dict(territoryId=155, instanceId=4293141+i)])
            for i in range(3)])
    if qid == 66425:
        return dict(questId=qid, listed=False, eventObjects=[
            dict(seq=1, eobjBaseId=obj, placements=[dict(territoryId=155, instanceId=site)])
            for obj,site in ((2002261,4291275),(2002111,4290066),(2002110,4290065))])
    if qid in (66384, 66386):
        sites = [(1,2002059,4293291),(1,2002060,4293292),(1,2002061,4293293)] if qid==66384 else [(2,2002062,4293296)]
        return dict(questId=qid, listed=False, eventObjects=[
            dict(seq=seq, eobjBaseId=obj, placements=[dict(territoryId=137, instanceId=site)]) for seq,obj,site in sites])
    if qid == 69401:
        objects = []
        for st in q['steps']:
            for e in st.get('targetEobj', []):
                if (st['seq'], e['eobjId'], e['levelRow']) in ((1,2002646,4335236),(2,2002574,4330015)):
                    objects.append(dict(seq=st['seq'], eobjBaseId=e['eobjId'], name=e.get('name'),
                                        placements=[dict(territoryId=153, instanceId=e['levelRow'], position=e['position'])]))
        return dict(questId=qid, listed=False, eventObjects=objects) if len(objects)==2 else None
    if qid in BAIT:
        zone, first, _, place, wait = BAIT[qid]
        return dict(questId=qid, listed=False, eventObjects=[
            dict(seq=seq, eobjBaseId=obj, placements=[dict(territoryId=zone, instanceId=site)])
            for seq, (obj, site) in enumerate((place, wait), first)])
    zone, base, site = SEARCH_SITES[qid]
    return dict(questId=qid, listed=False, eventObjects=[
        dict(seq=1, eobjBaseId=base, placements=[dict(territoryId=zone, instanceId=site)])])


def pick_interaction(docs, qid, seq, base):
    """The scene-map interaction of event object `base` at (quest, seq): a completing one first, then the best confidence."""
    doc = docs.get(qid) if docs is not None else None
    if not doc:
        return None
    rank = {'structure': 4, 'join': 3, 'reference': 2, 'order-exact': 2, 'order-dp': 1}
    cands = [m for m in doc['interactions'] if m['sequence'] == seq and m['actor']['id'] == base]
    cands.sort(key=lambda m: (not m.get('completesStep'), -rank.get(m.get('confidence'), 0)))
    return cands[0] if cands else None


def eobj_route(flow, kind, entry, route):
    """The route for a Talk whose target resolved to an event object. Quest handlers get the trial route; every other handler kind keeps the
    route it had (the click is still named in the log by OF_SCENE_PROBE=1), unless OF_QUEST_EOBJ_CARRIER has `handler-any` (C2) and an
    active allow-listed quest has an interaction for the object at its current step."""
    if kind != 'Quest':
        if carrier_on('handler-any'):
            qid = quest_for_object(flow, entry.get('eobjBaseId'))
            if qid is not None:
                return lambda s, step: _handler_any(flow, s, step, entry, qid)
        return route
    return lambda s, step: route_quest_eobj(flow, s, step, entry)


def quest_for_object(flow, base):
    """E27-eobj: the active allow-listed quest whose CURRENT step has a scene-map interaction for event object `base` (lowest id), or None."""
    if base is None or flow.scene_docs is None:
        return None
    for qid, act in sorted(flow.mirror.active.items()):
        if qid == 66726:
            continue  # No inferred alternate carrier for the escort objects.
        if (qid in allow_list() or encounter_entry(flow.plans, qid)) and flow.plans.get(qid) is not None and pick_interaction(flow.scene_docs, qid, act['seq'], base) is not None:
            return qid
    return None


def _server_start(flow, step, qid, target, entry, carrier, ev_type=None, arg=0):
    """E27-eobj: start quest `qid`'s event on `target` from the server (as `travel evtalk` does) and play the object's interaction through
    route_quest_eobj. An open session of the same handler is closed first (the start / finish pair stays matched)."""
    import event_flow as evf
    if qid in flow.open:
        step.notes.append('carrier %s: open handler %#x closed first' % (carrier, qid))
        flow._finish(flow.open[qid], step)
    s = evf.Session('Quest', qid, target, ev_type=evf.EV_TALK if ev_type is None else ev_type, arg=arg)
    s.ctx.update(base=None, npc=None, carrier=carrier)
    flow._start(s, step)
    try:
        route_quest_eobj(flow, s, step, entry)
    except Exception as e:   # never leave the player locked
        step.notes.append('carrier %s flow error %r: finished' % (carrier, e))
        if qid in flow.open:
            flow._finish(s, step, result=0)
    return step


def _handler_any(flow, s, step, entry, qid):
    step.notes.append('station eobj carrier C2 handler-any: Talk handler %#x (%s) on object %s instance %s -> quest %d (%s=handler-any, INFERRED '
                      'mapping): the client\'s session is finished, the quest event is started by the server'
                      % (s.handler, s.kind, entry.get('eobjBaseId'), entry.get('instanceId'), qid, CARRIER_SWITCH))
    flow._finish(s, step)
    _server_start(flow, step, qid, s.target, entry, 'handler-any')


def on_other(flow, d):
    """E27-eobj (C3 / C4), EventFlow.on_client before the safety net: a decoded 953 ActionResult / 994 Emote start whose target resolves to a
    quest event object goes to route_quest_eobj in a session of the packet's own event type and arg (so the EventFinish echoes them). The
    handler must be a quest id, or `handler-any` must be on and an active quest have an interaction for the object. Otherwise None and the
    safety net answers as before."""
    token = {'ActionResult?': '953', 'Emote?': '994'}.get(d.get('kind'))
    if token is None or not carrier_on(token) or d.get('target') is None:
        return None
    import event_flow as evf
    target, handler = d['target'], d.get('handler', 0)
    got = flow.table.resolve_target(target) or resolve_eobj(flow, target)
    if not got or got[0] != 'eobj':
        return None
    entry = dict(got[1], targetType=got[1].get('targetType', (target >> 32) & 0xFF))
    if (handler >> 16) == 1 and flow.plans.get(handler) is not None:
        qid = handler
    elif carrier_on('handler-any'):
        qid = quest_for_object(flow, entry.get('eobjBaseId'))
    else:
        qid = None
    if qid is None:
        return None
    step = evf.Step()
    ev_type = evf.ep.EVENT_TYPE.get(d['kind'].rstrip('?'), evf.EV_TALK)
    step.notes.append('station eobj carrier %s (%s=%s): %s handler %#x target %#x -> quest %d, event type %d arg %d (INFERRED carrier)'
                      % ('C3' if token == '953' else 'C4', CARRIER_SWITCH, token, d['kind'], handler, target, qid, ev_type, d.get('arg', 0)))
    if qid != handler:      # handler-any: the client's own start is answered first (start + finish, the safety-net pair), then the quest's
        if handler in flow.open:
            flow._finish(flow.open[handler], step)
        step.extend(evf.unhandled_start_step(d, flow.player_id, int(getattr(flow.table, 'territory', 0) or 0)))
    return _server_start(flow, step, qid, target, entry, token, ev_type=ev_type if qid == handler else None, arg=d.get('arg', 0) if qid == handler else 0)


def on_select(flow, p, now=None):
    """E27-eobj (C7, TEST AID, token `select`): ClientTrigger 3 {u16 3, ..., +4 object id, +8 type} selecting a quest event object of the
    current step of an active allow-listed quest starts that quest's event from the server. Nothing happens while any event is open, for an
    object that is not a quest object, or for the same object again within SELECT_REPEAT_S. Returns a Step or None."""
    import struct
    import time
    if not carrier_on('select') or len(p) < 12 or struct.unpack_from('<H', p, 0)[0] != 3:
        return None
    oid = struct.unpack_from('<I', p, 4)[0]
    if oid in (0, 0xE0000000) or flow.open:
        return None
    got = flow.table.resolve_target(oid)
    target = oid
    if not got:
        target = (1 << 32) | oid
        got = resolve_eobj(flow, target)
    if not got or got[0] != 'eobj':
        return None
    qid = quest_for_object(flow, got[1].get('eobjBaseId'))
    if qid is None:
        return None
    now = time.monotonic() if now is None else now
    last = getattr(flow, 'station_last_select', None)
    if last is not None and last[0] == oid and now - last[1] < SELECT_REPEAT_S:
        return None
    flow.station_last_select = (oid, now)
    import event_flow as evf
    step = evf.Step()
    step.notes.append('station eobj carrier C7 select (%s=select, TEST AID): CT 3 object %#x -> quest %d object %s; the quest event is started by '
                      'the server, the client sent no Talk' % (CARRIER_SWITCH, oid, qid, got[1].get('eobjBaseId')))
    return _server_start(flow, step, qid, target, dict(got[1], targetType=(target >> 32) & 0xFF), 'select')


def route_quest_eobj(flow, s, step, entry):
    """EventStart is already out (EventFlow.on_talk). Plays the object's interaction of the active quest's current step, or finishes at once.
    Filters kept from event_flow.scene_interaction: hand-over only with OF_QUEST_ALLOW_HANDOVER=1; a fade-out without fade-in is refused
    (its zone move is not in the scene data, M3); a quest-battle prompt only with OF_QUEST_BATTLE and an allow-listed quest. A non-completing
    interaction plays and sends no rules op."""
    import event_flow as evf
    qid, base, inst = s.handler, entry.get('eobjBaseId'), entry.get('instanceId')
    head = 'station eobj: quest %d object %s (%s) instance %s target type %s [%s]' % (
        qid, base, entry.get('name'), inst, entry.get('targetType', '-'), entry.get('resolvedBy', 'spawned by this front'))

    def stop(why):
        step.notes.append('%s: %s; started and finished' % (head, why))
        flow._finish(s, step)

    if qid == 66726:
        return stop('escort object uses only its own verified quest interaction')
    if flow.scene_docs is None:
        return stop('no SceneRun (needs OF_SCENES_NEW=1)')
    if flow.plans.get(qid) is None:
        return stop('quest has no plan (not installed: OF_QUEST_TRIAL)')
    handoff = getattr(flow.plans, 'arr_events', None)
    if handoff is not None and qid in handoff:
        s.ctx.update(eobj=base, eobjInstance=inst)
        return handoff.route(flow, s, step)
    batch = getattr(flow.plans, 'msq_runtime', None)
    if batch is not None and qid in batch:
        s.ctx.update(eobj=base, eobjInstance=inst)
        return batch.route(flow, s, step)
    if qid == 67128:
        routes = getattr(flow.plans, 'expansion_quests', None)
        if routes is None or qid not in routes or s.ctx.get('carrier'):
            return stop('unverified patrol interaction')
        s.ctx.update(eobj=base, eobjInstance=inst)
        return routes.route(flow, s, step)
    act = flow.mirror.active.get(qid)
    if act is None:
        return stop('quest is not active')
    seq = act['seq']
    if getattr(evf, 'qv', None) is not None and evf.qv.on() and evf.qv.pre_route(flow, s, step, qid, base, act, what='object'):
        return   # E28 quest-var-sync (OF_QUEST_VARS=1 only): an object whose own nibble is set is not credited again
    st = flow.plans.step(qid, seq)
    it = pick_interaction(flow.scene_docs, qid, seq, base)
    if st is None or it is None:
        return stop('no interaction for this object at seq %s' % seq)
    scenes = it.get('scenes', [])
    prompt = any(sc.get('startsQuestBattle') for sc in scenes)
    if (it.get('handsOverItems') or any(sc.get('handsOverItems') for sc in scenes)) and not evf.handover_allowed():
        return stop('hand-over interaction needs OF_QUEST_ALLOW_HANDOVER=1')
    if qid in FIELD_CASTS:
        s.ctx.update(quest=qid,seq=seq,eobj=base,eobjInstance=inst,base=None)
        if not field_cast_ready(flow,s):
            return stop('wrong waiting site')
        _,_,chain,action,seconds=FIELD_CASTS[qid][seq]
        if (not it.get('completesStep') or st.get('eventActionId')!=action or st.get('eventAction',{}).get('CastTime')!=seconds
                or any([p['scene'] for p in it.get(k,[])]!=chain for k in ('scenes','playPlan'))):
            return stop('waiting action or scene mismatch')
        if any((qid,n) in evf._UNVERIFIED_TERMINAL_FADE for n in chain):
            return stop('terminal FadeOut recovery OPEN; offline only')
        if qid==65618 and (scenes[0].get('fadeOutWithoutFadeIn')
                or [c.get('id') for c in scenes[0].get('cutscenes',[])]!=[619]):
            return stop('wrong scholar arrival scene')
        if qid==65605 and seq==1:  # Offline replay pairs the fade in 3 with the FadeIn in 4.
            it=dict(it,scenes=[dict(sc,fadeOutWithoutFadeIn=False) for sc in scenes])
        return cast_start(flow,s,step,it,st['type'],(seconds,action))
    if qid == 66538:
        if not encounter_entry(flow.plans,qid) or (flow.table.territory,seq,base,inst)!=(156,1,2002238,4300142):
            return stop('wrong lookout')
        # EOBJECT1 is untargetable. Use the visible waiting site for the staged observation.
        ready = int(act['vars'][0]) & 15 == 2
        scene = 4 if ready else 3
        source = [sc for row in flow.scene_docs.get(qid)['interactions'] if row['sequence']==1
                  for sc in row['scenes'] if sc['scene']==scene]
        if len(source)!=1:
            return stop('missing lookout scene')
        scenes = source
        it = dict(it, completesStep=ready, headScene=scene, scenes=scenes,
                  playPlan=[dict(scene=scene,playAfter=None,when=None)])
    if qid == 66537:
        first = RELAY_SCENES.get(base)
        if (not first or not encounter_entry(flow.plans,qid) or
                (flow.table.territory,seq,inst)!=(156,1,4300103+base-2002230)):
            return stop('wrong relay site')
        pair = [sc for row in flow.scene_docs.get(qid)['interactions']
                if row['sequence']==1 and row['actor']['id']==base for sc in row['scenes']]
        if [sc['scene'] for sc in pair]!=[first,first+1]:
            return stop('missing relay selection or reaction')
        scenes = [dict(pair[0],role='select-event-item',requiredItem=2000766),pair[1]]
        it = dict(it, completesStep=True, headScene=first, scenes=scenes, playPlan=[
            dict(scene=first,playAfter=None,when=None),dict(scene=first+1,playAfter=first,when=None)])
    if qid == 65951 and ship_trial(flow.plans.get(qid)):
        row = SHIP_PARTS.get(base)
        if (not row or (flow.table.territory,seq,inst)!=(135,2,row[0])
                or not encounter_entry(flow.plans,qid) or act['vars'][row[4]] & (15 * row[5])
                or [sc['scene'] for sc in scenes] != [row[3]] or [p['scene'] for p in it['playPlan']] != [row[3]]
                or it.get('completesStep') or prompt or it.get('handsOverItems')):
            return stop('wrong or already recovered ship part')
        # Never take the enemy detection message as evidence of item acquisition.
        s.ctx.update(quest=qid, seq=seq, shipNotice=(it,row), base=None)
        flow._rules(s, step, dict(type='quest-op', op='interact', questId=qid, seq=seq, eobj=base, instance=inst))
        return
    if qid == 66039:
        site = STONE_SITES.get(base)
        if (not site or not encounter_entry(flow.plans,qid) or (flow.table.territory,seq,inst)!=(140,1,site[0])
                or flow.plans.get(qid)['trial'].get('stoneItem')!=2000369 or prompt or it.get('handsOverItems')
                or [sc['scene'] for sc in scenes]!=[site[1]] or [p['scene'] for p in it['playPlan']]!=[site[1]]):
            return stop('wrong malachite search')
        it = dict(it, completesStep=True)
    elif qid == 65843:
        if (not encounter_entry(flow.plans,qid) or (flow.table.territory,seq,base,inst)!=(141,1,2000268,3505674)
                or act['vars'][1] >> 4 != 1 or act['vars'][0] & 15 or prompt or it.get('handsOverItems')
                or flow.plans.get(qid)['trial'].get('oreItem')!=2000212):
            return stop('wrong crevice, stage or ore')
        rows={row['headScene']:row for row in flow.scene_docs.get(qid)['interactions']
              if row['sequence']==1 and row['actor']['id']==base}
        if any(n not in rows or [sc['scene'] for sc in rows[n]['scenes']]!=[n]
               or [p['scene'] for p in rows[n]['playPlan']]!=[n] for n in (1,2)):
            return stop('missing ore selection or notice')
        it=dict(rows[1],completesStep=True,scenes=[dict(rows[1]['scenes'][0],
                                                       role='select-event-item',requiredItem=2000212)])
        s.ctx['oreNotice']=dict(rows[2],completesStep=False)
    elif qid==66255:
        if (not encounter_entry(flow.plans,qid) or (flow.table.territory,seq,base,inst)!=(152,3,2001918,4268643)
                or act.get('supplyStarted')!=1 or prompt or it.get('handsOverItems')):
            return stop('wrong supply chest or ambush not started')
        rows=[r for r in flow.scene_docs.get(qid)['interactions']
              if r['sequence']==3 and r['actor']['id']==base and r['headScene']==8]
        if len(rows)!=1 or [sc['scene'] for sc in rows[0]['scenes']]!=[8] or [p['scene'] for p in rows[0]['playPlan']]!=[8]:
            return stop('missing supply chest scene')
        # The access warning in scene 8 is conditional on UI8AL < 4. Never
        # upgrade a warning in flight if the final kill arrives while open.
        it=dict(rows[0],completesStep=(act['vars'][0]&15)==4)
    elif qid==66318:
        if (not wilred_ready(flow,base) or not encounter_entry(flow.plans,qid)
                or inst!=WILRED_CLUES[base][0] or prompt or it.get('handsOverItems')
                or [p['scene'] for p in it['playPlan']]!=[WILRED_CLUES[base][1]]
                or [p['scene'] for p in scenes]!=[WILRED_CLUES[base][1]]):
            return stop('invalid or already recovered Wilred clue')
        it=dict(it,completesStep=True)
    elif qid==69410:
        if (not (flow.plans.get(qid) or {}).get('trial') or (flow.table.territory,seq,base,inst)!=(137,5,2002841,4500970)
                or prompt or it.get('handsOverItems') or it.get('completesStep')
                or any([p['scene'] for p in it[k]]!=[10] for k in ('scenes','playPlan'))):
            return stop('wrong chase denial object')
    elif qid in LOOKOUTS:
        if (not lookout_ready(flow,qid) or (base,inst)!=LOOKOUTS[qid][:2] or prompt or it.get('handsOverItems')
                or any([p['scene'] for p in it[k]]!=[LOOKOUTS[qid][2]] for k in ('scenes','playPlan'))):
            return stop('wrong lookout or ambush in progress')
        it=dict(it,completesStep=True)  # Submit a start request only, never an enemy defeat.
    elif qid==66337:
        if (not encounter_entry(flow.plans,qid) or (flow.table.territory,seq,base,inst)!=(148,1,2001999,4273865)
                or prompt or it.get('handsOverItems') or not it.get('completesStep')
                or any([p['scene'] for p in it[k]]!=[3] for k in ('scenes','playPlan'))):
            return stop('wrong manor gate or scene')
    elif qid in (66322,66323):
        if (not floating_ready(flow,qid,base) or inst!=FLOATING[base][2] or prompt or it.get('handsOverItems')
                or any([p['scene'] for p in it[k]]!=[FLOATING[base][3]] for k in ('scenes','playPlan'))):
            return stop('wrong or already resolved floating village placement')
        it=dict(it,completesStep=True)
        if base==2001983:
            rows=[r for r in flow.scene_docs.get(qid)['interactions'] if r['sequence']==1 and r['actor']['id']==base]
            if len(rows)!=2 or any([p['scene'] for p in rows[1][k]]!=[3] for k in ('scenes','playPlan')):
                return stop('missing rock reaction')
            it['scenes']=[dict(it['scenes'][0],role='select-event-item',requiredItem=2000616)]
            s.ctx['floatingNotice']=dict(rows[1],completesStep=False)
    elif qid==66274:
        if (not survey_ready(flow,base) or not encounter_entry(flow.plans,qid)
                or inst!=SURVEY[base][0] or prompt or it.get('handsOverItems')
                or [p['scene'] for p in it['playPlan']]!=[SURVEY[base][1]]
                or [p['scene'] for p in scenes]!=[SURVEY[base][1]]):
            return stop('invalid or already investigated survey site')
        it=dict(it,completesStep=True)
    elif qid==69394:
        if (not mushroom_ready(flow,base) or not encounter_entry(flow.plans,qid)
                or inst!=MUSHROOMS[base][0] or prompt or it.get('handsOverItems')
                or [p['scene'] for p in it['playPlan']]!=[MUSHROOMS[base][1]]
                or [p['scene'] for p in scenes]!=[MUSHROOMS[base][1]]):
            return stop('wrong or already picked mushroom')
        # The mapped scene has an empty return. Only the host credits this site.
        it=dict(it,completesStep=True)
    elif qid==66292:
        if (not encounter_entry(flow.plans,qid) or (flow.table.territory,seq,base,inst)!=(145,1,2001965,4269998)
                or act['vars'][1]!=16 or prompt or it.get('handsOverItems')):
            return stop('wrong beacon site or missing ignition item')
        rows=[r for r in flow.scene_docs.get(qid)['interactions'] if r['sequence']==1 and r['actor']['id']==base]
        if len(rows)!=2 or any(r['headScene']!=n or [p['scene'] for p in r['playPlan']]!=[n]
                               or [p['scene'] for p in r['scenes']]!=[n] for n,r in enumerate(rows,2)):
            return stop('missing ignition selection or guard notice')
        it=dict(rows[0],completesStep=True,scenes=[dict(rows[0]['scenes'][0],
                role='select-event-item',requiredItem=2000604)])
        s.ctx['beaconNotice']=dict(rows[1],completesStep=False)
    elif qid==66246:
        if (not encounter_entry(flow.plans,qid) or (flow.table.territory,seq,base,inst)!=(152,2,2001902,4268415)
                or act['vars'][1]!=16 or prompt or it.get('handsOverItems')):
            return stop('wrong milkroot site or missing amber liquid')
        rows=[r for r in flow.scene_docs.get(qid)['interactions'] if r['sequence']==2 and r['actor']['id']==base]
        if len(rows)!=2 or any(r['headScene']!=n or [p['scene'] for p in r['playPlan']]!=[n]
                               or [p['scene'] for p in r['scenes']]!=[n] for n,r in enumerate(rows,3)):
            return stop('missing liquid selection or enemy notice')
        it=dict(rows[0],completesStep=True,scenes=[dict(rows[0]['scenes'][0],
                role='select-event-item',requiredItem=2000571)])
        s.ctx['milkrootNotice']=dict(rows[1],completesStep=False)
    elif qid==66158:
        if (not encounter_entry(flow.plans,qid) or flow.table.territory!=145
                or (seq,base,inst,act['vars'][1]>>4)!=(2,2001410,3975264,0)
                or [p['scene'] for p in it['playPlan']]!=[2] or [p['scene'] for p in scenes]!=[2]
                or not it['completesStep'] or prompt or it.get('handsOverItems')):
            return stop('wrong camp object, inventory or scene')
    elif qid==66156:
        expected={2:(2001657,4101645,2,1),3:(2001658,4101646,5,0)}.get(seq)
        if (not expected or not encounter_entry(flow.plans,qid) or flow.table.territory!=145
                or len(scenes)!=1 or [p['scene'] for p in it['playPlan']]!=[expected[2]]
                or (base,inst,scenes[0]['scene'],act['vars'][1]>>4)!=expected
                or not it['completesStep'] or prompt or it.get('handsOverItems')):
            return stop('wrong burial object, inventory or scene')
        if seq==2:
            it=dict(it,scenes=[dict(scenes[0],role='select-event-item',requiredItem=2000517)])
    elif qid == 65939:
        # SubSea106. Selecting the item, activating the installed cage and killing the bound
        # enemy are separate operations. Neither an empty inventory return nor a popup is credit.
        expected = {2: (2001260,3929792,2,16), 3: (2001261,3929797,9,0)}.get(seq)
        if (not expected or not encounter_entry(flow.plans, qid) or flow.table.territory != 138
                or len(scenes) != 1 or [p['scene'] for p in it.get('playPlan', [])] != [expected[2]]
                or (base,inst,scenes[0]['scene'],act['vars'][1]) != expected or act['vars'][0] & 15
                or prompt or it.get('handsOverItems')):
            return stop('wrong lighthouse site, stage, item or scene')
        if seq == 3:
            # Ask the rules host to activate this exact cage first. Scene 9 only announces a spawn.
            s.ctx.update(quest=qid, seq=seq, lighthouseNotice=dict(it, completesStep=False), base=None)
            flow._rules(s, step, dict(type='quest-op', op='interact', questId=qid, seq=seq,
                                      eobj=base, instance=inst, scene=9, result=1))
            return
        it = dict(it, completesStep=True, scenes=[dict(scenes[0],role='select-event-item',requiredItem=2000343)])
    elif qid == 66002:
        # EOBJECT0 is visible earlier but cannot be collected before Sevrin returns it.
        if (not encounter_entry(flow.plans, qid) or (flow.table.territory, seq, base, inst) != (134, 4, 2001279, 3929264)
                or [sc['scene'] for sc in scenes] != [31] or not it.get('completesStep')):
            return stop('wrong orange sack or rescue stage')
    elif qid == 69391:
        if (not encounter_entry(flow.plans,qid) or (flow.table.territory,seq,base,inst)!=(148,1,2000010,1450121)
                or [sc['scene'] for sc in scenes]!=[3] or int(act['vars'][0]) & 15):
            return stop('wrong or already collected nest')
        it = dict(it, completesStep=True)
    elif qid == 65923:
        if (not encounter_entry(flow.plans,qid) or (flow.table.territory,seq)!=(148,1)
                or (base,inst) not in ((2001016,3842564),(2001018,3875402))
                or [sc['scene'] for sc in scenes]!=[2 if base==2001016 else 3]):
            return stop('wrong cargo site')
        it = dict(it, completesStep=True)
    elif qid == 65917:
        if (not encounter_entry(flow.plans,qid) or (flow.table.territory,seq,base,inst)!=(148,1,2001006,3838947)
                or [sc['scene'] for sc in scenes]!=[1]):
            return stop('wrong raptor nest')
        # Send the interaction only. The stage advances on two distinct field defeats.
        it = dict(it, completesStep=True)
    elif qid == 65711:
        if (seq!=1 or flow.table.territory!=148 or not encounter_entry(flow.plans,qid) or
                not any(o['eobjId']==base and o['levelRow']==inst for o in st['targetEobj'])):
            return stop('wrong survey placement')
    elif qid in (66043,66064,66082):
        leg = {(66043,3):(132,128,2001666,4103568,[7,8]), (66043,7):(128,130,2001669,4103502,[29,30]),
               (66064,3):(130,128,2001667,4103454,[7,8]), (66064,7):(128,132,2001670,4103492,[29,30]),
               (66082,3):(128,132,2001668,4103500,[7,8]), (66082,7):(132,130,2001671,4103572,[29,30])}.get((qid,seq))
        if (not leg or not encounter_entry(flow.plans,qid) or st['type']!='envoy-flight' or
                it.get('pendingArrival') != dict(origin=flow.table.territory,destination=leg[1],levelRow=inst) or
                (flow.table.territory,base,inst,[x['scene'] for x in scenes])!=(leg[0],leg[2],leg[3],leg[4])):
            return stop('wrong envoy leg')
    elif qid==66047:
        if (not encounter_entry(flow.plans,qid) or st['type']!='interact-eobj' or seq!=2
                or not it.get('completesStep') or len(scenes)!=1 or scenes[0]['role']!='cutscene'
                or [p['scene'] for p in it['playPlan']]!=[scenes[0]['scene']]
                or not evf.speech_ready(flow,s,seq,base,inst,scenes[0]['scene'])):
            return stop('wrong speech site or already credited')
    elif qid == 70057:
        if (not encounter_entry(flow.plans, qid) or (flow.table.territory, seq, base, inst) != (140, 3, 2002252, 4301817)
                or s.target not in ((1 << 32) | inst, flow.table.entity_of.get(('eobj', inst)))
                or flow.mirror.level < 49 or qid in flow.mirror.completed or not act.get('vars') or act['vars'][0] & 15
                or st['type'] != 'quest-battle' or st.get('questBattleId') != 5060 or it.get('completesStep') is not False
                or [(sc['scene'], sc['role'], sc.get('requestKind')) for sc in scenes] != [(7, 'quest-battle-prompt', 11)]
                or [p['scene'] for p in it['playPlan']] != [7] or not instance_prompt(qid, st, it)):
            return stop('incorrect Archon battle site or unavailable prompt')
    elif qid == 65879:
        if (not encounter_entry(flow.plans,qid) or (flow.table.territory,seq,base,inst)!=(145,2,2001592,4092602)
                or st['type']!='quest-battle' or act['vars'][0]&15 or it.get('completesStep')
                or [(sc['scene'],sc['role']) for sc in scenes]!=[(8,'quest-battle-prompt')]
                or [p['scene'] for p in it['playPlan']]!=[8] or not instance_prompt(qid,st,it)):
            return stop('wrong Ifrit ambush site or unavailable battle')
        s.ctx['promptInstance']=inst
    elif qid == 66087:
        # The scene 8 fade is consumed only by the verified battle entry.
        if (not encounter_entry(flow.plans,qid) or (flow.table.territory,seq,base,inst)!=(141,2,2001427,3978247)
                or st['type']!='wait-at-location' or act['vars'][0] & 15 or it.get('completesStep')
                or [sc['scene'] for sc in scenes]!=[8] or [p['scene'] for p in it['playPlan']]!=[8]
                or scenes[0]['role']!='quest-battle-prompt' or not instance_prompt(qid,st,it)):
            return stop('wrong shadow site or unavailable battle')
        s.ctx['promptInstance']=inst
    elif qid == 65981:
        if (not encounter_entry(flow.plans,qid) or flow.table.territory!=148 or len(scenes)!=1 or
                (seq,base,inst,scenes[0]['scene']) not in ((1,2000953,3802075,3),(3,2001194,4202446,5)) or
                (seq==1 and not instance_prompt(qid,st,it))):
            return stop('wrong forest phase or unavailable battle')
    elif qid == 66540:
        if (not encounter_entry(flow.plans,qid) or (flow.table.territory,seq,base,inst)!=(156,2,2002329,4302067)
                or [sc.get('scene') for sc in scenes]!=[11,12] or not instance_prompt(qid,st,it)
                or scenes[0].get('role')!='select-event-item' or scenes[0].get('requiredItem')!=2000771):
            return stop('wrong patrol site or unavailable battle')
    elif qid == 66057:
        if (not encounter_entry(flow.plans,qid) or (flow.table.territory,seq,base,inst)!=(335,5,2002376,4305420)
                or [sc.get('scene') for sc in scenes]!=[35] or not instance_prompt(qid,st,it)):
            return stop('wrong tower or unavailable battle')
    elif qid == 66503:
        # Only scene 9 has a YesNoQuestBattle. The instance transition consumes its fade.
        if (not encounter_entry(flow.plans,qid) or (flow.table.territory,seq,base,inst)!=(138,3,2002189,4300218)
                or [sc.get('scene') for sc in scenes]!=[9] or not instance_prompt(qid,st,it)):
            return stop('wrong campfire or unavailable battle')
    elif qid == 66522:
        if (not encounter_entry(flow.plans,qid) or flow.table.territory!=156 or len(scenes)!=1 or
                (seq,base,inst,scenes[0]['scene']) not in ((1,2002201,4301936,3),(2,2002202,4301946,5))):
            return stop('wrong marsh site')
        # Trial: both sites and the next NPC are in 156. Scene 5 ends in a fade;
        # no destination is specified. Do not invent a zone transfer.
        it = dict(it, completesStep=True, scenes=[dict(scenes[0], fadeOutWithoutFadeIn=False)])
    elif any(sc.get('fadeOutWithoutFadeIn') for sc in scenes):
        return stop('fade-out without fade-in (zone move not in the scene data, M3) is not served')
    if prompt and battle_mode() == 'instance' and not instance_prompt(qid, st, it):
        return stop('unavailable instance prompt')
    if prompt and not (on('battle') and battle_quest(qid)):
        return stop('quest-battle prompt needs %s=prompt|aid-win and an allow-listed quest' % SWITCH['battle'])
    if qid == 66393:
        if (not encounter_entry(flow.plans, qid) or (flow.table.territory, seq, base, inst) != (139, 1, 2002086, 4293686)
                or [sc['scene'] for sc in scenes] != [2]):
            return stop('wrong Titan crystal')
    if qid == 69406:
        if (not encounter_entry(flow.plans,qid) or (flow.table.territory,seq,base,inst)!=(148,2,2002195,4300667)
                or [sc.get('scene') for sc in scenes]!=[3]):
            return stop('wrong guardian site')
        it = dict(it, completesStep=True, scenes=[dict(scenes[0], role='select-event-item', requiredItem=2003019)])
    if qid == 66492:
        target = CRYSTALS.get(seq)
        if (not target or not encounter_entry(flow.plans, qid) or flow.table.territory != 145 or
                len(scenes) != 1 or (base,inst,scenes[0]['scene']) != target[:3]):
            return stop('wrong crystal site')
        it = dict(it, completesStep=True, scenes=[dict(scenes[0], role='select-event-item', requiredItem=target[3])])
    if qid == 66476:
        if (not encounter_entry(flow.plans, qid) or flow.table.territory != 155 or len(scenes) != 1 or
                (seq,base,inst,scenes[0]['scene']) not in ((4,2002174,4297161,8),(5,2002175,4297163,14))):
            return stop('wrong evidence site')
    if qid == 66475:
        if (not encounter_entry(flow.plans, qid) or flow.table.territory != 155 or len(scenes) != 1 or
                (seq, base, inst, scenes[0]['scene']) not in ((1,2002170,4297129,3),(2,2002590,4330878,6))):
            return stop('wrong snow search')
        it = dict(it, completesStep=seq == 2 or (int(act['vars'][0]) & 15) == 3)
    if qid == 66518:
        if (not encounter_entry(flow.plans,qid) or (flow.table.territory,seq,base,inst)!=(155,2,2002265,4301773)
                or [sc['scene'] for sc in scenes]!=[4]):
            return stop('wrong cave site')
        # The object only arms the encounter. Progress waits for the three defeats.
        it = dict(it, completesStep=True)
    if qid == 66517:
        if (not encounter_entry(flow.plans, qid) or flow.table.territory != 155 or len(scenes) != 1 or
                (seq, base, inst, scenes[0]['scene']) not in FOOTPRINTS):
            return stop('wrong footprint')
    if qid == 66447:
        if (not encounter_entry(flow.plans, qid) or flow.table.territory != 155 or seq != 3 or len(scenes) != 1 or
                (base, inst, scenes[0]['scene']) not in ((2002139,4293141,10),(2002140,4293142,14),(2002141,4293143,12))):
            return stop('wrong rosary crate')
    if qid == 66425:
        if (not encounter_entry(flow.plans, qid) or flow.table.territory != 155 or seq != 1 or len(scenes) != 1 or
                (base, inst, scenes[0]['scene']) not in ((2002261,4291275,3),(2002111,4290066,5),(2002110,4290065,7))):
            return stop('wrong cargo site')
        it = dict(it, completesStep=base != 2002261 or (int(act['vars'][1]) & 15) == 3)
    if qid in BANQUET:
        if (not encounter_entry(flow.plans, qid) or len(scenes) != 1 or
                (flow.table.territory, seq, base, inst, scenes[0]['scene']) not in BANQUET[qid]):
            return stop('wrong meal or whistle site')
        it = dict(it, completesStep=True)
    if qid in (66384, 66386):
        if (not encounter_entry(flow.plans, qid) or flow.table.territory != 137 or len(scenes)!=1 or
                (qid, seq, base, inst, scenes[0]['scene']) not in (
                    (66384,1,2002059,4293291,2),(66384,1,2002060,4293292,3),
                    (66384,1,2002061,4293293,7),(66386,2,2002062,4293296,5))):
            return stop('wrong vineyard interaction')
        it = dict(it, completesStep=True)
    if qid == 69401:
        if (not encounter_entry(flow.plans, qid) or flow.table.territory != 153 or len(scenes) != 1 or
                (seq, base, inst, scenes[0]['scene']) not in ((1,2002646,4335236,3),(2,2002574,4330015,6))):
            return stop('inactive egg object')
        it = dict(it, completesStep=True)
    if qid in BAIT:
        zone, first, item, place, wait = BAIT[qid]
        if (not encounter_entry(flow.plans, qid) or flow.table.territory != zone or len(scenes) != 1 or
                (seq, base, inst, scenes[0]['scene']) not in ((first, *place, 2), (first + 1, *wait, 6))):
            return stop('wrong bait interaction')
        it = dict(it, completesStep=True)
        if seq == first:
            it['scenes'] = [dict(scenes[0], role='select-event-item', requiredItem=item)]
    if qid in SEARCH_SITES:
        if (seq != 1 or not encounter_entry(flow.plans, qid) or
                (flow.table.territory, base, inst) != SEARCH_SITES[qid] or [p['scene'] for p in it['playPlan']] != [3]):
            return stop('wrong search site')
        # Finish the search after the scenario message. The rules keep seq 1 until the last kill.
        it = dict(it, completesStep=True)
    s.ctx.update(quest=qid, seq=seq, eobj=base, eobjInstance=inst, base=None)
    step.notes.append('%s: seq %d, plan %s, completesStep %s%s' % (head, seq, [p['scene'] for p in it['playPlan']], bool(it.get('completesStep')),
                                                                 ', QUEST-BATTLE PROMPT (%s=%s)' % (SWITCH['battle'], battle_mode()) if prompt else ''))
    cast = cast_plan(flow, qid) if not prompt else None
    if cast is not None:
        return cast_start(flow, s, step, it, st['type'], cast)
    flow._scene_begin(s, step, it, {66087:'uldah-qb38',65879:'ifrit-qb45',70057:'archon-prompt'}.get(qid,st['type']))


def rewrite_rules(s, sst):
    """Called from EventFlow._scene_apply for a session started on an event object (s.ctx['eobj']). The run's completing `talk` op becomes
    `interact {questId, seq, eobj, instance}`; `battle-enter` gains eobj / instance (the host passes the prompt step with them in aid-win
    mode). Every other message is left alone."""
    out = []
    for r in sst.rules:
        if r.get('type') == 'quest-op' and r.get('op') == 'talk':
            r = dict(type='quest-op', op='interact', questId=r.get('questId'), seq=r.get('seq'), eobj=s.ctx.get('eobj'), instance=s.ctx.get('eobjInstance') or 0)
            if sst.outcome.get('selectedEventItem'):
                r['eventItem'] = sst.outcome['selectedEventItem']
        elif r.get('type') == 'quest-op' and r.get('op') == 'battle-enter':
            r = dict(r, eobj=s.ctx.get('eobj'), instance=s.ctx.get('eobjInstance') or 0)
            if sst.outcome.get('selectedEventItem'):
                r['eventItem'] = sst.outcome['selectedEventItem']
        out.append(r)
    sst.rules = out
    return sst


# ---------------------------------------------------------------- event-action cast bar (INFERRED packet, own sub-switch)
def cast_plan(flow, qid):
    """(seconds, EventAction row) or None. The row is the switch's explicit row, else the quest's EVENT_ACTION_SEARCH define, else its only
    EVENT_ACTION_* define (client-lua-static, station-trial.json). No row = no cast (never guessed). The seconds are the owner's value: the
    EventAction Time column was not read locally (OPEN)."""
    cs = cast_setting()
    if cs is None:
        return None
    secs, row = cs
    if row is None:
        acts = (allow_list().get(qid) or {}).get('eventActions') or {}
        row = acts.get('EVENT_ACTION_SEARCH') or (list(acts.values())[0] if len(acts) == 1 else None)
    return (secs, int(row)) if row else None


def cast_packet(row, start):
    import e3_exp as e3
    return ('ActorControl', None, e3.p_actor_control(CAST_CATEGORY, 1, row, CAST_START_PARAM) if start else e3.p_actor_control(CAST_CATEGORY, 0, row))


def cast_start(flow, s, step, it, mode, cast):
    """Cast bar first, the scene when it ends. The session waits in state 'cast' (EventFlow.expire only watches 'return' / 'rules'); a timer
    calls cast_finish through the attached front. Without an attached front (tests) the caller invokes cast_finish itself."""
    secs, row = cast
    step.packets.append(cast_packet(row, True))
    s.waiting = 'cast'
    s.ctx.update(stationCast=dict(it=it, mode=mode, row=row, secs=secs))
    step.notes.append('station eobj: event-action cast bar row %d for %.1f s (ActorControl category %d {1, %d, %#x}, INFERRED packet; %s)'
                      % (row, secs, CAST_CATEGORY, row, CAST_START_PARAM, CAST_SWITCH))
    front = getattr(flow, 'station_front', None)
    if front is not None:
        tm = threading.Timer(secs, _cast_timer, args=(front, flow, s))
        tm.daemon = True
        tm.start()


def cast_finish(flow, s):
    """The cast time is over: end the bar and play the object's scene. Returns the Step to apply, or None when the session is gone."""
    import event_flow as evf
    c = s.ctx.get('stationCast')
    if c is None or flow.open.get(s.handler) is not s or s.waiting != 'cast':
        return None
    s.ctx['stationCast'] = None
    step = evf.Step()
    step.packets.append(cast_packet(c['row'], False))
    try:
        if c['mode'] == 'msq-batch' or s.handler in getattr(flow.plans, 'msq_runtime', ()):
            return flow.plans.msq_runtime.cast_done(flow, s, step, c)
        if s.handler in getattr(flow.plans, 'arr_events', ()):
            return flow.plans.arr_events.cast_done(flow, s, step, c)
        if s.handler in FIELD_CASTS:
            if not field_cast_ready(flow,s):
                flow._finish(s,step,result=0)
                return step
            s.ctx['castDone']=c['row']
        flow._scene_begin(s, step, c['it'], c['mode'])
    except Exception as e:   # never leave the player locked
        step.notes.append('station eobj: flow error %r after the cast: finished' % (e,))
        if s.handler in flow.open:
            flow._finish(s, step, result=0)
    return step


def _cast_timer(front, flow, s):
    try:
        with front.lock:
            if getattr(front, 'evflow', None) is not flow:
                return
            step = cast_finish(flow, s)
            if step is not None:
                front._events_apply(step)
    except Exception as e:
        try:
            front.L('STATION cast timer error %r (ignored)' % (e,))
        except Exception:
            pass


def attach(flow, front):
    """bridge_front._events_build: remember the front so the cast timer can apply its Step. Nothing else reads it."""
    flow.station_front = front


# ---------------------------------------------------------------- emote
def emote_target(front, tgt):
    """ClientTrigger 500 +0x18 target u64 -> what the `emote` rules message names: the ENpcBase id (as a string, QuestHost.OnEmote parses it)
    of a client-placed or front-spawned NPC, else the rules id of a rules-side actor exactly as before (None when unknown).
    INFERRED: the target of an emote at a client-placed NPC is (layout instance id, type 1) like a Talk target; seen live only with no target."""
    old = front.rules_id(tgt & 0xFFFFFFFF) if tgt else None
    if isinstance(old, str) and old.startswith('placed:'):
        old = None  # This namespace requires the live placement checks below.
    try:
        flow = getattr(front, 'evflow', None)
        if flow is None or not tgt:
            return old
        got = flow.table.resolve_target(tgt) or flow.table.resolve_target((tgt & 0xFFFFFFFF) | (1 << 32))
        routes = getattr(getattr(flow, 'plans', None), 'expansion_quests', None)
        if routes is not None and 67129 in routes:
            placed = routes.emote_target(flow, tgt, got)
            if placed is not NotImplemented:
                return placed
        if (flow.mirror.active.get(69408) or {}).get('seq') == 2:
            soldiers = {1006648:4269961, 1006649:4269983, 1006650:4269984}
            base = got[1].get('enpcBaseId') if got and got[0] == 'npc' else None
            site = soldiers.get(base)
            if site is not None or str(old) in ('1006648', '1006649', '1006650'):
                if (not site or flow.table.territory != 147 or got[1].get('instanceId') != site
                        or tgt not in ((1 << 32) | site, flow.table.entity_of.get(('npc', site)))):
                    return None
                return str(base)
        # The generic resolver also accepts a base id or a truncated layout. Neither proves
        # that the player targeted the particular man at No Hope for the Unrest trial.
        if (os.environ.get('OF_UNREST')=='1' and (flow.plans.get(66979) or {}).get('trial')
                and (flow.mirror.active.get(66979) or {}).get('seq')==255
                and ((got and got[0]=='npc' and got[1].get('enpcBaseId')==1009049) or str(old)=='1009049')):
            if (flow.table.territory!=141 or not got or got[0]!='npc' or got[1].get('enpcBaseId')!=1009049
                    or got[1].get('instanceId')!=4841545
                    or tgt not in ((1<<32)|4841545,flow.table.entity_of.get(('npc',4841545)))):
                return None
        if got and got[0] == 'npc' and got[1].get('enpcBaseId'):
            front.L('STATION emote target %#x -> ENpcBase %d %s (%s=1, INFERRED target form)' % (tgt, got[1]['enpcBaseId'], got[1].get('name'), SWITCH['emote']))
            return str(got[1]['enpcBaseId'])
    except Exception as e:   # never break the client trigger path
        try:
            front.L('STATION emote target error %r (ignored)' % (e,))
        except Exception:
            pass
    return old
