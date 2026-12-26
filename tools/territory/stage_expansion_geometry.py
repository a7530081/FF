"""Stage reviewed native terrain packs in a fresh, ignored suite folder.

Usage from the repository root, with the existing NumPy-capable Python:
    python -I -B -X utf8 tools/territory/stage_expansion_geometry.py 635 612 620
No install, network, model conversion or mutation of the main territory catalog.
The two existing single-file readers are built from project source using the
local compiler and the same Lumina assembly already shipped with the project.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[2]
ENGINE = ROOT / 'work/engine_route'
TOOLS = ROOT / 'tools'
RESULTS = ROOT / 'work/e27/suite/results'
MAPS = {
    635: 'g3t1', 612: 'g3f1', 620: 'g3f2', 614: 'e3f2', 622: 'e3f3', 628: 'e3t1',
    621: 'g3f3', 817: 'n4f5', 815: 'n4f3', 819: 'n4t1', 844: 'n4e1',
    959: 'u5f1', 962: 'k5t1', 963: 'm5t1', 1185: 'y6t1', 1188: 'y6f2', 1190: 'x6f1', 1187: 'y6f1',
    144: 'w1eb', 388: 'w1ed', 1062: 'r1d3', 1063: 'l1d1', 1067: 'f1fa',
    281: 'o1fa', 374: 'f1fb', 377: 'r1fc', 426: 'z1e9',
}
# Native layouts for outstanding MSQ issuers. Seven event territories share a
# separate background, but retain their own use-15 territory and their own layers.
MSQ = {
    737: 'g3d2', 738: 'g3e6', 786: 'e3ee', 918: 'n4da', 1160: 'm5e7', 1206: 'y6e3', 1220: 'x6fa',
    400: 'd2f3',
    613: 'e3f1', 639: 'e3e1', 681: 'e3e5', 744: 'e3e7', 759: 'e3ec', 829: 'g3e7',
    813: 'n4f1', 814: 'n4f2', 816: 'n4f4', 818: 'n4f6', 820: 'n4t2',
    956: 'k5f1', 957: 'm5f1', 958: 'm5f2', 960: 'u5f2', 961: 'n5f1',
    987: 'k5e1', 1024: 'm5e3', 1056: 'm5d4', 1077: 'z5e4', 1078: 'm5e4',
    1089: 'z5d1', 1119: 'm5d5', 1161: 'm5e5', 1162: 'z5e5', 1170: 'y6e1',
    1171: 'x6e1', 1186: 'x6t1', 1189: 'y6f3', 1191: 'x6f2', 1192: 'x6f3',
    1207: 'x6e2', 1254: 'x6d6', 1268: 'x6e8', 1274: 'x6e9', 1299: 'x6eb',
}
MSQ_SIBLINGS = {737:403,918:898,1220:1200,1056: 1050, 1089: 1070, 1119: 1097, 1254: 1242}
INSTANCES = {1062: 27, 1063: 32, 1067: 66, 281: 72, 374: 77, 377: 79, 426: 84}
ACTIVITIES = {144: 'round25-event', 388: 'round25-challenge'}
NATIVE = ROOT.parent / 'game/sqpack'
BRIDGES = {
    'SceneBridge': TOOLS / 'scene_bridge/Program.cs',
    'CollisionBridge': TOOLS / 'territory/collision_bridge/Program.cs',
}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def sha(file):
    with file.open('rb') as handle:
        return hashlib.file_digest(handle, 'sha256').hexdigest()


# TC o1fa has a 32-byte list with zero nodes. Lumina's list reader
# rejects zero, but the map still has native LGB collision instances.
EMPTY_LIST = bytes.fromhex('00000000ffff7f7fffff7f7fffff7f7fffff7fffffff7fffffff7fff00000000')


# Only this exact mesh has an unreliable aggregate count. The project Lumina
# PcbResourceFile reader independently returned [163, 162, 166, 165] faces.
TABLE_MESH = 'bg/ex5/02_ykt_y6/fld/y6f1/collision/y6f1_a0_tbl03.pcb'
TABLE_HASH = 'd8edf259dd715e435e67a92fb09e2b74cd436b9f5f53e016270a46ebf765837e'


# This single layout model has an aggregate count of 135 and a sum
# of 134 primitives in its nodes. The old pack omitted all eight instances.
WALL_MESH = 'bg/ex1/02_dra_d2/common/collision/d200_o1_wal1d.pcb'
WALL_HASH = '15f496e1e83ee11d6988c0201caf88cee5eed6c55f1452eb336dcccc98ed605d'


def observed_wall(data, standard):
    """Independently account for every node and every byte before decoding."""
    require(len(data) == 2160 and hashlib.sha256(data).hexdigest() == WALL_HASH, 'unreviewed wall')
    entry, version, _, header = struct.unpack_from('<4I', data)
    require(entry == 0 and version in (1,4) and header == 135, 'wall identity')
    queue, ranges, count = [16], {}, 0
    while queue:
        start = queue.pop()
        require(start not in ranges and start >= 16 and start + 48 <= len(data), 'wall node')
        left, right = struct.unpack_from('<ii', data, start+8)
        packed, faces, full = struct.unpack_from('<3H', data, start+40)
        end = start + 48 + 12*full + 6*packed + 12*faces
        require(end <= len(data), 'wall primitive bounds')
        ranges[start] = end
        count += faces
        queue.extend(start + d for d in (left, right) if d)
    stops = sorted(ranges)[1:] + [len(data)]
    for start, stop in zip(sorted(ranges), stops):
        end = ranges[start]
        require(0 <= stop - end < 16 and not any(data[end:stop]), 'wall alignment')
    require(count == 134, 'wall count')
    # Only the in-memory aggregate is substituted. The standard reader still
    # checks indices, lengths, finite bounds, materials and terminal padding.
    tris, mats, stats = standard(data[:12] + struct.pack('<I', count) + data[16:])
    require(stats['nodes'] == len(ranges) and stats['polygons'] == count and
            stats['floatVertsOutsideNodeBounds'] == 0, 'wall source checks')
    return tris, mats, stats


def observed_mesh(data, decode):
    """Verify the entire tree, decode each leaf with the standard PCB reader."""
    import numpy as np

    require(len(data) == 11728 and hashlib.sha256(data).hexdigest() == TABLE_HASH,
            'unreviewed mesh')
    require(struct.unpack_from('<4I', data) == (0, 1, 6, 664), 'mesh header')
    offsets = [16, 64, 112, 2928, 5840, 5888, 8880, len(data)]
    leaves = []
    for pos, end in zip(offsets, offsets[1:]):
        left, right = struct.unpack_from('<2i', data, pos + 8)
        packed, faces, full, _ = struct.unpack_from('<4H', data, pos + 40)
        size = 48 + 6 * packed + 12 * (full + faces)
        require(end - pos == (size + 15) // 16 * 16 and not any(data[pos + size:end]),
                'mesh alignment')
        if faces:
            require(left == right == 0, 'unexpected mesh branch')
            # A leaf is a standalone single-node PCB body; do not touch the
            # original bytes or turn off the normal parser's polygon checks.
            leaf = struct.pack('<4I', 0, 1, 0, faces) + data[pos:end]
            leaves.append(decode(leaf))
        else:
            require((pos, pos + left, pos + right) in
                    ((16, 64, 5840), (64, 112, 2928), (5840, 5888, 8880)), 'mesh tree')
    require([len(v[0]) for v in leaves] == [163, 162, 166, 165], 'mesh leaf count')
    stats = dict(version=1, nodes=7, headerNodes=6, polygons=656,
                 bytesConsumed=len(data)-10, bytes=len(data), alignmentPadding=10,
                 floatVertsOutsideNodeBounds=sum(v[2]['floatVertsOutsideNodeBounds'] for v in leaves))
    # The main reader traverses the second child first.
    return (np.concatenate([v[0] for v in reversed(leaves)]),
            np.concatenate([v[1] for v in reversed(leaves)]), stats)


def validate_arcade(zone, scene):
    name = ACTIVITIES[zone]
    source = ROOT / f'work/codex/systems/gold-saucer/{name}/verified.json'
    evidence = json.loads(source.read_text('utf-8'))
    machines = evidence.get('catalog', evidence)['machines']
    seen = set()
    for machine in machines.values():
        for instance in machine['placements']:
            pts = [p for p in evidence['points'] if p.get('placement', p.get('instance')) == instance]
            objs = [p for p in scene['eventObjects'] if p['InstanceId'] == instance]
            require(len(pts) == len(objs) == 1 and instance not in seen, 'arcade placement')
            obj, point = objs[0], pts[0]
            require(obj['nativeData']['ParentData']['BaseId'] == point['object'] == machine['object']
                    and obj['layerId'] == point['layer'] and math.dist(obj['position'], point['xyz']) < .002,
                    'arcade identity/position')
            seen.add(instance)
    require(len(seen) == {144: 8, 388: 4}[zone], 'arcade location count')


def build(folder):
    # The local .NET 10 folder is runtime-only. Use the existing SDK 8 Roslyn
    # compiler with the runtime's managed reference set. Never restore packages.
    runtime = ENGINE / 'dotnet10/shared/Microsoft.NETCore.App/10.0.15'
    compiler = ENGINE / 'dotnet/sdk/8.0.428/Roslyn/bincore/csc.dll'
    libraries = ENGINE / 'cane-bridge'
    folder.mkdir()
    implicit = folder / 'GlobalUsings.cs'
    implicit.write_text(''.join('global using System' + name + ';\n'
                                for name in ['', '.Collections.Generic', '.IO', '.Linq',
                                             '.Threading', '.Threading.Tasks']), encoding='utf-8')
    references = [runtime / (name + '.dll') for name in (
        'System.Private.CoreLib', 'System.Runtime', 'System.Console', 'System.Linq',
        'System.Collections', 'System.Collections.Concurrent', 'System.Collections.Immutable',
        'System.Memory', 'System.Numerics.Vectors', 'System.Runtime.Numerics', 'System.Text.Json',
        'System.Text.Encoding.Extensions', 'System.Security.Cryptography', 'System.IO',
        'System.IO.FileSystem', 'System.Text.RegularExpressions', 'System.Threading',
        'System.ObjectModel', 'System.Runtime.Extensions', 'netstandard')]
    for name in ('Lumina.dll', 'BCnEncoder.dll', 'Microsoft.Extensions.ObjectPool.dll',
                 'CommunityToolkit.HighPerformance.dll'):
        shutil.copyfile(libraries / name, folder / name)
        references.append(folder / name)
    for name, source in BRIDGES.items():
        if name == 'CollisionBridge':
            # Restrict the compatibility branch to the exact empty marker from the
            # local TC map. The original bridge source and the native bytes stay intact.
            text = source.read_text('utf-8-sig')
            anchor = 'if (listBytes != null)'
            require(text.count(anchor) == 1, 'collision bridge layout changed')
            adapted = ('if (listBytes != null && !(bg == "bg/ffxiv/ocn_o1/fld/o1fa" && '
                       f'listBytes.AsSpan().SequenceEqual(Convert.FromHexString("{EMPTY_LIST.hex()}"))))')
            source = folder / 'ReadCollision.cs'
            source.write_text(text.replace(anchor, adapted), encoding='utf-8')
        subprocess.run([ENGINE / 'dotnet/dotnet.exe', compiler, '-noconfig', '-nostdlib+',
                        '-nologo', '-langversion:12', '-nullable:enable', '-target:exe', '-optimize+',
                        '-deterministic+', '-out:' + name + '.dll',
                        *['-reference:' + str(ref) for ref in references], implicit, source],
                       cwd=folder, check=True, timeout=90)
        (folder / (name + '.runtimeconfig.json')).write_text(json.dumps({
            'runtimeOptions': {'tfm': 'net10.0', 'framework': {
                'name': 'Microsoft.NETCore.App', 'version': runtime.name}}}), encoding='utf-8')


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--msq', action='store_true', help='stage only the local MSQ issuer maps')
    parser.add_argument('zones', nargs='+', type=int, choices=tuple(MAPS | MSQ))
    options = parser.parse_args()
    zones = options.zones
    table = MSQ if options.msq else MAPS
    require(all(z in table for z in zones), 'do not mix ordinary and MSQ passes')
    require(len(set(zones)) == len(zones), 'duplicate zone')
    require(RESULTS.is_dir() and RESULTS.resolve() == RESULTS, 'missing or redirected output root')
    require(NATIVE.is_dir(), 'native input unavailable')
    scratch = Path(tempfile.mkdtemp(dir=RESULTS, prefix='geometry-'))
    print('Stage', scratch.relative_to(ROOT).as_posix(), flush=True)
    os.environ.update(BLK_ROOT=str(ROOT), FFXIV_SQPACK=str(NATIVE),
                      TEMP=str(scratch), TMP=str(scratch), TMPDIR=str(scratch),
                      DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(scratch / 'dotnet-home'), DOTNET_NOLOGO='1',
                      DOTNET_CLI_TELEMETRY_OPTOUT='1', DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1',
                      DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE='true', OPENBLAS_NUM_THREADS='1')
    sys.path[:0] = [str(TOOLS / 'territory'), str(TOOLS / 'job_audit')]
    from build_job_trials import TABLES, read_sheet
    import bake_collision
    import _pcb as pcb
    import _scene_common as common
    spec = importlib.util.spec_from_file_location('stage_markers',
        TOOLS / 'e27/blk_territories_arr/bake_scratch_markers.py')
    markers = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(markers)

    meta = {}
    for name in ('original-client/e27-xter-hw/served-expected.json', 'territories/served-expected-sb.json', 'territories/served-index-xter-shb.json',
                 'original-client/ew-territories/served-index-ew.json', 'territories/served-index-dt.json'):
        source = json.loads((ROOT / 'data' / name).read_text('utf-8'))['territories']
        for bg, row in source.items():
            if bg not in table.values():
                continue
            if bg in meta:
                require(all(meta[bg][key] == row[key] for key in ('territoryId','bgPath')),
                        f'conflicting territory sources for {bg}')
            else:
                meta[bg] = row
    rows = read_sheet(TABLES, 'TerritoryType').rows
    common.TERRITORY_CSV = scratch / 'territories.csv'
    with common.TERRITORY_CSV.open('x', encoding='utf-8', newline='') as handle:
        out = csv.writer(handle)
        out.writerow(['territory_id', 'bg_path', 'place_name'])
        for key, row in rows.items():
            if row.get('Column1'):
                bg = row['Column1'].split('/level/')[0].split('/')[-1]
                out.writerow([key, row['Column1'], meta.get(bg, {}).get('placeName', '')])
    for zone in zones:
        bg = table[zone]
        path, name, ids = pcb.resolve_territory(str(zone))
        require(name == bg and zone in ids and common.resolve_territory(str(zone)) == (path, bg, ids),
                f'territory mismatch for {zone}')
        if zone in INSTANCES:
            cfc = INSTANCES[zone]
            duty = json.loads((ROOT / f'data/original-client/duties/cfc-{cfc}.json').read_text('utf-8'))['duty']
            require((duty['cfc'], duty['territoryType'], duty['bg']) == (cfc, zone, bg), 'duty mismatch')
        elif zone in ACTIVITIES:
            placements = json.loads((ROOT / f'data/original-client/npcs/{zone}.json').read_text('utf-8'))
            require(placements['territory'] == zone and zone in placements['territoryTypes']
                    and path == 'bg/ffxiv/wil_w1/evt/' + bg, 'activity map mismatch')
        else:
            expected = MSQ_SIBLINGS.get(zone, zone)
            if zone in MSQ_SIBLINGS:
                require(meta[bg]['siblingUses'][str(zone)] == 15 and meta[bg]['intendedUse'] == {737:29,1220:10}.get(zone,3),
                        'unverified event sibling')
            require(meta[bg]['territoryId'] == expected and path == 'bg/' + meta[bg]['bgPath'],
                    f'indexed territory mismatch for {zone}')
    binaries = scratch / 'bin'
    build(binaries)
    common.SCENE_BRIDGE = binaries / 'SceneBridge.dll'
    pcb.BRIDGE_DLL = binaries / 'CollisionBridge.dll'
    pcb.DOTNET10_HOME = scratch / 'dotnet-home'
    pcb.RAW = scratch / 'raw'
    pcb.TERRITORIES = common.TERRITORIES = scratch / 'travel/cache'
    print('Bridges ready', flush=True)
    def stage(zone, staging):
        begin = time.monotonic()
        bg = table[zone]
        folder = pcb.TERRITORIES / bg
        print('Baking', zone, bg, flush=True)
        counts = markers.bake(staging, bg)
        print('Markers', zone, counts, flush=True)
        decode, standard = pcb.decode_list, pcb.decode
        exceptions = []
        if zone == 1187:
            def decode_mesh(raw):
                if len(raw) == 11728 and hashlib.sha256(raw).hexdigest() == TABLE_HASH:
                    exceptions.append({'file': TABLE_MESH, 'sourceSha256': TABLE_HASH,
                                       'headerFaces': 664, 'indexedFaces': 656})
                    return observed_mesh(raw, standard)
                return standard(raw)
            pcb.decode = decode_mesh
        if zone == 400:
            def decode_wall(raw):
                if len(raw)==2160 and hashlib.sha256(raw).hexdigest()==WALL_HASH:
                    exceptions.append({'file': WALL_MESH, 'sourceSha256': WALL_HASH,
                                       'headerFaces': 135, 'indexedFaces': 134})
                    return observed_wall(raw, standard)
                return standard(raw)
            pcb.decode = decode_wall
        if zone == 281:
            pcb.decode_list = lambda raw: [] if raw == EMPTY_LIST else decode(raw)
        try:
            collision = bake_collision.bake(str(zone))
        finally:
            pcb.decode_list, pcb.decode = decode, standard
        if zone in (400, 1187):
            mesh, digest = (WALL_MESH, WALL_HASH) if zone==400 else (TABLE_MESH, TABLE_HASH)
            require(len(exceptions) == 1 and collision['sources'][mesh]['sha256'] == digest,
                    'unexpected mesh substitution')
        if zone == 400:
            require(collision['counts']['triangles'] == 1070128 + 8*134,
                    'the wall instances are not the only change')
        scene = folder / 'scene/markers.json'
        pack = folder / 'collision/collision.rcol'
        doc = json.loads(scene.read_text('utf-8'))
        checks = collision['validation']
        require(zone in doc['territoryTypes'] and doc['bg'] == collision['bgPath'] and
                zone in collision['territoryIds'] and collision['bgName'] == bg, 'pack identity')
        if zone in ACTIVITIES:
            validate_arcade(zone, doc['markers'])
        if zone in INSTANCES:
            cfc = INSTANCES[zone]
            duty = json.loads((ROOT / f'data/original-client/duties/cfc-{cfc}.json').read_text('utf-8'))
            point = duty['entrance']['marker']
            matches = [obj for obj in doc['markers']['eventObjects'] if obj['InstanceId'] == point['instanceId']]
            require(len(matches) == 1 and matches[0]['nativeData']['ParentData']['BaseId'] == 2000182
                    and math.dist(matches[0]['position'], point['position']) < .002, 'duty entrance mismatch')
            if zone in (1067, 377) and 'popRanges' not in doc['markers']:
                # The original layout and all four native layers agree there are
                # no PopRanges here. Preserve an empty list, never synthesize a spawn.
                require(duty['layout']['popRanges'] == [] and not counts.get('exits'), 'unexpected arena')
                doc['markers']['popRanges'] = []
                counts['popRanges'] = doc['counts']['popRanges'] = 0
                scene.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding='utf-8')
        if zone in MSQ:
            n = sum(1 for key in ('eventNpcs', 'eventObjects') if counts.get(key))
            require(n > 0, 'missing interaction markers')
        require('exits' in counts and 'popRanges' in counts, 'required marker categories ' + str(counts)[:390])
        require(counts['popRanges'] or zone in (1067, 377), 'missing arrival markers')
        require(sha(pack) == collision['pack']['sha256'] and collision['counts']['triangles'] > 0,
                'invalid pack')
        require(not checks['decodeErrors'] and checks['allBytesConsumed'] and
                collision['counts']['tiles'] == collision['counts']['listEntries'] and
                not collision['excluded'].get('tileMissingOrUndecodable'), 'invalid or missing tile/PCB: ' + str(checks['decodeErrors'])[:220])
        require(not checks['bridgeErrors'] and not checks['tileVerticesOutsideListBounds']
                and not checks['floatVerticesOutsideNodeBounds'], 'collision geometry validation')
        # Some small interiors are entirely placed meshes. A missing tile
        # list alone is admissible there. Missing geometry is never ignored.
        missing_list = doc['bg'] + '/collision/list.pcb'
        indoor = zone in MSQ and meta[bg].get('siblingUses', {}).get(str(zone)) == 15
        if not indoor and zone in MSQ and meta[bg]['territoryId'] == zone:
            indoor = meta[bg]['intendedUse'] == 15
        require(not checks['bridgeMissing'] or
                (zone == 844 or indoor) and checks['bridgeMissing'] == [missing_list] and
                collision['excluded'].get('noTerrainTilesListPcbAbsent') == {'count':1, 'ids':[missing_list]} and
                collision['counts']['tiles'] == 0 and collision['counts']['trianglesByKind'].get('mesh-instance', 0)>0,
                'unresolved native collision source: ' + str(checks['bridgeMissing'])[:180])
        record = {'territoryId': zone, 'bgName': bg, 'bgPath': doc['bg'], 'markers': counts,
                  'exceptions': exceptions,
                  'markerSha256': sha(scene), 'collisionSha256': sha(pack),
                  'triangles': collision['counts']['triangles'], 'seconds': round(time.monotonic() - begin, 2),
                  'bridgeErrors': len(checks['bridgeErrors']), 'unresolvedSources': len(checks['bridgeMissing']),
                  'toolInputs': {p.relative_to(ROOT).as_posix(): sha(p) for p in
                                 (*BRIDGES.values(), ENGINE / 'cane-bridge/Lumina.dll')}}
        (folder / 'stage.json').write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')
        print('STAGED', zone, record['triangles'], record['seconds'], record['bridgeErrors'],
              record['unresolvedSources'], flush=True)
        return record


    def compact(zone):
        # Use one private scratch per territory. Only the two runtime files
        # and the small verification reports survive a successful conversion.
        require(shutil.disk_usage(scratch).free >= 30 * 1024**3, 'low space')
        target = scratch / 'travel/cache' / MSQ[zone]
        require(not target.exists() and target.resolve() == target, 'unsafe output')
        with tempfile.TemporaryDirectory(dir=scratch, prefix='work-') as tmp:
            isolated = Path(tmp)
            require(isolated.resolve() == isolated and isolated.parent == scratch, 'unsafe staging')
            pcb.RAW = isolated / 'raw'
            pcb.TERRITORIES = common.TERRITORIES = isolated / 'travel/cache'
            record = stage(zone, isolated)
            output = pcb.TERRITORIES / MSQ[zone]
            for rel in ('stage.json', 'collision/manifest.json', 'collision/collision.rcol', 'scene/markers.json'):
                src = output / rel
                dst = target / rel
                require(src.is_file() and src.resolve() == src and dst.resolve() == dst and not dst.exists(),
                        'unexpected intermediate')
                dst.parent.mkdir(parents=True, exist_ok=True)
                src.rename(dst)
            return record

    report = {'staged': [], 'failed': []}
    for zone in zones:
        try:
            report['staged'].append(compact(zone) if options.msq else stage(zone, scratch))
        except (Exception, SystemExit) as exc:
            report['failed'].append(zone)
            print('FAILED', zone, type(exc).__name__, str(exc)[:550], flush=True)
    (scratch/'summary.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    if report['failed']:
        raise SystemExit('Not staged: ' + str(report['failed']))


if __name__ == '__main__':
    run()
