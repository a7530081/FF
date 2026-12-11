"""Bind local Toto-Rak music with source-column and Vorbis loop evidence."""
from pathlib import Path
import argparse
import json
import struct
from local_excel import read_sheet, fingerprint


def source_field(sheet, row_id, index, kind):
    column = next(c for c in sheet.columns if c['sourceColumn'] == index)
    if column['type'] != kind:
        raise ValueError(f'{sheet.name} source column {index} changed type')
    return {'sheet': sheet.name, 'rowId': row_id, **column,
            'value': sheet.rows[row_id][column['name']]}


def ogg_metadata(path):
    data = path.read_bytes()
    packets, packet, offset, final_granule = [], bytearray(), 0, 0
    while offset < len(data):
        if data[offset:offset+5] != b'OggS\0':
            raise ValueError('Invalid Ogg page')
        segments = data[offset+26]
        laces = data[offset+27:offset+27+segments]
        body = offset+27+segments
        for size in laces:
            packet.extend(data[body:body+size]); body += size
            if size < 255:
                if len(packets) < 3: packets.append(bytes(packet))
                packet.clear()
        granule = struct.unpack_from('<Q', data, offset+6)[0]
        if granule != 0xffffffffffffffff: final_granule = granule
        offset = body
    if packet or len(packets) < 3 or packets[0][:7] != b'\x01vorbis' or packets[1][:7] != b'\x03vorbis':
        raise ValueError('Missing Vorbis headers')
    sample_rate = struct.unpack_from('<I', packets[0], 12)[0]
    comment = packets[1]
    position = 7
    def string():
        nonlocal position
        length = struct.unpack_from('<I', comment, position)[0]; position += 4
        value = comment[position:position+length].decode('utf-8'); position += length
        return value
    vendor = string()
    count = struct.unpack_from('<I', comment, position)[0]; position += 4
    tags = [string() for _ in range(count)]
    values = dict(tag.split('=', 1) for tag in tags if '=' in tag)
    loop = None
    if 'LoopStart' in values and 'LoopEnd' in values:
        start, end = int(values['LoopStart']), int(values['LoopEnd'])
        if not 0 <= start < end <= final_granule:
            raise ValueError('Invalid source loop range')
        loop = {'startSample': start, 'endSample': end, 'startSeconds': start/sample_rate,
                'endSeconds': end/sample_rate, 'endWithinOneSampleOfEos': abs(end-final_granule) <= 1,
                'source': 'original Vorbis comments; not SCD byte offsets'}
    return {'sampleRate': sample_rate, 'channels': packets[0][11], 'totalSamples': final_granule,
            'durationSeconds': final_granule/sample_rate, 'vendor': vendor, 'tags': tags, 'loop': loop}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--schemas', type=Path, required=True)
    parser.add_argument('--project', type=Path, default=Path(__file__).resolve().parents[2])
    args = parser.parse_args()
    project = args.project.resolve()
    t = read_sheet(args.source, 'TerritoryType')
    c = read_sheet(args.source, 'ContentFinderCondition')
    i = read_sheet(args.source, 'InstanceContent')
    b = read_sheet(args.source, 'BGM', args.schemas)
    s = read_sheet(args.source, 'BGMSituation', args.schemas)
    # These original EXH column IDs are independently documented by SaintCoinach.
    # Do not apply a modern full-sheet physical schema: TC differs even at equal counts.
    territory = source_field(c, 1, 1, 5)
    content = source_field(c, 1, 3, 5)
    link_type = source_field(c, 1, 2, 3)
    assert territory['value'] == 1039 and content['value'] == 1 and link_type['value'] == 1
    area_music = source_field(t, territory['value'], 19, 5)
    instance_music = source_field(i, content['value'], 4, 5)
    victory_music = source_field(i, content['value'], 5, 5)
    situation = s.rows[area_music['value']]
    assert situation['DaytimeID'] == situation['NightID']
    music_ids = {'exploration': situation['DaytimeID'], 'battle': situation['BattleID'],
                 'victory': victory_music['value']}
    cache = project/'state/conversion-cache/audio/totorak'
    bindings = {}
    for cue, bgm_id in music_ids.items():
        row = b.rows[bgm_id]
        binding = {'bgmId': bgm_id, 'nativePath': row['File'], 'bgmRow': row, 'available': False}
        report = cache/cue/'audio-evidence.json'
        if report.exists():
            audio = json.loads(report.read_text('utf-8-sig'))
            assert audio['nativePath'].lower() == row['File'].lower()
            outputs = [r for r in audio['outputs'] if r['status'] == 'container-decoded']
            assert len(outputs) == 1
            output = outputs[0]; path = Path(output['output'])
            assert fingerprint(path)['sha256'] == output['sha256']
            binding.update(available=True, output=path.relative_to(project).as_posix(),
                           sourceSha256=audio['sourceSha256'], sha256=output['sha256'],
                           audio=ogg_metadata(path))
        bindings[cue] = binding
    result = {
        'schemaVersion': 1, 'territoryId': territory['value'], 'contentFinderConditionId': 1,
        'instanceContentId': content['value'], 'sourceFields': [territory, content, link_type, area_music, instance_music, victory_music],
        'bgmSituation': {'rowId': area_music['value'], **situation}, 'cues': bindings,
        'sources': [item for sheet in [t,c,i,b,s] for item in sheet.sources],
        'schemas': [fingerprint(path) for path in args.schemas.glob('*') if path.is_file()],
        'references': [
            'https://github.com/xivapi/SaintCoinach/tree/master/SaintCoinach/Definitions',
            'https://github.com/xivdev/EXDSchema/tree/83e965d091116f895d5b17573cc5d12909a5f407',
            'https://github.com/vgmstream/vgmstream/blob/master/src/meta/sqex_scd.c'],
        'routingPolicy': 'Use territory battle cue for this reconstructed combat route; exact original per-boss event music overrides remain unverified.',
        'limitations': ['InstanceContent BGM is zero here; no specific boss track is asserted.',
                         'Source SCD loop offsets are bytes. Only Vorbis comments define playable sample loops.',
                         'No loop tags means one-shot playback; source native silence/restart scheduling remains unverified.',
                         'Local TC InstanceContent/ContentFinderCondition/TerritoryType must not use the complete modern physical-column schema.']}
    cache.mkdir(parents=True, exist_ok=True)
    (cache/'music-bindings.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (project/'data/jobs/totorak-audio-sources.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({cue:{k:v for k,v in binding.items() if k in ['nativePath','available','audio']} for cue,binding in bindings.items()},ensure_ascii=False))


if __name__ == '__main__': main()
