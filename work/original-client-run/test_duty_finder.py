"""E26-duty engineering checks of duty_finder.py (the minimal Duty Finder path behind OF_DUTY_WIRE finder tokens) through the real
bridge_front hooks. No sockets or client. Ready replies reproduce the two observed choices from isolated run 6.
Run: python -B test_duty_finder.py"""
import os, struct, sys, time
from queue import Queue
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import duty_test_kit as kit  # noqa: E402
from duty_test_kit import bf, bridge, spawn, names, enter, enter_msg, settle, RETURN_ZONE, FINDER_CTX  # noqa: E402
import duty_finder as df  # noqa: E402
import duty_wire as dw  # noqa: E402

res = []
def check(n, c, detail=None):
    res.append((n, bool(c))); print(('PASS ' if c else 'FAIL ') + n + ('' if c or detail is None else ' :: %r' % (detail,)))


def q330(*cfcs, settings=0x2000, b0=0, b24=0):
    p = bytearray(40); p[0] = b0; struct.pack_into('<Q', p, 8, settings)
    struct.pack_into('<5H', p, 0x1A, *(list(cfcs) + [0] * 5)[:5]); p[0x24] = b24
    return bytes(p)


def result(op, ok=True, action='none', ctx=FINDER_CTX, **kw):
    m = {'type': 'duty-result', 'ctx': ctx, 'op': op, 'accepted': ok, 'reason': kw.pop('reason', None), 'action': action}
    m.update(kw)
    return m


def rules(b, m):
    with b.lock:
        b.r_duty_result(dict(m))


def finder(b, frm=0):
    """(opcode, payload) of the Duty Finder packets sent to the client."""
    return [(o, p) for n, o, p in b.c.sent[frm:] if o in (df.S_QUEUE_UPDATE, df.S_NOTIFY)]


READY = dict(action='ready', cfc=4, instance=1, territory=1036, state='registered', timeLimitMin=90, levelSync=18)
REGISTER = {'type': 'duty-op', 'ctx': FINDER_CTX, 'op': 'register', 'cfc': 4}
COMMENCE = {'type': 'duty-op', 'ctx': FINDER_CTX, 'op': 'commence', 'answer': 'commence'}
WITHDRAW = {'type': 'duty-op', 'ctx': FINDER_CTX, 'op': 'commence', 'answer': 'withdraw'}


def pending(tokens='finder', **envs):
    """A bridge whose finder registration is waiting for the client answer (330 -> register -> ready)."""
    kit.env(OF_DUTY='1', OF_DUTY_WIRE=tokens, **envs)
    b = bridge()
    b.on_client_ipc(330, q330(4))
    rules(b, result('register', **READY))
    return b


# ================================================================== 1. layouts
q = df.parse_queue_duties(q330(4, 56, settings=0x100002000, b0=1, b24=7))
check('330 parser: 40 B, +0 u8, +8 u64 settings, +0x1A 5 x u16 CFC, +0x24 u8; shorter = None',
      q == dict(b0=1, settings=0x100002000, cfcs=[4, 56, 0, 0, 0], b24=7, first=4) and df.parse_queue_duties(bytes(39)) is None)
check('330 parser: the first non-zero CFC is taken; all zero = 0', df.parse_queue_duties(q330(0, 0, 66))['first'] == 66 and df.parse_queue_duties(q330())['first'] == 0)
check('797 / 929 / 635 parsers keep the first byte and the raw bytes', df.parse_cancel(b'\x02' + bytes(7)) == dict(b0=2, raw='02' + '00' * 7)
      and df.parse_929(b'\x01' + bytes(7))['b0'] == 1 and df.parse_roulette(bytes(24))['raw'] == '00' * 24 and df.parse_cancel(b'')['b0'] is None)
