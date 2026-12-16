"""E27 quest-battle engineering checks of qb_front.py / qb_director.py and their bridge_front / station_flow / event_flow hooks
(OF_QUEST_BATTLE=instance, default off). No sockets, no client: nothing here says what the client does with these packets.
Run: work/original-client-study/venv/Scripts/python.exe -B test_qb_instance.py"""
import json, os, struct, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import duty_test_kit as kit  # noqa: E402
from duty_test_kit import bf, e3, bridge, ct, spawn, director_of, spawns, acs, names, enter, settle, LEAVE, RETURN_ZONE  # noqa: E402
import duty_director as dd  # noqa: E402
import qb_director as qbd  # noqa: E402
import qb_front as qbf  # noqa: E402
import station_flow as stn  # noqa: E402
import event_flow as evf  # noqa: E402
import event_packets as ep  # noqa: E402

res = []
def check(n, c, detail=None):
    res.append((n, bool(c))); print(('PASS ' if c else 'FAIL ') + n + ('' if c or detail is None else ' :: %r' % (detail,)))

EXTRA = ('OF_QUEST_BATTLE', 'OF_QB_WIRE', 'OF_DUTY_ENTER_ARG', 'OF_QB_PROMPT', 'OF_QB_BIND')
def env(**kw):
    for k in EXTRA:
        os.environ.pop(k, None)
    kit.env(**kw)

QB37 = 0x80060025
ENTER = {'type': 'quest-battle-enter', 'questId': 66086, 'questBattleId': 37, 'action': 'enter-instance', 'territory': 270, 'cfc': 335, 'instance': 1,
         'x': 198.145, 'y': 14.24, 'z': 538.12, 'rot': -1.2397, 'timeLimitS': 1800, 'timeLimitMin': 30, 'levelSync': 8, 'handlerKind': 0x8006,
         'launch': {'territory': 141, 'x': -113.49, 'y': 17.629, 'z': 329.058, 'rot': 0}, 'enemies': 'none', 'rule': 'qb-instance-v1'}
QB_RETURN = {'type': 'duty-result', 'ctx': 0, 'op': 'leave', 'accepted': True, 'reason': None, 'action': 'return', 'kind': 'quest-battle', 'cfc': 335,
             'questBattleId': 37, 'outcome': 'lost', 'returnTerritory': 141, 'x': -113.49, 'y': 17.629, 'z': 329.058, 'rot': 0, 'mode': 'alone'}


def qb_enter(b, msg=None, wait=3.0):
    done = threading.Event(); real = bf.BridgeConn._duty_zone_in
    def wrapped(z):
        try:
            real(b, z)
        finally:
            done.set()
    b._duty_zone_in = wrapped
    try:
        with b.lock:
            b.r_quest_battle_enter(dict(msg or ENTER))
        ok = done.wait(wait)
    finally:
        del b.__dict__['_duty_zone_in']
    return ok


def fresh(territory=141):
    b = bridge(territory)
    b.synced = []
    b._refresh_class_info = lambda why, synced=None: b.synced.append(synced)
    return b


def ret(handler, scene=1, p0=0):
    pl = struct.pack('<IHBB', handler, scene, 0, 1) + struct.pack('<I', p0)
    return pl + bytes(16 - len(pl))


# ================================================================== 0. switches
for v in (None, '', '1', 'prompt', 'aid-win', 'INSTANCE '):
    env(OF_DUTY='1', OF_QUEST_BATTLE=v)
    want = (v or '').strip().lower() == 'instance'
    check('qb_front.on(): OF_QUEST_BATTLE=%r with OF_DUTY=1 -> %s' % (v, want), qbf.on() == want and stn.battle_mode() == ((v or '').strip().lower() or None if (v or '').strip().lower() in stn.BATTLE_MODES else None))
env(OF_QUEST_BATTLE='instance')
check('qb_front.on(): instance without OF_DUTY=1 is off (every director hook is behind OF_DUTY)', not qbf.on() and qbf.tokens() == frozenset())
env(OF_DUTY='1', OF_QUEST_BATTLE='instance', OF_QB_WIRE=' Intro=None, cid=qb ,bogus')
check('tokens read per call; intro mode none', qbf.tokens() == {'intro=none', 'cid=qb', 'bogus'} and qbf.intro_mode() == 'none')
env(OF_DUTY='1', OF_QUEST_BATTLE='instance')
check('intro default scene1 (the duty code answers)', qbf.intro_mode() == 'scene1')

