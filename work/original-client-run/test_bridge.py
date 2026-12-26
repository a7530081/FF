# Stage E4 loopback self-test: the real .NET rules host (src/Reimagined.OriginalFront, scratch build in work/original-front-build,
# scratch state dir) + zone_c.py --bridge + a fabricated client. Proves internal consistency only, not client acceptance.
import json, os, shutil, struct, subprocess, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import lobby_b as lb
import bridge_front as bf
from test_lobby_b import free_port
from test_e3 import spawned, cipc, collect, P, finish
from test_zone_c import ipc_op, check, R

ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
DOTNET = os.path.join(ROOT, 'work', 'engine_route', 'dotnet', 'dotnet.exe')
DLL = os.path.join(ROOT, 'work', 'original-front-build', 'bin', 'Reimagined.OriginalFront', 'release', 'Reimagined.OriginalFront.dll')


class _FakeConn:
    def __init__(self):
        self.sent = []
        self.zs = type('ZS', (), {})(); self.zs.chara = dict(name='Local Tester', hp=900, level=13, content_id=1, class_id=7, world_id=1)

    def ipc(self, name, payload, opcode=None, src=None):
        self.sent.append((name, payload, src))


def _fake_bridge():
    import argparse, threading
    b = object.__new__(bf.BridgeConn)
    b.c = _FakeConn(); b.lock = threading.RLock(); b.logs = []; b.L = b.logs.append
    b.pending = []; b.qslot = None; b.qwait = []; b.held = []; b.client_gcd_ready = 0.0; b.client_cast_end = 0.0; b.q_timer_at = 0.0
    b.last_client_req = None; b.status_lists = {}; b.status_sent = {}; b.player_hp_max = 1000; b.player_mp_max = 10000; b.player_mp = 8000
    b.rules_player = 'me'; b.player = 0x10000001; b.in_world = False; b.zoning = False; b.actors = {}; b.seq_by_instance = {}
    b.shot_last = 0.0; b.shot_count = 0; b.global_seq = 0; b.rot = 0.0; b.seq0_sent = 0; b.intent_targets = {}; b.confirm_by_intent = {}
    b.a = argparse.Namespace(char_class=7, bridge_effect_hold=1, bridge_shot_trigger='', e3_effect_flags=0, bridge_player_utility='queue', e3_party='partylist', territory=140)
    b.party_ids = []
    return b


