"""E20 engineering checks of the duty Director chain (duty_director.py + bridge_front hooks, OF_DUTY=1). No sockets, no client.
Run: python -I -B test_duty_director.py"""
import argparse, math, os, struct, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import inventory_flow as flow  # noqa: E402
import bridge_front as bf  # noqa: E402
import duty_director as dd  # noqa: E402
import e3_exp as e3  # noqa: E402

res = []
def check(n, c): res.append((n, bool(c))); print(('PASS ' if c else 'FAIL ') + n)

class Conn:
    actor = 0x10000005
    def __init__(self): self.sent = []
    def ipc(self, name, payload, opcode=None, src=None): self.sent.append((name, opcode, bytes(payload)))
class Link:
    def __init__(self): self.msgs = []; self.conn = None
    def send(self, **m): self.msgs.append(m)

def bridge(territory=141):
    b = object.__new__(bf.BridgeConn)
    b.c = Conn(); b.lock = threading.RLock(); b.logs = []; b.L = b.logs.append
    b.link = Link(); b.link.conn = b; b.a = argparse.Namespace(char_class=7, territory=territory, weather=1)
    b.inv_pending = {}; b.inv_alloc = flow.CtxAllocator(); b.evflow = None
    b.in_world = True; b.zoning = False; b.actors = {}; b.party_ids = []; b.player = 0x10000005
    b.pos = (373.248, 46.7292, -225.0198); b.rot = 0.0
    b.free = list(range(1, 200)); b.next_id = 0x40000100   # E24: FinishZoning spawns the duty exit/shortcut EObjs
    return b

def ct(cmd, p1=0, p2=0, p3=0, p4=0):
    return struct.pack('<HxxIIII', cmd, p1, p2, p3, p4) + bytes(12)

def acs(sent):
    """(cat, p1, p2, p3, p4) of every ActorControlSelf sent."""
    return [struct.unpack_from('<HxxIIII', p, 0) for n, o, p in sent if n == 'ActorControlSelf']

def dirlogs(b): return [l for l in b.logs if l.startswith('DIRECTOR')]

ENTER = {'type': 'duty-result', 'ctx': 0, 'op': 'commence', 'accepted': True, 'reason': None, 'action': 'enter', 'cfc': 4, 'instance': 1,
         'territory': 1036, 'state': 'entered', 'x': 373.248, 'y': 46.7292, 'z': -225.0198, 'rot': 0, 'timeLimitMin': 90, 'party': []}
STATE = {'type': 'duty-result', 'ctx': 0, 'op': 'event', 'accepted': True, 'action': 'state', 'cfc': 4, 'state': 'entered'}
AWARD = {'type': 'duty-result', 'ctx': 0, 'op': 'event', 'accepted': True, 'action': 'award', 'cfc': 4, 'state': 'cleared',
         'firstClear': True, 'gil': 400, 'coffers': 7}
COFFER = {'type': 'duty-result', 'ctx': 0, 'op': 'coffer', 'accepted': True, 'action': 'award', 'items': [{'item': 2683, 'qty': 1}]}
WIPE = {'type': 'duty-result', 'ctx': 0, 'op': 'wipe', 'accepted': True, 'action': 'state', 'wipes': 1}
LEAVE = {'type': 'duty-result', 'ctx': 0, 'op': 'leave', 'accepted': True, 'action': 'return', 'cfc': 4, 'returnTerritory': 141,
         'x': -113.49, 'y': 17.629, 'z': 329.058, 'rot': 0, 'mode': 'alone'}

def enter(b):
    ev = threading.Event(); zones = []
    def zc(z):
        zones.append(z); b.a.territory = z['territory']; ev.set()
    b.zone_change = zc
    b.r_duty_result(dict(ENTER)); ev.wait(2.0); time.sleep(0.05)
    return zones

# ---- payload layouts
check('p_acs is byte-identical to e3_exp.p_acs (32 B)', dd.p_acs(109, 0x80030004, 0x40000001, 5400) == e3.p_acs(109, 0x80030004, 0x40000001, 5400)
      and len(dd.p_acs(1)) == 32)
