"""Prepare the two bounded Copperbell districts used by Windcut Quarry."""
import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'asset_formats'))
from terrain_manifest import parse
from prepare_town_district import floor_triangles, sample


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('cache', 'dotnet', 'bridge', 'scene-bridge', 'sqpack'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    cache = args.cache.resolve()
    cache.mkdir(parents=True, exist_ok=True)
    base = 'bg/ffxiv/wil_w1/dun/w1d1'
    bg = cache / 'bg-native.json'
    if not bg.exists():
        subprocess.run([args.dotnet, args.scene_bridge, args.sqpack, base + '/level/bg.lgb', bg], check=True)
    terrain = cache / 'terrain/native-lumina.mdl'
    if not terrain.exists():
        subprocess.run([args.dotnet, args.bridge, args.sqpack, base + '/bgplate/terrain.tera',
                        terrain.parent, '--raw'], check=True)
    scene = json.loads(bg.read_text('utf-8-sig'))
    scenery = scene['instances']
    plates = parse(terrain.read_bytes(), base + '/bgplate/terrain.tera')['instances']
    districts = {}
    for district, center in [('forecourt', [22, -38, 113]), ('ridge', [-99, -57.88, 10])]:
        nearby = [item for item in scenery if item.get('modelPath') and not item.get('festivalId') and not item.get('temporary')
                  and math.dist(item['matrix'][12:15], center) < 34]
        nearby += [plate for plate in plates if max(abs(plate['matrix'][12] - center[0]),
                                                    abs(plate['matrix'][14] - center[2])) <= 42]
        lights = [{'id': item['id'], 'matrix': item['matrix'], 'native': item['nativeData']}
                  for item in scene['environments'] if item['type'] == 'LayLight'
                  and math.dist(item['matrix'][12:15], center) < 32]
        districts[district] = {'sourcePath': base, 'center': center, 'instances': nearby, 'lights': lights}
    selection = [item for region in districts.values() for item in region['instances']]
    selected = cache / 'selected-models.json'
    selected.write_text(json.dumps({'instances': selection}), 'utf-8')
    converter = Path(__file__).with_name('convert_scene_models.py')
    subprocess.run([sys.executable, converter, selected, '--cache', cache / 'models',
                    '--dotnet', args.dotnet, '--bridge', args.bridge, '--sqpack', args.sqpack,
                    '--limit', str(len({item['modelPath'] for item in selection}))], check=True)
    lookup = json.loads((cache / 'models/model-lookup.json').read_text('utf-8'))
    missing = {item['modelPath'] for item in selection if lookup.get(item['modelPath'], {}).get('status') != 'converted'}
    if missing:
        raise RuntimeError('Missing district models: ' + ', '.join(sorted(missing)))
    # The combat authority moves in a plane. Check the entire legal arena
    # against the exported terrain before publishing the new district anchors.
    for district, region in districts.items():
        cx, cy, cz = region['center']
        triangles = floor_triangles([i for i in region['instances'] if '/bgplate/' in i['modelPath']], lookup)
        heights = [sample(triangles, cx + x/2, cz + z/2, cy)
                   for z in range(-19, 20) for x in range(-21, 22)]
        if any(h is None or abs(h - cy) > .08 for h in heights):
            raise ValueError('Source floor diverges from combat surface: ' + district)
        region['floorCheck'] = {'samples': len(heights), 'halfWidth': 10.5, 'halfDepth': 9.5,
                                'minimum': min(heights), 'maximum': max(heights)}
        (cache / (district + '.json')).write_text(json.dumps(region, indent=2), 'utf-8')


if __name__ == '__main__':
    main()