def pacing_tests():
    """E7: queue pacing, the Thunderhead status around a queued Thunder, no seq-0 Effect during a client cast (no rules host)."""
    b = _fake_bridge()
    def queued():
        return [struct.unpack_from('<HxxIII', p)[1:3] for n, p, _ in b.c.sent if n == 'ActorControlSelf' and struct.unpack_from('<H', p)[0] == bf.CAT_CAST_QUEUE]
    with b.lock:
        fire = dict(action=141, instance='i1', t=time.time(), target=0x40000002, secs=1.7, client_secs=2.0, gcd=True); b.pending.append(fire); b._q_submit(fire)
        addle = dict(action=7560, instance='i2', t=time.time(), target=0x40000002, secs=0, utility=True, gcd=False, effect={'actionId': 7560}); b.pending.append(addle); b._q_submit(addle)
        check('E7 queue: the first action goes out, the second waits while the slot is outstanding', queued() == [(1, 141)], str(queued()))
        b.pending.remove(fire); b._client_request(fire, dict(action=141, seq=5), time.time()); b._q_pump()
        check('E7 queue: the client 473 frees the slot; the oGCD goes out during the client cast (the client keeps it until the cast ends)',
              queued() == [(1, 141), (1, 7560)] and 2.3 < b.client_gcd_ready - time.time() <= 2.5 and b.client_cast_end > time.time() + 1.8, str(queued()))
        blizz = dict(action=142, instance='i3', t=time.time(), target=0x40000002, secs=1.7, client_secs=2.0, gcd=True); b.pending.append(blizz); b._q_submit(blizz)
        b.pending.remove(addle); b._client_request(addle, dict(action=7560, seq=6), time.time()); b._q_pump()
        check('E7 queue: a GCD is held while the client GCD has > %.2f s left (the client drops it silently above 0.5 s)' % bf.GCD_EARLY_S,
              queued()[-1] == (1, 7560), str(queued()))
        b.client_gcd_ready = time.time() + 0.3; b._q_pump()
        check('E7 queue: ... and sent once the client GCD is within the window', queued()[-1] == (1, 142), str(queued()))
        b.qslot = None
        thunder = dict(action=144, instance='i4', t=time.time(), target=0x40000002, secs=0, client_secs=0, gcd=True)
        b.status_lists['me'] = []; b.client_gcd_ready = 0; b.pending.append(thunder); b._q_submit(thunder)
        names = [n for n, _, _ in b.c.sent]
        k = len(names) - 1 - names[::-1].index('StatusEffectList')
        sel = b.c.sent[k][1]
        check('E7 Thunder: StatusEffectList with 3870 (雲砧) on the player is sent before its 0x750', b.c.sent[k][2] == b.player and
              struct.unpack_from('<H', sel, 0x14)[0] == bf.STATUS_THUNDERHEAD and b.c.sent[-1][0] == 'ActorControlSelf' and queued()[-1] == (1, 144))
        n0 = len(b.c.sent); b.client_cast_end = time.time() + 1.0
        b._seq0_effect({'actionId': 141, 'target': None, 'amount': 100, 'instance': 'i9'}, 'test')
        check('E7 no seq-0 player Effect while the client casts (it would leave Casting set: LogMessage 579 afterwards)', len(b.c.sent) == n0)
        b.client_cast_end = 0.0; b.qslot = dict(instance='q1', sent=True, action=152); n0 = len(b.c.sent)
        b._seq0_effect({'actionId': 142, 'target': None, 'amount': 100, 'instance': 'i8'}, 'test')
        check('E7 no seq-0 player Effect while a queued request is outstanding (e7d/e7e: 2-6 ms after the queue send -> 579)', len(b.c.sent) == n0)
        b.qslot = None; b._seq0_effect({'actionId': 141, 'target': None, 'amount': 100, 'instance': 'i9'}, 'test')
        check('E7 ... but sent (seq 0) when no client cast is active', b.c.sent[-1][0] == 'Effect' and struct.unpack_from('<H', b.c.sent[-1][1], 0x18)[0] == 0)
        n0 = len(b.c.sent); b.client_cast_end = time.time() + 0.2
        b._player_effect_after_cast({'actionId': 152, 'target': None, 'amount': 300, 'instance': 'i10'}, 7)
        held = len(b.c.sent) == n0
        b.lock.release(); time.sleep(0.45); b.lock.acquire()
        check('E7 a seq>0 player Effect is held until the client cast end + %.1f s (opt-in --bridge-effect-hold)' % bf.CAST_END_MARGIN_S,
              held and b.c.sent[-1][0] == 'Effect' and struct.unpack_from('<H', b.c.sent[-1][1], 0x18)[0] == 7, str(held))
        b.client_cast_end = time.time() + 2.0; n0 = len(b.c.sent)
        b._player_effect_after_cast({'actionId': 152, 'target': None, 'amount': 300, 'instance': 'i11'}, 8)
        held = len(b.c.sent) == n0
        ogcd = dict(action=7560, instance='i12', t=time.time(), target=0x40000002, secs=0, utility=True, gcd=False)
        b._client_request(ogcd, dict(action=7560, seq=9), time.time())
        check('E7 ... and released at once by the client\'s next 473 (e7e: the sheet-time estimate was 0.37 s late)',
              held and not b.held and any(n == 'Effect' and struct.unpack_from('<H', p, 0x18)[0] == 8 for n, p, _ in b.c.sent[n0:]), str(held))
        # E7 (e7f): no queue send at a monster spawned < SPAWN_SETTLE_S ago; then sent
        b.qslot = None; b.qwait = []; b.client_gcd_ready = 0.0
        b.actors['fresh'] = dict(rid='fresh', id=0x40000031, kind='enemy', name='x', hp=9, hp_max=9, level=1, t_spawn=time.time())
        nq = len(queued())
        fz = dict(action=141, instance='i20', t=time.time(), target=0x40000031, secs=1.7, client_secs=2.0, gcd=True); b.pending.append(fz); b._q_submit(fz)
        early = len(queued()) == nq
        b.actors['fresh']['t_spawn'] = time.time() - bf.SPAWN_SETTLE_S - 0.1; b._q_pump()
        check('E7 a queue at a monster spawned < %.1f s ago waits (e7f 「無法指定目標。」), then goes out' % bf.SPAWN_SETTLE_S,
              early and queued()[-1] == (1, 141) and b.qslot is fz, str(queued()[-2:]))
        b.qslot = None; b.pending.remove(fz); del b.actors['fresh']
        b.a.bridge_effect_hold = 0; b.client_cast_end = time.time() + 2.0; n0 = len(b.c.sent)
        b._player_effect_after_cast({'actionId': 152, 'target': None, 'amount': 300, 'instance': 'i13'}, 10)
        check('E7 default (no --bridge-effect-hold): the seq>0 Effect goes out at once', len(b.c.sent) == n0 + 1 and b.c.sent[-1][0] == 'Effect')
        b.client_cast_end = 0.0; b.qslot = None
        b.actors['m1'] = dict(rid='m1', id=0x40000009, kind='enemy', name='x', hp=500, hp_max=900, level=12, mp=0, mp_max=0)
        b.in_world = True
        b.r_status(dict(id='m1', statuses=[dict(statusId=161, seconds=24.0, source='me')]))
        sel = b.c.sent[-1]
        check('E7 status on a monster: StatusEffectList from the monster, HP kept, Thunder DoT 161 for 24 s from the player',
              sel[0] == 'StatusEffectList' and sel[2] == 0x40000009 and struct.unpack_from('<II', sel[1], 4) == (500, 900) and
              struct.unpack_from('<HHfI', sel[1], 0x14) == (161, 0, 24.0, b.player))
        b.in_world = False
        # E7: enemies whose BNpcBase has NpcEquip carry its models (e7c giants were invisible/untargetable without them)
        b.models = {int(k): v for k, v in bf.load_json('bnpc-models.json')['bases'].items()}
        b.free = list(range(1, 20)); b.next_id = 0x40000020
        b.r_spawn(dict(id='g1', kind='enemy', x=0, y=0, z=0, name='月滴打樁巨人', hp=900, hpMax=900, level=35, bnpcBase=110, bnpcName=314))
        sp = b.c.sent[-1][1]
        check('E7 NpcSpawn of BNpcBase 110 (ModelChara 12, demihuman) carries NpcEquip 356: head 5 v1, body 1 v5 @CommonSpawn+0x1fc, main weapon',
              b.c.sent[-1][0] == 'NpcSpawn' and struct.unpack_from('<II', sp, 0x10 + 0x1fc) == (65541, 327681) and
              struct.unpack_from('<Q', sp, 0x10 + 0x10)[0] == 4295040840 and struct.unpack_from('<H', sp, 0x10 + 0x60)[0] == 12)
        b.r_spawn(dict(id='s1', kind='enemy', x=0, y=0, z=0, name='星點栗鼠', hp=90, hpMax=90, level=5, bnpcBase=351, bnpcName=262))
        sp = b.c.sent[-1][1]
        check('E7 ... a monster model without NpcEquip (BNpcBase 351) keeps empty gear slots', struct.unpack_from('<IQ', sp, 0x10 + 0x1fc)[0] == 0 and
              struct.unpack_from('<Q', sp, 0x10 + 0x10)[0] == 0)
        # E8 item 6: a human monster (ModelChara 0) carries the 26 BNpcCustomize bytes at CommonSpawn +0x252 plus its NpcEquip gear
        hb = next(int(k) for k, v in sorted(b.models.items()) if v.get('customize26') and v.get('modelChara') == 0 and v.get('gear'))
        b.r_spawn(dict(id='h1', kind='enemy', x=0, y=0, z=0, name='human', hp=900, hpMax=900, level=30, bnpcBase=hb, bnpcName=1))
        sp = b.c.sent[-1][1]
        check('E8 NpcSpawn of a human monster (BNpcBase %d, ModelChara 0): customize = BNpcCustomize row %s @+0x252, gear set' % (hb, b.models[hb]['bnpcCustomize']),
              list(sp[0x10 + 0x252:0x10 + 0x26c]) == b.models[hb]['customize26'] and struct.unpack_from('<H', sp, 0x10 + 0x60)[0] == 0 and
              any(struct.unpack_from('<10I', sp, 0x10 + 0x1fc)))
        sp_g = [s for s in b.c.sent if s[0] == 'NpcSpawn'][0][1]
        # E22: an index freed by a despawn rests INDEX_COOL_S before reuse (e22-pthm1: delete + respawn into idx 49 within 0.5 s, no requests)
        b.hate = getattr(b, 'hate', set()); i_s1 = b.actors['s1']['index']; b.r_despawn(dict(id='s1'))
        b.r_spawn(dict(id='s2', kind='enemy', x=0, y=0, z=0, name='星點栗鼠', hp=90, hpMax=90, level=5, bnpcBase=351, bnpcName=262))
        check('E22 a just-freed spawn index is not reused at once (%d -> %d)' % (i_s1, b.actors['s2']['index']), b.actors['s2']['index'] != i_s1)
        check('E8 ... a non-human monster model gets no customize bytes', not any(sp_g[0x10 + 0x252:0x10 + 0x26c]))
        # E7 RoleRotation: HoT ticks as floating text from the target; a raised ally is spawned again standing, party rows rebuilt
        b.in_world = True; b.player_cast = 'queue'; b.hate = set(); b.player_mp = 8000
        b.r_spawn(dict(id='a1', kind='ally', x=1, y=0, z=1, name='Ally', jobId='cnj', hp=500, hpMax=500, mp=100, mpMax=100, level=10))
        old_id = b.actors['a1']['id']; b.party_ids = ['a1']
        n0 = len(b.c.sent)
        b.r_effect(dict(source='a1', actionId=137, ability='cnj.regen', target='a1', amount=40, heal=True, tick='hot'))
        hot = b.c.sent[n0:]
        check('E7 HoT tick (rules "healed" Detail hot:<status>): one ActorControl 23 (0, 4, amount) from the target, no Effect replay',
              [n for n, _, _ in hot] == ['ActorControl'] and hot[0][2] == old_id and struct.unpack_from('<HxxIII', hot[0][1])[0:3] == (23, 0, 4), str(hot))
        # E20: the default is the native stand-up (OF_NATIVE_DEATH unset = on): same actor, ActorControl 200 first (order 'a', E10 MEASURED)
        b.r_death(dict(id='a1', killer='m1')); n0 = len(b.c.sent)
        b.r_raise(dict(id='a1', source='a2', ability='cnj.raise', hp=150))
        names = [n for n, _, _ in b.c.sent[n0:]]
        check('E20 raised ally (default native): ActorControl 200 on the same actor, no respawn',
              names[:1] == ['ActorControl'] and 'DeleteActor' not in names and b.actors['a1']['id'] == old_id
              and struct.unpack_from('<H', b.c.sent[n0][1])[0] == 200, str(names))
        # E7 path kept behind OF_NATIVE_DEATH=0
        os.environ['OF_NATIVE_DEATH'] = '0'
        try:
            b.r_death(dict(id='a1', killer='m1')); n0 = len(b.c.sent)
            b.r_raise(dict(id='a1', source='a2', ability='cnj.raise', hp=150))
        finally:
            os.environ.pop('OF_NATIVE_DEATH', None)
        names = [n for n, _, _ in b.c.sent[n0:]]
        a1 = b.actors.get('a1')
        check('E7 raised ally (OF_NATIVE_DEATH=0): DeleteActor, NpcSpawn standing with the rules HP, PartyList rebuilt with the new actor id',
              names[:2] == ['DeleteActor', 'NpcSpawn'] and 'PartyList' in names and a1 and a1['id'] != old_id and a1['hp'] == 150, str(names))
        b.in_world = False


