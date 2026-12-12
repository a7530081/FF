"""E26-hittiming engineering checks (no sockets, no client, fake clock): hit_timing.py and its guarded hooks in bridge_front.py.
Run: python -B test_hit_timing.py
  1. OFF: with OF_HIT_TMB / OF_HIT_RESULT / OF_MOB_CASTBAR unset the scripted sequence reproduces hit_timing_golden.py (recorded
     before any hook existed) record for record: packets, payload bytes, source actors, order, times and log lines.
  2. DATA: data/original-client/action-hit-frames.json against its generator and the local raw TMB copies.
  3. OF_HIT_TMB=1, 4. OF_HIT_RESULT=1/2, 5. OF_MOB_CASTBAR=1: the on-state rules, including the cases the spec critique listed.
None of this says what the client shows: the 280 packet and the 0.3 s cast-bar rule are INFERRED, C011 = fly text is INFERRED."""
import os, re, sys, json, struct, subprocess, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
import hit_timing_kit as kit  # noqa: E402
for _k in kit.SWITCHES + ('OF_HIT_DELAY_S',):
    os.environ.pop(_k, None)          # the suites assert the default state; a switch left set in the calling shell must not reach them
import bridge_front as bf  # noqa: E402
import hit_timing as ht    # noqa: E402
import hit_timing_golden as gold  # noqa: E402

res = []
def check(n, c): res.append((n, bool(c))); print(('PASS ' if c else 'FAIL ') + 'hit ' + n)

P, MOB, MOB2, ALLY = kit.PLAYER, kit.MOB, kit.MOB2, kit.ALLY
D = bf.HIT_DELAY_S


def sends(b, name, src=None):
    return [r for r in b.rec if r[0] == 'send' and r[2] == name and (src is None or r[4] == src)]

def ups(b, src=None): return sends(b, 'UpdateHpMpTp', src)
def erbs(b): return [r for r in b.rec if r[0] == 'ipc' and r[2] == 'EffectResultBasic']
def hp_of(r): return struct.unpack_from('<I', bytes.fromhex(r[3]), 0)[0]
def erb_fields(r):
    p = bytes.fromhex(r[3]); return dict(n=p[0], seq=struct.unpack_from('<I', p, 4)[0], actor=struct.unpack_from('<I', p, 8)[0],
                                         hp=struct.unpack_from('<I', p, 0xc)[0], idx=p[0x10], size=len(p), src=r[4], op=r[5], t=r[1])
def near(x, y, tol=0.02): return abs(x - y) <= tol
def logs(b, s): return [l for l in b.logs if s in l]
def fresh(**env):
    ht.configure(env); kit.install(); return kit.bridge(bf)
def eff(src, act, tgt, amount, inst, **kw):
    m = {'source': src, 'actionId': act, 'target': tgt, 'amount': amount, 'instance': inst}; m.update(kw); return m
hp = kit.hp


# ---------------------------------------------------------------- 1. OFF
check('switches unset: hit_timing ON / RESULT / CASTBAR / ACTIVE are all off', not ht.ON and not ht.RESULT and not ht.CASTBAR and not ht.ACTIVE)
check('OF_HIT_DELAY_S default 0.6 (this file needs the default)', D == 0.6)
kept = []
got = kit.off_script(bf, kept)
G = gold.GOLDEN
check('off golden: %d scenarios, %d records recorded before the hooks' % (len(G), sum(len(v) for v in G.values())), len(G) == 20 and sum(len(v) for v in G.values()) == 144)
check('off golden: same scenario names in the same order', list(got) == list(G))
bad = [k for k in G if json.loads(json.dumps(got.get(k))) != G[k]]
check('off golden: every packet (name, payload bytes, source, opcode), log line, order and time equal (%s)' % (bad or 'all equal'), not bad)
check('off: hit_timing opened no file', ht.loads == [] and ht._table is None and ht._mob_casts is None)
check('off: no hit_timing state or stamp on any bridge (%d bridges)' % len(kept),
      len(kept) == 20 and not any('ht' in b.__dict__ for b in kept) and not any('_htg' in str(b.__dict__.get('hp_q', {})) for b in kept))
check('off: no opcode-280 packet anywhere in the golden run', not any(r[0] != 'log' and (r[2] == 'EffectResultBasic' or r[5] == 280) for v in got.values() for r in v))
src_lines = open(os.path.join(HERE, 'bridge_front.py'), encoding='utf-8').read().splitlines()
uses = [l.strip() for l in src_lines if re.search(r'(?<![A-Za-z_\.])ht\.', l.split('#')[0])]
unguarded = [l for l in uses if not ('if ht.ACTIVE' in l or 'if ht.ON' in l or 'if ht.RESULT' in l or 'if ht.CASTBAR' in l or l.startswith('d = ht.note('))]
check('every hit_timing call in bridge_front.py sits behind an `if ht.<switch>` guard (%d uses, unguarded %s)' % (len(uses), unguarded), len(uses) == 11 and not unguarded)
check('the one unguarded-looking line (d = ht.note) is directly under `if ht.ACTIVE:`',
      any(a.strip().startswith('if ht.ACTIVE:') and b.strip().startswith('d = ht.note(') for a, b in zip(src_lines, src_lines[1:])))
