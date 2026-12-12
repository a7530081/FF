"""gap-order-5 build script: selects the slice, runs solve_order.py, writes the new data files into --out (never into the repo).
Usage: build_lane.py --out <dir>   (dir receives data/original-client/quests/e27-gap-order-5/...)"""
import sys, os, json, re, copy, glob, collections, subprocess, argparse
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import solve_order as S
ROOT = S.ROOT
SEO, SM = S.SEO, S.SM
import build_scenes as BS   # work/lane-scenes (read-only import)

LANE = 'gap-order-5'
FOLDER = 'data/original-client/quests/e27-gap-order-5'
ap = argparse.ArgumentParser(); ap.add_argument('--out', required=True); a = ap.parse_args()

# ---- slice -------------------------------------------------------------------------------------------------------
st = json.load(open(ROOT + '/work/codex/arr-base/quest-status.json', encoding='utf-8'))
grp = sorted([e for e in st if 'order-dp' in (e.get('reason') or '') or 'order alone' in (e.get('reason') or '')], key=lambda e: e['id'])
sl = [e for i, e in enumerate(grp) if i % 6 == 4]
# ---- covered by other lanes (definition file <id>.json in a lane patch) --------------------------------------------
cov = {}
for pf in glob.glob(ROOT + '/work/e27/lanes/*/*.patch'):
    lane = pf.replace('\\', '/').split('/lanes/')[1].split('/')[0]
    if lane == LANE:
        continue
    for ln in open(pf, encoding='utf-8', errors='replace'):
        m = re.match(r'diff --git a/data/original-client/quests/(e27-[^/ ]+)/(\d+)\.json ', ln)
        if m:
            cov.setdefault(int(m.group(2)), set()).add(lane + ':' + m.group(1))
defs = {d['questId']: d for d in json.load(open(ROOT + '/data/original-client/quests/definitions-e25d.json', encoding='utf-8'))['quests']}
out_dir = os.path.join(a.out, FOLDER); os.makedirs(os.path.join(out_dir, 'scenes'), exist_ok=True)
SYSFIRST = lambda t: t


def scene_text(lua, n):
    sc = next((s for s in lua['scenes'] if s['scene'] == n), None)
    if not sc:
        return None
    ln = [s['text'].replace('\n', ' ') for s in sc['steps'] if s.get('text')]
    meth = sorted({s['method'] for s in sc['steps'] if s['kind'] not in ('talk', 'turn', 'animation', 'wait', 'return')})
    return dict(firstLine=(ln[0][:40] if ln else None), lines=len(ln), methods=meth[:6], nsteps=len(sc['steps']))


register = dict(schema='e27-gap-order-5/1', lane=LANE,
                selection='quest-status.json entries whose reason contains order-dp / "order alone", sorted by id, index %% 6 == 4 (%d of %d)' % (len(sl), len(grp)),
                note='INFERRED scene pins from static constraints (solve_order.py); nothing here was run in the client. A pinned row is still confirmable only live. Quests stay closed for every gate other than order-dp.',
                quests=[], covered=[], blocked=[])
