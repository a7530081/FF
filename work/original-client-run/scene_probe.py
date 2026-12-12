"""E26-testplay: controlled scene test-play (TEST AID, switch OF_SCENE_PROBE=1, default off).

Lets the owner play any scene of any event handler on purpose and records exactly what the client answers, so scene order, scene flags
and return values of a quest interaction can be MEASURED before the quest is offered. The verb `scenetest` is recognised only by this
module; bridge_front.py reaches it from three guarded lines (chat /say, control file, client packet tap), each of which tests on() first,
and command()/tap() test it again. With the switch off the verb does not exist: a chat line is dropped like any unknown chat line and a
control-file line goes to the rules host as an unknown command, exactly as before this module. (The older control-file aids
`travel evscene/evtalk/evopen/evreturn/evfinish` are a separate, pre-existing path and are not changed.)

Commands (chat `/say scenetest ...` or a control-file line `scenetest ...`):
  scenetest play <handler|questId> <scene[,scene...]> [flags=<f[,f...]>] [target=<ENpcBase|0xGameObjectId|player>] [type=<evtype>] [hold]
        EventStart + EventPlay of the first scene; each client EventReturn plays the next one; one EventFinish closes it. Refused while any
        event is open. `flags`: one value for every scene or one per scene (free integers, e.g. 0, 0x2, 0xc01, 0xc02, 0x2000; the value sent
        is always logged). `target`: an ENpcBase id is resolved to the client's own layout instance (instanceId | 1 << 32, MEASURED E19).
        `hold` pauses the rules world while the probe is open (rules `scene on` / `scene off`).
  scenetest journal <questId> <seq> [slot]     UpdateQuest 718, PACKET ONLY (default slot 29): the client's journal shows the quest at that
        sequence, the rules host knows nothing about it. Relog (or `journal clear`) removes it. Refused when the quest is really active.
  scenetest journal clear [slot]
  scenetest goto <x> <y> <z> [rot]             ActorSetPos in the current territory (same packet as `travel setpos`).
  scenetest finish [all]                       close the open probe events (all: every open event) and release the hold.
  scenetest status

The probe never sends a rules op: a probed offer / reward scene changes nothing on the rules host (session kind TESTAID).
Logging: with the switch on, EVERY client event start, return and yield is logged as one `SCENEPROBE <kind> ...` line with the raw params
(before the quest tail is stripped), whether or not a probe is open. Log only; the packet is never consumed or changed.
ENGINEERING CHECK ONLY. A probe shows what the client does with a server-chosen scene; it cannot prove which scene the official server
chose. Values are INFERRED until seen live (work/e26/live/testplay.md).
"""
import os
import time

SWITCH = 'OF_SCENE_PROBE'
VERB = 'scenetest'
JOURNAL_SLOT = 29
_RETURN_KINDS = ('return', 'return_ext', 'yield', 'string_yield', 'string_yield_ext')


def on():
    """Read from the environment on every call (never cached)."""
    return os.environ.get(SWITCH) == '1'


def _evf():
    import event_flow
    return event_flow


def _probes(front):
    flow = getattr(front, 'evflow', None)
    return [s for s in flow.open.values() if s.ctx.get('probe')] if flow is not None else []


def _release_hold(front, why):
    if front.__dict__.get('scene_probe_hold'):
        front.scene_probe_hold = False
        front._scene_hold(False, 'scenetest %s' % why)


def _int(x):
    return int(x, 0)


def _target(front, word):
    """-> (game object id, description) or (None, reason)."""
    player = getattr(front, 'player', 0) or 0
    if word in (None, '', 'player'):
        return player, 'player'
    try:
        v = _int(word)
    except ValueError:
        return None, 'target %r is not a number' % word
    if v >= (1 << 32) or word.lower().startswith('0x'):      # a hex value is a game object id (entity id or instance | 1 << 32), never a base id
        return v, 'game object id as given'
    inst = front.evflow.table.by_base.get(v)
    if not inst:
        return None, 'ENpcBase %d is not placed in this territory (use target=0x1<instance id> or target=player)' % v
    e = inst[0] if isinstance(inst, list) else inst
    return (1 << 32) | int(e['instanceId']), 'ENpcBase %d %s layout instance %d' % (v, e.get('name'), int(e['instanceId']))


def command(front, text, why=''):
    """One `scenetest ...` line. Returns True when the line was handled (always, while the switch is on)."""
    if not on():
        return False
    w = text.strip().split()
    if not w or w[0].lower().lstrip('!/') != VERB:
        return False
    L = front.L
    sub = w[1].lower() if len(w) > 1 else 'status'
    try:
        with front.lock:
            if sub == 'play':
                _play(front, w[2:], why)
            elif sub == 'journal':
                _journal(front, w[2:])
            elif sub == 'goto':
                _goto(front, w[2:])
            elif sub == 'finish':
                _finish(front, len(w) > 2 and w[2].lower() == 'all')
            elif sub == 'status':
                _status(front)
            else:
                L('SCENEPROBE unknown sub-command %r (play | journal | goto | finish | status)' % sub)
    except Exception as e:      # a test aid must never take the connection down
        L('SCENEPROBE error %r in %r' % (e, text))
    return True