env = {k: v for k, v in os.environ.items() if k not in kit.SWITCHES}
code = "import hit_timing as h; print(h.ON, h.RESULT, h.CASTBAR, h.ACTIVE, h.CAP_S, h.MIN_S, h.CUT_S, h.loads)"
out = subprocess.run([sys.executable, '-B', '-c', code], cwd=HERE, env=env, capture_output=True, text=True).stdout.strip()
check('subprocess, switches unset: %s' % out, out == 'False 0 False False 2.0 0.1 0.3 []')
env2 = dict(env, OF_HIT_TMB='1', OF_HIT_RESULT='2', OF_MOB_CASTBAR='1', OF_HIT_TMB_CAP_S='1.5', OF_HIT_TMB_MIN_S='0.2', OF_MOB_CASTBAR_CUT_S='0.25')
out = subprocess.run([sys.executable, '-B', '-c', code], cwd=HERE, env=env2, capture_output=True, text=True).stdout.strip()
check('subprocess, switches set: the environment reaches the flags, still no file opened at import (%s)' % out, out == 'True 2 True True 1.5 0.2 0.25 []')
env3 = dict(env, OF_HIT_TMB='0', OF_HIT_RESULT='yes', OF_MOB_CASTBAR='true')
out = subprocess.run([sys.executable, '-B', '-c', code], cwd=HERE, env=env3, capture_output=True, text=True).stdout.strip()
check('subprocess: only the exact values 1 (and 2 for RESULT) switch anything on (%s)' % out, out.startswith('False 0 False False'))

# ---------------------------------------------------------------- 2. DATA
doc = json.load(open(ht.HIT_FRAMES, encoding='utf-8'))
rows = {r['actionId']: r for r in doc['actions']}
check('data: 127 rows, count field agrees, fps 30', len(rows) == 127 == doc['count'] and doc['fps'] == 30)
spot = {141: 26, 142: 21, 144: 27, 119: 30, 121: 30, 9: 14, 152: 34, 21: 43, 45: 45, 139: 60, 97: 40, 158: 0, 7561: 0, 204: 108, 205: 131}
check('data: spot C011 frames %s' % {k: rows.get(k, {}).get('c011Frame') for k in spot}, all(rows.get(k, {}).get('c011Frame') == v for k, v in spot.items()))
check('data: no row for auto-attack 7 / 8', 7 not in rows and 8 not in rows)
check('data: every row names a local .tmb path, a raw file, a 64-hex sha256 and source local-tmb',
      all(r['tmb'].endswith('.tmb') and r['rawFile'].startswith('state/conversion-cache/vfx/actions/raw/') and len(r['sha256']) == 64 and r['source'] == 'local-tmb'
          and r['seconds'] == round(r['c011Frame'] / 30, 4) for r in rows.values()))
check('data: the INFERRED label for C011 = fly text is in the file', any('INFERRED' in v for v in doc['labels'].values()))
man = os.path.join(ROOT, 'state', 'conversion-cache', 'vfx', 'actions', 'presentation.json')
if os.path.exists(man):
    r = subprocess.run([sys.executable, '-B', os.path.join(ROOT, 'tools', 'original-client', 'build_action_hit_frames.py'), '--check'], capture_output=True, text=True)
    check('data: generator --check clean against the local cache (%s)' % r.stdout.strip(), r.returncode == 0)
    mdoc = json.load(open(man, encoding='utf-8'))
    check('data: every row sha256 equals the manifest sha256 of its timeline and the raw file on disk',
          all(mdoc['sources'][r['tmb']]['sha256'] == r['sha256'] == hashlib.sha256(open(os.path.join(ROOT, r['rawFile']), 'rb').read()).hexdigest() for r in rows.values()))
    check('data: manifest sha256 recorded in the file is the current manifest', doc['manifestSha256'] == hashlib.sha256(open(man, 'rb').read()).hexdigest())
else:
    print('SKIP hit data: state/conversion-cache is not on this machine (git-ignored local cache); generator and sha checks not run')

# ---------------------------------------------------------------- 3. OF_HIT_TMB=1
TMB = {'OF_HIT_TMB': '1'}
def land(act, **env):
    b = fresh(**(env or TMB))
    b.r_hp(hp('m1', 900, 'effect', 'i')); b.r_effect(eff('a1', act, 'm1', 100, 'i')); kit.advance(6)
    u = ups(b, MOB); return b, (u[0][1] if u else None), len(u)

b, t, n = land(9)
check('TMB: Fast Blade (14 frames) lands 0.47 s after its Effect, below the old 0.6 (%.3f s)' % t, n == 1 and near(t, 14 / 30) and t < 0.55)
check('TMB: the HIT log line keeps its format and prints the action delay', logs(b, 'HIT m1 amount 100 instance i effect sent; HP due +0.47 s'))
check('TMB: the table was loaded from data/original-client/action-hit-frames.json only now', ht.loads == [ht.HIT_FRAMES])
b, t, n = land(21); check('TMB: Rage of Halone (43 frames) lands at 1.43 s (%.3f)' % t, n == 1 and near(t, 43 / 30))
b, t, n = land(60001); check('TMB: an action without a row keeps OF_HIT_DELAY_S (%.3f)' % t, n == 1 and near(t, D))
b, t, n = land(158); check('TMB: a frame-0 row (Manafont 158) keeps OF_HIT_DELAY_S (%.3f)' % t, near(t, D))
b, t, n = land(7); check('TMB: action 7 (auto-attack, no row) keeps OF_HIT_DELAY_S (%.3f)' % t, near(t, D))
b, t, n = land(139); check('TMB: Holy (60 frames) lands at the 2.0 s cap value (%.3f)' % t, near(t, 2.0))
b, t, n = land(205); check('TMB: a 131-frame limit break is clamped to the 2.0 s cap (%.3f)' % t, near(t, 2.0))
b, t, n = land(21, OF_HIT_TMB='1', OF_HIT_TMB_CAP_S='1.0'); check('TMB: OF_HIT_TMB_CAP_S=1.0 applied (%.3f)' % t, near(t, 1.0))
b, t, n = land(9, OF_HIT_TMB='1', OF_HIT_TMB_MIN_S='0.5'); check('TMB: OF_HIT_TMB_MIN_S=0.5 applied (%.3f)' % t, near(t, 0.5))

