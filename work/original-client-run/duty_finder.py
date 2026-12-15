"""E26-duty: the minimal Duty Finder path (OF_DUTY=1 and OF_DUTY_WIRE tokens finder-log / finder / finder-auto / finder-797 / finder-929).

ENGINEERING ONLY. No packet of the Duty Finder has ever been captured from or accepted by the client. Pure parsers and builders plus the
entry points duty_wire.py calls. With no finder token nothing here sends, logs or keeps state.

Evidence (work/e26/ref/duty.md section 3, work/e26/ref/protocol-map.md section 3.1):
  C2S 330 QueueDuties, 40 B: +0 u8, +8 u64 settings, +0x1A 5 x u16 ContentFinderCondition, +0x24 u8   offsets MEASURED-static, never seen live
  C2S 635 roulette 24 B; C2S 797 8 B (one u8; the client's own UpdateQueueState is among its callers); C2S 929 8 B (four unnamed callers)
                                                                                                 opcodes MEASURED-static, MEANING INFERRED
  S2C 871, >= 40 B: +0 u8, +1 u8, +2 u8, +8 u64, +0x10 u8, +0x13 bit 0, +0x14 5 x u32 CFC         offsets MEASURED-static, NAMES INFERRED
  S2C 388, >= 40 B: +0 u8, +2 u8, +8 u64, +0x10 u64, +0x1C u32 CFC                                offsets MEASURED-static, NAMES INFERRED
  Sequence register -> 871 {state 1} -> 388 {type 3, cfc}: REFERENCE (Kawari, international build), values INFERRED for TC.
  Whether 388 opens the "duty ready" window, what the client sends when the owner answers it, the meaning of +0x13 bit 0 (it prints
  LogMessage 7480), the length and use of S2C 120 (queue clear) and where "duty unlocked" lives in the client: all OPEN.

Tokens (independent; see duty_wire.TOKENS):
  finder-log   log 330 / 635 / 797 / 929 with their fields, send nothing
  finder       330 -> rules `duty-op register` (ctx FINDER_CTX) -> on `ready`: 871 then 388 -> wait
  finder-auto  with finder: commence at once on `ready` (no wait for a client answer)
  finder-797   with finder: a client 797 while waiting = withdraw   (off by default: the client may send 797 on its own after our 871)
  finder-929   with finder: a client 929 while waiting = commence   (off by default: meaning and payload byte unmeasured)
Without finder-auto / finder-929 the registration ends by timeout (OF_DUTY_FINDER_TIMEOUT_S, default 45): the `duty start` aid still works
while it waits (it commences the open registration).

Local state (bridge attribute duty_finder): idle -> registering -> ready-pending -> commencing -> idle. A withdraw is sent to the rules only
from registering / ready-pending (DutyHost's withdraw has no phase check and would drop an entered duty), on timeout, on a zone change that
is not the duty enter, and on disconnect. The state is reset when the withdraw is SENT: bridge_front.on_rules drops results while zoning.
"""
import os, struct, threading

FINDER_CTX = 0x4446                   # 'DF': tells finder results from the `duty start` aid (ctx 0)
C_QUEUE_DUTIES, C_QUEUE_ROULETTE, C_CANCEL, C_929 = 330, 635, 797, 929
S_QUEUE_UPDATE, S_NOTIFY = 871, 388
NAME_QUEUE_UPDATE, NAME_NOTIFY = 'ContentFinderUpdate', 'ContentFinderNotify'     # log names only (REF Kawari / FFCS), sent with explicit opcodes
DEFAULT_STATES = (1, 3, 1)            # 871 +0, 388 +0, 871 +0x13 bit 0. REFERENCE Kawari: 871 state 1 then 388 type 3; bit 0 INFERRED
STATES_ENV, TIMEOUT_ENV = 'OF_DUTY_FINDER_STATES', 'OF_DUTY_FINDER_TIMEOUT_S'
LOG_TOKENS = ('finder-log', 'finder')
IDLE, REGISTERING, READY, COMMENCING = 'idle', 'registering', 'ready-pending', 'commencing'


