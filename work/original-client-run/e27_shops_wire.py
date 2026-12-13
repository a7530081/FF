"""E27 lane wire-shops: front entry points for the gil-shop window (work/e27/lanes/wire-shops/STATUS.md, HOOKS.md).

What is wired before this lane (HEAD): event_flow.EventFlow opens a GilShop window (scenes 0 then 10, flags 0x2001, REFERENCE Kawari), turns the
client's window requests into `shop-op` messages and the host's `shop-result` into the inventory/log/EventPlay reply. This module adds no
packet of its own and changes no answer. It is the measurement probe for the two shop items our packet docs leave open:
  U3   which family carries a window request (EventYield 147 family vs EventReturn 710 family; docs/original-client-event-packets.md:365),
  946  the 255-capacity EventPlay that a buy-back tab reply selects (recorder 1048 bytes vs Kawari 1052; event-packets.md:95).
Switch OF_E27_SHOPS_PROBE: only the exact value "1" enables, read at call time. Off (default) = every hook returns at once and the flow's
packets and notes are byte-identical (checked by e27_shops_replay_test.py). On = one `E27SHOPS {...}` line per request and per reply in
step.notes and the flow log; with OF_E27_SHOPS_PROBE_LOG=<path> the same JSON is appended to that file (path chosen by the operator).

Request forms (docs/original-client-event-packets.md 6b and event_flow._shop_request):
  [1, index, qty]      buy: ExecuteBuy builds it (MEASURED 0x163d700); the wire carrier is U3 (OPEN)
  [2, container, slot] sell: MEASURED on EventReturn 486 (E19 play-1796683808)
  [3, index]           buy-back: REFERENCE Kawari shop.rs, never measured on the TC client
Pure functions and a file append only: no sockets, no game state.
"""
import json
import os

import event_packets as ep

SWITCH = 'OF_E27_SHOPS_PROBE'
LOG_SWITCH = 'OF_E27_SHOPS_PROBE_LOG'
FAMILY = {'yield': 'EventYield 147 family', 'return': 'EventReturn 710 family'}
FORMS = {
    ep.SHOP_MODE_BUY: ('buy', 3, 'layout MEASURED (ExecuteBuy [1,index,count]); carrier U3 OPEN'),
    ep.SHOP_MODE_SELL: ('sell', 3, 'MEASURED E19 on EventReturn 486'),
    ep.SHOP_MODE_BUYBACK: ('buyback', 2, 'REFERENCE Kawari [3,index]; unmeasured on TC'),
}
EVENT_PLAY_946_SIZE = 'OPEN: recorder 1048 vs Kawari 1052 (docs/original-client-event-packets.md:95)'

# The exact one-line insertions HOOKS.md lists for event_flow.py. (anchor line, inserted line, 'before' | 'after'); each anchor must occur
# exactly once. e27_shops_replay_test.py applies them to an in-memory copy of event_flow.py when the integrator has not added them yet.
FRONT_HOOKS = (
    ("    stn = None",
     "e27sh = __import__('e27_shops_wire') if __import__('importlib.util').util.find_spec('e27_shops_wire') else None   "
     "# E27 wire-shops probe (every call is a no-op unless OF_E27_SHOPS_PROBE=1)", 'after'),
    ("        mode, a, b = (list(params) + [0, 0, 0])[:3]",
     "        if e27sh is not None: e27sh.on_request(self, s, step, params, via)   # E27 wire-shops probe (OF_E27_SHOPS_PROBE=1 only)", 'before'),
    ("            step.packets.append(pk('EventPlay', ep.event_play(s.target, s.handler, sc, params, SCENE_FLAG_SHOP)))",
     "        if e27sh is not None: e27sh.on_reply(self, s, step, params)   # E27 wire-shops probe (OF_E27_SHOPS_PROBE=1 only)", 'after'),
)


def enabled():
    return os.environ.get(SWITCH, '') == '1'


def classify(params):
    """The window request a param list stands for (labels above). Unknown modes and short lists are 'unknown' (the flow keeps the window)."""
    p = [int(x) for x in params]
    form = FORMS.get(p[0]) if p else None
    if form is None or len(p) < form[1]:
        return dict(op='unknown', params=p, label='not a documented shop request')
    op, n, label = form
    keys = {'buy': ('index', 'qty'), 'sell': ('container', 'slot'), 'buyback': ('index',)}[op]
    d = dict(op=op, label=label)
    d.update(zip(keys, p[1:n]))
    return d


def _emit(flow, step, rec):
    line = 'E27SHOPS ' + json.dumps(rec, ensure_ascii=False, sort_keys=True)
    step.notes.append(line)
    log = getattr(flow, 'log', None)
    if callable(log):
        log(line)
    path = os.environ.get(LOG_SWITCH, '')
    if path:
        with open(path, 'a', encoding='utf-8') as f:
            f.write(json.dumps(rec, ensure_ascii=False, sort_keys=True) + '\n')


def on_request(flow, s, step, params, via):
    """event_flow._shop_request hook (before the request is turned into a shop-op)."""
    if not enabled():
        return
    _emit(flow, step, dict(probe='e27-shops', dir='C->S', handler=int(s.handler), kind=s.kind, via=via, family=FAMILY.get(via, via),
                           count=len(params), params=[int(x) for x in params], request=classify(params)))


def on_reply(flow, s, step, params):
    """event_flow._shop_reply hook (after the reply packet is appended): which packet, opcode and size went back to the client."""
    if not enabled() or not step.packets:
        return
    name, opcode, payload = step.packets[-1]
    rec = dict(probe='e27-shops', dir='S->C', handler=int(s.handler), packet=name, opcode=int(opcode), size=len(payload), count=len(params),
               lead=[int(x) for x in list(params)[:2]], reply=flow.shop_reply)
    if name == 'EventPlay' and int(opcode) == ep.EVENT_PLAY[-1][1]:
        rec['size_note'] = EVENT_PLAY_946_SIZE
    _emit(flow, step, rec)


def apply_hooks(source):
    """event_flow.py text with FRONT_HOOKS inserted (unchanged when the import hook is already there). Raises if an anchor is not unique."""
    if 'e27_shops_wire' in source:
        return source
    newline = '\r\n' if '\r\n' in source else '\n'
    lines = source.replace('\r\n', '\n').split('\n')
    for anchor, insert, where in FRONT_HOOKS:
        hits = [i for i, l in enumerate(lines) if l == anchor]
        if len(hits) != 1:
            raise ValueError('hook anchor occurs %d times: %r' % (len(hits), anchor))
        i = hits[0] + (1 if where == 'after' else 0)
        lines.insert(i, insert)
    return newline.join(lines)
