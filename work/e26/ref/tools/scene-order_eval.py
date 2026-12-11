"""scene-order: classify the project's order-dp interactions with static rules and test rules against reference keys.
Read-only on project data and on the reference folder.  Run: venv python -I -B -X utf8 scene-order_eval.py > out
Sources:  project map  data/original-client/quests/scenes/<q>.json     (interactions, confidence)
          project lua  data/story/scenes/<q>.json                      (own static decode, TC 7.3)
          Sapphire 3.3 work/world-evidence-pack/.../sapphire_quest_methods_all.jsonl via work/lane-scenes/sapphire_ref.py (reference)
          Questionable (ffxiv-tc-port) as carried by reference modules/quest_execution/data/quest_progress_execution.jsonl.gz (reference)
"""
import json, glob, gzip, os, re, sys, collections, hashlib
ROOT = 'D:/Download/remake/'
REF = 'D:/Download/FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10/'
sys.path.insert(0, ROOT + 'work/e25c/tools'); sys.path.insert(0, ROOT + 'work/lane-scenes')
import sapphire_ref as SR
MAPS = ROOT + 'data/original-client/quests/scenes/'
LUA = ROOT + 'data/story/scenes/'
C = collections.Counter


def sig(sc):
    st = [{k: v for k, v in s.items() if k not in ('i', 'id', 'text', 'texts', 'speaker', 'speakerBasis')} for s in sc.get('steps', [])]
    return hashlib.sha1(json.dumps(st, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:12]


def is_empty(sc):
    return all(s.get('kind') in ('return', 'wait') for s in sc.get('steps', []))


def keys_of(sc):
    out = set()
    for s in sc.get('steps', []):
        if s.get('textKey'): out.add(s['textKey'])
        for k in s.get('textKeys') or []: out.add(k)
    return out


# ---- Questionable routes from the reference
routes = {}
with gzip.open(REF + 'modules/quest_execution/data/quest_progress_execution.jsonl.gz', 'rt', encoding='utf8') as f:
    for l in f:
        d = json.loads(l)
        st = []
        for s in d.get('steps') or []:
            did = None; flags = None; prompts = []
            for c in s.get('remaining_consumers') or []:
                if c.get('actor_id'): did = c['actor_id']
                k = c.get('known_step_fields') or {}
                if k.get('DataId'): did = k['DataId']
                if c.get('field') == 'CompletionQuestVariablesFlags': flags = c.get('value')
                if c.get('field') == 'DialogueChoices':
                    for v in c.get('value') or []:
                        if v.get('Prompt') and not v.get('ExcelSheet'): prompts.append(v['Prompt'])
            st.append(dict(seq=s.get('sequence'), ia=s.get('interaction'), id=did, flags=flags, prompts=prompts))
        if st: routes[d['quest_id']] = st
print('questionable routes (reference):', len(routes))

sap = SR.load_methods()
sapq = {int(k) for k in sap}
recs = json.load(open(ROOT + 'work/quest-data/cache/records.json', encoding='utf8'))


def ref_key(q):
    by = sap.get(q) or sap.get(str(q))
    rec = recs.get(str(q))
    if not by or not rec: return None, None
    trig, chain = SR.parse_quest(by)
    low = {k.lower(): v for k, v in rec['defines'].items()}
    ref = collections.defaultdict(list)
    for t in trig:
        aid = low.get((t['actor'] or '').lower())
        if aid is not None and t['scene'] not in ref[(aid, t['seq'])]: ref[(aid, t['seq'])].append(t['scene'])
    return ref, chain


def bit_of(flags):
    """Questionable CompletionQuestVariablesFlags [..,..,..,..,..,N] single-bit in byte 6 -> BitFlag8 index 1..8 (0x80 = 1)"""
    if not flags or len(flags) != 6 or any(x is not None for x in flags[:5]) or not isinstance(flags[5], int): return None
    v = flags[5]
    return {128: 1, 64: 2, 32: 3, 16: 4, 8: 5, 4: 6, 2: 7, 1: 8}.get(v)


tot = C(); perq = {}; rows = []
flagtest = C(); dlg = C(); rewardchain = C(); sapAgree = C(); emptySap = C(); drift = C()
dlg_rows = []; rc_rows = []
for f in sorted(glob.glob(MAPS + '*.json')):
    b = os.path.basename(f)[:-5]
    if not b.isdigit(): continue
    q = int(b); m = json.load(open(f, encoding='utf-8'))
    lp = LUA + '%d.json' % q
    if not os.path.exists(lp): continue
    lua = json.load(open(lp, encoding='utf-8'))
    scs = {s['scene']: s for s in lua['scenes']}
    sg = {n: sig(s) for n, s in scs.items()}
    sgc = C(sg.values())
    key2sc = collections.defaultdict(set)
    for n, s in scs.items():
        for k in keys_of(s): key2sc[k].add(n)
    ref, chain = ref_key(q)
    rt = routes.get(q) or []
    rt_ids = {(s['seq'], s['id']) for s in rt if s['id']}
    # drift check of the Sapphire key against the TC lua
    if ref is not None:
        for (aid, seq), heads in ref.items():
            for h in heads:
                drift['sapphire trigger scenes'] += 1
                if h not in scs: drift['missing in TC lua'] += 1
                elif is_empty(scs[h]): drift['empty in TC lua'] += 1
    res = C()
    for it in m.get('interactions', []):
        conf = it.get('confidence'); aid = it['actor']['id']; seq = it['sequence']; head = it.get('headScene')
        tot['interactions'] += 1
        # --- sapphire agreement by confidence
        sa = None
        if ref is not None:
            hs = []
            for (ra, rs), v in ref.items():
                if ra == aid and (rs is None or rs == seq): hs += v
            if hs: sa = head in hs; sapAgree[(conf, sa)] += 1
        # --- reward-chain test: receiver at 255, structure:reward
        if ref is not None and 'structure:reward' in (it.get('basis') or []) and seq == 255:
            hs = [h for (ra, rs), v in ref.items() if ra == aid and rs == 255 for h in v]
            if hs:
                mine = [s['scene'] for s in it['scenes']]
                if hs[0] == head: rewardchain['same head'] += 1
                elif hs[0] in mine: rewardchain['sapphire head inside my unit'] += 1
                elif head in (chain or {}).get(hs[0], []) or any(head in (chain or {}).get(x, []) for x in hs):
                    rewardchain['sapphire plays an earlier scene first, then mine (chain)'] += 1
                    rc_rows.append((q, aid, hs[0], head, scs.get(hs[0]) and [s.get('method') for s in scs[hs[0]]['steps'] if s.get('method') in ('PlayCutScene', 'Talk', 'NpcTrade', 'QuestReward')][:4]))
                else: rewardchain['other difference'] += 1
        # --- Questionable dialogue-prompt join
        for s in rt:
            if s['seq'] == seq and s['id'] == aid and s['prompts']:
                for p in s['prompts']:
                    hit = key2sc.get(p)
                    if not hit: dlg[(conf, 'prompt key not in any scene')] += 1; continue
                    mine = {x['scene'] for x in it['scenes']}
                    ok = bool(hit & mine)
                    dlg[(conf, 'unique' if len(hit) == 1 else 'multi', ok)] += 1
                    dlg_rows.append((q, seq, aid, conf, p.split('_', 3)[-1], sorted(hit), head, ok))
        if conf != 'order-dp': continue
        tot['order-dp'] += 1
        roles = [s.get('role') for s in it['scenes']]
        e = all(n['scene'] in scs and is_empty(scs[n['scene']]) for n in it['scenes'])
        dup = (not e) and head in sg and sgc[sg[head]] > 1
        onroute = (seq, aid) in rt_ids if rt else None
        cls = 'E empty-handler only' if e else ('D head content duplicated in quest' if dup else 'U unique content')
        res[cls] += 1; tot[cls] += 1
        tot[(cls[0], 'sapphire', sa)] += 1
        tot[(cls[0], 'on questionable route', onroute)] += 1
        if e and sa is not None: emptySap[sa] += 1
        rows.append(dict(q=q, seq=seq, aid=aid, kind=it['actor'].get('listenerKind'), trig=it.get('trigger'), head=head, cls=cls[0], sap=sa, route=onroute,
                         saph=[h for (ra, rs), v in (ref or {}).items() if ra == aid and (rs is None or rs == seq) for h in v]))
    if res: perq[q] = res
    # --- flag-order test: questionable per-target bit vs head scene order (same seq, >=2 targets with bits)
    byseq = collections.defaultdict(list)
    for s in rt:
        bt = bit_of(s['flags'])
        if bt and s['id']: byseq[s['seq']].append((bt, s['id']))
    for seq, lst in byseq.items():
        lst = sorted(set(lst))
        if len(lst) < 2: continue
        heads = []
        for bt, aid in lst:
            h = [it['headScene'] for it in m['interactions'] if it['sequence'] == seq and it['actor']['id'] == aid]
            c_ = [it['confidence'] for it in m['interactions'] if it['sequence'] == seq and it['actor']['id'] == aid]
            sh = [v[0] for (ra, rs), v in (ref or {}).items() if ra == aid and (rs is None or rs == seq)]
            heads.append((bt, aid, min(h) if h else None, c_[0] if c_ else None, sh[0] if sh else None))
        # define order of the actors
        vals = {v.get('value'): k for k, v in lua['defines'].items() if re.match(r'(ACTOR|EOBJECT)\d+$', k)}
        dn = [vals.get(a) for _, a, _, _, _ in heads]
        if all(dn):
            num = [int(re.search(r'\d+$', x).group()) for x in dn]
            flagtest['seq groups'] += 1
            flagtest['bit order == define order'] += (num == sorted(num))
        ph = [h for _, _, h, _, _ in heads]
        if all(x is not None for x in ph):
            flagtest['groups with project heads'] += 1; flagtest['bit order == project head order'] += (ph == sorted(ph))
        sh = [h for _, _, _, _, h in heads]
        if all(x is not None for x in sh):
            flagtest['groups with sapphire heads'] += 1; flagtest['bit order == sapphire head order'] += (sh == sorted(sh))

print('\n== totals'); [print('  ', k, v) for k, v in sorted(tot.items(), key=lambda t: str(t[0]))]
print('\n== sapphire trigger scenes vs TC lua (drift)', dict(drift))
print('\n== project head in sapphire key, by confidence (True=agree)'); [print('  ', k, v) for k, v in sorted(sapAgree.items(), key=str)]
print('\n== order-dp E-class vs sapphire', dict(emptySap))
print('\n== reward chain (structure:reward @255 vs sapphire)', dict(rewardchain)); [print('   ', r) for r in rc_rows[:40]]
print('\n== questionable flag-bit order test', dict(flagtest))
print('\n== questionable dialogue prompt join'); [print('  ', k, v) for k, v in sorted(dlg.items(), key=str)]
print('   rows with project disagreement or order-dp:'); [print('    ', r) for r in dlg_rows if (not r[-1]) or r[3] == 'order-dp'][:60]
# quest-level residue
def residue(pred):
    n = 0
    for q, r in perq.items():
        left = [x for x in rows if x['q'] == q and not pred(x)]
        n += (not left)
    return n
print('\n== quests with any order-dp:', len(perq))
print('   cleared if E dropped:', residue(lambda x: x['cls'] == 'E'))
print('   cleared if E or D dropped:', residue(lambda x: x['cls'] in 'ED'))
print('   cleared if E, D or sapphire-agree dropped:', residue(lambda x: x['cls'] in 'ED' or x['sap'] is True))
print('   cleared if E, D, sapphire-agree or off-route dropped:', residue(lambda x: x['cls'] in 'ED' or x['sap'] is True or x['route'] is False))
json.dump(dict(rows=rows, perq={str(k): dict(v) for k, v in perq.items()}), open(os.path.join(os.environ.get('TEMP', '.'), 'scene-order_eval.json'), 'w', encoding='utf-8'), ensure_ascii=False)
