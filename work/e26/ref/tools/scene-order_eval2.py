"""scene-order step 2: the project's own minimal live list (work/e25c/out/live-scene-list.json) re-classified with static rules; six first blockers in detail;
Sapphire tree identity (reference copy vs project pack).  Read-only."""
import json, gzip, os, re, sys, collections, hashlib
ROOT = 'D:/Download/remake/'
REF = 'D:/Download/FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10/'
C = collections.Counter
ev = json.load(open(os.path.join(os.environ.get('TEMP', '.'), 'scene-order_eval.json'), encoding='utf-8'))
rows = {(r['q'], r['seq'], r['aid'], r['head']): r for r in ev['rows']}
L = json.load(open(ROOT + 'work/e25c/out/live-scene-list.json', encoding='utf-8'))
print('live list keys', {k: (v if not isinstance(v, (list, dict)) else len(v)) for k, v in L.items()})
lst = [dict(questId=e['questId'], seq=m['sequence'], actorId=m['actorId'], headScene=m['headScene']) for e in L['list'] for m in e['measure']]
LUA = ROOT + 'data/story/scenes/'
def sig(sc):
    st = [{k: v for k, v in s.items() if k not in ('i', 'id', 'text', 'texts', 'speaker', 'speakerBasis')} for s in sc.get('steps', [])]
    return hashlib.sha1(json.dumps(st, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:12]
luac = {}
def lua(q):
    if q not in luac:
        d = json.load(open(LUA + '%d.json' % q, encoding='utf-8')); luac[q] = {s['scene']: sig(s) for s in d['scenes']}
    return luac[q]
tot = C(); perq = collections.defaultdict(list)
for x in lst:
    q = x['questId']; k = (q, x['seq'], x['actorId'], x['headScene'])
    r = rows.get(k)
    if not r: tot['not found in eval rows'] += 1; continue
    # strict D: same head signature as another listed interaction in the same quest+seq
    sg = lua(q); same = [y for y in lst if y['questId'] == q and y['seq'] == x['seq'] and y is not x and sg.get(y['headScene']) == sg.get(x['headScene'])]
    cls = r['cls']
    if cls == 'D' and not same: cls = 'd'   # duplicated elsewhere in the quest but not among the same-seq targets
    r2 = dict(r, cls2=cls); perq[q].append(r2)
    tot[cls] += 1; tot[(cls, 'sapphire', r['sap'])] += 1
print('\nlive-list interactions', len(lst), 'quests', len({x['questId'] for x in lst}))
[print('  ', k, v) for k, v in sorted(tot.items(), key=str)]
def cleared(pred): return sum(1 for q, rs in perq.items() if all(pred(r) for r in rs))
print('quests fully cleared by E:', cleared(lambda r: r['cls2'] == 'E'))
print('quests fully cleared by E|D(strict):', cleared(lambda r: r['cls2'] in 'ED'))
print('quests fully cleared by E|D|sapphire-agree:', cleared(lambda r: r['cls2'] in 'ED' or r['sap'] is True))
print('quests with a sapphire disagreement on a non-E row:', sum(1 for q, rs in perq.items() if any(r['sap'] is False and r['cls2'] != 'E' for r in rs)))
first = [65643, 66207, 65582, 65849, 66090, 65883]
for q in first:
    print('--', q)
    for r in sorted(perq.get(q, []), key=lambda r: (r['seq'], r['head'])):
        print('   seq', r['seq'], r['aid'], r['kind'], 'head', r['head'], 'class', r['cls2'], 'sapphireAgree', r['sap'], 'sapphireHeads', r['saph'])
print('cleared quests (E|D|sapphire-agree):', sorted(q for q, rs in perq.items() if all(r['cls2'] in 'ED' or r['sap'] is True for r in rs)))
print('E-only quests:', sorted(q for q, rs in perq.items() if all(r['cls2'] == 'E' for r in rs)))
# ---- Sapphire identity
man = json.load(open(REF + 'modules/quest_dispatch/source/SAPPHIRE_MANIFEST.json', encoding='utf-8'))
mh = {f['path']: f['sha256'] for f in man['files']}
n = same = miss = 0
for l in open(ROOT + 'work/world-evidence-pack/v2/research_completion/rewards_scripts/normalized/sapphire_quest_scripts_all.jsonl', encoding='utf8'):
    d = json.loads(l); n += 1
    h = mh.get(d['source_path'])
    if h is None: miss += 1
    elif h == d['source_file_sha256']: same += 1
print('\nsapphire identity: project pack scripts', n, 'same sha256 in reference manifest', same, 'missing in manifest', miss, 'commit', man['commit'])
