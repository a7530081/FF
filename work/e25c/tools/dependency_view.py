"""E25-C step 6: 2.0 MSQ dependency view and the nine class/job chains Lv1-50, over a coverage file (default work/e25c/out/coverage-spawns.json).

MSQ: the three start-city routes of data/story/msq/chain.json (route order = the Quest sheet prerequisite chain, client-sheet), restricted to
the coverage quests; per quest level, prerequisites, duties / trials / quest battles and their status, the coverage status and blockers,
and the FIRST quest of each route a new character cannot do (status != playable).  Class: the quests of data/original-client/quests/
class-<X>.json Lv <= 50 in prerequisite order, with the skills each unlocks (data/jobs/generated/<abbr>/actions.json sheet.unlockQuest /
unlockLink, client-sheet), and the first non-playable quest.  Writes data/original-client/quests/dependency-e25c.json and
evidence/quests/dependency-e25c.md."""
import json, os, sys, glob, collections
ROOT = 'D:/Download/remake'
COV = sys.argv[1] if len(sys.argv) > 1 else ROOT + '/work/e25c/out/coverage-spawns.json'
cov = json.load(open(COV, encoding='utf-8'))
rows = {r['questId']: r for r in cov['quests']}
duties = {(d['kind'], d['id']): d for d in cov['duties']}
chain = json.load(open(ROOT + '/data/story/msq/chain.json', encoding='utf-8'))
ABBR = {'ACN-SMN-SCH': ['acn', 'smn', 'sch'], 'ARC-BRD': ['arc', 'brd'], 'CNJ-WHM': ['cnj', 'whm'], 'GLA-PLD': ['gla', 'pld'], 'LNC-DRG': ['lnc', 'drg'],
        'MRD-WAR': ['mrd', 'war'], 'PGL-MNK': ['pgl', 'mnk'], 'ROG-NIN': ['rog', 'nin'], 'THM-BLM': ['thm', 'blm']}
unlock = collections.defaultdict(list)
for f in glob.glob(ROOT + '/data/jobs/generated/*/actions.json'):
    abbr = os.path.basename(os.path.dirname(f))
    d = json.load(open(f, encoding='utf-8'))
    for a in (d if isinstance(d, list) else d.get('actions', [])):
        s = a.get('sheet') or {}
        for q in [s.get('unlockQuest'), s.get('unlockLink')]:
            if not q:
                continue
            if isinstance(q, int):
                unlock[q].append(dict(job=abbr, actionId=a['id'], name=a['name'], level=s.get('unlockLevel')))
            elif isinstance(q, dict) and (q.get('id') or q.get('questId')):
                unlock[q.get('id') or q.get('questId')].append(dict(job=abbr, actionId=a['id'], name=a['name'], level=s.get('unlockLevel')))


def entry(q):
    r = rows[q]
    need = r['requires']
    dd = [dict(kind='duty', id=c, **{k: (duties.get(('duty', c)) or {}).get(k) for k in ('name', 'level', 'status')}) for c in need['duties']] + \
         [dict(kind='quest-battle', id=b, **{k: (duties.get(('quest-battle', b)) or {}).get(k) for k in ('name', 'level', 'status')}) for b in need['questBattles']]
    return dict(questId=q, name=r['name'], level=r['level'], status=r['status'], blockedBy=r['blockedBy'], previous=need['previous'], previousJoin=need['previousJoin'],
                duties=dd, skillsUnlocked=sorted({(u['job'], u['actionId'], u['name']) for u in unlock.get(q, [])}))


out = dict(schema='e25c-dependency/1', generatedBy='work/e25c/tools/dependency_view.py', coverage=os.path.relpath(COV, ROOT).replace('\\', '/'),
           note='status per quest as in the coverage file (MEASURED-static data membership + front gate); "playable" is an engineering verdict, not a walk test',
           msq={}, classes={})
for route in ('uldah', 'gridania', 'limsa'):
    order = [q for q in chain['routes'][route] if q in rows and rows[q]['group'] == 'msq']
    es = [entry(q) for q in order]
    first = next((e for e in es if e['status'] != 'playable'), None)
    out['msq'][route] = dict(count=len(es), playableFromStart=next((i for i, e in enumerate(es) if e['status'] != 'playable'), len(es)), firstBlocker=first, quests=es)
