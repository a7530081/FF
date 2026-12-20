"""E26-ranges part A, front side: quest range events (switch OF_QUEST_RANGE=1, default off; sub-switch OF_QUEST_RANGE_FALLBACK,
default 1 while the main switch is on, 0 = client packets only). ENGINEERING CHECK ONLY: nothing here was accepted by the client.

What is known and what is not:
  * C2S 434 / 364 are the client's "within range" / "outside range" event starts. Their layout (arg u32, handler u32, pos 3 x f32) is
    INFERRED (event_packets.decode_client); neither packet was ever seen in a log. That `arg` is the range's TC Level row is INFERRED.
  * The table (data/original-client/quests/range-triggers.json, tools/original-client/quests/build_range_triggers.py) is
    MEASURED-static: range listener rows of the quests, their Level rows, layout shapes and the client's own accept gate.
  * What the server must do for a range is OPEN. The TRIAL here: for a range whose client gate is "<counter> >= <threshold> stops it"
    (serverEffect "set-counter"), ask the rules host to set that counter once (quest-op "range"). The sequence is never changed.

This module never answers the client. The reply to a 434 / 364 is still the E14 safety net (EventStart type 10 / 11 + EventFinish),
byte for byte as with the switch off; only a rules message and log lines are added:
  on_client  a decoded 434 / 364: one measurement line; for a matched within-range record with a counter effect one
             {"type": "quest-op", "op": "range", "questId", "levelRow", "source": "client", "arg", "ctx": 0}
  on_pos     the position fallback: the player has been inside an armed record's shape for GRACE_S without a client 434 for it:
             the same quest-op with "source": "server-pos". No event packets.

"Armed" = the quest is active in the front's mirror, the mirror sequence equals the record's sequence, the record is in this territory.
Not sent: records without a counter effect (logged at the front), a counter already at its threshold in the mirror (relog), a second
time for the same (quest, sequence, Level row), and while an event of that quest is open (the safety net closes it in this very step).

The tracker lives on the EventFlow object, so a zone change (bridge _events_reset drops the flow) forgets it.
No import-time side effects; the switches are read on every call; the data file is opened on first use only.
"""
import json
import math
import os
import threading

SWITCH = 'OF_QUEST_RANGE'
FALLBACK = 'OF_QUEST_RANGE_FALLBACK'
C_WITHIN, C_OUTSIDE = 434, 364        # INFERRED client opcodes / layouts (event_packets.CLIENT_START)
OPS = (C_WITHIN, C_OUTSIDE)
TYPE_WITHIN, TYPE_OUTSIDE = 10, 11
GRACE_S = 1.0                         # implementation_choice: the fallback waits this long so a client 434 wins
ATTR = 'range_tracker'
TIMERS = True                         # the checks set this to False and call recheck() themselves
HERE = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.normpath(os.path.join(HERE, '..', '..', 'data', 'original-client', 'quests', 'range-triggers.json'))
_TABLES = {}


def on(env=None):
    env = os.environ if env is None else env
    return env.get(SWITCH) == '1'


def fallback_on(env=None):
    env = os.environ if env is None else env
    return env.get(SWITCH) == '1' and env.get(FALLBACK, '1') != '0'


# ---------------------------------------------------------------- table
class RangeTable:
    def __init__(self, doc):
        self.rows = list(doc.get('rows', []))
        self.counts = doc.get('counts', {})
        self.by_territory = {}
        for r in self.rows:
            self.by_territory.setdefault(int(r['territory']), []).append(r)
        for r in self.rows:
            r['_inv'] = _invert(r['matrix']) if r.get('matrix') else None

    @classmethod
    def load(cls, path=None):
        """The table of `path` (cached per path). A missing or unreadable file gives an empty table."""
        path = path or DATA_PATH
        t = _TABLES.get(path)
        if t is None:
            try:
                with open(path, encoding='utf-8') as f:
                    t = cls(json.load(f))
            except (OSError, ValueError, KeyError, TypeError):
                t = cls({})
            _TABLES[path] = t
        return t