def states(env=None):
    """(871 state, 388 type, 871 +0x13 bit 0) from OF_DUTY_FINDER_STATES=a,b[,c] for the live A/B; a bad value keeps the default."""
    env = os.environ if env is None else env
    out = list(DEFAULT_STATES)
    try:
        for i, w in enumerate((env.get(STATES_ENV) or '').split(',')[:3]):
            if w.strip():
                out[i] = int(w.strip(), 0) & 0xFF
    except ValueError:
        return DEFAULT_STATES
    return tuple(out)


def timeout_s(env=None):
    env = os.environ if env is None else env
    try:
        return max(0.0, float(env.get(TIMEOUT_ENV) or 45))
    except ValueError:
        return 45.0


# ---------------------------------------------------------------- parsers (client -> server)
def parse_queue_duties(p):
    """C2S 330. None when shorter than 40 B."""
    if len(p) < 40:
        return None
    cfcs = struct.unpack_from('<5H', p, 0x1A)
    return dict(b0=p[0], settings=struct.unpack_from('<Q', p, 8)[0], cfcs=list(cfcs), b24=p[0x24], first=next((c for c in cfcs if c), 0))


def parse_cancel(p):
    return dict(b0=p[0] if p else None, raw=bytes(p[:8]).hex())


def parse_929(p):
    return dict(b0=p[0] if p else None, raw=bytes(p[:8]).hex())


def parse_roulette(p):
    return dict(b0=p[0] if p else None, raw=bytes(p[:24]).hex())


# ---------------------------------------------------------------- builders (server -> client)
def p_queue_update(state, class_job=0, b2=0, settings=0, b10=0, bit13=0, cfcs=()):
    """S2C 871, 40 B. Offsets MEASURED-static; the meanings (state, registered ClassJob, settings, 'began queue' bit, CFC list) are INFERRED."""
    b = bytearray(40)
    b[0] = state & 0xFF; b[1] = class_job & 0xFF; b[2] = b2 & 0xFF
    struct.pack_into('<Q', b, 8, settings & 0xFFFFFFFFFFFFFFFF)
    b[0x10] = b10 & 0xFF; b[0x13] = 1 if bit13 else 0
    for i, c in enumerate(list(cfcs)[:5]):
        struct.pack_into('<I', b, 0x14 + 4 * i, int(c) & 0xFFFFFFFF)
    return bytes(b)


def p_notify(kind, cfc, settings=0):
    """S2C 388, 40 B, every unlisted byte 0. +0 u8 (REF Kawari NotifyType 3), +8 u64 settings, +0x1C u32 CFC: offsets MEASURED-static, names INFERRED."""
    b = bytearray(40)
    b[0] = kind & 0xFF
    struct.pack_into('<Q', b, 8, settings & 0xFFFFFFFFFFFFFFFF)
    struct.pack_into('<I', b, 0x1C, int(cfc) & 0xFFFFFFFF)
    return bytes(b)


# ---------------------------------------------------------------- state + entry points
def _st(b):
    return b.__dict__.get('duty_finder') or {}


def state(b):
    return _st(b).get('state', IDLE)


def _log(b, text):
    b.L('FINDER ' + text)


def _send(b, name, opcode, payload, why):
    b.c.ipc(name, payload, opcode=opcode)
    _log(b, 'send %s(op %d, %d B) %s [layout offsets MEASURED-static, values INFERRED] (%s)' % (name, opcode, len(payload), payload.hex(), why))


def _cancel_timer(b):
    t = _st(b).get('timer')
    if t is not None:
        t.cancel()


def _reset(b, why):
    if b.__dict__.get('duty_finder') is None:
        return
    _cancel_timer(b)
    was = state(b)
    b.duty_finder = None
    if was != IDLE:
        _log(b, 'state %s -> idle (%s)' % (was, why))


