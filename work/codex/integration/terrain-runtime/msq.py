"""Validate the batch MSQ terrain against local native data, without player IO.

Review only builds private inputs from fresh stages. The normal installer can
rename a reviewed package on the same volume. It never replaces existing files.
"""
import argparse
from collections import defaultdict
import hashlib
import json
import math
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path[:0] = [str(HERE), str(ROOT / 'tools/territory')]
from stage import CACHE, SOURCES, SUITE, approved_catalog, clean, digest, read, require
from stage_expansion_geometry import MSQ, MSQ_SIBLINGS, WALL_HASH, WALL_MESH

OLD = {180:'s1f6', 398:'d2f1', 399:'d2f2', 402:'a2f2', 428:'r2e3', 463:'d2e3', 478:'d2t1'}
OLD_CACHE = ROOT / 'state/conversion-cache/territories'
HW = 'data/original-client/e27-xter-hw/served-expected.json'
MSQ_ROOT = ROOT / 'data/story/msq/quests'
EXTRA = OLD | MSQ
# Only these three rooms have no general warp. Both adjacent quest scripts
# explicitly reference the same release/arrival ID. No generic duty spawn.
STORY_POP = {1161:(9903525,'QST_AktKmk101',70271,70272),
              1254:(11053172,'QST_KinGmg103_002',70782,70783),
              1274:(11557727,'QST_KinGmh106_005',70840,70841)}
ROOMS = {428:{'mesh-instance':674},
         786:{'mesh-instance':584,'collisionbox-shape':2},
         1220:{'mesh-instance':1356},
         744:{'mesh-instance':376,'analytic-bgpart':484},
         987:{'mesh-instance':1971,'analytic-bgpart':252,'collisionbox-shape':12}}
INDEX_HASH = '66063f20c9da8d1a1c2d9337c2b9ee0e0baaed6ca55137567b6f04a5e8d8b485'


# At this later batch, eight more rooms appear after acceptance. Only the
# pinned intermediate or reporting visit and its native, script-bound arrivals
# can extend the index. An alternate-use model is never treated as a duty.
VISITS = {
    428: {67774: (1,)},
    737: {68508: (5,), 69918: (2,)},
    738: {68502: (2,4)},
    786: {68610: (5,)},
    918: {69305: (255,)},
    1160: {70274: (2,4)},
    1206: {70396: (5,)},
    1220: {70481: (6,)}}


def later_sites(sites):
    folder = ROOT / 'data/original-client/quests/msq-batch'
    quests = {q['id']:q for f in sorted(folder.glob('?x.json')) for q in read(f)['quests']}
    for t,visits in VISITS.items():
        require(t not in sites, 'a later site was also an issuer')
        for q, seqs in visits.items():
            story = read(MSQ_ROOT / f'{q}.json')
            name, = {r['name'] for r in story['territories'] if r['id']==t}
            for seq in seqs:
                step, = [s for s in quests[q]['steps'] if s['seq']==seq]
                require(not step['block'] and step['op']==('complete' if seq==255 else 'talk'),
                        f'{q}/{seq}: unresolved scene')
                p, = step['sites']
                require(p['territory']==t and p['kind']=='npc', 'unexpected place or object')
                sites[t].append(dict(quest=q,seq=seq,base=p['actor'],id=p['instance'],
                                     xyz=p['position'],place=name))


# Shared-model areas have generic LVD_zone entries for their duty sibling.
# Prefer event-script arrivals, then only the explicit warps to this territory.
EVENTS = {1056:(70065,70066,70070,70071), 1089:(70128,70129), 1119:(70210,70211)}


def later_arrivals(tid, marks, warps):
    # A model's town portal, replay or duty spawn cannot stand in for a
    # scripted destination. Match both the local story row and script define.
    native = {r['InstanceId']:r for r in marks['popRanges']
              if not r['effectiveTemporary'] and not r['effectiveFestivalId'] and r['layer'].startswith('QST_')}
    allowed = set()
    for q in (EVENTS[tid] if tid in EVENTS else VISITS[tid]):
        story = read(MSQ_ROOT / f'{q}.json')
        defs = read(ROOT / f'data/story/scenes/{q}.json')['defines']
        found = {row['value'] for row in story['questParams']
                 if row['instruction'].startswith('POPRANGE') and row['value'] in native
                 and defs[row['instruction']]['value']==row['value']}
        require(found, f'{q}: no matching arrival')
        allowed.update(found)
    explicit = (set(native) & warps[tid]) - allowed if tid in EVENTS else set()
    return sorted(allowed) + sorted(explicit)