def _play(front, args, why):
    L = front.L
    flow = getattr(front, 'evflow', None)
    if flow is None or not getattr(front, 'in_world', False) or getattr(front, 'zoning', False):
        L('SCENEPROBE play refused: no event flow for this territory (or zoning)'); return
    if flow.open:
        L('SCENEPROBE play refused: an event is open (%s); `scenetest finish` first' % ', '.join('%#x' % h for h in flow.open)); return
    pos = [a for a in args if '=' not in a and a.lower() != 'hold']
    opts = dict(a.lower().split('=', 1) for a in args if '=' in a)
    hold = any(a.lower() == 'hold' for a in args)
    if len(pos) < 2:
        L('SCENEPROBE usage: scenetest play <handler|questId> <scene[,scene...]> [flags=..] [target=..] [type=..] [hold]'); return
    try:
        handler = _int(pos[0])
        scenes = [_int(x) for x in pos[1].split(',') if x != '']
        flags = [_int(x) for x in opts.get('flags', '0').split(',') if x != '']
        evf = _evf()
        ev_type = _int(opts['type']) if 'type' in opts else evf.EV_TALK
    except ValueError as e:
        L('SCENEPROBE play refused: %s' % e); return
    if not scenes or not flags or len(flags) not in (1, len(scenes)):
        L('SCENEPROBE play refused: give one flags value or one per scene (scenes %s, flags %s)' % (scenes, flags)); return
    if len(flags) == 1:
        flags = flags * len(scenes)
    target, how = _target(front, opts.get('target'))
    if target is None:
        L('SCENEPROBE play refused: %s' % how); return
    s = evf.Session('TESTAID', handler, target, ev_type=ev_type, probe=True)
    s.ctx.update(probe_t0=time.monotonic(), probe_plan=list(zip(scenes, flags)))
    step = evf.Step()
    flow._start(s, step)
    s.scenes = [dict(scene=sc, flags=fl, params=[]) for sc, fl in zip(scenes, flags)]
    flow._play_next(s, step)
    L('SCENEPROBE play handler %#x (%d) scenes %s flags %s target %#x (%s) type %d%s [%s] TEST AID: no rules op is sent for a probed scene'
      % (handler, handler, scenes, ['%#x' % f for f in flags], target, how, ev_type, ' hold' if hold else '', why))
    if hold:
        front.scene_probe_hold = True
        front._scene_hold(True, 'scenetest')
    front._events_apply(step)


def _journal(front, args):
    L = front.L
    evf = _evf()
    ep = evf.ep
    if args and args[0].lower() == 'clear':
        slot = _int(args[1]) if len(args) > 1 else JOURNAL_SLOT
        mirror = getattr(front, 'evmirror', None)
        if mirror is not None and any(e['slot'] == slot for e in mirror.active.values()):
            L('SCENEPROBE journal clear refused: slot %d holds a real quest of the rules host' % slot); return
        op, payload = ep.update_quest(slot, bytes(16))
        front.c.ipc('UpdateQuest', payload, opcode=op)
        front.__dict__.setdefault('scene_probe_journal', {}).pop(slot, None)
        L('SCENEPROBE journal clear slot %d (718, packet only)' % slot); return
    if len(args) < 2:
        L('SCENEPROBE usage: scenetest journal <questId> <seq> [slot] | scenetest journal clear [slot]'); return
    qid, seq = _int(args[0]), _int(args[1])
    slot = _int(args[2]) if len(args) > 2 else JOURNAL_SLOT
    mirror = getattr(front, 'evmirror', None)
    if mirror is not None and qid in mirror.active:
        L('SCENEPROBE journal refused: quest %d is really active (slot %d seq %d); the client would hold it twice'
          % (qid, mirror.active[qid]['slot'], mirror.active[qid]['seq'])); return
    if mirror is not None and any(e['slot'] == slot for e in mirror.active.values()):
        L('SCENEPROBE journal refused: slot %d holds a real quest of the rules host' % slot); return
    shown = front.__dict__.setdefault('scene_probe_journal', {})
    if shown.get(slot) not in (None, qid):
        L('SCENEPROBE journal refused: slot %d already shows probe quest %d; `scenetest journal clear %d` first (the client ignores a '
          'different id on an occupied slot)' % (slot, shown[slot], slot)); return
    op, payload = ep.update_quest(slot, ep.quest_entry(qid, seq))
    front.c.ipc('UpdateQuest', payload, opcode=op)
    shown[slot] = qid
    L('SCENEPROBE journal quest %d seq %d slot %d (718, PACKET ONLY: the rules host is unaware; relog or `scenetest journal clear %d` '
      'before a real accept)' % (qid, seq, slot, slot))


