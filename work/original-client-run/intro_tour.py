"""E26-intro: the seven 冒險者入門 quests (66104 / 66105 / 66106, 65621 / 65659 / 65660, 65644) behind ONE switch, OF_QUEST_INTRO=1.

Default off. With the switch unset every function here returns at once and event_flow.py behaves exactly as without this module
(test_intro_tour.py compares both). ENGINEERING CHECK ONLY: nothing here was accepted by the client.

What the switch serves (table: data/original-client/quests/intro-tour.json, built by work/e26/tools/build_intro_tour.py):
  accept     scene 0 (QuestOffer) -> on [1] the accept scene (50, Limsa 1) -> quest-op accept. The rules answer (UpdateQuest, EventFinish)
             goes out before the opening exit's zone change (rules host Program.cs OpeningExitOnAccept), so no scene plays across it.
  seq 1      three ToDos, any order, each with its own nibble (MEASURED-static, the quest's IsAcceptEvent):
               aetheryte  aetheryte-op attune -> the two aetheryte scenes -> quest-op intro-todo {kind: aetheryte}
               guild      the guild scene -> intro-todo {kind: guild}
               merchant   the NpcTrade scene; first return value 1 = handed over (INFERRED) -> follow-up scene -> intro-todo {kind: merchant}
             the rules host moves the quest to seq 255 only when all three nibbles are set
  seq 255    not handled here: the existing report path of event_flow.py runs unchanged

Labels: scene numbers of Gridania and the accept scene of Ul'dah are MEASURED-static (defines); the other scene numbers, the scene
order, every scene flag (0) and the NpcTrade answer shape are INFERRED. OPEN (work/e26/live/intro.md): which handler the client sends
for the aetheryte at seq 1 (both are served: the quest handler plays the scenes, an Aetheryte handler credits and opens the menu),
the NpcTrade answer carrier (a yield is logged and never answered, M2; E26-fix: the session is then released by a timer, see on_yield), and whether a scene whose last fade is a FadeOut gives the screen back (M3).

No import-time side effects: the table is read on first use and only while the switch is on.
"""
import json
import os
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SWITCH = 'OF_QUEST_INTRO'
FADE_FLAGS = 'OF_QUEST_INTRO_FADE_FLAGS'     # optional int: EventPlay flags for the scenes of lastFadeIsFadeOut played here (default 0, INFERRED)
# TEST AID (labelled, default off, only with the main switch): OF_QUEST_INTRO_TRADE_AID=1 counts a trade scene that returned without a
# hand-over as handed over, so a live session is not stuck at the merchant when the client cannot offer the event item (OPEN: only the
# item counter is sent, no key-item container packet). Never part of acceptance play.
TRADE_AID = 'OF_QUEST_INTRO_TRADE_AID'
# E26-fix: seconds a merchant trade session is kept open after a YIELD arrived instead of a scene return (optional float, read per call).
# The yield is not answered (M2: carrier unmeasured), so without this the event would stay open until relog.
YIELD_RELEASE = 'OF_QUEST_INTRO_YIELD_RELEASE_S'
YIELD_RELEASE_DEFAULT_S = 30.0
TABLE_PATH = os.path.join(HERE, '..', '..', 'data', 'original-client', 'quests', 'intro-tour.json')
MODE = 'intro'

# the quest switches both ends print once at start (rules host: src/Reimagined.Runs/IntroTour.cs QuestSwitches.Names, same order)
QUEST_SWITCHES = ('OF_QUEST_INTRO', 'OF_OPENING', 'OF_SCENES_NEW', 'OF_QUEST_ALLOW_HANDOVER', 'OF_QUEST_CUTSCENE_FLAGS', 'OF_QUEST_TEST_AID',
                  'OF_QUEST_LOCK_INTERIM', 'OF_QUEST_EXP_V0', 'OF_NO_QUESTS', 'OF_EVENTS',
                  # E28 quest-var-sync (quest_vars.SWITCHES, same order)
                  'OF_QUEST_VARS', 'OF_QUEST_VARS_COMPLETE', 'OF_QUEST_VARS_SEED', 'OF_QUEST_VARS_ADVANCE', 'OF_QUEST_VARS_RETALK',
                  # E28 qb-entry-ct9003 (qb_prompt.SWITCH / WIRE)
                  'OF_QB_PROMPT', 'OF_QB_PROMPT_WIRE')