def _withdraw(b, why, tell_client=True):
    """Rules withdraw of an open registration; only from registering / ready-pending. Resets the local state at once."""
    s = _st(b); was = s.get('state', IDLE)
    if was not in (REGISTERING, READY):
        return False
    cfc = s.get('cfc', 0)
    _reset(b, why)
    link = getattr(b, 'link', None)
    if link is not None:
        link.send(type='duty-op', ctx=FINDER_CTX, op='commence', answer='withdraw')
    _log(b, 'withdraw -> rules (registration of cfc %s ended: %s)' % (cfc, why))
    if tell_client:
        try:
            _send(b, NAME_QUEUE_UPDATE, S_QUEUE_UPDATE, p_queue_update(0), 'queue state 0 after the withdraw (INFERRED clear)')
        except Exception as e:   # noqa: BLE001
            _log(b, 'queue state 0 not sent: %r' % (e,))
    return True


def _commence(b, why):
    s = _st(b)
    if s.get('state') != READY:
        return False
    _cancel_timer(b)
    s['state'] = COMMENCING
    b.link.send(type='duty-op', ctx=FINDER_CTX, op='commence', answer='commence')
    _log(b, 'commence -> rules (%s)' % why)
    return True


def on_client(b, op, p, tk):
    """Client ops 330 / 635 / 797 / 929. True when a rules op was sent. The caller's flow is unchanged either way. Runs on the connection
    reader thread: the state is touched under the bridge lock, like on_result and the timeout (a 797 racing a commence must not withdraw)."""
    if not any(t in tk for t in LOG_TOKENS):
        return False
    with b.lock:
        return _on_client(b, op, p, tk)


def register_guide(b, cfc, tk):
    """Called under the event bridge lock. Require the regular manual ready check."""
    if cfc==56:
        flow=getattr(b,'evflow',None)
        if (not flow or flow.table.territory!=146 or not (flow.plans.get(65879) or {}).get('trial')
                or (flow.mirror.active.get(65879) or {}).get('seq')!=4):
            return False
    if (cfc not in (2,3,4,15,16,56,830) or 'finder' not in tk or 'finder-auto' in tk
            or b.__dict__.get('duty_director') is not None or state(b)!=IDLE
            or getattr(b,'link',None) is None or getattr(b,'zoning',False)):
        return False
    b.duty_finder = dict(state=REGISTERING, cfc=cfc, settings=0, timer=None)
    b.link.send(type='duty-op', ctx=FINDER_CTX, op='register', cfc=cfc)
    return True


def _on_client(b, op, p, tk):
    act = 'finder' in tk
    if op == C_QUEUE_DUTIES:
        q = parse_queue_duties(p)
        _log(b, 'client 330 QueueDuties len %d %s raw %s' % (len(p), q, bytes(p[:40]).hex()))
        if not act or q is None:
            return False
        if b.__dict__.get('duty_director') is not None or state(b) != IDLE:
            _log(b, '330 ignored: %s' % ('inside a duty' if b.__dict__.get('duty_director') is not None else 'a registration is %s' % state(b)))
            return False
        if not q['first']:
            _log(b, '330 ignored: no ContentFinderCondition at +0x1A (the layout is unmeasured: compare the raw bytes)')
            return False
        if getattr(b, 'link', None) is None:
            return False
        b.duty_finder = dict(state=REGISTERING, cfc=q['first'], settings=q['settings'], timer=None)
        b.link.send(type='duty-op', ctx=FINDER_CTX, op='register', cfc=q['first'])
        _log(b, '330 -> rules duty-op register cfc %d (ctx %#x)' % (q['first'], FINDER_CTX))
        return True
    if op == C_CANCEL:
        _log(b, 'client 797 (cancel candidate) len %d %s state %s' % (len(p), parse_cancel(p), state(b)))
        if act and 'finder-797' in tk:
            return _withdraw(b, 'client 797 (finder-797, INFERRED meaning)')
        return False
    if op == C_929:
        _log(b, 'client 929 (commence/withdraw candidate) len %d %s state %s' % (len(p), parse_929(p), state(b)))
        if act and 'finder-929' in tk:
            return _commence(b, 'client 929 (finder-929, INFERRED meaning)')
        return False
    if op == C_QUEUE_ROULETTE:
        _log(b, 'client 635 QueueRoulette len %d %s (not modelled: no rules op)' % (len(p), parse_roulette(p)))
    return False


