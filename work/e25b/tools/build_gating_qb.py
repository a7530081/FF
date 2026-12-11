"""E25-B G3: the quest battles of the 22 skill-gating class/job quests (evidence/jobs/quest-lock-interim.json: questBattle true, quest level <= 50).
Joins, per quest: QuestBattle ids (records questBattles / step questBattleId / quest-battles index), the lane-scenes battle file
(data/original-client/quest-battles/<id>.json: QuestBattle sheet = client-sheet; layout = pack-reference; adapted waves = 改編) and the E24 binding
research (work/e24/research/qb/binding.json: name-bound-reference = Sapphire legacy layout same Level row/base/territory, INFERRED as placement
evidence; +runtime-observation = AkuTrack agrees). The coordinator has not decided whether the Sapphire legacy layout counts as binding for quest
battles (E24 §4); every enemy keeps its tier. Writes data/original-client/quest-battles/gating-class-quests.json and prints a summary."""
import json, os, collections
ROOT = 'D:/Download/remake'
QB = ROOT + '/data/original-client/quest-battles/'
interim = json.load(open(ROOT + '/evidence/jobs/quest-lock-interim.json', encoding='utf-8'))['quests']
records = json.load(open(ROOT + '/work/quest-data/cache/records.json', encoding='utf-8'))
index = json.load(open(QB + 'index.json', encoding='utf-8'))['battles']
binding = json.load(open(ROOT + '/work/e24/research/qb/binding.json', encoding='utf-8'))['battles']
bind_by_qb = {int(k): v for k, v in binding.items()}
out, summary = [], collections.Counter()
for g in interim:
    if not g.get('questBattle') or (g.get('questLevel') or 999) > 50:
        continue
    qid = g['questId']
    r = records.get(str(qid)) or {}
    ids = sorted({s.get('questBattleId') for s in r.get('steps', []) if s.get('questBattleId')} | {b['questBattleId'] for b in index if b['questId'] == qid})
    battles = []
    for bid in ids:
        path = QB + '%d.json' % bid
        if not os.path.exists(path):
            battles.append(dict(questBattleId=bid, status='blocked: no battle file')); continue
        d = json.load(open(path, encoding='utf-8'))
        bd = bind_by_qb.get(bid) or {}
        bind_enemy = {e['param']: e for e in bd.get('enemies', [])}
        ap = d.get('adaptedProposal') or {}
        used = [m for w in ap.get('waves', []) for m in w.get('members', [])] or [e['param'] for e in d['enemies']['layout']]
        enemies = []
        for e in d['enemies']['layout']:
            if e['param'] not in used:
                continue
            nc = e.get('nameCandidate') or {}
            be = bind_enemy.get(e['param']) or {}
            nid = be.get('bnpcNameId') or nc.get('bnpcNameId') or 0
            enemies.append(dict(param=e['param'], wave=e.get('wave'), bnpcBaseId=e.get('bnpcBaseId'), bnpcNameId=nid,
                                nameTC=be.get('tcName') or nc.get('displayNameTC'), position=e.get('position'), yaw=e.get('yaw'),
                                tier=be.get('bindingTier') or ('reference-candidate' if nid else 'unbound')))
        unbound = [x['param'] for x in enemies if not x['bnpcNameId']]
        entry = d.get('entry') or {}
        gaps = []
        if unbound: gaps.append('enemies without BNpcName: ' + ','.join(unbound))
        if not ap.get('waves'): gaps.append('no adapted wave plan')
        if entry.get('confidence') in (None, 'none'): gaps.append('entry scene not aligned (measurement)')
        elif entry.get('confidence') == 'order-dp': gaps.append('entry scene order-dp only (measurement)')
        if not bd: gaps.append('no E24 binding research (level > 30 or not covered)')
        elif bd.get('verdict') != 'bound-reference': gaps.append('binding verdict ' + str(bd.get('verdict')))
        status = 'rules-data-complete' if not unbound and ap.get('waves') else 'blocked'
        battles.append(dict(questBattleId=bid, file='data/original-client/quest-battles/%d.json' % bid, territoryTypeIds=d['territory'].get('territoryTypeIds'),
                            timeLimitMinutes=d['sheet'].get('timeLimit'), timeLimitUnit='minutes (INFERRED)', levelSync=d['sheet'].get('levelSync'),
                            waves=len(ap.get('waves', [])), enemies=enemies, allies=[dict(param=a['param'], bnpcBaseId=a.get('bnpcBaseId'),
                            bnpcNameId=(a.get('nameCandidate') or {}).get('bnpcNameId'), nameTC=(a.get('nameCandidate') or {}).get('displayNameTC')) for a in d['allies'].get('layout', [])],
                            winLose=d.get('winLose'), entry=dict(seq=entry.get('questSequence'), scenes=entry.get('scenes'), confidence=entry.get('confidence')),
                            bindingVerdict=bd.get('verdict'), status=status, gaps=gaps,
                            live='not wired: QB director 0x8006 (work/e25b/for-A.md R5)'))
        summary[status] += 1
    out.append(dict(questId=qid, name=g['questName'], questLevel=g['questLevel'], jobs=g['jobs'], abilities=g['abilities'], steps=g['steps'],
                    unsupportedSteps=g['unsupportedSteps'], questBattles=battles))
doc = dict(schema='e25b-gating-quest-battles/1', generatedBy='work/e25b/tools/build_gating_qb.py',
           labels=dict(sheet='client-sheet (QuestBattle: time limit, level sync, territory)', layout='pack-reference (Level rows)',
                       names='BNpcName ids from the Sapphire legacy layout / reference candidate; display names read from the TC BNpcName sheet',
                       waves='改編 adaptedProposal (next wave after the previous one is down; boss last)', winLose='改編 (player KO or time limit = lose; quest stays)'),
           rules='src/Reimagined.Runs/QuestBattles.cs (QuestBattleDef / QuestBattleRun) + QuestRules.BattleResult; Quests.Checks e25b_quest_battle_*',
           quests=out)
json.dump(doc, open(QB + 'gating-class-quests.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(len(out), 'gating quests;', dict(summary))
for q in out:
    print(q['questId'], q['questLevel'], ','.join(q['jobs']), [(b['questBattleId'], b.get('status'), len(b.get('gaps', []))) for b in q['questBattles']])