b = fresh(**TMB)       # player as target: effect first, then hp; OF_HIT_RESULT unset
b.r_effect(eff('m1', 9, 'p1', 200, 'i3')); b.r_hp(hp('p1', 2800, 'effect', 'i3', mp=4800, hp_max=3000, mp_max=10000)); kit.advance(6)
u = ups(b, P)
check('TMB: MP still goes out at once with the shown HP', len(u) == 2 and u[0][1] == 0.0 and hp_of(u[0]) == 3000)
check('TMB: player-target order (effect, then hp) lands at the action delay without OF_HIT_RESULT (%.3f)' % u[1][1], near(u[1][1], 14 / 30) and hp_of(u[1]) == 2800 and not erbs(b))
b = fresh(**TMB)       # player as target, two enemies in one diff: the later landing
b.r_effect(eff('m1', 9, 'p1', 100, 'e1')); b.r_effect(eff('m2', 21, 'p1', 100, 'e2')); b.r_hp(hp('p1', 2800, 'effect', 'e2', hp_max=3000, mp=5000, mp_max=10000)); kit.advance(6)
check('TMB: player hit by two Effects in one diff: HP at the later landing (%.3f)' % ups(b, P)[-1][1], near(ups(b, P)[-1][1], 43 / 30))

b = fresh(**TMB)       # a second hit and a plain hp never overtake
b.r_hp(hp('m1', 900, 'effect', 'i7')); b.r_effect(eff('a1', 21, 'm1', 100, 'i7')); kit.advance(0.3)
b.r_hp(hp('m1', 800, 'effect', 'i8')); b.seq_by_instance['i8'] = 9; b.r_effect(eff('p1', 9, 'm1', 100, 'i8')); kit.advance(0.1)
b.r_hp(hp('m1', 810)); kit.advance(6)
u = ups(b, MOB)
check('TMB: a short hit queued behind a long one waits (FIFO kept): order 900, 800, 810 at %.2f s' % u[0][1],
      [hp_of(x) for x in u] == [900, 800, 810] and near(u[0][1], 43 / 30) and all(x[1] >= u[0][1] for x in u))
b = fresh(**TMB)
b.r_hp(hp('m1', 900, 'effect', 'i7')); b.r_effect(eff('a1', 9, 'm1', 100, 'i7')); kit.advance(0.1)
b.r_hp(hp('m1', 800, 'effect', 'i8')); b.r_effect(eff('a1', 21, 'm1', 100, 'i8')); kit.advance(6)
u = ups(b, MOB)
check('TMB: a short hit before a long one lands on its own time (%.2f, %.2f)' % (u[0][1], u[1][1]), near(u[0][1], 14 / 30) and near(u[1][1], 0.1 + 43 / 30))

for order, name in ((((141, 'p1', 'i9'), (9, 'a1', 'i10')), 'Fire then Fast Blade'), (((9, 'a1', 'i9'), (141, 'p1', 'i10')), 'Fast Blade then Fire')):
    b = fresh(**TMB)   # two Effects on one target in one diff: hp names only the last instance
    b.r_hp(hp('m1', 600, 'effect', 'i10')); b.seq_by_instance.update({'i9': 11, 'i10': 12})
    for act, src, inst in order:
        m = eff(src, act, 'm1', 100, inst)
        if src == 'a1': b.seq_by_instance.pop(inst, None)
        b.r_effect(m)
    kit.advance(6); u = ups(b, MOB)
    check('TMB: same diff, %s: one HP at the LATER landing 0.87 s, never before Fire\'s number (%.3f)' % (name, u[0][1]), len(u) == 1 and near(u[0][1], 26 / 30))

b = fresh(**TMB)       # text-only hit keeps the old delay
b.qslot = {'sent': True, 'instance': 'q9'}
b.r_hp(hp('m1', 600, 'effect', 'i6')); b.r_effect(eff('p1', 21, 'm1', 400, 'i6')); kit.advance(6)
u = ups(b, MOB)
check('TMB: a text-only hit (number shown at once by ActorControl 23) keeps OF_HIT_DELAY_S, not Rage of Halone\'s 1.43 s (%.3f)' % u[0][1],
      near(u[0][1], D) and logs(b, 'HP due +0.60 s') and not sends(b, 'Effect'))

