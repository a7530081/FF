"""Cross-check eight reviewed gold saucer desks. Read local tables only when explicitly requested."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
DATA = ROOT / 'data/original-client'
MANIFEST = HERE / 'routes.json'
# Each link has an inverse. Prices, destinations and requirements come from the local TC Warp and WarpCondition rows.
DESKS = {
    131177: (144, 1011044, 5581118),
    131178: (388, 1010489, 5584191),
    131179: (128, 1002695, 4081477),
    131180: (130, 1004433, 4077455),
    131181: (132, 1000106, 1141020),
    131182: (144, 1011022, 5579845),
    131183: (144, 1011022, 5579845),
    131184: (144, 1011022, 5579845),
}


def require(truth, problem):
    if not truth:
        raise ValueError(problem)


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def only(rows):
    item, = rows
    return item


def keeper_from_local_tables():
    # Read extracted named tables using the existing stateless reader. Never regenerate schemas or export assets.
    sys.path.insert(0, str(ROOT / 'tools/territory/transport'))
    import _sheets as tables

    def sheet(name, keys):
        return tables.read_sheet(tables.EXD, name, tables.EXPANDED, row_ids=set(keys)).rows

    bases = sheet('ENpcBase', [b for _, b, _ in DESKS.values()])
    warps = sheet('Warp', DESKS)
    conditions = sheet('WarpCondition', [1, 29, 30])
    positions = sheet('Level', [4103399, 4103339, 4103382])
    for row in (131182, 131183, 131184):
        warp = warps[row]
        point = positions[warp['PopRange']]
        h = only(only(w for w in read(DATA / 'travel/warps.json')['warps'] if w['warpRow'] == row)['holders'])
        require(point['Type'] == 40 and point['Territory'] == warp['TerritoryType']
                and h['destPopRangeId'] == warp['PopRange']
                and math.dist(h['destPosition'], [point[k] for k in 'XYZ']) < .001
                and abs(h['destYaw'] - point['Yaw']) < .001, f'city Level / Warp {row}')
    for row, (_, base, _) in DESKS.items():
        require(row in [v for k, v in bases[base].items() if k.startswith('ENpcData')], f'ENpcBase {base} link')
    keeper = bases[1010489]
    name = sheet('ENpcResident', [1010489])[1010489]
    level = sheet('Level', [5584191])[5584191]
    require((level['Object'], level['Territory'], level['Type']) == (1010489, 388, 8), 'Level[5584191]')
    scene = read(ROOT / 'work/codex/cache/territories/w1ed/scene/markers.json')
    marker = only(n for n in scene['markers']['eventNpcs'] if n['InstanceId'] == 5584191)
    require(marker['nativeData']['ParentData']['ParentData']['BaseId'] == 1010489
            and marker['layer'] == 'QST_ENPC01' and not marker['effectiveFestivalId']
            and not marker['effectiveTemporary'], 'w1ed return desk')
    require(math.dist([level[k] for k in 'XYZ'], marker['position']) < .001 and
            abs(math.atan2(marker['matrix'][8], marker['matrix'][10]) - level['Yaw']) < .001, 'Level/marker divergence')
    require(keeper['ModelChara'] == keeper['NpcEquip'] == keeper['ModelMainHand'] == keeper['ModelOffHand'] == 0
            and (keeper['Race'], keeper['Gender'], keeper['BodyType']) == (1, 1, 1), 'unsupported keeper gear')
    # Field order used by work/lane-world-data/tools/build_npcs_world.py.
    fields = ('Race Gender BodyType Height Tribe Face HairStyle HairHighlight SkinColor EyeHeterochromia '
              'HairColor HairHighlightColor FacialFeature FacialFeatureColor Eyebrows EyeColor EyeShape '
              'Nose Jaw Mouth LipColor BustOrTone1 ExtraFeature1 ExtraFeature2OrBust FacePaint FacePaintColor').split()
    gear = 'Head Body Hands Legs Feet Ears Neck Wrists RightRing LeftRing'.split()
    npc = dict(enpcBaseId=1010489, name=name['Singular'], title=name['Title'], instanceId=5584191,
               levelRow=dict(row=5584191, territory=388, match='instanceId', eventId=level['EventId'], radius=level['Radius']),
               layer=marker['layer'], layerSets=marker['layerSets'], position=marker['position'],
               yaw=round(level['Yaw'], 5), scale=keeper['Scale'],
               spawn=dict(policy='standing', reason='resident layer, Warp only', questIds=[]),
               handlers=[dict(kind='Warp', handlerId=131178, evidence='client-sheet', question=warps[131178]['Question'],
                              destTerritory=144, destPopRange=5448873,
                              condition=dict(row=1, gil=0, requiredQuests=[], classLevel=0))],
               appearance=dict(modelKind='human', complete=True, modelCharaId=None,
                               customize26=[keeper[k] for k in fields],
                               gear10=[(keeper['Model'+k] & 0xffffff) | ((keeper.get('Dye'+k, 0) & 255) << 24)
                                       for k in gear], main=0, off=0, equipmentSource='ENpcBase/1010489', raceCode='c0201'))
    return npc, warps, conditions


def validate(doc, tables=False):
    if tables:
        npc, warps, conditions = keeper_from_local_tables()
        require(npc == doc['keeper'], 'return keeper mismatch')
    indexed = {n['row']: n for n in doc['routes']}
    require(len(doc['routes']) == len(indexed) == 8 and indexed.keys() == DESKS.keys(), 'missing or duplicate route')
    files = {z: read(DATA / f'npcs/{z}.json') for z, _, _ in DESKS.values()}
    source = read(DATA / 'travel/warps.json')['warps']
    for row, (zone, base, site) in DESKS.items():
        link = indexed[row]
        require((link['territory'], link['base'], link['instance']) == (zone, base, site), f'origin {row}')
        require(any(l['territory'] == link['dest'] and l['dest'] == zone for l in indexed.values()), f'inverse {row}')
        require(files[zone]['territory'] == zone, f'territory {zone}')
        candidates = files[zone]['npcs'] + ([doc['keeper']] if zone == 388 else [])
        n = only(n for n in candidates if n['instanceId'] == site)
        require(n['enpcBaseId'] == base and n['spawn']['policy'] == 'standing' and n['position'] == link['position'],
                f'placement {site}')
        h = only(h for h in n['handlers'] if h['kind'] == 'Warp' and h['handlerId'] == row)
        require((h['destTerritory'], h['destPopRange']) == (link['dest'], link['pop'])
                and h['condition'] == dict(row=link['condition'], gil=link['fee'], requiredQuests=link['required'], classLevel=0),
                f'handler {row}')
        w = only(w for w in source if w['warpRow'] == row)
        expected = (link['dest'], link['pop'], link['condition'], 1)
        require((w['destTerritory'], w['popRange'], w['warpCondition'], w['warpLogic']) == expected, f'warp {row}')
        if row == 131178:
            require(not w['holders'], 're-evaluate supplemental NPC')
        else:
            holder = only(w['holders'])
            p = only(holder['placements'])
            require((holder['sourceKind'], holder['sourceId'], holder['territory'], p['instanceId']) == ('ENpc', base, zone, site)
                    and not p['festival'] and math.dist(p['position'], link['position']) < .1
                    and (holder['requiredQuests'], holder['classLevel'], holder['gil'], holder['completeParam'])
                    == (link['required'], 0, link['fee'], 1), f'holder {row}')
        if tables:
            sheet = warps[row]
            require((sheet['TerritoryType'], sheet['PopRange'], sheet['WarpCondition'], sheet['WarpLogic']) == expected,
                    f'local Warp {row}')
            cost = conditions[link['condition']]
            require((cost['Gil'], cost['ClassLevel'], cost['CompleteParam'],
                     [v for k, v in cost.items() if k.startswith('RequiredQuest') and v])
                    == (link['fee'], 0, 1, link['required']), f'local condition {row}')


if __name__ == '__main__':
    args = argparse.ArgumentParser()
    args.add_argument('--sheets', action='store_true')
    args = args.parse_args()
    validate(read(MANIFEST), args.sheets)
    digest = hashlib.sha256(MANIFEST.read_text(encoding='utf-8').encode()).hexdigest()
    for path in ('src/Reimagined.Runs/TravelCatalog.Saucer.cs', 'work/original-client-run/event_flow.py'):
        require(digest in (ROOT / path).read_text(encoding='utf-8').lower(), f'stale allowlist {path}')
    print(f'8/8 desks, 4 return pairs, one supplemental keeper, sheets={args.sheets}, sha256={digest}')