class _FakeLink:
    def __init__(self):
        self.out = []

    def send(self, **m):
        self.out.append(m)


def client_timed_tests():
    """E8 item 1: rules intent -> 0x750 queue -> client 473 -> confirm to the rules -> confirmed -> ActorCast echo, effects with the
    request's seq (every target of an area spell), refusal -> ACS 700, queue release -> intent-failed; item 3 auto-attack Effect."""
    b = _fake_bridge(); b.link = _FakeLink(); b.manual = {}; b.pos = (0.0, 0.0, 0.0)
    b.intent_targets = {}; b.confirm_by_intent = {}; b.seq0_sent = 0; b.player_cast = 'queue'
    b.actors = {'m1': dict(rid='m1', id=0x40000002, index=3, kind='enemy', pos=(1, 0, 1), rot=0.0, name='x', hp=900, hp_max=1000, t_spawn=0.0),
                'a1': dict(rid='a1', id=0x40000003, index=4, kind='ally', pos=(2, 0, 2), rot=0.0, name='y', job='MRD', hp=900, hp_max=1000, mp=0, mp_max=0)}
    b.in_world = True
    def queued():
        return [struct.unpack_from('<HxxIII', p)[1:4] for n, p, _ in b.c.sent if n == 'ActorControlSelf' and struct.unpack_from('<H', p)[0] == bf.CAT_CAST_QUEUE]
    with b.lock:
        # E8 e8b: before the client's FinishZoning (ready not yet sent) nothing goes to the queue (the client answers 579)
        b.zone_finished = False
        b.r_intent(dict(type='intent', source='me', actionId=141, ability='thm.fire', target='m1', instance='me:intent:1', gcd=True, sheetCastSeconds=2.5))
        check('E8 no queue send before the client FinishZoning (e8b: refused 「目前狀態無法使用。」)', queued() == [] and b.qwait, str(queued()))
        b.zone_finished = True; b._q_pump()
        check('E8 intent: the rules decision goes to the client queue (0x750 Fire -> monster), the rules have not started a cast',
              queued() == [(1, 141, 0x40000002)] and b.pending and b.pending[0]['intent'], str(queued()))
        req = struct.pack('<BBxxIHHHxxQI', 1, 1, 141, 31, 0, 0, 0x40000002, 0) + bytes(4)
        b.on_action(473, req)
        conf = [m for m in b.link.out if m.get('type') == 'confirm']
        check('E8 the client 473 for the intent is sent to the rules as confirm (seq, action, rules target, intent, client time)',
              conf and conf[-1]['seq'] == 31 and conf[-1]['actionId'] == 141 and conf[-1]['target'] == 'm1' and conf[-1]['intent'] == 'me:intent:1'
              and abs(conf[-1]['clientT'] - time.time()) < 2 and not b.pending and b.qslot is None, str(conf))
        n0 = len(b.c.sent)
        b.r_confirmed(dict(type='confirmed', seq=31, actionId=141, intent='me:intent:1', instance='me:7', accepted=True, castSeconds=2.13, sheetCastSeconds=2.5))
        casts = [p for n, p, s in b.c.sent[n0:] if n == 'ActorCast' and s == b.player]
        check('E8 confirmed -> ActorCast echo with the rules cast seconds; instance mapped to the request seq',
              casts and b.seq_by_instance.get('me:7') == 31, str(casts))
        b.a.bridge_effect_hold = 0
        b.r_cast(dict(source='me', actionId=141, castSeconds=2.13, target='m1', instance='me:7'))
        check('E8 the rules cast message for a confirmed instance is not queued again', queued() == [(1, 141, 0x40000002)], str(queued()))
        n0 = len(b.c.sent)
        b.r_effect(dict(source='me', actionId=141, target='m1', amount=300, instance='me:7'))
        b.r_effect(dict(source='me', actionId=141, target='m1', amount=280, instance='me:7'))
        effs = [p for n, p, s in b.c.sent[n0:] if n == 'Effect' and s == b.player]
        check('E8 every effect of the confirmed cast (area: one per target) answers seq 31, none with seq 0',
              len(effs) == 2 and all(struct.unpack_from('<H', e, 0x18)[0] == 31 for e in effs) and b.seq0_sent == 0)
        # refusal at confirm time
        b.r_intent(dict(type='intent', source='me', actionId=142, target='m1', instance='me:intent:2', gcd=True))
        b.client_gcd_ready = 0; b.qslot = None; b._q_pump()
        b.on_action(473, struct.pack('<BBxxIHHHxxQI', 1, 1, 142, 32, 0, 0, 0x40000002, 0) + bytes(4))
        n0 = len(b.c.sent)
        b.r_confirmed(dict(type='confirmed', seq=32, actionId=142, intent='me:intent:2', accepted=False, reason='target-out-of-range-or-sight'))
        rej = [p for n, p, s in b.c.sent[n0:] if n == 'ActorControlSelf' and struct.unpack_from('<H', p)[0] == 700]
        check('E8 a confirm refused by the rules ends the client cast (ACS 700 with the request seq)', rej and struct.unpack_from('<I', rej[0], 0x18)[0] == 32)
        # no request: queue slot released -> intent-failed to the rules
        b.client_gcd_ready = 0; b.qslot = None
        b.r_intent(dict(type='intent', source='me', actionId=144, target='m1', instance='me:intent:3', gcd=True))
        b.qslot['t'] -= bf.Q_HOLD_S + 0.1; b._q_pump()
        fail = [m for m in b.link.out if m.get('type') == 'intent-failed']
        check('E8 an intent the client never requested is reported to the rules (intent-failed) and dropped here',
              fail and fail[-1]['intent'] == 'me:intent:3' and not any(p.get('instance') == 'me:intent:3' for p in b.pending), str(fail))
        b.r_intent_expired(dict(type='intent-expired', instance='me:intent:3', reason='timeout'))
        # a 473 with no intent goes to the rules as the client's own request
        b.on_action(473, struct.pack('<BBxxIHHHxxQI', 1, 1, 7562, 33, 0, 0, b.player, 0) + bytes(4))
        conf = [m for m in b.link.out if m.get('type') == 'confirm']
        check('E8 a request without a queued intent is confirmed to the rules as the client own choice (intent None)',
              conf[-1]['seq'] == 33 and conf[-1]['intent'] is None, str(conf[-1]))
        # item 3: rules auto-attack from an ally -> native Effect from the ally, TC Action 7, damage number
        n0 = len(b.c.sent)
        b.r_effect(dict(source='a1', actionId=7, ability='auto-attack', target='m1', amount=90, instance='a1:auto:1', auto=True))
        aa = [(p, s) for n, p, s in b.c.sent[n0:] if n == 'Effect']
        check('E8 ally auto-attack -> Effect from the ally, action 7 (攻擊), animation 7, damage 90 on the monster',
              aa and aa[0][1] == 0x40000003 and struct.unpack_from('<I', aa[0][0], 8)[0] == 7 and struct.unpack_from('<H', aa[0][0], 0x1c)[0] == 7
              and struct.unpack_from('<H', aa[0][0], 0x2a + 6)[0] == 90 and struct.unpack_from('<Q', aa[0][0], 0)[0] == 0x40000002)
        # E11 (e11-c2/p1): the client reports its position in pairs ~1 ms apart; the second (the MoveTo stop point) must reach the
        # rules even though the base handler has already set self.pos to it; an unchanged repeat inside 0.1 s is still held back
        b.link.out.clear(); b.last_pos_sent = 0.0; t0 = 1000.0
        for i, (pt, dt) in enumerate([((89.864, 8.643, -30.939), 0.0), ((90.737, 8.585, -31.332), 0.001), ((90.737, 8.585, -31.332), 0.002)]):
            b.pos = pt      # what the base handler (e3_exp POS log) does before the bridge sees the report
            b._forward_pos(dict(pos=pt, rot=2.0, src='move'), t0 + dt)
        fw = [(m['x'], m['z']) for m in b.link.out if m.get('type') == 'pos']
        check('E11 both reports of a 1 ms client pair reach the rules (stop point not dropped); the identical repeat is held back',
              fw == [(89.864, -30.939), (90.737, -31.332)], str(fw))


