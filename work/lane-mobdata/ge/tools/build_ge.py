"""Consolidate raw GE harvest. args: lane_dir (work/lane-mobdata), spells_json (work/lane-blu/spells.json), action_name_matches (work/lane-blu/action-name-matches.json)"""
import sys, json, glob, re, collections
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8')
lane = Path(sys.argv[1]); ge = lane / 'ge'
spells_all = json.load(open(sys.argv[2], encoding='utf-8'))['spells']
anm = json.load(open(sys.argv[3], encoding='utf-8'))
mobs_arr = json.load(open(lane / 'mobs-arr.json', encoding='utf-8'))['rows']
teachers = json.load(open(lane / 'blu-teachers.json', encoding='utf-8'))['spells']
lists = json.load(open(ge / 'monlists.json', encoding='utf-8'))

def jload(p):
    return json.load(open(p, encoding='utf-8'))

# ---- spells raw
spell_pages = {}
for f in sorted(glob.glob(str(ge / 'raw' / 'spells-*.json'))):
    for e in jload(f):
        spell_pages[int(e['no'].lstrip('#'))] = e

# ---- mob raw (normalise action rows, resolve refs)
defs = {}
mobs = {}
for f in sorted(glob.glob(str(ge / 'raw' / 'mobs-*.json'))):
    n = int(re.search(r'mobs-(\d+)', f).group(1))
    for e in jload(f):
        act = e.get('act')
        if isinstance(act, list):
            out = []
            for x in act:
                if x and x[0] == '=':
                    d = defs.get(x[1])
                    out.append(dict(d, refFrom=x[1]) if d else {'name': x[2], 'unresolvedRef': x[1]})
                    continue
                if n <= 2:
                    row = {'name': x[0], 'desc': x[1], 'mechanic': x[2], 'stats': x[3], 'status': x[4] if len(x) > 4 else ''}
                    i = None
                elif n <= 15:
                    i = x[0]
                    row = {'name': x[1], 'desc': x[2], 'mechanic': x[3], 'stats': x[4], 'status': x[5] if len(x) > 5 else ''}
                else:
                    i = x[0]
                    row = {'name': x[1], 'desc': x[2], 'mechanic': '', 'stats': x[3], 'status': x[4] if len(x) > 4 else ''}
                if i is not None:
                    defs[i] = row
                out.append(row)
            e['act'] = out
        mobs[e['p']] = e

# ---- round 2 raw (mobs2-*.json): schema {p,s,l,hl,f,h,q,a}; action defs 'rN' global across files; later files/pages override earlier ones
defs2 = {}
r2_pages = []
def norm_stats(s):
    parts = [x.strip() for x in s.split(' ; ')]
    if parts and parts[0] and not parts[0].startswith(('C=', 'R=', '[')):
        parts[0] = 'DT:' + parts[0]
    return ' ; '.join(parts)
for f in sorted(glob.glob(str(ge / 'raw' / 'mobs2-*.json'))):
    for e in jload(f):
        p = e['p']; r2_pages.append(p)
        if e.get('st') == 404:
            mobs[p] = {'p': p, 'st': 404}; continue
        acts = None
        if e.get('a'):
            acts = []
            for x in e['a']:
                if isinstance(x, str):
                    d = defs2.get(x)
                    acts.append(dict(d, refFrom=x) if d else {'name': x, 'unresolvedRef': x})
                else:
                    row = {'name': x[1], 'desc': x[2], 'mechanic': '', 'stats': norm_stats(x[3]), 'status': x[4]}
                    defs2[x[0]] = row; acts.append(dict(row, refFrom=x[0]))
        tabs = e.get('s') or []
        ent = {'p': p, 'st': 200, 'tables': [[t for t in tb] for tb in tabs],
               'stat': ';'.join(tabs[0]) if tabs else None, 'loc': e.get('l'), 'q': e.get('q'), 'f': e.get('f'), 'hl': e.get('hl'), 'hunt': e.get('h'),
               'act': acts if acts is not None else None, 'round': 2}
        mobs[p] = ent