b = fresh(**TMB)       # auto-attack retry pushes are a floor an ally's short hit cannot pull down
b.client_cast_end = kit.Clock.now + 5
b.r_hp(hp('m1', 900, 'effect', None)); b.r_effect(eff('p1', 7, 'm1', 100, None, auto=True)); kit.advance(0.25)
b.r_effect(eff('a1', 9, 'm1', 50, 'zz')); kit.advance(6)
u = ups(b, MOB)
check('TMB: an ally\'s 0.47 s hit does not pull the HP under a pending auto-attack retry (%.2f s, text at 1.5 s)' % u[0][1], len(u) == 1 and near(u[0][1], 1.5 + D, 0.03))

b = fresh(**TMB)       # falls
b.r_effect(eff('a1', 21, 'm1', 999, 'i4')); b.r_death({'id': 'm1', 'killer': 'a1'}); kit.advance(6)
ac = sends(b, 'ActorControl', MOB)
check('TMB: a lethal Rage of Halone: the fall waits for its 1.43 s landing (%.3f)' % ac[0][1], near(ac[0][1], 43 / 30) and ups(b, MOB)[0][1] >= 43 / 30 - 0.02)
b = fresh(**TMB)
b.r_effect(eff('a1', 9, 'm1', 999, 'i4')); b.r_death({'id': 'm1', 'killer': 'a1'}); kit.advance(6)
check('TMB: a lethal Fast Blade: the fall is at 0.47 s (%.3f)' % sends(b, 'ActorControl', MOB)[0][1], near(sends(b, 'ActorControl', MOB)[0][1], 14 / 30))
b = fresh(**TMB)
b.r_hp(hp('m1', 0, 'effect', 'i5')); b.r_effect(eff('a1', 21, 'm1', 999, 'i5')); b.r_death({'id': 'm1', 'killer': 'a1'}); kit.advance(6)
u = ups(b, MOB); ac = sends(b, 'ActorControl', MOB)
check('TMB: lethal hit with an hp message: HP 0 at the landing, death packets after it', u and ac and near(u[0][1], 43 / 30) and ac[0][1] >= u[0][1])
b = fresh(**TMB)       # two lethal-diff Effects: the fall waits for the later one
b.r_effect(eff('a1', 21, 'm1', 500, 'k1')); b.seq_by_instance['k2'] = 3; b.r_effect(eff('p1', 9, 'm1', 500, 'k2')); b.r_death({'id': 'm1', 'killer': 'p1'}); kit.advance(6)
check('TMB: two Effects in the lethal diff: the fall waits for the later landing (%.3f)' % sends(b, 'ActorControl', MOB)[0][1], near(sends(b, 'ActorControl', MOB)[0][1], 43 / 30))

b = fresh(**TMB)
b.r_hp(hp('m1', 700, 'effect', 'i14')); b.r_effect(eff('a1', 21, 'm1', 300, 'i14')); kit.advance(0.2)
had = 'm1' in b.ht; b.r_despawn({'id': 'm1'}); kit.advance(6)
check('TMB: despawn drops the held HP and the hit_timing state of that actor', had and 'm1' not in b.ht and not ups(b, MOB))
b = fresh(**TMB)
b.r_hp(hp('m1', 1000)); b.r_hp(hp('m1', 970, 'effect', 'x:dot:1')); b.r_effect(eff('p1', 144, 'm1', 30, 'x:dot:1')); kit.advance(6)
u = ups(b, MOB)
check('TMB: plain hp at once; a DoT tick hp keeps OF_HIT_DELAY_S (no Effect, no timeline)', len(u) == 2 and u[0][1] == 0.0 and near(u[1][1], D))

# ---------------------------------------------------------------- 4. OF_HIT_RESULT
R1 = {'OF_HIT_RESULT': '1'}
b = fresh(**R1)
b.r_hp(hp('m1', 950, 'effect', 'i2')); b.r_effect(eff('a1', 9, 'm1', 50, 'i2')); kit.advance(6)
e = [erb_fields(x) for x in erbs(b)]; u = ups(b, MOB)
check('RESULT: exactly one opcode-280 packet of 24 bytes for the one Effect with an amount', len(e) == 1 and e[0]['size'] == 24 and e[0]['op'] == 280)
check('RESULT: its source actor is the target, +4 is that Effect\'s global sequence, +0xc the HP of the UpdateHpMpTp that follows, count 1, index 0',
      e and e[0]['src'] == MOB and e[0]['seq'] == 101 and e[0]['hp'] == 950 == hp_of(u[0]) and e[0]['n'] == 1 and e[0]['idx'] == 0 and e[0]['actor'] == MOB)
check('RESULT: the exact bytes are <B3xIIIB7x (1, seq, actor, hp, 0)', erbs(b)[0][3] == struct.pack('<B3xIIIB7x', 1, 101, MOB, 950, 0).hex())
i_e = b.rec.index(erbs(b)[0]); i_u = b.rec.index(u[0])
check('RESULT: order is 280, then UpdateHpMpTp, both at the old 0.6 s (OF_HIT_TMB unset)', i_e < i_u and near(e[0]['t'], D) and near(u[0][1], D) and len(u) == 1)
check('RESULT: the Effect packet itself is unchanged', sends(b, 'Effect')[0][3] == gold.GOLDEN['ally-hit'][1][3])
check('RESULT: an ERB log line for the gate', logs(b, 'ERB m1 seq 101 hp 950 inst i2'))

