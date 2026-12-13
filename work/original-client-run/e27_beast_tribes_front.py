"""E27 c5-sys-beast-tribes, front side (友好部族; switch OF_TRIBE=1, default off). ENGINEERING CHECK ONLY: nothing here was seen or
accepted by the client.

The rules host (src/Reimagined.OriginalFront/E27/BeastTribeHost.cs) keeps the reputation ledger and sends one
{"type": "tribe-result", ...} after an accepted quest-op accept / complete / abandon of a tribe quest. This module only turns it into
one log line. It never builds a client packet: the reputation display (角色 -> 評價, TC HowToPage 1442), the client's daily-quest
state and the tribe shops have no documented wire locally (OPEN, see work/e27/lanes/c5-sys-beast-tribes/STATUS.md). A refused
accept arrives as an ordinary quest-result accepted=false and is answered by the existing event code.

decode_complete_flag reads the documented QuestCompleteFlag 419 payload (docs/original-client-event-packets.md section 5: 8 B,
+0 quest u16 = row - 0x10000, +2 set/clear u8, +3 notify u8, +4/+6 marker ids) so tests can tie a tribe-result to the completion
packet the existing front already sends. No import-time side effects; the switch is read on every call.
"""
import os
import struct

SWITCH = 'OF_TRIBE'
RESULT = 'tribe-result'
S_QUEST_COMPLETE_FLAG = 419
QUEST_BASE = 0x10000


def on(env=None):
    env = os.environ if env is None else env
    return env.get(SWITCH) == '1'


def decode_complete_flag(payload):
    """419 payload -> dict(quest, set, notify, markers) or None when shorter than 8 bytes."""
    if payload is None or len(payload) < 8:
        return None
    q, set_bit, notify, m1, m2 = struct.unpack_from('<HBBHH', payload, 0)
    return {'quest': QUEST_BASE + q, 'set': set_bit, 'notify': notify, 'markers': (m1, m2)}


def describe(m):
    """One log line for a tribe-result (shape: BeastTribeHost.Result)."""
    op = m.get('op')
    head = 'TRIBE %s %s %s tribe %s %s' % (op, m.get('questId'), m.get('quest'), m.get('tribe'), m.get('tribeName'))
    bar = '%s/%s' % (m.get('reputation'), m.get('cap'))
    if op == 'complete':
        if m.get('credited'):
            before, after = m.get('rankBefore'), m.get('rank')
            rank = 'rank %s' % after if before == after else 'rank %s->%s' % (before, after)
            body = 'credited +%s %s %s' % (m.get('gained'), rank, bar)
        else:
            body = 'not credited (%s) rank %s %s' % (m.get('reason'), m.get('rank'), bar)
    else:
        body = 'rank %s %s' % (m.get('rank'), bar)
    return '%s %s left %s (not shown: display OPEN)' % (head, body, m.get('allowancesLeft'))


def on_host(bridge, m):
    """bridge_front.on_rules hook for type tribe-result: log only. Returns True when handled."""
    if m.get('type') != RESULT:
        return False
    bridge.L(describe(m))
    return True