u = df.p_queue_update(1, 7, 0, 0x2000, 0, 1, [4])
check('871 builder: 40 B, +0 state, +1 ClassJob, +8 u64 settings, +0x13 bit 0, +0x14 5 x u32 CFC, every other byte 0',
      len(u) == 40 and (u[0], u[1], u[2], u[0x10], u[0x13]) == (1, 7, 0, 0, 1) and struct.unpack_from('<Q', u, 8)[0] == 0x2000
      and struct.unpack_from('<5I', u, 0x14) == (4, 0, 0, 0, 0) and u[3:8] == bytes(5) and u[0x11:0x13] == bytes(2))
check('871 builder: state 0 with nothing else is 40 zero bytes; five CFCs fit', df.p_queue_update(0) == bytes(40)
      and struct.unpack_from('<5I', df.p_queue_update(2, cfcs=[1, 2, 3, 4, 56, 66]), 0x14) == (1, 2, 3, 4, 56))
n = df.p_notify(3, 4, 0x2000)
check('388 builder: 40 B, +0 type, +8 u64 settings, +0x1C u32 CFC, every other byte 0',
      len(n) == 40 and n[0] == 3 and struct.unpack_from('<Q', n, 8)[0] == 0x2000 and struct.unpack_from('<I', n, 0x1C)[0] == 4
      and n[1:8] == bytes(7) and n[0x10:0x1C] == bytes(12) and n[0x20:] == bytes(8))
check('defaults follow the reference sequence (871 state 1, 388 type 3) and OF_DUTY_FINDER_STATES overrides them; a bad value keeps the default',
      df.states({}) == (1, 3, 1) and df.states({'OF_DUTY_FINDER_STATES': '2,3'}) == (2, 3, 1) and df.states({'OF_DUTY_FINDER_STATES': '2, 4, 0'}) == (2, 4, 0)
      and df.states({'OF_DUTY_FINDER_STATES': 'x'}) == (1, 3, 1) and df.states({'OF_DUTY_FINDER_STATES': '0x4'}) == (4, 3, 1))
check('the finder opcodes are not in any existing handler or scramble set (no collision)',
      not ({330, 635, 797, 929} & (kit.zc.CLIENT_HANDLED | kit.zc.CLIENT_REPLIED)) and not ({871, 388} & kit.zc.SCRAMBLED)
      and dw.FINDER_OPS == (df.C_QUEUE_DUTIES, df.C_QUEUE_ROULETTE, df.C_CANCEL, df.C_929))

# ================================================================== 2. no finder token: nothing
for label, tk in (('OF_DUTY_WIRE unset', None), ('only spawnid,acs-late', 'spawnid,acs-late'), ('only finder-auto,finder-797,finder-929', 'finder-auto,finder-797,finder-929')):
    kit.env(OF_DUTY='1', OF_DUTY_WIRE=tk)
    b = bridge()
    for op, p in ((330, q330(4)), (635, bytes(24)), (797, bytes(8)), (929, bytes(8))):
        b.on_client_ipc(op, p)
    zones = []; b.zone_change = zones.append
    rules(b, result('register', **READY)); rules(b, result('commence', False, reason='not-registered')); rules(b, result('commence'))
    check('off (%s): the four client ops and finder-ctx results send nothing, log no FINDER line, keep no state' % label,
          b.c.sent == [] and b.link.msgs == [] and not any(l.startswith('FINDER') for l in b.logs) and b.__dict__.get('duty_finder') is None and not zones)
kit.env(OF_DUTY_WIRE='finder,finder-auto')
b = bridge(); b.on_client_ipc(330, q330(4))
check('off (OF_DUTY unset, tokens set): 330 does nothing', b.c.sent == [] and b.link.msgs == [] and not any(l.startswith('FINDER') for l in b.logs))

# ================================================================== 3. finder-log: decode and log only
kit.env(OF_DUTY='1', OF_DUTY_WIRE='finder-log')
b = bridge()
for op, p in ((330, q330(4, settings=0x2000)), (635, bytes(24)), (797, b'\x01' + bytes(7)), (929, b'\x02' + bytes(7))):
    b.on_client_ipc(op, p)
