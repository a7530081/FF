"""E26-ranges part B, front side: indoor room doors (switch OF_ROOM_WARP=1, default off; sub-switches OF_ROOM_WARP_SPAWN,
OF_ROOM_WARP_SPAWN_HANDLER, both default off). ENGINEERING CHECK ONLY: nothing here was accepted by the client.

Table: data/original-client/travel/room-warps.json (tools/original-client/travel/build_room_warps.py): every placed door EObj (and the
one ENpc) whose handler chain ends in a TC Warp row into, out of or inside an indoor room (砂之家 212, 石之家 351, 接待室 395, ...).
MEASURED-static: placements, handler chains, Warp rows, destinations. INFERRED: that the click arrives as C2S Talk 766 naming the
layout instance id and one of the record's handler ids, and that moving the character is all the server has to do.

on_client   a client Talk 766 whose target is a door of this territory (layout instance id, ANY target type; or the entity id of a door
            this front spawned): one measurement line and one {"type": "room-warp", "warpRow", "instance", "handler", "targetType"}
            to the rules host (src/Reimagined.OriginalFront/RoomWarpHost.cs decides and moves the character). The client's event is
            answered by the existing code exactly as with the switch off (an unrouted handler kind is started and finished at once).
            No question window is shown (v1, adapted; the Warp question scene is OPEN).
            Not sent when the handler is a Quest handler (a quest script owns that click) and, for an ENpc holder, when the handler
            is not the Warp row itself (the NPC has other handlers).
spawn_doors OF_ROOM_WARP_SPAWN=1 only: 786 ObjectSpawn for the door EObjs of this territory, in case the client does not place them
            itself (OPEN: placement by the client is measured for aetherytes only). Byte 2 is sent 0 (INFERRED not_targetable = 0:
            work/e26/ref/eobj-area.md 3b; a 1 made the duty exit unclickable), handler 0 (the client takes the EObj's own Data, as the
            duty EObjs do; OF_ROOM_WARP_SPAWN_HANDLER=1 sends the EObj's handler id instead). Object indices count down from 39
            (the EventObject pool of the duty code, REFERENCE); the entity ids are kept on the EventFlow object, outside the NPC table.

No import-time side effects; the switches are read on every call; the data file is opened on first use only.
"""
import json
import os

SWITCH = 'OF_ROOM_WARP'
SPAWN = 'OF_ROOM_WARP_SPAWN'
SPAWN_HANDLER = 'OF_ROOM_WARP_SPAWN_HANDLER'
C_TALK = 766
MESSAGE = 'room-warp'
ATTR = 'room_doors'                   # on the EventFlow object: entity id -> record of a door this front spawned
QUEST_TYPE = 0x01
DOOR_INDEX_TOP, DOOR_INDEX_LOWEST = 39, 30     # implementation_choice within the REFERENCE 0..39 EventObject pool
HERE = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.normpath(os.path.join(HERE, '..', '..', 'data', 'original-client', 'travel', 'room-warps.json'))
_TABLES = {}


def on(env=None):
    env = os.environ if env is None else env
    return env.get(SWITCH) == '1'


def spawn_on(env=None):
    env = os.environ if env is None else env
    return env.get(SWITCH) == '1' and env.get(SPAWN) == '1'


class RoomTable:
    def __init__(self, doc):
        self.records = list(doc.get('records', []))
        self.rooms = doc.get('rooms', {})
        self.counts = doc.get('counts', {})
        self.by_territory = {}
        for r in self.records:
            self.by_territory.setdefault(int(r['territory']), []).append(r)

    @classmethod
    def load(cls, path=None):
        """The table of `path` (cached per path). A missing or unreadable file gives an empty table."""
        path = path or DATA_PATH
        workshop = path == DATA_PATH and on() and os.environ.get('OF_WORKSHOP_TRIAL') == '1'
        key = (path, workshop)
        t = _TABLES.get(key)
        if t is None:
            try:
                with open(path, encoding='utf-8') as f:
                    doc = json.load(f)
                if workshop:
                    try:
                        with open(os.path.join(os.path.dirname(path), 'workshop-trial.json'), encoding='utf-8') as f:
                            extra = cls(json.load(f))
                        doc['records'].extend(extra.records)
                    except (OSError, ValueError, KeyError, TypeError):
                        pass  # Keep the original doors available.
                t = cls(doc)
            except (OSError, ValueError, KeyError, TypeError):
                t = cls({})
            _TABLES[key] = t
        return t


def lookup(table, territory, target, handler, spawned=None):
    """(record, how, note) for a Talk target, or (None, None, reason).
    The target's low dword is compared with the layout instance id of every door of `territory` (any target type), then with the
    entity ids in `spawned` (doors this front spawned). how: 'instance' | 'spawned'. note: what the handler was (a measurement)."""
    oid, typ = int(target) & 0xFFFFFFFF, (int(target) >> 32) & 0xFF
    rec, how = None, None
    for r in table.by_territory.get(int(territory), ()):
        if int(r['instanceId']) == oid:
            rec, how = r, 'instance'
            break
    if rec is None and spawned and oid in spawned:
        rec, how = spawned[oid], 'spawned'
    if rec is None:
        return None, None, 'target %#x type %d is no door of territory %s' % (oid, typ, territory)
    listed = int(handler) in [int(h) for h in rec['handlers']]
    if (int(handler) >> 16) == QUEST_TYPE:
        return None, how, 'handler %#x is a Quest handler: the quest script owns this click (no warp)' % handler
    if rec['holderKind'] == 'ENpc' and int(handler) != int(rec['warpRow']):
        return None, how, 'ENpc holder: handler %#x is not the Warp row %#x (no warp)' % (handler, rec['warpRow'])
    return rec, how, 'handler %#x %s' % (handler, 'is in the record list' if listed else 'is NOT in the record list %s (unmeasured form)' % rec['handlersHex'])


