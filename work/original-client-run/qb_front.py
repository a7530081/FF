"""E27 quest-battle (OF_QUEST_BATTLE=instance, default off): the front side of a solo instanced quest battle. bridge_front.py holds only
guarded one-line hooks into this module; with OF_QUEST_BATTLE unset (or any value but `instance`, or OF_DUTY != 1) every function here returns
None / False without sending, logging or changing anything that reaches a packet (test_qb_instance.py checks the hooks against qbf = None).

Flow (work/e26/specs/wp-quest-battle.md section 4):
  prompt Yes -> quest-op battle-enter -> rules accept (quest-result; the prompt's EventFinish is released by event_flow) -> rules
  `quest-battle-enter {territory, cfc, x, y, z, rot, timeLimitS, levelSync, handlerKind}` -> on_enter: the duty entry path (duty_enter_zone:
  instanced InitZone flags 0x80, CFC @6; _duty_zone_in on a timer thread) with z['_qb'] -> state_for gives a QuestBattleDirector instead of the
  InstanceContent director -> ACS 100 (acs-late: after the duty PlayerSpawn) -> CT 801 -> 834 -> FinishZoning in the battle territory:
  on_trigger does the level sync and arms the intro fallback (no commence, no BoundByDuty unless `bound`) -> client op 506 EnterTerritory:
  intro=scene1 (default) is the duty code's own answer (EventStart 15 + EventPlay scene 1; arg = territory with OF_DUTY_ENTER_ARG=1);
  on_event answers `progress` (EventStart 13 + EventPlay 60000 {0x40000}) and `none` (start + finish).
  End: rules `quest-battle-state {phase}` -> on_state (lost: DirectorVars 0xFE; won: nothing, or with `result=progress` GameProgress 60001)
  -> rules `duty-result {op leave|abandon, action return, kind quest-battle}` -> the existing return path (_director_on_result: TerminateDirector
  after the return zone) and the rules' travel arrival. Client "leave" = CT 808 with p2 0x80000000 (MEASURED-static, work/e26/ref/duty.md
  section 1) -> on_trigger -> rules `quest-battle-op {op leave, mode abandon}`.

OF_QB_WIRE (comma list, read on every call; the rules host reads the same variable for its own tokens):
  intro=scene1|progress|none   answer to the director's EnterTerritory (default scene1 = the duty code)
  cid=qb                       ACS 100 contentId = QuestBattle id (default 0xFFFF)
  bound                        hold BoundByDuty at FinishZoning (REF Kawari for duties; unmeasured for 0x8006)
  result=progress              on a win: EventStart type 13 + EventPlay 60001, EventFinish after RESULT_FINISH_S
  names=candidate, noenemies, seq=early, companions   rules-host tokens (only logged here)
Labels: MEASURED-static / REF / INFERRED / OPEN as in qb_director.py. ENGINEERING ONLY: nothing here was seen by the client.
"""
import os
import struct
import threading

try:
    import qb_director as qbd
except ImportError:   # pragma: no cover
    qbd = None

SWITCH, WIRE = 'OF_QUEST_BATTLE', 'OF_QB_WIRE'
MODE = 'instance'
TOKENS = ('intro=scene1', 'intro=progress', 'intro=none', 'cid=qb', 'bound', 'result=progress',
          'names=candidate', 'noenemies', 'seq=early', 'companions')
LEAVE_P2 = 0x80000000
PROGRESS_INTRO_PARAMS = (0x40000,)
RESULT_FINISH_S = 2.5          # implementation choice: the rules return the player QuestBattleReturnSeconds (3 s) after the result
CT_DIRECTOR_TRIGGER = 808


def on(env=None):
    """Instance mode: OF_QUEST_BATTLE=instance AND OF_DUTY=1 (every director hook of the bridge is behind OF_DUTY)."""
    env = os.environ if env is None else env
    return (env.get(SWITCH) or '').strip().lower() == MODE and env.get('OF_DUTY') == '1'


def tokens(env=None):
    env = os.environ if env is None else env
    if not on(env):
        return frozenset()
    return frozenset(t.strip().lower() for t in (env.get(WIRE) or '').split(',') if t.strip())


