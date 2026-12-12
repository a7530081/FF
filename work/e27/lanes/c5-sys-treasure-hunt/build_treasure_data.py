"""c5-sys-treasure-hunt: builds data/original-client/e27-sys-treasure-hunt/treasure-g1.json from the read-only TC named_tables
(EXD via tools/store/exdio.py; column names from the R10 schema JSON, physical type/offset re-checked against the EXH).
Usage: python -I -B -X utf8 build_treasure_data.py OUT.json   (writes only OUT.json)."""
import hashlib, json, re, struct, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools' / 'store'))
from exdio import EXD, Exh, load_page, read_col  # noqa: E402
SCH = ROOT.parent / 'FINAL FANTASY XIV TC' / 'FFXIV_TW73_R10_2026-12-10' / 'legacy' / 'r6' / 'catalog' / 'schema'

def schema(sheet):
    return {f['name']: f for f in json.loads((SCH / (sheet + '.json')).read_bytes())['fields']}

def rows(sheet, fields, keys):
    h = Exh(sheet); s = schema(sheet); idx = []
    for f in fields:
        c = s[f]['original_index']
        if h.cols[c] != (s[f]['original_type_code'], s[f]['original_offset']):
            raise SystemExit('schema/EXH mismatch %s.%s' % (sheet, f))
        idx.append(c)
    out, pages = {}, set()
    for page, cnt in h.pages:
        if not any(page <= k < page + cnt for k in keys): continue
        exh, p, b, rs = load_page(sheet, page)
        pages.add(p.name)
        for key, _, _, n, body in rs:
            if key not in keys: continue
            for j in range(n if h.variant == 2 else 1):
                sub = struct.unpack_from('>H', body, j * (h.dsz + 2))[0] if h.variant == 2 else None
                out[(key, sub) if sub is not None else key] = dict(zip(fields, [read_col(h, body, i, j) for i in idx]))
    return out, sorted(pages)

def plain(t):
    """SeString (bytes, or str re-encoded) -> readable text: NewLine 0x10 -> ' / ', every other macro -> '<>' (exact bytes kept in
    textHex). Macro = 0x02 type len payload 0x03 with len < 0xF0 encoded as value + 1 (SeString integer form)."""
    b = t if isinstance(t, bytes) else t.encode('utf-8', 'replace')
    out, i = bytearray(), 0
    while i < len(b):
        if b[i] == 2 and i + 2 < len(b) and b[i + 2] < 0xF0:
            n = b[i + 2] - 1
            out += b' / ' if b[i + 1] == 0x10 else b'<>'
            i += 3 + n + 1
            continue
        out.append(b[i]); i += 1
    return out.decode('utf-8', 'replace').strip(' /')