check('handler id = (0x8003 << 16) | InstanceContent row', dd.handler_id(4) == 0x80030004 and dd.handler_id(20001) == 0x80034E21
      and dd.handler_id(1, dd.HANDLER_QUEST_BATTLE) == 0x80060001)
pi = dd.p_init_director(0x80030004, 4, 0)
check('ACS 100 InitDirector: cat 100, p1 handler, p2 contentId (u16), p3 flags', struct.unpack_from('<HxxIII', pi, 0) == (100, 0x80030004, 4, 0))
v = dd.p_director_vars(0x80030004, 1, 0, bytes(range(1, 13)))
check('834 DirectorVars: 24 B, +0 handler, +4 seq, +5 flags, +6 vars', len(v) == 24 and struct.unpack_from('<IBB', v, 0) == (0x80030004, 1, 0)
      and v[6:18] == bytes(range(1, 13)) and v[18:] == bytes(6))
t = dd.p_create_treasure(94, 0x40F00001, 4066091, (65.6336, 32.8165, -32.2088), 0.0, index=3, item_count=1, event_state=0, kind=2, handler=0x80030004)
xyz = [dd.unpacked_float(u) for u in struct.unpack_from('<HHH', t, 0x2a)]
check('240 CreateTreasure: 112 B, +0 base, +4 entity, +8 layout, +0xe index, +0xf count, +0x10 state, +0x11 kind, +0x20 handler',
      len(t) == 112 and struct.unpack_from('<III', t, 0) == (94, 0x40F00001, 4066091) and (t[0xe], t[0xf], t[0x10], t[0x11]) == (3, 1, 0, 2)
      and struct.unpack_from('<I', t, 0x20)[0] == 0x80030004)
check('240 packed position round-trips within 0.04 m (Kawari packing)', all(abs(a - b) < 0.04 for a, b in zip(xyz, (65.6336, 32.8165, -32.2088))))
check('240 rotation 0 rad -> u16 32767 (Kawari quantization)', struct.unpack_from('<H', t, 0xc)[0] == 32767)
o = dd.p_open_treasure((1.0, 2.0, 3.0), 0x40F00001)
check('940 OpenTreasure: 24 B, xyz floats, +0x10 entity', len(o) == 24 and struct.unpack_from('<fff', o, 0) == (1.0, 2.0, 3.0)
      and struct.unpack_from('<I', o, 0x10)[0] == 0x40F00001)
check('926 TreasureFadeOut: 8 B, entity @0', dd.p_treasure_fade_out(0x40F00002) == struct.pack('<II', 0x40F00002, 0))

# ---- sheet facts (data/original-client/duties, client_sheet tier)
i4 = dd.load_duty_info(4)
check('cfc 4 Sastasha: territory 1036, InstanceContent row 4, time limit 5400 s, WinBGM 18, 9 coffer markers',
      (i4['territory'], i4['row'], i4['time_limit_s'], i4['win_bgm'], len(i4['coffers'])) == (1036, 4, 5400, 18, 9))
i56 = dd.load_duty_info(56)
check('fixture with row != cfc: cfc 56 -> InstanceContent row 20001 (handler 0x80034e21)', i56 and i56['row'] == 20001
      and dd.DirectorState(56).handler == 0x80034E21)
check('unknown cfc -> None', dd.load_duty_info(999999) is None)

# ---- OF_DUTY unset: nothing
os.environ.pop('OF_DUTY', None)
for k in ('OF_DUTY_CLEAR_VARIANT', 'OF_DUTY_TREASURE_FADE_S', 'OF_DUTY_WIPE_RESTART_S', 'OF_DUTY_TREASURE_AT'):
    os.environ.pop(k, None)
b = bridge()
b.command('director init', 'control')
b._duty_client_trigger(ct(801, 1)); b._duty_client_trigger(ct(e3.TRIGGER_FINISH_ZONING))
check('OF_DUTY unset: no DIRECTOR line, no packet; "director ..." goes to the rules as a plain command',
      not dirlogs(b) and not b.c.sent and b.link.msgs == [{'type': 'command', 'name': 'director init'}])

