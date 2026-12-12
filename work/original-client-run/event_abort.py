"""E28 event-abort-cleanup (OF_EVENT_ABORT, default off; spec work/e28/specs/event-abort-cleanup.md): never leave the client holding an event
the front has dropped.

Why (MEASURED-live, work/e28/live3.md items 4 and L5): a zone change threw the EventFlow away without an EventFinish; the client interrupted
the scene itself after the new InitZone, sent a return with status 0x38 that the new flow ignored, never sent FinishZoning (rules HOLD) and
stayed "occupied in event". EventStart (target low dword, type byte 0) + EventPlay scene 1 -> client return status 0x39 -> EventFinish
result 0 + Conditions 792 released it (F59742-F59753).

OF_EVENT_ABORT = comma list (read on every call; unset, empty or 0 = off, every hook returns at once and the wire is unchanged):
  late | late=once   answer a stale return (handler in the abort registry, no open session) with EventFinish echo result 0 + 792 (INFERRED)
  late-any           also a non-zero return with no session and no record (echo type 1, arg 0; weaker, INFERRED)
  pre                zone change: finish every open session (children first, result 0) + one 792 before PrepareZoning (INFERRED + REFERENCE)
  reopen | reopen=all  after FinishZoning: the L5 recovery for every record still `dropped` (all: also finished-pre without a return)
  retry=<s>          no FinishZoning <s> s after a zone change that left records open: their EventFinish echo once more (default 10)
  death              player death: finish every open session + 792 after the fall packets (INFERRED)
  prompt=<s>         quest-battle prompt watchdog after an unanswered CT 9003 (default 15; prompt=0 off); prompt-noct=<s> without a CT (60)
  cmd                chat `unstick` / control `event unstick`: finish all + the L5 recovery (sequence MEASURED-live)
OF_EVENT_ABORT_REOPEN_TARGET=orig keeps the original target type byte in the recovery; OF_EVENT_ABORT_REOPEN_SCENE=<n> (default 1).

Ownership with qb_prompt.py (E28 build-2): qbp.before_zone runs first in zone_change and unlocks the prompt sessions it owns (they leave
flow.open), so zone_out only sees what is still open; the prompt watchdog never fires on a session whose ctx['qbPrompt'] phase is
checking / replied / unlocking (qbp's 600 s limit owns the Yes/No window).

Hooks (bridge_front.py, one guarded line each): zone_out (zone_change, lock held), stale_return (_events_client top, takes the lock),
after_finish_zoning (FinishZoning branch, takes the lock), on_death (_apply_death, lock held), ct9003 (CT path, takes the lock), after_apply
(_events_apply end, lock held), tick (_events_expire / own timers, lock held), unstick (chat / control, takes the lock), on_close.
Labels as in the spec. ENGINEERING ONLY: nothing here was seen by the client.
"""
import os
import struct
import threading
import time

SWITCH = 'OF_EVENT_ABORT'
REOPEN_TARGET = 'OF_EVENT_ABORT_REOPEN_TARGET'
REOPEN_SCENE = 'OF_EVENT_ABORT_REOPEN_SCENE'
CAPABILITY = 'event-abort-cleanup'
CT_QB = 0x232B                  # CT 9003 (MEASURED-live F54781)
MAX_RECORDS = 8                 # spec 3.2
MAX_AGE_S = 300.0               # spec 3.2
REOPEN_WAIT_S = 3.0             # spec 3.3
DEFAULT_RETRY_S = 10.0
DEFAULT_PROMPT_S = 15.0
DEFAULT_PROMPT_NOCT_S = 60.0
RECOVERY_SCENE = 1              # MEASURED-live F59744
TIMERS = True                   # tests set False and drive tick() with their own clock
CLOCK = time.monotonic
QBP_OWNED = ('checking', 'replied', 'unlocking')


# ---------------------------------------------------------------- switches
def on(env=None):
    """Unset, empty or 0 = off (the rules host EventAbort.On reads the same rule)."""
    v = ((os.environ if env is None else env).get(SWITCH) or '').strip()
    return v not in ('', '0')