fl = [l for l in b.logs if l.startswith('FINDER')]
check('finder-log: one line per op with the decoded fields and raw bytes; nothing sent to the client or the rules',
      len(fl) == 4 and "'cfcs': [4, 0, 0, 0, 0]" in fl[0] and q330(4).hex() in fl[0] and 'client 635' in fl[1] and "'b0': 1" in fl[2] and "'b0': 2" in fl[3]
      and b.c.sent == [] and b.link.msgs == [] and b.__dict__.get('duty_finder') is None, fl)
rules(b, result('register', **READY))
check('finder-log: a finder-ctx result is not acted on (no 871 / 388)', finder(b) == [] and b.link.msgs == [])

# ================================================================== 4. finder: register -> ready -> 871, 388 -> wait
kit.env(OF_DUTY='1', OF_DUTY_WIRE='finder')
b = bridge()
b.on_client_ipc(330, q330(4, settings=0x2000))
check('finder: 330 -> exactly one rules `duty-op register` with the finder ctx 0x4446 and the CFC at +0x1A; nothing to the client yet',
      b.link.msgs == [REGISTER] and b.c.sent == [] and df.state(b) == df.REGISTERING)
b.on_client_ipc(330, q330(56))
check('finder: a second 330 while one is open is ignored', b.link.msgs == [REGISTER] and any('330 ignored: a registration is registering' in l for l in b.logs))
rules(b, result('register', **READY))
pk = finder(b)
check('finder: `ready` -> 871 {state 1, ClassJob 7, settings, bit 0, CFC 4} then 388 {type 3, CFC 4}, in that order, nothing else',
      pk == [(871, df.p_queue_update(1, 7, 0, 0x2000, 0, 1, [4])), (388, df.p_notify(3, 4, 0x2000))] and len(b.c.sent) == 2 and df.state(b) == df.READY, pk)
check('finder: no commence is sent on its own (await client reply, explicit aid or timeout)', b.link.msgs == [REGISTER])
n0 = len(b.c.sent)
b.on_client_ipc(929, b'\x02' + bytes(7)); b.on_client_ipc(797, bytes(8)); b.on_client_ipc(635, bytes(24))
check('finder: unknown 929 value and periodic 797 are only logged',
      b.link.msgs == [REGISTER] and len(b.c.sent) == n0 and df.state(b) == df.READY and any('client 929' in l for l in b.logs) and any('client 797' in l for l in b.logs))
# the `duty start` aid while waiting: the rules commence the open registration with ctx 0; the existing path zones in
zones = []; real_zone_in = bf.BridgeConn._duty_zone_in
ok = enter(b, enter_msg(ctx=0))
check('finder: an `enter` result with ctx 0 (the `duty start` aid) is not consumed: the client zones in, the finder state ends, no withdraw',
      ok and 'InitZone' in names(b, n0) and df.state(b) == df.IDLE and b.link.msgs == [REGISTER] and b.duty_director is not None)
b.on_client_ipc(330, q330(4))
check('finder: 330 inside a duty is ignored', b.link.msgs == [REGISTER] and any('330 ignored: inside a duty' in l for l in b.logs))
_ = df._st(b).get('timer')
check('finder: the wait timer was cancelled when the duty was entered', b.__dict__.get('duty_finder') is None)

b = pending(); n0 = len(b.c.sent)
ok = enter(b, enter_msg(ctx=FINDER_CTX))
check('finder: an `enter` result with the finder ctx is not consumed either (the existing path zones in)', ok and 'InitZone' in names(b, n0) and df.state(b) == df.IDLE)

b = pending()
rules(b, result('register', ctx=0, **READY)); rules(b, result('commence', False, ctx=0, reason='not-registered'))
check('finder: results with ctx 0 (test aid) are left to the existing code: no packet, state unchanged', len(finder(b)) == 2 and df.state(b) == df.READY)
df._reset(b, 'test end')