# ================================================================== 1. off = byte-identical (duty replay with and without the module)


def replay(b):
    b.zone_change({'territory': 140, 'x': 1.0, 'y': 2.0, 'z': 3.0, 'rot': 0.0}); spawn(b)
    enter(b); spawn(b)
    b._duty_client_trigger(ct(801, 0)); b._duty_client_trigger(ct(e3.TRIGGER_FINISH_ZONING))
    b._duty_client_trigger(ct(808, 0, 0x80000000)); b._duty_client_trigger(ct(819, 0))
    with b.lock:
        b._duty_event(506, struct.pack('<I', b.duty_director.handler if b.__dict__.get('duty_director') else 0) + bytes(4))
        b.r_duty_result(dict(LEAVE))
    b.zone_change(dict(RETURN_ZONE)); spawn(b)
    b._duty_client_trigger(ct(e3.TRIGGER_FINISH_ZONING))
    b.close()
    settle(b)
    return list(b.c.sent), list(b.link.msgs), list(b.logs)


def trace(with_module, **envs):
    env(**envs)
    keep = bf.qbf
    if not with_module:
        bf.qbf = None
    try:
        return replay(fresh())
    finally:
        bf.qbf = keep


for label, envs in (('OF_QUEST_BATTLE unset', dict(OF_DUTY='1')), ('prompt', dict(OF_DUTY='1', OF_QUEST_BATTLE='prompt')),
                    ('aid-win', dict(OF_DUTY='1', OF_QUEST_BATTLE='aid-win')),
                    ('instance on a Sastasha duty (no QuestBattleDirector)', dict(OF_DUTY='1', OF_QUEST_BATTLE='instance', OF_QB_WIRE='intro=none,bound,cid=qb'))):
    w = trace(True, **envs); n = trace(False, **envs)
    same = [w[i] == n[i] for i in range(3)]
    check('off-identity (%s): packets, rules messages and log lines equal with and without qb_front (%d packets, %d messages)' % (label, len(n[0]), len(n[1])), all(same), same)
env(OF_DUTY='1')
b = fresh()
with b.lock:
    b.r_quest_battle_enter(dict(ENTER)); b.r_quest_battle_state({'type': 'quest-battle-state', 'phase': 'lost'})
check('off: quest-battle-enter / quest-battle-state are logged as unhandled and send no packet; E28 (E27 review S5): the enter (the rules already '
      'moved the character) is answered with quest-battle-op leave mode front-off', not b.c.sent
      and b.link.msgs == [dict(type='quest-battle-op', ctx=0, op='leave', mode='front-off')] and sum('RULES unhandled' in l for l in b.logs) == 2, b.link.msgs)
keep = bf.qbf; bf.qbf = None
try:
    b = fresh(); b.link.msgs.clear()
    with b.lock:
        b.r_quest_battle_enter(dict(ENTER))
finally:
    bf.qbf = keep
check('S5: with no qb_front module at all the enter is answered the same way', b.link.msgs == [dict(type='quest-battle-op', ctx=0, op='leave', mode='front-off')])

# ================================================================== 2. director
st = qbd.QuestBattleDirector(37, 270, 335, 1800, 8)
check('QuestBattleDirector: handler 0x8006<<16|37, no cfc file needed, level sync in info',
      st.handler == QB37 and st.info['level_sync'] == 8 and st.territory == 270 and st.cfc == 335 and 'cfc 335' in st.describe())
check('handlers for QB18/15/29', [qbd.QuestBattleDirector(q, 0, 0, 0, 0).handler for q in (18, 15, 29)] == [0x80060012, 0x8006000F, 0x8006001D])
init = st.init()
check('ACS 100 contentId 0xFFFF by default (REF non-content director)', [struct.unpack_from('<HxxIII', p.payload, 0) for p in init] == [(100, QB37, 0xFFFF, 0)])
check('cid=qb: ACS 100 contentId = QuestBattle id', struct.unpack_from('<HxxIII', qbd.QuestBattleDirector(37, 270, 335, 1800, 8, cid_qb=True).init()[0].payload, 0)[2] == 37)
check('commence / complete / wipe / restart send nothing (DirectorUpdate has no effect on 0x8006, MEASURED-static)',
      st.commence() == [] and st.complete() == [] and st.wipe() == [] and st.restart() == [] and st.commenced and st.completed)
