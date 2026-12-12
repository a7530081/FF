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
  OF_QUEST_EVENT_ENEMIES=1   K1 event enemies. The spawn and the credit are the rules host's (same variable there); the front only waives the
                             capability for allow-listed quests. The monsters arrive on the ordinary enemy lane (`spawn` messages).
  OF_QUEST_EMOTE=1           ClientTrigger 500 (emote) at a client-placed NPC names the NPC by its ENpcBase id for the rules (QuestHost.OnEmote).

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

SWITCH = {'eobj': 'OF_QUEST_EOBJ', 'battle': 'OF_QUEST_BATTLE', 'event-enemies': 'OF_QUEST_EVENT_ENEMIES', 'emote': 'OF_QUEST_EMOTE'}
CAST_SWITCH = 'OF_QUEST_EOBJ_CAST'
SPAWN_SWITCH, SPAWN_HANDLER = 'OF_QUEST_EOBJ_SPAWN', 'OF_QUEST_EOBJ_SPAWN_HANDLER'
ALL_SWITCHES = tuple(SWITCH.values()) + (CAST_SWITCH, SPAWN_SWITCH, SPAWN_HANDLER)
BATTLE_MODES = ('prompt', 'aid-win')
# closed capability string (quest data) -> token above
CAP_TOKEN = {'eobj-interact': 'eobj', 'quest-battle': 'battle', 'event-enemies': 'event-enemies', 'emote': 'emote'}
CAP_SWITCH = {c: SWITCH[t] for c, t in CAP_TOKEN.items()}

# INFERRED (REFERENCE Sapphire master EventAction.cpp; not measured on TC 7.3): ActorControl category and the third start parameter
CAST_CATEGORY = 3
CAST_START_PARAM = 0x4000004E
CAST_MAX_S = 30.0

_list_cache = {}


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