os.environ['OF_DUTY'] = '1'
os.environ['OF_DUTY_INTRO'] = '0'   # E20 contract: commence on FinishZoning (the E24 intro path is test_e24_timing.py)
os.environ['OF_DUTY_TREASURE_FADE_S'] = '0.05'; os.environ['OF_DUTY_WIPE_RESTART_S'] = '0.05'
try:
    # Real roster publisher and zone hooks, including the player helper in slot 0.
    # The host may send the empty roster before the transfer or omit it entirely.
    import duty_test_kit as kit
    from unittest.mock import patch

    def check_roster_return(size, early, mode):
        case = 'size=%d early=%s mode=%s flight=%s' % (size, early, mode, bf.ffl is not None)
        roster = kit.bridge()
        del roster.clear_party_rows  # use the actual bridge reset, not the kit stub
        roster.a.e3_party = mode
        roster.a.e3_helper_dataid = 1
        roster.rules_player = 'self'
        roster.player_hp_max = 344
        roster.player_mp_max = 10000
        # Reproduce the isolated session where importing flight_front failed.
        # The entry zone change must establish duty ownership without that module.
        entered = kit.enter(roster)
        check('enter duty ' + case, entered and roster.a.territory == 1036 and
              getattr(roster, 'in_duty_zone', False) and roster.zoning)
        kit.spawn(roster)
        for k in range(1, size):
            rid = 'ally%d' % k
            roster.actors[rid] = dict(rid=rid, kind='ally', index=k, id=0x40000100+k,
                                      name=rid, hp=100, hp_max=100, mp=100, mp_max=100, level=18)
        roster.r_party(dict(members=[dict(id=rid) for rid in roster.actors]))
        roster.c.sent.clear()
        with roster.lock:
            roster.r_duty_result(dict(kit.LEAVE))
        if early:
            roster.r_party(dict(members=[]))
        roster.zone_change(dict(kit.RETURN_ZONE))
        sent = roster.c.sent
        prepare = next(i for i,(n,_,_) in enumerate(sent) if n=='PrepareZoning')
        before = sent[:prepare]
        slots = [v[1] for v in acs(before) if v[0]==276 and v[2:4]==(0,0)]
        buddies = [v[2] for v in acs(before) if v[0]==257 and v[1]==roster.player and v[3]==bf.INVALID]
        expected_slots = list(range(size)) if mode == 'both' else []
        check('return roster before zoning ' + case,
              roster.a.territory == 141 and not getattr(roster, 'in_duty_zone', True) and
              sorted(slots)==sorted(buddies)==expected_slots and not roster.party_ids and
              [p for n,_,p in before if n=='PartyList']==[bytes(3672)])
        roster._finish_party_return()  # still zoning, leave the one-shot reset pending
        kit.spawn(roster)
        start = len(sent)
        roster._finish_party_return()
        roster._finish_party_return()
        check('return roster after spawn ' + case,
              [p for n,_,p in sent[prepare:start] if n=='PartyList']==[] and
              [p for n,_,p in sent[start:] if n=='PartyList']==[bytes(3672)])

    with patch.dict(os.environ, OF_DUTY_TERMINATE='none'):
        for flight in (bf.ffl, None):
            with patch.object(bf, 'ffl', flight):
                for size in (4, 8):
                    for early in (False, True):
                        for mode in ('both', 'partylist'):
                            check_roster_return(size, early, mode)
    for mode in ('partylist','helpers','both','off'):
        party = bridge()
        party.a.e3_party = mode
        party.party_ids = ['tank','healer','ranged']
        party.clear_party_rows()
        party.clear_party_rows()
        empty = [p for n,_,p in party.c.sent if n=='PartyList']
        check('clear zone party '+mode, not party.party_ids and
              empty == ([bytes(3672)] if mode in ('partylist','both') else []) and
              len(acs(party.c.sent)) == (8 if mode in ('helpers','both') else 0))
    os.environ['OF_DUTY_SASTASHA_GATE']='1'
    gate = bridge()
    enter(gate)
    gate._duty_client_trigger(ct(e3.TRIGGER_FINISH_ZONING))
    gate._duty_client_trigger(ct(e3.TRIGGER_FINISH_ZONING))
    spawned = [(i,p) for i,(name,_,p) in enumerate(gate.c.sent) if name=='ObjectSpawn' and struct.unpack_from('<I',p,4)[0]==2000182]
    commence = next(i for i,(name,_,p) in enumerate(gate.c.sent) if name=='ActorControlSelf'
                    and struct.unpack_from('<HxxII',p)==(109,0x80030004,0x40000001))
    check('entrance spawned before commence',len(spawned)==1 and spawned[0][0]<commence and spawned[0][1][2]==1
          and struct.unpack_from('<I',spawned[0][1],12)[0]==4096707 and struct.unpack_from('<I',spawned[0][1],24)[0]==4096706)
    check('entrance hidden once after commence',not gate._sas_entity(2000182)[1]['shown'] and
          sum('CFC4 entrance release' in msg for msg in gate.logs)==1 and
          any(name=='ActorControl' and struct.unpack_from('<HxxI',p)==(106,7) for name,_,p in gate.c.sent[commence+1:]))
    os.environ.pop('OF_DUTY_SASTASHA_GATE',None)
    for colour,memo,handler in [('blue',2000212,0x100009),('red',2001548,0x10000a),('green',2001549,0x10000b)]:
        for mode in ('0','coral'):
            os.environ.update(OF_DUTY_EOBJ_HANDLER=mode,OF_DUTY_CORAL_COLOUR=colour)
            probe = bridge()
            enter(probe)
            probe._duty_client_trigger(ct(e3.TRIGGER_FINISH_ZONING))
            rows = {struct.unpack_from('<I',p,4)[0]:struct.unpack_from('<I',p,16)[0]
                    for name,op,p in probe.c.sent if name=='ObjectSpawn'}
            expected = {memo:handler,2000213:0xf0017,2000214:0xf0018,2000215:0xf0019} if mode=='coral' else {}
            check('memo/coral '+colour+' '+mode, memo in rows and {k:v for k,v in rows.items() if v}==expected
                  and probe.duty_sas.var0==0)
    os.environ.pop('OF_DUTY_EOBJ_HANDLER',None)
    os.environ.pop('OF_DUTY_CORAL_COLOUR',None)
    b = bridge()
    zones = enter(b)
    a = acs(b.c.sent)
    check('enter: zone change to 1036, then exactly one ACS 100 {0x80030004, 4, 0}', len(zones) == 1 and a == [(100, 0x80030004, 4, 0, 0)])
    check('enter: DIRECTOR begin line names cfc/row/handler/time limit/WinBGM', any('DIRECTOR begin cfc 4 territory 1036 InstanceContent row 4 handler 0x80030004 '
                                                                                   'timeLimit 5400 s WinBGM 18' in l for l in b.logs))
    n0 = len(b.c.sent)
    b._duty_client_trigger(ct(801, 0))
    s = b.c.sent[n0:]
    check('client CT 801 -> one 834 DirectorVars (24 B, handler, seq 0 flags 0 vars 0 = Kawari default)', len(s) == 1 and s[0][1] == 834
          and s[0][2] == struct.pack('<I', 0x80030004) + bytes(20))
    check('CT 801 logged with p1 and raw bytes', any(l.startswith('DIRECTOR client CT 801 p1 0x0') and 'raw ' in l for l in b.logs))
    n0 = len(b.c.sent)
    b._duty_client_trigger(ct(e3.TRIGGER_FINISH_ZONING)); b._duty_client_trigger(ct(e3.TRIGGER_FINISH_ZONING))
    check('FinishZoning in the instance -> one ACS 109 {handler, 0x40000001, 5400} (not repeated)',
          acs(b.c.sent[n0:]) == [(109, 0x80030004, 0x40000001, 5400, 0)])
    n0 = len(b.c.sent)
    for m in (STATE, STATE, AWARD):
        b.r_duty_result(dict(m))
    s = b.c.sent[n0:]
    check('clear (state, state, award): 0x40000002 {18} once, then ACS 130, ACS 131, then one 240 chest',
          acs(s) == [(109, 0x80030004, 0x40000002, 18, 0), (130, 4, 1, 0, 0), (131, 4, 1, 0, 0)] and [x[1] for x in s if x[0] not in ('ActorControlSelf', 'ActorControl')] == [240])
    check('E25 clear shows the hidden exit/shortcut EObjs with ActorControl 106 state 0 (Kawari complete_duty ShowEObj)',
          all(struct.unpack_from('<HxxI', x[2], 0) == (106, 0) for x in s if x[0] == 'ActorControl') and
          sum(x[0] == 'ActorControl' for x in s) == sum(1 for e in (b.__dict__.get('duty_eobjs') or {}).values() if e.get('gtype') in (5, 6)))
    chest = [x for x in s if x[1] == 240][0][2]
    ent = struct.unpack_from('<I', chest, 4)[0]
    cpos = [dd.unpacked_float(u) for u in struct.unpack_from('<HHH', chest, 0x2a)]
    check('clear chest: near the player (2.5 m in front, rot 0 -> +z), base/layout of the nearest LVD_treasure_00 marker',
          abs(cpos[2] - (-225.0198 + 2.5)) < 0.05 and abs(cpos[0] - 373.248) < 0.05 and struct.unpack_from('<I', chest, 8)[0] in [c['layout'] for c in i4['coffers']])
    b.r_duty_result(dict(AWARD))
    check('a repeated clear award sends nothing more', len(b.c.sent) == n0 + len(s))
    n0 = len(b.c.sent)
    b.r_duty_result(dict(COFFER)); time.sleep(0.3)
    s = b.c.sent[n0:]
    check('coffer award: 926 for the standing chest after the fade delay (no extra 240)', [x[1] for x in s] == [926] and struct.unpack_from('<I', s[0][2], 0)[0] == ent)
    n0 = len(b.c.sent)
    b.r_duty_result(dict(COFFER)); time.sleep(0.3)
    s = b.c.sent[n0:]
    check('second coffer award with no standing chest: 240 now, 926 later for that new chest', [x[1] for x in s] == [240, 926]
          and struct.unpack_from('<I', s[1][2], 0)[0] == struct.unpack_from('<I', s[0][2], 4)[0] != ent)
    n0 = len(b.c.sent)
    b.r_duty_result(dict(WIPE)); first = acs(b.c.sent[n0:]); time.sleep(0.3)
    check('wipe: 0x40000005 at once, 0x40000006 after the delay', first == [(109, 0x80030004, 0x40000005, 0, 0)]
          and acs(b.c.sent[n0:]) == [(109, 0x80030004, 0x40000005, 0, 0), (109, 0x80030004, 0x40000006, 0, 0)])
    n0 = len(b.c.sent)
    os.environ['OF_DUTY_TERMINATE'] = 'acs'; os.environ['OF_DUTY_RETURN_COND'] = 'keep'     # E20-E24 path (E25 default: none + clear)
    b.r_duty_result(dict(LEAVE))
    check('leave return: ACS 101 {handler} and the director state is dropped', acs(b.c.sent[n0:]) == [(101, 0x80030004, 0, 0, 0)]
          and b.__dict__.get('duty_director') is None)
    b._duty_client_trigger(ct(e3.TRIGGER_FINISH_ZONING))
    check('FinishZoning back in 141 after leaving: nothing sent', len(b.c.sent) == n0 + 1)
    check('every sent packet has a DIRECTOR send line', sum(l.startswith('DIRECTOR send') for l in b.logs) ==
          len([x for x in b.c.sent if x[0] not in ('ObjectSpawn', 'Conditions', 'ActorControl')]))   # E24 exit/shortcut EObjs + BoundByDuty 792 have their own log lines

    # variant 3
    os.environ['OF_DUTY_CLEAR_VARIANT'] = '3'
    b = bridge(); enter(b); n0 = len(b.c.sent)
    b.r_duty_result(dict(AWARD))
    check('OF_DUTY_CLEAR_VARIANT=3: 0x40000003 {1} instead of 0x40000002', acs(b.c.sent[n0:])[:1] == [(109, 0x80030004, 0x40000003, 1, 0)]
          and not any(x[2] == 0x40000002 for x in acs(b.c.sent)))
    os.environ['OF_DUTY_CLEAR_VARIANT'] = '23'
    b = bridge(); enter(b); n0 = len(b.c.sent)
    b.r_duty_result(dict(AWARD))
    check('OF_DUTY_CLEAR_VARIANT=23: both, 0x40000002 first', [x[2] for x in acs(b.c.sent[n0:])][:2] == [0x40000002, 0x40000003])
    os.environ.pop('OF_DUTY_CLEAR_VARIANT', None)

    # E25 defaults: no TerminateDirector before the return zone change; BoundByDuty held bits cleared with a 792 first
    os.environ.pop('OF_DUTY_TERMINATE', None); os.environ.pop('OF_DUTY_RETURN_COND', None)
    b = bridge(); enter(b); b.cond_held = {1: 0x02, 3: 0x10}; n0 = len(b.c.sent)
    b.r_duty_result(dict(LEAVE))
    check('E25 default leave: no ACS 101, BoundByDuty cleared (792 sent, nothing held), director dropped',
          not acs(b.c.sent[n0:]) and [x[0] for x in b.c.sent[n0:]] == ['Conditions'] and not b.cond_held and b.__dict__.get('duty_director') is None)
    os.environ['OF_DUTY_TERMINATE'] = 'acs'; os.environ['OF_DUTY_RETURN_COND'] = 'keep'

    # leave through the real rules dispatcher: duty-result (in world) then the host 'zone' message -> ACS 101 before PrepareZoning/InitZone
    b = bridge(); enter(b); b.rules_player = None
    seen = {}
    b.zone_change = lambda z: seen.setdefault('at', (len(b.c.sent), z['territory']))
    n0 = len(b.c.sent)
    b.on_rules(dict(LEAVE)); b.on_rules({'type': 'zone', 'territory': 141, 'x': -113.49, 'y': 17.629, 'z': 329.058, 'rot': 0.0})
    check('on_rules leave then zone: ACS 101 is sent before the return zone change starts', acs(b.c.sent[n0:]) == [(101, 0x80030004, 0, 0, 0)]
          and seen.get('at') == (n0 + 1, 141))
    b = bridge(); enter(b); b.zoning = True; n0 = len(b.c.sent)
    b.on_rules(dict(AWARD))
    check('on_rules while zoning drops duty results (the existing gate): nothing sent', len(b.c.sent) == n0)

    # treasure kind / item count A/B (env)
    os.environ['OF_DUTY_TREASURE_KIND'] = '2'; os.environ['OF_DUTY_TREASURE_ITEMS'] = '1'
    b = bridge(); enter(b); n0 = len(b.c.sent)
    b.r_duty_result(dict(AWARD))
    ch = [x[2] for x in b.c.sent[n0:] if x[1] == 240]
    check('OF_DUTY_TREASURE_KIND=2 / ITEMS=1 reach 240 +0x11 / +0xf (default 0 / 0)', ch and (ch[0][0x11], ch[0][0xf]) == (2, 1))
    os.environ.pop('OF_DUTY_TREASURE_KIND', None); os.environ.pop('OF_DUTY_TREASURE_ITEMS', None)

    # no director: leave / wipe / coffer send nothing (an existing test sends leave without a duty)
    b = bridge()
    for m in (LEAVE, WIPE, COFFER, AWARD):
        b.r_duty_result(dict(m))
    time.sleep(0.2)
    check('no director entered: results send no director packet', not b.c.sent)
    b._duty_client_trigger(ct(801, 2))
    check('CT 801 without a director is only logged', not b.c.sent and any(l.startswith('DIRECTOR client CT 801 p1 0x2') for l in b.logs))

    # client Leave Duty CT 819 -> rules
    b = bridge(); enter(b); b.link.msgs.clear()
    b._duty_client_trigger(ct(819, 1))
    check('client CT 819 inside the duty -> rules duty-op leave', b.link.msgs == [{'type': 'duty-op', 'ctx': 0, 'op': 'leave', 'mode': 'alone'}])

    # TEST AIDS (control lines), each one packet
    b = bridge(territory=1036)
    def aid(line):
        n = len(b.c.sent); b.command(line, 'control'); return b.c.sent[n:]
    s = aid('director init')
    check('aid "director init" without a duty: a TEST director for cfc 4 and one ACS 100', acs(s) == [(100, 0x80030004, 4, 0, 0)]
          and any('DIRECTOR TESTAID new director' in l for l in b.logs))
    s = aid('director vars 5 1 0a0b')
    check('aid "director vars 5 1 0a0b": 834 seq 5 flags 1 vars 0a0b', len(s) == 1 and s[0][1] == 834 and s[0][2][:8] == struct.pack('<IBB', 0x80030004, 5, 1) + b'\x0a\x0b')
    check('aid commence 60', acs(aid('director commence 60')) == [(109, 0x80030004, 0x40000001, 60, 0)])
    check('aid complete2 (sheet WinBGM) and complete2 99', acs(aid('director complete2')) == [(109, 0x80030004, 0x40000002, 18, 0)]
          and acs(aid('director complete2 99')) == [(109, 0x80030004, 0x40000002, 99, 0)])
    check('aid complete3', acs(aid('director complete3')) == [(109, 0x80030004, 0x40000003, 1, 0)])
    check('aid clearflag -> 130 + 131', [x[0] for x in acs(aid('director clearflag'))] == [130, 131])
    check('aid wipe / restart / terminate', acs(aid('director wipe')) == [(109, 0x80030004, 0x40000005, 0, 0)]
          and acs(aid('director restart')) == [(109, 0x80030004, 0x40000006, 0, 0)] and acs(aid('director terminate')) == [(101, 0x80030004, 0, 0, 0)])
    check('aid update 0x80000001 7 (SetBGM)', acs(aid('director update 0x80000001 7')) == [(109, 0x80030004, 0x80000001, 7, 0)])
    s = aid('director treasure marker')
    mpos = [dd.unpacked_float(u) for u in struct.unpack_from('<HHH', s[0][2], 0x2a)] if s else []
    near = min(i4['coffers'], key=lambda c: sum((x - y) ** 2 for x, y in zip(c['pos'], b.pos)))
    check('aid treasure marker: 240 at the nearest real marker with its layout id and Treasure row', len(s) == 1 and s[0][1] == 240
          and all(abs(x - y) < 0.04 for x, y in zip(mpos, near['pos'])) and struct.unpack_from('<II', s[0][2], 0)[0] == near['base']
          and struct.unpack_from('<I', s[0][2], 8)[0] == near['layout'])
    check('chest defaults: kind 0, item count 0 (Kawari LGB path)', s and (s[0][2][0x11], s[0][2][0xf]) == (0, 0))
    s = aid('director treasure player 2 1')
    check('aid treasure player 2 1 -> kind 2, item count 1', s and (s[0][2][0x11], s[0][2][0xf]) == (2, 1))
    check('aid treasure open / fade -> 940 / 926', [x[1] for x in aid('director treasure open')] == [940] and [x[1] for x in aid('director treasure fade')] == [926])
    s = aid('director init 0x80060001 1 0')
    check('aid init 0x80060001 (measurement 6, QuestBattle handler type)', acs(s) == [(100, 0x80060001, 1, 0, 0)])
    s = aid('director bogus'); s2 = aid('director vars zz')
    check('bad aid lines send nothing and log usage / bad arguments', not s and not s2 and any('usage' in l for l in b.logs)
          and any('bad arguments' in l for l in b.logs))
finally:
    for k in ('OF_DUTY', 'OF_DUTY_TREASURE_FADE_S', 'OF_DUTY_WIPE_RESTART_S', 'OF_DUTY_CLEAR_VARIANT'):
        os.environ.pop(k, None)

import inspect  # noqa: E402
src = inspect.getsource(bf.BridgeConn)
check("chat 'director ...' is a front TEST AID only with OF_DUTY=1", "text.startswith('director ') and os.environ.get('OF_DUTY') == '1'" in src)
check('on_client_ipc routes ClientTrigger to the duty hook', 'self._duty_client_trigger(p)' in inspect.getsource(bf.BridgeConn.on_client_ipc))

ok = sum(c for _, c in res)
print('E20 DUTY DIRECTOR CHECKS %d/%d' % (ok, len(res)))
sys.exit(0 if ok == len(res) else 1)
