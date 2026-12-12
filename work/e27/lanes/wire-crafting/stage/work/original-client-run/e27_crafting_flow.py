"""E27 wire-crafting (製作), front entry point. Lane folder work/e27/lanes/wire-crafting (HOOKS.md, STATUS.md).

Default off: every entry point first tests on() (env OF_CRAFT=1, read at call time). Off = the bridge behaves exactly as without this module:
on_command() returns False (the command falls through unchanged), on_result()/on_state() hand the message to the bridge's r_unknown.

What exists (engineering only, never run against the client):
  - Trigger: a labelled TEST AID control-file command 'craft start <recipeId>' | 'craft complete' | 'craft cancel' | 'craft sync'
    (bridge.command). No client crafting request is decoded in docs/original-client-*-packets.md (Synthesis window, craft actions,
    CraftingLog 109 layout: OPEN), and chat 674 was never seen in a log (docs/original-client-features.md:29), so the control file is the
    only trigger this module offers.
  - Output for an accepted 'complete': one UpdateInventorySlot 835 per changed slot (docs/original-client-inventory-packets.md 4.5, applied at
    once, MEASURED handler 0xa833f0) through inventory_flow.reply_to_server_change, the same path the E13 server-side test aid uses. No 836
    ack: the client did not request the change.
  - Optional chat lines (second switch OF_CRAFT_LOG_LINES=1, default off, like OF_COFFER_LOOT_LINE): SystemLogMessage 488/598 with the
    LogMessage rows below. Row text is MEASURED (LogMessage_0_tc.exd Column0); that the original server sends these rows for synthesis, and
    the parameter order (item = IntegerParameter(1), count = IntegerParameter(2), by analogy with rows 750/751), are INFERRED.

The rules host (src/Reimagined.OriginalFront/E27/CraftingWire.cs) owns the attempt id; the front never sends success, item or quantity.
"""
import os

import inventory_flow as flow
import inventory_packets as ip

SWITCH = 'OF_CRAFT'
LOG_SWITCH = 'OF_CRAFT_LOG_LINES'

# LogMessage rows (TC LogMessage_0_tc.exd Column0, text MEASURED; use for synthesis INFERRED). Subject = player param.
LOG_START = 1150          # 「<you>開始製作「<item>」。」
LOG_START_QTY = 1151      # 「<you>開始製作「<item>」×<n>。」
LOG_SUCCESS = 1156        # 「<you>製作「<item>」成功！」
LOG_SUCCESS_QTY = 1157    # 「<you>製作「<item>」×<n>成功！」
LOG_FAILED = 1160         # 「<you>製作失敗了……」 (no failure path exists: progress/durability rules are OPEN)
LOG_CANCELLED = 1161      # 「<you>中止了製作作業。」
LOG_BAG_FULL = 1134       # 「<you>的背包已滿，無法進行製作作業。」
LOG_MATERIALS = 1144      # 「素材不足，無法進行製作作業。」 (1145 crystals / 1146 both: the rules do not tell them apart yet)
REFUSAL_ROW = {'bag-full': LOG_BAG_FULL, 'materials': LOG_MATERIALS}


def on():
    return os.environ.get(SWITCH) == '1'


def log_lines_on():
    return on() and os.environ.get(LOG_SWITCH) == '1'


class CraftState:
    """Front-side view of the host's attempt (the host is authoritative). ctx values are front-owned, one per craft-op."""

    def __init__(self):
        self.attempt = 0
        self.recipe = 0
        self.phase = 'idle'
        self.ctx = 0
        self.pending = {}

    def next_ctx(self):
        self.ctx += 1
        return self.ctx


def state(bridge):
    st = bridge.__dict__.get('e27_craft')
    if st is None:
        st = bridge.__dict__['e27_craft'] = CraftState()
    return st


def parse_command(cmd):
    """'craft start <recipeId>' / 'craft complete' / 'craft cancel' / 'craft sync' -> dict, else None."""
    w = (cmd or '').split()
    if w[:1] != ['craft'] or len(w) < 2:
        return None
    if w[1] == 'start' and len(w) == 3 and w[2].isdigit() and int(w[2]) > 0:
        return {'op': 'start', 'recipeId': int(w[2])}
    if w[1] in ('complete', 'cancel', 'sync') and len(w) == 2:
        return {'op': w[1]}
    return None


