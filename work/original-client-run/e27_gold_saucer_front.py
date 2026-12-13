"""E27 wire-gold-saucer, front side: 金碟遊樂園 (TC PlaceName 1484, TerritoryType 144 w1eb) entry point (switch OF_SAUCER=1, default off). ENGINEERING CHECK ONLY: nothing here was
seen or accepted by the client.

What this front does with the switch on:
  on_client  a client Talk 766 (docs/original-client-event-packets.md section 3: 16 B {u64 target, u32 handler, u32 0}, MEASURED send site)
             whose handler type byte is 0x23 = TripleTriad (MEASURED: TripleTriad sheet page TripleTriad_2293760.exd = rows 0x230000..0x23008d,
             142 rows; the 43 distinct TripleTriad handlers in data/original-client/npcs/*.json all fall in it). It sends one
             {"type": "saucer-op", "op": "triad-talk", ...} to the rules host (src/Reimagined.OriginalFront/E27/GoldSaucerHost.cs) and one log
             line. It never answers the client: the existing event code answers the start exactly as with the switch off (an unrouted handler
             kind is started and finished at once, event_flow.unhandled_start_step / EventFlow.on_talk), so the player is released.
  on_host    a {"type": "saucer-result"} from the rules host: one log line. No client packet is built, because the Triple Triad window
             opcodes, the MGP slot in the currency container and the MGP log row are not documented locally (OPEN, see STATUS.md).
  mgp_sync_message  the host request for the MGP (金碟幣, Item 29) balance; no caller in bridge_front yet (OPEN: display path).

The NPC name and ENpcBase id come verbatim from data/original-client/npcs/<territory>.json (sheet ENpcResident via its builder).
No import-time side effects; the switch is read on every call; the NPC files are opened on first use per territory only.
"""
import json
import os
import struct

SWITCH = 'OF_SAUCER'
C_TALK = 766                      # docs/original-client-event-packets.md section 3 (MEASURED send site 0xb718ec)
TALK_SIZE = 16
MESSAGE = 'saucer-op'
RESULT = 'saucer-result'
TRIAD_TYPE = 0x23                 # MEASURED: TripleTriad sheet row ids start at 2293760 = 0x230000 (page TripleTriad_2293760.exd)
TRIAD_FIRST_ROW, TRIAD_LAST_ROW = 0x230000, 0x23008D   # MEASURED: 142 rows in that single page (Exh rows = 142)
MGP_ITEM = 29                     # MEASURED: Item row 29 = 金碟幣 (docs/original-client-store.md:13)
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
_NPCS = {}


def on(env=None):
    env = os.environ if env is None else env
    return env.get(SWITCH) == '1'


def is_triad_handler(handler):
    return (int(handler) >> 16) == TRIAD_TYPE


def npc_file(territory, root=None):
    return os.path.join(root or ROOT, 'data', 'original-client', 'npcs', '%d.json' % int(territory))


def triad_npcs(territory, root=None):
    """handler id -> (enpcBaseId, name) for every NPC of `territory` with a TripleTriad handler link (cached per file).
    Missing or unreadable file -> {}."""
    path = npc_file(territory, root)
    t = _NPCS.get(path)
    if t is None:
        t = {}
        try:
            with open(path, encoding='utf-8') as f:
                doc = json.load(f)
            for n in doc.get('npcs', []):
                for h in n.get('handlers', []):
                    if h.get('kind') == 'TripleTriad':
                        t.setdefault(int(h['handlerId']), (int(n['enpcBaseId']), n.get('name')))
        except (OSError, ValueError, KeyError, TypeError):
            t = {}
        _NPCS[path] = t
    return t


def decode_talk(op, payload):
    """(target, handler) of a C2S Talk 766, or None (other opcode, short payload)."""
    if op != C_TALK or len(payload) < TALK_SIZE - 4:
        return None
    target, handler = struct.unpack_from('<QI', payload, 0)
    return target, handler


def talk_message(ctx, territory, target, handler, root=None):
    """The rules-host message for a TripleTriad talk, or None when the handler is not a TripleTriad handler."""
    if not is_triad_handler(handler):
        return None
    base, name = triad_npcs(territory, root).get(int(handler), (None, None))
    return {'type': MESSAGE, 'op': 'triad-talk', 'ctx': int(ctx), 'handler': int(handler), 'row': int(handler) & 0xFFFF,
            'target': int(target), 'territory': int(territory), 'enpcBaseId': base, 'npc': name}


def mgp_sync_message(ctx):
    return {'type': MESSAGE, 'op': 'mgp-sync', 'ctx': int(ctx)}


def _next_ctx(bridge):
    n = int(bridge.__dict__.get('saucer_ctx', 0)) + 1
    bridge.__dict__['saucer_ctx'] = n
    return n


def on_client(bridge, op, payload, root=None):
    """Hook of bridge _events_client (before the event flow answers). Never raises, never answers the client. Returns the message sent
    (for tests) or None."""
    try:
        if op != C_TALK or not on():
            return None
        if not getattr(bridge, 'in_world', False) or getattr(bridge, 'zoning', False) or getattr(bridge, 'link', None) is None:
            return None
        d = decode_talk(op, payload)
        if d is None or not is_triad_handler(d[1]):
            return None              # every NPC talk passes here: nothing logged for other handler kinds
        territory = int(bridge.a.territory)
        m = talk_message(_next_ctx(bridge), territory, d[0], d[1], root)
        bridge.L('SAUCER triad talk handler %#x row %d target %#x territory %d npc %s (%s): to the rules host; the client answer is unchanged'
                 % (m['handler'], m['row'], m['target'], territory, m['enpcBaseId'], m['npc']))
        bridge.link.send(**m)
        return m
    except Exception as e:      # a hook must never break the event answer
        try:
            bridge.L('SAUCER talk hook error %r (ignored)' % (e,))
        except Exception:
            pass
        return None


def on_host(bridge, m):
    """Hook of bridge on_rules for type 'saucer-result'. Log only (no client packet: window/MGP display OPEN). Returns the log line."""
    try:
        if not on():
            return None
        line = 'SAUCER host %s ctx %s: accepted=%s reason=%s %s' % (
            m.get('op'), m.get('ctx'), m.get('accepted'), m.get('reason'),
            ' '.join('%s=%s' % (k, m[k]) for k in ('handler', 'row', 'npc', 'challenges', 'item', 'balance', 'persisted') if k in m))
        bridge.L(line)
        return line
    except Exception as e:
        try:
            bridge.L('SAUCER host hook error %r (ignored)' % (e,))
        except Exception:
            pass
        return None