def _timeout(b, token):
    with b.lock:
        s = _st(b)
        if s.get('token') is token and s.get('state') == READY:
            _withdraw(b, 'no answer in %.0f s (%s)' % (timeout_s(), TIMEOUT_ENV))


def on_result(b, m, tk):
    """duty-result hook (bridge lock held). True = a Duty Finder result, consumed. The `enter` result is never consumed: the existing
    path zones in. Results with another ctx are left alone, except that any accepted `enter` ends the local finder state."""
    if m.get('action') == 'enter' and m.get('accepted', True):
        _reset(b, 'duty entered')
        return False
    if m.get('ctx') != FINDER_CTX or 'finder' not in tk and b.__dict__.get('duty_finder') is None:
        return False
    op, ok = m.get('op'), bool(m.get('accepted', True))
    if op == 'register':
        s = _st(b)
        if s.get('state') != REGISTERING:
            if ok:      # a result for a registration this front no longer waits for: free the host
                b.link.send(type='duty-op', ctx=FINDER_CTX, op='commence', answer='withdraw')
                _log(b, 'stale register result: withdraw -> rules')
            return True
        if not ok or m.get('action') != 'ready':
            _reset(b, 'register refused: %s' % m.get('reason'))
            _send(b, NAME_QUEUE_UPDATE, S_QUEUE_UPDATE, p_queue_update(0), 'register refused (%s): queue state 0 (INFERRED)' % m.get('reason'))
            return True
        cfc = int(m.get('cfc') or s.get('cfc') or 0)
        s1, s2, bit = states()
        cj = int(getattr(getattr(b, 'a', None), 'char_class', 0) or 0)
        _send(b, NAME_QUEUE_UPDATE, S_QUEUE_UPDATE, p_queue_update(s1, cj, 0, s.get('settings', 0), 0, bit, [cfc]), 'registered cfc %d: state %d' % (cfc, s1))
        _send(b, NAME_NOTIFY, S_NOTIFY, p_notify(s2, cfc, s.get('settings', 0)), 'duty ready cfc %d: type %d' % (cfc, s2))
        s['state'] = READY; s['cfc'] = cfc
        if 'finder-auto' in tk:
            _commence(b, 'finder-auto: no wait for a client answer')
        else:
            t = timeout_s()
            if t > 0:
                token = object(); s['token'] = token
                tm = threading.Timer(t, _timeout, args=(b, token)); tm.daemon = True; s['timer'] = tm; tm.start()
            _log(b, 'waiting for the client answer (929 with finder-929, `duty start` aid, or withdraw after %.0f s)' % t)
        return True
    if op == 'commence':
        if not ok:
            _reset(b, 'commence refused: %s' % m.get('reason'))
            _send(b, NAME_QUEUE_UPDATE, S_QUEUE_UPDATE, p_queue_update(0), 'commence refused (%s): queue state 0 (INFERRED)' % m.get('reason'))
        return True      # a withdraw answer (action none) or a refusal; `enter` returned above
    return False


def on_zone(b, m):
    """Any zone change (bridge lock held). The duty enter ends the finder state; any other zone change withdraws an open registration
    (the launch point captured at register would be stale). The client is zoning: no packet is sent to it."""
    if b.__dict__.get('duty_finder') is None:
        return
    if m.get('_initZone') is not None:
        _reset(b, 'duty zone-in')
    elif not _withdraw(b, 'zone change to %s' % m.get('territory'), tell_client=False):
        _reset(b, 'zone change')


def on_close(b):
    if b.__dict__.get('duty_finder') is None:
        return
    if not _withdraw(b, 'disconnect', tell_client=False):
        _reset(b, 'disconnect')
