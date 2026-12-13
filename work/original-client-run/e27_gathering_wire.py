"""E27 wire-gathering (採集), front side. NEW file (work/e27/lanes/wire-gathering); rules side src/Reimagined.OriginalFront/E27/GatheringWireHost.cs.
ENGINEERING CHECK ONLY: nothing here was accepted by a running client.

Packets used (all layouts from docs/original-client-event-packets.md, built/decoded by the existing event_packets.py):
  C->S Talk 766 {u64 target, u32 handler, u32 0}                     MEASURED layout (section 3)
  C->S EventReturn 710 family {handler, scene u16, status u8, count, params}   MEASURED layout (section 3)
  S->C EventStart 721 / EventPlay 502 family / EventFinish 177       MEASURED layouts (section 2); finish echoes the start (section 0)
  S->C item delivery: the host's inv-loot message goes to the bridge's existing r_inv_loot (835 UpdateInventorySlot + 488 log rows 750/751)
What is NOT documented locally, so it stays OPEN and the path stays closed until a live measurement supplies it:
  OF_GATHER_HANDLER_TYPE  the event handler type (handler >> 16) of a gathering node's Talk 766. Unset = this module never consumes a packet.
                          A value equal to a known type (event_packets.HANDLER_TYPE: Quest, Warp, shops, ...) is refused.
  OF_GATHER_SCENE         the scene that opens the gathering window. Unset = an accepted open is finished at once ("window-unverified").
  OF_GATHER_SELECT_MAP    "slot=<i>,row=<j>": which EventReturn params carry the GatheringPointBase slot and the GatheringItem row.
                          Unset = a return in the gathering event closes it ("select-layout-unverified").
  The window's EventPlay params, multi-attempt windows, the order of the item update vs EventFinish (here: item first, implementation
  choice), whether nodes are client-placed or need ObjectSpawn kind 6, and node visibility per class are all OPEN.
Master switch OF_GATHER=1 (same name as the host's GatheringGate, default off). Every switch is read at call time; no import side effects.

GatherFront is pure (no sockets): on_client / on_host return Out(consumed, packets, host, notes, release). bridge_client / bridge_host
apply an Out to the live bridge (HOOKS.md P2 / P3): packets via br.c.ipc, host messages via br.link.send, loot via br.r_inv_loot,
release via br._conditions_release (the E15 never-stuck Conditions 792 after an EventFinish).
"""
import os
import sys
from collections import namedtuple

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import event_packets as ep   # noqa: E402

SWITCH = 'OF_GATHER'
HANDLER_TYPE_SWITCH = 'OF_GATHER_HANDLER_TYPE'
SCENE_SWITCH = 'OF_GATHER_SCENE'
SELECT_MAP_SWITCH = 'OF_GATHER_SELECT_MAP'
MESSAGE = 'gather-op'
RESULT = 'gather-result'
ATTR = 'e27_gather'                   # GatherFront instance on the bridge object
EV_TALK = ep.EVENT_TYPE['Talk']
FINISH_RESULT = 1                     # as event_flow.FINISH_RESULT (doc 6a uses 1; meaning open U4)

Step = namedtuple('Step', 'name opcode payload')
Out = namedtuple('Out', 'consumed packets host notes release')
NOT_OURS = Out(False, [], [], [], False)


def _env(env):
    return os.environ if env is None else env


def enabled(env=None):
    return _env(env).get(SWITCH, '0') == '1'


def _int(text):
    try:
        return int(str(text).strip(), 0)
    except (TypeError, ValueError):
        return None


def handler_type(env=None):
    """The measured gathering handler type, or None (unset, unparsable, out of range, or a type another flow owns)."""
    t = _int(_env(env).get(HANDLER_TYPE_SWITCH, ''))
    if t is None or not 0 < t <= 0xFFFF or t in ep.HANDLER_TYPE.values():
        return None
    return t


def scene(env=None):
    s = _int(_env(env).get(SCENE_SWITCH, ''))
    return s if s is not None and 0 <= s <= 0xFFFF else None


def select_map(env=None):
    """'slot=<i>,row=<j>' -> (i, j) param indices, or None."""
    raw = _env(env).get(SELECT_MAP_SWITCH, '')
    parts = dict(p.split('=', 1) for p in raw.replace(' ', '').split(',') if '=' in p)
    i, j = _int(parts.get('slot')), _int(parts.get('row'))
    if i is None or j is None or i < 0 or j < 0 or i == j:
        return None
    return i, j


