"""E24 timing audit (work/lane-timing-audit/audit.md) engineering checks of bridge_front (no sockets, no client).
Run: python -B test_e24_timing.py
Covers: a hit's HP (reason=effect) lands HIT_DELAY_S after it arrives, MP is not held, a later HP does not overtake, the
monster's fall waits for the lethal HP, the player's auto-attack goes out as seq 0 or (client busy) as floating text later."""
import os, sys, time, threading, argparse
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bridge_front as bf  # noqa: E402

res = []
def check(n, c): res.append((n, bool(c))); print(('PASS ' if c else 'FAIL ') + 'e24t ' + n)


def bridge():
    b = object.__new__(bf.BridgeConn)
    b.lock = threading.RLock(); b.logs = []; b.L = b.logs.append
    b.a = argparse.Namespace(char_class=7, territory=140, e3_effect_flags=0)
    b.in_world = True; b.zoning = False; b.player = 0x10000005; b.rules_player = 'p1'; b.rot = 0.0
    b.actors = {'m1': {'id': 0x40000010, 'kind': 'enemy', 'hp': 1000, 'hp_max': 1000, 'name': 'mob', 'rid': 'm1', 'rot': 0.0},
                'a1': {'id': 0x40000011, 'kind': 'ally', 'hp': 900, 'hp_max': 900, 'mp': 5000, 'mp_max': 10000, 'name': 'ally', 'rid': 'a1', 'rot': 0.0}}
    b.hate = set(); b.party_ids = []; b.status_lists = {}; b.status_sent = {}; b.pending = []; b.global_seq = 0
    b.player_hp = 3000; b.player_hp_max = 3000; b.player_mp = 5000; b.player_mp_max = 10000
    b.qslot = None; b.client_cast_end = 0.0; b.seq0_sent = 0; b.seq_by_instance = {}
    b.sent = []
    b.send = lambda name, payload, src=None: b.sent.append((name, src, time.time()))
    return b


D = bf.HIT_DELAY_S
check('HIT_DELAY_S default is the implementation_choice 0.6 s (OF_HIT_DELAY_S unset)', os.environ.get('OF_HIT_DELAY_S') or D == 0.6)

# 1. monster HP from a hit is held, then applied
b = bridge(); t0 = time.time()
b.r_hp({'id': 'm1', 'hp': 700, 'hpMax': 1000, 'mp': 0, 'mpMax': 0, 'reason': 'effect'})
check('hit HP not sent at once', not [s for s in b.sent if s[0] == 'UpdateHpMpTp'] and b.actors['m1']['hp'] == 1000)
b.r_hp({'id': 'm1', 'hp': 650, 'hpMax': 1000, 'mp': 0, 'mpMax': 0})       # a plain later HP queues behind
check('a later plain HP for the same actor does not overtake the held one', not [s for s in b.sent if s[0] == 'UpdateHpMpTp'])
b.r_death({'id': 'm1', 'killer': 'p1'})
check('the fall waits for the held HP', not [s for s in b.sent if s[0] == 'ActorControl'])
time.sleep(D + 0.15)
ups = [s for s in b.sent if s[0] == 'UpdateHpMpTp']
check('held HPs land after the hit delay, in order (%d sent, first after %.2f s)' % (len(ups), ups[0][2] - t0 if ups else -1),
      len(ups) >= 2 and ups[0][2] - t0 >= D - 0.02)
acs = [s for s in b.sent if s[0] == 'ActorControl']
check('the fall goes out after the last held HP', acs and ups and acs[0][2] >= ups[-1][2])

# Force the scheduler race without sleeps. Both timers are overdue, death wakes first.
from unittest.mock import patch
with patch.dict(os.environ, OF_HP_RELEASE_ORDER='1'):
    b = bridge()
    b.hp_q = {'m1': [(time.time() - 1, dict(id='m1', hp=700, hpMax=1000, mp=0, mpMax=0))]}
    b.death_q = {'m1': [dict(id='m1', killer='p1')]}
    b._death_release('m1')
    check('overdue fall still waits for the unsent packet', not b.sent and bool(b.death_q['m1']))
    b._hp_release('m1')
    n = len(b.sent)
    b._death_release('m1')
    check('overdue release drains HP before death once', [s[0] for s in b.sent][:3] ==
          ['UpdateHpMpTp', 'UpdateHpMpTp', 'ActorControl'] and len(b.sent) == n and b.actors['m1']['hp'] == 0)

