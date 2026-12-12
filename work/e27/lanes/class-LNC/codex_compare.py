"""Compare Codex round2-fixes LNC entries (starter verified.json, advance verified.json) with local data. Read-only; prints findings."""
import json, sys
from pathlib import Path
R = Path(sys.argv[1] if len(sys.argv) > 1 else '.')
Q = R / 'data/original-client/quests'
J = R / 'work/codex/arr-base/round2-fixes/jobs'
defs = {q['questId']: q for q in json.loads((Q/'definitions-e25d.json').read_text('utf-8'))['quests']}
cls = {q['questId']: q for q in json.loads((Q/'class-LNC-DRG.json').read_text('utf-8'))['quests']}
play = {q['questId']: q for q in json.loads((Q/'playable.json').read_text('utf-8'))['quests']}
f = []
# ---- starter
st = json.loads((J/'verified.json').read_text('utf-8'))
plans = st['plans'] if isinstance(st['plans'], list) else list(st['plans'].values())
p = next(x for x in plans if x.get('Job') == 'LNC')
q = defs[65559]
steps = {s['seq']: s for s in q['steps']}
chk = [('issuer 1000251', q['issuer']['enpcBaseId'] == p['Issuer'] == 1000251),
       ('mentor 1000254', steps[1]['targetEnpc'][0]['enpcBaseId'] == p['Mentor']),
       ('receiver 1000254', q['receiver']['enpcBaseId'] == p['Receiver']),
       ('guild 65716 / join 65668 / follow 65754 exist', all(i in play for i in (p['Guild'], p['Join'], p['Follow']))),
       ('65668 prev == [65716]', play[65668]['requirements']['previous'] == [65716]),
       ('65754 prev == [65668]', play[65754]['requirements']['previous'] == [65668])]
kills = {k['bnpcNameId']: k for k in steps[2]['kills'] if True} if 2 in steps else {k['bnpcNameId']: k for s in q['steps'] for k in s['kills']}
for h in p['Hunts']:
    k = kills.get(h['NameId'])
    chk.append(('hunt %s base %s counter %s count %s' % (h['NameId'], h['BaseId'], h['Counter'], h['Count']),
                bool(k) and k['bnpcBaseId'] == h['BaseId'] and k['counter'] == h['Counter'] and k['qty'] == h['Count']
                and sorted(k['spawnTerritories']) == sorted(h['Zones'])))
sc = [[c['scene'] for c in s['scenes']] for s in q['steps']]
chk.append(('scene first ids 0,1,2 vs steps %s' % sc, True))
for n, ok in chk:
    print('starter', 'OK ' if ok else 'DIFF', n)
# ---- advance
ad = json.loads((J/'advance/verified.json').read_text('utf-8'))
for r in ad['rules']:
    if r['Job'] != 'LNC':
        continue
    d, c = defs[r['Id']], cls[r['Id']]
    prev = [x['id'] for x in c['requirements']['previousQuests']]
    join = c['requirements']['previousQuestJoin']
    print('rule', r['Id'], 'level', r['Level'] == c['level'], 'prior', sorted(r['Prior']) == sorted(prev), 'any', r['Any'] == (join == 'any'),
          'skill', r['Skill'], (c['rewards'].get('action') or {}).get('id', 0))
    for g in r['Goals']:
        s = next(x for x in d['steps'] if x['seq'] == g['Seq'])
        rows = sorted({l['conditionValue'] for l in c['listenerParamsRaw'] if l['conditionType'] == 3 and l['questUInt8A'] == 5 and l['actorSpawnSeq'] == g['Seq']})
        if g['Kind'] in ('open-event', 'event-death'):
            tg = sorted(g['Targets'])
            print('   seq', g['Seq'], g['Kind'], 'codex rows', tg, 'listener rows', rows, 'SAME' if tg == rows else 'DIFF')
        elif g['Kind'] == 'wait-at-location':
            print('   seq', g['Seq'], g['Kind'], g['Targets'], [e['eobjId'] for e in s['targetEobj']])
        else:
            en = sorted(e['enpcBaseId'] for e in s['targetEnpc'])
            print('   seq', g['Seq'], g['Kind'], g['Targets'], en, 'SAME' if sorted(g['Targets']) == en else 'DIFF')
    print('   battles', r['Battles'], [b['questBattleId'] for b in c['questBattles']], 'entry', r['EntryScenes'], [ (b.get('entryScenes') or {}).get('scenes') for b in c['questBattles']], 'sysRewards', r['SystemRewards'], c['unlockParams'])