class GatherFront:
    """One open gathering event at a time (the player can only be in one event)."""

    def __init__(self):
        self.active = None            # {ctx, handler, target, phase: opening|open|selecting}
        self.ctx = 0

    def _next_ctx(self):
        self.ctx += 1
        return self.ctx

    @staticmethod
    def _start(target, handler):
        return Step('EventStart', *ep.event_start(target, handler, EV_TALK, 0, 0))

    @staticmethod
    def _finish(handler):
        return Step('EventFinish', *ep.event_finish(handler, EV_TALK, FINISH_RESULT, 0))

    def _end(self, why, close=True):
        a, self.active = self.active, None
        host = [dict(type=MESSAGE, op='close', ctx=self._next_ctx(), instance=a['target'], reason=why)] if close else []
        return Out(True, [self._finish(a['handler'])], host, ['finish handler %#x (%s)' % (a['handler'], why)], True)

    # ------------------------------------------------------------ client -> server
    def on_client(self, opcode, payload, env=None):
        ht = handler_type(env)
        if ht is None or not enabled(env):
            return NOT_OURS
        try:
            d = ep.decode_client(opcode, payload)
        except Exception:      # a short or foreign packet is not ours; the existing paths see it unchanged
            return NOT_OURS
        if d is None:
            return NOT_OURS
        if d['kind'] == 'Talk' and (d['handler'] >> 16) == ht:
            target, handler = d['target'], d['handler']
            if self.active is not None:
                # never stuck: a second node click while one event is open is started and finished at once; the first stays open
                return Out(True, [self._start(target, handler), self._finish(handler)], [],
                           ['second gather click %#x while %#x is open: started and finished' % (handler, self.active['handler'])], True)
            ctx = self._next_ctx()
            self.active = dict(ctx=ctx, handler=handler, target=target, phase='opening')
            msg = dict(type=MESSAGE, op='open', ctx=ctx, target=target, handler=handler, point=handler & 0xFFFF,
                       objectType=d['object_type'])
            return Out(True, [self._start(target, handler)], [msg],
                       ['open handler %#x target %#x point %d (row = handler low 16 bits, INFERRED)' % (handler, target, handler & 0xFFFF)], False)
        if d['kind'] == 'return' and self.active is not None and d['handler'] == self.active['handler']:
            if self.active['phase'] != 'open':
                return Out(True, [], [], ['return for %#x in phase %s ignored' % (d['handler'], self.active['phase'])], False)
            sm = select_map(env)
            if sm is None:
                return self._end('select-layout-unverified')
            params = d['params']
            if max(sm) >= len(params):
                return self._end('select-params-short (%d params)' % len(params))
            ctx = self._next_ctx()
            self.active.update(ctx=ctx, phase='selecting')
            msg = dict(type=MESSAGE, op='select', ctx=ctx, instance=self.active['target'], slot=params[sm[0]], gatherRow=params[sm[1]])
            return Out(True, [], [msg], ['select slot %d row %d (params %s)' % (msg['slot'], msg['gatherRow'], params)], False)
        return NOT_OURS

    # ------------------------------------------------------------ rules host -> front
    def on_host(self, m, env=None):
        a = self.active
        op = m.get('op')
        if op == 'close':
            return Out(True, [], [], ['host closed %s' % m.get('instance')], False)
        if a is None or m.get('ctx') != a['ctx']:
            return Out(True, [], [], ['stale gather-result %s ctx %s ignored' % (op, m.get('ctx'))], False)
        if op == 'open':
            if not m.get('accepted'):
                return self._end('open refused: %s' % m.get('reason'), close=False)
            sc = scene(env)
            if sc is None:
                return self._end('window-unverified')
            a['phase'] = 'open'
            return Out(True, [Step('EventPlay', *ep.event_play(a['target'], a['handler'], sc, ()))], [],
                       ['window scene %d, members %s (EventPlay params OPEN: none sent)' %
                        (sc, [(x.get('slot'), x.get('gatherRow'), x.get('name')) for x in m.get('members', [])])], False)
        if op in ('select', 'retry'):
            why = 'one attempt per window (v1)' if m.get('accepted') else 'select refused: %s' % m.get('reason')
            return self._end(why)
        return Out(True, [], [], ['unknown gather-result op %r' % op], False)


# ---------------------------------------------------------------- live bridge adapter (HOOKS.md P2 / P3)
def _front(br):
    return br.__dict__.get(ATTR) or br.__dict__.setdefault(ATTR, GatherFront())


def _apply(br, out):
    for s in out.packets:
        br.c.ipc(s.name, s.payload, opcode=s.opcode)
    for n in out.notes:
        br.L('GATHER %s' % n)
    link = getattr(br, 'link', None)
    for h in out.host:
        if link is not None:
            link.send(**h)
        else:
            br.L('GATHER no rules link: %s not sent' % h.get('op'))
    if out.release:
        br._conditions_release('gather finish')


def bridge_client(br, op, p, env=None):
    """P2: True = a gathering packet, consumed. False (switch off, no handler type, not in world, not ours) = untouched."""
    if not enabled(env) or handler_type(env) is None:
        return False
    if not getattr(br, 'in_world', False) or getattr(br, 'zoning', False):
        gf = br.__dict__.get(ATTR)
        if gf is not None and gf.active is not None:     # the client dropped the event with the zone: close the host visit, send nothing
            a, gf.active = gf.active, None
            _apply(br, Out(True, [], [dict(type=MESSAGE, op='close', ctx=gf._next_ctx(), instance=a['target'], reason='zoning')],
                           ['zone change: visit %#x closed' % a['target']], False))
        return False
    gf = _front(br)
    out = gf.on_client(op, p, env)
    if not out.consumed:
        return False
    if out.host and getattr(br, 'link', None) is None and gf.active is not None and gf.active.get('phase') == 'opening':
        out = Out(True, out.packets + gf._end('no rules link', close=False).packets, [], out.notes + ['no rules link: finished'], True)
    _apply(br, out)
    return True


def bridge_host(br, m, env=None):
    """P3 (r_gather_result): the host's answer. Loot first (existing r_inv_loot), then the event packets."""
    gf = br.__dict__.get(ATTR)
    if gf is None:
        br.L('GATHER result without a front session ignored: %s' % m)
        return
    loot = m.get('loot')
    if loot:
        br.r_inv_loot(loot)
    _apply(br, gf.on_host(m, env))
