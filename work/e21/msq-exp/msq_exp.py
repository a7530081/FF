"""E21 owner target (b): total quest EXP of the 2.0 MSQ (route start -> 70058 超越幻想，究極武器) for one class, and the resulting level.
Quest EXP = floor(Quest.ExpFactor * ParamGrow[quest level].ScaledQuestXP * ParamGrow.QuestExpModifier / 100)
  ExpFactor: data/original-client/quests/msq-arr.json rewards.expFactor (TC Quest sheet, T1)
  ScaledQuestXP (col 6, = 45 + 5 L) and QuestExpModifier (col 14): TC ParamGrow (T1; names from EXDSchema ParamGrow.yml)
  Formula shape: community datamining (Garland Tools / SaintCoinach quest EXP: ExpFactor * QuestExpModifier * (45 + 5 L) / 100), INFERRED (not
  confirmed against an in-game number). Duty-clear EXP and required kills are counted separately (see output); rested/armoury bonuses off.
Run: work/original-client-study/venv/Scripts/python.exe -B work/e21/msq-exp/msq_exp.py
"""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'tools' / 'job_audit'))
from local_excel import read_sheet
pg = read_sheet(Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd'), 'ParamGrow', row_ids=set(range(1, 61)))
col = lambda r, o: int([pg.rows[r][c['name']] for c in pg.columns if c['offset'] == o][0])
to_next = {l: col(l, 0) for l in range(1, 61)}
scaled = {l: col(l, 24) for l in range(1, 61)}
qmod = {l: col(l, 38) for l in range(1, 61)}
d = json.load(open(ROOT / 'data/original-client/quests/msq-arr.json', encoding='utf-8'))
q = {x['questId']: x for x in d['quests']}
END = 70058
out = {}
for city, route in d['routes'].items():
    route = route[:route.index(END) + 1]
    total = 0; lvl, exp = 1, 0; per = []; missing = []
    for qid in route:
        x = q.get(qid)
        if x is None: missing.append(qid); continue
        L = max(1, x['level']); f = x['rewards'].get('expFactor') or 0
        gain = f * scaled[L] * qmod[L] // 100
        total += gain; exp += gain
        while lvl < 60 and exp >= to_next[lvl]:
            exp -= to_next[lvl]; lvl += 1
        per.append((qid, L, f, gain, lvl))
    behind = [p for p in per if p[4] < p[1]]
    out[city] = dict(quests=len(route), missing=missing, totalExp=total, endLevel=lvl, endExpIntoLevel=exp,
                     cumulativeTo50=sum(to_next[l] for l in range(1, 50)),
                     levelBehindQuest=[dict(quest=p[0], questLevel=p[1], playerLevel=p[4]) for p in behind][:12], behindCount=len(behind))
    print(city, 'quests', len(route), 'EXP', total, '-> level', lvl, '(+%d)' % exp, 'quests where the player is below the quest level after it:', len(behind))
json.dump(out, open(ROOT / 'work/e21/msq-exp/msq-exp.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# data/original-client/quests/quest-exp.json: the per-level ParamGrow columns the rules need for the original quest EXP (rule original-front-quest-exp-v1)
table = {'schema': 'original-client-quest-exp-v1', 'rule': 'original-front-quest-exp-v1',
         'formula': 'originalExp = floor(ExpFactor * ScaledQuestXP(Lq) * QuestExpModifier(Lq) / 100); rules EXP = round(originalExp * CareerToNext(Lp) / ExpToNext(Lp))',
         'tier': 'columns T1 (TC ParamGrow 0 ExpToNext, 6 ScaledQuestXP, 14 QuestExpModifier; names EXDSchema ParamGrow.yml); formula shape community datamining (INFERRED)',
         'levels': '1..60', 'expToNext': [to_next[l] for l in range(1, 61)], 'scaledQuestXp': [scaled[l] for l in range(1, 61)],
         'questExpModifier': [qmod[l] for l in range(1, 61)]}
json.dump(table, open(ROOT / 'data/original-client/quests/quest-exp.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