def on_client(bridge, op, payload, table=None):
    """Hook of bridge _events_client (before the event flow answers). Never raises, never answers the client."""
    try:
        if op != C_TALK or not on() or len(payload) < 12:
            return
        if not getattr(bridge, 'in_world', False) or getattr(bridge, 'zoning', False) or bridge.link is None:
            return
        import event_packets as ep
        d = ep.decode_client(op, payload)
        if d is None or d.get('kind') != 'Talk':
            return
        table = table or RoomTable.load()
        territory = int(bridge.a.territory)
        flow = getattr(bridge, 'evflow', None)
        spawned = getattr(flow, ATTR, None) if flow is not None else None
        rec, how, note = lookup(table, territory, d['target'], d['handler'], spawned)
        if how is None:
            return                         # not a door: nothing logged (every NPC talk passes here)
        typ = d.get('object_type', 0)
        if rec is None:
            bridge.L('ROOM door click target %#x type %d in territory %d: %s' % (d['object_id'], typ, territory, note))
            return
        bridge.L('ROOM door click %s %r (base %d, layout instance %d) matched by %s: target type %d, %s; warp %d -> territory %d PopRange %d'
                 % (rec['holderKind'], rec.get('name'), rec['baseId'], rec['instanceId'], how, typ, note, rec['warpRow'], rec['destTerritory'], rec['popRange']))
        bridge.link.send(type=MESSAGE, warpRow=int(rec['warpRow']), instance=int(rec['instanceId']), handler=int(d['handler']), targetType=int(typ))
    except Exception as e:      # a hook must never break the event answer
        try:
            bridge.L('ROOM door hook error %r (ignored)' % (e,))
        except Exception:
            pass


def spawn_doors(bridge, table=None):
    """OF_ROOM_WARP_SPAWN=1: 786 ObjectSpawn for the door EObjs of this territory not spawned yet (INFERRED values, see the module text)."""
    try:
        if not spawn_on():
            return
        flow = getattr(bridge, 'evflow', None)
        if flow is None or not getattr(bridge, 'in_world', False) or getattr(bridge, 'zoning', False):
            return
        import event_packets as ep
        import e3_exp as e3
        table = table or RoomTable.load()
        doors = getattr(flow, ATTR, None)
        if doors is None:
            doors = {}
            setattr(flow, ATTR, doors)
        have = {int(r['instanceId']) for r in doors.values()}
        with_handler = os.environ.get(SPAWN_HANDLER) == '1'
        for rec in table.by_territory.get(int(bridge.a.territory), ()):
            if rec['holderKind'] != 'EObj' or int(rec['instanceId']) in have:
                continue
            idx = DOOR_INDEX_TOP - len(doors)
            if idx < DOOR_INDEX_LOWEST:
                bridge.L('ROOM door spawn: no object index left for %r' % (rec.get('name'),))
                continue
            aid = bridge.next_id
            bridge.next_id += 1
            handler = int(rec['handlers'][0]) if with_handler else 0
            opc, pl = ep.object_spawn(idx, ep.OBJECT_KIND['EventObj'], int(rec['baseId']), aid, tuple(rec['position']),
                                      rotation=e3.quant_rot(float(rec.get('yaw') or 0.0)), layout_id=int(rec['instanceId']), event_id=handler, targetable=0)
            bridge.c.ipc('ObjectSpawn', pl, opcode=opc)
            doors[aid] = rec
            have.add(int(rec['instanceId']))
            bridge.L('ROOM door spawn %r base %d layout %d at %s (object index %d entity %#x, byte2 0, handler %#x; %s=1, INFERRED values)'
                     % (rec.get('name'), rec['baseId'], rec['instanceId'], rec['position'], idx, aid, handler, SPAWN))
    except Exception as e:
        try:
            bridge.L('ROOM door spawn error %r (ignored)' % (e,))
        except Exception:
            pass


def describe(territory, table=None):
    """One log line for the flow build (switch on only)."""
    try:
        table = table or RoomTable.load()
        here = table.by_territory.get(int(territory), [])
        return ('rooms: %s=1, %d door records (%d in territory %s: %s); door spawn %s; click form INFERRED; code only, never run live'
                % (SWITCH, len(table.records), len(here), territory, ', '.join('%s->%s' % (r['baseId'], r['destTerritory']) for r in here) or '-',
                   'on (%s=1)' % SPAWN if spawn_on() else 'off'))
    except Exception as e:      # a log line must never break the flow build
        return '%s: %s=1 but the table could not be read (%r)' % (__name__, SWITCH, e)
