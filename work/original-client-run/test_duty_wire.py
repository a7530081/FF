"""E26-duty engineering checks of duty_wire.py and its bridge_front / zone_c hooks (OF_DUTY_WIRE tokens spawnid, acs-late; CT 819).
No sockets, no client: nothing here says what the client does with these packets.
Run: python -B test_duty_wire.py"""
import inspect, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import duty_test_kit as kit  # noqa: E402
from duty_test_kit import bf, zc, e3, bridge, ct, spawn, director_of, spawns, acs, names, enter, enter_msg, settle, LEAVE, RETURN_ZONE  # noqa: E402
import duty_wire as dw  # noqa: E402
import duty_director as dd  # noqa: E402

res = []
def check(n, c, detail=None):
    res.append((n, bool(c))); print(('PASS ' if c else 'FAIL ') + n + ('' if c or detail is None else ' :: %r' % (detail,)))

H4 = 0x80030004          # Sastasha: InstanceContent row 4 (data/original-client/duties/cfc-4.json)


def replay(b):
    """One session through the real hooks: field zone change, duty results of both ctx values, the four Duty Finder client ops, duty enter,
    spawn, CT 801, FinishZoning, CT 819 (p1 0 and 1), leave, the return zone, spawn, disconnect."""
    b.zone_change({'territory': 140, 'x': 1.0, 'y': 2.0, 'z': 3.0, 'rot': 0.0}); spawn(b)
    with b.lock:
        b.r_duty_result({'type': 'duty-result', 'ctx': 0, 'op': 'register', 'accepted': True, 'action': 'ready', 'cfc': 4})
        b.r_duty_result({'type': 'duty-result', 'ctx': kit.FINDER_CTX, 'op': 'register', 'accepted': True, 'action': 'ready', 'cfc': 4})
        b.r_duty_result({'type': 'duty-result', 'ctx': kit.FINDER_CTX, 'op': 'commence', 'accepted': False, 'reason': 'not-registered', 'action': 'none'})
    q = bytearray(40); struct.pack_into('<5H', q, 0x1A, 4, 0, 0, 0, 0)
    for op, p in ((330, bytes(q)), (635, bytes(24)), (797, bytes(8)), (929, b'\x01' + bytes(7))):
        b.on_client_ipc(op, p)
    enter(b); spawn(b)
    b._duty_client_trigger(ct(801, 0)); b._duty_client_trigger(ct(e3.TRIGGER_FINISH_ZONING))
    b._duty_client_trigger(ct(819, 0)); b._duty_client_trigger(ct(819, 1))
    with b.lock:
        b.r_duty_result(dict(LEAVE))
    b.zone_change(dict(RETURN_ZONE)); spawn(b)
    b._duty_client_trigger(ct(e3.TRIGGER_FINISH_ZONING))
    b._duty_client_trigger(ct(819, 0))          # no director any more: ignored
    b.close()
    settle(b)
    return list(b.c.sent), list(b.link.msgs), list(b.logs), dict(b.c.zs.chara)


def trace(with_module, **envs):
    kit.env(**envs)
    keep = bf.dwr
    if not with_module:
        bf.dwr = None
    try:
        return replay(bridge())
    finally:
        bf.dwr = keep


# ================================================================== 0. tokens
kit.env()
check('tokens: unset = empty; OF_DUTY_WIRE without OF_DUTY=1 = empty (read per call)',
      dw.tokens() == frozenset() and dw.tokens({'OF_DUTY_WIRE': 'spawnid'}) == frozenset() and dw.tokens({'OF_DUTY': '0', 'OF_DUTY_WIRE': 'spawnid'}) == frozenset())
check('tokens: comma list, case and blanks ignored, unknown words reported',
      dw.tokens({'OF_DUTY': '1', 'OF_DUTY_WIRE': ' SpawnId, acs-late,,bogus '}) == {'spawnid', 'acs-late', 'bogus'}
      and dw.unknown_tokens({'OF_DUTY': '1', 'OF_DUTY_WIRE': 'spawnid,bogus'}) == ['bogus'] and dw.on('acs-late', {'OF_DUTY': '1', 'OF_DUTY_WIRE': 'acs-late'}))