kit.env(OF_DUTY='1', OF_DUTY_WIRE='finder')
b = bridge(); b.on_client_ipc(330, q330(4))
rules(b, result('register', False, reason='duty-locked'))
check('finder: a refused register -> 871 state 0 (40 zero bytes), state idle, no further rules op',
      finder(b) == [(871, bytes(40))] and df.state(b) == df.IDLE and b.link.msgs == [REGISTER])
b.on_client_ipc(330, q330(4)); rules(b, result('register', **READY))
check('finder: after a refusal the next 330 registers again', b.link.msgs == [REGISTER, REGISTER] and df.state(b) == df.READY)
df._reset(b, 'test end')
b = bridge(); b.on_client_ipc(330, q330()); b.on_client_ipc(330, bytes(16))
check('finder: a 330 without a CFC at +0x1A, or shorter than 40 B, registers nothing (logged with the raw bytes)',
      b.link.msgs == [] and any('no ContentFinderCondition at +0x1A' in l for l in b.logs) and df.state(b) == df.IDLE)
b = bridge()
rules(b, result('register', **READY))
check('finder: a `ready` this front is not waiting for (stale) frees the host with a withdraw and sends nothing to the client',
      b.link.msgs == [WITHDRAW] and b.c.sent == [] and df.state(b) == df.IDLE)

# Isolated run 6. A real selection produced 330, then an eight-byte 929 reply.
# Keep input replay separate from the unverified client response to queue reset.
ACCEPT, DECLINE = bytes(8), bytes([1]) + bytes(7)
b = pending()
old = df._st(b)
n0 = len(b.c.sent)
for p in (b'', bytes(7), bytes(9), bytes(32), bytes([2])+bytes(7), bytes(7)+b'\x01', DECLINE[:-1]+b'\x01'):
    b.on_client_ipc(929, p)
check('finder: malformed and unknown replies do not answer the prompt',
      df.state(b) == df.READY and b.link.msgs == [REGISTER] and len(b.c.sent) == n0)
b.on_client_ipc(929, DECLINE)
b.on_client_ipc(929, DECLINE)
b.on_client_ipc(929, ACCEPT)
check('finder: decline is immediate, cancels the timer and clears the queue exactly once',
      old['timer'].finished.is_set() and df.state(b) == df.IDLE and b.link.msgs == [REGISTER, WITHDRAW]
      and finder(b, n0) == [(871, bytes(40))])
b.on_client_ipc(330, q330(4))
b.on_client_ipc(929, ACCEPT)
rules(b, result('commence', False, reason='not-registered'))
check('finder: no early accept, a late refusal cannot discard the new registration',
      df.state(b) == df.REGISTERING and b.link.msgs == [REGISTER, WITHDRAW, REGISTER])
rules(b, result('register', **READY))
current = df._st(b)
df._timeout(b, old['token'])
rules(b, result('register', **READY))
rules(b, result('commence', False, reason='not-registered'))
for p in (bytes(8), b'\0period!'):
    b.on_client_ipc(797, p)
check('finder: re-registration prompts once despite stale timer, stale results and periodic 797',
      df.state(b) == df.READY and df._st(b) is current and b.link.msgs == [REGISTER, WITHDRAW, REGISTER]
      and [op for op, _ in finder(b,n0)] == [871, 871, 388])
b.on_client_ipc(929, ACCEPT)
b.on_client_ipc(929, ACCEPT)
b.on_client_ipc(929, DECLINE)
rules(b, result('register', **READY))
df._timeout(b, current['token'])
check('finder: one accepted reply and one commence, no withdraw after departure',
      df.state(b) == df.COMMENCING and current['timer'].finished.is_set()
      and b.link.msgs == [REGISTER, WITHDRAW, REGISTER, COMMENCE])
ok = enter(b, enter_msg(ctx=FINDER_CTX))
rules(b, result('register', **READY))
b.on_client_ipc(929, DECLINE)
check('finder: normal enter survives duplicate ready and late decline',
      ok and df.state(b) == df.IDLE and b.duty_director is not None
      and b.link.msgs == [REGISTER, WITHDRAW, REGISTER, COMMENCE])

