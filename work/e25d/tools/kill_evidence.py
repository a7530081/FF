"""E25-D task 2: evidence for the kills E25-C left without a unique BNpcName (work/e25c/out/kill-bindings-report.json name_result none/several).
Offline, read-only over the TC install and the untrusted caches (run with the venv python -X utf8 -B; caches are only json-loaded / text-read).

Per distinct kill (quest, seq, BNpcBase, Level row) it collects BNpcName candidates from independent sources, each with its tier:
  E1 T1 local  quest text: the quest's own TC text sheet (exd/quest/<sub>/<nativeId>: journal SEQ_xx, TODO_xx, dialogue lines) contains the TC
               BNpcName column-0 text verbatim.  Restricted to names that some pairing source attests for this BNpcBase (P below), so a
               place/person word that merely equals a monster name elsewhere is not taken.
  P  pairing   BNpcBase <-> BNpcName pairs attested by: Garland mob ids (work/lane-mobdata/raw/mob.json, id = base*10^10 + name, T3 community,
               verified 501/501 by lane-mobdata), the project spawn files (Sapphire 3.3 layout, legacy_layout_candidate), and E25-C bindings.
  E2 T3        Sapphire 3.3 quest script constant `EnemyN = <BNpcBase or Level row>; // English name` (world-evidence-pack, reference),
               matched to the Garland English name of a pair of this BNpcBase.
  E3 T3        Garland pairs of this BNpcBase whose Garland zone is the step territory's PlaceName (representative zone only; corroboration,
               never decisive on its own).
Decision (implementation_choice IC-E25D-KILL-1, revised after review):
  E1s  step-scoped quest text (the step's TODO rows + journal SEQ_n and SEQ_n+1; longer paired names masked before shorter ones are tested)
       naming exactly one paired BNpcName -> bind (tier T1 local text + pairing).  Whole-quest hits are candidates only.
  S    sole pairing: Garland mob.json (only; other quests' bindings would be circular) knows exactly one BNpcName for this BNpcBase, and that
       name has a TC text no other BNpcName id shares -> bind (tier T3 community, INFERRED) only when (a) the hold-out over every already
       named kill reproduces with zero unexplained mismatches, (b) the step text names no other monster, (c) E1s does not disagree.
  E2 (Sapphire comment) and E3 (Garland zone) are corroboration only; a conflict leaves the kill unresolved.
Writes work/e25d/out/kill-evidence.json.  Never writes project data."""
import json, os, re, sys, glob, collections
from pathlib import Path
ROOT = 'D:/Download/remake'
sys.path.insert(0, ROOT + '/tools/job_audit')
from local_excel import read_sheet  # noqa: E402

TABLES = Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
records = json.load(open(ROOT + '/work/quest-data/cache/records.json', encoding='utf-8'))
rep = json.load(open(ROOT + '/work/e25c/out/kill-bindings-report.json', encoding='utf-8'))['rows']
kb = json.load(open(ROOT + '/data/original-client/quests/kill-bindings.json', encoding='utf-8'))
names = read_sheet(TABLES, 'BNpcName', source_columns={0})
tc = {i: (r.get('Column0') or '') for i, r in names.rows.items()}
terr = read_sheet(TABLES, 'TerritoryType')   # Column9 = PlaceName (checked: 140 -> 42, 134 -> 30, 154 -> 57, 148 -> 54)
place_of = {i: r.get('Column9') for i, r in terr.rows.items()}

# ---- pairing sources
pairs = collections.defaultdict(dict)      # base -> name -> [evidence]
gar = json.load(open(ROOT + '/work/lane-mobdata/raw/mob.json', encoding='utf-8'))['browse']
gar_en, gar_zone = {}, {}
for m in gar:
    i = int(m['i']); b, n = i // 10**10, i % 10**10
    if n in tc and tc[n]:
        pairs[b].setdefault(n, []).append('Garland mob %d (T3, %s, zone %s)' % (i, m.get('n'), m.get('z')))
        gar_en[(b, n)] = (m.get('n') or '').strip().lower()
        gar_zone.setdefault((b, n), set()).add(m.get('z'))