check('director_handler: (0x8003 << 16) | InstanceContent row from the duty file; 0 for a missing file, never raises',
      dw.director_handler(4) == H4 == dd.handler_id(dd.load_duty_info(4)['row']) and dw.director_handler(999999) == 0 and dw.director_handler('x') == 0)

# ================================================================== 1. off = byte-identical (module present vs bridge_front.dwr = None)
base = bridge().c.zs.chara
p0 = zc.p_player_spawn(base)
check('zone_c.p_player_spawn: without the key CommonSpawn +0x40 is 0 and the packet is 664 B', len(p0) == 664 and director_of(p0) == 0)
p1 = zc.p_player_spawn(dict(base, director=H4))
check('zone_c.p_player_spawn: the key changes exactly the 4 bytes at packet offset 0x60', director_of(p1) == H4 and p0[:0x60] == p1[:0x60] and p0[0x64:] == p1[0x64:])
for label, envs in (('OF_DUTY=1, OF_DUTY_WIRE unset', dict(OF_DUTY='1')),
                    ('OF_DUTY=1, OF_DUTY_WIRE empty', dict(OF_DUTY='1', OF_DUTY_WIRE='')),
                    ('OF_DUTY=1, only finder sub-tokens (no finder / finder-log)', dict(OF_DUTY='1', OF_DUTY_WIRE='finder-auto,finder-797,finder-929')),
                    ('OF_DUTY unset, OF_DUTY_WIRE=spawnid,acs-late,finder,finder-auto', dict(OF_DUTY_WIRE='spawnid,acs-late,finder,finder-auto'))):
    w = trace(True, **envs); n = trace(False, **envs)
    same = [w[i] == n[i] for i in range(4)]
    check('off-identity (%s): packets, rules messages, log lines and spawn data equal with and without the module (%d packets, %d messages, %d log lines)'
          % (label, len(n[0]), len(n[1]), len(n[2])), all(same), same)
w = trace(True, OF_DUTY='1')
sent, msgs, logs, chara = w
nm = [x[0] for x in sent]
iz = [i for i, x in enumerate(nm) if x == 'InitZone']
check('off: the replay really ran the duty (3 zone changes, 3 PlayerSpawn, ACS 100 right after the duty InitZone, 834, commence)',
      len(iz) == 3 and len([x for x in nm if x == 'PlayerSpawn']) == 3 and nm[iz[1] + 1] == 'ActorControlSelf' and acs(sent[iz[1] + 1:iz[1] + 2]) == [(100, H4, 4, 0, 0)]
      and 'DirectorVars' in nm and (109, H4, 0x40000001, 5400, 0) in acs(sent), nm)
check('off: every PlayerSpawn carries director 0 and no DUTYWIRE / FINDER line is logged',
      [director_of(p) for n_, o, p in sent if n_ == 'PlayerSpawn'] == [0, 0, 0] and not any(l.startswith(('DUTYWIRE', 'FINDER')) for l in logs) and 'director' not in chara)
check('CT 819 inside the duty (p1 0, then p1 1): one rules `duty-op leave mode=alone` each; outside a duty: nothing',
      msgs == [{'type': 'duty-op', 'ctx': 0, 'op': 'leave', 'mode': 'alone'}] * 2, msgs)
check('CT 819 is logged with p1 (the forced byte) each time it arrives in a duty',
      sum('DIRECTOR client CT 819 p1 0x0' in l for l in logs) == 2 and sum('DIRECTOR client CT 819 p1 0x1' in l for l in logs) == 1, [l for l in logs if 'CT 819' in l])

