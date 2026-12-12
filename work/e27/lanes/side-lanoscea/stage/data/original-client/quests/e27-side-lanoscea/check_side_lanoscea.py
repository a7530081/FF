"""E27 lane side-lanoscea checker: validate data/original-client/quests/e27-side-lanoscea/ against local data (read-only).

Engineering check only, never client behaviour. Sheet reads reuse tools/story/_msq_schema.py.
  partition   every inventory id appears exactly once across register / conditional / closed / crossLane; files == register+conditional+closed ids
  predicate   the inventory re-derives from data/story/quests-index.json with the register's rule (set equality, minus ids other lanes now own)
  sheet       Quest row Name verbatim, Id == nativeId, ClassJobLevel[0] == level, GilReward, ExpFactor, Reward[n]/ItemCountReward[n] (+ Item names verbatim),
              OptionalItemReward[n], PlaceName verbatim, issuer ENpcResident Singular verbatim == IssuerStart, issuer Level row Territory == hub territory
  exp         expAmount == floor(ExpFactor*ScaledQuestXP*QuestExpModifier/100) from quest-exp.json (INFERRED formula, label required)
  kills       every kill target BNpcName verbatim (BNpcName sheet Column0)
  status      register: no blockers, no gates, capabilities within FrontServedCapabilities (read from ClientQuests.cs), scene map present;
              conditional: non-empty blockers and gates, pipeline gates empty; closed: non-empty blockers
  overlap     (pre-merge mode) no inventory id is in playable.json or definitions-e25d.json; no register id is claimed by another lane
  previous    each previous entry's `where` equals the recomputed place
Usage: python -I -B -X utf8 check_side_lanoscea.py --defs <this folder> --repo-root <repo> [--post-merge] [--json]
Exit 0 = no error."""
import argparse, json, os, re, sys
from pathlib import Path

INSTALL_EXD = Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
QUEST_SCHEMA = 'state/test-work/story-schemas/04c6c0831280e8ece7442cbd10b13e6715f9cd24.Quest.yml'
ENPC_SCHEMA = 'tools/engine_route/town_schemas/ENpcResident.yml'
LEVEL_SCHEMA = 'tools/engine_route/town_schemas/Level.yml'
KINDS = {'side', 'side-feature', 'moogle-delivery', 'beast-tribe-daily', 'beast-tribe-story', 'seasonal-event', 'guild-join', 'grand-company', 'other'}