def _goto(front, args):
    if len(args) < 3:
        front.L('SCENEPROBE usage: scenetest goto <x> <y> <z> [rot]'); return
    x, y, z = (float(a) for a in args[:3])
    front.r_warp(dict(x=x, y=y, z=z, rot=float(args[3]) if len(args) > 3 else getattr(front, 'rot', 0.0), reason='SCENEPROBE goto (TEST AID)'))


def _finish(front, everything):
    flow = getattr(front, 'evflow', None)
    if flow is None:
        front.L('SCENEPROBE finish: no event flow'); _release_hold(front, 'finish'); return
    evf = _evf()
    step = evf.Step()
    todo = [s for s in flow.open.values() if everything or s.ctx.get('probe')]
    for s in todo:
        if flow.open.get(s.handler) is s:
            flow._finish(s, step)
    front.L('SCENEPROBE finish: %d event(s) closed %s; still open %s' % (len(step.finished), ['%#x' % h for h in step.finished],
                                                                       ['%#x' % h for h in flow.open] or 'none'))
    front._events_apply(step)
    _release_hold(front, 'finish')


def _status(front):
    flow = getattr(front, 'evflow', None)
    opened = [] if flow is None else ['%#x kind %s waiting %s cur %s left %s%s' % (
        s.handler, s.kind, s.waiting, (s.cur or {}).get('scene'), [x['scene'] for x in s.scenes], ' PROBE' if s.ctx.get('probe') else '')
        for s in flow.open.values()]
    front.L('SCENEPROBE status: flow %s; open %s; hold %s; packet-only journal slots %s'
            % ('yes' if flow is not None else 'none', opened or 'none', bool(front.__dict__.get('scene_probe_hold')),
               front.__dict__.get('scene_probe_journal') or {}))


def tap(front, op, p):
    """Log-only tap on every client packet (first statement of bridge_front._events_client). Never consumes or changes the packet and
    never raises. Also releases a probe hold once no probe event is open any more (one client packet after the close)."""
    if not on():
        return None
    try:
        if not front.__dict__.get('scene_probe_noted'):
            front.scene_probe_noted = True
            front.L('SCENEPROBE on (%s=1): TEST AID. `scenetest play|journal|goto|finish|status` from /say or the control file; every client '
                    'event start / return / yield is logged with its raw params' % SWITCH)
        if front.__dict__.get('scene_probe_hold') and not _probes(front):
            _release_hold(front, 'probe closed')
        import event_packets as ep
        d = ep.decode_client(op, p)
        if not d:
            return None
        kind = d.get('kind')
        flow = getattr(front, 'evflow', None)
        s = flow.open.get(d.get('handler')) if flow is not None else None
        if kind in _RETURN_KINDS:
            t0 = s.ctx.get('probe_t0') if s is not None else None
            b6 = d.get('status') if 'status' in d else d.get('yield_id')
            front.L('SCENEPROBE %s op=%d handler=%#x scene=%s %s=%#x params=%s%s%s session=%s dt=%s'
                    % (kind, op, d.get('handler', 0), d.get('scene'), 'status' if 'status' in d else 'yield', b6 or 0,
                       list(d.get('params') or []), (' text=%r' % d['text']) if 'text' in d else '',
                       (' extra=%s' % bytes(d['extra']).hex()) if d.get('extra') else '',
                       'none' if s is None else ('probe' if s.ctx.get('probe') else s.kind),
                       '-' if t0 is None else '%.2f' % (time.monotonic() - t0)))
        elif kind == 'Talk' or kind in ep.CLIENT_START_KINDS:
            tgt = d.get('target')
            what = ''
            if tgt is not None and flow is not None:
                oid, typ = tgt & 0xFFFFFFFF, (tgt >> 32) & 0xFF
                r = flow.table.resolve_target(tgt)
                if r is not None:
                    what = ' = %s %s %r' % (r[0], r[1].get('enpcBaseId') or r[1].get('eobjBaseId') or r[1].get('aetheryteId'), r[1].get('name'))
                elif typ == 1:
                    eo = next((o for o in flow.table.doc.get('eobjs', []) if o.get('instanceId') == oid), None)
                    if eo is not None:
                        what = ' = eobj %s layer %s (layout instance %d)' % (eo.get('eobjBaseId'), eo.get('layer'), oid)
            front.L('SCENEPROBE start kind=%s op=%d handler=%#x target=%s%s%s raw=%s'
                    % (kind, op, d.get('handler', 0), ('%#x' % tgt) if tgt is not None else '-', what,
                       ''.join(' %s=%s' % (k, d[k]) for k in ('arg', 'pos', 'value', 'emote') if k in d), bytes(p[:24]).hex()))
    except Exception as e:
        try:
            front.L('SCENEPROBE tap error %r (ignored)' % (e,))
        except Exception:
            pass
    return None
