"""Checker + offline replay for e27-hw-currents (engineering only; no client, no server).
REPO_ROOT=<repo> python -I -B -X utf8 check_hw_currents.py"""
import json, os, re, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_hw_currents as b
ROOT = b.ROOT
t = json.load(open(HERE / 'hw-currents.json', encoding='utf8'))
fails = []; n = 0
def chk(name, ok):
    global n
    n += 1
    if not ok: fails.append(name)
J = lambda p: json.load(open(ROOT / p, encoding='utf8'))

chk('table equals a fresh build from the local sheets', t == json.loads(json.dumps(b.build(), ensure_ascii=False)))
Z = t['zones']
chk('six HW zones 397-402 in set order 1..6', [(z['compFlgSet'], z['territory']) for z in Z] == [(i + 1, 397 + i) for i in range(6)])
chk('30 quest currents, 20 field currents', sum(z['questCurrents'] for z in Z) == 30 and sum(z['fieldCurrents'] for z in Z) == 20)
chk('every zone 5 quest currents; 402 has 0 field currents, the others 4', all(z['questCurrents'] == 5 for z in Z) and [z['fieldCurrents'] for z in Z] == [4, 4, 4, 4, 4, 0])
slots = [s for z in Z for s in z['slots']]
chk('current ids unique', len({s['current'] for s in slots}) == len(slots) == 50)
qs = [s['quest'] for s in slots if s['kind'] == 'quest']
chk('quest ids unique and all Quest.Expansion == 1', len(set(qs)) == 30 and all(s['questExpansion'] == 1 for s in slots if s['kind'] == 'quest'))
chk('each zone first slot is a genre-3 main scenario quest', all(z['slots'][0]['questGenre'] == 3 for z in Z))
for s in slots:
    if s['kind'] == 'field':
        chk('field %d: one EObj, named 風脈泉, one Level row in the whole sheet, type 45' % s['current'],
            len(s['eobj']) == 1 and s['eobjName'] == ['風脈泉'] and s['levelRowsAnyZone'] == [1] and len(s['placements']) == 1 and s['placements'][0]['type'] == 45)
# existing project data agrees (travel/flight.json compFlgSets, flight-e17.json sets)
fj = {c['compFlgSetRow']: c for c in J('data/original-client/travel/flight.json')['compFlgSets']}
for z in Z:
    c = fj[z['compFlgSet']]
    chk('travel/flight.json set %d same territory/current/quest' % z['compFlgSet'],
        c['territory'] == z['territory'] and [(x['aetherCurrentRow'], x['quest']) for x in c['currents']] == [(s['current'], s.get('quest', 0)) for s in z['slots']])
fe = J('data/original-client/travel/flight-e17.json')
for z in Z:
    e = fe['sets'][str(z['compFlgSet'])]
    chk('flight-e17.json set %d same owner/currents' % z['compFlgSet'], e['owner'] == z['territory'] and e['currents'] == [s['current'] for s in z['slots']] and e['territories'] == [z['territory']])
chk('flight-e17 milestones only set 19 (no HW milestone exists today)', set(fe['milestones']) == {'19'})
# ARR group 19 recorded facts
a = t['arrGroup19']
chn = {q['id'] for q in J('data/story/msq/chain.json')['quests']}
chk('set 19 zone-gate quest 70058 is in the MSQ chain, mount-gate quest 66060 is not', a['currentQuest'] == 70058 and 70058 in chn and a['mountFlyingConditionRow2Quest'] == 66060 and 66060 not in chn)
chk('70058 and 66060 share the displayed name', a['currentQuestInfo']['name'] == a['mountQuestInfo']['name'] == '超越幻想，究極武器')
chk('17 territories name set 19 and equal flight-e17 set 19', a['territoriesWithBackColumn19'] == fe['sets']['19']['territories'] and len(a['territoriesWithBackColumn19']) == 17)
# ownership
own = {o['quest']: o for o in t['questOwnership']}
chk('ownership covers the 30 quest currents', set(own) == set(qs))
chk('10 MSQ quests in chain and each named by an x-hw lane; 20 side quests in no chain and no lane', sum(o['inMsqChain'] for o in own.values()) == 10 and sum(o['definedByAnyLane'] for o in own.values()) == 10
    and all(o['definedByAnyLane'] == o['inMsqChain'] for o in own.values()) and all(o['decodedScript'] for o in own.values()))
chk('none of the 30 is in playable.json today', not any(o['inPlayableJson'] for o in own.values()))
# Codex native.json = CLUE, compared only if present
cn = ROOT / 'work/codex/expansion-handoff/flight-currents/native.json'
if cn.exists():
    cz = {z['zone']: z for z in json.load(open(cn, encoding='utf8'))['zones']}
    for z in Z:
        c = cz.get(z['territory'])
        if c is None: chk('codex clue has zone %d' % z['territory'], False); continue
        chk('codex clue agrees on zone %d currents/quests' % z['territory'], [(x['current'], x.get('quest', 0)) for x in c['currents']] == [(s['current'], s.get('quest', 0)) for s in z['slots']] if 'currents' in c else True)
# offline replay of the proposed rule (a model of the data, not of the client): zone opens iff every slot of its set is done
def opens(zone, done_q, att):
    return all((s['quest'] in done_q) if s['kind'] == 'quest' else (s['current'] in att) for s in zone['slots'])
allq = set(qs); allf = {s['current'] for s in slots if s['kind'] == 'field'}
chk('replay: everything done -> all 6 open', all(opens(z, allq, allf) for z in Z))
chk('replay: nothing done -> none open', not any(opens(z, set(), set()) for z in Z))
for z in Z:
    for s in z['slots']:
        q = allq - {s.get('quest')}; f = allf - {s['current']}
        chk('replay: only missing %d -> zone %d closed, others open' % (s['current'], z['territory']),
            not opens(z, q, f) and all(opens(o, q, f) for o in Z if o is not z))
chk('replay: 402 opens with its 5 MSQ quests and no field current', opens(Z[5], {s['quest'] for s in Z[5]['slots'] if s['kind'] == 'quest'}, set()))
chk('replay: field currents or quests of other zones never count', not opens(Z[0], allq - {s['quest'] for s in Z[0]['slots'] if s['kind'] == 'quest'}, allf))
print(('FAIL ' + '; '.join(fails)) if fails else 'OK %d checks' % n)
sys.exit(1 if fails else 0)
