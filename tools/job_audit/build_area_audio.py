"""Read the local territory music assignments and decode the tracks used in play."""
import argparse
import json
import subprocess
from pathlib import Path
import numpy as np
from build_dungeon_audio import fingerprint, ogg_metadata, read_sheet, source_field


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('source', 'schemas', 'sqpack', 'dotnet', 'bridge'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--scene-bridge', type=Path)
    args = parser.parse_args()
    project = Path(__file__).resolve().parents[2]
    destination = project / 'state/conversion-cache/audio/areas'
    territories = read_sheet(args.source, 'TerritoryType')
    situations = read_sheet(args.source, 'BGMSituation', args.schemas)
    music = read_sheet(args.source, 'BGM', args.schemas)
    cues = {}
    assignments = [('system.character', 4, {
        'scene': 'character selection and creation',
        'sourceField': {'sheet': 'BGM', 'rowId': 4, 'name': 'File'},
        'recordedUsage': 'https://www.youtube.com/watch?v=OyklGmrMyxc'})]
    for cue, territory in [('town.uldah', 130), ('town.gridania', 132), ('town.limsa', 128), ('windcut.exploration', 1038),
                           ('field.134.battle', 134), ('field.140.battle', 140), ('field.148.battle', 148)]:
        source = source_field(territories, territory, 19, 5)
        situation = situations.rows[source['value']]
        track = situation['BattleID' if cue.endswith('.battle') else 'DaytimeID']
        assignments.append((cue, track, {'territoryId': territory, 'sourceField': source, 'situation': situation}))
    mounts = read_sheet(args.source, 'Mount', project/'tools/engine_route/travel_schemas')
    field=next(z for z in json.loads((project/'config/travel/fields.json').read_text('utf-8')) if z['id']==140)
    layer=field['sourceRegion']['territoryBg'].split('/level/')[0]+'/level/planevent.lgb'
    layout_path=destination/'western-thanalan-planevent.json'
    scene=args.scene_bridge or project/'tools/scene_bridge/bin/Release/net10.0/SceneBridge.dll'
    subprocess.run([args.dotnet,scene,args.sqpack,layer,layout_path],check=True)
    layout=json.loads(layout_path.read_text('utf-8-sig'))
    marker=next(m for m in layout['markers'] if m.get('type')=='MapRangeBGM' and m['id'].endswith('/4083551'))
    if marker['shape']!='TriggerBoxShapeBox' or not marker['enabled'] or marker['temporary'] or marker['festivalId'] or marker['zoneInOnly']:
        raise ValueError('Western Thanalan native BGM trigger changed')
    x,y,z=field['sourceRegion']['center']
    width=field['halfWidth']
    inverse=np.linalg.inv(np.reshape(marker['matrix'],(4,4)))
    for dx in (-width,width):
        for dz in (-width,width):
            point=np.array([x+dx,y,z+dz,1])@inverse
            if np.max(np.abs(point[:3]))>=.5: raise ValueError('Playable field extends beyond verified daytime BGM trigger')
    situation=situations.rows[marker['situation']]
    assignments.append(('field.140.exploration',situation['DaytimeID'],{'territoryId':140,'sourceField':marker,
                        'layout':layer,'layoutSha256':layout['sources'][layer]['sha256'],'situation':situation}))
    for ride in json.loads((project/'config/travel/mounts.json').read_text('utf-8'))['mounts']:
        row = ride['id']
        track = mounts.rows[row]['RideBGM']
        assignments.append((f'mount.{row}', track, {'mountId': row, 'sourceField': {'sheet': 'Mount', 'rowId': row, 'name': 'RideBGM', 'value': track}}))
    for cue, track, provenance in assignments:
        native = music.rows[track]['File']
        local = destination / cue
        subprocess.run([args.dotnet, args.bridge, args.sqpack, native, local], check=True)
        report = json.loads((local / 'audio-evidence.json').read_text('utf-8-sig'))
        outputs = [item for item in report['outputs'] if item['status'] == 'container-decoded']
        if len(outputs) != 1 or report['nativePath'].lower() != native.lower():
            raise ValueError('Unexpected audio entry: ' + native)
        output = Path(outputs[0]['output'])
        if fingerprint(output)['sha256'] != outputs[0]['sha256']:
            raise ValueError('Audio hash mismatch: ' + native)
        cues[cue] = {'nativePath': native, 'bgmId': track, **provenance,
                     'output': output.relative_to(project).as_posix(), 'available': True,
                     'audio': ogg_metadata(output), 'sha256': outputs[0]['sha256'],
                     'sourceSha256': report['sourceSha256']}
    payload = json.dumps({'cues': cues}, ensure_ascii=False, indent=2) + '\n'
    (destination / 'music-bindings.json').write_text(payload, 'utf-8')
    (project / 'data/jobs/area-audio-sources.json').write_text(payload, 'utf-8')


if __name__ == '__main__':
    main()