def intro_mode(env=None):
    tk = tokens(env)
    for m in ('none', 'progress'):
        if 'intro=' + m in tk:
            return m
    return 'scene1'


def is_qb(st):
    return qbd is not None and isinstance(st, qbd.QuestBattleDirector)


def _log(b, text):
    try:
        b.L('QB ' + text)
    except Exception:   # noqa: BLE001  a log line never stops a zone-in
        pass


# ---------------------------------------------------------------- entry
def on_enter(b, m):
    """bridge_front.r_quest_battle_enter (under the bridge lock): the rules accepted the prompt and moved the world. Zones the client with the
    duty entry path. Off (or no duty lane): the rules are told to return the character (quest-battle-op leave, mode front-off). True = handled."""
    if not on():
        return False
    try:
        bad = sorted(t for t in tokens() if t not in TOKENS)
        if bad:
            _log(b, 'unknown %s tokens ignored: %s' % (WIRE, ','.join(bad)))
        z = b.duty_enter_zone(dict(territory=m.get('territory'), cfc=m.get('cfc', 0), instance=m.get('instance', 1), x=m.get('x', 0.0), y=m.get('y', 0.0),
                                   z=m.get('z', 0.0), rot=m.get('rot', 0.0)))
        if z is None:
            _log(b, 'enter not zoned (no duty lane): the rules are asked to return the character')
            if b.link is not None:
                b.link.send(type='quest-battle-op', ctx=0, op='leave', mode='front-off')
            return True
        z['_qb'] = int(m['questBattleId'])
        z['_timeLimitS'] = int(m.get('timeLimitS') or 0)
        z['_levelSync'] = int(m.get('levelSync') or 0)
        try:
            import duty_wire as dwr
            if dwr.on('spawnid') and qbd is not None:   # pre_zone only sets it for a cfc with an InstanceContent row; a QB has none
                z['_director'] = qbd.ddr.handler_id(z['_qb'], qbd.KIND)
                _log(b, 'spawnid: PlayerSpawn +0x40 = %#x (INFERRED field)' % z['_director'])
        except ImportError:   # pragma: no cover
            pass
        _log(b, 'enter QB%d territory %s cfc %s at (%.2f, %.2f, %.2f) limit %d s sync %d enemies %s (rules %s; INFERRED zone-in = the duty path)' % (
            z['_qb'], z['territory'], z['_duty'], z['x'], z['y'], z['z'], z['_timeLimitS'], z['_levelSync'], m.get('enemies'), m.get('rule')))
        tm = threading.Timer(0.0, b._duty_zone_in, args=(z,)); tm.daemon = True; tm.start()
        return True
    except Exception as e:   # noqa: BLE001
        _log(b, 'enter failed %r: the rules are asked to return the character' % (e,))
        if getattr(b, 'link', None) is not None:
            b.link.send(type='quest-battle-op', ctx=0, op='leave', mode='front-error')
        return True


def state_for(b, z):
    """Hook in bridge_front._duty_zone_in: a QuestBattleDirector for a quest-battle zone-in (z['_qb']), else None (the duty director is built)."""
    if not z.get('_qb') or not on() or qbd is None:
        return None
    return qbd.QuestBattleDirector(z['_qb'], int(z['territory']), int(z.get('_duty') or 0), int(z.get('_timeLimitS') or 0), int(z.get('_levelSync') or 0),
                                   cid_qb='cid=qb' in tokens())


