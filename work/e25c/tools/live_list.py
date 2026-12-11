"""E25-C R7 minimal live list: the scene measurements that unlock a quest by themselves.

Input: a coverage file (default work/e25c/out/coverage-final.json) and the installed scene maps.  A quest enters the list only when its ONLY
blocker is "scene-map: order-dp only" (so measuring its interactions makes it data-complete); per quest every completing interaction still
below rank 2 (order-dp / none) is listed with the current head scene and the E25-C candidate (rule F2 result, unpromoted).  Ranked: the first
blocker of a start-city route or class chain (dependency-e25c.json) first, then by level.  Writes work/e25c/out/live-scene-list.json and
work/e25c/live-scene-list.md.  Engineering list only: what to measure in the client, not a result."""
import json, sys
ROOT = 'D:/Download/remake/'
COV = sys.argv[1] if len(sys.argv) > 1 else ROOT + 'work/e25c/out/coverage-final.json'
cov = json.load(open(COV, encoding='utf-8'))
dep = json.load(open(ROOT + 'data/original-client/quests/dependency-e25c.json', encoding='utf-8'))
first = {v['firstBlocker']['questId'] for v in list(dep['msq'].values()) + list(dep['classes'].values()) if v.get('firstBlocker')}
RANK = {'structure': 4, 'join': 3, 'reference': 2, 'order-exact': 2}
out = []
for r in cov['quests']:
    if r['blockedBy'] != ['scene-map: order-dp only']:
        continue
    q = r['questId']
    d = json.load(open(ROOT + 'data/original-client/quests/scenes/%d.json' % q, encoding='utf-8'))
    its = []
    for i in d['interactions']:
        if not i.get('completesStep') or RANK.get(i.get('confidence'), 0) >= 2:
            continue
        a = i.get('actor') or i.get('eobj') or {}
        its.append(dict(sequence=i.get('sequence'), actorId=a.get('id'), actor=a.get('name'), define=a.get('define'), trigger=i.get('trigger'),
                        confidence=i.get('confidence'), headScene=i.get('headScene'), e25cCandidate=i.get('e25cCandidate')))
    out.append(dict(questId=q, name=r['name'], group=r['group'], level=r['level'], firstBlocker=q in first, measure=its))
out.sort(key=lambda x: (not x['firstBlocker'], x['level'] or 0, x['questId']))
json.dump(dict(schema='e25c-live-scene-list/1', coverage=COV.replace(ROOT, ''), quests=len(out), interactions=sum(len(x['measure']) for x in out), list=out),
          open(ROOT + 'work/e25c/out/live-scene-list.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
with open(ROOT + 'work/e25c/live-scene-list.md', 'w', encoding='utf-8') as o:
    o.write('# E25-C 最小實機量測清單（R7；work/e25c/tools/live_list.py）\n\n只列「唯一卡點是 order-dp」的任務：量完即資料完整。共 %d 個任務、%d 個互動。'
            '排序：路線／職業鏈的第一個卡點優先，其次依等級。headScene = 目前資料；candidate = E25-C 規則 F2 推算（INFERRED，未升級）。\n\n'
            '| 任務 | 名稱 | 組 | Lv | 首卡 | seq | NPC/EObj | 觸發 | 目前 | 候選 |\n|---|---|---|---|---|---|---|---|---|---|\n' % (len(out), sum(len(x['measure']) for x in out)))
    for x in out:
        for m in x['measure']:
            o.write('| %d | %s | %s | %s | %s | %s | %s %s | %s | %s | %s |\n' % (x['questId'], x['name'], x['group'], x['level'], '是' if x['firstBlocker'] else '',
                    m['sequence'], m['actorId'], m['actor'] or '', m['trigger'], m['headScene'], json.dumps(m['e25cCandidate'], ensure_ascii=False) if m['e25cCandidate'] is not None else ''))
print('quests', len(out), 'interactions', sum(len(x['measure']) for x in out), 'first blockers', [x['questId'] for x in out if x['firstBlocker']])