for e in sl:
    q = e['id']
    if q in cov:
        register['covered'].append(dict(questId=q, name=e['name'], by=sorted(cov[q])))
        continue
    Q = S.load_quest(q)
    r = S.solve(Q)
    r4 = S.solve(Q, k4=False) if r['status'] == 'ok' and r['solutionsStrict'] == 0 else None
    other = [x for x in re.split(r'；', e['reason']) if 'order-dp' not in x and 'order alone' not in x]
    rows = []
    for n, it in enumerate(Q.map['interactions']):
        if it['confidence'] != 'order-dp':
            continue
        k = Q.key(it); ev = Q.ev_pos.get(k)
        row = dict(sequence=it['sequence'], actorId=it['actor']['id'], define=k[1], name=it['actor'].get('name'), trigger=it['trigger'],
                   currentHead=it['headScene'], interactionIndex=n)
        if ev is None:
            row.update(result='OPEN', why='interaction is not in the IsAcceptEvent / listener event table', candidates=None)
        elif r['status'] != 'ok':
            row.update(result='OPEN', why=r['status'], candidates=None)
        elif r['capHit']:
            row.update(result='OPEN', why='search budget exceeded (long run of content-free handlers)', candidates=r['candStrict'].get(ev))
        elif r['solutionsStrict'] == 0:
            c4 = r4['candStrict'].get(ev) if r4 and r4['solutionsStrict'] else None
            row.update(result='OPEN', why='no assignment satisfies K1-K4' + ('; with K4 off the candidates are %s' % c4 if c4 else ''), candidates=c4)
        else:
            cs, cp = r['candStrict'].get(ev), r['candParsimony'].get(ev)
            if ev in r['pinStrict']:
                row.update(result='PINNED', tier='strict', head=r['pinStrict'][ev], candidates=cs)
            else:
                row.update(result='OPEN', why='several assignments remain', candidates=cs)
                if ev in r['pinParsimony']:
                    row['preferredByP2'] = r['pinParsimony'][ev]    # NOT a pin: P2 treats unused content-free handlers as free, but they may be follow-ups of the same event
            if row['result'] == 'PINNED':
                u = next(u for u in Q.units if u['head'] == row['head'])
                if any(x['offer'] or x['reward'] or x['battle'] for x in u['info']):
                    row.update(result='OPEN', why='implausible: pinned unit is an offer/reward/battle-prompt unit', candidates=cs); row.pop('head', None); row.pop('tier', None)
        rows.append(row)
    lua = Q.lua
    for row in rows:
        c = row.get('candidates') or ([row['head']] if 'head' in row else [])
        row['candidateScenes'] = {str(n_): scene_text(lua, n_) for n_ in c[:4]}
    res = dict(questId=q, name=e['name'], solver={k_: r.get(k_) for k_ in ('status', 'solutionsAll', 'solutionsStrict', 'solutionsParsimony', 'minActorOnEmpty', 'capHit')},
               rows=rows, otherGates=other)
    pins = [x for x in rows if x['result'] == 'PINNED']
    allpinned = bool(rows) and len(pins) == len(rows)
    res['resolved'] = allpinned
    res['resolvedTier'] = 'strict' if allpinned else None
    res['pinnedRows'] = len(pins); res['totalRows'] = len(rows)
    if pins:
        d = copy.deepcopy(defs[q]); m = copy.deepcopy(Q.map)
        for row in pins:
            it = m['interactions'][row['interactionIndex']]
            unit = next(u for u in Q.units if u['head'] == row['head'])
            old = it['headScene']
            SEO.set_unit(Q, it, unit)
            it['confidence'] = 'e27-static-pin'
            it['basis'] = ['e27:gap-order-5:' + row['tier']]
            it['e27Previous'] = dict(headScene=old, confidence='order-dp')
            # definition record: match step/actor/old head
            for stp in d['steps']:
                if stp['seq'] != row['sequence']:
                    continue
                for di in stp['interactions']:
                    if di['actorId'] == row['actorId'] and di['headScene'] == old and di['confidence'] == 'order-dp':
                        di.update(headScene=it['headScene'], confidence='e27-static-pin', playPlan=it['playPlan'], hasCutscene=it['hasCutscene'],
                                  handsOverItems=it['handsOverItems'], startsQuestBattle=it['startsQuestBattle'], e27Basis=it['basis'], e27Previous=it['e27Previous'])
                        break
        left = sorted({x['sequence'] for x in rows if x['result'] != 'PINNED'})
        d['gates'] = [g for g in d.get('gates', []) if 'order-dp' not in g and 'order alone' not in g] + other \
            + (['steps %s are mapped by order alone (order-dp): measure in the client first' % left] if left else [])
        d['sceneDispatch'] = 'e27-static-pin (INFERRED; never run in the client)' if allpinned else 'incomplete'
        d['sceneMapFile'] = FOLDER + '/scenes/%d.json' % q
        d['e27GapOrder5'] = dict(lane=LANE, complete=allpinned, method='solve_order.py K1-K4 (strict tier)', openSequences=left,
                                 evidence='INFERRED (constraints over MEASURED script facts); see register.json rows', pins=[{k_: x[k_] for k_ in ('sequence', 'define', 'actorId', 'currentHead', 'head', 'tier')} for x in pins])
        m['readiness'] = dict(m.get('readiness') or {}, stepsWithOrderDpOnly=left, e27='%d of %d order-dp rows replaced by e27-static-pin' % (len(pins), len(rows)))
        for nm, obj in ((str(q) + '.json', d), ('scenes/%d.json' % q, m)):
            open(os.path.join(out_dir, nm), 'w', encoding='utf-8', newline='\n').write(json.dumps(obj, ensure_ascii=False, indent=1) + '\n')
    register['quests'].append(res)
register['summary'] = dict(sliceSize=len(sl), covered=len(register['covered']),
                           resolved=sum(1 for x in register['quests'] if x['resolved']),
                           partial=sum(1 for x in register['quests'] if x['pinnedRows'] and not x['resolved']),
                           open=sum(1 for x in register['quests'] if not x['resolved']),
                           rowsPinned=sum(x['pinnedRows'] for x in register['quests']), rowsTotal=sum(x['totalRows'] for x in register['quests']))
open(os.path.join(out_dir, 'register.json'), 'w', encoding='utf-8', newline='\n').write(json.dumps(register, ensure_ascii=False, indent=1) + '\n')
print(json.dumps(register['summary']))
for x in register['quests']:
    print(x['questId'], x['name'], 'RESOLVED' if x['resolved'] else 'OPEN', collections.Counter(r['result'] for r in x['rows']), x['solver']['status'], x['solver']['solutionsStrict'])
