"""E25-C step 3: NPC placement files for the territories the 2.0 / class quests need but data/original-client/npcs/ does not have.

Reuses the lane-world-data pipeline unchanged (work/lane-world-data/tools/build_npcs_world.py; same builder as the installed 128-183 files):
  - territories it already built (work/lane-world-data/out/npcs/<T>.json; MERGE.md step 1, never installed) are taken as they are;
  - 351 (l1e1, 石之家) and 395 (r1e2): source rows from work/e25c/tools/npc_src_build.py (E25-C copy of the lane build_npcs.py, two bgs only),
    then build_npcs_world.build(T) with CFG[T] = (bg, 'single' when the bg holds one TerritoryType, else 'level' = Level-sheet membership).
Only territories named by a placement blocker of an in-scope quest are produced (no full scan).  Output: work/e25c/out/npcs/<T>.json;
`--write` installs new files into data/original-client/npcs/ (never overwrites an existing file; atomic).
Also writes data/original-client/quests/npc-placements-e25c.json: per quest actor (issuer / receiver / step target) the placement that the
generator gate needs, with the Quest-sheet listener spawn window (actorSpawnSeq / actorDespawnSeq) as the quest condition."""
import json, os, re, sys, collections, shutil
ROOT = 'D:/Download/remake'
sys.path.insert(0, ROOT + '/work/lane-world-data/tools')
import common as C  # noqa: E402
import build_npcs_world as W  # noqa: E402

OUT = ROOT + '/work/e25c/out/'
NPCS = ROOT + '/data/original-client/npcs/'
records = json.load(open(ROOT + '/work/quest-data/cache/records.json', encoding='utf-8'))
cov = json.load(open(ROOT + '/work/e25c/out/coverage-base.json', encoding='utf-8'))
scope = {r['questId'] for r in cov['quests']}

# 1. which territories / ENpcs the scoped quests need that the installed files lack
installed = {int(os.path.basename(f)[:-5]) for f in os.listdir(NPCS) if f[:-5].isdigit()}
placed = collections.defaultdict(set)
for t in installed:
    for n in json.load(open(NPCS + '%d.json' % t, encoding='utf-8'))['npcs']:
        placed[n['enpcBaseId']].add(t)
need = collections.defaultdict(set)   # territory -> enpc ids
for q in scope:
    r = records.get(str(q))
    if not r:
        continue
    acts = [r.get('issuer') or {}, r.get('receiver') or {}] + [a for s in r['steps'] for a in s.get('actors', []) if a.get('kind') == 'ENpcResident' and a.get('role') in ('target', 'issuer', 'area-target')]
    for a in acts:
        if a.get('id') and a.get('territoryId') and a['territoryId'] not in placed.get(a['id'], set()):
            need[a['territoryId']].add(a['id'])
print('territories needed', {t: len(v) for t, v in sorted(need.items())})

# 2. build / collect the files
W.OUT = C.OUT = C.Path(OUT)          # lane builder writes OUT / "npcs" / "<T>.json"
os.makedirs(OUT + 'npcs', exist_ok=True)
NEW_BG = {351: 'l1e1', 395: 'r1e2'}
src_dir = OUT + 'npc-src/'
for t, bg in NEW_BG.items():
    if os.path.exists(src_dir + bg + '.json'):
        d = json.load(open(src_dir + bg + '.json', encoding='utf-8'))
        W._src[bg] = (d, C.Path(src_dir + bg + '.json'))
        W.CFG[t] = (bg, 'single' if len(d['territoryTypes']) == 1 else 'level')
made, notes = {}, {}
for t in sorted(need):
    if t in installed:
        notes[t] = 'file installed already; actors missing from it (variant / Level row elsewhere)'
        continue
    lane = ROOT + '/work/lane-world-data/out/npcs/%d.json' % t
    if os.path.exists(lane):
        shutil.copy2(lane, OUT + 'npcs/%d.json' % t); made[t] = 'work/lane-world-data/out/npcs (lane build, MERGE.md step 1)'
    elif t in W.CFG:
        try:
            W.build(t); made[t] = 'build_npcs_world.build(%d) with %s' % (t, W.CFG[t])
        except Exception as e:  # noqa: BLE001
            notes[t] = 'build failed: %r' % e
    else:
        notes[t] = 'no source bg configured'
# 3. per-actor placements for the generator gate (+ quest spawn window)
rows, missing = [], []
for t, ids in sorted(need.items()):
    p = OUT + 'npcs/%d.json' % t
    doc = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else None
    by = {}
    for n in (doc or {}).get('npcs', []):
        by.setdefault(n['enpcBaseId'], n)
    for e in sorted(ids):
        n = by.get(e)
        if n:
            rows.append(dict(enpcBaseId=e, name=n.get('name'), territory=t, levelRow=(n.get('levelRow') or {}).get('row'), position=n.get('position'),
                             spawn=n.get('spawn'), evidence='data/original-client/npcs/%d.json (%s)' % (t, made.get(t, 'installed'))))
        else:
            lv = [(k, r) for k, r in C.level_by(t, 8) if r['object'] == e]
            missing.append(dict(enpcBaseId=e, territory=t, levelRows=[k for k, _ in lv], why=notes.get(t) or 'not in the built file'))
cond = []
for q in sorted(scope):
    r = records.get(str(q))
    for row in (r or {}).get('listenerParamsRaw') or []:
        if 1000000 <= row['listener'] < 2000000 and (row['actorSpawnSeq'] or row['actorDespawnSeq'] not in (0, 255)):
            cond.append(dict(questId=q, enpcBaseId=row['listener'], spawnAtSeq=row['actorSpawnSeq'], despawnAtSeq=row['actorDespawnSeq'], evidence='client-sheet Quest listener row %d' % row['index']))
doc = dict(schema='e25c-npc-placements/1', generatedBy='work/e25c/tools/npc_placements.py', builtTerritories=made, notes={str(k): v for k, v in notes.items()},
           placements=rows, missing=missing, questConditional=cond,
           questConditionalNote='Quest sheet listener rows: the ENpc is present from sequence actorSpawnSeq until actorDespawnSeq (255 = to the end). '
                                'Layer-level phase gating of the placement files (spawn.questIds) is separate (lane builder).')
tmp = ROOT + '/data/original-client/quests/npc-placements-e25c.json.tmp'
json.dump(doc, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
os.replace(tmp, ROOT + '/data/original-client/quests/npc-placements-e25c.json')
print('built', made, 'notes', notes, 'placements', len(rows), 'missing', len(missing), 'conditional rows', len(cond))
if '--write' in sys.argv:
    for t in made:
        dst = NPCS + '%d.json' % t
        if os.path.exists(dst):
            continue
        shutil.copy2(OUT + 'npcs/%d.json' % t, dst + '.e25c.tmp'); os.replace(dst + '.e25c.tmp', dst)
        print('installed', dst)