UI8 = ['UI8AL', 'UI8AH', 'UI8BL', 'UI8BH', 'UI8CL', 'UI8CH', 'UI8DL', 'UI8DH', 'UI8EL', 'UI8EH', 'UI8FL', 'UI8FH']   # = event_flow.UI8_VARS

_cache = {}      # path -> ({quest id: row}, {"qid:scene": flags}) ; data only, the switch itself is read on every call


def enabled(env=None):
    return (os.environ if env is None else env).get(SWITCH) == '1'


def switch_line(env=None):
    """One line for the start of the log; the rules host prints the same text, so a stale host build shows as a missing or different line."""
    env = os.environ if env is None else env
    return 'QUEST switches: ' + ' '.join('%s=%s' % (k, env[k] if env.get(k) not in (None, '') else '-') for k in QUEST_SWITCHES)


def table(path=None):
    """{quest id: row} of the data file; {} when the switch is off (the file is not even opened) or the file is missing / unreadable."""
    if not enabled():
        return {}
    return _load(path)[0]


def _load(path=None):
    path = path or TABLE_PATH
    if path not in _cache:
        try:
            with open(path, encoding='utf-8') as f:
                doc = json.load(f)
            _cache[path] = ({int(q['questId']): q for q in doc['quests']}, {str(k): int(v) for k, v in (doc.get('sceneFlags') or {}).items()})
        except (OSError, ValueError, KeyError, TypeError):
            _cache[path] = ({}, {})
    return _cache[path]