# 2. player HP held, MP sent at once with the shown HP
b = bridge()
b.r_hp({'id': 'p1', 'hp': 2500, 'hpMax': 3000, 'mp': 4000, 'mpMax': 10000, 'reason': 'effect'})
check('player MP goes out now (intents need MP first) with the HP still shown', b.player_mp == 4000 and b.player_hp == 3000 and
      len([s for s in b.sent if s[0] == 'UpdateHpMpTp']) == 1)
time.sleep(D + 0.15)
check('player HP lands later', b.player_hp == 2500)

# 3. plain HP (regen, reset) is not held
b = bridge(); b.r_hp({'id': 'm1', 'hp': 1000, 'hpMax': 1000, 'mp': 0, 'mpMax': 0})
check('an HP without a hit goes out at once', len([s for s in b.sent if s[0] == 'UpdateHpMpTp']) == 1)

# 4. auto-attack: idle client -> seq-0 Effect at once; busy client -> retried, then floating text
b = bridge()
b.r_hp({'id': 'm1', 'hp': 900, 'hpMax': 1000, 'mp': 0, 'mpMax': 0, 'reason': 'effect'})
b.r_effect({'source': 'p1', 'actionId': 7, 'target': 'm1', 'amount': 100, 'auto': True, 'instance': None})
check('auto-attack with an idle client: Effect seq 0 now', [s for s in b.sent if s[0] == 'Effect'] and any('AUTO shown' in l for l in b.logs))
b = bridge(); b.client_cast_end = time.time() + 5
b.r_hp({'id': 'm1', 'hp': 900, 'hpMax': 1000, 'mp': 0, 'mpMax': 0, 'reason': 'effect'})
b.r_effect({'source': 'p1', 'actionId': 7, 'target': 'm1', 'amount': 100, 'auto': True, 'instance': None})
time.sleep(D + 0.2)
check('auto-attack during a client cast: HP still held while the Effect is retried', b.actors['m1']['hp'] == 1000)
time.sleep(bf.AUTO_EFFECT_RETRY_S + D + 0.3)
check('auto-attack never shown as Effect during the cast: floating text, then the HP', any('AUTO suppressed' in l for l in b.logs) and
      not [s for s in b.sent if s[0] == 'Effect'] and b.actors['m1']['hp'] == 900)

# 5. chest click op 383 (owner click, e24-dsas): once per chest -> 940 + rules coffer; repeats and unknown entities only logged
class _St:
    def __init__(self): self.treasures = {0x40f00001: dict(pos=(1.0, 2.0, 3.0), faded=False, index=0)}
    def open_treasure(self, ent): return ['open-%x' % ent]
class _Link:
    def __init__(self): self.msgs = []
    def send(self, **m): self.msgs.append(m)
b = bridge(); b.duty_director = _St(); b.link = _Link(); b.dsent = []
b._dsend = lambda pk, why: b.dsent.extend(pk)
import struct
click = struct.pack('<II', 0x40f00001, 0)
b._duty_treasure_click(click); b._duty_treasure_click(click); b._duty_treasure_click(struct.pack('<II', 0x40f00009, 0))
check('chest click: one 940 and one rules coffer op for three clicks', b.dsent == ['open-40f00001'] and
      [m for m in b.link.msgs if m.get('op') == 'coffer'] == [dict(type='duty-op', ctx=0, op='coffer')])
check('chest click: repeat and unknown entity logged', any('already opened' in l for l in b.logs) and any('no chest of ours' in l for l in b.logs))