for f in sorted(glob.glob(ROOT + '/data/original-client/quests/class-*.json')):
    key = os.path.basename(f)[6:-5]
    qs = [q['questId'] for q in json.load(open(f, encoding='utf-8'))['quests'] if q['questId'] in rows and (q.get('level') or 0) <= 50]
    seen, order = set(), []

    def visit(q):
        if q in seen or q not in qs:
            return
        seen.add(q)
        for p in rows[q]['requires']['previous']:
            visit(p)
        order.append(q)
    for q in sorted(qs, key=lambda x: (rows[x]['level'] or 0, x)):
        visit(q)
    es = [entry(q) for q in order]
    out['classes'][key] = dict(count=len(es), firstBlocker=next((e for e in es if e['status'] != 'playable'), None), quests=es)
tmp = ROOT + '/data/original-client/quests/dependency-e25c.json.tmp'
json.dump(out, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
os.replace(tmp, ROOT + '/data/original-client/quests/dependency-e25c.json')
with open(ROOT + '/evidence/quests/dependency-e25c.md', 'w', encoding='utf-8') as o:
    o.write('# 2.0 主線與職業任務的依賴檢視（E25-C，work/e25c/tools/dependency_view.py；資料 data/original-client/quests/dependency-e25c.json）\n\n')
    o.write('狀態取自 %s（MEASURED-static：資料完整度＋前端門檻；不是實機走過）。\n\n## 主線（三條起始城市路線）\n\n' % out['coverage'])
    for route, v in out['msq'].items():
        fb = v['firstBlocker']
        o.write('- %s：%d 個；從頭連續可玩 %d 個；新角色第一個卡點：%s\n' % (route, v['count'], v['playableFromStart'],
                ('%d %s Lv%s（%s；%s）' % (fb['questId'], fb['name'], fb['level'], fb['status'], '、'.join(fb['blockedBy']) or '—')) if fb else '無'))
    o.write('\n## 職業／特職 Lv1–50\n\n')
    for k, v in out['classes'].items():
        fb = v['firstBlocker']
        o.write('- %s：%d 個；第一個卡點：%s\n' % (k, v['count'], ('%d %s Lv%s（%s；%s）' % (fb['questId'], fb['name'], fb['level'], fb['status'], '、'.join(fb['blockedBy']) or '—')) if fb else '無'))
    for route, v in out['msq'].items():
        o.write('\n## 主線路線 %s（依序）\n\n| # | 任務 | 名稱 | Lv | 狀態 | 原因 | 副本／討伐戰／任務戰鬥 |\n|---|---|---|---|---|---|---|\n' % route)
        for i, e in enumerate(v['quests']):
            o.write('| %d | %d | %s | %s | %s | %s | %s |\n' % (i, e['questId'], e['name'], e['level'], e['status'], '; '.join(e['blockedBy']),
                    ', '.join('%s %s %s（%s）' % (d['kind'], d['id'], d.get('name') or '', d.get('status') or '') for d in e['duties'])))
    for k, v in out['classes'].items():
        o.write('\n## %s（依前置順序）\n\n| 任務 | 名稱 | Lv | 狀態 | 原因 | 解鎖技能 |\n|---|---|---|---|---|---|\n' % k)
        for e in v['quests']:
            o.write('| %d | %s | %s | %s | %s | %s |\n' % (e['questId'], e['name'], e['level'], e['status'], '; '.join(e['blockedBy']),
                    ', '.join('%s:%s' % (j, n) for j, _, n in e['skillsUnlocked'])))
print({r: (v['count'], v['playableFromStart'], v['firstBlocker'] and (v['firstBlocker']['questId'], v['firstBlocker']['name'], v['firstBlocker']['status'], v['firstBlocker']['blockedBy'])) for r, v in out['msq'].items()})
for k, v in out['classes'].items():
    print(k, v['count'], v['firstBlocker'] and (v['firstBlocker']['questId'], v['firstBlocker']['name'], v['firstBlocker']['level'], v['firstBlocker']['status'], v['firstBlocker']['blockedBy']))