def _num(v, default):
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def tokens(env=None):
    """The parsed switch: dict with late (None|'every'|'once'), late_any, pre, reopen (None|'dropped'|'all'), retry, death, prompt,
    prompt_noct (seconds or None), cmd, _unknown (sorted words not understood)."""
    env = os.environ if env is None else env
    t = dict(late=None, late_any=False, pre=False, reopen=None, retry=None, death=False, prompt=None, prompt_noct=None, cmd=False, _unknown=[])
    if not on(env):
        return t
    bad = []
    for w in (env.get(SWITCH) or '').split(','):
        w = w.strip().lower()
        if not w or w == '1':
            continue
        k, eq, v = w.partition('=')
        if k == 'late' and (not eq or v in ('every', 'once')):
            t['late'] = v or 'every'
        elif k == 'late-any' and not eq:
            t['late_any'] = True
        elif k == 'pre' and not eq:
            t['pre'] = True
        elif k == 'reopen' and (not eq or v in ('all', 'dropped')):
            t['reopen'] = v or 'dropped'
        elif k == 'retry':
            s = _num(v, DEFAULT_RETRY_S) if eq else DEFAULT_RETRY_S
            t['retry'] = s if s > 0 else None
        elif k == 'death' and not eq:
            t['death'] = True
        elif k == 'prompt':
            s = _num(v, DEFAULT_PROMPT_S) if eq else DEFAULT_PROMPT_S
            t['prompt'] = s if s > 0 else None
        elif k == 'prompt-noct':
            s = _num(v, DEFAULT_PROMPT_NOCT_S) if eq else DEFAULT_PROMPT_NOCT_S
            t['prompt_noct'] = s if s > 0 else None
        elif k == 'cmd' and not eq:
            t['cmd'] = True
        else:
            bad.append(w)
    if t['prompt'] is not None and t['prompt_noct'] is None and not any(x.strip().lower().startswith('prompt-noct') for x in (env.get(SWITCH) or '').split(',')):
        t['prompt_noct'] = DEFAULT_PROMPT_NOCT_S
    t['_unknown'] = sorted(bad)
    return t


def capability_on(env=None):
    return on(env)


def describe(env=None):
    t = tokens(env)
    parts = [k for k in ('pre', 'death', 'cmd') if t[k]]
    if t['late']:
        parts.append('late' if t['late'] == 'every' else 'late=once')
    if t['late_any']:
        parts.append('late-any')
    if t['reopen']:
        parts.append('reopen' if t['reopen'] == 'dropped' else 'reopen=all')
    if t['retry']:
        parts.append('retry=%g' % t['retry'])
    if t['prompt']:
        parts.append('prompt=%g' % t['prompt'])
    if t['prompt_noct']:
        parts.append('prompt-noct=%g' % t['prompt_noct'])
    return 'event abort on (%s): %s%s; INFERRED except the L5 recovery sequence, never run live' % (
        SWITCH, ','.join(sorted(parts)) or '(no token)', '' if not t['_unknown'] else '; unknown words ignored: ' + ','.join(t['_unknown']))


# ---------------------------------------------------------------- helpers
def _log(b, text):
    try:
        b.L('EVENTS abort ' + text)
    except Exception:   # noqa: BLE001  a log line never stops the event path
        pass


def _arm(b, delay):
    if not TIMERS:
        return
    tm = threading.Timer(max(0.0, delay) + 0.05, _timer, args=(b,))
    tm.daemon = True
    tm.start()


def _timer(b):
    try:
        with b.lock:
            tick(b)
    except Exception as e:   # noqa: BLE001
        _log(b, 'timer error %r (ignored)' % (e,))


def registry(b):
    return b.__dict__.setdefault('event_aborts', [])


def _prune(b, now=None):
    now = CLOCK() if now is None else now
    reg = registry(b)
    reg[:] = [r for r in reg if now - r['t'] <= MAX_AGE_S][-MAX_RECORDS:]
    return reg


def _scene_of(s):
    run = s.ctx.get('run')
    if run is not None and not getattr(run, 'done', True) and run.cur is not None:
        return run, run.cur, run.by_scene.get(run.cur) or {}
    if getattr(s, 'cur', None):
        return None, s.cur.get('scene'), {}
    return run, None, {}


def _quest_of(s):
    q = s.ctx.get('quest')
    if q is None and s.ctx.get('run') is not None:
        q = getattr(s.ctx['run'], 'q', None)
    return q