f = st.fail()
check('fail: 834 DirectorVars with sequence 0xFE', len(f) == 1 and f[0].opcode == dd.OP_DIRECTOR_VARS and struct.unpack_from('<IB', f[0].payload, 0) == (QB37, 0xFE))
t = st.terminate()
check('terminate: ACS 101 with the handler (inherited)', struct.unpack_from('<HxxI', t[0].payload, 0) == (101, QB37))

# ================================================================== 3. zone-in through the duty entry path
env(OF_DUTY='1', OF_QUEST_BATTLE='instance', OF_DUTY_WIRE='spawnid,acs-late')
b = fresh()
ok = qb_enter(b)
stq = b.__dict__.get('duty_director')
check('quest-battle-enter zones the client with the instanced InitZone (timer thread, duty path)', ok and 'InitZone' in names(b) and int(b.a.territory) == 270, names(b))
check('the director is a QuestBattleDirector of QB37 (state_for hook), ACS 100 held for acs-late', qbf.is_qb(stq) and stq.handler == QB37 and not stq.inited
      and b.__dict__.get('duty_init_pending') is stq)
check('spawnid preset survives duty_wire.pre_zone (no cfc json): z handler for the PlayerSpawn', b.c.zs.chara.get('director') == QB37)
spawn(b)
check('InitZone -> PlayerSpawn(+0x40 = 0x80060025) -> ACS 100 {handler, 0xFFFF, 0}', names(b)[-3:] == ['InitZone', 'PlayerSpawn', 'ActorControlSelf']
      and director_of(spawns(b)[-1]) == QB37 and acs(b.c.sent)[-1] == (100, QB37, 0xFFFF, 0, 0), names(b)[-4:])
iz = [p for n, o, p in b.c.sent if n == 'InitZone'][-1]
check('InitZone carries the battle CFC row 335 @6 (duty_flow.instance_init_zone)', struct.unpack_from('<H', iz, 6)[0] == 335)
n0 = len(b.c.sent)
b._duty_client_trigger(ct(801, 0))
check('CT 801 -> 834 DirectorVars (existing chain)', names(b, n0) == ['DirectorVars'])
n0 = len(b.c.sent)
b._duty_client_trigger(ct(e3.TRIGGER_FINISH_ZONING))
check('FinishZoning in 270: level sync 8 (level 24), no ACS 109, no BoundByDuty without the token', b.synced == [8] and names(b, n0) == []
      and not b.__dict__.get('cond_held') and any('timer Notice not sent' in l for l in b.logs))
z2 = dict(ENTER); b2 = fresh(); os.environ['OF_DUTY_WIRE'] = ''
qb_enter(b2, z2)
check('without spawnid the PlayerSpawn director field stays absent', 'director' not in b2.c.zs.chara)

# ================================================================== 4. intro answers
def intro_bridge(**envs):
    env(OF_DUTY='1', OF_QUEST_BATTLE='instance', OF_DUTY_INTRO='1', **envs)
    bb = fresh(); qb_enter(bb); bb._duty_client_trigger(ct(801, 0)); bb.scene_hold = None
    bb.link.msgs.clear()
    n = len(bb.c.sent)
    with bb.lock:
        consumed = bb._duty_event(506, struct.pack('<I', QB37) + bytes(4))
    return bb, n, consumed

bb, n, c = intro_bridge()
st5 = [struct.unpack_from('<QIBBxxI', p, 0) for nm_, o, p in bb.c.sent[n:] if nm_ == 'EventStart']
play = [struct.unpack_from('<QIH', p, 0) for nm_, o, p in bb.c.sent[n:] if nm_ == 'EventPlay']
check('intro=scene1 (default): the duty code answers EventStart type 15 + EventPlay scene 1, arg 0', c and names(bb, n) == ['EventStart', 'EventPlay']
      and st5[0][1:3] == (QB37, 15) and st5[0][4] == 0 and play[0][2] == 1, names(bb, n))