def parse_tables(e):
    """-> list of {level:(lo,hi)|None, hp:(lo,hi)|None, mp:(lo,hi)|None, raw:[...]}; tables from round 2, else the single stat string"""
    tbs = e.get('tables')
    if tbs is None:
        tbs = [[x for x in (e.get('stat') or '').split(';') if x]]
    out = []
    def rng(m):
        if not m: return None
        a = m.group(1).replace(',', ''); b = (m.group(2) or a).replace(',', '')
        return (int(a), int(b))
    for tb in tbs:
        t = ' ; '.join(tb)
        lv = re.search(r'Level(?: Range)? (\d+)(?:-(\d+))?(?![\d])', t)
        hp = re.search(r'HP(?: Range)? ([\d,]+)(?:-([\d,]+))?', t)
        mp = re.search(r'MP(?: Range)? ([\d,]+)(?:-([\d,]+))?', t)
        out.append({'level': rng(lv), 'hp': rng(hp), 'mp': rng(mp), 'raw': tb})
    return out

def page_to_en(p):
    s = p.replace('_', ' ')
    return re.sub(r' \((Enemy|Mob|Monster)\)$', '', s)

by_en = collections.defaultdict(list)
for r in mobs_arr:
    by_en[r['enName'].lower()].append(r)

def ids_for(en):
    rows = by_en.get(en.lower(), [])
    seen = {}
    for r in rows:
        k = r['bnpcNameId']
        seen.setdefault(k, {'garlandId': r['garlandId'], 'bnpcBaseId': r['bnpcBaseId'], 'bnpcNameId': k, 'tcName': r['tcDisplayName'],
                            'level': r['levelText'], 'garlandZone': r['garlandZoneEn'], 'inProjectSpawnFiles': bool(r.get('inProjectSpawnFiles'))})
    return list(seen.values())

# ---- BLU
sp_by_num = {s['number']: s for s in spells_all}
res = []
cnt = collections.Counter()
for t in teachers:
    if t['status'] not in ('candidates-only', 'unresolved'):
        continue
    num = t['number']
    pg = spell_pages.get(num)
    s = sp_by_num.get(num, {})
    ent = {'number': num, 'enName': t['enName'], 'tcName': t['tcName'], 'previousStatus': t['status'],
           'geSpellPage': 'https://ffxiv.gamerescape.com/wiki/' + (pg['p'] if pg else ''), 'actionIdSpell': s.get('actionId')}
    if not pg:
        ent['geResult'] = 'page-not-fetched'; res.append(ent); cnt['not-fetched'] += 1; continue
    acq = pg.get('acq', {})
    duties = [x for x in acq.get('Acquired_from_Duty', [])]
    ent['geDuties'] = [{'duty': d.split(' @ ')[0], 'level': d.split(' @ ')[1] if ' @ ' in d else None} for d in duties]
    teachers_out = []
    for row in acq.get('Acquired_from_Mob', []):
        name, _, loc = row.partition(' @ ')
        key = name.replace(' ', '_')
        page = mobs.get(key)
        en = page_to_en(key)
        conf = 'medium (GE spell page lists this monster; monster page not fetched/empty)'
        action_seen = None
        if page and page.get('act'):
            names = [a['name'].lower() for a in page['act'] if isinstance(a, dict)]
            action_seen = t['enName'].lower() in names
            conf = 'high (GE spell page lists monster AND its GE Actions table lists the action)' if action_seen else \
                   'medium (GE spell page lists monster; its Actions table does not contain the spell name; possible other action name)'
        elif page and page.get('st') == 200 and not page.get('act'):
            conf = 'medium (GE spell page lists monster; monster page has no Actions table)'
        ids = ids_for(en)
        teachers_out.append({'geName': name, 'geLocationText': loc, 'monsterPageFetched': bool(page and page.get('st') == 200),
                             'actionInGeActionsTable': action_seen, 'localLookupByEnglishNameOnly': ids,
                             'idJoin': 'none' if not ids else ('unique-name' if len(ids) == 1 else 'AMBIGUOUS-%d-ids' % len(ids)),
                             'confidence': conf, 'sourceUrl': 'https://ffxiv.gamerescape.com/wiki/' + key})
    ent['geTeachingMonsters'] = teachers_out
    if teachers_out:
        hi = any('high' in x['confidence'] for x in teachers_out)
        ent['resolution'] = 'monster-list-with-action-confirmed' if hi else 'monster-list-from-ge-spell-page'
    elif duties:
        ent['resolution'] = 'duty-only (GE does not name the boss; previous candidates remain candidates)'
    else:
        ent['resolution'] = 'unresolved (GE spell page has no Acquired table)'
    cnt[ent['resolution']] += 1
    # local action rows sharing the spell TC name (all candidates, for mapping help)
    ent['localActionRowsWithSameTcName'] = anm.get(t['tcName'], [])
    res.append(ent)