b = fresh(**R1)        # player as target
b.r_effect(eff('m1', 0, 'p1', 200, 'i3')); b.r_hp(hp('p1', 2800, 'effect', 'i3', mp=4800, hp_max=3000, mp_max=10000)); kit.advance(6)
e = [erb_fields(x) for x in erbs(b)]; u = ups(b, P)
check('RESULT: enemy hit on the player: one 280 from the player with HP 2800 before the landing UpdateHpMpTp; the MP packet at t0 has none',
      len(e) == 1 and e[0]['src'] == P and e[0]['hp'] == 2800 and e[0]['seq'] == 101 and near(e[0]['t'], D) and len(u) == 2 and u[0][1] == 0.0
      and b.rec.index(erbs(b)[0]) < b.rec.index(u[1]))
b = fresh(**R1)        # heal on an ally
b.r_hp(hp('a1', 900, 'effect', 'i11', mp=5000, hp_max=900, mp_max=10000)); b.r_effect(eff('a1', 120, 'a1', 150, 'i11', heal=True)); kit.advance(6)
e = [erb_fields(x) for x in erbs(b)]
check('RESULT: a heal on an ally: one 280 from the ally, then its UpdateHpMpTp', len(e) == 1 and e[0]['src'] == ALLY and e[0]['hp'] == 900 and len(ups(b, ALLY)) == 1)

for name, setup in (('text-only hit', lambda b: (setattr(b, 'qslot', {'sent': True, 'instance': 'q9'}), b.r_hp(hp('m1', 600, 'effect', 'i6')), b.r_effect(eff('p1', 21, 'm1', 400, 'i6')))),
                    ('DoT tick', lambda b: (b.r_hp(hp('m1', 970, 'effect', 'x:dot:1')), b.r_effect(eff('p1', 144, 'm1', 30, 'x:dot:1')))),
                    ('plain regen hp', lambda b: b.r_hp(hp('m1', 1000))),
                    ('utility Effect without an amount', lambda b: (b.r_hp(hp('m1', 990)), b.r_effect(eff('a1', 7561, 'a1', 0, 'u1', utility=True)))),
                    ('busy auto-attack shown as text', lambda b: (setattr(b, 'client_cast_end', kit.Clock.now + 5), b.r_hp(hp('m1', 900, 'effect', None)), b.r_effect(eff('p1', 7, 'm1', 100, None, auto=True))))):
    b = fresh(**R1); setup(b); kit.advance(6)
    check('RESULT: no 280 for a %s; its HP still lands by UpdateHpMpTp' % name, not erbs(b) and (ups(b, MOB) or name.startswith('utility')))

b = fresh(**R1)        # lethal, no hp message
b.r_effect(eff('a1', 9, 'm1', 999, 'i4')); b.r_death({'id': 'm1', 'killer': 'a1'}); kit.advance(6)
e = [erb_fields(x) for x in erbs(b)]; u = ups(b, MOB)
check('RESULT: a lethal hit without an hp message: 280 with HP 0 before the death packets',
      len(e) == 1 and e[0]['hp'] == 0 and e[0]['seq'] == 101 and e[0]['src'] == MOB and b.rec.index(erbs(b)[0]) < b.rec.index(u[0]) < b.rec.index(sends(b, 'ActorControl', MOB)[0]))
b = fresh(**R1)        # lethal with hp 0 message
b.r_hp(hp('m1', 0, 'effect', 'i5')); b.r_effect(eff('a1', 9, 'm1', 999, 'i5')); b.r_death({'id': 'm1', 'killer': 'a1'}); kit.advance(6)
check('RESULT: a lethal hit with an hp 0 message: exactly one 280 (HP 0), not a second one at the death', len(erbs(b)) == 1 and erb_fields(erbs(b)[0])['hp'] == 0)

b = fresh(**R1)        # two diffs pending on one target: each confirmation carries its own hp
b.r_hp(hp('m1', 900, 'effect', 'i7')); b.r_effect(eff('a1', 21, 'm1', 100, 'i7')); kit.advance(0.3)
b.r_hp(hp('m1', 800, 'effect', 'i8')); b.r_effect(eff('a1', 9, 'm1', 100, 'i8')); kit.advance(6)
seqn = [(r[2], erb_fields(r)['seq'], erb_fields(r)['hp']) if r[2] == 'EffectResultBasic' else (r[2], hp_of(r)) for r in b.rec if r[2] in ('EffectResultBasic', 'UpdateHpMpTp')]
check('RESULT: two hits from two diffs pending on one monster: 280(seq 101, 900), HP 900, 280(seq 102, 800), HP 800 (%s)' % seqn,
      seqn == [('EffectResultBasic', 101, 900), ('UpdateHpMpTp', 900), ('EffectResultBasic', 102, 800), ('UpdateHpMpTp', 800)])
b = fresh(**R1)        # two Effects in one diff: both confirmed with the final hp, one UpdateHpMpTp
b.r_hp(hp('m1', 600, 'effect', 'i10')); b.seq_by_instance['i9'] = 11
b.r_effect(eff('p1', 141, 'm1', 300, 'i9')); b.r_effect(eff('a1', 9, 'm1', 100, 'i10')); kit.advance(6)
e = [erb_fields(x) for x in erbs(b)]
check('RESULT: two Effects of one diff: two 280 (seq 101, 102) with the final HP 600, then one UpdateHpMpTp',
      [(x['seq'], x['hp']) for x in e] == [(101, 600), (102, 600)] and len(ups(b, MOB)) == 1 and b.rec.index(erbs(b)[1]) < b.rec.index(ups(b, MOB)[0]))