bb, n, c = intro_bridge(OF_DUTY_ENTER_ARG='1')
check('OF_DUTY_ENTER_ARG=1: the EnterTerritory arg is the battle territory 270', struct.unpack_from('<QIBBxxI', bb.c.sent[n][2], 0)[4] == 270)
bb, n, c = intro_bridge(OF_QB_WIRE='intro=progress')
st13 = struct.unpack_from('<QIBBxxI', bb.c.sent[n][2], 0); pl13 = bb.c.sent[n + 1][2]
check('intro=progress: EventStart type 13 + EventPlay 60000 params {0x40000}', c and names(bb, n) == ['EventStart', 'EventPlay'] and st13[1:3] == (QB37, 13)
      and struct.unpack_from('<QIH', pl13, 0)[2] == 60000 and 0x40000 in struct.unpack_from('<2I', pl13, 0x1c))
n = len(bb.c.sent)
with bb.lock:
    bb._duty_event(710, ret(QB37, 60000))
fin = struct.unpack_from('<IBBxxI', bb.c.sent[n][2], 0) if len(bb.c.sent) > n else None
check('intro=progress return: EventFinish type 13 (echo)', names(bb, n) == ['EventFinish'] and fin[:2] == (QB37, 13))
bb, n, c = intro_bridge(OF_QB_WIRE='intro=none')
check('intro=none: EventStart type 15 and EventFinish at once', c and names(bb, n) == ['EventStart', 'EventFinish'])

# ================================================================== 5. leave (CT 808) and result state
env(OF_DUTY='1', OF_QUEST_BATTLE='instance')
b = fresh(); qb_enter(b); spawn(b); b._duty_client_trigger(ct(801, 0)); b.link.msgs.clear()
b._duty_client_trigger(ct(808, 0, 0x80000000))
check('CT 808 p2 0x80000000 -> exactly one quest-battle-op leave (mode abandon)', b.link.msgs == [dict(type='quest-battle-op', ctx=0, op='leave', mode='abandon')], b.link.msgs)
b.link.msgs.clear()
b._duty_client_trigger(ct(808, 0, 1)); b._duty_client_trigger(ct(819, 0))
check('CT 808 with another p2 sends nothing; CT 819 keeps its duty-op (not a quest-battle-op)', all(m.get('type') != 'quest-battle-op' for m in b.link.msgs))
d = fresh(); d.duty_director = dd.DirectorState(4, territory=141); d.link.msgs.clear()
d._duty_client_trigger(ct(808, 0, 0x80000000))
check('CT 808 without a quest-battle director: nothing from qb_front', d.link.msgs == [] and not any(l.startswith('QB ') for l in d.logs))
for number, quest, zone, cfc, seq in [(24,65950,249,313,4),(36,66080,280,334,255)]:
    probe = fresh()
    director = probe.duty_director = qbd.QuestBattleDirector(number,zone,cfc,900,18)
    win = dict(type='quest-battle-state',phase='won',outcome='won',questId=quest,questBattleId=number,questSeq=seq)
    for change in (dict(questId=0),dict(questBattleId=37),dict(questSeq=seq-1),dict(outcome='lost')):
        qbf.on_state(probe,dict(win,**change))
        check('QB%d ignores %s' % (number,change), not director.completed and not director.failed)
    qbf.on_state(probe,win)
    qbf.on_state(probe,dict(win,phase='lost',outcome='timeout'))
    check('QB%d keeps its confirmed victory' % number, director.completed and not director.failed)
    probe.duty_director = qbd.QuestBattleDirector(number,zone,cfc,900,18)
    qbf.on_state(probe,dict(win,phase='lost',outcome='timeout'))
    qbf.on_state(probe,win)
    check('QB%d ignores victory after timeout' % number, probe.duty_director.failed and not probe.duty_director.completed)
    probe.duty_director = qbd.QuestBattleDirector(number,zone,cfc,900,18)
    start = len(probe.c.sent)
    qbf.on_state(probe,dict(win,phase='abandoned',outcome='abandoned'))
    qbf.on_state(probe,win)
    check('QB%d abandonment stays terminal without failure packets' % number,
          not probe.duty_director.completed and probe.duty_director.failed and len(probe.c.sent)==start)


n = len(b.c.sent)
with b.lock:
    b.r_quest_battle_state({'type': 'quest-battle-state', 'phase': 'lost', 'outcome': 'timeout'})
check('state lost: DirectorVars sequence 0xFE', names(b, n) == ['DirectorVars'] and struct.unpack_from('<IB', b.c.sent[n][2], 0) == (QB37, 0xFE))
n = len(b.c.sent)
with b.lock:
    b.r_quest_battle_state({'type': 'quest-battle-state', 'phase': 'won', 'outcome': 'won'})
