# Self-test for gauge_packets.py (engineering checks only: sizes, byte placement derived from the exe analysis, sheet
# constants). It does NOT prove the TC client displays the gauge.   python -B test_gauge_packets.py
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import gauge_packets as gp

N = [0, 0]


def check(name, cond, detail=''):
    N[1] += 1
    if cond:
        N[0] += 1
    else:
        print('FAIL', name, detail)


def raises(fn, *a, **k):
    try:
        fn(*a, **k)
    except ValueError:
        return True
    return False


# ---------------------------------------------------------------- opcode table
check('GAUGE_OPS ActorGauge = (987 = 0x3DB, 16)', gp.GAUGE_OPS['ActorGauge'][:2] == (0x3DB, 16))
try:
    import zone_c as zc
    check('987 not in zone_c SCRAMBLED set', 987 not in zc.SCRAMBLED)
    check('ActorGauge name not already taken in zone_c.OPS with another opcode',
          zc.OPS.get('ActorGauge', gp.GAUGE_OPS['ActorGauge'])[:2] == (987, 16))
except ImportError as e:
    check('zone_c importable', False, str(e))

# ---------------------------------------------------------------- layout
b = gp.actor_gauge_blm(7, 1)
check('THM AF1: 16 bytes', len(b) == 16)
check('THM AF1: byte0 = 7, byte4 = +1, rest 0', b == bytes([7, 0, 0, 0, 1]) + b'\0' * 11, b.hex())
b = gp.actor_gauge_blm(7, -1)
check('THM UI1: byte4 = 0xff (signed -1)', b[4] == 0xFF and struct.unpack_from('<b', b, 4)[0] == -1)
b = gp.actor_gauge_blm(25, -3, timer_ms=12345, hearts=3, polyglot=2, enochian=True, paradox=True, astral_soul=6)
check('BLM full: u16 timer @2 (-> gauge +8)', struct.unpack_from('<H', b, 2)[0] == 12345)
check('BLM full: stance @4, hearts @5, polyglot @6', (struct.unpack_from('<b', b, 4)[0], b[5], b[6]) == (-3, 3, 2))
check('BLM full: flags @7 = enochian|paradox|soul<<2', b[7] == (1 | 2 | (6 << 2)))
check('BLM full: bytes 1 and 8..15 zero (unread by 0x8adad0)', b[1] == 0 and b[8:] == b'\0' * 8)
check('the handler copies u32 @2 and u16 @6 -> gauge +8..+0xd: payload[2:8] is the whole BLM state',
      gp.OFF_TIMER == 2 and gp.OFF_FLAGS == 7 and gp.OFF_STANCE == 4)
d = gp.decode_actor_gauge_blm(b)
check('decode round trip', (d['class_job'], d['timer_ms'], d['fire_ice_stacks'], d['hearts'], d['polyglot'], d['enochian'],
                            d['paradox'], d['astral_soul']) == (25, 12345, -3, 3, 2, True, True, 6), str(d))
check('decode derived flags (0x8adce0 / 0xe7f170): ice, element active', d['umbral_ice'] and not d['astral_fire'] and d['element_active'])
d0 = gp.decode_actor_gauge_blm(gp.actor_gauge_blm(7, 0, hearts=1))
check('element_active also true with hearts only (0x8ad880)', d0['element_active'] and not d0['astral_fire'])
check('generic actor_gauge pads to 16', gp.actor_gauge(7) == bytes([7]) + b'\0' * 15 and len(gp.actor_gauge(30, b'\1\2')) == 16)

# ---------------------------------------------------------------- validation
check('rejects non THM/BLM classjob', raises(gp.actor_gauge_blm, 6, 1))
check('rejects |stacks| > 3', raises(gp.actor_gauge_blm, 7, 4) and raises(gp.actor_gauge_blm, 7, -4))
check('rejects timer > 65535 ms', raises(gp.actor_gauge_blm, 25, 0, timer_ms=70000))
check('rejects 16+ byte generic data', raises(gp.actor_gauge, 7, b'\0' * 16))

# ---------------------------------------------------------------- level caps and timer (sheet constants)
check('stack cap: Lv1..19 = 1, Lv20..34 = 2, Lv35+ = 3 (Trait 458/459)',
      [gp.max_element_stacks(l) for l in (1, 10, 19, 20, 34, 35, 90)] == [1, 1, 1, 2, 2, 3, 3])
check('thm_gauge_for_level clamps AF3 at Lv5 to AF1, UI3 at Lv25 to UI2',
      gp.thm_gauge_for_level(5, 3)[4] == 1 and struct.unpack_from('<b', gp.thm_gauge_for_level(25, -3), 4)[0] == -2)