def assignments():
    # Freeze the cohort at the existing baseline. Other batches can grow without
    # silently changing the terrain contract.
    ids = read(HERE.parent / 'story-coverage/counts.json')['ids']
    lane = ROOT / 'data/original-client/quests'
    all_ids = {int(p.stem) for p in lane.glob('e28-xdef-*/*.json') if p.stem.isdigit()}
    previous = {67984,67985,67988,67990,67992,67998,68007,68053,68057,68063,
                68067,68075,68077,68081,68877,69298,69937,70287,70416}
    target = (all_ids - previous - set(ids['expansion_trial'])) | set(ids['host_deny']) | {66726,66897,66992}
    stamp = hashlib.sha256(','.join(map(str,sorted(target))).encode()).hexdigest()
    require(stamp == '53035985e1628edcbf6dcfdc3db666beae0bc920a68eb3351f139be9dc31ff8c', 'cohort drift')
    sites = defaultdict(list)
    for q in sorted(target):
        quest = read(MSQ_ROOT / f'{q}.json')
        npc = quest['issuer']
        p = npc['placement']
        require(quest['id'] == q and npc['id'] == p['object'] and
                ((p['levelType'],npc['kind']) == (8,'ENpcResident') or
                 (q,p['levelType'],npc['kind']) == (69312,45,'EObj')), f'{q}: wrong issuer')
        sites[p['territoryId']].append(dict(quest=q,base=npc['id'],id=p['levelId'],xyz=p['position'],
                                             place=p['territoryName']))
    later_sites(sites)
    return sites


def metadata():
    rows = {}
    for name in (*SOURCES, HW):
        for bg, rec in read(ROOT/name)['territories'].items():
            if bg in EXTRA.values():
                require(bg not in rows or all(rows[bg].get(k)==rec.get(k) for k in
                      ('territoryId','intendedUse','bgPath','siblingUses')), 'ambiguous background')
                rows[bg] = rec
    rows['s1f6'] = dict(territoryId=180,bgPath='ffxiv/sea_s1/fld/s1f6',intendedUse=1)
    return rows


def terrain(folder, tid, bg, info, sites):
    doc = read(folder / 'scene/markers.json')
    src = read(folder / 'collision/manifest.json')
    kind = info['intendedUse']
    require(info['territoryId'] == MSQ_SIBLINGS.get(tid,tid), f'{tid}: terrain identity')
    if tid in MSQ_SIBLINGS:
        require(kind == {737:29,1220:10}.get(tid,3) and info['siblingUses'][str(tid)] == 15, 'unexpected sibling use')
        kind = 15
    require(tid in doc['territoryTypes'] and tid in src['territoryIds'] and src['bgName'] == bg and
            doc['bg'] == src['bgPath'] == 'bg/' + info['bgPath'] and doc['bg'].endswith('/'+bg), bg)
    row = dict(territoryId=tid,bgName=bg,bgPath=doc['bg'],kind={0:'town',1:'field',15:'indoor'}[kind],
               placeName=sites[0]['place'],cache='existing' if tid in OLD else 'expansion',
               triangles=src['counts']['triangles'])
    require(all(p['place'] == row['placeName'] for p in sites), 'conflicting place names')
    valid = src['validation']
    missing = []
    if tid in ROOMS:
        missing.append(doc['bg']+'/collision/list.pcb')
        require(src['excluded']['noTerrainTilesListPcbAbsent'] == dict(count=1,ids=missing) and
                src['counts']['trianglesByKind'] == ROOMS[tid], 'indoor terrain discrepancy')
    require(valid['allBytesConsumed'] and not valid['decodeErrors'] and not valid.get('bridgeErrors')
            and valid.get('bridgeMissing',[]) == missing and row['triangles'] > 0, f'{tid}: conversion failed')
    for key, rel, limit in [('marker','scene/markers.json',32), ('collision','collision/collision.rcol',283 if tid==1191 else 256)]:
        file = clean(folder / rel)
        size = file.stat().st_size
        require(0 < size <= limit<<20, f'{tid}: invalid {key} size')
        row[key+'Bytes'] = size
        row[key+'Sha256'] = digest(file)
    require(src['pack']['sha256'] == row['collisionSha256'], f'{tid}: bad collision digest')
    if tid not in OLD:
        stage = read(folder/'stage.json')
        exceptions = [dict(file=WALL_MESH,sourceSha256=WALL_HASH,headerFaces=135,indexedFaces=134)] if tid==400 else []
        require(not stage['bridgeErrors'] and stage['unresolvedSources'] == len(missing)
                and stage.get('exceptions',[]) == exceptions
                and all(row[k] == stage[k] for k in ('territoryId','bgName','bgPath','triangles',
                                                     'markerSha256','collisionSha256')), f'{tid}: stage changed')
    return row, doc['markers']


