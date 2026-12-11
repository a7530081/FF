"""E25-C step 2: kill bindings for the 2.0 MSQ + class/job Lv1-50 quests (scope = coverage-arr quests). Offline, re-runnable.

For every kill listener of a quest step (work/quest-data/cache/records.json steps[].kill[]):
  name   BNpcBase -> BNpcName, never guessed:
           L1 client-lua-static  GetBattleNpcNameId hook: `p2:GetLayoutId() == ENEMYk -> BNPCNAMEm` (the client's own name override)
           L2 legacy layout      data/original-client/spawns/<territory>.json ambient groups with the same BNpcBase in the step territory
                                 (Sapphire 3.3 layout export, tier legacy_layout_candidate; the tier the existing spawn files already use)
           L3 pack reference     records bnpcNameCandidates (enemy-bindings pack) in the same territory
         bound only when the union of the sources gives exactly one BNpcName (L1 alone decides when present); several -> unresolved with
         the candidates; none -> unresolved.  Display name = TC BNpcName sheet column 0, verbatim.
  count  kill ToDo counter: IsAcceptEvent guard `N <= p1:GetQuestUI8xx(...)` on the event of that enemy (ENEMYk = the kill's BNpcBase or
         its layout Level row) -> var UI8xx, max N (client-lua-static).  ToDo 255 kills are event enemies (ambush / escort spawns, no ToDo
         counter): listed with their spawn Level row and the step's own completion, never given a counter.
Writes data/original-client/quests/kill-bindings.json (atomic) and work/e25c/out/kill-bindings-report.json."""
import json, os, re, sys, glob, collections
ROOT = 'D:/Download/remake'
sys.path.insert(0, ROOT + '/tools/job_audit'); sys.path.insert(0, ROOT + '/work/e25c/tools')
from local_excel import read_sheet  # noqa: E402
from pathlib import Path  # noqa: E402
import ev_order as E  # noqa: E402

TABLES = Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
records = json.load(open(ROOT + '/work/quest-data/cache/records.json', encoding='utf-8'))
cov = json.load(open(ROOT + '/work/e25c/out/coverage-base.json', encoding='utf-8'))
scope = {r['questId']: r for r in cov['quests']}
names = read_sheet(TABLES, 'BNpcName', source_columns={0})


def tc(n):
    return (names.rows.get(n) or {}).get('Column0')


spawn = collections.defaultdict(lambda: collections.defaultdict(set))   # territory -> base -> {name ids}
for f in glob.glob(ROOT + '/data/original-client/spawns/*.json'):
    t = os.path.basename(f)[:-5]
    if not t.isdigit():
        continue
    for g in json.load(open(f, encoding='utf-8')).get('ambient', []):
        b = g['bnpcBase']['value'] if isinstance(g['bnpcBase'], dict) else g['bnpcBase']
        n = g['bnpcName']['id']; n = n['value'] if isinstance(n, dict) else n
        spawn[int(t)][int(b)].add((int(n), g.get('groupKey')))


def lua(q):
    p = ROOT + '/data/story/scenes/%d.json' % q
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else None


def territories(st, k):
    t = set()
    if (k.get('layoutLevelRowDetail') or {}).get('territoryId'):
        t.add(k['layoutLevelRowDetail']['territoryId'])
    for td in st.get('todos', []):
        for a in td.get('areaLevelRows') or []:
            if a.get('territoryId'):
                t.add(a['territoryId'])
    if not t:
        for a in st.get('actors', []):
            if a.get('territoryId'):
                t.add(a['territoryId'])
    return t


