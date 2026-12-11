"""scene-order step 4: strict E (assigned scenes empty AND sapphire's scene, if any, empty in TC AND every scene between the neighbouring
confident anchors is empty); strict D; lua sha identity for all mapped quests; local hook-name tally.  Read-only."""
import json, glob, gzip, os, re, sys, collections, hashlib
ROOT = 'D:/Download/remake/'; REF = 'D:/Download/FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10/'
sys.path.insert(0, ROOT + 'work/lane-scenes')
import sapphire_ref as SR
C = collections.Counter
N = ROOT + 'work/world-evidence-pack/v2/research_completion/rewards_scripts/normalized/'
consts = {}
for l in open(N + 'sapphire_quest_scripts_all.jsonl', encoding='utf8'):
    d = json.loads(l); consts[int(d['quest_id'])] = d.get('constants_and_enum_values') or {}
sap = SR.load_methods(); recs = json.load(open(ROOT + 'work/quest-data/cache/records.json', encoding='utf8'))
RANK = {'structure': 4, 'join': 3, 'reference': 2, 'order-exact': 2, 'order-dp': 1}
def sig(sc):
    st = [{k: v for k, v in s.items() if k not in ('i', 'id', 'text', 'texts', 'speaker', 'speakerBasis')} for s in sc.get('steps', [])]
    return hashlib.sha1(json.dumps(st, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:12]
def is_empty(sc): return all(s.get('kind') in ('return', 'wait') for s in sc.get('steps', []))
L = json.load(open(ROOT + 'work/e25c/out/live-scene-list.json', encoding='utf-8'))
live = {(e['questId'], m['sequence'], m['actorId'], m['headScene']) for e in L['list'] for m in e['measure']}
tot = C(); perq = collections.defaultdict(list); fails = []; hooks = C(); onseq = None
for f in sorted(glob.glob(ROOT + 'data/original-client/quests/scenes/*.json')):
    b = os.path.basename(f)[:-5]
    if not b.isdigit(): continue
    q = int(b); m = json.load(open(f, encoding='utf-8'))
    lua = json.load(open(ROOT + 'data/story/scenes/%d.json' % q, encoding='utf-8'))
    for hn, h in lua['hooks'].items():
        hooks[re.sub(r'\d+$', 'N', hn)] += 1
        if hn.startswith('OnSequence') and onseq is None: onseq = (q, hn, json.dumps(h, ensure_ascii=False)[:500])
    scs = {s['scene']: s for s in lua['scenes']}; emp = {n: is_empty(s) for n, s in scs.items()}; sg = {n: sig(s) for n, s in scs.items()}
    by = sap.get(q) or sap.get(str(q)); rec = recs.get(str(q)); ref = collections.defaultdict(list)
    if by and rec:
        trig, _ = SR.parse_quest(by)
        low = {k.lower(): v for k, v in rec['defines'].items()}; cv = {k.lower(): v for k, v in consts.get(q, {}).items()}
        for t in trig:
            a = (t['actor'] or '').lower(); aid = cv.get(a) if isinstance(cv.get(a), int) else low.get(a)
            if aid is not None: ref[(aid, t['seq'])].append(t['scene'])
    anchors = sorted({s['scene'] for it in m['interactions'] if RANK.get(it['confidence'], 0) >= 2 for s in it['scenes']})
    dp = [it for it in m['interactions'] if it['confidence'] == 'order-dp']
    for it in dp:
        aid = it['actor']['id']; seq = it['sequence']; head = it['headScene']
        a_ = all(emp.get(s['scene'], False) for s in it['scenes'])
        sh = [h for (ra, rs), v in ref.items() if ra == aid and (rs is None or rs == seq) for h in v]
        b_ = all(emp.get(h, False) for h in sh)
        lo = max([x for x in anchors if x < head], default=-1); hi = min([x for x in anchors if x > head], default=max(scs) + 1)
        c_ = all(emp[n] for n in scs if lo < n < hi)
        same = [o for o in dp if o is not it and o['sequence'] == seq and sg.get(o['headScene']) == sg.get(head)]
        cls = 'E' if (a_ and b_ and c_) else ('e-fail' if a_ else ('D' if same and not emp.get(head) else 'U'))
        inlive = (q, seq, aid, head) in live
        tot[('all', cls)] += 1
        if inlive: tot[('live', cls)] += 1; perq[q].append(cls)
        if cls == 'e-fail':
            tot[('e-fail why', 'sapphire scene non-empty' if not b_ else 'non-empty scene inside anchor window')] += 1
            if inlive: fails.append((q, seq, aid, head, sh, (lo, hi)))
print(sorted(tot.items(), key=str))
print('live quests', len(perq), 'all E:', sum(1 for v in perq.values() if all(c == 'E' for c in v)), 'all E|D:', sum(1 for v in perq.values() if all(c in 'ED' for c in v)))
print('E-only quests:', sorted(q for q, v in perq.items() if all(c == 'E' for c in v)))
print('live e-fail rows', len(fails)); [print('  ', x) for x in fails[:45]]
print('quests with live e-fail:', sorted({x[0] for x in fails}))
print('\nlocal hook names (521 mapped quests):', hooks.most_common(40)); print('OnSequence sample', onseq)
# ---- sha identity for all mapped quests
ref_sha = {}
for i in range(4):
    with gzip.open(REF + 'modules/quest_dispatch/data/all_scene_vm_%d.jsonl.gz' % i, 'rt', encoding='utf8') as f:
        for l in f:
            k = l.find('"quest_id":'); q = int(l[k + 11:l.find(',', k)])
            if q not in ref_sha:
                j = l.find('"raw_sha256":"'); ref_sha[q] = l[j + 14:j + 78]
ok = bad = miss = 0
for f in sorted(glob.glob(ROOT + 'data/original-client/quests/scenes/*.json')):
    b = os.path.basename(f)[:-5]
    if not b.isdigit(): continue
    q = int(b); src = json.load(open(ROOT + 'data/story/scenes/%d.json' % q, encoding='utf-8'))['source']
    p = 'D:/Download/nj4h96/' + src['raw']
    if not os.path.exists(p) or q not in ref_sha: miss += 1; continue
    if hashlib.sha256(open(p, 'rb').read()).hexdigest() == ref_sha[q]: ok += 1
    else: bad += 1
print('\nlua raw sha256 project(nj4h96) vs reference: same', ok, 'different', bad, 'missing', miss)