check('state won (default): no result scene', names(b, n) == [])
os.environ['OF_QB_WIRE'] = 'result=progress'
with b.lock:
    b.r_quest_battle_state({'type': 'quest-battle-state', 'phase': 'won', 'outcome': 'won'})
check('state won with result=progress: EventStart type 13 + EventPlay 60001', names(b, n) == ['EventStart', 'EventPlay']
      and struct.unpack_from('<QIBB', b.c.sent[n][2], 0)[2] == 13 and struct.unpack_from('<QIH', b.c.sent[n + 1][2], 0)[2] == 60001)

# ================================================================== 6. return reuses the duty path
env(OF_DUTY='1', OF_QUEST_BATTLE='instance', OF_DUTY_TERMINATE='after', OF_DUTY_TERMINATE_AFTER_S='0.05')
b = fresh(); qb_enter(b); spawn(b)
with b.lock:
    b.r_duty_result(dict(QB_RETURN))
check('duty-result kind quest-battle action return: director state dropped, TerminateDirector scheduled', b.__dict__.get('duty_director') is None
      and any('TerminateDirector scheduled' in l for l in b.logs))
b.zone_change(dict(RETURN_ZONE)); spawn(b)
time.sleep(0.2); settle(b)
t101 = [a for a in acs(b.c.sent) if a[0] == 101]
check('ACS 101 for 0x80060025 sent once after the return zone', t101 == [(101, QB37, 0, 0, 0)], t101)
b._duty_client_trigger(ct(e3.TRIGGER_FINISH_ZONING))
check('the return zone does not carry the director handler in the spawn data', 'director' not in b.c.zs.chara)

# ================================================================== 7. station_flow / event_flow hooks
env(OF_QUEST_BATTLE='prompt')
check('prompt mode: no instance quests, the allow-list rule unchanged', stn.instance_quests() == {} and not stn.battle_quest(66086))
env(OF_QUEST_BATTLE='instance')
iq = stn.instance_quests()
check('instance mode: the four instance quests count for the battle capability', sorted(iq) == [65665, 65856, 66005, 66086] and stn.battle_quest(66086)
      and iq[66086]['questBattleId'] == 37)
with open(os.path.join(HERE, '..', '..', 'data', 'original-client', 'quests', 'definitions-e25d.json'), encoding='utf-8') as fh:
    defs = {q['questId']: q for q in json.load(fh)['quests']}
s1 = next(s for s in defs[66086]['steps'] if s['seq'] == 1)
it = dict(s1['interactions'][0], scenes=[dict(scene=2, startsQuestBattle=s1['interactions'][0]['startsQuestBattle'])])
check('instance_prompt, OF_QUEST_BATTLE=instance without OF_QB_PROMPT=1 / OF_DUTY=1: no prompt is served (E28 build-2: it would lock the player)',
      not stn.instance_prompt(66086, s1, it))
env(OF_QUEST_BATTLE='instance', OF_QB_PROMPT='1', OF_DUTY='1')
check('instance_prompt: the QB37 prompt at seq 1 is served; another seq or battle is not', stn.instance_prompt(66086, s1, it)
      and not stn.instance_prompt(66086, dict(s1, seq=2), it) and not stn.instance_prompt(65856, s1, it))
env(OF_QUEST_BATTLE='aid-win')
check('aid-win: instance_prompt is off (scene_interaction unchanged)', not stn.instance_prompt(66086, s1, it))
# the real scene maps (scene_flow.SceneDocs, the shape scene_interaction reads) and the real steps of definitions-e25d.json
docs = evf.sf.SceneDocs(os.path.join(HERE, '..', '..', 'data', 'original-client', 'quests', 'scenes'))
step = lambda q, s: next(x for x in defs[q]['steps'] if x['seq'] == s)
def served(q, s, base=None):
    it = evf.scene_interaction(docs, q, step(q, s), base)
    return it is not None and any((sc.get('startsQuestBattle') or {}).get('questBattleId') for sc in it.get('scenes', []))
for mode in (None, 'prompt', 'aid-win'):
    env(OF_QUEST_BATTLE=mode)
    check('scene_interaction, OF_QUEST_BATTLE=%s: no battle prompt is served (65665 seq 3 NPC 1000740, 66086 seq 1 EObj 2001853)' % mode,
          not served(65665, 3) and not served(66086, 1, 2001853))