def nibble(vars6, counter):
    """The 4-bit counter `counter` (e.g. 'UI8BL') of the six quest variable bytes of QuestMirror.active[q]['vars'] (low nibble first)."""
    i = UI8.index(counter)
    return (int(vars6[i // 2]) >> (4 * (i % 2))) & 0xF


def install(plans, log=None):
    """Called by EventFlow.__init__. With the switch on, the table quests of `plans` become offerable IN MEMORY: 'attune' leaves their
    capabilities and seq 1 loses scenesBlocked (this module plays seq 1). event_flow.SUPPORTED_CAPABILITIES and playable.json are not
    changed. Idempotent. Returns the quest ids served."""
    if not enabled():
        return []
    served = []
    plans.intro_rows = dict(table())
    acn = plans.get(65645)
    if acn and isinstance(acn.get('trial'), dict) and acn['trial'].get('introTourRow'):
        plans.intro_rows[65645] = acn['trial']['introTourRow']
    for qid in plans.intro_rows:
        q = plans.get(qid)
        if q is None:
            continue
        q['capabilities'] = [c for c in (q.get('capabilities') or []) if c != 'attune']
        for st in q['steps']:
            if st['seq'] == 1:
                st.pop('scenesBlocked', None)
        served.append(qid)
    plans.intro_quests = set(served)
    if log is not None and not getattr(plans, 'intro_logged', False):
        plans.intro_logged = True
        log('intro: %s=1 serves %d quests through intro_tour (attune lifted in memory only): %s; %s=%s %s=%s; code only, never run live'
            % (SWITCH, len(served), ','.join(str(x) for x in sorted(served)),
               FADE_FLAGS, os.environ.get(FADE_FLAGS) or '-', TRADE_AID, os.environ.get(TRADE_AID) or '-'))
    return served


def _row(flow, qid):
    if not enabled() or qid not in getattr(flow.plans, 'intro_quests', ()):
        return None
    return flow.plans.intro_rows.get(qid)


def _flags(row, scene, role=None):
    f = _load()[1].get('%d:%d' % (row['questId'], scene))
    if f is not None:
        return f
    v = os.environ.get(FADE_FLAGS)
    if v and scene in row.get('lastFadeIsFadeOut', ()):
        try:
            return int(v, 0)
        except ValueError:
            return 0
    # E27 talk stage (OF_QUEST_SCENE_FLAGS=3 or 4, default off): offer / guild-talk scenes that are plain dialogue in the TC scene doc get
    # OF_QUEST_TALK_FLAGS (default 0x800 HIDE_UI, INFERRED). Scenes of lastFadeIsFadeOut stay with OF_QUEST_INTRO_FADE_FLAGS (above, or 0).
    t = _talk_flags(row, scene, role)
    if t is not None:
        return t
    return 0


def _talk_flags(row, scene, role):
    if os.environ.get('OF_QUEST_SCENE_FLAGS', '').strip() not in ('3', '4'):
        return None                           # off: scene_flag_table is not even imported
    try:
        import scene_flag_table as sft
    except ImportError:
        return None
    return sft.talk_flag_intro(row['questId'], scene, role, row.get('lastFadeIsFadeOut', ()))


def _scene(row, scene, role):
    return dict(scene=scene, flags=_flags(row, scene, role), params=[], role=role)


def _is_aetheryte_target(flow, s, row):
    """The 766 target is the quest's aetheryte: a spawned aetheryte entity, the layout instance of a client-placed one (type 1 object id =
    instance id, as MEASURED for ENpcs and for shard 34 in docs/original-client-play.md) or, as a fallback, the Aetheryte row id itself."""
    a = row['aetheryte']
    oid = int(s.target) & 0xFFFFFFFF
    sp = flow.table.spawned.get(oid)
    if sp is not None:
        return sp[0] == 'aetheryte' and sp[1].get('aetheryteId') == a['aetheryteId']
    if any(x.get('instanceId') == oid and x.get('aetheryteId') == a['aetheryteId'] for x in flow.table.doc.get('aetherytes', [])):
        return True
    return oid in (a['instanceId'], a['aetheryteId'])


def route(flow, s, step, qid, base, act):
    """Hook of EventFlow._route_Quest (after the plan / completed checks). True = this module took the session."""
    row = _row(flow, qid)
    if row is None:
        return False
    sc = row['scenes']
    if act is None:
        import event_flow as evf
        if not evf._available(flow.plans, flow.mirror, qid):
            return False                      # the existing "not available" answer
        s.ctx.update(mode=MODE, quest=qid, intro=dict(kind='accept', row=row))
        s.scenes = [_scene(row, sc['offer'], 'offer')]
        step.notes.append('intro: quest %d offer scene %d (accept scene %d follows on [1])' % (qid, sc['offer'], sc['accept']))
        flow._play_next(s, step)
        return True
    if act['seq'] != 1:
        return False                          # 255: the existing report path
    v = act['vars']
    if base is None and _is_aetheryte_target(flow, s, row):
        a = row['aetheryte']
        if nibble(v, a['counter']):
            step.notes.append('intro: quest %d aetheryte %d already credited (%s): finished' % (qid, a['aetheryteId'], a['counter']))
            flow._finish(s, step)
            return True
        s.ctx.update(mode=MODE, quest=qid, aetheryte=a['aetheryteId'], intro=dict(kind='aetheryte', row=row, phase='attune'))
        step.notes.append('intro: quest %d aetheryte %d on the quest handler (target %#x): attune, scenes %s, then credit %s'
                          % (qid, a['aetheryteId'], s.target, sc['aetheryte'], a['counter']))
        flow._rules(s, step, dict(type='aetheryte-op', op='attune', id=a['aetheryteId']))
        return True
    for kind in ('guild', 'merchant'):
        t = row[kind]
        if base != t['enpcBaseId']:
            continue
        if nibble(v, t['counter']):
            step.notes.append('intro: quest %d %s NPC %d already credited (%s): finished' % (qid, kind, base, t['counter']))
            flow._finish(s, step)
            return True
        s.ctx.update(mode=MODE, quest=qid, intro=dict(kind=kind, row=row))
        if kind == 'guild':
            s.scenes = [_scene(row, x, 'talk') for x in sc['guild']]
        else:
            s.scenes = [_scene(row, sc['trade'], 'trade')]
        step.notes.append('intro: quest %d %s NPC %d (%s): scenes %s' % (qid, kind, base, t['name'], [x['scene'] for x in s.scenes]))
        flow._play_next(s, step)
        return True
    if base == row['issuer']['enpcBaseId']:
        step.notes.append('intro: quest %d seq 1 at its issuer %d (opening territory; the Lua has a scene for it, not served): finished' % (qid, base))
        flow._finish(s, step)
        return True
    return False


def route_aetheryte(flow, s, step, aid):
    """Hook of EventFlow._route_Aetheryte: the client sent the Aetheryte handler (0x5000x) instead of the quest handler. When a table quest
    waits for this aetheryte the ToDo is credited (attune + intro-todo), then the normal menu opens; the quest's two scenes are skipped."""
    if not enabled():
        return False
    for qid in sorted(getattr(flow.plans, 'intro_quests', ())):
        row, act = _row(flow, qid), flow.mirror.active.get(qid)
        if row is None or act is None or act['seq'] != 1 or row['aetheryte']['aetheryteId'] != aid or nibble(act['vars'], row['aetheryte']['counter']):
            continue
        s.ctx.update(mode=MODE, quest=qid, intro=dict(kind='aetheryte-menu', row=row, phase='attune'))
        step.notes.append('intro: aetheryte %d on its own handler %#x while quest %d waits for it: credit %s, quest scenes skipped, then the menu'
                          % (aid, s.handler, qid, row['aetheryte']['counter']))
        flow._rules(s, step, dict(type='aetheryte-op', op='attune', id=aid))
        return True
    return False


def _todo(flow, s, step, kind):
    st = s.ctx['intro']
    row = st['row']
    st['phase'] = 'todo'
    msg = dict(type='quest-op', op='intro-todo', questId=row['questId'], kind='aetheryte' if kind == 'aetheryte-menu' else kind,
               npc=0 if kind.startswith('aetheryte') else row[kind]['enpcBaseId'],
               aetheryte=row['aetheryte']['aetheryteId'] if kind.startswith('aetheryte') else 0)
    flow._rules(s, step, msg)


def on_return(flow, s, step, cur, params):
    """Hook of EventFlow._on_return for a session in intro mode. `params` already lost the two-value quest tail (on_scene_return)."""
    st = s.ctx['intro']
    row, kind, role = st['row'], st['kind'], cur.get('role')
    qid = row['questId']
    if role == 'offer':
        if params and params[0] == 1:
            s.scenes = [_scene(row, row['scenes']['accept'], 'accept')]
            flow._play_next(s, step)
            return
        step.notes.append('intro: quest %d offer declined (return %s)' % (qid, params))
        flow._finish(s, step)
    elif role == 'accept':
        flow._rules(s, step, dict(type='quest-op', op='accept', questId=qid, npc=s.ctx.get('base')))
    elif role == 'trade':
        st.pop('yield_at', None)             # E26-fix: the scene did return, the yield release timer is not needed
        # INFERRED: the scene returns the NpcTrade result first (Ul'dah / Limsa [1], Gridania [1, a, b, c]); anything else = not handed over
        ok = bool(params) and params[0] == 1
        step.notes.append('intro: quest %d NpcTrade scene %s returned %s on the scene-return carrier: %s (M2: carrier and shape unmeasured)'
                          % (qid, cur['scene'], params, 'handed over' if ok else 'not handed over'))
        if not ok and os.environ.get(TRADE_AID) == '1':
            ok = True
            step.notes.append('intro: TEST AID %s=1: quest %d trade counted as handed over although the scene returned %s' % (TRADE_AID, qid, params))
        nxt = row['scenes']['tradeOk'] if ok else row['scenes']['tradeCancel']
        st['traded'] = ok
        s.scenes = [_scene(row, x, 'after' if ok else 'cancel') for x in nxt]
        if s.scenes:
            flow._play_next(s, step)
        elif ok:
            _todo(flow, s, step, kind)
        else:
            flow._finish(s, step)
    elif s.scenes:
        flow._play_next(s, step)
    elif role == 'cancel':
        flow._finish(s, step)
    elif role in ('talk', 'after', 'aetheryte'):
        _todo(flow, s, step, kind)
    else:
        step.notes.append('intro: unexpected return role %r: finished' % (role,))
        flow._finish(s, step, result=0)


def matches_reply(flow, s, msg):
    """Check journal replies before any mutation. The link may survive a scene or zone change."""
    if not enabled():
        return True
    state = s.ctx.get('intro') if s and s.ctx.get('mode') == MODE else None
    if not state:
        ids = getattr(flow.plans, 'intro_quests', ())
        entry = msg.get('entry')
        return not (msg.get('op') in ('accept', 'intro-todo') and
                    (msg.get('questId') in ids or (isinstance(entry, dict) and entry.get('quest') in ids)))
    row, kind = state['row'], state['kind']
    qid = row['questId']
    op = 'accept' if kind == 'accept' else 'intro-todo'
    if (type(msg.get('ctx')) is not int or s.waiting != 'rules' or msg['ctx'] != s.pending_ctx
            or msg.get('op') != op or msg.get('questId') != qid or type(msg.get('accepted')) is not bool
            or (op == 'intro-todo' and state.get('phase') != 'todo')):
        return False
    if not msg['accepted']:
        return True
    e, slot = msg.get('entry'), msg.get('slot')
    if (type(slot) is not int or not 0 <= slot < 30 or not isinstance(e, dict) or e.get('quest') != qid
            or type(e.get('slot')) is not int or e['slot'] != slot or type(e.get('seq')) is not int
            or qid in flow.mirror.completed or msg.get('cleared') or msg.get('completeFlag') or msg.get('updated')):
        return False
    values = e.get('vars')
    if not isinstance(values, list) or len(values) != 6 or any(type(v) is not int or not 0 <= v <= 255 for v in values):
        return False
    active = flow.mirror.active.get(qid)
    if op == 'accept':
        return (active is None and e['seq'] == 1 and
                all(other['slot'] != slot for other in flow.mirror.active.values()))
    if active is None or active['slot'] != slot or active['seq'] != 1:
        return False
    target = 'aetheryte' if kind == 'aetheryte-menu' else kind
    wanted = {key: int(key == target or nibble(active['vars'], row[key]['counter']) > 0)
              for key in ('aetheryte', 'guild', 'merchant')}
    if all(wanted.values()):
        return e['seq'] == 255 and not any(values)
    wanted['item'] = 1 - wanted['merchant']
    return e['seq'] == 1 and all(nibble(values, row[k]['counter']) == count for k, count in wanted.items())


def on_rules(flow, s, step, msg):
    """Exclusive branch of EventFlow.on_rules for a session in intro mode (quest-result: UpdateQuest was already added by the caller)."""
    st = s.ctx['intro']
    row, kind, t = st['row'], st['kind'], msg.get('type')
    qid = row['questId']
    if t == 'aetheryte-result' and st.get('phase') == 'attune':
        aid = row['aetheryte']['aetheryteId']
        if not msg.get('accepted', True):
            step.notes.append('intro: attune %d refused: %s' % (aid, msg.get('reason')))
            flow._finish(s, step, result=0)
            return
        flow.mirror.attuned.add(aid)
        if msg.get('newlyAttuned'):
            flow.learn_teleport(s, step, aid)
        if kind == 'aetheryte-menu':
            _todo(flow, s, step, kind)
            return
        st['phase'] = 'scenes'
        s.scenes = [_scene(row, x, 'aetheryte') for x in row['scenes']['aetheryte']]
        if s.scenes:
            flow._play_next(s, step)
        else:
            _todo(flow, s, step, kind)
        return
    if t == 'quest-result':
        if not msg.get('accepted'):
            step.notes.append('intro: quest %s %s refused: %s' % (msg.get('questId'), msg.get('op', ''), msg.get('reason')))
        elif kind != 'accept':
            e = msg.get('entry') or {}
            step.notes.append('intro: quest %d %s credited; seq %s vars %s' % (qid, kind, e.get('seq'), e.get('vars')))
        if kind == 'aetheryte-menu':
            s.ctx['mode'] = None             # from here on a plain Aetheryte session (menu returns go to _aetheryte_return)
            flow._aetheryte_menu(s, step)
            return
        flow._finish(s, step)
        return
    step.notes.append('intro: unexpected rules message %s in phase %s: finished' % (t, st.get('phase')))
    flow._finish(s, step, result=0)


def on_yield(flow, s, step, scene, yield_id, params):
    """Hook of EventFlow.on_yield for a session in intro mode. A yield during the NpcTrade scene would be the trade window's answer
    carrier (M2, unmeasured): it is logged with everything it carries and nothing is sent back, so the measurement can be read from
    the log. The session keeps waiting for a scene return.

    E26-fix, only for the merchant's NpcTrade scene (kind merchant, current role trade), because nothing else would ever close it:
      OF_QUEST_INTRO_TRADE_AID=1   the yield is counted as the hand-over: the merchant ToDo is credited and the event finishes on the rules
                                   answer. The follow-up scenes are NOT played (the trade scene never returned; INFERRED choice).
      otherwise                    a release timer starts (first yield only); expire() finishes the session with result 0 when no scene
                                   return came in time, so the player is not held in the event until relog."""
    st = s.ctx.get('intro') or {}
    step.notes.append('intro: YIELD handler %#x scene %s yield id %s params %s during %s scene (cur %s): logged only, no answer sent (M2 unmeasured)'
                      % (s.handler, scene, yield_id, list(params), st.get('kind'), (s.cur or {}).get('scene')))
    if st.get('kind') == 'merchant' and (s.cur or {}).get('role') == 'trade' and s.waiting == 'return':
        qid = st['row']['questId']
        if os.environ.get(TRADE_AID) == '1':
            st.pop('yield_at', None)
            st['traded'] = True
            step.notes.append('intro: TEST AID %s=1: quest %d trade YIELD (id %s params %s) counted as handed over; follow-up scenes skipped, '
                              'crediting the merchant ToDo (M2 outcome: yield carrier)' % (TRADE_AID, qid, yield_id, list(params)))
            _todo(flow, s, step, st['kind'])
        elif st.get('yield_at') is None:
            st['yield_at'] = time.monotonic()
            step.intro_release_s = yield_release_s()     # read by bridge_front._events_apply, which arms the timer that calls EventFlow.expire
            step.notes.append('intro: quest %d trade YIELD without a scene return: the event is released (result 0) after %.0f s unless the return arrives '
                              '(%s; set %s=1 to count the yield as the hand-over) (M2 outcome: yield carrier)' % (qid, yield_release_s(), YIELD_RELEASE, TRADE_AID))
    return step


def yield_release_s(env=None):
    """Seconds before a yielded trade session is released; read on every call. Unset, empty, unreadable or negative = the default."""
    try:
        v = float((os.environ if env is None else env).get(YIELD_RELEASE) or YIELD_RELEASE_DEFAULT_S)
    except ValueError:
        return YIELD_RELEASE_DEFAULT_S
    return v if v >= 0 else YIELD_RELEASE_DEFAULT_S


def expire(flow, step, now):
    """E26-fix hook of EventFlow.expire (called only while the switch is on): finish (result 0) every intro trade session whose release
    timer (on_yield) ran out. Nothing is credited: the merchant can be talked to again."""
    if not enabled():
        return
    limit = yield_release_s()
    for s in list(flow.open.values()):
        st = s.ctx.get('intro') if s.ctx.get('mode') == MODE else None
        if not st or st.get('yield_at') is None or s.waiting != 'return' or now - st['yield_at'] <= limit:
            continue
        st.pop('yield_at', None)
        step.notes.append('intro: quest %d trade session handler %#x released %.1f s after its YIELD (no scene return, nothing credited; '
                          'M2 outcome: yield carrier without return)' % (st['row']['questId'], s.handler, limit))
        flow._finish(s, step, result=0)
