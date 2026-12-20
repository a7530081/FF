"""Publish only SHA-matched local caches; no program or scene from an archive runs here."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
CACHE = ROOT / 'work/codex/cache/territories'
SUITE = ROOT / 'work/e27/suite/results'
SOURCES = (
    'data/territories/served-expected-sb.json', 'data/territories/served-index-xter-shb.json',
    'data/original-client/ew-territories/served-index-ew.json', 'data/territories/served-index-dt.json')
DUTIES = {1062: 27, 1063: 32, 1067: 66, 281: 72, 374: 77, 377: 79, 426: 84}
ARCADE = {144: ('w1eb', 'round25-event'), 388: ('w1ed', 'round25-challenge')}


def require(condition, label):
    if not condition:
        raise ValueError(label)


def clean(path):
    require(path.is_relative_to(ROOT) and path.resolve() == path and not path.is_symlink(), 'redirected path')
    return path


def read(path):
    return json.loads(clean(path).read_bytes().decode('utf-8-sig'))


def digest(path):
    with clean(path).open('rb') as fp:
        return hashlib.file_digest(fp, 'sha256').hexdigest()


def sources():
    evidence = read(HERE.parent / 'territory-candidates/evidence.json')
    indices = {f: read(ROOT / f)['territories'] for f in SOURCES}
    result = {}
    for row in evidence['regions']:
        tid, bg, kind = row['territory'], row['bg'], row['kind']
        index, src = next((index, table[bg]) for index, table in indices.items() if bg in table)
        use = src['intendedUse']
        projected = next((src[k] for k in ('expectedServedWhenBaked', 'intendedServed', 'wouldServe', 'servedIfBaked')
                          if src.get(k)), None)
        require(src['territoryId'] == tid and kind == projected and
                (kind == 'indoor' or (kind, use) in (('town', 0), ('field', 1))), 'zone mismatch')
        result[tid] = dict(territoryId=tid, bgName=bg, bgPath='bg/' + src['bgPath'], kind=kind,
                           placeName=src['placeName'], source=index, sites=[], exits=[])
    for link in evidence['links']:
        if link['origin'] in result and link['destination'] in result and link['symmetricExit']:
            result[link['origin']]['exits'].append({k: link[k] for k in
                                                  ('exit', 'destination', 'pop', 'returnPop', 'symmetricExit')})
    for row in evidence['single'] + evidence['double']:
        for p in row['sites']:
            if p['territory'] in result:
                result[p['territory']]['sites'].append(dict(id=p['instance'], base=p['npc'], quest=row['id']))
    for tid, cfc in DUTIES.items():
        src = f'data/original-client/duties/cfc-{cfc}.json'
        doc = read(ROOT / src)
        duty, marker = doc['duty'], doc['entrance']['marker']
        require(duty['cfc'] == cfc and duty['territoryType'] == tid and '2000182' in marker['kind'], 'duty identity')
        result[tid] = dict(territoryId=tid, bgName=duty['bg'], kind='instance', placeName=duty['placeName'],
                           source=src, cfc=cfc, exits=[],
                           sites=[dict(id=marker['instanceId'], base=2000182, xyz=marker['position'])])
    for tid, (bg, directory) in ARCADE.items():
        src = f'work/codex/systems/gold-saucer/{directory}/verified.json'
        doc = read(ROOT / src)
        sites = [dict(id=p.get('instance', p.get('placement')), base=p['object'], xyz=p['xyz']) for p in doc['points'] if p['kind'] == 45]
        place = doc['place'] if tid == 388 else next(r['name'] for r in read(ROOT / 'data/territories/travel-index.json')['aetherytes']
                                                    if r['territoryId'] == 144 and r['aetheryteId'] == 62)
        result[tid] = dict(territoryId=tid, bgName=bg, kind='indoor', placeName=place,
                           bgPath='bg/ffxiv/wil_w1/evt/' + bg, source=src, exits=[], sites=sites)
    return result


def check_sites(row, marks):
    tid = row['territoryId']
    npc = tid not in DUTIES and tid not in ARCADE
    key = 'eventNpcs' if npc else 'eventObjects'
    if npc:
        doc = read(ROOT / f'data/original-client/npcs/{tid}.json')
        require(doc['territory'] == tid, 'NPC territory mismatch')
        npcs = {n['instanceId']: n for n in doc['npcs']}
    for p in row['sites']:
        m = [x for x in marks.get(key, []) if x['InstanceId'] == p['id']]
        if npc:
            site = npcs[p['id']]
            require(site['enpcBaseId'] == p['base'] and
                    any(h.get('questId') == p['quest'] for h in site['handlers']), 'NPC assignment')
            p['xyz'] = site['position']
        if len(m) != 1:
            p['match'] = False
            continue
        data = m[0]['nativeData']['ParentData']
        base = data['ParentData']['BaseId'] if npc else data['BaseId']
        p['match'] = base == p['base'] and math.dist(m[0]['position'], p['xyz']) < .02


def install(base, row, approved):
    bg, tid = row['bgName'], row['territoryId']
    require(re.fullmatch(r'[a-z][0-9][a-z][0-9a-z]', bg), 'invalid bg')
    stage = read(base / 'stage.json')
    manifest = read(base / 'collision/manifest.json')
    doc = read(base / 'scene/markers.json')
    require(stage['territoryId'] == tid and stage['bgName'] == bg == manifest['bgName'] and
            tid in manifest['territoryIds'] and tid in doc['territoryTypes'] and
            doc['bg'] == stage['bgPath'] == manifest['bgPath'] == row.get('bgPath', doc['bg']) and
            doc['bg'].endswith('/'+bg), 'identity')
    # The indoor inn uses object surfaces only. Only its exact absent terrain-list
    # reference is accounted for. Never drop unresolved mesh or tile sources.
    no_tiles = tid == 844 and stage['unresolvedSources'] == 1 and (
        manifest['excluded'].get('noTerrainTilesListPcbAbsent') ==
        dict(count=1, ids=['bg/ex3/01_nvt_n4/evt/n4e1/collision/list.pcb']) and
        manifest['counts']['trianglesByKind'] == {'mesh-instance':2580, 'analytic-bgpart':48})
    discrepancy = [{
        'file': 'bg/ex5/02_ykt_y6/fld/y6f1/collision/y6f1_a0_tbl03.pcb',
        'sourceSha256': 'd8edf259dd715e435e67a92fb09e2b74cd436b9f5f53e016270a46ebf765837e',
        'headerFaces': 664, 'indexedFaces': 656}]
    require(approved['bgName'] == bg and approved['kind'] == row['kind'] and
            approved.get('cfc') == row.get('cfc') and approved['bgPath'] == doc['bg'] and
            approved['triangles'] == stage['triangles'], 'unreviewed identity')
    require(stage.get('exceptions', []) == (discrepancy if tid == 1187 else []), 'source exception')
    require(stage['bridgeErrors'] == 0 and (stage['unresolvedSources'] == 0 or no_tiles) and
            stage['triangles'] == manifest['counts']['triangles'] > 0 and
            stage['collisionSha256'] == manifest['pack']['sha256'], 'conversion')
    row.update(bgPath=doc['bg'], triangles=stage['triangles'])
    marks = doc['markers']
    review_marks(row, marks)
    for kind, rel, limit in [('marker', 'scene/markers.json', 32), ('collision', 'collision/collision.rcol', 256)]:
        src, dest = clean(base / rel), clean(CACHE / bg / rel)
        size, sha = src.stat().st_size, stage[kind+'Sha256']
        require(0 < size <= limit*1024*1024 and size == approved[kind+'Bytes'] and
                digest(src) == sha == approved[kind+'Sha256'], 'stage digest')
        if not dest.exists():
            dest.parent.mkdir(parents=True, exist_ok=True)
            with src.open('rb') as source, clean(dest).open('xb') as target:
                shutil.copyfileobj(source, target, length=1<<20)
        require(dest.stat().st_size == size and digest(dest) == sha, 'local cache conflict')
        row.update({kind+'Bytes': size, kind+'Sha256': sha})


def review_marks(row, marks):
    tid = row["territoryId"]
    check_sites(row, marks)
    # Quests and battle-only layers must never become general arrival candidates.
    row['pops'] = [m['InstanceId'] for m in marks.get('popRanges', [])
                   if not m['effectiveTemporary'] and not m['effectiveFestivalId'] and (
                       m['layerFile'] == 'planmap' and m['layer'].lower().startswith(
                           ('lvd_zone', 'lvd_aetheryte', 'lvd_townportal'))
                       # 815 uses the literal LVD_Aethryte. Restrict it to the three
                       # verified public crystal slots in the local ShB travel sheet.
                       or tid == 815 and m['layerFile'] == 'planmap' and m['layer'] == 'LVD_Aethryte'
                       and m['layerId'] == 246675 and m['InstanceId'] in (7981395, 7981400, 8044006)
                       or tid == 844 and m['layer'] == 'PUB_POPRANGE' and m['InstanceId'] == 7878732)]
    if tid in ARCADE:
        arrivals = {
            131177: (388, 5448900, 109831),
            131178: (144, 5448873, 105800),
            131179: (144, 5649379, 111256),
            131180: (144, 5649379, 111256),
            131181: (144, 5649379, 111256)}
        routes = read(ROOT / 'data/original-client/travel/warps.json')['warps']
        for warp, (zone, pop, layer) in arrivals.items():
            if zone != tid:
                continue
            record, = (w for w in routes if w['warpRow'] == warp)
            mark, = (m for m in marks['popRanges'] if m['InstanceId'] == pop)
            require(record['destTerritory'] == tid and record['popRange'] == pop and
                    mark['layerId'] == layer and not mark['effectiveFestivalId'] and
                    not mark['effectiveTemporary'], 'arcade arrival mismatch')
            if pop not in row['pops']:
                row['pops'].append(pop)
    row['triggers'] = [e['InstanceId'] for e in marks.get('exits', [])
                       if e['layerFile'] == 'planmap' and e['trigger']['enabled']
                       and not e['effectiveTemporary'] and not e['effectiveFestivalId']
                       and e['destination'].get('paired')]


def approved_catalog():
    approved_bytes = clean(HERE / 'packs.json').read_bytes().replace(b'\r\n', b'\n')
    require(hashlib.sha256(approved_bytes).hexdigest() == '934c88439e996a4eaf73b888d2c4be5115234285ff77d17f54896df7739878ed', 'catalog changed')
    catalog = json.loads(approved_bytes)
    require(catalog['schema'] == 1, 'schema')
    expected = {r['territoryId']: r for r in catalog['packs']}
    require(len(expected) == len(catalog['packs']), 'duplicate record')
    return expected


def review_local(records, expected):
    for tid, row in records.items():
        approved = expected[tid]
        bg = row['bgName']
        require(bg == approved['bgName'] and re.fullmatch(r'[a-z][0-9][a-z][0-9a-z]', bg) and
                row['kind'] == approved['kind'] and row['source'] == approved['source'] and
                row.get('cfc') == approved.get('cfc'), 'wrong usage')
        for kind, rel in [('marker', 'scene/markers.json'), ('collision', 'collision/collision.rcol')]:
            file = clean(CACHE / bg / rel)
            length = row[kind+'Bytes'] = approved[kind+'Bytes']
            sha = row[kind+'Sha256'] = approved[kind+'Sha256']
            require(file.stat().st_size == length and digest(file) == sha, 'cache digest')
        row['triangles'] = approved['triangles']
        doc = read(CACHE / bg / 'scene/markers.json')
        require(tid in doc['territoryTypes'] and doc['bg'] == approved['bgPath'] == row.get('bgPath', doc['bg']), 'identity')
        row['bgPath'] = doc['bg']
        review_marks(row,doc['markers'])
    # Keep the review reproducible regardless of dictionary insertion order.
    return [{k: row[k] for k in [*expected[tid], 'triggers']} for tid, row in sorted(records.items())]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('stages', nargs='*')
    parser.add_argument('--session', required=True)
    args = parser.parse_args()
    require(re.fullmatch(r'ground-[0-9a-f]{32}', args.session), 'invalid probe name')
    session = clean(ROOT / 'work/codex/cache/terrain-checks' / args.session)
    require(session.is_dir(), 'missing session')
    keys = ['work/codex/cache/territories/x/scene/markers.json', 'work/codex/cache/territories/x/collision/collision.rcol']
    check = subprocess.run(['git', 'check-ignore', '--', *keys], cwd=ROOT, capture_output=True, text=True, check=True)
    require(check.stdout.splitlines() == keys, 'cache not ignored')
    roots = []
    for name in args.stages:
        require(re.fullmatch('geometry-[a-z0-9_]{8}', name), 'bad stage name')
        roots.append(clean(SUITE / name / 'travel/cache'))
    expected = approved_catalog()
    records = sources()
    require(records.keys() == expected.keys(), 'territory set')
    accepted = [] if roots else review_local(records, expected)
    for tid, row in (sorted(records.items()) if roots else []):
        candidates = [d/row['bgName'] for d in roots if (d/row['bgName']/'stage.json').is_file()]
        if not candidates:
            continue
        require(len(candidates) == 1, 'duplicate stages')
        if tid != 844 and read(candidates[0]/'stage.json')['unresolvedSources']:
            print('unresolved', tid)
            continue
        install(candidates[0],row,expected[tid])
        print('verified', tid, row['bgName'], len(row['sites']), 'sites')
        accepted.append(row)
    require(accepted, 'no staged packs')
    with (session / 'inputs.json').open('x', encoding='utf-8') as f:
        json.dump(accepted, f, ensure_ascii=False)


if __name__ == '__main__':
    main()