def main():
    # pure builders
    mv = bf.p_actor_move((10.0, -2.0, 30.0), 0.0)
    check('ActorMove 222 builder: 16 B, flags 0x80, speed 60, x/y/z quantised v*32.767+0x8000', len(mv) == 16 and
          struct.unpack('<HHBBHHHI', mv)[1:4] == (0x80, 60, 0) and abs((struct.unpack_from('<H', mv, 6)[0] - 0x8000) / 32.767 - 10.0) < 0.05)
    check('ActorSetPos 937 builder: 24 B, f32 xyz @8', len(bf.p_actor_set_pos((1, 2, 3), 0)) == 24 and
          struct.unpack_from('<fff', bf.p_actor_set_pos((1, 2, 3), 0), 8) == (1, 2, 3))
    cz, main_w, off, gear, src = bf.look('GLA')
    check('ally look GLA from ENpcBase 1010355: 26-byte customize, sword u64, 10 gear slots', len(cz) == 26 and main_w & 0xFFFF == 201 and
          len(gear) == 10 and gear[1] & 0xFFFF > 0, src)   # E24 gear audit (b)7: companion body from the recommended gear (was model 3)
    pl = bf.dress_player(bytes(664))
    check('player start gear in PlayerSpawn CommonSpawn: main 2055 model @+0x30, body/hands/legs/feet 84 v2 @+0x220',
          struct.unpack_from('<Q', pl, 0x30)[0] == bf.PLAYER_MAIN and struct.unpack_from('<10I', pl, 0x20 + 0x1fc)[1:5] == (131156,) * 4)
    chat = struct.pack('<IIffffH', 0, 1, 0, 0, 0, 0, 10) + 'recruit'.encode() + bytes(1056 - 0x1a - 7)
    check('chat 674 decoder', bf.decode_chat(chat) == (10, 'recruit'))
    pacing_tests()
    client_timed_tests()
    # live loopback with the real rules host
    if not os.path.exists(DLL):
        check('bridge DLL built (sh work/original-front-build.sh)', False, DLL); return
    port = free_port(); state = tempfile.mkdtemp(prefix='of-bridge-test-')
    env = dict(os.environ, DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=os.path.join(ROOT, 'work', 'engine_route', 'dotnet-home'))
    host = subprocess.Popen([DOTNET, DLL, '--project-root', ROOT, '--state', state, '--port', str(port), '--start-near-monster'],
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env, text=True, encoding='utf-8')
    try:
        line = host.stdout.readline()
        while line and not line.startswith('READY'):          # E5: SHEET/SPAWNS diagnostics come first
            line = host.stdout.readline()
        check('rules host READY on 127.0.0.1:%d' % port, line.startswith('READY'), line.strip())
        # E8: the host's TIMELINE log is verbose; drain its stdout all along (a full pipe blocked the host mid-test)
        host_lines = []
        import threading
        threading.Thread(target=lambda: host_lines.extend(iter(host.stdout.readline, '')), daemon=True).start()
        ctl = os.path.join(state, 'control.txt'); open(ctl, 'w').close()
        box, t, z, actor, ports, pre = spawned('-bridge', ['--bridge', str(port), '--e3-load', 'all', '--e3-allies', '--e3-party', 'helpers',
                                                          '--e3-control', ctl, '--bridge-player-cast', 'queue'])
        # E8: the host holds the field until the client's FinishZoning (ClientTrigger 0xC9), as the real client sends after loading
        cipc(z, actor, bf.e3.C_TRIGGER, struct.pack("<H", bf.e3.TRIGGER_FINISH_ZONING) + bytes(30))
        init = [P(sg) for h, sg in pre if ipc_op(sg) == 916]
        terr = struct.unpack_from('<H', init[0], 2)[0] if init else None
        check('InitZone carries the rules entry territory 140', terr == 140, str(terr))
        sp = [P(sg) for h, sg in pre if ipc_op(sg) == 159]
        check('PlayerSpawn dressed (main weapon model of Item 2055)', sp and struct.unpack_from('<Q', sp[-1], 0x30)[0] == bf.PLAYER_MAIN)
        got = collect(z, 3.0)
        enemies = [sg for sg in got if ipc_op(sg) == 198 and P(sg)[0x82] == 5]
        check('rules monsters spawned as NpcSpawn (enemy subkind 5, BNpcName/ModelChara set)', len(enemies) > 3 and
              all(struct.unpack_from('<I', P(s), 0x44)[0] > 0 for s in enemies), '%d enemies' % len(enemies))
        gauges = [P(sg) for h, sg in pre if ipc_op(sg) == 987] + [P(sg) for sg in got if ipc_op(sg) == 987]
        check('E6 ActorGauge 987 after PlayerSpawn: 16 B, ClassJob 7 (THM), empty', gauges and len(gauges[0]) == 16 and gauges[0][0] == 7, str([g.hex() for g in gauges[:2]]))
        with open(ctl, 'a') as f:
            f.write('recruit\n')
        got = collect(z, 14.0)
        ops = [ipc_op(sg) for sg in got]
        allies = [sg for sg in got if ipc_op(sg) == 198 and P(sg)[0x82] == bf.ALLY_SUBKIND_NAMED]
        check('E5 allies carry their own name string (subkind 3, bnpc_name 0)', allies and all(P(s)[0x10 + 0x232] != 0 and
              struct.unpack_from('<I', P(s), 0x10 + 0x34)[0] == 0 for s in allies))
        check('recruit -> 3 allies (subkind 3, ModelChara 0, dressed: body gear set)', len(allies) == 3 and
              all(struct.unpack_from('<I', P(s), 0x10 + 0x1fc + 4)[0] != 0 for s in allies), '%d allies' % len(allies))
        acs = [P(sg) for sg in got if ipc_op(sg) == 522]
        helpers = [struct.unpack_from('<HxxIII', a) for a in acs if struct.unpack_from('<H', a)[0] == 276]
        check('party helpers: slot 0 = player, allies in slots 1..3', sorted(h[1] for h in helpers) == [0, 1, 2, 3], str(helpers))
        check('E5 helper DataId = DawnMember row of the ally class (no RDM row 1)', helpers and all(h[3] in bf.DAWN_ROW_BY_CLASSJOB.values() for h in helpers if h[2] == 1), str(helpers))
        queue = [struct.unpack_from('<HxxII', a) for a in acs if struct.unpack_from('<H', a)[0] == bf.CAT_CAST_QUEUE]
        # E10: a 0x750 with type 0 is the queue clear (launch_mem E10_STUB), sent when the rules expire a queued intent
        fills = [q for q in queue if q[1] != 0]
        check('player auto-cast -> ActorControlSelf 0x750 (type 1, Blizzard 142) for the native queue', fills and fills[0][1:] == (1, 142), str(queue[:3]))
        check('E10 queue clears are 0x750 with type 0 and action 0 only', all(q[1:] == (0, 0) for q in queue if q[1] == 0), str([q for q in queue if q[1] == 0][:3]))
        check('ActorMove 222 sent for moving NPCs', 222 in ops)
        sel = [P(sg) for sg in got if ipc_op(sg) == 851]
        check('E6 StatusEffectList 851 per ally (HP/max HP/MP/max MP for the helper rows)', len(sel) >= 3 and
              all(struct.unpack_from('<I', x, 8)[0] > 0 and struct.unpack_from('<H', x, 0xe)[0] > 0 for x in sel[:3]), '%d' % len(sel))
        allyspawn_mp = [struct.unpack_from('<HH', P(s), 0x10 + 0x5a) for s in allies]
        check('E6 ally NpcSpawn MP/max MP from the rules (not a constant)', allies and all(m[1] > 0 for m in allyspawn_mp), str(allyspawn_mp))
        # the client answers a fresh queued action with its own request 473 (seq 21) -> Effect echoing seq 21
        got2 = []; tgt = None; t0 = time.time()
        while tgt is None and time.time() - t0 < 20:
            chunk = collect(z, 0.1); got2 += chunk
            for sg in chunk:
                if ipc_op(sg) == 522 and struct.unpack_from('<H', P(sg))[0] == bf.CAT_CAST_QUEUE:
                    tgt = struct.unpack_from('<HxxIII', P(sg))[3]
        cipc(z, actor, 473, struct.pack('<BBxxIHHHxxQI', 1, 1, 142, 21, 0, 0, tgt or 0, 0) + bytes(4))
        more = collect(z, 4.0); got2 += more
        eff = [P(sg) for sg in more if ipc_op(sg) == 872 and sg['src'] == actor]
        rej = [P(sg) for sg in more if ipc_op(sg) == 522 and struct.unpack_from('<H', P(sg))[0] == 700]
        check('client 473 right after a queue -> player Effect echoing seq 21 (or cat 700 seq 21 if the rules cancelled the cast)',
              any(struct.unpack_from('<H', e, 0x18)[0] == 21 for e in eff) or any(struct.unpack_from('<I', r, 0x18)[0] == 21 for r in rej),
              str([struct.unpack_from('<H', e, 0x18)[0] for e in eff]))
        # E8: with client-timed casts the allies open on the player's first CONFIRMED cast (CompanionOpenOnPlayerCast), so the
        # fights (and their Effects/HP updates) start after the fabricated client's 473 above
        more2 = collect(z, 8.0); got2 += more2
        ops2 = ops + [ipc_op(sg) for sg in got2]
        check('ally/enemy Effect 872 and UpdateHpMpTp 589 sent', 872 in ops2 and 589 in ops2, str(sorted(set(ops2))))
        deaths = [sg for sg in got + got2 if ipc_op(sg) == 921 and struct.unpack_from('<H', P(sg))[0] == 14]
        check('a monster died (ActorControl 14 from the monster)', bool(deaths))
        with open(ctl, 'a') as f:
            f.write('disband\n')
        got3 = collect(z, 2.0)
        dels = {sg['src'] for sg in got3 if ipc_op(sg) == 706}
        check('disband -> DeleteActor for every ally', {sg['src'] for sg in allies} <= dels)
        # E18 衝刺: client 473 type 1 action 3 -> rules sprint -> Effect (GainEffect kind 14, param 30, status 50) echoing the seq
        # and the player's StatusEffectList with 50; a second one inside the 60 s recast -> ACS 700 echoing its seq
        cipc(z, actor, 473, struct.pack('<BBxxIHHHxxQI', 1, 1, 3, 31, 0, 0, actor, 0) + bytes(4))
        sp1 = collect(z, 2.0)
        gain = struct.pack('<BBBHBH', 14, 0, 48, 30, 0, 50)
        eff = [P(sg) for sg in sp1 if ipc_op(sg) == 872 and sg['src'] == actor and struct.unpack_from('<H', P(sg), 0x18)[0] == 31]
        check('E18 sprint 473 -> Effect echoing seq 31 with GainEffect status 50 param 30', eff and gain in eff[0], str(len(eff)))
        sel = [P(sg) for sg in sp1 if ipc_op(sg) == 851 and sg['src'] == actor]
        check('E18 sprint -> player StatusEffectList 851 carries status 50', any(struct.pack('<H', 50) in x[0x14:] for x in sel), '%d lists' % len(sel))
        cipc(z, actor, 473, struct.pack('<BBxxIHHHxxQI', 1, 1, 3, 32, 0, 0, actor, 0) + bytes(4))
        sp2 = collect(z, 2.0)
        rej = [P(sg) for sg in sp2 if ipc_op(sg) == 522 and struct.unpack_from('<H', P(sg))[0] == 700 and struct.unpack_from('<I', P(sg), 0x18)[0] == 32]
        check('E18 second sprint inside the 60 s recast -> ACS 700 seq 32 (rules refusal)', bool(rej))
        # chat command and zone jump decode paths
        cipc(z, actor, 674, struct.pack('<IIffffH', 0, actor, 0, 0, 0, 0, 10) + b'auto off' + bytes(1056 - 0x1a - 8))
        collect(z, 0.5)
        ports, log = finish(box, t, z, ports, 'bridge')
        if os.environ.get('BRIDGE_TEST_LOG'):
            open(os.environ['BRIDGE_TEST_LOG'], 'w', encoding='utf-8').write(log)
        check('chat "auto off" reached the rules', 'CHAT (10, \'auto off\')' in log and 'auto=False' in log)
    finally:
        host.terminate()
        try:
            host.wait(timeout=10)
        except subprocess.TimeoutExpired:
            host.kill()
        time.sleep(0.3)
        out = ''.join(locals().get('host_lines') or [])
        shutil.rmtree(state, ignore_errors=True)
        if os.environ.get('BRIDGE_TEST_LOG'):
            open(os.environ['BRIDGE_TEST_LOG'] + '.host', 'w', encoding='utf-8').write(out or '')
    check('rules host exited, no errors', 'HANDLE ERROR' not in (out or ''), (out or '')[-300:])


if __name__ == '__main__':
    main()
    print('\nRESULT %d/%d passed' % (sum(1 for r in R if r[1]), len(R)))
    sys.exit(0 if all(r[1] for r in R) else 1)
