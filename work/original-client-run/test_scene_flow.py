"""Engineering checks for scene_flow.py (python -I -B test_scene_flow.py). Not a client test."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import scene_flow as sf   # noqa: E402
import event_packets as ep   # noqa: E402

LANE = os.path.abspath(os.path.join(HERE, '..', '..', 'data', 'original-client'))
DOCS = sf.SceneDocs(os.path.join(LANE, 'quests', 'scenes'))
OK = FAIL = 0


def check(c, msg):
    global OK, FAIL
    if c:
        OK += 1
    else:
        FAIL += 1
        print('FAIL', msg)


def ops(step):
    return [(n, op) for n, op, _ in step.packets]


def plays(step):
    return [ep.decode_event_play(p)['scene'] for n, op, p in step.packets if n == 'EventPlay']


def finishes(*steps):
    return sum(1 for st in steps for n, _, _ in st.packets if n == 'EventFinish')


def starts(*steps):
    return sum(1 for st in steps for n, _, _ in st.packets if n == 'EventStart')


H, T = 65881, 0x41000001

# --- 1. offer accepted: 65881 seq 0 = offer, accepted scene follows (plan from the doc)
it = DOCS.interaction(65881, 0)
check(it is not None and it['scenes'][0]['role'] == 'offer', 'offer interaction found')
r = sf.SceneRun(65881, it, H, T, npc=1002279)
s0 = r.start()
check(ops(s0) == [('EventStart', 721), ('EventPlay', 502)], 'start emits 721 + 502: %s' % ops(s0))
check(plays(s0) == [0], 'first scene is the offer scene')
s1 = r.on_return(0, [1])
check(any(m['op'] == 'accept' for m in s1.rules), 'accept rules message on return 1')
check(plays(s1) == [1], 'accepted scene plays after accept: %s' % plays(s1))
s2 = r.on_return(1, [])
check(finishes(s2) == 1 and r.done, 'finish after the last scene')
check(starts(s0) == finishes(s1, s2), 'one finish per start')

# --- 2. offer declined: decline reply (role declined) plays, no accept op, still exactly one finish
r = sf.SceneRun(65881, it, H, T)
a = r.start()
b = r.on_return(0, [0])
check(not any(m.get('op') == 'accept' for m in b.rules), 'no accept on decline')
check(plays(b) == [2] and plays(b) != [1], 'decline plays the decline scene only (plan when return != 1): %s' % plays(b))
c = r.on_return(2, [])
check(finishes(c) == 1, 'declined run finishes once')

# --- 3. unexpected scene aborts with result 0 echoing handler/type/arg
r = sf.SceneRun(65881, it, H, T, arg=7)
r.start()
bad = r.on_return(99, [1])
fin = [ep for ep in bad.packets if ep[0] == 'EventFinish']
check(len(fin) == 1, 'abort finishes')
import struct
check(struct.unpack_from('<IBBxxI', fin[0][2], 0) == (H, 1, 0, 7), 'abort finish echoes handler/type/arg with result 0')
check(finishes(r.abort()) == 0, 'abort after finish does nothing')

# --- 4. hand-over then reward (65839 seq 1 hand-over; 255 trade+reward)
it1 = DOCS.interaction(65839, 1)
check(it1 and it1['handsOverItems'] and it1['scenes'][0]['role'] == 'item-hand-over', '65839 seq 1 is a hand-over interaction')
r = sf.SceneRun(65839, it1, 65839, T)
r.start()
ok = r.on_return(it1['scenes'][0]['scene'], [1, 2, 3, 4])
hand = [m for m in ok.rules if m['op'] == 'hand-over']
check(len(hand) == 1 and hand[0]['items'], 'hand-over confirmed message carries the items')
check(plays(ok) == [it1['scenes'][1]['scene']], 'result talk scene plays after confirmed hand-over')
r2 = sf.SceneRun(65839, it1, 65839, T)
r2.start()
no = r2.on_return(it1['scenes'][0]['scene'], [0])
check(finishes(no) == 1 and not no.rules, 'cancelled hand-over finishes without rules message or follow-up')
it255 = DOCS.interaction(65839, 255)
r3 = sf.SceneRun(65839, it255, 65839, T)
r3.start()
x = r3.on_return(it255['scenes'][0]['scene'], [1, 0, 0, 0])
check(plays(x) == [it255['scenes'][1]['scene']] and any(m['op'] == 'hand-over' for m in x.rules), 'trade then reward scene')
y = r3.on_return(it255['scenes'][1]['scene'], [1, 1])
check(any(m['op'] == 'complete' and m['choice'] == 1 for m in y.rules) and finishes(y) == 1, 'reward taken with choice index')

# --- 5. cutscene scene (66130 receiver run [4, 5]): flags default 0, candidate flags are opt-in
itc = DOCS.interaction(66130, 255)
check(itc['scenes'][0]['role'] == 'cutscene' and itc['confidence'] == 'reference', '66130 receiver run starts with the cutscene (reference override)')
r = sf.SceneRun(66130, itc, 66130, T)
st = r.start()
check(ep.decode_event_play([p for n, o, p in st.packets if n == 'EventPlay'][0])['flags'] == 0, 'cutscene flags default 0')
r = sf.SceneRun(66130, itc, 66130, T, cutscene_flags=sf.CUTSCENE_FLAGS_CANDIDATE)
st = r.start()
check(ep.decode_event_play([p for n, o, p in st.packets if n == 'EventPlay'][0])['flags'] == 0xC01, 'candidate flags 0xC01 only when requested')
nx = r.on_return(4, [])
check(plays(nx) == [5], 'reward scene follows the cutscene')
fin = r.on_return(5, [1, 0])
check(finishes(fin) == 1 and any(m['op'] == 'complete' for m in fin.rules), 'complete after reward')

# Paired envoy documents. Exercise refusal, confirmed boarding without automatic
# credit, both appraisals and reward cancellation across the three routes.
import envoy_scenes
with open(os.path.join(LANE, 'quests', 'definitions-e25d.json'), encoding='utf-8') as file:
    envoy_defs = {q['questId']: q for q in json.load(file)['quests'] if q['questId'] in (66064,66043,66082)}
for envoy_id, letters in ((66064,(2000445,2000446)),(66043,(2000456,2000457)),(66082,(2000458,2000459))):
    with open(os.path.join(LANE, '..', 'story', 'scenes', '%d.json' % envoy_id), encoding='utf-8') as file:
        envoy_script = json.load(file)
    envoy_source = DOCS.get(envoy_id)
    if envoy_id == 66064:
        with open(os.path.join(LANE,'quests','e27-gap-order-5','scenes','66064.json'), encoding='utf-8') as file:
            envoy_source = json.load(file)
    projected = envoy_scenes.project(envoy_source, envoy_script, envoy_defs[envoy_id])
    for phase, head in ((2,4),(3,7),(5,16),(6,24),(7,29),(255,42)):
        it, = [x for x in projected['interactions'] if x['sequence']==phase and x['headScene']==head and
               x.get('basis') and x['basis'][0].startswith('INFERRED: paired')]
        for reply in ([], [0], [1]):
            actor = it['actor']['id']
            run = sf.SceneRun(envoy_id,it,envoy_id,T,npc=actor)
            check(plays(run.start())==[head], 'envoy opens')
            first = run.on_return(head, reply)
            if reply != [1]:
                check(not first.rules and not plays(first) and not first.travel and finishes(first)==1, 'envoy stop on no')
                continue
            if phase in (2,6):
                check([m['op'] for m in first.rules]==['talk'] and finishes(first)==1,'envoy check-in')
            elif phase in (3,7):
                end = run.on_return(head+1, [])
                check(plays(first)==[head+1] and not first.rules and not end.rules and finishes(end)==1 and
                      it['pendingArrival']['origin'] != it['pendingArrival']['destination'], 'envoy await host arrival')
            else:
                check(plays(first)==[head+1] and [m['op'] for m in first.rules]==['hand-over'] and
                      first.rules[0]['items'][0]['eventItemId']==letters[int(phase==255)], 'envoy letter')
                mid = run.on_return(head+1, [])
                end = run.on_return(head+2, [])
                check(plays(mid)==[head+2] and not mid.rules and not end.rules, 'appraisal then audience')
                if phase == 255:
                    check(plays(end)==[45], 'envoy reward after second audience')
                    last = run.on_return(45,[1,0])
                    check([m['op'] for m in last.rules]==['complete'] and finishes(last)==1,'envoy complete')
                    retry = sf.SceneRun(envoy_id,it,envoy_id,T,npc=actor)
                    retry.start()
                    retry.on_return(42,[1])
                    retry.on_return(43,[])
                    retry.on_return(44,[])
                    cancel = retry.on_return(45,[0])
                    check(not cancel.rules and finishes(cancel)==1,'envoy reward cancelled')
                else:
                    check(finishes(end)==1,'first audience closes')
            check(run.done and not run.on_return(head,[1]).rules, 'envoy ignores late confirmation')

# 66088 uses a branch selected from the equipment mirror; verify that the
# installed script still distinguishes admission and refusal before replay.
with open(os.path.join(LANE, '..', 'story', 'scenes', '66088.json'), encoding='utf-8') as file:
    banquet = json.load(file)
with open(os.path.join(LANE, 'quests', 'trial', '66088.json'), encoding='utf-8') as file:
    dinner_trial = json.load(file)
qualification = banquet['hooks']['IsQualified']['steps'][0]
check([banquet['defines'][k]['value'] for k in ('ACTOR1','RITEM0')] == [1001821,4196] and
      '== SEQ_1 and p3 == ACTOR1 and p1:IsItemsEquipped(RITEM0) == false' in qualification['condition'] and
      qualification['args'] == [False, {'define':'QUALIFICATION_EQUIP'}], 'guard requires equipped earring')
dinner_scenes = {s['scene']:s['steps'] for s in banquet['scenes']}
check(all(any(x.get('speakerKey') == 'BARTHOLOMEW' for x in dinner_scenes[i]) for i in (3,5)) and
      [c for x in dinner_scenes[4] for c in x.get('cutsceneIds', [])] == [144,63,224] and
      any(x['method'] == 'Skip' and x['args'] == [{'define':'SKIP_FINALIZE_AUTO_FADEIN'}] for x in dinner_scenes[4]),
      'guard and banquet cutscene source')
check(any(it['actorId'] == 1001821 and it['headScene'] == 5 and not it['completesStep']
          for it in dinner_trial['steps'][1]['interactions']), 'denial cannot advance the trial')

# QB38: the source binding is ambiguous. Exercise the candidate only in this test.
import qb38_candidate
with open(os.path.join(LANE, '..', 'story', 'scenes', '66087.json'), encoding='utf-8') as file:
    script38 = json.load(file)
with open(os.path.join(LANE, 'quests', 'e27-gap-cap-3', '66087.json'), encoding='utf-8') as file:
    lane38 = json.load(file)
doc38 = qb38_candidate.candidate(DOCS.get(66087), script38, lane38)
rows38 = {(it['sequence'], it['actor']['id']): it for it in doc38['interactions']}
check(DOCS.interaction(66087, 1, 1004002)['startsQuestBattle']['questBattleId'] == 38
      and doc38['pendingAfterWin']['scene']['scene'] == 10 and not doc38['readiness']['mappedForPlay'],
      'QB38 source unchanged and post-win handler held')
for answer38 in ([], [0], [1]):
    trade38 = sf.SceneRun(66087, rows38[1, 1004002], 66087, T, npc=1004002)
    check(plays(trade38.start()) == [4], 'QB38 trade before briefing')
    payment = trade38.on_return(4, answer38)
    if answer38 == [1]:
        check(plays(payment) == [5] and [m['op'] for m in payment.rules] == ['hand-over'], 'QB38 confirmed letter')
        brief = trade38.on_return(5, [])
        check(not brief.rules and not brief.travel and not plays(brief) and finishes(brief) == 1, 'QB38 stop after briefing')
    else:
        check(not payment.rules and not plays(payment) and finishes(payment) == 1, 'QB38 decline letter')
    wait38 = sf.SceneRun(66087, rows38[2, 2001427], 66087, T)
    check(plays(wait38.start()) == [8], 'QB38 prompt at destination')
    choice38 = wait38.on_return(8, answer38)
    check(bool(choice38.travel) == bool(wait38.outcome.get('zoneMoveAfter')) == (answer38 == [1]),
          'QB38 only an accepted prompt records a zone move')
    check(finishes(choice38) == 1 and not plays(choice38) and
          ([(m['op'], m.get('questBattleId'), m['seq']) for m in choice38.rules] == [('battle-enter', 38, 2)]
           if answer38 == [1] else not choice38.rules and not choice38.travel), 'QB38 wait result %s' % answer38)
reminder38 = sf.SceneRun(66087, rows38[2, 1004002], 66087, T, npc=1004002)
check(plays(reminder38.start()) == [9], 'QB38 reminder')
reply38 = reminder38.on_return(9, [])
check(not reply38.rules and not plays(reply38) and finishes(reply38) == 1, 'QB38 reminder does not advance')

# --- 6. quest battle: prompt accepted -> battle-enter rule, event finished; prompt declined -> finished, no battle
qbs = [q for q in (66086, 65856) if DOCS.get(q)]
itq = None
for q in qbs:
    for m in DOCS.get(q)['interactions']:
        if m['startsQuestBattle']:
            itq, qq = m, q
            break
    if itq:
        break
check(itq is not None, 'a quest-battle interaction exists')
prompt = next(s['scene'] for s in itq['scenes'] if s['startsQuestBattle'])
r = sf.SceneRun(qq, itq, qq, T)
r.start()
# walk the scenes before the prompt
while r.cur != prompt:
    r.on_return(r.cur, [1])
    if r.done:
        break
check(r.cur == prompt, 'prompt scene reached')
res = r.on_return(prompt, [1])
check(any(m['op'] == 'battle-enter' and m['questBattleId'] for m in res.rules) and finishes(res) == 1, 'battle accepted -> battle-enter + finish')
r = sf.SceneRun(qq, itq, qq, T)
r.start()
while r.cur != prompt:
    r.on_return(r.cur, [1])
res = r.on_return(prompt, [0])
check(not res.rules and finishes(res) == 1, 'battle declined -> finish only')

# Isolated hypothesis only: Inventory() does not prove the live return payload.
from copy import deepcopy
from types import SimpleNamespace
import station_flow
patrol = deepcopy(next(row for row in DOCS.get(66540)['interactions'] if row['headScene'] == 11))
patrol['scenes'][0].update(role='select-event-item', requiredItem=2000771)
site = SimpleNamespace(ctx={'eobj': 2002329, 'eobjInstance': 4302067})
for selection in ([], [0], [2000766], [2000771, 1]):
    trial = sf.SceneRun(66540, patrol, 66540, T)
    trial.start()
    denied = trial.on_return(11, selection)
    check(not denied.rules and finishes(denied) == 1 and not plays(denied), 'QB63 reject selection %r' % selection)
for answer in (0, 1):
    trial = sf.SceneRun(66540, patrol, 66540, T)
    trial.start()
    selected = trial.on_return(11, [2000771])
    check(plays(selected) == [12] and not selected.rules, 'QB63 selection alone does not enter')
    decision = station_flow.rewrite_rules(site, trial.on_return(12, [answer]))
    check(finishes(decision) == 1 and len(decision.rules) == answer, 'QB63 prompt decision')
    if answer:
        check([(op['op'], op['questBattleId'], op.get('eventItem'), op['eobj'], op['instance']) for op in decision.rules]
              == [('battle-enter', 63, 2000771, 2002329, 4302067)], 'QB63 keep selected item on entry')

bd = json.load(open(os.path.join(LANE, 'quest-battles', '%d.json' % (itq['startsQuestBattle']['questBattleId'])), encoding='utf-8'))
qr = sf.QuestBattleRun(bd, qq, return_to={'territoryId': 141})
e = qr.enter()
check(e.travel and e.travel[0]['op'] == 'enter-quest-battle' and e.rules[0]['op'] == 'start' and qr.phase == 'ACTIVE', 'battle enter emits travel + start request')
check(not qr.enter().travel, 'second enter ignored')
w = qr.on_result('win')
check(w.rules and w.rules[0]['op'] == 'battle-result' and w.travel[0]['op'] == 'leave-quest-battle' and qr.phase == 'DONE', 'win -> result rule + leave')
qr2 = sf.QuestBattleRun(bd, qq)
qr2.enter()
l = qr2.on_result('lose')
check(not l.rules and l.travel and 'stays' in l.notes[0], 'lose -> leave only, quest stays')

# Incomplete, partial, or mismatched content cannot issue a duty transition or a win.
missing = json.load(open(os.path.join(LANE, 'quest-battles', '53.json'), encoding='utf-8'))
import copy
partial = copy.deepcopy(bd)
partial['adaptedProposal']['waves'][0]['members'].append('MISSING_LAYOUT_ROW')
for doc, qid in ((missing, missing['quest']['id']), (partial, qq), (bd, qq + 1)):
    denied = sf.QuestBattleRun(doc, qid)
    entry = denied.enter()
    check(denied.phase == 'IDLE' and not entry.travel and not entry.rules and entry.notes, 'incomplete or mismatched entry refused')
    result = denied.on_result('win')
    check(not result.travel and not result.rules, 'no simulated victory after refused entry')

# --- 7. Check close-once semantics on the shipped maps and every staged E27 alternative.
import glob
main_maps = sorted(glob.glob(os.path.join(LANE, 'quests', 'scenes', '[0-9]*.json')))
alternates = sorted(glob.glob(os.path.join(LANE, 'quests', 'e27-gap-data-*', 'scenes', '[0-9]*.json')))
check(len(main_maps) >= 521 and len(alternates) >= 6, 'missing scene fixtures')
n = attempts = negative = 0
for f in main_maps + alternates:
    with open(f, encoding='utf-8') as file:
        d = json.load(file)
    for m in d['interactions']:
        n += 1
        for params in ([1, 0, 0, 0], [0], []):
            r = sf.SceneRun(d['questId'], m, d['questId'], T)
            st = [r.start()]
            label = '%s seq %s scene %s answer %s' % (os.path.relpath(f, LANE), m['sequence'], r.cur, params)
            for _ in range(40):
                if r.done:
                    break
                current = r.cur
                role = r.by_scene[current]['role']
                action = r.on_return(current, params)
                st.append(action)
                if role in ('offer', 'item-hand-over', 'reward', 'quest-battle-prompt') and not params[:1] == [1]:
                    negative += 1
                    check(not action.rules, 'unexpected operation on decline ' + label)
                    if role == 'quest-battle-prompt':
                        check(not action.travel, 'declined battle must not request travel ' + label)
            check(r.done and starts(*st) == 1 and finishes(*st) == 1, 'did not close once ' + label)
            stale = r.on_return(m['headScene'], [1])
            check(not stale.rules and not stale.packets and not stale.travel, 'late return ' + label)
            attempts += 1
check(n > 1000 and negative > 0, 'walked %d interactions' % n)
print('scene maps', len(main_maps), 'alternatives', len(alternates), 'attempts', attempts, 'declines', negative)

# Verify each report trade independently against the scene document the front actually reads.
with open(os.path.join(LANE, 'quests', 'playable.json'), encoding='utf-8') as file:
    registered = json.load(file)['quests']
reports = []
for quest in registered:
    qid = quest['questId']
    for step in quest['steps']:
        if step['type'] != 'report':
            continue
        receiver = quest['receiver']['enpcBaseId']
        for trade in step.get('interactions', []):
            if trade.get('actorId') != receiver or not trade.get('handsOverItems'):
                continue
            reports.append(qid)
            mapped = DOCS.interaction(qid, 255, receiver)
            trade_scene, reward_scene = [p['scene'] for p in trade['playPlan']]
            for confirmed in (0, 1):
                r = sf.SceneRun(qid, mapped, qid, T, npc=receiver)
                opened = r.start()
                check(plays(opened) == [trade_scene], 'report first scene %d' % qid)
                ack = r.on_return(trade_scene, [confirmed])
                if not confirmed:
                    check(r.done and not ack.rules and not plays(ack), 'no reward after cancel %d' % qid)
                    continue
                check([m['op'] for m in ack.rules] == ['hand-over'] and plays(ack) == [reward_scene],
                      'one handover before reward %d' % qid)
                reward = r.on_return(reward_scene, [1, 0])
                check(r.done and [m['op'] for m in reward.rules] == ['complete'], 'reward confirmation %d' % qid)
check(len(set(reports)) == len(reports) == 32, 'report coverage %s' % reports)

# --- E19: guild dialogue 65719 (stepType guild-join-dialogue): [1] = join (E21 P4: boolean Yes; 7 was the call index) -> complete op (no reward); anything else -> finish, no rules
gj = DOCS.interaction(65719, 0, actor_id=1002279)
check(gj is not None and gj['stepType'] == sf.GUILD_JOIN_STEP and [p['scene'] for p in gj['playPlan']] == [0], 'guild-join interaction 65719 found')
for answer, want in (([1], True), ([1, 0], True), ([], False), ([0], False), ([7], False)):
    r = sf.SceneRun(65719, gj, 65719, T, npc=1002279)
    s0 = r.start()
    s1 = r.on_return(0, answer)
    joined = [x for x in s1.rules if x['op'] == 'complete']
    check(bool(joined) == want and r.outcome.get('guildJoined') == want and r.outcome.get('guildJoinRaw') == answer, 'guild join %s -> %s: %s' % (answer, want, s1.rules))
    check(not joined or joined[0] == {'type': 'quest-op', 'op': 'complete', 'questId': 65719, 'npc': 1002279, 'choice': 0}, 'complete op shape %s' % joined)
    check(not any(x['op'] in ('accept', 'talk') for x in s1.rules), 'no accept/talk op for the guild dialogue')
    check(r.done and starts(s0, s1) == 1 and finishes(s0, s1) == 1, 'guild dialogue closes once (%s)' % answer)

print('ok', OK, 'fail', FAIL, 'interactions walked', n)
sys.exit(1 if FAIL else 0)