check('Enochian/Polyglot timer max 30000 ms (ActionParam 27 = 300 x 100)', gp.ENOCHIAN_TIMER_MAX_MS == 30000)
check('client countdown: 30000 - 1500 ms = 28500; clamps at 0; game speed 0.5 halves the step',
      gp.client_timer_after(30000, 1500) == 28500 and gp.client_timer_after(1000, 5000) == 0
      and gp.client_timer_after(30000, 1000, 0.5) == 29500)

# ---------------------------------------------------------------- init sequence
seq = gp.gauge_init_packets(7, 3)
check('init after spawn: one ActorGauge, ClassJob 7, empty gauge', seq == [('ActorGauge', bytes([7]) + b'\0' * 15)], str(seq))
check('init payload size matches GAUGE_OPS', all(len(p) == gp.GAUGE_OPS[n][1] for n, p in seq))

# ================================================================ table-driven encoder (gauge_wire.py) for every gauge class
import itertools, json
import gauge_wire as gw

W = gw.load()
WCLS = {tuple(c['classjobs']): c for c in W['classes']}
check('data file: provenance source + sha256 of the lane file', W['provenance']['source'] == 'work/lane-gauges/gauge_wire.json'
      and len(W['provenance']['source_sha256']) == 64)
if os.path.exists(gw.LANE_SRC):
    import hashlib
    check('data file sha256 matches the current lane file (rebuild with gauge_wire.py --build if not)',
          hashlib.sha256(open(gw.LANE_SRC, 'rb').read()).hexdigest().upper() == W['provenance']['source_sha256'])
check('data file: 21 gauge classes = gauge_wire.GAUGE_CLASSES', set(WCLS) == set(gw.GAUGE_CLASSES), str(sorted(WCLS)))
check('data file: payload size 16 = GAUGE_OPS', W['payload_size'] == gp.PAYLOAD_SIZE == gw.PAYLOAD_SIZE)
check('no gauge class for BLU 36 / DoH / DoL', not any(gw.has_gauge(c) for c in [36] + list(range(8, 19))))
check('MRD/WAR copy override = payload 2 (gauge-wire.md sec. 6)', WCLS[(3, 21)]['payload_bytes_copied'] == [2]
      and WCLS[(3, 21)]['copy_override'])

lane = json.load(open(gw.LANE_SRC, encoding='utf-8')) if os.path.exists(gw.LANE_SRC) else []
for e in lane:
    cov = {o for f in WCLS[tuple(e['classjobs'])]['fields'] for o in range(f['payload_off'], f['payload_off'] + f['size'])}
    starts = {f['payload_off'] for f in WCLS[tuple(e['classjobs'])]['fields']}
    lost = [f['payload_off'] for f in e['fields'] if f['tag'] != 'UNKNOWN' and f['payload_off'] not in starts]
    check(f'{e["abbr"]}: every non-UNKNOWN lane byte starts its own field in the data file (no over-merge)', not lost, str(lost))
    check(f'{e["abbr"]}: every lane byte covered', {f['payload_off'] for f in e['fields']} <= cov)
for grp in gw.GAUGE_CLASSES:
    check(f'{grp}: data file encoding == ENCODINGS (rebuild with --build after editing the table)',
          WCLS[grp]['encoding'] == json.loads(json.dumps(gw._enc_json(grp))))
check('RPR dword cost offsets past the payload flagged in_payload=False',
      all(not f['in_payload'] for f in WCLS[(39,)]['fields'] if f['payload_off'] >= 16))
check('field names from REF (BLM @7 EnochianFlags, PLD @2 OathGauge)',
      {f['payload_off']: f['name'] for f in WCLS[(7, 25)]['fields']}[7] == 'EnochianFlags'
      and {f['payload_off']: f['name'] for f in WCLS[(1, 19)]['fields']}[2] == 'OathGauge')

# every encoded field: inside the class copy range, and the wire field at that offset is MEASURED-STATIC (or REF) with the same
# size; never an UNKNOWN or uncopied byte
for grp, enc in gw.ENCODINGS.items():
    wf = {f['payload_off']: f for f in WCLS[grp]['fields']}
    copied = set(WCLS[grp]['payload_bytes_copied'])
    for f in enc['fields']:
        size = struct.calcsize(f['fmt'])
        w = wf.get(f['payload'])
        check(f'{grp} {f["name"]} @{f["payload"]} inside copy range', set(range(f['payload'], f['payload'] + size)) <= copied)
        check(f'{grp} {f["name"]} @{f["payload"]} wire tag {f["tag"]}, size {size}',
              w is not None and w['tag'] == f['tag'] and w['size'] == size and w['copied'], str(w and (w['tag'], w['size'])))
        if f['kind'] == 'timer':
            check(f'{grp} {f["name"]} is a client-ticked byte (tick_payload_bytes)', f['payload'] in WCLS[grp]['tick_payload_bytes'])