def is_prompt(s):
    _, _, sd = _scene_of(s)
    return bool(sd.get('startsQuestBattle') or sd.get('role') == 'quest-battle-prompt')


def _is_cutscene(s):
    _, _, sd = _scene_of(s)
    return bool(sd.get('isCutscene'))


def _record(b, s, reason, state, now=None):
    run, scene, sd = _scene_of(s)
    rec = dict(handler=s.handler, kind=s.kind, target=s.target, ev_type=s.ev_type, arg=s.arg, questId=_quest_of(s), scene=scene,
               cutscene=bool(sd.get('isCutscene')), qbPrompt=bool(sd.get('startsQuestBattle') or sd.get('role') == 'quest-battle-prompt'),
               reason=reason, state=state, territoryFrom=int(getattr(getattr(b, 'a', None), 'territory', 0) or 0),
               t=CLOCK() if now is None else now, returns=[])
    _prune(b, rec['t'])
    reg = registry(b)
    reg.append(rec)
    del reg[:-MAX_RECORDS]
    return rec


def _rules(b, reason, rec=None, status=None, handler=None):
    link = getattr(b, 'link', None)
    if link is None:
        return
    link.send(type='event-abort', reason=reason, handler=int(rec['handler'] if rec else (handler or 0)), questId=rec.get('questId') if rec else None,
              scene=rec.get('scene') if rec else None, status=status, territory=int(getattr(getattr(b, 'a', None), 'territory', 0) or 0))


def _release(b, why):
    """Conditions 792 now, or at the next FinishZoning while the client is loading (792 overwrites BetweenAreas)."""
    if getattr(b, 'zoning', False) or not getattr(b, 'in_world', True):
        b.eab_cond_pending = why
        _log(b, 'Conditions 792 deferred until FinishZoning (%s)' % why)
        return
    if hasattr(b, '_conditions_release'):
        b._conditions_release(why)


def _finish_packet(b, rec, why):
    import event_packets as ep
    o, p = ep.event_finish(rec['handler'], rec['ev_type'], 0, rec['arg'])
    b.c.ipc('EventFinish', p, opcode=o)
    _log(b, 'EventFinish handler %#x type %d result 0 arg %d (%s)' % (rec['handler'], rec['ev_type'], rec['arg'], why))


def _abort_open(b, reason, state):
    """Finish every open session of the current flow through _events_apply (so the 792 follows when nothing stays open). Records each one."""
    flow = getattr(b, 'evflow', None)
    if flow is None or not flow.open:
        return []
    snap = list(flow.open.values())
    pre = {s.handler: _scene_of(s) for s in snap}
    step, done = flow.abort_all(0)
    recs = []
    for s in done:
        rec = _record(b, s, reason, state)
        run, scene, sd = pre.get(s.handler, (None, None, {}))
        rec.update(scene=scene, cutscene=bool(sd.get('isCutscene')), qbPrompt=bool(sd.get('startsQuestBattle') or sd.get('role') == 'quest-battle-prompt'))
        recs.append(rec)
    step.notes.append('abort %s: finished %s (result 0, echo type/arg; children first)' % (reason, ['%#x' % s.handler for s in done]))
    b._events_apply(step)
    return recs


