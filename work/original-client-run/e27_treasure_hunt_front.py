"""E27 c5-sys-treasure-hunt, front side: 尋寶 (挖掘) with 陳舊的地圖G1 (switch OF_TREASURE_HUNT=1, default off). ENGINEERING CHECK ONLY:
nothing here was seen or accepted by the client.

What this front does with the switch on (observe-only; the existing action path still answers the 473 exactly as with the switch off):
  on_client  a client ActionRequest 473 (docs/original-client-travel-packets.md table: u8 exec @0, u8 type @1, u32 id @4, ...; MEASURED
             builder 0xa709c0) that is 挖掘: type 1 id 1695 (Action row) or type 5 id 20 (GeneralAction row). Which of the two the TC client
             sends is OPEN (same question as Sprint, travel doc item 5), so both are accepted. It sends one
             {"type": "th-op", "op": "dig", ...} with the bridge's territory and position to the rules host
             (src/Reimagined.OriginalFront/E27/TreasureHuntHost.cs) and logs one line. 解讀 (type 1 id 1694 / type 5 id 19) is only
             logged: the map selection the client sends with it is not documented (OPEN), so no rules message is built.
  on_host    a {"type": "th-result"}: one log line, plus SystemLogMessage 488 (docs/original-client-inventory-packets.md 2.1 / summary 6:
             handler 0, LogMessage row, u8 count, u32 params; MEASURED layout, on-screen result INFERRED) when the host names a LogMessage
             row. No chest, enemy, map marker or inventory packet is built (OPEN, see work/e27/lanes/c5-sys-treasure-hunt/STATUS.md).
No import-time side effects; the switch is read on every call.
"""
import os
import struct

SWITCH = 'OF_TREASURE_HUNT'
C_ACTION_REQUEST = 473            # docs/original-client-travel-packets.md (MEASURED 0xa709c0)
ACTION_TYPE_ACTION, ACTION_TYPE_GENERAL = 1, 5   # travel_packets.py ACTION_TYPE_* (type 5 for GeneralAction rows is INFERRED there too)
DIG = {(ACTION_TYPE_ACTION, 1695), (ACTION_TYPE_GENERAL, 20)}        # Action 1695 / GeneralAction 20 挖掘 (MEASURED sheets)
DECIPHER = {(ACTION_TYPE_ACTION, 1694), (ACTION_TYPE_GENERAL, 19)}   # Action 1694 / GeneralAction 19 解讀 (MEASURED sheets)
MESSAGE = 'th-op'
RESULT = 'th-result'
OP_LOG_2 = 488                    # SystemLogMessage, 24 B, up to 2 params (inventory doc 2.1)


def on(env=None):
    env = os.environ if env is None else env
    return env.get(SWITCH) == '1'


def decode_action_request(op, payload):
    """{'type','id','seq','target'} of a C2S 473, or None (other opcode / short payload). Same layout as travel_packets.decode_action_request."""
    if op != C_ACTION_REQUEST or len(payload) < 0x18:
        return None
    _ex, typ, aid, seq = struct.unpack_from('<BBxxIH', payload, 0)
    tgt, = struct.unpack_from('<Q', payload, 0x10)
    return {'type': typ, 'id': aid, 'seq': seq, 'target': tgt}


def classify(d):
    """'dig', 'decipher' or None."""
    if d is None:
        return None
    k = (d['type'], d['id'])
    return 'dig' if k in DIG else 'decipher' if k in DECIPHER else None


def dig_message(ctx, territory, pos, in_duty=False):
    x, y, z = (float(v) for v in pos)
    return {'type': MESSAGE, 'op': 'dig', 'ctx': int(ctx), 'territory': int(territory), 'x': round(x, 4), 'y': round(y, 4), 'z': round(z, 4),
            'inDuty': bool(in_duty)}


def system_log(row, params=()):
    """(opcode, payload) of SystemLogMessage 488 (<= 2 params): +0 handler 0, +4 row, +8 u8 count, +0xc u32 params; 24 B."""
    params = list(params)
    if len(params) > 2:
        raise ValueError('488 holds at most 2 params')
    b = bytearray(24)
    struct.pack_into('<IIB', b, 0, 0, int(row), len(params))
    for i, p in enumerate(params):
        struct.pack_into('<I', b, 0xc + 4 * i, int(p) & 0xFFFFFFFF)
    return OP_LOG_2, bytes(b)


def _next_ctx(bridge):
    n = int(bridge.__dict__.get('th_ctx', 0)) + 1
    bridge.__dict__['th_ctx'] = n
    return n


def on_client(bridge, op, payload):
    """Hook at the top of bridge on_action. Never raises, never answers the client, never consumes the 473. Returns the message sent (tests)."""
    try:
        if op != C_ACTION_REQUEST or not on():
            return None
        kind = classify(decode_action_request(op, payload))
        if kind is None:
            return None
        if kind == 'decipher':
            bridge.L('TREASURE client 473 解讀 seen; map selection wire OPEN, nothing sent to the rules host')
            return None
        if getattr(bridge, 'link', None) is None or getattr(bridge, 'pos', None) is None:
            return None
        territory = int(bridge.a.territory)
        m = dig_message(_next_ctx(bridge), territory, bridge.pos, getattr(bridge, 'in_duty_zone', False))
        bridge.L('TREASURE client 473 挖掘 territory %d pos (%.1f, %.1f, %.1f): to the rules host; the action answer is unchanged'
                 % (territory, m['x'], m['y'], m['z']))
        bridge.link.send(**m)
        return m
    except Exception as e:      # a hook must never break the action path
        try:
            bridge.L('TREASURE action hook error %r (ignored)' % (e,))
        except Exception:
            pass
        return None


def on_host(bridge, m):
    """Hook of bridge on_rules for type 'th-result'. Logs, and sends 488 when the host names a LogMessage row. Returns (line, packet|None)."""
    try:
        if not on():
            return None, None
        pkt = None
        if m.get('log') is not None:
            pkt = system_log(m['log'], m.get('logParams') or ())
            bridge.c.ipc('SystemLogMessage', pkt[1], opcode=pkt[0])
        line = 'TREASURE host %s ctx %s: accepted=%s reason=%s log=%s %s phase=%s spot=%s' % (
            m.get('op'), m.get('ctx'), m.get('accepted'), m.get('reason'), m.get('log'), m.get('logParams'), m.get('phase'), m.get('spot'))
        bridge.L(line)
        return line, pkt
    except Exception as e:
        try:
            bridge.L('TREASURE host hook error %r (ignored)' % (e,))
        except Exception:
            pass
        return None, None