def request(st, parsed):
    """The JSON message for the rules host. complete/cancel name the host's attempt id; nothing else is claimed."""
    if parsed['op'] == 'sync':
        return {'type': 'craft-sync'}
    ctx = st.next_ctx()
    msg = {'type': 'craft-op', 'ctx': ctx, 'op': parsed['op']}
    if parsed['op'] == 'start':
        msg['recipeId'] = parsed['recipeId']
    else:
        msg['attempt'] = st.attempt
    st.pending[ctx] = parsed['op']
    return msg


def on_command(bridge, cmd):
    """Hook in bridge.command(): True = handled (TEST AID). Off, or not a craft command: False and nothing happens."""
    if not on() or (cmd or '').split()[:1] != ['craft']:
        return False
    parsed = parse_command(cmd)
    if parsed is None:
        bridge.L("CRAFT TESTAID usage: craft start <recipeId> | craft complete | craft cancel | craft sync")
        return True
    if getattr(bridge, 'link', None) is None:
        bridge.L('CRAFT TESTAID %s: no rules link' % cmd)
        return True
    msg = request(state(bridge), parsed)
    bridge.link.send(**msg)
    bridge.L('CRAFT TESTAID -> %s' % (msg,))
    return True


def _log_line(row, params):
    op, payload = ip.system_log_message(row, params)
    return ('SystemLogMessage', op, payload)


def packets_for_result(m, log=None, log_lines=None):
    """[(name, opcode, payload)] for one craft-result. Accepted complete: 835 per changed slot (+ success line when log_lines).
    Accepted start/cancel and refusals: no slot change; only the optional chat line."""
    if log_lines is None:
        log_lines = log_lines_on()
    out = []
    op = m.get('op')
    item, qty = int(m.get('item') or 0), int(m.get('qty') or 0)
    wire_item = item + (flow.HQ_OFFSET if m.get('hq') else 0)
    if m.get('accepted'):
        if op == 'complete':
            out.extend(flow.reply_to_server_change({'accepted': True, 'changed': m.get('changed', [])}, log=log))
            if log_lines and item:
                out.append(_log_line(LOG_SUCCESS, [wire_item]) if qty == 1 else _log_line(LOG_SUCCESS_QTY, [wire_item, qty]))
        elif op == 'start' and log_lines and item:
            out.append(_log_line(LOG_START, [item]) if qty <= 1 else _log_line(LOG_START_QTY, [item, qty]))
        elif op == 'cancel' and log_lines:
            out.append(_log_line(LOG_CANCELLED, []))
    elif log_lines and m.get('reason') in REFUSAL_ROW:
        out.append(_log_line(REFUSAL_ROW[m['reason']], []))
    return out


def on_result(bridge, m):
    """bridge.r_craft_result. Off: the message is logged as unhandled, exactly as before the hook."""
    if not on():
        return bridge.r_unknown(m)
    st = state(bridge)
    asked = st.pending.pop(m.get('ctx'), None)
    if asked is None:
        bridge.L('CRAFT result for an unknown ctx %s ignored' % m.get('ctx'))
        return None
    if m.get('accepted'):
        st.phase = m.get('phase', st.phase)
        if asked == 'start':
            st.attempt, st.recipe = int(m.get('attempt') or 0), int(m.get('recipeId') or 0)
        mirror = getattr(bridge, 'inv_mirror', None)
        if asked == 'complete' and mirror is not None:
            mirror.apply(m.get('changed', []), None)
    seq = packets_for_result(m, bridge.L)
    if seq:
        bridge._inv_send(seq)
    bridge.L('CRAFT %s %s -> %s' % (asked, 'accepted' if m.get('accepted') else 'refused: %s' % m.get('reason'), [n for n, _, _ in seq]))
    return seq


def on_state(bridge, m):
    """bridge.r_craft_state (answer to 'craft sync')."""
    if not on():
        return bridge.r_unknown(m)
    st = state(bridge)
    st.attempt, st.recipe, st.phase = int(m.get('attempt') or 0), int(m.get('recipeId') or 0), m.get('phase', 'idle')
    bridge.L('CRAFT state %s' % (m,))
    return None