# ---------------------------------------------------------------- zone change
def zone_out(b, m=None):
    """bridge_front.zone_change, lock held, before zoning=True (after qbp.before_zone, the ACS 700 block and travel_cast_cancel)."""
    if not on():
        return
    t = tokens()
    flow = getattr(b, 'evflow', None)
    to = (m or {}).get('territory')
    if flow is not None and flow.open:
        if t['pre']:
            recs = _abort_open(b, 'zone', 'finished-pre')
            for rec in recs:
                _rules(b, 'zone', rec)
            _log(b, 'pre: %d open event(s) finished before the zone change -> %s: %s' % (len(recs), to, ['%#x' % r['handler'] for r in recs]))
        else:
            recs = [_record(b, s, 'dropped-zone', 'dropped') for s in list(flow.open.values())]
            _log(b, 'zone change -> %s drops %d open event(s) %s without EventFinish (pre off); late/reopen/retry answer them later' % (
                to, len(recs), ['%#x' % r['handler'] for r in recs]))
    # qb_prompt (before_zone, run first) already sent its unlock EventFinish for the prompt sessions it owns; they are recorded finished-pre
    # without a packet so `late` answers the client's post-InitZone return (live3 E4 was exactly such a stele prompt) and `retry` covers them;
    # `reopen` (dropped only) never repeats qb_prompt's own recipe. A second EventFinish after qb_prompt's is INFERRED harmless (spec 8).
    known = {r['handler'] for r in registry(b) if r['state'] != 'closed'}
    for ent in b.__dict__.get('qbp_unlock') or ():
        if ent.get('phase') == 'finish' and str(ent.get('why', '')).startswith('zone change') and ent['handler'] not in known:
            rec = dict(handler=ent['handler'], kind='Quest', target=ent['target'], ev_type=ent['ev_type'], arg=ent['arg'], questId=None, scene=None,
                       cutscene=False, qbPrompt=True, reason='zone', state='finished-pre', territoryFrom=int(getattr(getattr(b, 'a', None), 'territory', 0) or 0),
                       t=CLOCK(), returns=[], owner='qb_prompt')
            _prune(b, rec['t'])
            registry(b).append(rec)
            del registry(b)[:-MAX_RECORDS]
            known.add(ent['handler'])
            _log(b, 'zone change -> %s: prompt %#x closed by qb_prompt recorded finished-pre (late/retry cover its return)' % (to, ent['handler']))
    left = [r for r in _prune(b) if r['state'] in ('dropped', 'finished-pre')]
    if left:
        b.eab_zone = dict(t=CLOCK(), retried=False, territory=to)
        if t['retry']:
            _arm(b, t['retry'])
    else:
        b.eab_zone = None


def after_finish_zoning(b):
    """bridge_front FinishZoning branch (lock NOT held): the deferred 792, death records closed, the reopen recovery."""
    if not on():
        return
    with b.lock:
        t = tokens()
        b.eab_zone = None
        why = b.__dict__.pop('eab_cond_pending', None)
        if why is not None and hasattr(b, '_conditions_release'):
            b._conditions_release('%s (deferred to FinishZoning)' % why)
        for rec in _prune(b):
            if rec['state'] == 'finished-death':
                rec['state'] = 'closed'
                _log(b, 'death record %#x closed at FinishZoning' % rec['handler'])
        if not t['reopen']:
            return
        for rec in list(registry(b)):
            if rec['state'] == 'dropped' or (t['reopen'] == 'all' and rec['state'] == 'finished-pre' and not rec['returns']):
                reopen(b, rec, 'after FinishZoning (%s)' % rec['state'])
                _rules(b, 'reopen', rec)


# ---------------------------------------------------------------- recovery (MEASURED-live L5 sequence)
def reopen(b, rec, why):
    """EventStart (target low dword with type byte 0, or the original with OF_EVENT_ABORT_REOPEN_TARGET=orig) + EventPlay scene
    OF_EVENT_ABORT_REOPEN_SCENE (default 1, flags 0, no params); the next return (any status) or REOPEN_WAIT_S closes it."""
    import event_packets as ep
    target = rec['target'] if (os.environ.get(REOPEN_TARGET) or '').strip().lower() == 'orig' else (rec['target'] & 0xFFFFFFFF)
    scene = int(_num(os.environ.get(REOPEN_SCENE), RECOVERY_SCENE))
    o1, p1 = ep.event_start(target, rec['handler'], rec['ev_type'], 0, rec['arg'])
    o2, p2 = ep.event_play(target, rec['handler'], scene, (), 0)
    b.c.ipc('EventStart', p1, opcode=o1)
    b.c.ipc('EventPlay', p2, opcode=o2)
    rec.update(state='reopen-sent', t_reopen=CLOCK(), reopenScene=scene)
    _log(b, 'reopen handler %#x target %#x scene %d (%s; MEASURED-live L5 sequence, trigger INFERRED)' % (rec['handler'], target, scene, why))
    _arm(b, REOPEN_WAIT_S)


def _close_reopen(b, rec, why):
    _finish_packet(b, rec, why)
    _release(b, 'event abort reopen')
    rec['state'] = 'closed'