b = bridge()
b.zoning = True
b.on_client_ipc(330, q330(4))
b.zoning, b.in_world = False, False
b.on_client_ipc(330, q330(4))
b.in_world = True
b.link.conn = object()
b.on_client_ipc(330, q330(4))
check('finder: no new registration while incoming rules replies would be dropped',
      df.state(b) == df.IDLE and b.link.msgs == [])
b.link.conn = b
b.on_client_ipc(330, q330(4))
check('finder: the first registration after zoning works', df.state(b) == df.REGISTERING and b.link.msgs == [REGISTER])
df._reset(b, 'test end')

b = bridge()
b.on_client_ipc(330, q330(56))
rules(b, result('register', action='ready', cfc=56))
b.on_client_ipc(929, ACCEPT)
check('finder: other queues require explicit opt-in', df.state(b) == df.READY and len(b.link.msgs) == 1)
df._reset(b, 'test end')
b = pending('finder,finder-929')
b.on_client_ipc(929, DECLINE)
check('finder-929: decline never becomes commence', b.link.msgs == [REGISTER, WITHDRAW] and df.state(b) == df.IDLE)

# A late ready must not rewrite the requested CFC or dismiss a party while
# the bridge is waiting for its zone worker to run.
b = pending()
b.on_client_ipc(929, DECLINE)
b.on_client_ipc(330, q330(56))
n0 = len(b.c.sent)
rules(b, result('register', **READY))
check('finder: old CFC 4 ready leaves a fresh CFC 56 registration untouched',
      df.state(b) == df.REGISTERING and df._st(b)['cfc'] == 56 and finder(b, n0) == []
      and b.link.msgs == [REGISTER, WITHDRAW, dict(REGISTER, cfc=56)])
rules(b, result('register', action='ready', cfc=56))
check('finder: the matching ready still opens one prompt',
      df.state(b) == df.READY and df._st(b)['cfc'] == 56 and [op for op, _ in finder(b, n0)] == [871, 388])
df._reset(b, 'test end')

b = pending()
b.on_client_ipc(929, ACCEPT)
scheduled = Queue()
b._duty_zone_in = scheduled.put
rules(b, enter_msg(ctx=FINDER_CTX))
zone = scheduled.get(timeout=2)
n0 = len(b.c.sent)
rules(b, result('register', **READY))
rules(b, result('commence', False, reason='not-registered'))
b.on_client_ipc(330, q330(4))
check('finder: before the zone worker runs, duplicate ready, late refusal and re-register have no effect',
      df.state(b) == df.ENTERING and b.link.msgs == [REGISTER, COMMENCE] and finder(b, n0) == [])
real_zone_in(b, zone)
check('finder: the actual zone change ends the handoff without withdrawing',
      df.state(b) == df.IDLE and b.zoning and b.duty_director is not None and b.link.msgs == [REGISTER, COMMENCE])

b = pending()
b.on_client_ipc(929, ACCEPT)
rules(b, result('commence', action='enter', cfc=4))
check('finder: an enter missing its destination cannot leave a pending handoff',
      df.state(b) == df.IDLE and not b.zoning and b.link.msgs == [REGISTER, COMMENCE])

# ================================================================== 5. opt-in tokens
b = pending('finder,finder-929')
b.on_client_ipc(929, bytes(8))
check('finder-929: accept while waiting commences once',
      b.link.msgs == [REGISTER, COMMENCE] and df.state(b) == df.COMMENCING and (b.on_client_ipc(929, bytes(8)), b.link.msgs)[1] == [REGISTER, COMMENCE])
b.on_client_ipc(797, bytes(8))
check('finder-929 only: 797 still does nothing', b.link.msgs == [REGISTER, COMMENCE])
rules(b, result('commence', False, reason='duty-full'))
check('finder: a refused commence -> 871 state 0, state idle', finder(b)[-1] == (871, bytes(40)) and df.state(b) == df.IDLE)
b.on_client_ipc(330, q330(4))
rules(b, result('register', **READY))
check('finder: manual registration after a real departure refusal still works',
      df.state(b) == df.READY and b.link.msgs == [REGISTER, COMMENCE, REGISTER])
