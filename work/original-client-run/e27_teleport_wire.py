"""E27 wire-teleport lane: front entry points for teleport / aethernet (work/e27/lanes/wire-teleport/STATUS.md).

Default OFF: every hook in work/e27/lanes/wire-teleport/HOOKS.md first tests on() (OF_E27_TELEPORT=1, read at call time). Stdlib only plus the
existing pure modules travel_packets / travel_flow / event_packets. Nothing here opens a socket or was run with the client.

Entry points
- teleport_reply_steps(result, aetheryte): ACS 203 for a teleport-query answer with the code clamped to the values the client handles
  (MEASURED 0xa1cb50: 0 OK, 2 gil 1669, 4 1661, 5 not attuned 1663, 6 in progress 1665). A refusal is never sent as 0 (0 makes the client
  call UseAction(1, 5) and start its own cast, MEASURED 0xa1cc68). travel_flow.teleport_reply_steps passes a refused code through unchanged.
- handler_aetheryte(handler): aetheryte row of a 766 Talk handler (0x50000 + Aetheryte id; checked for 45 placed rows by the open-aetheryte lane).
- aethernet_precheck(rows, attuned, territory, src, dst): predicts the rules answer for the aethernet menu return [4, dst] in the rules' own order
  (RunService.Travel.cs:212-220) plus the E27 host guard wrong-source-territory (src/Reimagined.OriginalFront/E27/TeleportWire.cs). Diagnostic
  only: the request is still sent, the rules decide.
- aethernet_note(flow, src, dst): one log line for event_flow._aetheryte_return.
- replay(trace, rules): offline driver over (opcode, payload) client packets; used by test_e27_teleport_wire.py.
"""
import json
import hashlib
from functools import lru_cache
import os
import struct
import sys

if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import travel_packets as tp  # noqa: E402
import travel_flow as tfl  # noqa: E402
import event_packets as ep  # noqa: E402

SWITCH = 'OF_E27_TELEPORT'
WRONG_SOURCE = 'wrong-source-territory'
CLIENT_REPLY_CODES = {0: None, 2: 1669, 4: 1661, 5: 1663, 6: 1665}   # ACS 203 p1 -> client LogMessage (MEASURED 0xa1cb50)
AETHERYTE_HANDLER_TYPE = 0x5                                          # handler >> 16 for Aetheryte talk events (0x50022 = shard 34, MEASURED e14-t3)
MENU_AETHERNET = 4                                                    # EventReturn 710 [4, dest] (MEASURED e14-t3 returns [4, 0], [], [4, 9])
MENU_SET_HOME = 1                                                     # [1] = set home (REFERENCE Sapphire Aetheryte.cpp)
HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_AETHERYTES = os.path.join(HERE, '..', '..', 'data', 'original-client', 'travel', 'aetherytes.json')


def on():
    return os.environ.get(SWITCH, '0') == '1'


def reply_code(accepted, code):
    if accepted:
        return 0
    code = int(code or 0)
    return code if code != 0 and code in CLIENT_REPLY_CODES else 4


def teleport_reply_steps(result, aetheryte=0):
    code = reply_code(bool(result.get('accepted')), result.get('code', 4))
    return [tfl.Step('ActorControlSelf', tp.S_ACTOR_CONTROL_SELF, tp.acs_teleport_reply(code, int(aetheryte or 0)))]


def handler_aetheryte(handler):
    return handler & 0xFFFF if (handler >> 16) == AETHERYTE_HANDLER_TYPE else None


_CHAPTER_SHEETS = (
    ('hw', 21, 'a1b2d64b5f201b296b09daf01f41098275a468cd5ffe15a4828ec78b0f9dd796'),
    ('sb', 43, 'b9604324fceb9d63414fc1d6991220af3c377efb0c102331939b2dbcca8e4b8f'),
    ('shb', 35, '0d4efc5db4bc035859f08f6ffdec17bc5f966a382c28f58990c799addda605ee'),
    ('ew', 60, 'b2aaa8229d1aac3ea2458cf421d8bc27b511c0bcaef20535ba6c7da7e153cb4f'),
    ('dt', 46, '30c710ae5a3b70d00b051b129f27aec171be9616ad010d9a93675248089150dd'),
)