# ================================================================== 2. spawnid
w = trace(True, OF_DUTY='1', OF_DUTY_WIRE='spawnid')
sent, msgs, logs, chara = w
nm = [x[0] for x in sent]; iz = [i for i, x in enumerate(nm) if x == 'InitZone']
check('spawnid: field PlayerSpawn 0, duty PlayerSpawn +0x40 = 0x80030004, return PlayerSpawn 0 again', [director_of(p) for n_, o, p in sent if n_ == 'PlayerSpawn'] == [0, H4, 0])
check('spawnid alone keeps the packet order: ACS 100 right after the duty InitZone', nm[iz[1] + 1] == 'ActorControlSelf' and acs(sent[iz[1] + 1:iz[1] + 2]) == [(100, H4, 4, 0, 0)])
off = trace(True, OF_DUTY='1')
diff = [i for i, (x, y) in enumerate(zip(sent, off[0])) if x != y]
check('spawnid changes exactly one packet of the replay (the duty PlayerSpawn), and only its 4 handler bytes',
      len(sent) == len(off[0]) and len(diff) == 1 and nm[diff[0]] == 'PlayerSpawn' and sent[diff[0]][2][:0x60] == off[0][diff[0]][2][:0x60]
      and sent[diff[0]][2][0x64:] == off[0][diff[0]][2][0x64:] and msgs == off[1], diff)
check('spawnid: the key is gone from the spawn data after the return zone change and each step is logged',
      'director' not in chara and any('spawnid: the duty PlayerSpawn will carry director handler 0x80030004' in l for l in logs)
      and any('director handler removed from the spawn data (zone change to 141)' in l for l in logs))
kit.env(OF_DUTY='1', OF_DUTY_WIRE='spawnid')
b = bridge(); enter(b); spawn(b)
again = zc.p_player_spawn(b.c.zs.chara)          # zone_c's respawn-after-timeout path reads the same spawn data
check('spawnid: the respawn path (second PlayerSpawn in the duty) carries the same handler', director_of(again) == H4 and again == spawns(b)[-1])
b.close()                                         # disconnect inside the duty; the spawn data belongs to the server
login = zc.p_player_spawn(b.c.zs.chara)
check('spawnid reconnect: after a disconnect inside the duty the login PlayerSpawn carries 0 again', director_of(login) == 0 and 'director' not in b.c.zs.chara
      and any('removed from the spawn data (disconnect)' in l for l in b.logs))
b = bridge(); ok = enter(b, enter_msg(cfc=9999)); spawn(b)
check('spawnid with a missing duty file: the zone-in still happens, PlayerSpawn +0x40 stays 0, the gap is logged',
      ok and 'InitZone' in names(b) and director_of(spawns(b)[-1]) == 0 and any('no InstanceContent row for cfc 9999' in l for l in b.logs))
b = bridge(); n0 = len(b.logs)
dw.pre_zone(b, None); dw.zone_chara(b, None); dw.on_close(object()); dw.after_spawn(object())
check('hooks never raise on bad input (a failure before zone_change would keep the player out of the instance)', any('pre_zone failed' in l for l in b.logs[n0:]))
kit.env(OF_DUTY='1', OF_DUTY_WIRE='spawnid,bogus')
b = bridge(); enter(b)
check('an unknown token is named in the log once per duty zone-in', sum('unknown OF_DUTY_WIRE tokens ignored: bogus' in l for l in b.logs) == 1)

# ================================================================== 3. acs-late
kit.env(OF_DUTY='1', OF_DUTY_WIRE='acs-late')
b = bridge(); enter(b)
st = b.duty_director
before = acs(b.c.sent)
check('acs-late: no ACS 100 after the duty InitZone; the director waits (not inited)', not any(a[0] == 100 for a in before) and not st.inited and b.duty_init_pending is st
      and names(b)[-1] == 'InitZone')
spawn(b)
nm = names(b)
check('acs-late: exactly one ACS 100, directly after the duty PlayerSpawn; inited before FinishZoning',
      [a for a in acs(b.c.sent) if a[0] == 100] == [(100, H4, 4, 0, 0)] and nm[-2:] == ['PlayerSpawn', 'ActorControlSelf'] and st.inited and b.__dict__.get('duty_init_pending') is None)