df._reset(b, 'test end')

b = pending('finder,finder-797'); n0 = len(b.c.sent)
b.on_client_ipc(797, bytes(8))
check('finder-797: periodic update does not cancel an active CFC 4 prompt',
      b.link.msgs == [REGISTER] and finder(b, n0) == [] and df.state(b) == df.READY)
b.on_client_ipc(929, DECLINE)
check('finder-797: only the explicit decline clears CFC 4',
      b.link.msgs == [REGISTER, WITHDRAW] and finder(b, n0) == [(871, bytes(40))] and df.state(b) == df.IDLE)
rules(b, result('commence'))
check('finder: the withdraw answer (accepted, action none) is consumed and sends nothing', len(b.c.sent) == n0 + 1 and b.link.msgs == [REGISTER, WITHDRAW])
b.on_client_ipc(797, bytes(8)); b.on_client_ipc(929, bytes(8))
check('finder-797: a 797 with no open registration sends nothing (a withdraw would drop an entered duty on the rules side)', b.link.msgs == [REGISTER, WITHDRAW])
b = bridge()
b.on_client_ipc(330, q330(56))
rules(b, result('register', action='ready', cfc=56))
b.on_client_ipc(797, bytes(8))
check('finder-797: explicit legacy opt-in still works on other queues',
      b.link.msgs == [dict(REGISTER, cfc=56), WITHDRAW] and df.state(b) == df.IDLE)
b = pending('finder,finder-797'); enter(b, enter_msg(ctx=0)); m0 = list(b.link.msgs)
b.on_client_ipc(797, bytes(8))
check('finder-797: a 797 inside the duty never withdraws', b.link.msgs == m0 and WITHDRAW not in m0)

kit.env(OF_DUTY='1', OF_DUTY_WIRE='finder,finder-auto')
b = bridge(); b.on_client_ipc(330, q330(4)); rules(b, result('register', **READY))
check('finder-auto: `ready` -> 871, 388, then commence at once (no timer)',
      [o for o, p in finder(b)] == [871, 388] and b.link.msgs == [REGISTER, COMMENCE] and df.state(b) == df.COMMENCING and df._st(b).get('timer') is None)
ok = enter(b, enter_msg(ctx=FINDER_CTX))
check('finder-auto: the enter result zones the client in through the existing path', ok and 'InitZone' in names(b) and df.state(b) == df.IDLE)

b = pending(OF_DUTY_FINDER_STATES='2,4,0')
check('OF_DUTY_FINDER_STATES=2,4,0: 871 state 2 without the bit, 388 type 4', finder(b) == [(871, df.p_queue_update(2, 7, 0, 0x2000, 0, 0, [4])), (388, df.p_notify(4, 4, 0x2000))])
df._reset(b, 'test end')

# ================================================================== 6. the registered-but-not-entered state never outlives its reason
b = pending(OF_DUTY_FINDER_TIMEOUT_S='0.15'); n0 = len(b.c.sent)
time.sleep(0.5); settle(b)
check('timeout: no answer in OF_DUTY_FINDER_TIMEOUT_S -> rules withdraw + 871 state 0, state idle',
      b.link.msgs == [REGISTER, WITHDRAW] and finder(b, n0) == [(871, bytes(40))] and df.state(b) == df.IDLE and any('no answer in' in l for l in b.logs))
b = pending('finder,finder-929', OF_DUTY_FINDER_TIMEOUT_S='0.15')
b.on_client_ipc(929, bytes(8)); time.sleep(0.4); settle(b)
check('timeout: never fires after a commence was sent', b.link.msgs == [REGISTER, COMMENCE] and df.state(b) == df.COMMENCING)
df._reset(b, 'test end')