env(OF_QUEST_BATTLE='instance', OF_QB_PROMPT='1', OF_DUTY='1')
check('scene_interaction, instance: the QB15 prompt of NPC 1000740 (65665 seq 3, scene 19) is served from the real scene map', served(65665, 3)
      and evf.scene_interaction(docs, 65665, step(65665, 3))['actor']['id'] == 1000740)
check('scene_interaction, instance: the QB37 prompt of 66086 seq 1 is served on 穿袍子的少女 1003996 (E28 build-2: gap-data-1 HOOKS 2 moved scene 2 '
      'from EObj 2001853, which has no interaction now)', served(66086, 1, 1003996) and served(66086, 1) and not served(66086, 1, 2001853))
check('QB18 legacy map still carries the prompt, but waive:false blocks it',
      docs.interaction(65856, 4, actor_id=1002952)['headScene'] == 16 and not served(65856, 4, 1002952)
      and not served(65856, 4))
candidate_dir = os.path.join(HERE, '..', '..', 'data', 'original-client', 'quests', 'e27-gap-data-5')
candidate_docs = evf.sf.SceneDocs(os.path.join(candidate_dir, 'scenes'))
with open(os.path.join(candidate_dir, '65856.json'), encoding='utf-8') as f:
    candidate_steps = {s['seq']:s for s in json.load(f)['steps']}
repeat = candidate_docs.interaction(65856, 2, actor_id=1002947)
handoff = evf.scene_interaction(candidate_docs, 65856, candidate_steps[3], 1002947)
prompt = candidate_docs.interaction(65856, 4, actor_id=1002955)
check('65856 isolated map: reminder 15 cannot advance; after deliveries the talk is 16',
      repeat['headScene'] == 15 and not repeat['completesStep'] and handoff and handoff['headScene'] == 16)
check('65856 isolated map: scene 17 belongs to QB18, guard 18 is not a battle',
      prompt['headScene'] == 17 and prompt['scenes'][0]['startsQuestBattle']['questBattleId'] == 18 and
      candidate_docs.interaction(65856, 4, actor_id=1002952)['headScene'] == 18)
check('QB18 cannot be prompted through either map while disabled',
      not stn.instance_prompt(65856, candidate_steps[4], prompt) and
      evf.scene_interaction(candidate_docs, 65856, candidate_steps[4], 1002955) is None)
check('scene_interaction, instance: QB29 is NOT served (scene map has the prompt at sequence 3 / NPC 1002648, the step table at seq 4: OPEN)',
      not served(66005, 4) and not served(66005, 4, 1002648))
src = open(os.path.join(HERE, 'event_flow.py'), encoding='utf-8').read()
check('event_flow.scene_interaction hook is one guarded line', src.count('stn.instance_prompt(qid, st, it)') == 1)
env(OF_QUEST_BATTLE='instance')     # without OF_QB_PROMPT: E28 build-2 waives nothing
lines = []
try:
    with open(os.path.join(HERE, '..', '..', 'data', 'original-client', 'quests', 'playable.json'), encoding='utf-8') as fh:
        rr = stn.apply(evf.QuestPlans(json.load(fh), scenes_new=True), evf.SUPPORTED_CAPABILITIES, lines.append)
    rr_ok = True
except Exception as e:   # noqa: BLE001
    rr, rr_ok = e, False
check('station_flow.apply in instance mode does not raise on the instance-only entries; 65665 / 66005 are not installed, 65856 is waive:false '
      '(E27 review S7) and 66086 / 65665 / 66005 are NOT waived without OF_QB_PROMPT=1 (E28 build-2: the prompt would lock the player)', rr_ok
      and all(any('quest %d: instance battle QB%d needs OF_QB_PROMPT=1' % qb in l for l in lines) for qb in ((65665, 15), (66005, 29)))
      and any('quest 65856: instance battle QB18 is marked waive:false' in l for l in lines) and not any('quest 66086 is not installed' in l for l in lines)
      and 66086 not in rr and any('quest 66086: instance battle QB37 needs OF_QB_PROMPT=1' in l for l in lines), (rr, lines[:6]))

print('QB INSTANCE FRONT %d/%d' % (sum(1 for _, c in res if c), len(res)))
sys.exit(0 if all(c for _, c in res) else 1)