for name, flags in (('pending raise', dict(player_native_dead=True, pending_raise={'hp': 1})), ('natively dead', dict(player_native_dead=True))):
    b = fresh(**R1)
    for k, v in flags.items(): setattr(b, k, v)
    b.r_effect(eff('m1', 0, 'p1', 100, 'i12')); b.r_hp(hp('p1', 0, 'effect', 'i12', mp=5000, hp_max=3000, mp_max=10000)); kit.advance(6)
    check('RESULT: player %s: no HP packet goes out, so no 280 either' % name, not erbs(b) and not ups(b, P))

b = fresh(**R1)        # an Effect that goes out after its HP was released is dropped, never attached to the next release
b.r_hp(hp('m1', 900, 'effect', 'late')); kit.advance(1.0)
b.r_effect(eff('a1', 9, 'm1', 100, 'late')); kit.advance(1.0)
n_late = len(erbs(b))
b.r_hp(hp('m1', 800, 'effect', 'next')); b.r_effect(eff('a1', 9, 'm1', 100, 'next')); kit.advance(6)
e = [erb_fields(x) for x in erbs(b)]
check('RESULT: an Effect sent after its HP was released gets no 280, and the next release confirms only its own Effect (%s)' % [(x['seq'], x['hp']) for x in e],
      n_late == 0 and [(x['seq'], x['hp']) for x in e] == [(102, 800)])

b = fresh(**R1)        # a refused packet never costs the HP update
def boom(*a, **k): raise AssertionError('refused')
b.c.ipc = boom
b.r_hp(hp('m1', 950, 'effect', 'i2')); b.r_effect(eff('a1', 9, 'm1', 50, 'i2')); kit.advance(6)
check('RESULT: if the 280 cannot be sent the UpdateHpMpTp still goes out (logged)', len(ups(b, MOB)) == 1 and logs(b, 'ERB m1 seq 101 not sent'))

R2 = {'OF_HIT_RESULT': '2'}
b = fresh(**R2)
b.r_hp(hp('m1', 950, 'effect', 'i2')); b.r_effect(eff('a1', 9, 'm1', 50, 'i2')); kit.advance(6)
check('RESULT=2: a monster hit lands by 280 only (no UpdateHpMpTp); the front\'s own HP record still follows', len(erbs(b)) == 1 and not ups(b, MOB) and b.actors['m1']['hp'] == 950)
b = fresh(**R2)
b.r_hp(hp('m1', 1000)); b.r_hp(hp('m1', 970, 'effect', 'x:dot:1')); b.r_effect(eff('p1', 144, 'm1', 30, 'x:dot:1')); kit.advance(6)
check('RESULT=2: plain and DoT monster HP (no 280 sent) keep their UpdateHpMpTp', not erbs(b) and len(ups(b, MOB)) == 2)
b = fresh(**R2)
b.r_hp(hp('a1', 800, 'effect', 'i3b', mp=5000, hp_max=900, mp_max=10000)); b.r_effect(eff('m1', 872, 'a1', 100, 'i3b'))
b.r_effect(eff('m1', 0, 'p1', 200, 'i3')); b.r_hp(hp('p1', 2800, 'effect', 'i3', mp=5000, hp_max=3000, mp_max=10000)); kit.advance(6)
check('RESULT=2: ally and player targets keep 280 + UpdateHpMpTp', len(erbs(b)) == 2 and len(ups(b, ALLY)) == 1 and len(ups(b, P)) == 1)
b = fresh(**R2)
b.r_effect(eff('a1', 9, 'm1', 999, 'i4')); b.r_death({'id': 'm1', 'killer': 'a1'}); kit.advance(6)
check('RESULT=2: the death still sends UpdateHpMpTp(0) and the death packets', len(erbs(b)) == 1 and len(ups(b, MOB)) == 1 and len(sends(b, 'ActorControl', MOB)) == 3)

b = fresh(OF_HIT_TMB='1', OF_HIT_RESULT='1')
b.r_hp(hp('m1', 950, 'effect', 'i2')); b.r_effect(eff('a1', 9, 'm1', 50, 'i2')); kit.advance(6)
e = [erb_fields(x) for x in erbs(b)]
check('TMB + RESULT: the 280 and the UpdateHpMpTp go out together at the action delay (%.3f)' % e[0]['t'], len(e) == 1 and near(e[0]['t'], 14 / 30) and near(ups(b, MOB)[0][1], 14 / 30))
b = fresh(OF_HIT_TMB='1', OF_HIT_RESULT='1')
b.r_effect(eff('m1', 9, 'p1', 200, 'i3')); b.r_hp(hp('p1', 2800, 'effect', 'i3', mp=5000, hp_max=3000, mp_max=10000)); kit.advance(6)
e = [erb_fields(x) for x in erbs(b)]
check('TMB + RESULT: player as target: 280 from the player at the action delay', len(e) == 1 and e[0]['src'] == P and near(e[0]['t'], 14 / 30))