b = pending(); n0 = len(b.c.sent)
b.zone_change(dict(RETURN_ZONE))
check('zone change that is not the duty enter: rules withdraw, state idle, no Duty Finder packet into the zoning client',
      b.link.msgs == [REGISTER, WITHDRAW] and finder(b, n0) == [] and df.state(b) == df.IDLE and 'InitZone' in names(b, n0))
kit.env(OF_DUTY='1', OF_DUTY_WIRE='finder')
b = bridge(); b.on_client_ipc(330, q330(4)); b.zone_change(dict(RETURN_ZONE))
check('zone change while the register answer is still out: withdraw is sent after the register (the rules handle them in order)',
      b.link.msgs == [REGISTER, WITHDRAW] and df.state(b) == df.IDLE)
b = pending('finder,finder-929'); b.on_client_ipc(929, bytes(8)); b.zone_change(dict(RETURN_ZONE))
check('zone change after a commence was sent: no withdraw (it could drop the entered duty), state idle', b.link.msgs == [REGISTER, COMMENCE] and df.state(b) == df.IDLE)
b = pending(); n0 = len(b.c.sent)
b.close()
check('disconnect: rules withdraw, state idle, nothing sent to the closed connection', b.link.msgs == [REGISTER, WITHDRAW] and len(b.c.sent) == n0 and df.state(b) == df.IDLE)
b = bridge(); b.close()
check('disconnect / zone change with no registration: nothing', b.link.msgs == [] and b.c.sent == [])
b = pending(); os.environ['OF_DUTY_WIRE'] = ''
b.zone_change(dict(RETURN_ZONE))
check('a registration opened with the token still ends cleanly when the token is cleared mid-session', b.link.msgs == [REGISTER, WITHDRAW] and df.state(b) == df.IDLE)

# Restrict the two follow-up probes both at the guide and in the normal queue.
for cfc in (2, 3):
    other = 5 - cfc
    tokens = {'finder', 'finder-929', 'finder-only-%d' % cfc}
    for extra in (set(), {'finder-only-%d' % other}, {'finder-auto'}, {'finder-797'}, {'finder-only-unknown'}):
        tk = tokens | extra
        b = bridge()
        check('guide rejects %s in %d-only mode %s' % (other, cfc, extra),
              not df.register_guide(b, other, tk) and not b.link.msgs)
        check('queue rejects another, mixed and repeated entries for %d with %s' % (cfc, extra),
              not any(df.on_client(b, 330, q330(*q), tk) for q in
                      ((other,), (4,), (cfc, other), (cfc, cfc), (other, cfc))) and not b.link.msgs)
        if extra:
            check('guide and queue reject contradictory scope %d %s' % (cfc, extra),
                  not df.register_guide(b, cfc, tk) and not df.on_client(b, 330, q330(cfc), tk) and not b.link.msgs)
    for resp, expected in ((1, WITHDRAW), (0, COMMENCE)):
        kit.env(OF_DUTY='1', OF_DUTY_WIRE=','.join(sorted(tokens)))
        b = bridge()
        b.on_client_ipc(330, q330(cfc))
        wanted = dict(REGISTER, cfc=cfc)
        rules(b, result('register', **dict(READY, cfc=cfc, territory=1035+cfc)))
        check('manual %d waits for player choice %d' % (cfc, resp), b.link.msgs == [wanted] and df.state(b) == df.READY)
        b.on_client_ipc(929, bytes([resp])+bytes(7))
        b.on_client_ipc(929, bytes([resp])+bytes(7))
        check('manual %d sends choice %d once' % (cfc, resp), b.link.msgs == [wanted, expected])
        b.close()

kit.env()
for k in ('OF_DUTY_INTRO', 'OF_DUTY_TERMINATE', 'OF_DUTY_DIRECTOR'):
    os.environ.pop(k, None)
bad = [n_ for n_, ok_ in res if not ok_]
print('%d/%d checks passed' % (len(res) - len(bad), len(res)))
sys.exit(1 if bad else 0)