# ---------------------------------------------------------------- client returns
def stale_return(b, op, p):
    """bridge_front._events_client top (lock NOT held). True = consumed: a return for a handler with no open session that the registry
    knows (late / reopen), or with late-any any non-zero one. Every other packet: False, unchanged path."""
    if not on():
        return False
    try:
        import event_packets as ep
        d = ep.decode_client(op, p)
    except Exception:   # noqa: BLE001
        return False
    if not d or d.get('kind') not in ('return', 'return_ext'):
        return False
    with b.lock:
        t = tokens()
        h = d['handler']
        status = d.get('status', 0)
        flow = getattr(b, 'evflow', None)
        if flow is not None and flow.open.get(h) is not None:
            return False
        rec = next((r for r in reversed(_prune(b)) if r['handler'] == h), None)
        if rec is not None and rec['state'] == 'reopen-sent':
            rec['returns'].append(status)
            _log(b, 'reopen return handler %#x scene %s status %#x' % (h, d.get('scene'), status))
            _close_reopen(b, rec, 'reopen return status %#x' % status)
            return True
        if rec is not None and t['late']:
            if t['late'] == 'once' and rec['state'] != 'dropped':
                return False
            rec['returns'].append(status)
            was = rec['state']
            _finish_packet(b, rec, 'late return scene %s status %#x, record %s' % (d.get('scene'), status, was))
            _release(b, 'event abort late')
            rec['state'] = 'closed'
            _log(b, 'late handler %#x status %#x (%s -> finished-late -> closed)' % (h, status, was))
            _rules(b, 'late', rec, status=status)
            return True
        if rec is None and t['late_any'] and status:
            tmp = dict(handler=h, ev_type=1, arg=0, questId=None, scene=d.get('scene'))
            _finish_packet(b, tmp, 'late-any: return status %#x with no session and no record (echo type 1 arg 0, INFERRED)' % status)
            _release(b, 'event abort late-any')
            _rules(b, 'late', tmp, status=status)
            return True
        return False


# ---------------------------------------------------------------- death
def on_death(b):
    """bridge_front._apply_death player branch (lock held), after the fall packets."""
    if not on() or not tokens()['death']:
        return
    recs = _abort_open(b, 'death', 'finished-death')
    for rec in recs:
        _rules(b, 'death', rec)
    if recs:
        _log(b, 'death: %d open event(s) finished: %s' % (len(recs), ['%#x' % r['handler'] for r in recs]))


# ---------------------------------------------------------------- quest-battle prompt watchdog
def _prompt_arm(b, s, limit, why, ct):
    w = b.__dict__.setdefault('eab_prompt', {})
    run, scene, _ = _scene_of(s)
    cur = w.get(s.handler)
    if cur is not None and cur['session'] is s and cur['scene'] == scene and (cur['ct'] or not ct):
        return
    w[s.handler] = dict(session=s, scene=scene, t0=CLOCK(), limit=limit, ct=ct, why=why)
    _log(b, 'prompt watchdog armed for %#x scene %s: %g s (%s)' % (s.handler, scene, limit, why))
    _arm(b, limit)


def after_apply(b, step):
    """bridge_front._events_apply end (lock held): remember the last EventStart on the wire; arm prompt-noct for a prompt scene."""
    if not on():
        return
    for name, _op, payload in getattr(step, 'packets', ()):
        if name == 'EventStart' and len(payload) >= 0x14:
            tgt, h, ev, _fl, arg = struct.unpack_from('<QIBBxxI', payload, 0)
            b.eab_last_start = (tgt, h, ev, arg)
    t = tokens()
    flow = getattr(b, 'evflow', None)
    if t['prompt_noct'] is None or flow is None:
        return
    for s in list(flow.open.values()):
        if s.waiting == 'return' and is_prompt(s) and not _is_cutscene(s):
            _prompt_arm(b, s, t['prompt_noct'], 'prompt scene waiting without CT 9003', False)


def ct9003(b, p):
    """bridge_front CT path (lock NOT held), before the qb_prompt hook; never consumes the packet."""
    if not on() or len(p) < 2 or struct.unpack_from('<H', p, 0)[0] != CT_QB:
        return
    t = tokens()
    if t['prompt'] is None:
        return
    with b.lock:
        flow = getattr(b, 'evflow', None)
        for s in list(flow.open.values()) if flow is not None else ():
            if is_prompt(s) and not _is_cutscene(s):
                _prompt_arm(b, s, t['prompt'], 'CT 9003', True)