# ---------------------------------------------------------------- client triggers
def on_trigger(b, cmd, p1, p2, st):
    """Hook at the top of bridge_front._duty_client_trigger's locked block. True = consumed. Only for a QuestBattleDirector:
      FinishZoning in the battle territory: level sync, BoundByDuty only with `bound`, intro watchdog / fallback (no commence: no ACS 109)
      CT 808 p2 0x80000000: the client's leave -> rules quest-battle-op leave (other p2 values: logged only)"""
    if not is_qb(st):
        return False
    import e3_exp as e3
    if cmd == e3.TRIGGER_FINISH_ZONING:
        if int(b.a.territory) != st.territory:
            return False                      # the duty branch drops the director state (the return zone)
        if 'bound' in tokens():
            held = dict(b.__dict__.get('cond_held') or {})
            import bridge_front as bf
            for i, mask in bf.COND_BOUND_BY_DUTY:
                held[i] = held.get(i, 0) | mask
            b.cond_held = held
            b._conditions_release('quest battle: BoundByDuty held (OF_QB_WIRE bound, unmeasured for 0x8006)', hold_update=True)
        b._duty_level_sync(st)
        _log(b, 'FinishZoning in QB%d territory %d: timer Notice not sent (opcode OPEN); no DutyCommence (no effect on 0x8006); intro %s' % (
            st.qb, st.territory, intro_mode()))
        if not st.commenced and st.inited and intro_mode() == 'scene1' and os.environ.get('OF_DUTY_INTRO', '1') != '0':
            b._director_later(b.DUTY_INTRO_WATCHDOG_S, st, lambda: b._duty_intro_watchdog(st), 'intro watchdog')
            b._director_later(b.DUTY_INTRO_FALLBACK_S, st, lambda: b._duty_intro_fallback(st), 'intro fallback: no intro return in %d s' % b.DUTY_INTRO_FALLBACK_S)
        return True
    if cmd == CT_DIRECTOR_TRIGGER:
        if p2 == LEAVE_P2 and b.link is not None:
            _log(b, 'client CT 808 p1 %#x p2 %#x: leave -> rules quest-battle-op leave (MEASURED-static carrier)' % (p1, p2))
            b.link.send(type='quest-battle-op', ctx=0, op='leave', mode='abandon')
        else:
            _log(b, 'client CT 808 p1 %#x p2 %#x: not the leave value, ignored' % (p1, p2))
        return True
    return False


# ---------------------------------------------------------------- director events
def on_event(b, d, st):
    """Hook in bridge_front._duty_event after the decode: the EnterTerritory answer for intro=progress|none and the return of that scene.
    None = not consumed (intro=scene1 keeps the duty code's answer)."""
    if not is_qb(st):
        return None
    import event_packets as ep
    rosary = getattr(st, 'rosary', None)
    if rosary and d.get('kind') == 'Talk' and d.get('object_id') == rosary[0]:
        o1, s1 = ep.event_start(d['target'], d['handler'], ep.EVENT_TYPE['Talk'])
        o2, s2 = ep.event_finish(d['handler'], ep.EVENT_TYPE['Talk'])
        b.c.ipc('EventStart', s1, opcode=o1)
        b.c.ipc('EventFinish', s2, opcode=o2)
        if not st.completed and b.link is not None:
            b.link.send(type='quest-battle-op', ctx=0, op='rosary', battle=rosary[1], eobj=2002279, layout=4285063)
        return True
    mode = intro_mode()
    me = ep.game_object_id(b.player) if hasattr(ep, 'game_object_id') else b.player
    arg = b._duty_enter_arg()
    if d.get('kind') == 'EnterTerritory?' and d.get('handler') == st.handler and mode != 'scene1':
        if mode == 'none':
            o1, s1 = ep.event_start(me, st.handler, ep.EVENT_TYPE['EnterTerritory'], 0, arg)
            o2, s2 = ep.event_finish(st.handler, ep.EVENT_TYPE['EnterTerritory'], 1, arg)
            b.c.ipc('EventStart', s1, opcode=o1); b.c.ipc('EventFinish', s2, opcode=o2)
            _log(b, 'intro none: EnterTerritory %#x started and finished (arg %d)' % (st.handler, arg))
            return True
        o1, s1 = ep.event_start(me, st.handler, qbd.GAME_PROGRESS, 0, arg)
        o2, s2 = ep.event_play(me, st.handler, qbd.SCENE_START, list(PROGRESS_INTRO_PARAMS))
        b.c.ipc('EventStart', s1, opcode=o1); b.c.ipc('EventPlay', s2, opcode=o2)
        b.qb_scene = ('intro', qbd.GAME_PROGRESS, arg)
        b._scene_hold(True, 'quest battle GameProgress 60000')
        _log(b, 'intro progress: EventStart type 13 + EventPlay %d params %s (REF/static, unmeasured; arg %d)' % (qbd.SCENE_START, list(PROGRESS_INTRO_PARAMS), arg))
        return True
    sc = b.__dict__.get('qb_scene')
    if d.get('kind') in ('return', 'return_ext') and d.get('handler') == st.handler and sc is not None:
        b.qb_scene = None
        o, s = ep.event_finish(st.handler, sc[1], 1, sc[2])
        b.c.ipc('EventFinish', s, opcode=o)
        b._conditions_release('quest battle %s scene EventFinish' % sc[0])
        b._scene_hold(False, 'quest battle %s scene returned' % sc[0])
        _log(b, '%s scene returned (scene %s params %s): EventFinish type %d' % (sc[0], d.get('scene'), d.get('params'), sc[1]))
        return True
    return None