# every gauge ClassJob: 16 bytes, byte0 = ClassJob, byte1 = 0; empty message -> zeroed; zeroed_init
for cj in gw.CLASS_OF:
    p = gw.encode(cj, {})
    check(f'cj {cj}: encode({{}}) = zeroed_init', p == gw.zeroed_init(cj) == bytes([cj]) + b'\0' * 15)
check('zeroed_init(7) == gauge_init_packets(7, 3) payload (byte-identical init)', gp.gauge_init_packets(7, 3)[0][1] == gw.zeroed_init(7))
check('gauge_init_packets: PLD 19 zeroed, BLU 36 none', gp.gauge_init_packets(19) == [('ActorGauge', gw.zeroed_init(19))]
      and gp.gauge_init_packets(36) == [])
check('zeroed_init rejects BLU 36', raises(gw.zeroed_init, 36))
check('encode rejects ClassJob 10 (DoH)', raises(gw.encode, 10, {}))


def msg(job, **kw):
    r = kw.pop('resources', {})
    return dict(type='gauge', jobId=job, resources={k: [v, 100] for k, v in r.items()}, **kw)


# ---------------------------------------------------------------- THM/BLM equivalence with actor_gauge_blm
bad = []
for cj, st, timer, hearts, poly, en, par, soul in itertools.product((7, 25), range(-3, 4), (0, 1, 12345, 30000), range(4), range(4),
                                                                    (False, True), (False, True), range(7)):
    m = dict(jobId='BLM', astralFire=max(st, 0), umbralIce=max(-st, 0), umbralHearts=hearts, polyglot=poly, enochian=en, paradox=par,
             astralSoul=soul, polyglotTimerMs=timer, elementalMaximum=3, tankStance=False, resources={})
    if gw.encode(cj, m) != gp.actor_gauge_blm(cj, st, timer, hearts, poly, en, par, soul):
        bad.append((cj, st, timer, hearts, poly, en, par, soul))
check('THM/BLM: encode == actor_gauge_blm over the full grid (7 and 25)', not bad, str(bad[:3]))
m_old = dict(jobId='THM', astralFire=2, umbralIce=0, umbralHearts=0, polyglot=0, paradox=False, enochian=False)
check('THM/BLM: message without polyglotTimerMs/astralSoul == what the current r_gauge sends',
      gw.encode(7, m_old) == gp.actor_gauge_blm(7, 2, 0, hearts=0, polyglot=0, enochian=False, paradox=False))
check('THM/BLM: legacy ids read from resources when top-level absent',
      gw.encode(25, dict(jobId='BLM', resources={'umbralIce': [3, 3], 'umbralHearts': [2, 3]})) == gp.actor_gauge_blm(25, -3, hearts=2))
check('THM/BLM: out-of-range rules values clamped, no raise',
      gw.encode(25, dict(jobId='BLM', astralFire=5, polyglot=9, astralSoul=12, polyglotTimerMs=99999)) ==
      gp.actor_gauge_blm(25, 3, 0xFFFF, polyglot=3, astral_soul=6))
check('THM byte0 stays 7 for a BLM-named message (same gauge class; HUD compares the character class)',
      gw.encode(7, dict(jobId='BLM', astralFire=1))[0] == 7)