def check_sites(tid, bg, marks, sites):
    entries = read(ROOT / f'data/original-client/npcs/{tid}.json')
    require(entries['territory'] == tid and entries['bg'] == bg, f'{tid}: NPC territory')
    for p in sites:
        p.pop('place')
        q = p['quest']
        eobj = q == 69312
        candidates = [m for m in entries['eobjs' if eobj else 'npcs'] if m['instanceId']==p['id']
                      and m['eobjBaseId' if eobj else 'enpcBaseId']==p['base']]
        require(len(candidates)==1 and math.dist(candidates[0]['position'],p['xyz']) <= .02 and
                (eobj or any(h.get('questId')==q for h in candidates[0]['handlers'])), f'{q}: placement')
        matches = [m for m in marks.get('eventObjects' if eobj else 'eventNpcs',[]) if m['InstanceId']==p['id']]
        if len(matches) != 1:
            p['match'] = False
            continue
        native = matches[0]['nativeData']['ParentData']
        base = native['BaseId'] if eobj else native['ParentData']['BaseId']
        p['match'] = (p['base']==base and math.dist(matches[0]['position'],p['xyz']) <= .02)


def allowed_pops(tid, marks, warps):
    if tid in VISITS or tid in EVENTS:
        return later_arrivals(tid,marks,warps)
    story_id = None
    if tid in STORY_POP:
        story_id, layer, prior, current = STORY_POP[tid]
        for q, token in ((prior,'POPRANGE1'),(current,'POPRANGE0')):
            quest = read(MSQ_ROOT / f'{q}.json')
            defs = read(ROOT / f'data/story/scenes/{q}.json')['defines']
            require(defs[token]['value'] == story_id and
                    any(x['instruction']==token and x['value']==story_id for x in quest['questParams']),
                    'event transition mismatch')
    pops = []
    for p in marks.get('popRanges',[]):
        if p['effectiveTemporary'] or p['effectiveFestivalId']:
            continue
        value, name = p['InstanceId'], p['layer'].lower()
        if story_id:
            ok = value==story_id and p['layer']==layer
        else:
            ok = (p['layerFile']=='planmap' and name.startswith(('lvd_zone','lvd_aetheryte','ldv_aetheryte','lvd_townportal'))
                  or value in warps[tid] or name.startswith(('qst_warp','qst_common','pub_poprange')))
        if ok:
            pops.append(value)
    require(len(set(pops))==len(pops) and pops, f'{tid}: no unique arrivals')
    return sorted(pops)


