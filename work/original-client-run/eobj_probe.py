"""E27-eobj (WP-B B-3 / B-4): log-only probe of every candidate click carrier on a quest event object, so ONE live session can name the
carrier. Switch: OF_SCENE_PROBE=1 (the existing TEST AID log switch; default off). bridge_front._events_client calls tap() right after
scene_probe.tap; tap() never consumes or changes a packet and never raises. Nothing is routed here (routing: station_flow.py,
OF_QUEST_EOBJ + OF_QUEST_EOBJ_CARRIER).

One `EOBJPROBE ...` line per candidate (spec work/e26/specs/wp-handover-eobj.md B-3):
  C1  Talk 766, handler = quest id, target resolves to an event object                   `EOBJPROBE C1 talk ...`
  C2  Talk 766 on an event object with a handler that is not a quest id                  `EOBJPROBE C2 talk ...`
  C3  953 ActionResult start (event type 18) on an event object                          `EOBJPROBE C3 action-result ...`
  C4  994 Emote start on an event object                                                 `EOBJPROBE C4 emote ...`
  C5  EventItem (type 8): no client send site is known, so nothing can be logged         (said once in the first line)
  C6  434 / 364 range start with a quest handler                                         `EOBJPROBE C6 range ...`
  C7  ClientTrigger 3 (target select) of an event object                                 `EOBJPROBE C7 select ...`
      then, for WATCH_S seconds: the next event start (`... followed by ...`), every undecoded client packet whose payload contains the
      object's instance id or the candidate quest id (`... undecoded op=...`), or `... no event start within ...` (C7 select-only, or C8)
  C8  nothing sent at all: no line from this module; the raw `IPC#<n> op=` lines of zone_c.py remain the evidence
Each line names the object (station_flow.name_object: placement table, the current step's Level row, a definition Level row, or any step of
an installed quest), the active quests whose current step targets it, and what the front does with the packet under the switches set now.
ENGINEERING CHECK ONLY: the lines are written by synthetic packets in test_eobj_probe.py; no line was seen in a client log.
"""
import os
import struct
import time

SWITCH = 'OF_SCENE_PROBE'
WATCH_S = 5.0
C_TRIGGER = 119
CT_SELECT = 3
NOISE = (911, 316)          # UpdatePosition, ping: never part of a click
_KIND = {'Talk': 'talk', 'ActionResult?': 'action-result', 'Emote?': 'emote', 'WithinRange?': 'range', 'OutsideRange?': 'range'}


def on():
    """Read from the environment on every call (never cached)."""
    return os.environ.get(SWITCH) == '1'


def _stn():
    try:
        import station_flow
        return station_flow
    except ImportError:   # pragma: no cover
        return None


def _quests_for(flow, base):
    """Active quests whose current step lists event object `base` (targetEobj or an interact-eobj interaction): ['<qid> seq <n>', ...]."""
    out = []
    if flow is None or base is None:
        return out
    for qid, act in sorted(flow.mirror.active.items()):
        st = flow.plans.step(qid, act['seq']) if flow.plans.get(qid) is not None else None
        if st and (any(e.get('eobjId') == base for e in st.get('targetEobj', []))
                   or any(i.get('actorId') == base for i in st.get('interactions', []))):
            out.append('%d seq %d' % (qid, act['seq']))
    return out


def _name(flow, target):
    """(entry or None, text). An NPC / aetheryte target returns (None, '') so ordinary clicks are not logged here."""
    stn = _stn()
    if flow is None or stn is None or target is None:
        return None, ''
    r = flow.table.resolve_target(target)
    if r is not None and r[0] != 'eobj':
        return None, ''
    e = r[1] if r is not None else stn.name_object(flow, target)
    if e is None:
        return None, ''
    return e, 'eobj %s %r instance %s (%s); current-step quests %s' % (
        e.get('eobjBaseId'), e.get('name'), e.get('instanceId'), e.get('resolvedBy', 'spawned by this front'), _quests_for(flow, e.get('eobjBaseId')) or 'none')


def _route(kind, handler):
    """What the front does with this packet under the switches set right now (station_flow / event_flow), as text."""
    stn = _stn()
    quest = (handler >> 16) == 1
    if stn is None or not stn.on('eobj'):
        return 'OF_QUEST_EOBJ off: answered as before (safety net / talk route)'
    if kind == 'Talk':
        if quest:
            return 'event-object route (OF_QUEST_EOBJ=1)'
        return 'carrier handler-any -> quest route' if stn.carrier_on('handler-any') else 'old route of the handler kind (handler-any off)'
    tok = {'ActionResult?': '953', 'Emote?': '994'}.get(kind)
    if tok is not None:
        return ('carrier %s -> event-object route' % tok) if stn.carrier_on(tok) else 'safety net start + finish (carrier %s off)' % tok
    if kind == 'select':
        return 'carrier select (TEST AID) -> server-started quest event' if stn.carrier_on('select') else 'nothing (carrier select off)'
    return 'not routed (range / other start)'