def _invert(m):
    """Inverse of a row-major 4x4 affine matrix with the translation in elements 12..14 (row-vector convention, as System.Numerics):
    returns (inverse 3x3 rows, translation) or None when the matrix is singular."""
    a = [[float(m[0]), float(m[1]), float(m[2])], [float(m[4]), float(m[5]), float(m[6])], [float(m[8]), float(m[9]), float(m[10])]]
    det = (a[0][0] * (a[1][1] * a[2][2] - a[1][2] * a[2][1]) - a[0][1] * (a[1][0] * a[2][2] - a[1][2] * a[2][0])
           + a[0][2] * (a[1][0] * a[2][1] - a[1][1] * a[2][0]))
    if abs(det) < 1e-12:
        return None
    inv = [[(a[1][1] * a[2][2] - a[1][2] * a[2][1]) / det, (a[0][2] * a[2][1] - a[0][1] * a[2][2]) / det, (a[0][1] * a[1][2] - a[0][2] * a[1][1]) / det],
           [(a[1][2] * a[2][0] - a[1][0] * a[2][2]) / det, (a[0][0] * a[2][2] - a[0][2] * a[2][0]) / det, (a[0][2] * a[1][0] - a[0][0] * a[1][2]) / det],
           [(a[1][0] * a[2][1] - a[1][1] * a[2][0]) / det, (a[0][1] * a[2][0] - a[0][0] * a[2][1]) / det, (a[0][0] * a[1][1] - a[0][1] * a[1][0]) / det]]
    return inv, (float(m[12]), float(m[13]), float(m[14]))


def contains(row, pos):
    """True when the world point is inside the record's volume. cylinder / box: the unit volume in the matrix's local space
    (TerritoryExit.Contains convention, src/Reimagined.Server/Territories.cs); level-only: the Level radius and |dy| <= halfHeight."""
    try:
        x, y, z = float(pos[0]), float(pos[1]), float(pos[2])
    except (TypeError, ValueError, IndexError):
        return False
    if not (math.isfinite(x) and math.isfinite(y) and math.isfinite(z)):
        return False
    inv = row.get('_inv') if '_inv' in row else (_invert(row['matrix']) if row.get('matrix') else None)
    if row.get('shape') in ('cylinder', 'box') and inv is not None:
        r, t = inv
        dx, dy, dz = x - t[0], y - t[1], z - t[2]
        lx = dx * r[0][0] + dy * r[1][0] + dz * r[2][0]      # row vector times the inverse
        ly = dx * r[0][1] + dy * r[1][1] + dz * r[2][1]
        lz = dx * r[0][2] + dy * r[1][2] + dz * r[2][2]
        if abs(ly) > 1:
            return False
        return lx * lx + lz * lz <= 1 if row['shape'] == 'cylinder' else abs(lx) <= 1 and abs(lz) <= 1
    cx, cy, cz = row['centre']
    return (x - cx) ** 2 + (z - cz) ** 2 <= float(row['levelRadius']) ** 2 and abs(y - cy) <= float(row.get('halfHeight') or 3.0)


def key_of(row):
    return (int(row['questId']), int(row['seq']), int(row['levelRow']))


def armed(table, mirror, territory):
    """Records of this territory whose quest is active at the record's sequence (within and outside rows alike)."""
    out = []
    if mirror is None:
        return out
    for r in table.by_territory.get(int(territory), ()):
        a = mirror.active.get(int(r['questId']))
        if a is not None and int(a.get('seq', -1)) == int(r['seq']):
            out.append(r)
    return out


def match(table, mirror, territory, pos, arg, event_type=TYPE_WITHIN):
    """(record, how) for a client range event, or (None, reason). `arg` equal to an armed record's Level row is the first choice
    (how 'arg'); otherwise the armed record whose volume holds `pos` ('position'). The arg is a measurement, never required."""
    cand = [r for r in armed(table, mirror, territory) if int(r['eventType']) == event_type]
    if not cand:
        return None, 'no armed range record in territory %s' % territory
    by_arg = [r for r in cand if int(r['levelRow']) == int(arg or 0)]
    if by_arg:
        return by_arg[0], 'arg'
    inside = [r for r in cand if pos is not None and contains(r, pos)]
    if inside:
        return inside[0], 'position'
    return None, 'arg %s is no armed Level row and the position is in no armed range' % (arg,)