before = ht.MONSTER_SKILLS in ht.loads      # nothing so far (TMB, RESULT) may have read monster-skills.json
# additive proof: the whole off script with only OF_HIT_RESULT=1 is the golden plus 280 packets and ERB log lines, nothing else moved
def strip(recs): return [r for r in json.loads(json.dumps(recs)) if not (r[0] == 'ipc' and r[2] == 'EffectResultBasic') and not (r[0] == 'log' and (r[2].startswith('ERB ') or r[2].startswith('MOBCASTBAR ')))]
ht.configure(R1); r1 = kit.off_script(bf); kit.install()
bad = [k for k in G if strip(r1[k]) != G[k]]
n280 = sum(1 for v in r1.values() for r in v if r[0] == 'ipc' and r[2] == 'EffectResultBasic')
check('RESULT=1 is additive: the 20-scenario off script minus its %d 280 packets and ERB lines equals the golden (%s)' % (n280, bad or 'all equal'), not bad and n280 >= 12)
ht.configure({'OF_MOB_CASTBAR': '1'}); r2 = kit.off_script(bf); kit.install()
bad = [k for k in G if k != 'casts' and json.loads(json.dumps(r2[k])) != G[k]]
cdiff = [i for i, (x, y) in enumerate(zip(strip(r2['casts']), G['casts'])) if x != y]
check('CASTBAR=1 touches nothing but enemy ActorCast: 19 scenarios equal the golden, in `casts` only the eligible enemy cast differs (%s, records %s)' % (bad or 'all equal', cdiff),
      not bad and len(strip(r2['casts'])) == len(G['casts']) and cdiff == [0])

# ---------------------------------------------------------------- 5. OF_MOB_CASTBAR
def cast_secs(r): return struct.unpack_from('<f', bytes.fromhex(r[3]), 8)[0]
C1 = {'OF_MOB_CASTBAR': '1'}
b = fresh(**C1)
sheet351 = ht.mob_casts().get(351)
check('CASTBAR: monster-skills.json gives action 351 a sheet cast of 3.0 s (loaded only now)', sheet351 == 3.0 and not before and ht.loads[-1] == ht.MONSTER_SKILLS)
b.r_cast({'source': 'm1', 'actionId': 351, 'castSeconds': 3.0, 'target': 'p1', 'instance': 'c1', 'castPos': [1.0, 0.0, 2.0], 'rot': 1.25, 'shape': 'cone'})
b.r_cast({'source': 'm2', 'actionId': 351, 'castSeconds': 3.0, 'target': 'p1', 'instance': 'c2'})
b.r_cast({'source': 'm1', 'actionId': 351, 'castSeconds': 2.0, 'target': 'p1', 'instance': 'c3', 'castPos': [1.0, 0.0, 2.0], 'rot': 1.25, 'shape': 'cone'})
b.r_cast({'source': 'm1', 'actionId': 60001, 'castSeconds': 2.5, 'target': 'p1', 'instance': 'c4'})
ht._mob_casts[60002] = 0.4
b.r_cast({'source': 'm1', 'actionId': 60002, 'castSeconds': 0.4, 'target': 'p1', 'instance': 'c5'})
b.r_cast({'source': 'a1', 'actionId': 351, 'castSeconds': 3.0, 'target': 'm1', 'instance': 'c6'})
b.player_cast = 'actorcast'
b.r_cast({'source': 'p1', 'actionId': 351, 'castSeconds': 3.0, 'target': 'm1', 'instance': 'c7'})
c = sends(b, 'ActorCast')
check('CASTBAR: enemy ActorCast f32 at +8 is the rules\' 3.0 s minus 0.3 on the footprint branch and on the plain branch (%.2f, %.2f)' % (cast_secs(c[0]), cast_secs(c[1])),
      near(cast_secs(c[0]), 2.7, 1e-4) and near(cast_secs(c[1]), 2.7, 1e-4) and c[0][4] == MOB and c[1][4] == MOB2)
check('CASTBAR: only the f32 differs from the unswitched packet', c[0][3][:16] + c[0][3][24:] == gold.GOLDEN['casts'][0][3][:16] + gold.GOLDEN['casts'][0][3][24:])
check('CASTBAR: a rules cast that is not the sheet cast (2.0 vs 3.0) is left alone', near(cast_secs(c[2]), 2.0, 1e-4))
check('CASTBAR: an action without a sheet row in monster-skills.json is left alone', near(cast_secs(c[3]), 2.5, 1e-4))
check('CASTBAR: a cast shorter than 0.5 s is left alone', near(cast_secs(c[4]), 0.4, 1e-4))
check('CASTBAR: ally cast and the player\'s own ActorCast unchanged', near(cast_secs(c[5]), 3.0, 1e-4) and near(cast_secs(c[6]), 3.0, 1e-4) and c[5][4] == ALLY and c[6][4] == P)
check('CASTBAR: the MOBCAST log still prints the rules\' seconds; a MOBCASTBAR line states the bar', logs(b, 'action 351 3.00s cone') and logs(b, 'MOBCASTBAR action 351 rules 3.00 s, bar 2.70 s'))
b = fresh(OF_MOB_CASTBAR='1', OF_MOB_CASTBAR_CUT_S='0.5')
b.r_cast({'source': 'm1', 'actionId': 351, 'castSeconds': 3.0, 'target': 'p1', 'instance': 'c1'})
check('CASTBAR: OF_MOB_CASTBAR_CUT_S=0.5 applied', near(cast_secs(sends(b, 'ActorCast')[0]), 2.5, 1e-4))
b = fresh(**C1)
b.r_hp(hp('m1', 950, 'effect', 'i2')); b.r_effect(eff('a1', 21, 'm1', 50, 'i2')); kit.advance(6)
check('CASTBAR alone changes no hit timing and sends no 280', near(ups(b, MOB)[0][1], D) and not erbs(b) and 'ht' not in b.__dict__)