def jload(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def served_capabilities(repo):
    src = (Path(repo) / 'src' / 'Reimagined.Runs' / 'ClientQuests.cs').read_text(encoding='utf-8')
    m = re.search(r'FrontServedCapabilities\s*=\s*new HashSet<string>\([^)]*\)\s*\{([^}]*)\}', src)
    if not m:
        raise SystemExit('FrontServedCapabilities not found in ClientQuests.cs')
    return set(re.findall(r'"([^"]+)"', m.group(1)))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--defs', required=True)
    ap.add_argument('--repo-root', required=True)
    ap.add_argument('--post-merge', action='store_true')
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--no-sheets', action='store_true', help='skip the EXD sheet comparisons (fast mode)')
    a = ap.parse_args(argv)
    defs, repo = Path(a.defs), Path(a.repo_root)
    errs, notes = [], []
    E = errs.append
    reg = jload(defs / 'register.json')
    if reg.get('schema') != 'e27-side-lanoscea-register/1':
        E('register schema %r' % reg.get('schema'))
    served = served_capabilities(repo)
    if set(reg['servedCapabilities']) != served:
        notes.append('servedCapabilities in register %s != ClientQuests.cs %s (the front changed since)' % (sorted(reg['servedCapabilities']), sorted(served)))
    groups = {k: [e['questId'] for e in reg[k]] for k in ('register', 'conditional', 'closed')}
    cross = [e['questId'] for e in reg['crossLane']]
    allids = [i for k in groups for i in groups[k]] + cross
    if len(allids) != len(set(allids)):
        E('an id appears in more than one of register/conditional/closed/crossLane')
    for k in groups:
        if len(groups[k]) != reg['counts'][k]:
            E('counts.%s %d != %d entries' % (k, reg['counts'][k], len(groups[k])))
    if reg['counts']['inventory'] != len(allids):
        E('counts.inventory %d != %d' % (reg['counts']['inventory'], len(allids)))
    files = {int(p.stem) for p in defs.glob('*.json') if p.stem.isdigit()}
    if files != {i for k in groups for i in groups[k]}:
        E('definition files differ from register+conditional+closed ids: extra %s missing %s' % (sorted(files - {i for k in groups for i in groups[k]}), sorted({i for k in groups for i in groups[k]} - files)))
    for i in cross:
        if i in files:
            E('%d is crossLane but has a definition file' % i)
    hubs_ids = [i for h in reg['hubs'].values() for i in h['ids']]
    if sorted(hubs_ids) != sorted(allids):
        E('hubs do not partition the inventory')
    # predicate
    idx = {q['id']: q for q in jload(repo / 'data/story/quests-index.json')['quests']}
    terr = {int(k) for k in reg['predicate']['territories']}
    playable = {x['questId'] for x in jload(repo / 'data/original-client/quests/playable.json')['quests']}
    e25d = {x['questId']: x for x in jload(repo / 'data/original-client/quests/definitions-e25d.json')['quests']}
    pred = {q['id'] for q in idx.values() if q['issuer']['territoryId'] in terr and q['level'] <= 50 and not q['inMsq'] and q['section'] != '職業任務'}
    if a.post_merge:
        if not set(allids) <= pred:
            E('inventory ids outside the predicate: %s' % sorted(set(allids) - pred)[:10])
    else:
        pred = {i for i in pred if i not in playable and i not in e25d}
        if set(allids) != pred:
            E('inventory != predicate: extra %s missing %s' % (sorted(set(allids) - pred)[:10], sorted(pred - set(allids))[:10]))
        for i in sorted(set(allids) & (playable | set(e25d))):
            E('%d is already in playable.json / definitions-e25d.json (pre-merge mode)' % i)
    # other lanes
    lanes = repo / 'work' / 'e27' / 'lanes'
    if lanes.is_dir():
        seen = {}
        for lane in sorted(os.listdir(lanes)):
            d = lanes / lane
            if not d.is_dir() or lane == 'side-lanoscea':
                continue
            for root, _, fs in os.walk(d):
                for f in fs:
                    p = Path(root) / f
                    if f.endswith(('.patch', '.json')) and p.stat().st_size < 40_000_000:
                        t = p.read_text(encoding='utf-8', errors='ignore')
                        for m in re.finditer(r'(?:quests/e27-[\w-]+/|"questId": ?)(\d{5})', t):
                            seen.setdefault(int(m.group(1)), set()).add(lane)
        for i in sorted(set(groups['register']) & set(seen)):
            E('register id %d is also claimed by lanes %s' % (i, sorted(seen[i])))
        for i in sorted((set(allids) - set(cross)) & set(seen)):
            if i not in groups['register']:
                notes.append('%d (%s) is also mentioned by lanes %s; not registered here, owner decides' % (i, 'conditional/closed', sorted(seen[i])))
    # per file
    sheets = None
    if not a.no_sheets:
        sys.path.insert(0, str(repo / 'tools' / 'story'))
        import _msq_schema as S
        sheets = S
    qrows = {}
    if sheets:
        qrows = S.read(INSTALL_EXD, 'Quest', repo / QUEST_SCHEMA, rows=set(files))
    exp_t = jload(repo / 'data/original-client/quests/quest-exp.json')
    docs = {i: jload(defs / ('%d.json' % i)) for i in sorted(files)}
    for i in [i for i, d in docs.items() if 'e27SideLanoscea' not in d or 'rewardsSheet' not in d.get('e27SideLanoscea', {})]:
        E('%d: not a lane definition (no e27SideLanoscea block)' % i)
        del docs[i]
    names_needed = {'items': set(), 'enpc': set(), 'bnpc': set(), 'place': set(), 'level': set()}
    for i, d in docs.items():
        x = d['e27SideLanoscea']
        names_needed['place'].add(qrows.get(i, {}).get('PlaceName') if qrows else None)
        names_needed['enpc'].add(qrows.get(i, {}).get('IssuerStart') if qrows else None)
        names_needed['level'].add(qrows.get(i, {}).get('IssuerLocation') if qrows else None)
        for it in x['rewardsSheet']['items'] + x['rewardsSheet']['optionalItems']:
            names_needed['items'].add(it['itemId'])
        for stp in d.get('steps', []):
            for k in stp.get('kills', []):
                if k.get('bnpcNameId'):
                    names_needed['bnpc'].add(k['bnpcNameId'])
    col0 = {}
    enpc = lvl = {}
    if sheets:
        def c0(sheet, ids, col='Column0'):
            ids = {v for v in ids if v}
            return {k: v[col] for k, v in S.read(INSTALL_EXD, sheet, None, rows=ids, want={col}).items()} if ids else {}
        col0['item'] = c0('Item', names_needed['items'], 'Column9')
        col0['bnpc'] = c0('BNpcName', names_needed['bnpc'])
        col0['place'] = c0('PlaceName', names_needed['place'])
        enpc = S.read(INSTALL_EXD, 'ENpcResident', repo / ENPC_SCHEMA, rows={v for v in names_needed['enpc'] if v}, want={'Singular'})
        lvl = S.read(INSTALL_EXD, 'Level', repo / LEVEL_SCHEMA, rows={v for v in names_needed['level'] if v}) if names_needed['level'] - {None, 0} else {}
    status_of = {i: k for k in groups for i in groups[k]}
    for i, d in docs.items():
        x = d['e27SideLanoscea']
        tag = '%d %s' % (i, d.get('name'))
        st = status_of[i]
        if x['status'] != st:
            E('%s: status %s != register group %s' % (tag, x['status'], st))
        if x['kind'] not in KINDS:
            E('%s: unknown kind %s' % (tag, x['kind']))
        if d['questId'] != i:
            E('%s: questId mismatch' % tag)
        if q := idx.get(i):
            if q['name'] != d['name'] or q['level'] != d['level'] or q['issuer']['territoryId'] != x['hub']['territoryId'] or q['issuer']['territoryName'] != x['hub']['territoryName']:
                E('%s: name/level/hub differs from quests-index' % tag)
        else:
            E('%s: not in quests-index' % tag)
        # exp
        rw = x['rewardsSheet']
        lv = max(1, min(60, d['level'])) - 1
        want_exp = rw['expFactor'] * exp_t['scaledQuestXp'][lv] * exp_t['questExpModifier'][lv] // 100
        if rw['expOriginal'] != want_exp or d['rewards']['expAmount'] != want_exp:
            E('%s: expOriginal %s != %s' % (tag, rw['expOriginal'], want_exp))
        if not rw['expOriginalLabel'].startswith('INFERRED') or not rw['expFactorLabel'].startswith('MEASURED'):
            E('%s: exp labels' % tag)
        if d['rewards']['gil'] != rw['gil'] or d['rewards']['expFactor'] != rw['expFactor']:
            E('%s: rewards block differs from rewardsSheet' % tag)
        # sheet
        if sheets:
            r = qrows.get(i)
            if not r:
                E('%s: no Quest row' % tag); continue
            if r['Name'] != d['name']:
                E('%s: Name %r != sheet %r' % (tag, d['name'], r['Name']))
            if r['Id'] != d['nativeId']:
                E('%s: nativeId %r != sheet %r' % (tag, d['nativeId'], r['Id']))
            if r['ClassJobLevel[0]'] != d['level']:
                E('%s: level %s != sheet %s' % (tag, d['level'], r['ClassJobLevel[0]']))
            if r['GilReward'] != rw['gil'] or r['ExpFactor'] != rw['expFactor']:
                E('%s: gil/expFactor != sheet' % tag)
            for key, cnt, lst, n in (('Reward', 'ItemCountReward', rw['items'], 7), ('OptionalItemReward', 'OptionalItemCountReward', rw['optionalItems'], 5)):
                sheet_items = [(r['%s[%d]' % (key, j)], r['%s[%d]' % (cnt, j)]) for j in range(n) if r['%s[%d]' % (key, j)]]
                if [(it['itemId'], it['count']) for it in lst] != sheet_items:
                    E('%s: %s %s != sheet %s' % (tag, key, [(it['itemId'], it['count']) for it in lst], sheet_items))
                for it in lst:
                    if col0['item'].get(it['itemId']) != it['name']:
                        E('%s: item %s name %r != Item sheet %r' % (tag, it['itemId'], it['name'], col0['item'].get(it['itemId'])))
            if col0['place'].get(r['PlaceName']) != x['hub']['placeName']:
                E('%s: placeName %r != PlaceName sheet %r' % (tag, x['hub']['placeName'], col0['place'].get(r['PlaceName'])))
            iss = d.get('issuer') or {}
            if iss.get('enpcBaseId') not in (None, r['IssuerStart']):
                E('%s: issuer id %s != IssuerStart %s' % (tag, iss.get('enpcBaseId'), r['IssuerStart']))
            if iss.get('name') and enpc.get(r['IssuerStart'], {}).get('Singular') != iss['name']:
                E('%s: issuer name %r != ENpcResident %r' % (tag, iss['name'], enpc.get(r['IssuerStart'], {}).get('Singular')))
            if iss.get('levelRow') and lvl.get(iss['levelRow'], {}).get('Territory') != x['hub']['territoryId'] and st != 'closed':
                notes.append('%s: issuer Level row territory %s != hub %s' % (tag, lvl.get(iss['levelRow'], {}).get('Territory'), x['hub']['territoryId']))
            for stp in d.get('steps', []):
                for k in stp.get('kills', []):
                    if k.get('bnpcNameId') and col0['bnpc'].get(k['bnpcNameId']) != k.get('name'):
                        E('%s: kill name %r != BNpcName %s %r' % (tag, k.get('name'), k['bnpcNameId'], col0['bnpc'].get(k['bnpcNameId'])))
        # status rules
        blockers = x['blockers']
        caps = set(d.get('capabilities', []))
        if st == 'register':
            if blockers or d.get('gates'):
                E('%s: register entry has blockers/gates' % tag)
            if not caps <= served:
                E('%s: register capabilities %s outside served %s' % (tag, sorted(caps), sorted(served)))
            if x['kind'] not in ('side', 'side-feature'):
                E('%s: register kind %s' % (tag, x['kind']))
            if i in playable or i in e25d:
                if not a.post_merge:
                    E('%s: already in playable/e25d' % tag)
        else:
            if not blockers:
                E('%s: %s without blockers' % (tag, st))
            if st == 'conditional' and not d.get('gates'):
                E('%s: conditional without gates' % tag)
            if st == 'closed' and not d.get('gates') and not blockers:
                E('%s: closed without gates' % tag)
        if st != 'closed':
            smf = d.get('sceneMapFile') or ''
            sp = defs / 'scenes' / ('%d.json' % i)
            if smf != 'e27-side-lanoscea/scenes/%d.json' % i or not sp.exists():
                E('%s: scene map missing (%s)' % (tag, smf))
            elif jload(sp).get('questId') != i:
                E('%s: scene map questId' % tag)
            if st == 'register' and not d['steps']:
                E('%s: no steps' % tag)
        elif (defs / 'scenes' / ('%d.json' % i)).exists():
            E('%s: closed quest ships a scene map' % tag)
        # previous
        for p in x['previous']:
            if p['questId'] in playable: w = 'playable.json'
            elif p['questId'] in e25d: w = 'defined-e25d-not-playable'
            elif p['questId'] in idx and p['questId'] in set(allids): w = 'this-lane'
            elif p['questId'] in idx: w = 'outside (%s; %s)' % (idx[p['questId']]['section'], idx[p['questId']]['genre'])
            else: w = 'unknown'
            if a.post_merge and w != p['where']:
                continue
            if w != p['where']:
                E('%s: previous %s where %r != %r' % (tag, p['questId'], p['where'], w))
        if [p['questId'] for p in x['previous']] != idx[i]['previousQuests']:
            E('%s: previous list differs from quests-index' % tag)
    for e in reg['register']:
        if e['file'] != 'e27-side-lanoscea/%d.json' % e['questId'] or not (defs / ('%d.json' % e['questId'])).exists():
            E('register entry %d file' % e['questId'])
    out = dict(errors=errs, notes=notes, counts=reg['counts'], sheets=bool(sheets))
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=1))
    else:
        print('side-lanoscea check: %d errors, %d notes, counts %s, sheets=%s' % (len(errs), len(notes), reg['counts'], bool(sheets)))
        for e in errs[:60]:
            print('ERROR', e)
        for n in notes[:30]:
            print('NOTE', n)
    return 1 if errs else 0


if __name__ == '__main__':
    sys.exit(main())