spawn(b)
check('acs-late: a second spawn in the same zone (respawn) sends no second ACS 100', sum(a[0] == 100 for a in acs(b.c.sent)) == 1)
b._duty_client_trigger(ct(801, 0)); b._duty_client_trigger(ct(e3.TRIGGER_FINISH_ZONING))
check('acs-late: CT 801 -> 834 and FinishZoning -> commence still follow', 'DirectorVars' in names(b) and (109, H4, 0x40000001, 5400, 0) in acs(b.c.sent) and st.commenced)
check('acs-late alone leaves PlayerSpawn +0x40 at 0 (the tokens are independent)', [director_of(p) for p in spawns(b)] == [0, 0])
# the client's 866 lands between zone_change and the director block (zone_c calls after_spawn without the bridge lock)
b = bridge(); real = b.zone_change
def early(z, b=b, real=real):
    real(z); spawn(b)
b.zone_change = early
enter(b)
nm = names(b)
check('acs-late early-866 race: PlayerSpawn sent before the director exists -> ACS 100 goes out at once, exactly once, after the PlayerSpawn',
      sum(a[0] == 100 for a in acs(b.c.sent)) == 1 and nm.index('PlayerSpawn') < len(nm) - 1 and nm[-1] == 'ActorControlSelf' and b.duty_director.inited
      and b.__dict__.get('duty_init_pending') is None, nm)
del b.__dict__['zone_change']
b = bridge(); enter(b); st = b.duty_director
with b.lock:
    b.r_duty_result(dict(LEAVE))
b.zone_change(dict(RETURN_ZONE)); spawn(b)
check('acs-late: leaving before the duty PlayerSpawn drops the held ACS 100 (none is sent into the return zone)',
      not any(a[0] == 100 for a in acs(b.c.sent)) and b.__dict__.get('duty_init_pending') is None and not st.inited)
b = bridge(); enter(b); b.close()
check('acs-late: a disconnect drops the held ACS 100', b.__dict__.get('duty_init_pending') is None)
kit.env(OF_DUTY='1', OF_DUTY_WIRE='spawnid,acs-late')
b = bridge(); enter(b); spawn(b)
check('spawnid + acs-late together: InitZone, PlayerSpawn(+0x40 = handler), then ACS 100',
      names(b)[-3:] == ['InitZone', 'PlayerSpawn', 'ActorControlSelf'] and director_of(spawns(b)[-1]) == H4 and acs(b.c.sent)[-1] == (100, H4, 4, 0, 0))

# ================================================================== 4. the hook lines exist where the replay cannot reach them
src = inspect.getsource(bf.BridgeConn)
check('bridge_front.after_spawn / close / on_client_ipc carry the guarded E26-duty hooks',
      "if dwr is not None and self.__dict__.get('duty_init_pending') is not None: dwr.after_spawn(self)" in inspect.getsource(bf.BridgeConn.after_spawn)
      and 'if dwr is not None: dwr.on_close(self)' in inspect.getsource(bf.BridgeConn.close)
      and 'if dwr is not None and op in dwr.FINDER_OPS and self._duty_on(): dwr.on_client(self, op, p)' in inspect.getsource(bf.BridgeConn.on_client_ipc))
check('the forced token of the spec was not implemented: CT 819 always sends mode alone (source)',
      "self.link.send(type='duty-op', ctx=0, op='leave', mode='alone')" in inspect.getsource(bf.BridgeConn._duty_client_trigger) and 'forced' not in dw.TOKENS)
check('comments: CT 819 p1 is documented as the forced byte in both files',
      'p1 = forced' in inspect.getsource(bf.BridgeConn._duty_client_trigger) and 'p1 u8 = forced' in open(os.path.join(HERE, 'duty_director.py'), encoding='utf-8').read())

kit.env()
for k in ('OF_DUTY_INTRO', 'OF_DUTY_TERMINATE', 'OF_DUTY_DIRECTOR'):
    os.environ.pop(k, None)
bad = [n for n, ok in res if not ok]
print('%d/%d checks passed' % (len(res) - len(bad), len(res)))
sys.exit(1 if bad else 0)
