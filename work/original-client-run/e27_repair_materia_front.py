"""E27 lane wire-repair-materia: front side of 修理 (repair) and 魔晶石 (materia). Default off: OF_REPAIR=1 (literal) enables.

Nothing imports this module until the integrator adds the hooks of work/e27/lanes/wire-repair-materia/HOOKS.md; with the switch unset
every entry returns without sending anything. Rules side: src/Reimagined.OriginalFront/E27/RepairMateriaHost.cs (same message names).
Engineering code only: none of this was run against the client. Evidence labels and open items: the lane STATUS.md.

What is wired, and only with documented packets:
  * Talk 766 {u64 target, u32 handler, u32 0} (docs/original-client-event-packets.md 0.4, MEASURED) to a repair NPC (CustomTalk handler
    720915 "CmnDefNpcRepair_00019", data/original-client/npcs/*.json) is reported to the rules host as `e27-repair-npc`. OBSERVE ONLY: the
    talk is never answered here (CustomTalk is in event_flow.SCENE_UNSAFE_KINDS; the scene that opens the repair window is OPEN).
  * The host's `e27-repair-result` becomes 835 UpdateInventorySlot per changed slot (condition at +0x22, gil slot 2000/0) through the
    existing inventory_flow.reply_to_server_change (docs/original-client-inventory-packets.md 2.1) and updates the front's InventoryMirror.
What is NOT wired (OPEN): the client packet that asks for "repair this / repair all / self repair / meld / extract". REQUEST_DECODERS is
empty on purpose; register one decoder per measured packet (see `register_decoder`). No LogMessage line is sent (param encoding of
1385/1387/1394 unmeasured).
"""
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

SWITCH = 'OF_REPAIR'
C_TALK = 766
MSG_NPC, MSG_REPAIR, MSG_MELD, MSG_RESULT = 'e27-repair-npc', 'e27-repair', 'e27-meld', 'e27-repair-result'
CUSTOM_TALK_TYPE = 0x0B          # event_packets.HANDLER_TYPE['CustomTalk']
# MEASURED: handler ids and labels as in data/original-client/npcs/*.json (client-sheet CustomTalk names; 64 placements use 720915)
REPAIR_HANDLERS = {720915: 'CmnDefNpcRepair_00019'}
MATERIA_HANDLERS = {721253: 'CmnDefMateriaMeld_00357', 721070: 'CmnDefMateriaSlot_00174', 721071: 'CmnDefMateriaSlotTalk_00175',
                    720980: 'RegWilMaterialize_00084', 720981: 'RegWilMateriaCatalysts_00085', 721172: 'RegWilReduce_00276'}
# opcode -> fn(payload) -> rules message dict or None. EMPTY: no repair/materia request packet is documented locally (OPEN).
REQUEST_DECODERS = {}


def on(env=None):
    env = os.environ if env is None else env
    return env.get(SWITCH) == '1'


def classify(handler):
    """'repair' | 'materia' | None for an event handler id."""
    handler = int(handler)
    if handler in REPAIR_HANDLERS:
        return 'repair'
    if handler in MATERIA_HANDLERS:
        return 'materia'
    return None


def decode_talk(payload):
    """Talk 766: +0 target u64, +8 handler u32 (MEASURED layout, same as event_packets.decode_client)."""
    if len(payload) < 12:
        return None
    target, handler = struct.unpack_from('<QI', payload, 0)
    return {'target': target, 'handler': handler}


def npc_message(op, payload, env=None):
    """The rules message for a client packet at a repair NPC, or None. Materia NPC talks give None (nothing to tell the host yet)."""
    if op != C_TALK or not on(env):
        return None
    d = decode_talk(payload)
    if d is None or classify(d['handler']) != 'repair':
        return None
    return {'type': MSG_NPC, 'handler': int(d['handler']), 'target': int(d['target'])}


def register_decoder(opcode, fn, table=None):
    """Integrator entry after a live capture: fn(payload) -> {'type': 'e27-repair'|'e27-meld', 'ctx', 'key', 'mode', 'targets'} or None."""
    (REQUEST_DECODERS if table is None else table)[int(opcode)] = fn


def request_message(op, payload, env=None, table=None):
    """A client repair/materia request as a rules message, or None (always None until a decoder is registered)."""
    if not on(env):
        return None
    fn = (REQUEST_DECODERS if table is None else table).get(int(op))
    if fn is None:
        return None
    m = fn(payload)
    if not m or m.get('type') not in (MSG_REPAIR, MSG_MELD):
        return None
    if 'key' not in m and int(m.get('ctx', 0) or 0):
        m['key'] = 'ctx:%d' % int(m['ctx'])          # no key and no ctx: sent as is, the host refuses it (no-request-key)
    return m


def packets_for_result(m, log=None):
    """Packets for an `e27-repair-result`: accepted -> 835 per changed slot (inventory_flow.reply_to_server_change); refused -> []."""
    import inventory_flow as flow
    if m.get('type') != MSG_RESULT:
        return []
    return flow.reply_to_server_change(dict(m, equippedChanged=False), log=log)


def on_client(bridge, op, payload):
    """Hook of bridge _events_client (observe only). Never raises, never answers the client, never consumes the packet."""
    try:
        if not on() or getattr(bridge, 'link', None) is None:
            return
        m = npc_message(op, payload) or request_message(op, payload)
        if m is not None:
            bridge.L('REPAIR %s -> rules %s' % (op, m))
            bridge.link.send(**m)
    except Exception as e:          # a hook must never break the event answer
        try:
            bridge.L('REPAIR hook error %r (ignored)' % (e,))
        except Exception:
            pass


def on_rules(bridge, m):
    """Hook for the rules message `e27-repair-result` (bridge r_e27_repair_result). True when handled."""
    if not on() or m.get('type') != MSG_RESULT:
        return False
    if m.get('accepted') and getattr(bridge, 'inv_mirror', None) is not None:
        bridge.inv_mirror.apply(m.get('changed', []))
    seq = packets_for_result(m, bridge.L)
    bridge._inv_send(seq)
    bridge.L('REPAIR result %s %s -> %s' % (m.get('key'), 'accepted' if m.get('accepted') else 'refused: %s' % m.get('reason'),
                                            [n for n, _, _ in seq]))
    return True