# static: the 0.3 s rule is defined against the Action sheet cast; the rules cast of a monster kit row must be that value
ms = json.load(open(ht.MONSTER_SKILLS, encoding='utf-8'))
kit_rows = [(int(a['actionId']), float(a.get('castSeconds') or 0)) for m in ms['mobs'].values() for a in m.get('actions') or []]
join = os.path.join(ROOT, 'work', 'e24', 'mob-action-join.json')
if os.path.exists(join):
    j = json.load(open(join, encoding='utf-8'))
    sheet = {}
    for m in j['mobs'].values():
        for a in m.get('actions') or []:
            sheet.setdefault(int(a['action_id']), set()).add(float(a['sheet']['cast_sec'] or 0))
    diff = sorted({k for k, v in kit_rows if sheet.get(k) != {v}})
    elig = sorted({k for k, v in kit_rows if v >= 0.5})
    check('CASTBAR static: every monster-skills.json castSeconds equals the TC Action sheet cast recorded in work/e24/mob-action-join.json '
          '(%d rows, %d action ids, %d ids with a cast >= 0.5 s, differing %s)' % (len(kit_rows), len({k for k, _ in kit_rows}), len(elig), diff[:5]), not diff and len(elig) > 50)
else:
    print('SKIP hit castbar static: work/e24/mob-action-join.json is not on this machine (git-ignored); sheet equality not re-checked')
ht.configure({}); check('CASTBAR static: one cast value per action id across the monster kits (%d ids)' % len(ht.mob_casts()), len(ht.mob_casts()) == len({k for k, _ in kit_rows}))

# ---------------------------------------------------------------- gate tool over the front's own log lines
import tempfile
sys.path.insert(0, os.path.join(ROOT, 'work', 'e26', 'tools'))
import hit_timing_gate2 as gate2  # noqa: E402
b = fresh(OF_HIT_TMB='1', OF_HIT_RESULT='1', OF_MOB_CASTBAR='1')
b.r_hp(hp('m1', 900, 'effect', 'g1')); b.r_effect(eff('a1', 9, 'm1', 100, 'g1')); kit.advance(0.1)
b.r_hp(hp('m1', 800, 'effect', 'g2')); b.r_effect(eff('a1', 21, 'm1', 100, 'g2'))
b.r_effect(eff('m1', 9, 'p1', 200, 'g3')); b.r_hp(hp('p1', 2800, 'effect', 'g3', mp=5000, hp_max=3000, mp_max=10000)); kit.advance(3)
b.r_cast({'source': 'm2', 'actionId': 351, 'castSeconds': 3.0, 'target': 'p1', 'instance': 'c1'})
b.r_effect(eff('a1', 21, 'm1', 999, 'g4')); b.r_death({'id': 'm1', 'killer': 'a1'}); kit.advance(6)
lines = ['%.3f %s' % (1796000000 + r[1], r[2]) for r in b.rec if r[0] == 'log']
with tempfile.TemporaryDirectory() as td:
    good = os.path.join(td, 'good.log'); open(good, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    o = gate2.scan(good)
    check('gate2: a TMB + RESULT + CASTBAR run passes (released %d, deaths %d, ERB %d paired %d, cast bars %d, delays %s)' % (
        o['released'], o['deaths'], o['erb'], o['erb_ok'], o['castbar'], dict(o['delays'])),
        o['released'] == 3 == o['hp_ok'] and o['deaths'] == 1 == o['death_ok'] and o['erb'] == 4 == o['erb_ok'] and o['castbar'] == 1
        and not (o['hp_bad'] or o['death_bad'] or o['erb_bad']) and set(o['delays']) == {'0.47', '1.43'})
    early = [l.replace('HP due +1.43 s', 'HP due +2.50 s') for l in lines]
    badp = os.path.join(td, 'bad.log'); open(badp, 'w', encoding='utf-8').write('\n'.join(early) + '\n')
    o = gate2.scan(badp)
    check('gate2: an HP or a fall earlier than its own printed delay is a violation', o['hp_bad'] and o['death_bad'])
    lone = [l for l in lines if 'HPSEND' not in l or 'released' not in l]
    lonep = os.path.join(td, 'lone.log'); open(lonep, 'w', encoding='utf-8').write('\n'.join(lone) + '\n')
    check('gate2: a 280 line without its HP packet is a violation', gate2.scan(lonep)['erb_bad'])

# ---------------------------------------------------------------- 6. back to off: the golden still holds in this process
ht.configure({})
check('switches cleared again: off', not ht.ACTIVE and not ht.CASTBAR)
again = kit.off_script(bf)
check('off golden reproduced again after the on-state runs', all(json.loads(json.dumps(again[k])) == G[k] for k in G))
kit.uninstall()

failed = [n for n, ok in res if not ok]
print('E26 hit timing checks: %d/%d' % (len(res) - len(failed), len(res)))
sys.exit(1 if failed else 0)