def add_edges(rows, triggers):
    # Only native planmap exits with an exact enabled inverse and both actual
    # pop ranges are candidates. The host then probes both trigger volumes.
    choices = defaultdict(list)
    for tid, exits in triggers.items():
        for e in exits:
            d = e['destination']
            if (e['layerFile']!='planmap' or not e['trigger']['enabled'] or e['effectiveTemporary']
                    or e['effectiveFestivalId'] or not d.get('paired') or d['territoryType'] not in rows):
                continue
            dest = d['territoryType']
            if tid==dest or not (tid in EXTRA or dest in EXTRA):
                continue
            pop, home = d['popRange']['InstanceId'], d.get('returnInstanceId')
            if pop!=d.get('destInstanceId') or pop not in rows[dest]['pops'] or home not in rows[tid]['pops']:
                continue
            choices[tid,dest,pop,home].append(e['InstanceId'])
    for (tid,dest,pop,home), e in sorted(choices.items()):
        back = choices.get((dest,tid,home,pop),[])
        if len(e)==len(back)==1:
            rows[tid]['triggers'].append(e[0])
            rows[tid]['exits'].append(dict(exit=e[0],destination=dest,pop=pop,returnPop=home,symmetricExit=back[0]))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--session', required=True)
    parser.add_argument('--review', action='store_true')
    parser.add_argument('stages', nargs='*')
    args = parser.parse_args()
    require(re.fullmatch('ground-[0-9a-f]{32}', args.session), 'invalid session')
    session = clean(ROOT / 'work/codex/cache/terrain-checks' / args.session)
    require(session.is_dir() and not (session/'inputs.json').exists(), 'expected a new session')
    approved = {}
    if not args.review:
        index = clean(HERE/'msq-packs.json').read_bytes().replace(b'\r\n',b'\n')
        require(hashlib.sha256(index).hexdigest()==INDEX_HASH, 'MSQ terrain index changed')
        approved = {r['territoryId']:r for r in json.loads(index)['packs']}
        require(approved.keys()==EXTRA.keys(), 'incomplete pinned catalog')
    roots = []
    for name in args.stages:
        require(re.fullmatch('geometry-[a-z0-9_]{8}', name), 'bad stage')
        roots.append(clean(SUITE / name / 'travel/cache'))
    warps = defaultdict(set)
    for warp in read(ROOT / 'data/original-client/travel/warps.json')['warps']:
        warps[warp['destTerritory']].add(warp['popRange'])
    sites, sources, rows, triggers, moves = assignments(), metadata(), {}, {}, []
    for tid,bg in sorted(EXTRA.items()):
        dest = clean((OLD_CACHE if tid in OLD else CACHE) / bg)
        candidates = [dest] if dest.is_dir() else []
        if tid in MSQ:
            candidates += [clean(folder/bg) for folder in roots if (folder/bg/'stage.json').is_file()]
        require(len(candidates)==1, f'{tid}: expected one source')
        base, = candidates
        row, marks = terrain(base,tid,bg,sources[bg],sites[tid])
        if not args.review:
            require(all(v==approved[tid][k] for k,v in row.items()), f'{tid}: unapproved bytes or identity')
        if base != dest:
            require(not dest.exists() and {p.relative_to(base).as_posix() for p in base.rglob('*')
                    if clean(p).is_file()}=={'scene/markers.json','collision/collision.rcol',
                                             'collision/manifest.json','stage.json'}, 'unexpected stage files')
            moves.append((base,dest,row))
        check_sites(tid,bg,marks,sites[tid])
        row.update(sites=sites[tid], pops=allowed_pops(tid,marks,warps), exits=[], triggers=[],
                   folder=base.relative_to(ROOT).as_posix())
        rows[tid], triggers[tid] = row, marks['exits']
    require(sum(len(r['sites']) for r in rows.values()) == 333, 'assignment count changed')

    # Only include existing public maps with new peers. Do not broaden their
    # arrival selection or grant visits. They are already pinned by packs.json.
    for tid,orig in approved_catalog().items():
        if orig['kind']=='instance':
            continue
        folder = clean(CACHE/orig['bgName'])
        file = clean(folder/'scene/markers.json')
        require(digest(file)==orig['markerSha256'], 'old scene drift')
        marks = read(file)['markers']
        rows[tid] = dict(territoryId=tid,bgName=orig['bgName'],bgPath=orig['bgPath'],
                         kind=orig['kind'],cache='peer',sites=[],pops=orig['pops'],
                         exits=[],triggers=[],folder=folder.relative_to(ROOT).as_posix())
        triggers[tid] = marks['exits']
    add_edges(rows,triggers)
    for tid in list(rows):
        if tid not in EXTRA:
            if not rows[tid]['exits']:
                del rows[tid]
            else:
                require(digest(CACHE / rows[tid]['bgName'] / 'collision/collision.rcol') ==
                        approved_catalog()[tid]['collisionSha256'], 'old collision drift')
    if not args.review:
        for base,dest,row in moves:
            # All identities and pinned content hashes checked before any rename.
            # Stages and the cache are local to the same drive.
            require(not dest.exists() and base.drive==dest.drive and
                    base.is_relative_to(SUITE) and dest.parent==CACHE, 'unsafe promotion')
            base.rename(dest)
            row['folder'] = dest.relative_to(ROOT).as_posix()
    with clean(session/'inputs.json').open('x',encoding='utf-8') as out:
        json.dump([rows[t] for t in sorted(rows)],out,ensure_ascii=False)
    print(f'Validated {len(EXTRA)} local packs, {len(rows)-len(EXTRA)} peers, 333 assignments')


if __name__=='__main__':
    main()