for f in glob.glob(ROOT + '/data/original-client/spawns/*.json'):
    t = os.path.basename(f)[:-5]
    if not t.isdigit():
        continue
    for g in json.load(open(f, encoding='utf-8')).get('ambient', []):
        b = g['bnpcBase']['value'] if isinstance(g['bnpcBase'], dict) else g['bnpcBase']
        n = g['bnpcName']['id']; n = n['value'] if isinstance(n, dict) else n
        pairs[int(b)].setdefault(int(n), []).append('spawn file %s group %s (legacy_layout_candidate)' % (t, g.get('groupKey')))
for b in kb['bindings']:
    pairs[b['bnpcBaseId']].setdefault(b['bnpcNameId'], []).append('E25-C binding quest %d seq %s' % (b['questId'], b['seq']))
for q in records.values():   # bindings already in the records (client-lua-static / pack) also attest a pair
    for st in q.get('steps', []):
        for k in st.get('kill') or []:
            if k.get('bnpcNameId') and k.get('bnpcBaseId'):
                pairs[k['bnpcBaseId']].setdefault(k['bnpcNameId'], []).append('records binding quest %d (%s)' % (q['questId'], k.get('bnpcNameLabel')))

# ---- Sapphire enemy constants (reference, untrusted text; regex only)
SAP = ROOT + '/work/world-evidence-pack/v2/research_completion/rewards_scripts/sources/Sapphire/src/scripts/quest'
sap = {}    # nativeId prefix (e.g. ClsCnj001) -> list of (value, english)
for f in glob.glob(SAP + '/**/*.cpp', recursive=True):
    stem = os.path.basename(f)[:-4]
    for m in re.finditer(r'Enemy\d+\s*=\s*(\d+)\s*;\s*//\s*([^\n(/]+)', open(f, encoding='utf-8', errors='replace').read()):
        sap.setdefault(stem.lower(), []).append((int(m.group(1)), m.group(2).strip().lower()))


def quest_text(q):
    nid = records[str(q)]['nativeId']
    sub = nid.split('_')[1][:3]
    try:
        s = read_sheet(TABLES, 'quest/%s/%s' % (sub, nid))
    except Exception as e:  # noqa: BLE001
        return None, repr(e)
    return [(r.get('Column0') or '', r.get('Column1') or '') for r in s.rows.values()], 'exd/quest/%s/%s' % (sub, nid)



