"""scene-order step 3: (a) Sapphire actor resolution by numeric constant instead of define name; (b) 'cutscene scene just before the reward scene' rule. Read-only."""
import json, glob, os, re, sys, collections
ROOT = 'D:/Download/remake/'
sys.path.insert(0, ROOT + 'work/lane-scenes')
import sapphire_ref as SR
C = collections.Counter
N = ROOT + 'work/world-evidence-pack/v2/research_completion/rewards_scripts/normalized/'
consts = {}
for l in open(N + 'sapphire_quest_scripts_all.jsonl', encoding='utf8'):
    d = json.loads(l); consts[int(d['quest_id'])] = d.get('constants_and_enum_values') or {}
sap = SR.load_methods(); recs = json.load(open(ROOT + 'work/quest-data/cache/records.json', encoding='utf8'))
MAPS = ROOT + 'data/original-client/quests/scenes/'
st = C(); gained = []; rc = C(); rcrows = []
for f in sorted(glob.glob(MAPS + '*.json')):
    b = os.path.basename(f)[:-5]
    if not b.isdigit(): continue
    q = int(b); m = json.load(open(f, encoding='utf-8'))
    by = sap.get(q) or sap.get(str(q)); rec = recs.get(str(q))
    refN = collections.defaultdict(list); refV = collections.defaultdict(list); chain = {}
    if by and rec:
        trig, chain = SR.parse_quest(by)
        low = {k.lower(): v for k, v in rec['defines'].items()}
        cv = {k.lower(): v for k, v in consts.get(q, {}).items()}
        for t in trig:
            a = (t['actor'] or '').lower()
            st['triggers'] += 1
            if a in low: refN[(low[a], t['seq'])].append(t['scene']); st['resolved by define name'] += 1
            if a in cv and isinstance(cv[a], int): refV[(cv[a], t['seq'])].append(t['scene']); st['resolved by cpp constant value'] += 1
            if a not in low and a in cv: st['only by value'] += 1
            if a in low and a in cv and low[a] != cv[a]: st['name and value differ (define drift)'] += 1
    def heads(ref, aid, seq): return [h for (ra, rs), v in ref.items() if ra == aid and (rs is None or rs == seq) for h in v]
    for it in m.get('interactions', []):
        aid = it['actor']['id']; seq = it['sequence']
        hn = heads(refN, aid, seq); hv = heads(refV, aid, seq)
        if it['confidence'] == 'order-dp' and hv and not hn:
            st['order-dp interactions gaining a sapphire key by value'] += 1
            gained.append((q, seq, aid, it['headScene'], hv, it['headScene'] in hv))
    # (b) cutscene before reward
    un = {u['scene']: u['role'] for u in m.get('unusedScenes') or []}
    for it in m.get('interactions', []):
        if 'structure:reward' in (it.get('basis') or []) and it['sequence'] == 255:
            h = it['headScene']
            if un.get(h - 1) == 'cutscene' and len(it['scenes']) >= 1 and it['scenes'][0]['scene'] == h:
                rc['quests: unused cutscene scene right before reward head'] += 1
                hv = heads(refV, it['actor']['id'], 255) or heads(refN, it['actor']['id'], 255)
                if hv:
                    ok = (h - 1) in hv and h in chain.get(h - 1, [])
                    rc[('sapphire covers', 'plays cutscene then reward' if ok else 'other: %s' % hv)] += 1
                rcrows.append((q, h - 1, h, hv))
print(dict(st)); print('gained', len(gained), 'agree', sum(1 for g in gained if g[-1])); [print('  ', g) for g in gained[:40]]
print(); [print(k, v) for k, v in rc.items()]; print([r[0] for r in rcrows]); print([r for r in rcrows if r[3]][:30])
