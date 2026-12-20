"""E26-duty: the minimal Duty Finder path (OF_DUTY=1 and OF_DUTY_WIRE tokens finder-log / finder / finder-auto / finder-797 / finder-929).

Isolated CFC 4 run 6: the client sent 330, displayed a ready prompt after 871 / 388,
then replied with eight bytes on 929. First byte 0 was accept, 1 decline; the other
seven bytes were zero. 797 continued periodically after decline and even inside
the instance. In isolated run 7 immediate state 0 did not unblock requeue.
See work/codex/takeover3/sastasha-live7.md and work/e26/ref/duty.md section 3.
Other layouts, queue flags and the use of opcode 120 remain unconfirmed.

  finder-log   diagnostics only, no state changes
  finder       register on 330; wait for the client's ready decision for CFC 4
  finder-auto  opt in to automatic departure without a decision
  finder-797   legacy withdrawal experiment for other queues only
  finder-929   opt in to the same strict decision format for other queues
  finder-only-2 or finder-only-3   single-duty manual test, rejects mixed queues
Unanswered registrations expire after OF_DUTY_FINDER_TIMEOUT_S (default 45).

Local state (bridge attribute duty_finder): idle -> registering -> ready-pending -> commencing -> entering -> idle.
An accepted enter retains the registration until the bridge hands off to the zone. A withdraw is sent to the rules only
from registering / ready-pending, on decline, on timeout, on a zone change that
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
IDLE, REGISTERING, READY, COMMENCING, ENTERING = 'idle', 'registering', 'ready-pending', 'commencing', 'entering'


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


_HOST_TRIALS = {66: 1067, 72: 281}


def _finder_binding(s):
    # Bind the opted-in trial reply to the accepted server registration.
    if s.get('cfc') in _HOST_TRIALS and type(s.get('instance')) is int and s['instance'] > 0:
        return dict(cfc=s['cfc'], instance=s['instance'])
    return {}


def _withdraw(b, why, tell_client=True):
    """Rules withdraw of an open registration; only from registering / ready-pending. Resets the local state at once."""
    s = _st(b); was = s.get('state', IDLE)
    if was not in (REGISTERING, READY):
        return False
    cfc = s.get('cfc', 0)
    _reset(b, why)
    link = getattr(b, 'link', None)
    if link is not None:
        link.send(type='duty-op', ctx=FINDER_CTX, op='commence', answer='withdraw', **_finder_binding(s))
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
    b.link.send(type='duty-op', ctx=FINDER_CTX, op='commence', answer='commence', **_finder_binding(s))
    _log(b, 'commence -> rules (%s)' % why)
    return True


def on_client(b, op, p, tk):
    """Client ops 330 / 635 / 797 / 929. True when a rules op was sent. The caller's flow is unchanged either way. Runs on the connection
    reader thread: the state is touched under the bridge lock, like on_result and the timeout (a 797 racing a commence must not withdraw)."""
    if not any(t in tk for t in LOG_TOKENS):
        return False
    with b.lock:
        return _on_client(b, op, p, tk)


def _allowed_selection(tk, choices):
    """A follow-up probe accepts one matching choice only. Leave ordinary queues unchanged."""
    limits = [t for t in tk if t.startswith('finder-only-')]
    selected = [c for c in choices if c]
    if os.environ.get('OF_DUTY_LEVIATHAN_TRIAL') == '1' and selected != [72]:
        return False
    if any(c in _HOST_TRIALS for c in selected):
        return (len(selected) == 1 and not limits and 'finder' in tk and 'finder-929' in tk
                and 'finder-auto' not in tk and 'finder-797' not in tk)
    if not limits:
        return True
    if selected == [77]:
        from quest_trial import thunder_enabled
        return (limits == ['finder-only-77'] and thunder_enabled() and 'finder' in tk
                and 'finder-929' in tk and 'finder-auto' not in tk and 'finder-797' not in tk)
    return (len(limits) == 1 and len(selected) == 1 and selected[0] in (2, 3)
            and limits[0] == 'finder-only-%d' % selected[0]
            and 'finder-929' in tk and 'finder-auto' not in tk and 'finder-797' not in tk)


def register_guide(b, cfc, tk):
    """Called under the event bridge lock. Require the regular manual ready check."""
    if not _allowed_selection(tk, (cfc,)):
        return False
    if cfc==56:
        flow=getattr(b,'evflow',None)
        if (not flow or flow.table.territory!=146 or not (flow.plans.get(65879) or {}).get('trial')
                or (flow.mirror.active.get(65879) or {}).get('seq')!=4):
            return False
    if (cfc not in (2,3,4,15,16,56,830) or 'finder' not in tk or 'finder-auto' in tk
            or b.__dict__.get('duty_director') is not None or state(b)!=IDLE
            or not _can_receive(b)):
        return False
    b.duty_finder = dict(state=REGISTERING, cfc=cfc, settings=0, timer=None)
    b.link.send(type='duty-op', ctx=FINDER_CTX, op='register', cfc=cfc)
    return True


def _can_receive(b):
    """The bridge discards rules replies while out of world or changing zones."""
    link = getattr(b, 'link', None)
    return (link is not None and getattr(link, 'conn', b) is b
            and getattr(b, 'in_world', True) and not getattr(b, 'zoning', False))


def _trial_ready(b, tk, cfc):
    flow = getattr(b, 'evflow', None)
    registration = getattr(flow, 'moogle_registration' if cfc == 66 else 'leviathan_registration', None)
    return (registration is not None and getattr(flow, 'station_front', None) is b
            and _can_receive(b) and _allowed_selection(tk, (cfc,)) and registration())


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
        if not _allowed_selection(tk, q['cfcs']):
            _log(b, '330 ignored: expected one matching follow-up duty')
            return False
        if q['first'] in _HOST_TRIALS and not _trial_ready(b, tk, q['first']):
            _log(b, '330 ignored: CFC %d outside its quest stage or territory' % q['first'])
            return False
        if q['first'] == 77 and 'finder-only-77' in tk:
            flow = getattr(b, 'evflow', None)
            if (not flow or flow.open or flow.table.territory != 152 or not (flow.plans.get(69421) or {}).get('trial')
                    or (flow.mirror.active.get(69421) or {}).get('seq') != 5):
                _log(b, '330 ignored: CFC 77 requires the completed range event in territory 152')
                return False
        if not q['first']:
            _log(b, '330 ignored: no ContentFinderCondition at +0x1A (the layout is unmeasured: compare the raw bytes)')
            return False
        if not _can_receive(b):
            _log(b, '330 ignored: inactive connection or zoning')
            return False
        b.duty_finder = dict(state=REGISTERING, cfc=q['first'], settings=q['settings'], timer=None)
        b.link.send(type='duty-op', ctx=FINDER_CTX, op='register', cfc=q['first'])
        _log(b, '330 -> rules duty-op register cfc %d (ctx %#x)' % (q['first'], FINDER_CTX))
        return True
    if op == C_CANCEL:
        _log(b, 'client 797 (cancel candidate) len %d %s state %s' % (len(p), parse_cancel(p), state(b)))
        if act and 'finder-797' in tk and _st(b).get('cfc') != 4:
            return _withdraw(b, 'client 797 (finder-797, INFERRED meaning)')
        return False
    if op == C_929:
        _log(b, 'client 929 (commence/withdraw candidate) len %d %s state %s' % (len(p), parse_929(p), state(b)))
        if not act or state(b) != READY or not _can_receive(b):
            return False
        if _st(b).get('cfc') != 4 and 'finder-929' not in tk:
            return False
        if len(p) != 8 or any(p[1:]) or p[0] not in (0, 1):
            _log(b, '929 ignored: unrecognized ready answer')
            return False
        if p[0] == 1:
            return _withdraw(b, 'client 929 decline')
        cfc = _st(b).get('cfc')
        if cfc in _HOST_TRIALS and not _trial_ready(b, tk, cfc):
            return _withdraw(b, 'CFC %d stage changed before commence' % cfc)
        return _commence(b, 'client 929 accept')
    if op == C_QUEUE_ROULETTE:
        _log(b, 'client 635 QueueRoulette len %d %s (not modelled: no rules op)' % (len(p), parse_roulette(p)))
    return False


def _timeout(b, token):
    with b.lock:
        s = _st(b)
        if s.get('token') is token and s.get('state') == READY:
            _withdraw(b, 'no answer in %.0f s (%s)' % (timeout_s(), TIMEOUT_ENV))


def on_result(b, m, tk):
    """Consume Finder messages while holding the bridge lock. Valid enters go to the
    existing zone path. Opted-in trials also bind their ready and enter messages."""
    if m.get('action') == 'enter' and m.get('accepted', True):
        s = _st(b)
        cfc = s.get('cfc')
        if m.get('cfc') in _HOST_TRIALS or cfc in _HOST_TRIALS and m.get('ctx') == FINDER_CTX:
            if (m.get('ctx') != FINDER_CTX or m.get('op') != 'commence' or m.get('accepted') is not True
                    or s.get('state') != COMMENCING or cfc not in _HOST_TRIALS or m.get('cfc') != cfc
                    or m.get('territory') != _HOST_TRIALS[cfc] or type(m.get('instance')) is not int
                    or s.get('instance') != m.get('instance') or not _trial_ready(b, tk, cfc)):
                _log(b, 'ignored unpaired trial destination')
                return True
        # The bridge queues _duty_zone_in on a worker. Until on_zone takes over,
        # an IDLE state could withdraw this party on a duplicate ready.
        if m.get('territory') is None:
            _reset(b, 'enter without a destination')
        elif state(b) != IDLE:
            _cancel_timer(b)
            b.duty_finder['state'] = ENTERING
        return False
    if m.get('ctx') != FINDER_CTX or 'finder' not in tk and b.__dict__.get('duty_finder') is None:
        return False
    op, ok = m.get('op'), bool(m.get('accepted', True))
    if op == 'register':
        s = _st(b)
        owner = getattr(b, 'rules_player', None)
        previous, trial, sequence = getattr(b, '_last_trial_ready', (None, 0, 0))
        if (ok and m.get('action') == 'ready' and m.get('cfc') in _HOST_TRIALS and type(m.get('instance')) is int
                and owner == previous and m['cfc'] == trial and 0 < m['instance'] <= sequence):
            _log(b, 'ignored repeated trial registration')
            return True
        if s.get('state') != REGISTERING:
            # Only a genuinely orphaned ready can be released. A repeated result
            # must never withdraw the active prompt or a party already departing.
            if (ok and m.get('action') == 'ready' and state(b) == IDLE
                    and b.__dict__.get('duty_director') is None and _can_receive(b)):
                b.link.send(type='duty-op', ctx=FINDER_CTX, op='commence', answer='withdraw', **_finder_binding(m))
                _log(b, 'stale register result: withdraw -> rules')
            return True
        if not ok or m.get('action') != 'ready':
            _reset(b, 'register refused: %s' % m.get('reason'))
            _send(b, NAME_QUEUE_UPDATE, S_QUEUE_UPDATE, p_queue_update(0), 'register refused (%s): queue state 0 (INFERRED)' % m.get('reason'))
            return True
        if s['cfc'] in _HOST_TRIALS:
            # The instance must agree at ready and enter. Only the host can
            # register the eight-person trial, and no automatic answer is sent.
            if (m.get('cfc') != s['cfc'] or m.get('accepted') is not True
                    or m.get('territory') != _HOST_TRIALS[s['cfc']]
                    or type(m.get('instance')) is not int or m['instance'] <= 0 or not _trial_ready(b, tk, s['cfc'])):
                return _withdraw(b, 'invalid CFC %d ready registration' % s['cfc'])
            b._last_trial_ready = (owner, s['cfc'], m['instance'])
            s['instance'] = m['instance']
        cfc = int(m.get('cfc') or s.get('cfc') or 0)
        if cfc != s['cfc']:
            _log(b, 'ignored ready for cfc %d while registering cfc %d' % (cfc, s['cfc']))
            return True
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
            _log(b, 'waiting for the client answer (timeout %.0f s)' % t)
        return True
    if op == 'commence':
        # OPEN: before enter, a late withdrawal refusal with no identifying
        # fields is indistinguishable from a valid current departure refusal.
        if not ok and state(b) == COMMENCING:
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
    # bridge.close calls this outside the lock. Serialize with the reply timer.
    with b.lock:
        if not _withdraw(b, 'disconnect', tell_client=False):
            _reset(b, 'disconnect')