def chapters_on():
    return os.environ.get('OF_EXPANSION_TERRAIN') == '1' and os.environ.get('OF_MSQ_BATCH') == '1'


@lru_cache(maxsize=1)
def _chapter_rows(directory):
    # Match the same pinned travel sheets as the host. Placement, terrain,
    # prices and the journal are still verified by the host on every request.
    found = {}
    for suffix, count, sha in _CHAPTER_SHEETS:
        path = (os.path.join(os.path.dirname(directory), 'e27-blk-npcs-hw', 'aetherytes.json')
                if suffix == 'hw' else os.path.join(directory, 'aetherytes-%s.json' % suffix))
        with open(path, 'rb') as f:
            raw = f.read(2_000_001).replace(b'\r\n', b'\n')
        if hashlib.sha256(raw).hexdigest() != sha:
            raise ValueError('chapter travel data changed')
        values = json.loads(raw)['aetherytes']
        if len(values) != count:
            raise ValueError('chapter travel count changed')
        for r in values:
            aid = r['aetheryteId']
            if (62 <= aid <= 68 or r['invisible'] or r['requiredQuest']
                    or not r.get('arrival') or not r.get('crystal')):
                continue
            if aid == 204:
                r = dict(r, arrival=r['levels'][3])
            found.setdefault(aid, r)
    return found


def chapter_rows():
    if not chapters_on():
        return {}
    try:
        return _chapter_rows(os.path.dirname(DEFAULT_AETHERYTES))
    except (OSError, ValueError, KeyError, TypeError):
        return {}


def chapter_instance(table, target, aid):
    row = chapter_rows().get(aid)
    if not row or row['territory'] != table.territory or type(target) is not int:
        return None
    markers = [r for r in table.doc.get('aetherytes', ()) if r['aetheryteId'] == aid]
    if len(row['crystal']) != 1:
        return None
    instance = row['crystal'][0]['instanceId']
    # Lower Ishgard lacks crystal rows in the general NPC table. Match only
    # the four reviewed native placement targets in the HW crystal sheet.
    if not markers and table.territory == 418 and aid in (70, 80, 81, 82):
        return instance if target == (1 << 32) | instance else None
    if len(markers) != 1:
        return None
    n, = markers
    if n['instanceId'] != instance or n['handlerId'] != 0x50000 | aid:
        return None
    if target == (1 << 32) | instance:
        return instance
    spawned = table.spawned.get(target)
    if (table.entity_of.get(('aetheryte', instance)) == target and spawned
            and spawned[0] == 'aetheryte' and spawned[1] is n):
        return instance
    return None


def load_aetherytes(path=None):
    with open(path or DEFAULT_AETHERYTES, encoding='utf-8') as f:
        doc = json.load(f)
    base = {int(r['aetheryteId']): r for r in doc['aetherytes']}
    return {**chapter_rows(), **base} if path is None else base


def aethernet_precheck(rows, attuned, territory, src, dst):
    """(ok, reason). The E27 host guard first (it runs in Program.cs before the rules are called, so with OF_E27_TELEPORT=1 a wrong source
    territory is answered wrong-source-territory even when another rules check would also fail), then RunService.Aethernet's own order after
    the run/combat gates (which the front cannot see)."""
    a, b = rows.get(src), rows.get(dst)
    if a is not None and territory and a.get('territory') and a['territory'] != territory:
        return False, WRONG_SOURCE
    if a is None or b is None:
        return False, 'unknown-aetheryte'
    if not a.get('aethernetGroup') or a.get('aethernetGroup') != b.get('aethernetGroup') or src == dst:
        return False, 'not-same-network'
    if src not in attuned or dst not in attuned:
        return False, 'not-attuned'
    if not b.get('arrival'):
        return False, 'arrival-unresolved'
    return True, None