def raw_string(sheet, key, field):
    h = Exh(sheet); s = schema(sheet)[field]
    for page, cnt in h.pages:
        if page <= key < page + cnt:
            for k, _, _, n, body in load_page(sheet, page)[3]:
                if k == key:
                    so = struct.unpack_from('>I', body, s['original_offset'])[0]
                    return body[h.dsz + so: body.index(b'\0', h.dsz + so)]

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main(out):
    used = {}
    rank, pg = rows('TreasureHuntRank', ['Icon', 'ItemName', 'KeyItemName', 'InstanceMap', 'MaxPartySize', 'TreasureHuntTexture'], {1}); used['TreasureHuntRank'] = pg
    r = rank[1]
    item, pg = rows('Item', ['Name', 'Description', 'StackSize', 'IsUnique'], {r['ItemName']}); used['Item'] = pg
    ev, pg = rows('EventItem', ['Singular', 'StackSize'], {r['KeyItemName']}); used['EventItem'] = pg
    ga, pg = rows('GeneralAction', ['Name', 'Description', 'Action', 'UnlockLink'], {19, 20}); used['GeneralAction'] = pg
    act, pg = rows('Action', ['Name', 'Cast100ms', 'Recast100ms', 'CooldownGroup', 'UnlockLink', 'CanUseWhileMounted'], {1694, 1695}); used['Action'] = pg
    q, pg = rows('Quest', ['Name', 'Id', 'GeneralActionReward[0]', 'GeneralActionReward[1]'], {66747}); used['Quest'] = pg
    spots, pg = rows('TreasureSpot', ['Location', 'MapOffsetX', 'MapOffsetY'], {1}); used['TreasureSpot'] = pg
    lv, pg = rows('Level', ['X', 'Y', 'Z', 'Yaw', 'Radius', 'Type', 'Map', 'Territory'], {v['Location'] for v in spots.values()}); used['Level'] = pg
    how, pg = rows('HowToPage', ['Text[0]'], {1411, 1420, 1421, 1431}); used['HowToPage'] = pg
    logs = [3750, 3751, 3752, 3753, 3754, 3755, 3758, 3759, 3760, 3761, 3767, 3788]
    lm, pg = rows('LogMessage', ['Text'], set(logs)); used['LogMessage'] = pg
    radius_text = plain(raw_string('GeneralAction', 20, 'Description'))
    m = re.search(r'半徑(\d+)米', radius_text)
    doc = {
        'schema': 'e27-sys-treasure-hunt/1',
        'status': 'default-off data (OF_TREASURE_HUNT); engineering data only, nothing here was seen in the client',
        'generator': 'work/e27/lanes/c5-sys-treasure-hunt/build_treasure_data.py',
        'rank': {'row': 1, 'icon': r['Icon'], 'mapItem': r['ItemName'], 'mapItemName': item[r['ItemName']]['Name'],
                 'mapItemDescription': plain(raw_string('Item', r['ItemName'], 'Description')), 'mapItemStackSize': item[r['ItemName']]['StackSize'],
                 'mapItemIsUnique': item[r['ItemName']]['IsUnique'], 'keyItem': r['KeyItemName'], 'keyItemName': ev[r['KeyItemName']]['Singular'],
                 'instanceMap': r['InstanceMap'], 'maxPartySize': r['MaxPartySize'], 'treasureHuntTexture': r['TreasureHuntTexture'],
                 'note': 'TreasureHuntRank rows 0 and 1 are identical; TreasureSpot row 0 has one empty subrow (Location 0), row 1 has the spots'},
        'unlock': {'quest': 66747, 'questName': q[66747]['Name'], 'questId': q[66747]['Id'],
                   'generalActionReward': [q[66747]['GeneralActionReward[0]'], q[66747]['GeneralActionReward[1]']]},
        'actions': {
            'decipher': {'generalAction': 19, 'name': ga[19]['Name'], 'description': plain(raw_string('GeneralAction', 19, 'Description')), 'action': ga[19]['Action'],
                         'cast100ms': act[ga[19]['Action']]['Cast100ms'], 'recast100ms': act[ga[19]['Action']]['Recast100ms'], 'unlockLink': ga[19]['UnlockLink']},
            'dig': {'generalAction': 20, 'name': ga[20]['Name'], 'description': radius_text, 'action': ga[20]['Action'],
                    'cast100ms': act[ga[20]['Action']]['Cast100ms'], 'recast100ms': act[ga[20]['Action']]['Recast100ms'],
                    'cooldownGroup': act[ga[20]['Action']]['CooldownGroup'], 'canUseWhileMounted': act[ga[20]['Action']]['CanUseWhileMounted'],
                    'unlockLink': ga[20]['UnlockLink'], 'radiusMetres': int(m.group(1)) if m else None},
        },
        'howTo': {str(k): plain(raw_string('HowToPage', k, 'Text[0]')) for k in sorted(how)},
        'logMessages': {str(k): {'text': plain(raw_string('LogMessage', k, 'Text')), 'textHex': raw_string('LogMessage', k, 'Text').hex()} for k in logs},
        'spots': [{'rank': 1, 'sub': k[1], 'level': v['Location'], 'territory': lv[v['Location']]['Territory'], 'map': lv[v['Location']]['Map'],
                   'levelType': lv[v['Location']]['Type'], 'x': round(lv[v['Location']]['X'], 4), 'y': round(lv[v['Location']]['Y'], 4),
                   'z': round(lv[v['Location']]['Z'], 4), 'mapOffsetX': v['MapOffsetX'], 'mapOffsetY': v['MapOffsetY']}
                  for k, v in sorted(spots.items()) if v['Location'] in lv],
        'sources': {s: [{'page': p, 'sha256': sha(EXD / p)} for p in ps] for s, ps in sorted(used.items())},
        'schemaSource': 'FFXIV_TW73_R10_2026-12-10/legacy/r6/catalog/schema/*.json (column names; community schema, physical type/offset re-checked against EXH)',
    }
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(json.dumps(doc, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
    print('wrote', out, len(doc['spots']), 'spots, radius', doc['actions']['dig']['radiusMetres'])

if __name__ == '__main__':
    main(sys.argv[1])