# 7. a Casting bit mirrored into 792 in the last ms of a cast is cleared after the cast (e24-orboff50: client refused every action)
b = bridge(); b.cond_sent = []
b.c = type('C', (), {'ipc': lambda self, name, payload, opcode=None: b.cond_sent.append(payload[0])})()
b.client_cast_end = time.time() + 0.1
b._conditions_release('combat start', byte0=0x06, hold_update=True)
time.sleep(0.3)
check('casting bit cleared after the cast (792 bytes %s)' % [hex(x) for x in b.cond_sent], b.cond_sent[:1] == [0x06] and b.cond_sent[-1] & 0x04 == 0)

# 8. duty director intro (op 506) and the exit EObj (DutyExit) Talk -> scene 1 -> return 0 -> rules leave
os.environ['OF_DUTY'] = '1'
os.environ['OF_DUTY_EXIT_DELAY_S'] = '0'   # E25: the exit leave waits 1.5 s by default (after EventFinish); immediate here
import event_packets as ep
class _St2:
    handler = 0x80030004; time_limit_s = 5400; commenced = False; cfc = 4
    def commence(self): self.commenced = True; return ['commence']
b = bridge(); b.duty_director = _St2(); b.link = _Link(); b.dsent = []; b.ipcs = []
b._dsend = lambda pk, why: b.dsent.extend(pk)
b.c = type('C', (), {'ipc': lambda self, name, payload, opcode=None: b.ipcs.append(name)})()
check('director EnterTerritory consumed', b._duty_event(506, bytes.fromhex('0400038000000000')))  # real 506 payload, e24-dsas-1796769756 stdout line 454
check('intro EventStart + EventPlay sent', b.ipcs[:2] == ['EventStart', 'EventPlay'])
ret_op = ep.EVENT_RETURN[0][1]
REAL_RET = bytes.fromhex('5901010000004e020000000000000000')  # real op 710, e24-q1-1796764312 (handler, scene u16, status, params)
def ret(handler, scene): return struct.pack('<IH', handler, scene) + REAL_RET[6:]
check('intro return -> EventFinish + DutyCommence', b._duty_event(ret_op, ret(0x80030004, 1)) and
      'EventFinish' in b.ipcs and b.dsent == ['commence'])
b.duty_eobjs = {0x40000050: dict(base=2000139, name='退出點', gtype=6, params=[8, 0, 0, 0, 0, 0])}
b.ipcs.clear()
check('exit EObj Talk consumed', b._duty_event(766, struct.pack('<IIII', 0x40000050, 1, 0xF0005, 0)) and b.ipcs[:2] == ['EventStart', 'EventPlay'])  # real 766 layout (e14-t4)
b._duty_event(ret_op, struct.pack('<IHBBi', 0xF0005, 1, 0, 1, 0))
check('exit "yes" (one result, 0) -> rules duty-op leave', any(m.get('op') == 'leave' for m in b.link.msgs) and 'EventFinish' in b.ipcs)

b.link = _Link(); b.duty_gimmick_talk = (0x140000050, 0xF0005, 0x40000050)
b._duty_event(ret_op, struct.pack('<IHBB', 0xF0005, 1, 0, 0) + bytes(8))   # batch 7 MEASURED: the scene returned with no result
check('exit return with no result is not a leave', not b.link.msgs)
# proximity: standing on the exit circle plays the exit scene once (batch 8: the client sent no Talk)
b.link = _Link(); b.ipcs.clear(); b.duty_gimmick_talk = None; b.duty_intro = False
b.duty_eobjs[0x40000050]['pos'] = [-314.28, 5.63, 348.74]; b.duty_eobjs[0x40000050]['handler'] = 0xF0005
b._duty_exit_proximity((-314.3, 5.6, 348.8), 0); n1 = len(b.ipcs)
b.duty_gimmick_talk = None; b._duty_exit_proximity((-314.2, 5.6, 348.9), 0)
check('standing on the exit circle plays the exit scene once', n1 >= 2 and b.ipcs[:2] == ['EventStart', 'EventPlay'] and len(b.ipcs) == n1)
# fallback: intro started but no return -> EventFinish + commence
b = bridge(); b.duty_director = _St2(); b.dsent = []; b.ipcs = []; b.link = _Link()
b.c = type('C', (), {'ipc': lambda self, name, payload, opcode=None: b.ipcs.append(name)})()
b._duty_event(506, bytes.fromhex('0400038000000000'))
pk = b._duty_intro_fallback(b.duty_director)
check('intro fallback closes the event and commences', 'EventFinish' in b.ipcs and pk == ['commence'] and not b.duty_intro)

