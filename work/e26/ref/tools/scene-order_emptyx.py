"""cross-check: project static 'empty handler' vs reference VM engine_call_count (TW bytecode run under stand-ins). Read-only."""
import json, gzip, glob, os, collections
ROOT = 'D:/Download/remake/'; REF = 'D:/Download/FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10/'
want = {int(os.path.basename(f)[:-5]) for f in glob.glob(ROOT + 'data/original-client/quests/scenes/*.json') if os.path.basename(f)[:-5].isdigit()}
mx = {}; rets = collections.defaultdict(set); sha = {}
for i in range(4):
    with gzip.open(REF + 'modules/quest_dispatch/data/all_scene_vm_%d.jsonl.gz' % i, 'rt', encoding='utf8') as f:
        for l in f:
            d = json.loads(l)
            q = d['quest_id']
            if q not in want: continue
            v = d['original_VM']
            if v.get('error'): continue
            k = (q, d['scene_id']); mx[k] = max(mx.get(k, 0), v.get('engine_call_count') or 0)
            rets[k].add(json.dumps(v.get('return_values'))); sha[q] = d['raw_sha256']
C = collections.Counter(); bad = []
retE = collections.Counter()
for q in sorted(want):
    p = ROOT + 'data/story/scenes/%d.json' % q
    if not os.path.exists(p): continue
    d = json.load(open(p, encoding='utf-8'))
    for s in d['scenes']:
        e = all(x.get('kind') in ('return', 'wait') for x in s.get('steps', []))
        k = (q, s['scene'])
        if k not in mx: C['scene not in reference VM (or only errors)'] += 1; continue
        r = mx[k] == 0
        C[('project empty', e, 'reference zero calls', r)] += 1
        if e != r: bad.append((q, s['scene'], [x.get('method') for x in s['steps']][:5], mx[k]))
        if e and r:
            for x in rets[k]: retE[x] += 1
print(dict(C)); print('mismatches', len(bad), bad[:25]); print('return values of empty scenes', retE.most_common(5)); print('quests with VM rows', len(sha), 'of', len(want))
src = json.load(open(ROOT + 'data/story/scenes/65582.json', encoding='utf-8'))['source']; print('project source field', src, 'ref sha', sha.get(65582))