class Tracker:
    """Per EventFlow (= per zone visit): which (quest, seq, Level row) ops were sent, which ranges the client reported, and since when
    the player has been inside each armed volume (fallback). A key whose quest left that sequence is forgotten, so it re-arms."""

    def __init__(self):
        self.sent = {}           # key -> source
        self.client_seen = set()
        self.inside_since = {}   # key -> time
        self.timers = set()

    def prune(self, mirror):
        def live(k):
            a = mirror.active.get(k[0]) if mirror is not None else None
            return a is not None and int(a.get('seq', -1)) == k[1]
        for d in (self.sent, self.inside_since):
            for k in [k for k in d if not live(k)]:
                del d[k]
        self.client_seen = {k for k in self.client_seen if live(k)}
        self.timers = {k for k in self.timers if live(k)}


def tracker_of(flow):
    t = getattr(flow, ATTR, None)
    if t is None:
        t = Tracker()
        setattr(flow, ATTR, t)
    return t


def counter_value(mirror, quest_id, counter):
    """The 4-bit quest counter `counter` (UI8AL ...) of the mirror entry: nibble of the six variable bytes (event_flow.quest_vars)."""
    import event_flow as evf
    a = mirror.active.get(int(quest_id)) or {}
    v = list(a.get('vars') or [0] * 6)
    if counter not in evf.UI8_VARS:
        return 0
    i = evf.UI8_VARS.index(counter)
    return (int(v[i // 2]) >> (4 * (i % 2))) & 0xF if i // 2 < len(v) else 0


def _counter_done(mirror, row):
    return counter_value(mirror, row['questId'], row.get('counter') or '') >= int(row.get('threshold') or 1)


def _send(bridge, row, source, arg=None):
    msg = dict(type='quest-op', op='range', questId=int(row['questId']), levelRow=int(row['levelRow']), source=source, ctx=0)
    if msg['questId']==66157 or (msg['questId'] in (66216,66217,66218,66255)
            and (bridge.evflow.plans.get(msg['questId']) or {}).get('trial')):
        msg['seq']=row['seq']
    if arg is not None:
        msg['arg'] = int(arg)
    bridge.link.send(**msg)


def _why_not(flow, tracker, row):
    """None when the op may be sent for this record now, else the reason (a log text)."""
    if int(row['eventType']) != TYPE_WITHIN or row.get('serverEffect') != 'set-counter' or not row.get('counter'):
        return 'no server effect for this record (gate %s, step type %s): logged only' % (row.get('gateClass'), row.get('stepType'))
    if key_of(row) in tracker.sent:
        return 'already sent (%s)' % tracker.sent[key_of(row)]
    if _counter_done(flow.mirror, row):
        return 'counter %s is already at %s in the quest mirror' % (row['counter'], row['threshold'])
    if int(row['questId']) in getattr(flow, 'open', {}):
        return 'an event of quest %s is open' % row['questId']
    return None


def on_client(bridge, op, payload, table=None):
    """Hook of bridge _events_client (inside the lock, before EventFlow.on_client). Never raises, never answers the client."""
    try:
        if not on() or op not in OPS:
            return
        flow = getattr(bridge, 'evflow', None)
        if flow is None:
            return
        import event_packets as ep
        d = ep.decode_client(op, payload)
        if d is None:
            return
        table = table or RangeTable.load()
        tracker = tracker_of(flow)
        tracker.prune(flow.mirror)
        territory = int(bridge.a.territory)
        ev = TYPE_WITHIN if op == C_WITHIN else TYPE_OUTSIDE
        row, how = match(table, flow.mirror, territory, d.get('pos'), d.get('arg'), ev)
        front_pos = getattr(bridge, 'pos', None)
        bridge.L('RANGE client %d (%s, INFERRED layout): arg %s handler %#x pos (%.2f, %.2f, %.2f) front pos %s territory %d'
                 % (op, 'within' if ev == TYPE_WITHIN else 'outside', d.get('arg'), d.get('handler', 0), d['pos'][0], d['pos'][1], d['pos'][2],
                    None if front_pos is None else tuple(round(float(v), 2) for v in front_pos), territory))
        if row is None:
            bridge.L('RANGE client %d: no record (%s); answered by the safety net only' % (op, how))
            return
        k = key_of(row)
        bridge.L('RANGE client %d: record quest %d seq %d Level row %d matched by %s; arg==row %s, handler==quest %s, packet pos inside %s'
                 % (op, k[0], k[1], k[2], how, int(d.get('arg') or 0) == k[2], d.get('handler') == k[0], contains(row, d.get('pos'))))
        if ev == TYPE_OUTSIDE:
            tracker.inside_since.pop(k, None)
            return
        if k[0] in (66726, 69421) or k[0] in getattr(flow.plans, 'arr_events', ()):
            return  # Never give stage credit for a raw client range event.
        if k[0] in (65589,65610,65613,66728,66883,66895,66995) and (flow.plans.get(k[0]) or {}).get('trial'):
            return  # Only server-position entries may request the trail.
        if k in ((66255,3,4289786),(66335,1,4299594),(69410,5,8308399),(66894,2,4628585)):
            # This is a server-position encounter, never a client range credit.
            return
        if k[0] == 66541:
            return  # Workshop checks use the rider position after movement has been forwarded.
        if k[0] in (66216,66217,66218) and (flow.plans.get(k[0]) or {}).get('trial'):
            if not contains(row,d.get('pos')) or _why_not(flow,tracker,row) is not None:
                return  # Do not suppress fallback on a rejected or premature client event.
        tracker.client_seen.add(k)
        why = _why_not(flow, tracker, row)
        if why is not None:
            bridge.L('RANGE quest %d seq %d row %d: no rules op: %s' % (k[0], k[1], k[2], why))
            return
        tracker.sent[k] = 'client'
        _send(bridge, row, 'client', d.get('arg'))
        bridge.L('RANGE quest %d seq %d row %d: quest-op range sent (source client; TRIAL effect %s = %s)' % (k[0], k[1], k[2], row['counter'], row['threshold']))
    except Exception as e:      # a measurement hook must never break the event answer
        try:
            bridge.L('RANGE client %s hook error %r (ignored)' % (op, e))
        except Exception:
            pass


AMBUSHES = {66538: (4324033, 'UI8AL'), 66422: (4289908, 'UI8AL'), 66425: (4290068, 'UI8BL'), 66475: (4297079, 'UI8AL')}


def on_pos(bridge, pos, now, table=None):
    """Hook of bridge _forward_pos (after the position was forwarded). Position fallback; takes the bridge lock itself."""
    try:
        if not fallback_on():
            return
        with bridge.lock:
            _evaluate(bridge, pos, now, table)
    except Exception as e:
        try:
            bridge.L('RANGE position hook error %r (ignored)' % (e,))
        except Exception:
            pass


def recheck(bridge, now=None, table=None):
    """Timer callback (and the checks' clock): evaluate again with the bridge's last position."""
    import time
    try:
        if not fallback_on():
            return
        with bridge.lock:
            _evaluate(bridge, getattr(bridge, 'pos', None), time.time() if now is None else now, table)
    except Exception as e:
        try:
            bridge.L('RANGE recheck error %r (ignored)' % (e,))
        except Exception:
            pass


WHITE_TRAIL={2:(4502916,4),3:(4502918,9),4:(4502919,14),5:(4502920,19),6:(4502921,24)}


def _moogle_escort(bridge, rows, pos):
    # The map hint (4516239) is not this box. A raw client range message must
    # not advance the escort or substitute for the last forwarded position.
    flow = bridge.evflow
    key = (66726, 2, 4500856)
    points = [r for r in rows if key_of(r) == key and r['eventType'] == TYPE_WITHIN]
    if (len(points) != 1 or points[0].get('shape') != 'box' or not points[0].get('_inv')
            or not fallback_on() or flow.table.territory != 152 or not (flow.plans.get(66726) or {}).get('trial')):
        return
    point = points[0]
    tracker = tracker_of(flow)
    if not contains(point, pos):
        tracker.sent.pop(key, None)
        return
    if key in tracker.sent or flow.open or _counter_done(flow.mirror, point):
        return
    step = flow.moogle_range(point)
    if step is not None:
        tracker.sent[key] = 'moogle-scene'
        bridge._events_apply(step)


def _thunder(bridge, rows, pos):
    # Only a forwarded movement in the measured cylinder starts the scene.
    # Re-entering after an abort is a new attempt, standing still is not.
    flow = bridge.evflow
    key = (69421, 4, 8361398)
    point = next((r for r in rows if key_of(r) == key and r['eventType'] == TYPE_WITHIN), None)
    if (not point or not point.get('_inv') or point.get('shape') != 'cylinder' or not fallback_on()
            or not (flow.plans.get(69421) or {}).get('trial') or flow.table.territory != 152):
        return
    tracker = tracker_of(flow)
    if not contains(point, pos):
        tracker.sent.pop(key, None)
        return
    if key in tracker.sent or flow.open or _counter_done(flow.mirror, point):
        return
    step = flow.thunder_range()
    if step is not None:
        tracker.sent[key] = 'thunder-scene'
        bridge._events_apply(step)


def _inquiry(bridge,rows,pos,*,offline=False):
    flow=bridge.evflow
    active=flow.mirror.active.get(66883) or {}
    if (active.get('seq')!=2 or active['vars'][0]&15 or flow.open or flow.table.territory!=131
            or int(bridge.a.territory)!=131 or not (flow.plans.get(66883) or {}).get('trial')):
        return
    key=(66883,2,4663959)
    point=next((r for r in rows if key_of(r)==key and r['eventType']==TYPE_WITHIN),None)
    if not point or point.get('shape')!='box' or not point.get('_inv') or not contains(point,pos):
        return
    if offline:
        return flow.inquiry_replay()
    tracker=tracker_of(flow)
    if key not in tracker.sent:
        tracker.sent[key]='fade-open'
        bridge.L('INQUIRY 66883 scene 4 ends with FadeOut; offline only, no progress sent')


def _white_trail(bridge,rows,pos,*,offline=False):
    flow=bridge.evflow
    act=flow.mirror.active.get(66728) or {}
    seq=act.get('seq')
    if (seq not in WHITE_TRAIL or flow.open or flow.table.territory!=140 or int(bridge.a.territory)!=140
            or not (flow.plans.get(66728) or {}).get('trial')):
        return
    site,scene=WHITE_TRAIL[seq]
    key=(66728,seq,site)
    point=next((r for r in rows if key_of(r)==key and r['eventType']==TYPE_WITHIN),None)
    if not point or point.get('shape')!='cylinder' or not point.get('_inv') or not contains(point,pos):
        return
    tracker=tracker_of(flow)
    if seq==2:
        if act['vars'][0]&15:
            return
        if offline:
            return flow.white_trail_replay()
        if key not in tracker.sent:
            tracker.sent[key]='fade-open'
            bridge.L('WHITE TRAIL 66728 scene 4 ends with FadeOut; offline only, no progress sent')
        return
    if act.get('trailStarted')!=0 or act.get('trailKills')!=0 or key in tracker.sent:
        return
    tracker.sent[key]='server-pos'
    bridge.link.send(type='quest-op',op='range',questId=66728,seq=seq,levelRow=site,listener=5000000,
                     instance=site,scene=scene,npc=0,result=1,source='server-pos',ctx=0)


# Site -> (notice, completed-group bit). The rescue uses no group bit.
_FOURTH_SITES={3:{5045803:(10,0)},4:{5045922:(17,1),5046024:(21,2),5046034:(25,4)}}


def _fourth(bridge,rows,pos):
    flow=bridge.evflow
    active=flow.mirror.active.get(65589) or {}
    seq=active.get('seq')
    mask=active.get('fourthMask')
    if (flow.open or seq not in _FOURTH_SITES or type(mask) is not int or not 0<=mask<7
            or (seq==3 and mask) or active['vars'][0]!=mask.bit_count()*16
            or active.get('fourthRange')!=0 or active.get('fourthKills')!=0):
        return
    sent=tracker_of(flow).sent
    if any((65589,seq,level) in sent for level in _FOURTH_SITES[seq]):
        return
    for row in rows:
        key=key_of(row)
        if (key[:2]!=(65589,seq) or key[2] not in _FOURTH_SITES[seq] or row['eventType']!=TYPE_WITHIN
                or row.get('shape')!='cylinder' or not row.get('_inv') or not contains(row,pos)):
            continue
        scene,bit=_FOURTH_SITES[seq][key[2]]
        if mask & bit:
            continue
        sent[key]='server-pos'
        bridge.link.send(type='quest-op',op='range',questId=65589,seq=seq,levelRow=key[2],listener=5000000,
                         instance=key[2],scene=scene,npc=0,result=1,source='server-pos',ctx=0)
        return


def fourth_reply(bridge,m):
    # Validate the outstanding range before applying any mirror update. A duplicate
    # from an earlier camp must not reset a completed group or cancel the next one.
    flow=bridge.evflow
    active=flow.mirror.active.get(65589) or {}
    seq=active.get('seq')
    sent=tracker_of(flow).sent
    for site,(scene,bit) in _FOURTH_SITES.get(seq,{}).items():
        key=(65589,seq,site)
        if sent.get(key)!='server-pos':
            continue
        if not m.get('accepted'):
            sent.pop(key)
            return
        entry=m.get('entry') or {}
        c=entry.get('counters') or {}
        if ((entry.get('quest'),entry.get('seq'),c.get('fourthRange'),c.get('fourthKills'))!=(65589,seq,site,0)
                or active.get('fourthRange')!=0 or active.get('fourthMask')!=c.get('fourthMask')):
            return
        sent.pop(key)
        bridge._events_rules(m)
        if not flow.open:
            bridge._events_apply(flow.ambush_notice(65589,site,scene))
        return


GATE_SCENES={1:{4628666:2,4628667:5},2:{4628668:15,4628669:20},3:{4628672:32}}


def _gates(bridge,rows,pos):
    flow=bridge.evflow
    active=flow.mirror.active.get(66895) or {}
    seq=active.get('seq')
    if (flow.open or seq not in GATE_SCENES or active.get('gateRange')!=0 or active.get('gateKills')!=0):
        return
    sent=tracker_of(flow).sent
    # A gate has alternative approaches. Lock both until the host rejects or changes sequence.
    if any((66895,seq,level) in sent for level in GATE_SCENES[seq]):
        return
    for row in rows:
        key=key_of(row)
        if (key[:2]!=(66895,seq) or key[2] not in GATE_SCENES[seq] or row['eventType']!=TYPE_WITHIN
                or row.get('shape')!='cylinder' or not row.get('_inv') or not contains(row,pos)):
            continue
        sent[key]='server-pos'
        bridge.link.send(type='quest-op',op='range',questId=66895,seq=seq,levelRow=key[2],listener=5000000,
                         instance=key[2],scene=GATE_SCENES[seq][key[2]],npc=0,result=1,source='server-pos',ctx=0)
        return


def _evaluate(bridge, pos, now, table):
    flow = getattr(bridge, 'evflow', None)
    if flow is None or pos is None or getattr(bridge, 'zoning', False) or not getattr(bridge, 'in_world', False) or bridge.link is None:
        return
    table = table or RangeTable.load()
    territory = int(bridge.a.territory)
    rows = armed(table, flow.mirror, territory)
    handoff = getattr(flow.plans, 'arr_events', None)
    if handoff is not None:
        handoff.position(bridge, rows, pos)
        rows = [row for row in rows if row['questId'] not in handoff]
    if (territory == 156 and getattr(bridge,'ride_mount',0) == 14 and not flow.open
            and (flow.plans.get(66541) or {}).get('trial')):
        for point in rows:
            if (point['questId'] == 66541 and point['seq'] in (5,6,7) and point['levelRow'] == 4322851+point['seq']
                    and point['eventType'] == TYPE_WITHIN and contains(point,pos)):
                active = tracker_of(flow)
                tag = key_of(point)
                if tag not in active.sent:
                    active.sent[tag] = 'workshop'
                    _send(bridge,point,'workshop')
    if territory == 152 and 69421 in flow.mirror.active:
        _thunder(bridge, rows, pos)
    if territory == 152 and 66726 in flow.mirror.active:
        _moogle_escort(bridge, rows, pos)
    rows = [r for r in rows if r['questId'] not in (66541, 66726, 69421)]
    if territory==131 and (flow.plans.get(66883) or {}).get('trial'):
        _inquiry(bridge,rows,pos)
        rows=[r for r in rows if r['questId']!=66883]
    if territory==140 and (flow.plans.get(66728) or {}).get('trial'):
        _white_trail(bridge,rows,pos)
        # The generic seq2 set-counter record must not bypass the scene or the typed range op.
        rows=[r for r in rows if r['questId']!=66728]
    if territory==156 and (flow.plans.get(65589) or {}).get('trial'):
        _fourth(bridge,rows,pos)
        rows=[r for r in rows if r['questId']!=65589]
    if territory==138 and (flow.plans.get(66895) or {}).get('trial'):
        _gates(bridge,rows,pos)
        rows=[r for r in rows if r['questId']!=66895]
    if territory==155 and (flow.plans.get(65610) or {}).get('trial'):
        active=flow.mirror.active.get(65610) or {}
        key=(65610,1,5099943)
        point=next((r for r in rows if key_of(r)==key and r['eventType']==TYPE_WITHIN),None)
        if (not flow.open and point and point.get('_inv') and point.get('shape')=='cylinder' and contains(point,pos)
                and active.get('strikeStarted')==active.get('strikeKills')==active.get('strikeWave')==0 and key not in tracker_of(flow).sent):
            tracker_of(flow).sent[key]='server-pos'
            bridge.link.send(type='quest-op',op='range',questId=65610,seq=1,levelRow=5099943,listener=5000000,
                             instance=5099943,scene=2,npc=0,result=1,source='server-pos',ctx=0)
        rows=[r for r in rows if r['questId']!=65610]
    if territory==155 and (flow.plans.get(65613) or {}).get('trial'):
        active=flow.mirror.active.get(65613) or {}
        key=(65613,5,5040702)
        point=next((r for r in rows if key_of(r)==key and r['eventType']==TYPE_WITHIN),None)
        if (not flow.open and point and point.get('_inv') and point.get('shape')=='cylinder' and contains(point,pos)
                and active.get('harriersStarted')==active.get('harriersKills')==0 and key not in tracker_of(flow).sent):
            tracker_of(flow).sent[key]='server-pos'
            bridge.link.send(type='quest-op',op='range',questId=65613,seq=5,levelRow=5040702,listener=5000000,
                             instance=5040702,scene=25,npc=0,result=1,source='server-pos',ctx=0)
        rows=[r for r in rows if r['questId']!=65613]
    if territory==155 and (flow.plans.get(66995) or {}).get('trial'):
        active=flow.mirror.active.get(66995) or {}
        key=(66995,3,4867918)
        point=next((r for r in rows if key_of(r)==key and r['eventType']==TYPE_WITHIN),None)
        if (not flow.open and point and point.get('_inv') and point.get('shape')=='cylinder' and contains(point,pos)
                and active.get('frostStarted')==active.get('frostKills')==0 and key not in tracker_of(flow).sent):
            tracker_of(flow).sent[key]='server-pos'
            bridge.link.send(type='quest-op',op='range',questId=66995,seq=3,levelRow=4867918,listener=5000000,
                             instance=4867918,scene=6,npc=0,result=1,source='server-pos',ctx=0)
        rows=[r for r in rows if r['questId']!=66995]
    if (territory==138 and not flow.open and (flow.plans.get(66894) or {}).get('trial')
            and (flow.mirror.active.get(66894) or {}).get('scoutsStarted')==0):
        key=(66894,2,4628585)
        point=next((r for r in rows if key_of(r)==key and r['eventType']==TYPE_WITHIN),None)
        if point and point.get('_inv') and contains(point,pos) and key not in tracker_of(flow).sent:
            tracker_of(flow).sent[key]='server-pos'
            bridge.link.send(type='quest-op',op='range',questId=66894,seq=2,levelRow=4628585,listener=5000000,
                             instance=4628585,scene=5,npc=0,result=1,source='server-pos',ctx=0)
    if (territory==137 and not flow.open and (flow.plans.get(69410) or {}).get('trial')
            and (flow.mirror.active.get(69410) or {}).get('chaseStarted')==0):
        key=(69410,5,8308399)
        point=next((r for r in rows if key_of(r)==key and r['eventType']==TYPE_WITHIN),None)
        if point and point.get('_inv') and contains(point,pos) and key not in tracker_of(flow).sent:
            tracker_of(flow).sent[key]='server-pos'
            bridge.link.send(type='quest-op',op='range',questId=69410,seq=5,levelRow=8308399,listener=5000000,
                             instance=8308399,scene=8,npc=0,result=1,source='server-pos',ctx=0)
    if (territory==154 and not flow.open and (flow.plans.get(66335) or {}).get('trial')
            and (flow.mirror.active.get(66335) or {}).get('joinStarted')==0):
        key=(66335,1,4299594)
        point=next((r for r in rows if key_of(r)==key and r['eventType']==TYPE_WITHIN),None)
        # QuestHost uses the three-dimensional Level radius, not the generic cylinder.
        if point and math.dist(point['centre'],pos)<=point['levelRadius'] and key not in tracker_of(flow).sent:
            tracker_of(flow).sent[key]='server-pos'
            bridge.link.send(type='quest-op',op='range',questId=66335,seq=1,levelRow=4299594,listener=5000000,
                             instance=4299594,scene=2,npc=0,result=1,source='server-pos',ctx=0)
    if (territory==152 and 66255 in flow.mirror.active and not flow.open
            and (flow.plans.get(66255) or {}).get('trial') and not flow.mirror.active[66255].get('supplyStarted')):
        key=(66255,3,4289786)
        point=next((r for r in rows if key_of(r)==key and r['eventType']==TYPE_WITHIN),None)
        if point and contains(point,pos) and key not in tracker_of(flow).sent:
            tracker_of(flow).sent[key]='server-pos'
            _send(bridge,point,'server-pos')
    # The rescue remains armed after one kill on reconnect. The host owns both deaths.
    if (territory==145 and 66157 in flow.mirror.active and not flow.open
            and (flow.plans.get(66157) or {}).get('trial') and counter_value(flow.mirror,66157,'UI8BL')<2):
        key=(66157,2,4102016)
        point=next((r for r in rows if key_of(r)==key and r['eventType']==TYPE_WITHIN),None)
        if point and contains(point,pos) and key not in tracker_of(flow).sent:
            tracker_of(flow).sent[key]='server-pos'
            _send(bridge,point,'server-pos')
    for qid, (site, counter) in AMBUSHES.items():
        if territory != (156 if qid == 66538 else 155) or qid not in flow.mirror.active or not (flow.plans.get(qid) or {}).get('trial'):
            continue
        ambush = next((r for r in rows if key_of(r) == (qid, 1, site) and r['eventType'] == TYPE_WITHIN), None)
        if ambush and not flow.open and contains(ambush, pos) and counter_value(flow.mirror, qid, counter) == 0:
            tracker = tracker_of(flow)
            key = key_of(ambush)
            if key not in tracker.sent:
                tracker.sent[key] = 'server-pos'
                _send(bridge, ambush, 'server-pos')
    cand = [r for r in rows if int(r['eventType']) == TYPE_WITHIN and r.get('serverEffect') == 'set-counter']
    tracker = getattr(flow, ATTR, None)
    if not cand and tracker is None:
        return
    tracker = tracker_of(flow)
    tracker.prune(flow.mirror)
    for row in cand:
        k = key_of(row)
        if not contains(row, pos):
            tracker.inside_since.pop(k, None)
            continue
        since = tracker.inside_since.setdefault(k, now)
        if k in tracker.client_seen or k in tracker.sent:
            continue
        if now - since < GRACE_S:
            if TIMERS and k not in tracker.timers:      # a player who stops inside the range sends no further position report
                tracker.timers.add(k)
                tm = threading.Timer(GRACE_S + 0.05, _timer, args=(bridge, k))
                tm.daemon = True
                tm.start()
            continue
        why = _why_not(flow, tracker, row)
        if why is not None:
            continue                                     # e.g. an open event of the quest: tried again at the next report
        tracker.sent[k] = 'server-pos'
        _send(bridge, row, 'server-pos')
        bridge.L('RANGE quest %d seq %d row %d: inside the %s for %.1f s with no client 434: quest-op range sent (source server-pos; TRIAL effect %s = %s)'
                 % (k[0], k[1], k[2], row['shape'], now - since, row['counter'], row['threshold']))


def _timer(bridge, k):
    flow = getattr(bridge, 'evflow', None)
    t = getattr(flow, ATTR, None) if flow is not None else None
    if t is not None:
        t.timers.discard(k)
    recheck(bridge)


def describe(table=None):
    """One log line for the flow build (switch on only)."""
    try:
        table = table or RangeTable.load()
        eff = sum(1 for r in table.rows if r.get('serverEffect') == 'set-counter')
        return ('ranges: %s=1, %d range records (%d with the TRIAL counter effect), position fallback %s; 434/364 layouts INFERRED; code only, never run live'
                % (SWITCH, len(table.rows), eff, 'on (%s s)' % GRACE_S if fallback_on() else 'off (%s=0)' % FALLBACK))
    except Exception as e:      # a log line must never break the flow build
        return '%s: %s=1 but the table could not be read (%r)' % (__name__, SWITCH, e)