GUARD = re.compile(r'^(\d+) <= p1:GetQuest(UI8[A-F][LH])\(p0:GetQuestId\(\)\)$')
bindings, counters, report = [], [], collections.Counter()
rows = []
for q in sorted(scope):
    r = records.get(str(q))
    d = lua(q)
    if not r:
        continue
    vals = {k: v.get('value') for k, v in (d or {}).get('defines', {}).items() if 'value' in v}
    enemy_defs = {v: k for k, v in vals.items() if re.match(r'ENEMY\d+$', k)}
    # L1: GetBattleNpcNameId
    l1 = {}
    for s in ((d or {}).get('hooks', {}).get('GetBattleNpcNameId') or {}).get('steps', []):
        m = re.search(r'p2:GetLayoutId\(\) == (ENEMY\d+)$', s.get('condition') or '')
        a = (s.get('args') or [None])[0]
        if m and isinstance(a, dict) and a.get('define') in vals:
            l1[vals.get(m.group(1))] = vals[a['define']]
    # counters from IsAcceptEvent guards
    guards = {}
    for e in (E.entries(d) or []) if d else []:
        for tg in e['targets']:
            for g in e['guards']:
                m = GUARD.match(g)
                if m and tg.startswith('ENEMY'):
                    guards[(255 if e['seq'] == 'SEQ_FINISH' else int(e['seq'][4:]) if (e['seq'] or '')[4:].isdigit() else e['seq'], tg)] = (m.group(2), int(m.group(1)))
    for st in r['steps']:
        seq = st.get('seq')
        for k in st.get('kill') or []:
            base, lrow = k.get('bnpcBaseId'), k.get('layoutLevelRow')
            edef = enemy_defs.get(lrow) or enemy_defs.get(base)
            row = dict(questId=q, name=r['name'], group=scope[q]['group'], seq=seq, todoIndex=k.get('todoIndex'), bnpcBaseId=base, layoutLevelRow=lrow, enemyDefine=edef)
            # ---- name
            if not k.get('bnpcNameId'):
                ts = territories(st, k)
                c = {}
                if lrow in l1 or base in l1:
                    n = l1.get(lrow, l1.get(base))
                    c[n] = ['client-lua-static GetBattleNpcNameId (%s -> BNPCNAME %d)' % (edef, n)]
                    decided = 'lua'
                else:
                    decided = None
                    for t in ts:
                        for n, key in spawn.get(t, {}).get(base, ()):
                            c.setdefault(n, []).append('legacy layout spawn group %s (data/original-client/spawns/%d.json, tier legacy_layout_candidate)' % (key, t))
                    for cand in k.get('bnpcNameCandidates') or []:
                        if not ts or cand.get('territoryId') in ts or cand.get('territoryId') is None:
                            c.setdefault(cand['bnpcNameId'], []).append('pack-reference candidate (records bnpcNameCandidates, territory %s)' % cand.get('territoryId'))
                c = {n: v for n, v in c.items() if tc(n)}
                if len(c) == 1:
                    n, ev = next(iter(c.items()))
                    bindings.append(dict(questId=q, seq=seq, bnpcBaseId=base, layoutLevelRow=lrow, bnpcNameId=n, name=tc(n), territories=sorted(ts),
                                         evidence='; '.join(ev), tier='client-lua-static' if decided == 'lua' else 'reference (legacy layout / pack)'))
                    row['name_result'] = 'bound'; report['name:bound:' + ('lua' if decided else 'reference')] += 1
                elif len(c) > 1:
                    row['name_result'] = 'several'; row['candidates'] = [dict(bnpcNameId=n, name=tc(n), evidence=v) for n, v in sorted(c.items())]
                    report['name:several'] += 1
                else:
                    row['name_result'] = 'none'; row['territories'] = sorted(ts); report['name:none'] += 1
            # ---- counter
            ti = k.get('todoIndex')
            td = next((t for t in st.get('todos', []) if t['todoIndex'] == ti), None)
            var = (td or {}).get('luaCounter', {}) or {}
            if ti == 255:
                row['counter_result'] = 'event-enemy (ToDo 255: no counter)'; report['counter:event-enemy'] += 1
                counters.append(dict(questId=q, seq=seq, todoIndex=255, bnpcBaseId=base, layoutLevelRow=lrow, var=None, kind='event-enemy',
                                     spawn=k.get('layoutLevelRowDetail'), stepTodos=[dict(index=t['todoIndex'], text=t['text'], qty=t['qty']) for t in st.get('todos', [])],
                                     evidence='client-sheet listener row (todo 255, conditionType %s); Level row %s' % ([x.get('conditionType') for x in k.get('rawListenerRows') or []], lrow)))
            elif var.get('var') and re.match(r'UI8[A-F][LH]$', var['var']):
                report['counter:ui8-already'] += 1
            else:
                g = guards.get((seq, edef))
                if g:
                    counters.append(dict(questId=q, seq=seq, todoIndex=ti, bnpcBaseId=base, var=g[0], max=g[1], kind='kill-counter',
                                         evidence='client-lua-static IsAcceptEvent guard %d <= GetQuest%s on %s' % (g[1], g[0], edef)))
                    row['counter_result'] = 'ui8 from IsAcceptEvent guard'; report['counter:from-guard'] += 1
                else:
                    row['counter_result'] = 'none'; report['counter:none'] += 1
            rows.append(row)
doc = dict(schema='e25c-kill-bindings/1', generatedBy='work/e25c/tools/kill_bindings.py',
           rules='name: unique BNpcName over GetBattleNpcNameId (client-lua-static, decides alone) or legacy layout spawn groups + pack candidates in the step territory; '
                 'several -> unresolved (report). counter: IsAcceptEvent guard N <= GetQuestUI8xx on the ENEMY event. ToDo 255 = event enemies, no counter.',
           bindings=bindings, counters=counters)
tmp = ROOT + '/data/original-client/quests/kill-bindings.json.tmp'
json.dump(doc, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
os.replace(tmp, ROOT + '/data/original-client/quests/kill-bindings.json')
os.makedirs(ROOT + '/work/e25c/out', exist_ok=True)
json.dump(dict(counts=dict(report), rows=rows), open(ROOT + '/work/e25c/out/kill-bindings-report.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(dict(report), 'bindings', len(bindings), 'counters', len(counters))
