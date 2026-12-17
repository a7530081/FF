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
    parser.add_argument('zones', nargs='+', type=int, choices=tuple(MAPS))
    zones = parser.parse_args().zones
    require(len(set(zones)) == len(zones), 'duplicate zone')
    require(RESULTS.is_dir() and RESULTS.resolve() == RESULTS, 'missing or redirected output root')
    require(NATIVE.is_dir(), 'native input unavailable')
    scratch = Path(tempfile.mkdtemp(dir=RESULTS, prefix='geometry-'))
    print('Stage', scratch.relative_to(ROOT).as_posix(), flush=True)
    os.environ.update(BLK_ROOT=str(ROOT), FFXIV_SQPACK=str(NATIVE),
                      TEMP=str(scratch), TMP=str(scratch), TMPDIR=str(scratch),
                      DOTNET_CLI_HOME=str(scratch / 'dotnet-home'), DOTNET_NOLOGO='1',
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
    for name in ('territories/served-expected-sb.json', 'territories/served-index-xter-shb.json',
                 'original-client/ew-territories/served-index-ew.json', 'territories/served-index-dt.json'):
        source = json.loads((ROOT / 'data' / name).read_text('utf-8'))['territories']
        for bg, row in source.items():
            if bg not in MAPS.values():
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
        bg = MAPS[zone]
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
            require(meta[bg]['territoryId'] == zone and path == 'bg/' + meta[bg]['bgPath'],
                    f'indexed territory mismatch for {zone}')
    binaries = scratch / 'bin'
    build(binaries)
    common.SCENE_BRIDGE = binaries / 'SceneBridge.dll'
    pcb.BRIDGE_DLL = binaries / 'CollisionBridge.dll'
    pcb.DOTNET10_HOME = scratch / 'dotnet-home'
    pcb.RAW = scratch / 'raw'
    pcb.TERRITORIES = common.TERRITORIES = scratch / 'travel/cache'
    print('Bridges ready', flush=True)
    def stage(zone):
        begin = time.monotonic()
        bg = MAPS[zone]
        folder = pcb.TERRITORIES / bg
        print('Baking', zone, bg, flush=True)
        counts = markers.bake(scratch, bg)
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
        if zone == 281:
            pcb.decode_list = lambda raw: [] if raw == EMPTY_LIST else decode(raw)
        try:
            collision = bake_collision.bake(str(zone))
        finally:
            pcb.decode_list, pcb.decode = decode, standard
        if exceptions:
            require(len(exceptions) == 1 and collision['sources'][TABLE_MESH]['sha256'] == TABLE_HASH,
                    'unexpected mesh substitution')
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
        require('exits' in counts and 'popRanges' in counts, 'required marker categories')
        require(counts['popRanges'] or zone in (1067, 377), 'missing arrival markers')
        require(sha(pack) == collision['pack']['sha256'] and collision['counts']['triangles'] > 0,
                'invalid pack')
        require(not checks['decodeErrors'] and checks['allBytesConsumed'] and
                collision['counts']['tiles'] == collision['counts']['listEntries'] and
                not collision['excluded'].get('tileMissingOrUndecodable'), 'invalid or missing tile/PCB')
        require(not checks['bridgeErrors'] and not checks['tileVerticesOutsideListBounds']
                and not checks['floatVerticesOutsideNodeBounds'], 'collision geometry validation')
        require(not checks['bridgeMissing'] or
                zone == 844 and checks['bridgeMissing'] == [doc['bg'] + '/collision/list.pcb']
                and collision['counts']['tiles'] == 0, 'unresolved native collision source')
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

    report = {'staged': [], 'failed': []}
    for zone in zones:
        try:
            report['staged'].append(stage(zone))
        except (Exception, SystemExit) as exc:
            report['failed'].append(zone)
            print('FAILED', zone, type(exc).__name__, str(exc)[:550], flush=True)
    (scratch/'summary.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    if report['failed']:
        raise SystemExit('Not staged: ' + str(report['failed']))


if __name__ == '__main__':
    run()