gpairs = collections.defaultdict(set)   # Garland only, for the sole-pairing rule
for m in gar:
    i = int(m['i']); gpairs[i // 10**10].add(i % 10**10)
by_text = collections.defaultdict(set)
for n, t in tc.items():
    if t:
        by_text[t].add(n)
_npc = {(r.get('Column0') or '') for r in read_sheet(TABLES, 'ENpcResident', source_columns={0}).rows.values()}
_eobj = {(r.get('Column0') or '') for r in read_sheet(TABLES, 'EObjName', source_columns={0}).rows.values()}
# monster names for the "step names another monster" test: TC BNpcName texts of >= 3 characters that are not also a person (ENpcResident)
# or object (EObjName) name -- story characters such as 尤尤哈塞 / 雅伯里克 have BNpcName rows too
LONG = sorted({t for t in by_text if len(t) >= 3 and t not in _npc and t not in _eobj}, key=len, reverse=True)   # monster names for the "step names another monster" test


def sole(base):
    g = {n for n in gpairs.get(base, ()) if tc.get(n)}
    if len(g) != 1:
        return None
    n = next(iter(g))
    return n


def scoped(lines, st, seq, after=False):
    """tier 1: the step's own journal SEQ_n + its TODO rows; tier 2 (after=True): the next journal entry SEQ_n+1 ("defeated X")"""
    if after:
        want = {'SEQ_%02d' % (seq + 1)} if isinstance(seq, int) and seq != 255 else set()
    else:
        want = {'SEQ_%02d' % seq} if isinstance(seq, int) else set()
        want |= {'TODO_%02d' % t['todoIndex'] for t in st.get('todos', []) if isinstance(t.get('todoIndex'), int)}
    return [(k, t) for k, t in (lines or []) if any(k.endswith(w) for w in want) and t]


def masked_hits(cands, lines):
    """names (id -> rows) found in the lines, testing longer names first and masking them out of the text"""
    res = {}
    order = sorted(cands, key=lambda n: -len(tc[n]))
    for k, t in lines:
        for n in order:
            nm = tc[n]
            if len(nm) >= 2 and nm in t:
                res.setdefault(n, []).append(k)
                t = t.replace(nm, '\u0000')
    return res


def other_monsters(lines, keep):
    """TC monster names (>= 3 chars) in the step text that are not the candidate's own text (longest first, masked)"""
    found = set()
    for k, t in lines:
        for nm in LONG:
            if nm in t:
                if not keep or (nm not in keep and keep not in nm):   # the species word of the candidate (沙蠕蟲 / 巨型沙蠕蟲) is consistent
                    found.add(nm)
                t = t.replace(nm, '\u0000')
    return sorted(found)


_npc_long = sorted({t for t in _npc if len(t) >= 3 and t not in by_text}, key=len, reverse=True)
DEFEAT = re.compile(r'(擊敗|打倒|討伐|擊退)了?')


def defeated_person(lines, keep=None):
    """the step text says a person (ENpcResident name with no BNpcName row) was defeated, e.g. 65768 擊敗了形跡可疑的農婦: the displayed
    monster name is then not established by the pairing alone"""
    hits = set()
    for k, t in lines:
        for m in DEFEAT.finditer(t):
            rest = t[m.end():m.end() + 20]
            for nm in _npc_long:
                if rest.startswith(nm):
                    if not keep or nm not in keep:   # 盧恩族 / 蜥蜴人族 is the race word of the candidate's own name
                        hits.add(nm)
                    break
    return sorted(hits)


def step_of(q, seq):
    return next((s for s in records[str(q)]['steps'] if s.get('seq') == seq), {})


# ---- hold-out for S: every kill that already has a BNpcName (records + E25-C bindings)
hold = []
for q in records.values():
    for st in q.get('steps', []):
        for k in st.get('kill') or []:
            if k.get('bnpcNameId') and k.get('bnpcBaseId'):
                hold.append((q['questId'], st.get('seq'), k['bnpcBaseId'], k['bnpcNameId'], 'records ' + str(k.get('bnpcNameLabel'))))
for b in kb['bindings']:
    hold.append((b['questId'], b['seq'], b['bnpcBaseId'], b['bnpcNameId'], 'E25-C ' + b['tier']))
hold = list({(a, b_, c): (a, b_, c, d, e) for a, b_, c, d, e in hold}.values())
ho = collections.Counter(); ho_mis = []
for q, seq, base, name, src in hold:
    s1 = sole(base)
    if s1 is None:
        ho['no sole pairing'] += 1
    elif s1 == name:
        ho['agree'] += 1
    else:
        ho['MISMATCH'] += 1; ho_mis.append(dict(questId=q, seq=seq, bnpcBaseId=base, named=name, namedText=tc.get(name), sole=s1, soleText=tc.get(s1), source=src))

rows = collections.OrderedDict()
for x in rep:
    if x.get('name_result') not in ('none', 'several'):
        continue
    rows.setdefault((x['questId'], x['seq'], x['bnpcBaseId'], x['layoutLevelRow']), x)
texts, out = {}, []
for (q, seq, base, lrow), x in rows.items():
    if q not in texts:
        texts[q] = quest_text(q)
    lines, src = texts[q]
    st = step_of(q, seq)
    ts = set(x.get('territories') or [])
    for k in st.get('kill') or []:
        if k.get('bnpcBaseId') == base and (k.get('layoutLevelRowDetail') or {}).get('territoryId'):
            ts.add(k['layoutLevelRowDetail']['territoryId'])
    P = pairs.get(base, {})
    sc = scoped(lines, st, seq)
    e1s = masked_hits([n for n in P if tc.get(n)], sc)
    if not e1s:
        sc = sc + scoped(lines, st, seq, after=True)
        e1s = masked_hits([n for n in P if tc.get(n)], sc)
    e1q = masked_hits([n for n in P if tc.get(n)], lines or [])
    e2 = {}
    nat = records[str(q)]['nativeId'].split('_')[0].lower()
    for val, en in sap.get(nat, []):
        if val in (base, lrow):
            for n in P:
                if gar_en.get((base, n)) == en:
                    e2[n] = '%s Enemy = %d // %s' % (nat, val, en)
    zones = {place_of.get(t) for t in ts}
    e3 = {n: sorted(gar_zone[(base, n)]) for n in P if gar_zone.get((base, n), set()) & zones}
    s1 = sole(base)
    others = other_monsters(sc, tc.get(s1) if s1 else None) + ['defeated person ' + x for x in defeated_person(sc + scoped(lines, st, seq, after=True), tc.get(s1) if s1 else None)]
    decision, decided, tier, why = 'none', None, None, ''
    if len(e1s) == 1:
        decided = next(iter(e1s)); decision = 'bind'; tier = 'T1 local quest text (step-scoped) + pairing'
        why = 'step text %s names %s; pairing: %s' % (e1s[decided], tc[decided], '; '.join(P[decided][:2]))
    elif len(e1s) > 1:
        decision = 'several'; why = 'step text names several paired monsters %s' % {tc[n]: v for n, v in e1s.items()}
    elif s1 is not None and not others and not (e2 and s1 not in e2):
        decided = s1; decision = 'bind-sole'; tier = 'T3 community (Garland sole pairing), INFERRED'
        why = 'Garland knows only BNpcName %d for BNpcBase %d (%s)' % (s1, base, '; '.join(x for x in P.get(s1, [])[:2]))
    elif s1 is not None:
        decision = 'candidate'; why = 'sole pairing %d %s, but %s' % (s1, tc[s1], ('step text names ' + ','.join(others)) if others else 'Sapphire comment disagrees')
    else:
        decision = 'candidate' if (e1q or e3) else 'none'
        why = 'no step-scoped text hit and %d Garland pairs' % len(gpairs.get(base, ()))
    out.append(dict(questId=q, quest=records[str(q)]['name'], nativeId=records[str(q)]['nativeId'], group=x['group'], seq=seq, bnpcBaseId=base, layoutLevelRow=lrow,
                    todoIndex=x.get('todoIndex'), territories=sorted(ts), e25cResult=x['name_result'], textSheet=src,
                    pairs={str(n): dict(name=tc[n], evidence=v[:3]) for n, v in P.items()},
                    E1_step={str(n): dict(name=tc[n], rows=v) for n, v in e1s.items()}, E1_quest={str(n): dict(name=tc[n], rows=v[:4]) for n, v in e1q.items()},
                    E2_sapphire={str(n): v for n, v in e2.items()}, E3_garlandZone={str(n): dict(name=tc[n], zones=v) for n, v in e3.items()},
                    sole=s1, stepNamesOtherMonsters=others, decision=decision, bnpcNameId=decided, name=tc.get(decided) if decided else None, tier=tier, why=why))
# a quest whose text shows that one of its steps' opponents with this BNpcBase is a disguised person: the other steps with the same base
# share that doubt (65768 seq 1 says only 送貨員)
flag = {(o['questId'], o['bnpcBaseId']) for o in out if any(x.startswith('defeated person') for x in o['stepNamesOtherMonsters'])}
for o in out:
    if o['decision'] == 'bind-sole' and (o['questId'], o['bnpcBaseId']) in flag:
        o.update(decision='candidate', bnpcNameId=None, name=None, tier=None, why='sole pairing %d, but another step of this quest with the same BNpcBase names a defeated person' % o['sole'])
c = collections.Counter(o['decision'] for o in out)
json.dump(dict(schema='e25d-kill-evidence/2', generatedBy='work/e25d/tools/kill_evidence.py', counts=dict(c),
               soleHoldout=dict(counts=dict(ho), mismatches=ho_mis, note='every kill that already has a BNpcName (records + E25-C bindings), deduplicated by (quest, seq, base)'),
               rows=out), open(ROOT + '/work/e25d/out/kill-evidence.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('distinct kills', len(out), dict(c))
print('hold-out', dict(ho))
for m in ho_mis[:40]:
    print('  MIS', m)
