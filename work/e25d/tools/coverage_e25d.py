"""E25-D task 4: coverage before -> after.  Inputs: data/original-client/quests/coverage-arr-e25c.json (before, as E25-C installed it) and
work/e25d/out/coverage-raw.json (after: work/e25c/tools/quest_coverage_e25c.py run on the E25-D generator output, see run_e25d.sh).
Writes data/original-client/quests/coverage-arr-e25d.json (the after table + an `e25d` comparison block) and evidence/quests/coverage-arr-e25d.md.
Atomic writes.  Labels: MEASURED-static (data gates); nothing here was played in the client."""
import json, os, collections
ROOT = 'D:/Download/remake'
Q = ROOT + '/data/original-client/quests/'
before = json.load(open(Q + 'coverage-arr-e25c.json', encoding='utf-8'))
after = json.load(open(ROOT + '/work/e25d/out/coverage-raw.json', encoding='utf-8'))
kb = json.load(open(Q + 'kill-bindings-e25d.json', encoding='utf-8'))
dr = json.load(open(Q + 'data-ready-e25d.json', encoding='utf-8'))


def part(r):
    return 'msq' if r['group'] == 'msq' else 'class'


def klass(status):
    return 'playable' if status == 'playable' else 'listed-held' if status.startswith('listed-held') else 'data-ready' if status.startswith('data-ready') else 'blocked'


cmp = {}
for p in ('msq', 'class'):
    b = [r for r in before['quests'] if part(r) == p]
    a = [r for r in after['quests'] if part(r) == p]
    cb = collections.Counter(klass(r['status']) for r in b)
    ca = collections.Counter(klass(r['status']) for r in a)
    bb = collections.Counter(x for r in b for x in r['blockedBy'])
    ba = collections.Counter(x for r in a for x in r['blockedBy'])
    cmp[p] = dict(status={k: [cb.get(k, 0), ca.get(k, 0)] for k in ('playable', 'listed-held', 'data-ready', 'blocked')},
                  blockers={k: [bb.get(k, 0), ba.get(k, 0)] for k in sorted(set(bb) | set(ba), key=lambda k: -max(bb.get(k, 0), ba.get(k, 0)))},
                  eventEnemiesDataReady=[sum(1 for r in b if r['status'].startswith('data-ready') and 'event-enemies' in r['status']),
                                         sum(1 for r in a if r['status'].startswith('data-ready') and 'event-enemies' in r['status'])])
bs = {r['questId']: r['status'] for r in before['quests']}
moved = [dict(questId=r['questId'], name=r['name'], group=r['group'], before=bs.get(r['questId']), after=r['status']) for r in after['quests'] if bs.get(r['questId']) != r['status']]
# first non-playable quest of each class chain (class-*.json order = prerequisite order as E25-C used) and of each MSQ route
chain = json.load(open(ROOT + '/data/story/msq/chain.json', encoding='utf-8'))
rows = {r['questId']: r for r in after['quests']}
first = {}
for rk in ('uldah', 'gridania', 'limsa'):
    for q in chain['routes'][rk]:
        r = rows.get(q)
        if r and r['status'] != 'playable':
            first['msq:' + rk] = dict(questId=q, name=r['name'], status=r['status'], blockedBy=r['blockedBy']); break
for r in sorted(after['quests'], key=lambda r: (r['level'] or 0, r['questId'])):
    if r['group'].startswith('class:') and r['group'] not in first and r['status'] != 'playable' and (r['level'] or 0) >= 5:
        first[r['group']] = dict(questId=r['questId'], name=r['name'], level=r['level'], status=r['status'], blockedBy=r['blockedBy'])
doc = dict(after, schema='e25d-quest-coverage-arr/1', generatedBy='work/e25d/tools/coverage_e25d.py over work/e25c/tools/quest_coverage_e25c.py (E25-D generator output)',
           e25d=dict(compare=cmp, moved=moved, firstNonPlayable=first, bindingsAdded=len(kb['bindings']),
                     bindingTiers=collections.Counter(b['tier'].split(' (')[0] for b in kb['bindings']),
                     dataReady=dict(count=dr['count'], eventEnemies=sum(1 for q in dr['quests'] if 'event-enemies' in q['waitsForFront']))))
with open(Q + 'coverage-arr-e25d.json.tmp', 'w', encoding='utf-8') as f:
    json.dump(doc, f, ensure_ascii=False, indent=1)
os.replace(Q + 'coverage-arr-e25d.json.tmp', Q + 'coverage-arr-e25d.json')
L = ['# 2.0 任務覆蓋表 E25-D（before＝coverage-arr-e25c.json，after＝本批）', '',
     '標籤：MEASURED-static（資料門檻與前端能力的靜態判定）。沒有任何任務在用戶端實際玩過。產生：work/e25d/tools/run_e25d.sh。', '']
for p, lab in (('msq', '2.0 主線'), ('class', '職業／特職 Lv1–50')):
    c = cmp[p]
    L += ['## %s' % lab, '', '| 狀態 | E25-C | E25-D |', '|---|---|---|']
    L += ['| %s | %d | %d |' % (k, v[0], v[1]) for k, v in c['status'].items()]
    L += ['| 其中 data-ready 需要 event-enemies | %d | %d |' % tuple(c['eventEnemiesDataReady']), '', '| 卡點（一個任務可有多個） | E25-C | E25-D |', '|---|---|---|']
    L += ['| %s | %d | %d |' % (k, v[0], v[1]) for k, v in c['blockers'].items()]
    L += ['']
L += ['## 狀態改變的任務（%d）' % len(moved), '', '| 任務 | 名稱 | 組 | E25-C | E25-D |', '|---|---|---|---|---|']
L += ['| %d | %s | %s | %s | %s |' % (m['questId'], m['name'], m['group'], m['before'], m['after']) for m in moved]
L += ['', '## 各路線第一個不能玩的任務（E25-D）', '', '| 路線 | 任務 | 名稱 | 狀態 | 原因 |', '|---|---|---|---|---|']
L += ['| %s | %d | %s | %s | %s |' % (k, v['questId'], v['name'], v['status'], '; '.join(v['blockedBy'])) for k, v in sorted(first.items())]
L += ['', '## 完整表（quest_coverage_e25c.py 的輸出）', '']
L += open(ROOT + '/work/e25d/out/coverage-raw.md', encoding='utf-8').read().split('\n')[2:]
os.makedirs(ROOT + '/evidence/quests', exist_ok=True)
with open(ROOT + '/evidence/quests/coverage-arr-e25d.md.tmp', 'w', encoding='utf-8') as f:
    f.write('\n'.join(L))
os.replace(ROOT + '/evidence/quests/coverage-arr-e25d.md.tmp', ROOT + '/evidence/quests/coverage-arr-e25d.md')
print(json.dumps(cmp, ensure_ascii=False))
print('moved', len(moved))
print(json.dumps(first, ensure_ascii=False))