# 9. level sync on the client: UpdateClassInfo u16 @6 = ClassJobLevelSync 18 for a Lv44 player; lifted (0) after leaving
import duty_director as ddr2
b = bridge(); got = []
b.c = type('C', (), {'ipc': lambda self, name, payload, opcode=None: got.append(payload), 'zs': type('Z', (), {'chara': {'level': 44}})()})()
b._duty_level_sync(ddr2.DirectorState(4))
check('duty sync: UpdateClassInfo synced level 18 for Lv44', got and struct.unpack_from('<H', got[-1], 6)[0] == 18 and b.level_synced == 18)
b._refresh_class_info('mid-duty refresh')
check('duty sync kept across a mid-duty class refresh', struct.unpack_from('<H', got[-1], 6)[0] == 18)
b.c.zs.chara['level'] = 15; b.__dict__.pop('level_synced'); got.clear()
b._duty_level_sync(ddr2.DirectorState(4))
check('no sync below the sync level', not got)

# 10. combat end debounce: end then start within the grace -> no 792 flap; a lone end lands after the grace
b = bridge(); conds = []
b.c = type('C', (), {'ipc': lambda self, name, payload, opcode=None: conds.append(payload[0]) if name == 'Conditions' else None})()
b.link = _Link(); b.hate = {0x40000010}
b.COMBAT_END_GRACE_S = 0.2
b.r_combat({'on': True}); b.r_combat({'on': False}); b.r_combat({'on': True})
time.sleep(0.35)
check('combat end + start inside the grace: one 792 (start), no end (%s)' % [hex(x) for x in conds], conds == [0x02])
b.r_combat({'on': False}); time.sleep(0.35)
check('a lone combat end lands after the grace', conds[-1] & 0x02 == 0 and not b.hate)
# 11. scene hold: intro scene -> rules 'scene on'; return -> 'scene off'
b = bridge(); b.duty_director = _St2(); b.link = _Link(); b.dsent = []; b.ipcs = []
b._dsend = lambda pk, why: b.dsent.extend(pk)
b.c = type('C', (), {'ipc': lambda self, name, payload, opcode=None: b.ipcs.append(name)})()
b._duty_event(506, bytes.fromhex('0400038000000000'))
check('intro scene -> rules command scene on', {'type': 'command', 'name': 'scene on'} in b.link.msgs)
b._duty_event(ret_op, ret(0x80030004, 1))
check('intro return -> rules command scene off', b.link.msgs[-1] == {'type': 'command', 'name': 'scene off'})
check('intro fallback waits far longer than the 8 s that cut the opening cutscene', bf.BridgeConn.DUTY_INTRO_FALLBACK_S >= 60)

# 12. a gimmick talk the client never answers is closed after the timeout
b = bridge(); b.duty_director = _St2(); b.link = _Link(); b.dsent = []; b.ipcs = []
b.c = type('C', (), {'ipc': lambda self, name, payload, opcode=None: b.ipcs.append(name)})()
b.DUTY_GIMMICK_TIMEOUT_S = 0.1
b.duty_eobjs = {0x40000050: dict(base=2000139, name='x', gtype=6, params=[], handler=0xF0005, pos=[0, 0, 0])}
b._duty_event(766, struct.pack('<IIII', 0x40000050, 0, 0xF0005, 0)); time.sleep(0.3)
check('unanswered gimmick talk closed by the timeout', b.duty_gimmick_talk is None and b.ipcs.count('EventFinish') == 1)

failed = [n for n, ok in res if not ok]
print('E24 timing front checks: %d/%d' % (len(res) - len(failed), len(res)))
sys.exit(1 if failed else 0)