json.dump({'schema': 'lane-mobdata/ge/blu-teachers-ge/1', 'source': 'ffxiv.gamerescape.com spell pages (Acquired from Duty / Acquired from Mob) and monster pages (Actions table); read in the built-in browser 2026-12-08',
           'note': 'English-name join to garland/TC ids is a lookup aid only; GE gives no ids. A monster of the same name can have several BNpcName ids.',
           'counts': cnt, 'spells': res}, open(ge / 'blu-teachers-ge.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
# md
L = ['# BLU teacher monsters from Gamer Escape (2026-12-08)', '',
     'Per spell: GE spell page "Acquired from Mob/Duty" tables, cross-checked against each monster page Actions table. TC name via English-name join only (ids shown; ambiguity flagged).', '']
for e in res:
    L.append('## #%d %s / %s  [%s]' % (e['number'], e['enName'], e['tcName'], e.get('resolution', e.get('geResult'))))
    for d in e.get('geDuties', []):
        L.append('- duty (boss not named by GE): %s Lv%s' % (d['duty'], d['level']))
    for m in e.get('geTeachingMonsters', []):
        ids = '; '.join('%s=%s(%s)' % (i['bnpcNameId'], i['tcName'], i['level']) for i in m['localLookupByEnglishNameOnly'][:4]) or 'no local join'
        flag = {True: 'ACTION-CONFIRMED', False: 'action-not-in-table', None: 'no-action-table'}[m['actionInGeActionsTable']]
        L.append('- %s | %s | %s | BNpcName: %s | %s' % (m['geName'], m['geLocationText'][:150], flag, ids, m['idJoin']))
    L.append('')
(ge / 'blu-teachers-ge.md').write_text('\n'.join(L), encoding='utf-8')

# ---- mob-actions keyed by BNpcName id
blu_action_en = {s['enName'].lower(): s for s in spells_all}
out = {}
unmapped = collections.Counter(); mapped = 0; total_a = 0
pages_empty = []; pages_404 = []; ambiguous = []
for key, e in mobs.items():
    if e.get('st') == 404:
        pages_404.append(key); continue
    if not (e.get('stat') or e.get('loc') or e.get('act')):
        pages_empty.append(key); continue
    en = page_to_en(key)
    ids = ids_for(en)
    acts = []
    for a in (e.get('act') if isinstance(e.get('act'), list) else []):
        total_a += 1
        sp = blu_action_en.get(a['name'].lower())
        rec = dict(a)
        if sp:
            rec['localActionId'] = sp['actionId']; rec['localActionIdBasis'] = 'BLU spell enName == action name (Action row of the spell itself; enemy-version row may be a different id)'; mapped += 1
        else:
            rec['localActionId'] = None; unmapped[a['name']] += 1
        acts.append(rec)
    tabs_p = parse_tables(e)
    hps = [re.search(r'(HP(?: Range)? [\d,\-]+)', ' ; '.join(t['raw'])).group(1) for t in tabs_p if re.search(r'(HP(?: Range)? [\d,\-]+)', ' ; '.join(t['raw']))]
    hp = ' | '.join(hps) if hps else None
    rec = {'gePage': 'https://ffxiv.gamerescape.com/wiki/' + key, 'enName': en, 'round': e.get('round', 1),
           'levelRange': e.get('stat'), 'statTables': [{'level': t['level'], 'hp': t['hp'], 'mp': t['mp'], 'rawRows': t['raw']} for t in tabs_p] if e.get('round') == 2 else None,
           'hp': hp or 'absent on page',
           'locations': e.get('loc'), 'locationsOmitted': e.get('locMore'), 'quests': e.get('q'), 'fates': e.get('f'), 'huntingLog': e.get('hl'), 'hunt': e.get('hunt'),
           'actions': acts if isinstance(e.get('act'), list) else None, 'actionsNote': e.get('act') if isinstance(e.get('act'), str) else None, 'noActionsTable': e.get('act') is None}
    if not ids:
        out.setdefault('NO_LOCAL_ID', []).append(dict(rec, key=key)); continue
    if len(ids) > 1: ambiguous.append(key)
    for i in ids:
        out[str(i['bnpcNameId'])] = dict(rec, tcDisplayName=i['tcName'], garlandId=i['garlandId'], bnpcBaseId=i['bnpcBaseId'], inProjectSpawnFiles=i['inProjectSpawnFiles'],
                                         joinNote='AMBIGUOUS: %d BNpcName ids share this English name; GE page cannot tell which' % len(ids) if len(ids) > 1 else 'unique English name')
json.dump({'schema': 'lane-mobdata/ge/mob-actions/1', 'source': 'ffxiv.gamerescape.com monster pages, built-in browser, 2026-12-08. Raw compact extracts in ge/raw/mobs-*.json (first 2 files lack action-def ids). Descriptions truncated.', 'byBNpcNameId': out},
          open(ge / 'mob-actions.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
fetched = {page_to_en(k).lower() for k, v in mobs.items() if v.get('st') == 200}
ov = lists['ov']
cov = [n for n in ov if n.lower() in fetched]
miss = [n for n in ov if n.lower() not in fetched]
json.dump({'pages404': pages_404, 'pagesEmpty': pages_empty, 'ambiguousEnglishNames': ambiguous, 'unmappedActionNames': dict(unmapped.most_common()),
           'overlapNames': len(ov), 'overlapCovered': len(cov), 'overlapNotFetched': miss, 'actionRows': total_a, 'actionRowsMappedToLocalId': mapped}, open(ge / 'coverage.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(cnt, len(out), 'cov', len(cov), '/', len(ov), '404', pages_404, 'empty', pages_empty, 'amb', len(ambiguous), 'acts', total_a, mapped, len(unmapped))

# ================= round 2 additions: hp-ge.json + coverage extras =================
OURS = {1: 40, 10: 190, 20: 420, 30: 780, 40: 1600, 50: 2590}
def ours_at(lv):
    ks = sorted(OURS)
    if lv <= ks[0]: return OURS[ks[0]]
    for a, b in zip(ks, ks[1:]):
        if a <= lv <= b: return OURS[a] + (OURS[b] - OURS[a]) * (lv - a) / (b - a)
    return None
ov_l = {n.lower() for n in lists['ov']}
BANDS = [('Lv1-9', 1, 9), ('Lv10-19', 10, 19), ('Lv20-29', 20, 29), ('Lv30-39', 30, 39), ('Lv40-49', 40, 49), ('Lv50', 50, 50)]
samples = []
for key, e in mobs.items():
    if e.get('st') != 200: continue
    en = page_to_en(key)
    zones = [r[0] for r in (e.get('loc') or []) if r]
    for ti, t in enumerate(parse_tables(e)):
        if not t['hp']: continue
        lv = t['level']
        s = {'monster': en, 'page': key, 'round': e.get('round', 1), 'tableIndex': ti, 'levelLo': lv[0] if lv else None, 'levelHi': lv[1] if lv else None,
             'hpLo': t['hp'][0], 'hpHi': t['hp'][1], 'hpIsRange': t['hp'][0] != t['hp'][1], 'mpRaw': next((x for x in t['raw'] if x.startswith('MP')), None),
             'locationContext': zones[:3], 'hasFateRows': bool(e.get('f')), 'inProjectOverlap': en.lower() in ov_l,
             'rawStatRows': t['raw']}
        # single exact HP at a single level and page is a project field monster -> primary sample
        single = (not s['hpIsRange']) and lv is not None and lv[0] == lv[1]
        s['class'] = 'exact' if single else ('range' if s['hpIsRange'] else 'hp-with-level-range')
        s['ordinaryFieldCandidate'] = s['inProjectOverlap'] and not any('(Zone)' in z for z in zones[:1]) and bool(zones) and 'Beacon' not in en
        samples.append(s)
cmp_out = {}
for name, lo, hi in BANDS:
    ex = [s for s in samples if s['class'] == 'exact' and s['ordinaryFieldCandidate'] and lo <= s['levelLo'] <= hi]
    ex_all = [s for s in samples if s['class'] == 'exact' and lo <= s['levelLo'] <= hi]
    rg = [s for s in samples if s['class'] == 'range' and s['ordinaryFieldCandidate'] and s['levelLo'] is not None and s['levelLo'] <= hi and s['levelHi'] >= lo]
    rows = []
    for s in ex:
        o = ours_at(s['levelLo']); rows.append({'monster': s['monster'], 'level': s['levelLo'], 'ge': s['hpLo'], 'ours': round(o), 'ratio': round(s['hpLo'] / o, 2)})
    ep = []
    for s in [x for x in rg if x['levelLo'] != x['levelHi']]:
        for lvl, hpv in ((s['levelLo'], s['hpLo']), (s['levelHi'], s['hpHi'])):
            if lo <= lvl <= hi:
                o = ours_at(lvl); ep.append({'monster': s['monster'], 'level': lvl, 'ge': hpv, 'ours': round(o), 'ratio': round(hpv / o, 2), 'basis': 'range endpoint: min HP at min level, max HP at max level (assumption)'})
    eps = sorted(r['ratio'] for r in ep)
    rs = sorted(r['ratio'] for r in rows)
    cmp_out[name] = {'exactOrdinarySamples': len(ex), 'exactAnySamples': len(ex_all), 'rangeOrdinarySamples': len(rg), 'endpointSamples': len(ep),
                     'endpointRatioMedian': eps[len(eps) // 2] if eps else None, 'endpointRows': ep, 'rows': rows,
                     'ratioMedian': rs[len(rs) // 2] if rs else None, 'ratioMin': rs[0] if rs else None, 'ratioMax': rs[-1] if rs else None}
json.dump({'schema': 'lane-mobdata/ge/hp-ge/1', 'source': 'ffxiv.gamerescape.com Statistics tables (rounds 1+2)', 'ourFieldTable': OURS,
           'note': 'ordinaryFieldCandidate = English name is in the project overlap list (field spawn names) and first location is not a duty zone. exact = one HP at one level. GE gives no context for which spawn the HP was observed on.',
           'samples': samples, 'comparisonByBand': cmp_out}, open(ge / 'hp-ge.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
cv = json.load(open(ge / 'coverage.json', encoding='utf-8'))
r2_set = {page_to_en(p).lower() for p in r2_pages}
fetched2 = {page_to_en(k).lower() for k, v in mobs.items() if v.get('st') == 200}
cv.update({'round2Pages': len(r2_pages), 'round2Pages404': [p for p in r2_pages if mobs[p].get('st') == 404], 'round2PagesEmpty': [p for p in r2_pages if p in pages_empty],
           'overlapNotFetchedAfterRound2': [n for n in lists['ov'] if n.lower() not in fetched2 and n.lower() not in {page_to_en(p).lower() for p in r2_pages}],
           'overlapCoveredWithContent': len([n for n in lists['ov'] if n.lower() in fetched2 and any((page_to_en(k).lower() == n.lower() and v.get('st') == 200 and (v.get('stat') or v.get('loc') or v.get('act'))) for k, v in mobs.items())]),
           'hpSamples': len(samples)})
json.dump(cv, open(ge / 'coverage.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('round2', len(r2_pages), 'hp samples', len(samples), {k: (v['exactOrdinarySamples'], v['rangeOrdinarySamples']) for k, v in cmp_out.items()})