_ROWS = None


def aethernet_note(flow, src, dst, rows=None):
    global _ROWS
    if rows is None:
        if _ROWS is None:
            _ROWS = load_aetherytes()
        rows = _ROWS
    terr = int(getattr(getattr(flow, 'table', None), 'territory', 0) or 0)
    attuned = set(getattr(getattr(flow, 'mirror', None), 'attuned', ()) or ())
    ok, why = aethernet_precheck(rows, attuned, terr, src, dst)
    return 'E27 aethernet %d -> %d in territory %d: front predicts %s' % (src, dst, terr, 'accept' if ok else 'refuse (%s)' % why)


def replay(trace, rules, rows=None, attuned=(), territory=0):
    """Offline driver. trace = [(opcode, payload bytes)] client packets; rules(msg) -> travel-result dict (a stub in tests).
    Returns a list of (kind, data) events: ('rules', msg), ('send', Step), ('note', str), ('finish', handler)."""
    rows = rows if rows is not None else load_aetherytes()
    out, handler = [], None
    pending_aeth = 0
    for opcode, payload in trace:
        if opcode == tp.C_CLIENT_TRIGGER or opcode == tp.C_ACTION_REQUEST:
            m = tfl.client_message(opcode, payload)
            if m is None:
                out.append(('note', 'not a travel packet: %d' % opcode))
                continue
            out.append(('rules', m))
            r = rules(m)
            if m['op'] == 'teleport-query':
                pending_aeth = m['aetheryte']
                for s in teleport_reply_steps(r, pending_aeth):
                    out.append(('send', s))
            continue
        d = ep.decode_client(opcode, payload)
        if d is None:
            out.append(('note', 'undecoded %d' % opcode))
            continue
        if d['kind'] == 'Talk':
            handler = d['handler']
            out.append(('note', 'talk handler %#x aetheryte %s' % (handler, handler_aetheryte(handler))))
            continue
        if d['kind'] == 'return':
            src = handler_aetheryte(d['handler'])
            p = d['params']
            if src is not None and len(p) >= 2 and p[0] == MENU_AETHERNET and p[1]:
                out.append(('finish', d['handler']))          # finish first, then warp (event_flow._aetheryte_return order)
                ok, why = aethernet_precheck(rows, set(attuned), territory, src, int(p[1]))
                out.append(('note', 'precheck %s %s' % (ok, why)))
                m = {'type': 'travel-op', 'ctx': 0, 'op': 'aethernet', 'from': src, 'to': int(p[1])}
                out.append(('rules', m))
                r = rules(m)
                if not r.get('accepted'):
                    for s in teleport_reply_steps(r, int(p[1])):   # bridge_front.r_travel_result refusal path (code clamp identical)
                        out.append(('send', s))
            else:
                out.append(('finish', d['handler']))
                out.append(('note', 'menu return %s: no travel' % p))
    return out


def encode_talk(target, handler):
    """Test helper: 766 {u64 target, u32 handler, u32 0} (docs/original-client-event-packets.md section 2, MEASURED)."""
    return struct.pack('<QII', target, handler, 0)


def encode_return(handler, scene, params, status=0):
    """Test helper: 710 {handler, u16 scene, u8 status, u8 count, u32 params[2]} (16 B, MEASURED sender 0xa6c6f0)."""
    p = list(params)[:2] + [0] * (2 - len(params[:2]))
    return struct.pack('<IHBBII', handler, scene, status, len(params[:2]), *p)


def encode_action_request(typ, aid, seq=0, target=0, exec_=0):
    """Test helper: 473 32 B (MEASURED layout 0xa709c0)."""
    return struct.pack('<BBxxIHHHxxQI4x', exec_, typ, aid, seq, 0, 0, target, 0)