def tap(front, op, p):
    if not on():
        return None
    try:
        L = front.L
        if not front.__dict__.get('eobj_probe_noted'):
            front.eobj_probe_noted = True
            L('EOBJPROBE on (%s=1): every candidate click carrier on a quest event object is logged (C1 talk, C2 other handler, C3 953, C4 994, '
              'C6 range, C7 select + %.0f s watch); C5 EventItem has no known send site; C8 = no line (see the raw IPC lines)' % (SWITCH, WATCH_S))
        flow = getattr(front, 'evflow', None)
        now = time.monotonic()
        import event_packets as ep
        d = ep.decode_client(op, p)
        _watch(front, op, p, d, now)
        if op == C_TRIGGER and len(p) >= 12 and struct.unpack_from('<H', p, 0)[0] == CT_SELECT:
            p1, p2 = struct.unpack_from('<II', p, 4)
            if p1 in (0, 0xE0000000):
                return None
            e, what = _name(flow, p1) if flow is not None and p1 in flow.table.spawned else _name(flow, (1 << 32) | p1)
            if e is None:
                # a layout-range id (below the entity-id range) that is neither an NPC nor a known object is still logged, so a quest object
                # missing from every table is not mistaken for "not selectable"
                if flow is None or p1 >= 0x10000000 or p1 in flow.table.spawned or flow.table.resolve_target((1 << 32) | p1) is not None:
                    return None
                e, what = dict(instanceId=p1), 'unknown layout object %d (in no placement table and no Level row of an installed quest)' % p1
            L('EOBJPROBE C7 select CT 3 object %#x type %#x raw %s -> %s; front: %s; watching %.0f s for what follows'
              % (p1, p2, bytes(p[:24]).hex(), what, _route('select', 0), WATCH_S))
            qids = [int(x.split()[0]) for x in _quests_for(flow, e.get('eobjBaseId'))]
            front.eobj_probe_watch = dict(t0=now, oid=p1, inst=int(e.get('instanceId') or p1), quests=qids, seen=0)
            return None
        if not d or d.get('kind') not in _KIND:
            return None
        kind, handler = d['kind'], d.get('handler', 0)
        if _KIND[kind] == 'range':
            if (handler >> 16) == 1:
                L('EOBJPROBE C6 range op=%d kind=%s handler=%#x arg=%s pos=%s; front: %s' % (op, kind, handler, d.get('arg'), d.get('pos'), _route(kind, handler)))
            return None
        tgt = d.get('target')
        e, what = _name(flow, tgt)
        if e is None and not (tgt is not None and (tgt >> 32) & 0xFF == 1 and flow is not None and flow.table.resolve_target(tgt) is None):
            return None
        if e is None:
            what = 'unknown layout object %d (in no placement table and no Level row of an installed quest)' % (tgt & 0xFFFFFFFF)
        c = {'Talk': 'C1' if (handler >> 16) == 1 else 'C2', 'ActionResult?': 'C3', 'Emote?': 'C4'}[kind]
        L('EOBJPROBE %s %s op=%d handler=%#x (%s) target=%#x type %d -> %s; front: %s; raw %s'
          % (c, _KIND[kind], op, handler, ep.handler_kind(handler) if hasattr(ep, 'handler_kind') else '-', tgt, (tgt >> 32) & 0xFF, what,
             _route(kind, handler), bytes(p[:24]).hex()))
    except Exception as e:
        try:
            front.L('EOBJPROBE tap error %r (ignored)' % (e,))
        except Exception:
            pass
    return None


def _watch(front, op, p, d, now):
    w = front.__dict__.get('eobj_probe_watch')
    if w is None:
        return
    dt = now - w['t0']
    if d is not None and (d.get('kind') == 'Talk' or d.get('kind') in _KIND or d.get('kind', '').endswith('?')):
        front.L('EOBJPROBE C7 select of object %#x followed by %s op=%d handler=%#x after %.2f s' % (w['oid'], d['kind'], op, d.get('handler', 0), dt))
        front.eobj_probe_watch = None
        return
    if dt > WATCH_S:
        front.L('EOBJPROBE C7 select of object %#x: no event start within %.0f s (%d undecoded packet(s) named the object or quest; '
                'C7 select-only, or C8 nothing sent)' % (w['oid'], WATCH_S, w['seen']))
        front.eobj_probe_watch = None
        return
    if d is None and op not in NOISE and not (op == C_TRIGGER and len(p) >= 2 and struct.unpack_from('<H', p, 0)[0] == CT_SELECT):
        b = bytes(p)
        keys = [struct.pack('<I', w['inst'])] + ([struct.pack('<I', w['oid'])] if w['oid'] != w['inst'] else []) + [struct.pack('<I', q) for q in w['quests']]
        if any(k in b for k in keys):
            w['seen'] += 1
            front.L('EOBJPROBE C7/C8 after select of object %#x: undecoded op=%d len=%d contains the instance or quest id, after %.2f s, raw %s'
                    % (w['oid'], op, len(b), dt, b[:48].hex()))
