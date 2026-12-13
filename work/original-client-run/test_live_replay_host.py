"""E27 live replay against the REAL rules host (Reimagined.OriginalFront.Bridge), plan work/e26/plan/replay-real-host.md (scenarios R0-R12).
The owner's 2026-12-12 client packets (live_replay_data.py, each with its log line) go through this tree's event_flow; every rules message is
answered by the real .NET host, not by test_live_replay.py's Python model. Engineering check only: front + host agree with the logged bytes;
nothing here is client behaviour.

Inert by default: SKIP (exit 0) unless FFXIV_REPLAYHOST_DLL names a build of tests/Reimagined.ReplayHost (stdio, no socket), or
REPLAY_TRANSPORT=socket, REPLAY_SOCKET_UNTESTED=1 and FFXIV_ORIGINALFRONT_DLL name the host process (plan option A, ephemeral loopback port). The test never builds.
Save state: a fresh temp dir (prefix of-replay-), removed afterwards (REPLAY_KEEP=1 keeps it with host.out and transcript.jsonl).
Labels: MEASURED-log (front log3 / rules.log line), INFERRED (synthetic input or derived expectation), INFO (characterization, not counted),
PENDING (payloads or a message shape not hard-coded yet; not counted). A 'harness:' FAIL is a harness break, not a rules finding.
Not covered: BridgeConn glue (zone_change PrepareZoning/InitZone, Conditions 792, _events_spawn, scene hold, 503 patch, class info refresh),
SCENE_RETURN_WAIT timers, real-time ticking (stdio ticks are driven here), and whether the client accepts any byte."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.environ.get('REPLAY_FRONT_DIR') or HERE)
sys.path.insert(0, HERE)
for _k in [k for k in os.environ if k.startswith('OF_')]:
    os.environ.pop(_k)
# the front switches of the live session (log3:10, log3:261), exactly as test_live_replay.py:32; set BEFORE event_flow is imported
os.environ.update(OF_QUEST_INTRO='1', OF_OPENING='1', OF_SCENES_NEW='1', OF_QUEST_CUTSCENE_FLAGS='0', OF_QUEST_SCENE_FLAGS='1', OF_OPENING_ENTER='arg')

import real_host_kit as K          # noqa: E402
import live_replay_data as P       # noqa: E402

TRANSPORT, DLL, WHY = K.find_host()
if TRANSPORT is None:
    print('SKIP real-host replay: %s' % WHY)
    sys.exit(0)

import event_flow as F             # noqa: E402
import event_packets as ep         # noqa: E402

# host switches = the live rules.log:1 set and nothing else. NOT OF_FIELD_NONCE (plan s3 proposed 'replay1'): one fixed nonce makes the field-run
# operation id "field-<territory>-<nonce>" (src/Reimagined.Server/FieldWorld.cs:680) identical for every career of this one host, and the second
# career entering 140 was refused "An operation ID was reused with another payload" (first lane run, STATUS.md). Live used the random nonce.
HOST_ENV = dict(P.LIVE_SWITCHES)
DATA = os.path.join(K.project_root(), 'data', 'original-client')
R, PENDING = [], []


def check(name, ok, info=''):
    R.append(bool(ok))
    print(('PASS ' if ok else 'FAIL ') + name + ((' :: ' + str(info)[:600]) if info and not ok else ''))


def pending(name, why):
    PENDING.append(name.split(' ')[0])
    print('PENDING %s :: %s' % (name, why))


def info(name, text):
    print('INFO %s: %s' % (name, text))


def scenario(label, fn):
    try:
        fn()
    except K.HarnessError as e:
        check('harness: %s %s' % (label, e), False)
    except Exception as e:  # a front-side exception (event_flow drift) is a failure of this scenario, the others still run
        import traceback
        check('harness: %s raised %r' % (label, e), False, traceback.format_exc().replace('\n', ' | ')[-500:])


def ops(o):
    return [(m.get('op'), m.get('questId')) for m in o['rules']]


def kinds(o):
    return [(m.get('op'), m.get('kind'), m.get('npc') or m.get('aetheryte')) for m in o['rules']]


def ans(o, typ='quest-result'):
    return [m for m in o['answers'] if m.get('type') == typ]


def model_text():
    """test_live_replay.py as text (it runs and exits at import); '' when absent"""
    for d in (HERE, os.environ.get('REPLAY_FRONT_DIR') or HERE):
        try:
            with open(os.path.join(d, 'test_live_replay.py'), encoding='utf-8') as f:
                return f.read()
        except OSError:
            pass
    return ''


def active(w, qid):
    return next((e for e in w.last_state.get('active', []) if int(e.get('quest', -1)) == qid), None)


print('== real-host replay over %s (%s); host project root %s; front modules from %s' % (TRANSPORT, DLL, K.project_root(), sys.path[1]))
print('   engineering only: this tree\'s front + this tree\'s rules host vs the bytes logged live; never client behaviour')


def started_host():
    """yields the started host once (stopped afterwards); a failed start is a 'harness:' FAIL and the summary line still prints"""
    try:
        h = K.open_host(TRANSPORT, DLL, HOST_ENV, territory=130, extra=['--no-auto-engage']).__enter__()
    except K.HarnessError as e:
        check('harness: host start %s' % e, False)
        return
    try:
        yield h
    finally:
        h.stop()


for host in started_host():
    w = K.RealWorld(host, F, ep, DATA, P.LIVE_PLAYER)

    def r0():
        lines = host.ascii_lines
        ok, why = K.switch_tokens_ok(lines, P.LIVE_SWITCHES)
        check('R0.1 [MEASURED-log rules.log:1] host QUEST switches: the four live values set, every other token "-"', ok, why)
        check('R0.2 [MEASURED-log rules.log:2-4] OPENING lines serve 182, 183 and 181 as their own maps',
              all(any(x.startswith('OPENING territory %d ' % t) and 'served as its own map' in x for x in lines) for t in (182, 183, 181)), lines[:8])
        check('R0.3 [MEASURED-log rules.log:8] INTRO line lists %s' % P.LIVE_INTRO_QUESTS,
              any(x.startswith('INTRO switch on') and P.LIVE_INTRO_QUESTS in x for x in lines), [x for x in lines if 'INTRO' in x])
        e = w.hello()
        info('R0.4 hello in an EMPTY state dir (plan s3 OPEN)', 'entered %s' % ({k: e.get(k) for k in ('territory', 'characterId', 'jobId', 'level')} if e else None))
    scenario('R0', r0)

    def r1():
        e = w.select('rp-open')
        t, x, y, z, rot = P.LIVE_OPENING_START
        check('R1.1 [MEASURED-log rules.log:22-23] a new PGL career with openingTerritory 182 enters 182 at (40.21,4.00,-151.39) facing -1.659',
              K.near(e, t, x, y, z, rot, tol=0.01), e)
        check('R1.2 [INFERRED, plan s8 OPEN] the quest-state of the brand-new career: nothing active, nothing completed, nothing attuned',
              not w.last_state.get('active') and not w.last_state.get('completed') and not w.last_state.get('attuned'), w.last_state)
        o = w.send(182, 506, P.P506)
        check('R1.3 [MEASURED-log log3:1890-1891] 506: no rules message; EventStart 0300001000000000030013000f000000 + EventFinish arg 182',
              not o['rules'] and K.names(o) == ['EventStart', 'EventFinish'] and K.pre(o, 'EventStart') == '0300001000000000030013000f000000'
              and K.pre(o, 'EventFinish') == '030013000f010000b600000000000000', (K.names(o), o['rules']))
    scenario('R1', r1)

    def r2():
        w.select('rp-decl')
        w.send(182, 766, P.TALK_66130_ISSUER)
        od = w.send(182, 486, P.RET_66130_S0_DECLINE)
        sent = list(ops(od)); guard = 0
        while od['plays'] and guard < 5:       # old front behaviour: scenes 1 and 2 are still played (log3:2161, 2173)
            od = w.send(182, 486, P.RET_66130_S1 if od['plays'][-1]['scene'] == 1 else P.RET_66130_S2); guard += 1; sent += ops(od)
        w.sync()
        check('R2.1 [MEASURED-log log3:2104-2175; real host] decline: no accept op is sent and after quest-sync 66130 is neither active nor completed',
              ('accept', 66130) not in sent and active(w, 66130) is None and 66130 not in w.last_state.get('completed', []), (sent, w.last_state))
    scenario('R2', r2)

    def r3_r7():
        w.select('rp-main')
        w.send(182, 766, P.TALK_66130_ISSUER)
        o0 = w.send(182, 486, P.RET_66130_S0_ACCEPT)
        a0 = ans(o0)
        check('R3.1 [MEASURED-log log3:2535; FIRST check where the bytes come from Runs] real accept(66130) -> UpdateQuest 000000005202ff0002..., QuestTracker, EventPlay scene 1',
              ops(o0) == [('accept', 66130)] and a0 and a0[0].get('accepted') is True and K.pre(o0, 'UpdateQuest') == '000000005202ff000200000000000000'
              and K.names(o0)[:3] == ['UpdateQuest', 'QuestTracker', 'EventPlay'], (K.names(o0), a0, K.pre(o0, 'UpdateQuest')))
        o1 = w.send(182, 486, P.RET_66130_S1)
        o2 = w.send(182, 486, P.RET_66130_S2)
        check('R3.2 [MEASURED-log log3:2559, 2571] scene 1 -> EventPlay scene 2; scene 2 -> EventFinish 52020100010100..., no further rules op',
              K.names(o1) == ['EventPlay'] and K.names(o2) == ['EventFinish'] and K.pre(o2, 'EventFinish') == '52020100010100000000000000000000'
              and not o1['rules'] and not o2['rules'], (K.names(o1), K.names(o2)))
        o = w.send(182, 766, P.TALK_66130_REPORT)
        check('R3.3 [MEASURED-log log3:3047-3051] report Talk on 1003988: EventPlay scene 4 with flags 0xC02 (front table, OF_QUEST_SCENE_FLAGS=1)',
              K.names(o) == ['EventStart', 'EventPlay'] and o['plays'] and o['plays'][0]['scene'] == 4 and o['plays'][0]['flags'] == 0xC02, (K.names(o), o['plays']))
        w.send(182, 710, P.RET_66130_S4)
        o5 = w.send(182, 486, P.RET_66130_S5)
        a5 = ans(o5)
        # log3:3238-3242 (read by this lane): SEND UpdateQuest, QuestCompleteFlag, UpdateInventorySlot (the gil reward), QuestTracker, EventFinish
        live5 = ['UpdateQuest', 'QuestCompleteFlag', 'UpdateInventorySlot', 'QuestTracker', 'EventFinish']
        check('R3.4 [MEASURED-log log3:3238-3242; real host] complete(66130): UpdateQuest zero, QuestCompleteFlag 5202010100000000, UpdateInventorySlot, QuestTracker, EventFinish',
              ops(o5) == [('complete', 66130)] and a5 and a5[0].get('completeFlag') is True and K.names(o5) == live5
              and K.pre(o5, 'UpdateQuest') == '00000000000000000000000000000000' and K.pre(o5, 'QuestCompleteFlag', n=8) == '5202010100000000', (K.names(o5), a5))
        model_line = next((x for x in model_text().splitlines() if 'names(o5) ==' in x), '')
        if model_line and 'UpdateInventorySlot' not in model_line:
            info('R12 DRIFT 3.4', 'test_live_replay.py 3.4 (Python model, no quest reward) still expects %s; the live log and the real host send %s'
                 % (model_line.strip(), K.names(o5)))
        info('R3.4 reward of the real complete answer', (a5[0].get('reward') or {}).get('exp') if a5 else None)
        lv = [m for m in o5['host'] if m.get('type') == 'level']
        old, new, e0, e1 = P.LIVE_LEVEL_AFTER_66130
        check('R3.5 [MEASURED-log rules.log:30 "Lv1->2 exp 0->33"] the host sends level: oldLevel 1, level 2, exp 33 and the quest-state says level 2, 66130 completed',
              any(m.get('oldLevel') == old and m.get('level') == new and m.get('exp') == e1 for m in lv) and w.mirror.level == new
              and 66130 in w.mirror.completed, (lv, w.mirror.level, sorted(w.mirror.completed)))
        info('R3.6 level message shape (plan s8 OPEN)', lv[:1])

        # ---- R4: 66105 accept in 182 -> opening exit to 130 at the reported point
        w.pos(21.54, 7.00, -80.79, -0.228)
        w.send(182, 766, P.TALK_66105_ISSUER)
        w.send(182, 486, P.RET_66105_S0)
        o = w.send(182, 710, P.RET_66105_S50)
        a = ans(o)
        t, x, y, z = P.LIVE_OPENING_EXIT
        check('R4.1 [MEASURED-log log3:3743-3745] real accept(66105): seq 1, acceptJob 2 -> UpdateQuest 00000000390201000200..., QuestTracker, EventFinish',
              ops(o) == [('accept', 66105)] and a and a[0].get('accepted') is True and K.names(o) == ['UpdateQuest', 'QuestTracker', 'EventFinish']
              and K.pre(o, 'UpdateQuest') == '00000000390201000200000000000000' and (a[0].get('entry') or {}).get('acceptJob') == 2, (K.names(o), a))
        check('R4.2 [MEASURED-log rules.log:32-33] the accept batch carries exactly one zone, to 130 at (21.54,7.00,-80.79), after the quest-result',
              [m['territory'] for m in o['zones']] == [130] and K.near(o['zones'][0], t, x, y, z, tol=0.01)
              and o['host'].index(o['zones'][0]) > o['host'].index(a[0]), o['zones'])

        # ---- R5: aetheryte + guild in 130 (real-host counters)
        o = w.send(130, 766, P.TALK_66105_AETH)
        ar = ans(o, 'aetheryte-result')
        check('R5.1 [MEASURED-log log3:5572-5579; real host] the aetheryte attunes first: aetheryte-result accepted, newlyAttuned, id 9; then scene 1',
              [m.get('op') for m in o['rules']] == ['attune'] and ar and ar[0].get('accepted') is True and ar[0].get('newlyAttuned') is True
              and ar[0].get('id') == 9 and [p['scene'] for p in o['plays']] == [1], (o['rules'], ar, K.names(o)))
        w.send(130, 710, P.RET_66105_S1)
        o = w.send(130, 710, P.RET_66105_S2)
        check('R5.2 [MEASURED-log log3:5683-5688; real host] intro-todo aetheryte 9 -> UpdateQuest ...0001, vars [0,1,16]',
              kinds(o) == [('intro-todo', 'aetheryte', 9)] and K.pre(o, 'UpdateQuest') == '00000000390201000200000000000001'
              and w.mirror.active.get(66105, {}).get('vars', [])[:3] == [0, 1, 16], (K.names(o), ans(o), w.mirror.active.get(66105)))
        w.send(130, 766, P.TALK_66105_GUILD)
        o = w.send(130, 710, P.RET_66105_S3)
        check('R5.3 [MEASURED-log log3:6482-6487; real host] intro-todo guild 1001286 -> UpdateQuest ...0101, vars [1,1,16]',
              kinds(o) == [('intro-todo', 'guild', 1001286)] and K.pre(o, 'UpdateQuest') == '00000000390201000200000000000101'
              and w.mirror.active.get(66105, {}).get('vars', [])[:3] == [1, 1, 16], (K.names(o), ans(o), w.mirror.active.get(66105)))

        # ---- R6 (a): the asserted 2377064 leg 130 -> 131
        z = w.zonejump(2377064)
        t, x, y, zz, rot = P.LIVE_ZONEJUMP_2377064
        check('R6.1 [MEASURED-log rules.log:46-47] zonejump 2377064 in 130: travel-result accepted, zone 131 at (100.439,4,-103.41) rot 0.7527',
              any(m.get('accepted') is True for m in z['travel']) and len(z['zones']) == 1 and K.near(z['zones'][0], t, x, y, zz, rot, tol=0.01), (z['travel'], z['zones']))
        info('R6 path exit 2377064 variant a', K.describe(z))

        # ---- R7: merchant in 131
        w.send(131, 766, P.TALK_66105_MERCH)
        o = w.send(131, 486, P.RET_66105_S4_OK)
        o2 = w.send(131, 710, P.RET_66105_S5)
        w.sync()
        e = active(w, 66105)
        check('R7.1 [MEASURED-log log3:10154-10199; real host] NpcTrade [1] -> scene 5; its return -> intro-todo merchant 1003908, UpdateQuest 000000003902ff0002..., host seq 255',
              [p['scene'] for p in o['plays']] == [5] and not o['rules'] and kinds(o2) == [('intro-todo', 'merchant', 1003908)]
              and K.pre(o2, 'UpdateQuest') == '000000003902ff000200000000000000' and e is not None and int(e.get('seq', -1)) == 255, (K.names(o2), ans(o2), e))

        # ---- R8: 131 <-> 141 lines (characterization only)
        z = w.zonejump(2376287)
        info('R8 path exit 2376287 (131->141) variant a', K.describe(z))
        if w.cur == 141:
            w.ready(); w.settle()
            z = w.zonejump(2372279, ticks=60)
            info('R8 path exit 2372279 (141->131) variant a', K.describe(z))
        pending('R8.2 aethernet return to 130 (-144.305,-3.155,-163.06) (rules.log:58-59)',
                'the aethernet from/to shard ids of the live menu return are not hard-coded (event_flow step.travel shape is known: op aethernet, from, to)')
        pending('R9 66105 report at 1001353 in 130 (log3:12875, Lv3 log3:12923, rules.log:62)', 'client payloads not hard-coded yet')
    scenario('R3-R8', r3_r7)

    def to_city(name, guild=False, to131=False):
        w.select(name)
        for op, hx in ((766, P.TALK_66130_ISSUER), (486, P.RET_66130_S0_ACCEPT), (486, P.RET_66130_S1), (486, P.RET_66130_S2),
                       (766, P.TALK_66130_REPORT), (710, P.RET_66130_S4), (486, P.RET_66130_S5)):
            w.send(182, op, hx)
        w.pos(21.54, 7.00, -80.79, -0.228)
        for op, hx in ((766, P.TALK_66105_ISSUER), (486, P.RET_66105_S0), (710, P.RET_66105_S50)):
            w.send(182, op, hx)
        if w.cur != 130:
            raise K.HarnessError('%s did not reach 130 (at %s)' % (name, w.cur))
        if guild:
            for op, hx in ((766, P.TALK_66105_AETH), (710, P.RET_66105_S1), (710, P.RET_66105_S2), (766, P.TALK_66105_GUILD), (710, P.RET_66105_S3)):
                w.send(130, op, hx)
        if to131:
            w.zonejump(2377064)
            if w.cur != 131:
                raise K.HarnessError('%s did not reach 131 (at %s)' % (name, w.cur))

    def r6_char():
        to_city('rp-z130a')
        z = w.zonejump(2377075)
        info('R6 path exit 2377075 (130->140) variant a (zonejump only)', K.describe(z))
        if w.cur == 140:
            w.ready(); w.settle()
            z = w.zonejump(2369965, ticks=60)
            info('R6 path exit 2369965 (140->130) variant a', K.describe(z))
        to_city('rp-z130b')
        w.pos(-180.2446, 14.0, -13.436, 0.0)            # ZONEJUMP_527 point (log3:7771), INFERRED variant b: pos first, then the 527
        z0 = dict(host=[], zones=[]); w._route(host.tick(120), z0)
        z0['travel'] = [m for m in z0['host'] if m.get('type') == 'travel-result']; z0['logs'] = [m.get('text') for m in z0['host'] if m.get('type') == 'log']
        info('R6 exit 2377075 variant b: after pos at the 527 point + 120 ticks', K.describe(z0))
        z = w.zonejump(2377075)
        info('R6 exit 2377075 variant b: the 527 that follows', K.describe(z))
    scenario('R6-char', r6_char)

    def r10():
        w.select('rp-trap')
        for ex in (2377075, 2377064):
            z = w.zonejump(ex)
            tr = z['travel']
            check('R10 [INFERRED synthetic; TravelHost.cs:96-100] zonejump %d inside 182 is refused: travel-result accepted false, reason opening-territory, code 4, no zone' % ex,
                  tr and tr[0].get('accepted') is False and tr[0].get('reason') == 'opening-territory' and tr[0].get('code') == 4 and not z['zones'] and w.cur == 182, (tr, z['zones']))
    scenario('R10', r10)

    def r11():
        for lab, op, hx in (('count 0 (710)', 710, P.RET_66105_S4_EMPTY), ('[0,0,0] (486)', 486, P.RET_66105_S4_ZERO)):
            to_city('rp-trade-%d' % op, guild=True, to131=True)
            w.send(131, 766, P.TALK_66105_MERCH)
            o = w.send(131, op, hx)
            w.sync(); e = active(w, 66105)
            check('R11.1 [INFERRED synthetic %s; real host] NpcTrade without the item: no merchant op, no UpdateQuest, host keeps 66105 at seq 1' % lab,
                  not [m for m in o['rules'] if m.get('kind') == 'merchant'] and 'UpdateQuest' not in K.names(o) and e is not None and int(e.get('seq', -1)) == 1,
                  (K.names(o), o['rules'], e))
            w.send(131, 766, P.TALK_66105_MERCH)
            w.send(131, 486, P.RET_66105_S4_OK)
            o2 = w.send(131, 710, P.RET_66105_S5)
            w.sync(); e = active(w, 66105)
            check('R11.2 [INFERRED; real host] after the empty return the merchant credits on [1] exactly as R7 (host seq 255)',
                  kinds(o2) == [('intro-todo', 'merchant', 1003908)] and e is not None and int(e.get('seq', -1)) == 255, (K.names(o2), e))
    scenario('R11', r11)

    info('R12', 'drift is checked against the LOGGED prefixes above (R3-R7, R11), not by re-running the Python model; '
                'a FAIL there with the model passing in test_live_replay.py means the model has drifted from Runs')
    host_lines = host.ascii_lines
    errs = [x for x in host_lines if x.startswith('HANDLE ERROR')]
    check('R13 [harness] the host printed no HANDLE ERROR during the replay', not errs, errs[:3])

print('REAL HOST REPLAY %d/%d%s' % (sum(R), len(R), ('  PENDING %d: %s' % (len(PENDING), ', '.join(PENDING))) if PENDING else ''))
sys.exit(0 if all(R) else 1)