def _prompt_tick(b, now):
    w = b.__dict__.get('eab_prompt') or {}
    flow = getattr(b, 'evflow', None)
    for h, e in list(w.items()):
        s = e['session']
        run, scene, _ = _scene_of(s)
        if flow is None or flow.open.get(h) is not s or scene != e['scene'] or not is_prompt(s):
            w.pop(h, None)
            continue
        phase = (s.ctx.get('qbPrompt') or {}).get('phase')
        if phase in QBP_OWNED:
            w.pop(h, None)
            _log(b, 'prompt watchdog for %#x dropped: qb_prompt owns the prompt (phase %s)' % (h, phase))
            continue
        if _is_cutscene(s) or now - e['t0'] < e['limit']:
            continue
        w.pop(h, None)
        import event_flow as evf
        step = evf.Step()
        rec = _record(b, s, 'prompt-timeout', 'closed', now)
        flow._finish(s, step, result=0)
        step.notes.append('abort prompt-timeout: handler %#x scene %s after %g s (%s); the quest stays at its step' % (h, scene, e['limit'], e['why']))
        b._events_apply(step)
        _rules(b, 'prompt-timeout', rec)


# ---------------------------------------------------------------- timers
def tick(b, now=None):
    """Lock held: retry, reopen wait, prompt watchdog. Called by _events_expire (outside its in-world guard) and by this module's timers."""
    if not on():
        return
    now = CLOCK() if now is None else now
    t = tokens()
    z = b.__dict__.get('eab_zone')
    if z and t['retry'] and not z['retried'] and now - z['t'] >= t['retry']:
        z['retried'] = True
        for rec in _prune(b, now):
            if rec['state'] in ('dropped', 'finished-pre'):
                _finish_packet(b, rec, 'retry: no FinishZoning %g s after the zone change (no EventStart while loading)' % t['retry'])
                _rules(b, 'zone', rec)
    for rec in list(registry(b)):
        if rec['state'] == 'reopen-sent' and now - rec.get('t_reopen', now) >= REOPEN_WAIT_S:
            if getattr(b, 'zoning', False) or not getattr(b, 'in_world', True):
                _arm(b, REOPEN_WAIT_S)
                continue
            _log(b, 'reopen: no return, finished anyway (handler %#x)' % rec['handler'])
            _close_reopen(b, rec, 'reopen: no return in %g s' % REOPEN_WAIT_S)
    if getattr(b, 'in_world', True) and not getattr(b, 'zoning', False):
        _prompt_tick(b, now)


# ---------------------------------------------------------------- command
def cmd_on():
    return on() and tokens()['cmd']


def unstick(b, why):
    """Chat `unstick` / control `event unstick` (lock NOT held): finish every open session, then the L5 recovery for the newest record
    (or the last EventStart sent when the registry is empty)."""
    if not cmd_on():
        return False
    with b.lock:
        if getattr(b, 'zoning', False) or not getattr(b, 'in_world', True):
            _log(b, 'unstick refused while zoning (send it again after the load) (%s)' % why)
            return True
        recs = _abort_open(b, 'command', 'closed')
        rec = next((r for r in reversed(_prune(b))), None)
        if rec is None and b.__dict__.get('eab_last_start'):
            tgt, h, ev, arg = b.eab_last_start
            rec = dict(handler=h, kind=None, target=tgt, ev_type=ev, arg=arg, questId=None, scene=None, cutscene=False, qbPrompt=False,
                       reason='command', state='closed', territoryFrom=int(getattr(b.a, 'territory', 0) or 0), t=CLOCK(), returns=[])
            registry(b).append(rec)
        if rec is None:
            _log(b, 'unstick (%s): no record and no EventStart sent on this connection: nothing to recover' % why)
            return True
        _log(b, 'unstick (%s): %d open finished; recovery for %#x' % (why, len(recs), rec['handler']))
        reopen(b, rec, 'unstick (%s)' % why)
        _rules(b, 'command', rec)
        return True


def on_close(b):
    b.__dict__.pop('event_aborts', None)
    b.__dict__.pop('eab_prompt', None)
    b.__dict__.pop('eab_zone', None)
    b.__dict__.pop('eab_cond_pending', None)