# ---------------------------------------------------------------- other implemented jobs
p = gw.encode(19, msg('PLD', resources={'oath': 50}))
check('PLD: oath u8 @2', p == bytes([19, 0, 50]) + b'\0' * 13, p.hex())
check('GLA: oath clamped to 100', gw.encode(1, msg('GLA', resources={'oath': 130}))[2] == 100)
p = gw.encode(21, msg('WAR', resources={'beastGauge': 70}, tankStance=True))
check('WAR: beast u8 @2, tankStance not on the wire', p == bytes([21, 0, 70]) + b'\0' * 13, p.hex())
p = gw.encode(24, msg('WHM', resources={'lily': 2, 'bloodLily': 3}))
check('WHM: lily @6, blood lily @7, lily timer u16 @4 = 0 (no rules source)', p == bytes([24, 0, 0, 0, 0, 0, 2, 3]) + b'\0' * 8, p.hex())
p = gw.encode(24, msg('WHM', resources={'lily': 1}, lilyTimerMs=15000))
check('WHM: optional lilyTimerMs u16 @4 (implementation_choice)', struct.unpack_from('<H', p, 4)[0] == 15000 and p[6] == 1)
p = gw.encode(28, msg('SCH', resources={'aetherflow': 3}))
check('SCH: aetherflow @2, fairy @3 = 0 (no rules source)', p == bytes([28, 0, 3, 0]) + b'\0' * 12, p.hex())
check('SCH: optional fairyGauge @3', gw.encode(28, msg('SCH', resources={'aetherflow': 1, 'fairyGauge': 40}))[2:4] == bytes([1, 40]))
p = gw.encode(27, msg('SMN', resources={'aetherflow': 2}))
check('SMN: aetherflow -> payload 9 bits0..1, payload 2 (summon timer) untouched', p == bytes([27]) + b'\0' * 8 + bytes([2]) + b'\0' * 6, p.hex())
check('ACN: aetherflow 3 -> payload 9 = 3 (mask u8&3)', gw.encode(26, msg('ACN', resources={'aetherflow': 3}))[9] == 3)
check('SMN: aetherflow 7 clamped to 3', gw.encode(27, msg('SMN', resources={'aetherflow': 7}))[9] == 3)
p = gw.encode(23, msg('BRD', resources={'repertoire': 3}))
check('BRD: repertoire @6, soul voice @7 = 0 (no rules source)', p == bytes([23, 0, 0, 0, 0, 0, 3, 0]) + b'\0' * 8, p.hex())
check('BRD: optional soulVoice @7', gw.encode(23, msg('BRD', resources={'repertoire': 1, 'soulVoice': 80}))[6:8] == bytes([1, 80]))
for cj, job in ((22, 'DRG'), (20, 'MNK'), (30, 'NIN'), (32, 'DRK'), (37, 'GNB'), (33, 'AST'), (40, 'SGE'), (42, 'PCT')):
    check(f'{job}: no mapping -> zeroed payload', gw.encode(cj, msg(job, resources={'oath': 50, 'aetherflow': 2})) == gw.zeroed_init(cj))

# ---------------------------------------------------------------- foreign layout guard
check('jobId of another gauge class -> zeroed (no WHM resources in a BLM layout)',
      gw.encode(25, msg('WHM', resources={'lily': 3}, astralFire=3)) == gw.zeroed_init(25))
check('jobId unknown -> zeroed', gw.encode(19, msg('XYZ', resources={'oath': 50})) == gw.zeroed_init(19))
check('jobId lower-case accepted', gw.encode(19, msg('pld', resources={'oath': 50}))[2] == 50)
check('jobId missing -> encoded by class_job', gw.encode(19, dict(resources={'oath': [20, 100]}))[2] == 20)
check('gauge_from_rules: BLU 36 -> None, PLD -> encode', gp.gauge_from_rules(36, {}) is None
      and gp.gauge_from_rules(19, msg('PLD', resources={'oath': 5}))[2] == 5)

# ---------------------------------------------------------------- dedupe key
a = gw.encode(25, dict(jobId='BLM', astralFire=3, polyglotTimerMs=30000))
b = gw.encode(25, dict(jobId='BLM', astralFire=3, polyglotTimerMs=12000))
c = gw.encode(25, dict(jobId='BLM', astralFire=2, polyglotTimerMs=30000))
check('dedupe: BLM timer-only change -> same key', gw.dedupe_key(25, a) == gw.dedupe_key(25, b))
check('dedupe: BLM stance change -> new key', gw.dedupe_key(25, a) != gw.dedupe_key(25, c))
check('dedupe: ClassJob in the key', gw.dedupe_key(7, gw.zeroed_init(7)) != gw.dedupe_key(25, gw.zeroed_init(25)))
check('dedupe: WHM lily timer masked, lily count not', gw.timer_bytes(24) == (4, 5)
      and gw.dedupe_key(24, gw.encode(24, msg('WHM', resources={'lily': 1}))) != gw.dedupe_key(24, gw.encode(24, msg('WHM', resources={'lily': 2}))))
check('dedupe: SMN aetherflow byte (client-ticked 0xf) NOT masked', gw.timer_bytes(27) == ()
      and gw.dedupe_key(27, gw.encode(27, msg('SMN', resources={'aetherflow': 1}))) != gw.dedupe_key(27, gw.zeroed_init(27)))
check('dedupe: key is hashable and stable', hash(gw.dedupe_key(19, gw.zeroed_init(19))) == hash(gw.dedupe_key(19, gw.zeroed_init(19))))

print(f'{N[0]}/{N[1]}')
sys.exit(0 if N[0] == N[1] else 1)