# ---------------------------------------------------------------- result
def on_state(b, m):
    """bridge_front.r_quest_battle_state (under the bridge lock): lost/timeout/stalemate -> DirectorVars 0xFE; won -> nothing, or the
    GameProgress 60001 scene with `result=progress`; abandoned -> nothing. True = handled."""
    if not on():
        return False
    st = b.__dict__.get('duty_director')
    _log(b, 'state %s outcome %s quest seq %s (director %s)' % (m.get('phase'), m.get('outcome'), m.get('questSeq'), '%#x' % st.handler if is_qb(st) else 'none'))
    if not is_qb(st):
        return True
    # A delayed terminal result must not change another battle's director.
    limsa = {24: (65950, 4), 36: (66080, 255)}
    if st.qb in limsa or m.get('questBattleId') in (24, 36) or m.get('questId') in (65950, 66080):
        expected = limsa.get(st.qb)
        if (not expected or m.get('questBattleId') != st.qb or m.get('questId') != expected[0]
                or st.completed or st.failed or m.get('phase') not in ('lost', 'won', 'abandoned')
                or (m['phase'] == 'abandoned') != (m.get('outcome') == 'abandoned')
                or (m['phase'] == 'won') != (m.get('outcome') == 'won')
                or (m['phase'] == 'won' and m.get('questSeq') != expected[1])):
            _log(b, 'ignored stale or inconsistent Limsa battle state')
            return True
        if m['phase'] == 'abandoned':
            st.failed = True  # Terminal without sending a defeat animation.
    if m.get('phase') == 'pickup':
        b._qb60_pickup(st, m)
        return True
    st.rosary = None
    if m.get('phase') == 'lost':
        b._dsend(st.fail(), 'quest battle %s: failure signal (DirectorVars 0xFE, INFERRED)' % m.get('outcome'))
    elif m.get('phase') == 'won':
        st.completed = True
        if 'result=progress' not in tokens():
            _log(b, 'won: no result scene sent (OF_QB_WIRE result=progress sends GameProgress 60001; unmeasured)')
            return True
        import event_packets as ep
        me = ep.game_object_id(b.player) if hasattr(ep, 'game_object_id') else b.player
        if b.__dict__.get('qb_scene') is not None:
            _log(b, 'won: a quest battle scene is still open, result scene skipped')
            return True
        o1, s1 = ep.event_start(me, st.handler, qbd.GAME_PROGRESS, 0, 0)
        o2, s2 = ep.event_play(me, st.handler, qbd.SCENE_WIN, [])
        b.c.ipc('EventStart', s1, opcode=o1); b.c.ipc('EventPlay', s2, opcode=o2)
        b.qb_scene = ('result', qbd.GAME_PROGRESS, 0)
        _log(b, 'won: EventStart type 13 + EventPlay %d (REF/static, unmeasured); EventFinish in %.1f s unless it returns' % (qbd.SCENE_WIN, RESULT_FINISH_S))

        def finish(st=st):
            with b.lock:
                sc = b.__dict__.get('qb_scene')
                if sc is None or sc[0] != 'result' or b.__dict__.get('duty_director') is not st:
                    return
                b.qb_scene = None
                o, s = ep.event_finish(st.handler, qbd.GAME_PROGRESS, 1, 0)
                b.c.ipc('EventFinish', s, opcode=o)
                b._conditions_release('quest battle result scene fallback EventFinish')
                _log(b, 'result scene fallback: EventFinish after %.1f s' % RESULT_FINISH_S)
        tm = threading.Timer(RESULT_FINISH_S, finish); tm.daemon = True; tm.start()
    return True