def describe():
    parts = ['%s=%s' % (SWITCH[t], os.environ.get(SWITCH[t])) for t in SWITCH if on(t)]
    if on('eobj') and cast_setting():
        parts.append('%s=%s' % (CAST_SWITCH, os.environ.get(CAST_SWITCH)))
    if eobj_spawn_on():
        parts.append('%s=1' % SPAWN_SWITCH + (' %s=0' % SPAWN_HANDLER if os.environ.get(SPAWN_HANDLER) == '0' else ''))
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
    for qid, entry in sorted(allow_list(path).items()):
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
      2. a target EObj of the CURRENT step of an active quest whose definition names that Level row (objects that are in no table)."""
    oid, typ = target & 0xFFFFFFFF, (target >> 32) & 0xFF
    for o in flow.table.doc.get('eobjs', []):
        if o.get('instanceId') == oid:
            return ('eobj', dict(o, targetType=typ, resolvedBy='placement table'))
    for qid, act in sorted(flow.mirror.active.items()):
        st = flow.plans.step(qid, act['seq']) if flow.plans.get(qid) is not None else None
        for e in (st or {}).get('targetEobj', []):
            if e.get('levelRow') == oid:
                return ('eobj', dict(eobjBaseId=e['eobjId'], name=e.get('name'), instanceId=oid, position=e.get('position'), questUses=[],
                                     targetType=typ, resolvedBy='quest %d seq %d targetEobj Level row' % (qid, act['seq'])))
    return None


def spawn_objects(front):
    """OF_QUEST_EOBJ=1 + OF_QUEST_EOBJ_SPAWN=1 (bridge_front._events_spawn): 786 ObjectSpawn for the event objects of the current step of
    every active allow-listed quest placed in this territory and not spawned yet. INFERRED values: byte 2 = 0 (REFERENCE Kawari: the byte
    is not_targetable; work/e26/ref/eobj-area.md 3b), event id = the quest id (OF_QUEST_EOBJ_SPAWN_HANDLER=0 sends 0, the value that made the
    duty exit window appear, E25). Spawn index and entity id come from the same pools as every other actor of this connection. A spawned
    object is registered in the placement table, so its click (entity id target) takes the event-object route. Not despawned (gap)."""
    try:
        flow = getattr(front, 'evflow', None)
        if flow is None or not eobj_spawn_on() or not getattr(front, 'in_world', False) or getattr(front, 'zoning', False):
            return 0
        import event_packets as ep
        import e3_exp as e3
        table, terr, done = flow.table, int(front.a.territory), 0
        rows = {o['instanceId']: o for o in table.doc.get('eobjs', [])}
        for qid, act in sorted(flow.mirror.active.items()):
            entry = allow_list().get(qid)
            if entry is None or flow.plans.get(qid) is None:
                continue
            for o in entry.get('eventObjects', []):
                if o['seq'] != act['seq']:
                    continue
                for p in o['placements']:
                    inst = p['instanceId']
                    row = rows.get(inst)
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
    route it had (the click is still named in the log by OF_SCENE_PROBE=1)."""
    if kind != 'Quest':
        return route
    return lambda s, step: route_quest_eobj(flow, s, step, entry)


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

    if flow.scene_docs is None:
        return stop('no SceneRun (needs OF_SCENES_NEW=1)')
    if flow.plans.get(qid) is None:
        return stop('quest has no plan (not installed: OF_QUEST_TRIAL)')
    act = flow.mirror.active.get(qid)
    if act is None:
        return stop('quest is not active')
    seq = act['seq']
    st = flow.plans.step(qid, seq)
    it = pick_interaction(flow.scene_docs, qid, seq, base)
    if st is None or it is None:
        return stop('no interaction for this object at seq %s' % seq)
    scenes = it.get('scenes', [])
    prompt = any(sc.get('startsQuestBattle') for sc in scenes)
    if (it.get('handsOverItems') or any(sc.get('handsOverItems') for sc in scenes)) and not evf.handover_allowed():
        return stop('hand-over interaction needs OF_QUEST_ALLOW_HANDOVER=1')
    if any(sc.get('fadeOutWithoutFadeIn') for sc in scenes):
        return stop('fade-out without fade-in (zone move not in the scene data, M3) is not served')
    if prompt and not (on('battle') and qid in allow_list()):
        return stop('quest-battle prompt needs %s=prompt|aid-win and an allow-listed quest' % SWITCH['battle'])
    s.ctx.update(quest=qid, seq=seq, eobj=base, eobjInstance=inst, base=None)
    step.notes.append('%s: seq %d, plan %s, completesStep %s%s' % (head, seq, [p['scene'] for p in it['playPlan']], bool(it.get('completesStep')),
                                                                 ', QUEST-BATTLE PROMPT (%s=%s)' % (SWITCH['battle'], battle_mode()) if prompt else ''))
    cast = cast_plan(flow, qid) if not prompt else None
    if cast is not None:
        return cast_start(flow, s, step, it, st['type'], cast)
    flow._scene_begin(s, step, it, st['type'])


def rewrite_rules(s, sst):
    """Called from EventFlow._scene_apply for a session started on an event object (s.ctx['eobj']). The run's completing `talk` op becomes
    `interact {questId, seq, eobj, instance}`; `battle-enter` gains eobj / instance (the host passes the prompt step with them in aid-win
    mode). Every other message is left alone."""
    out = []
    for r in sst.rules:
        if r.get('type') == 'quest-op' and r.get('op') == 'talk':
            r = dict(type='quest-op', op='interact', questId=r.get('questId'), seq=r.get('seq'), eobj=s.ctx.get('eobj'), instance=s.ctx.get('eobjInstance') or 0)
        elif r.get('type') == 'quest-op' and r.get('op') == 'battle-enter':
            r = dict(r, eobj=s.ctx.get('eobj'), instance=s.ctx.get('eobjInstance') or 0)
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
    try:
        flow = getattr(front, 'evflow', None)
        if flow is None or not tgt:
            return old
        got = flow.table.resolve_target(tgt) or flow.table.resolve_target((tgt & 0xFFFFFFFF) | (1 << 32))
        if got and got[0] == 'npc' and got[1].get('enpcBaseId'):
            front.L('STATION emote target %#x -> ENpcBase %d %s (%s=1, INFERRED target form)' % (tgt, got[1]['enpcBaseId'], got[1].get('name'), SWITCH['emote']))
            return str(got[1]['enpcBaseId'])
    except Exception as e:   # never break the client trigger path
        try:
            front.L('STATION emote target error %r (ignored)' % (e,))
        except Exception:
            pass
    return old
