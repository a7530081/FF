"""Rebuild and check the opt-in group table. Never open character saves.

The game reads the reviewed artifact. This tool reads evidence files only.
A point cannot be learned from another estimate, historical test, held placement
or another map with the same background. Source publications may be correlated.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from statistics import median

import pack_peers
import blend

from check_references import DATA, PROFILE, SPAWNS, read, verify

TARGET = SPAWNS / 'duty-hp-cohorts.json'
BASE = 'https://finalfantasy.fandom.com/wiki/'
SOURCES = {
    "film": blend.REFERENCE_FILM,
    "dragons": BASE + "Final_Fantasy_XIV_enemies/Dragons",
    "surf": "https://ffxiv.gamerescape.com/wiki/Surf_Eft",
    "maid": "https://forums.somethingawful.com/showthread.php?noseen=0&pagenumber=21&perpage=40&threadid=3778738",
    "hellbender": "https://ffxiv.gamerescape.com/wiki/Hellbender",
    "sastasha": BASE + "Sastasha_%28dungeon%29",
    "tam": BASE + "The_Tam-Tara_Deepcroft_%28dungeon%29",
    "toto": BASE + "Final_Fantasy_XIV_enemies/Seedkin",
    "manor": BASE + "Final_Fantasy_XIV_enemies/Ashkin",
    "sable": "https://ffxiv.gamerescape.com/wiki/Sable_Back",
    "violet": "https://ffxiv.gamerescape.com/wiki/Violet_Back",
    "seedkin": BASE + "Final_Fantasy_XIV_enemies/Seedkin",
    "machines": BASE + "Final_Fantasy_XIV_enemies/Forgekin",
    "hounds": BASE + "Final_Fantasy_XIV_enemies/Beastkin",
    "mages": BASE + "Final_Fantasy_XIV_enemies/Disciples_of_Magic",
}

# Human-reviewed eligibility only. Do not infer a battle role from the name,
# the Japanese model, nonpopRaw, aggro or the ability set alone.
# A range is not a vote: for consensus, enemy names are independent *keys*,
# not independent publishers. A conflicting name or a mixed tier cancels a fit.
NORMAL = {
    1039: ((151,1353,8), (153,1354,11), (157,1361,15), (158,1356,4), (117,1358,3)),
    1040: ((430,1362,10), (432,1364,4), (435,1367,6)),
}
DUTIES = {1036: 4, 1037: 2, 1039: 1, 1040: 6, 1041: 8, 1042: 11, 1043: 15, 1044: 16, 1048: 830}


def require(test, reason):
    if not test:
        raise ValueError(reason)


def consensus(rows, territory, level, target=None, minimum=4):
    """Use one vote per ordinary name. Never smooth over a second HP tier."""
    pool = defaultdict(set)
    for row in rows:
        if ((row['territory'], row['level'], row['role']) != (territory, level, 'normal')
                or row['name'] == target or row.get('estimated') or 'phase' in row):
            continue
        if type(row['hp']) is not int or not 0 < row['hp'] < 2**31:
            raise ValueError('invalid group HP')
        pool[row['name']].add(row['hp'])
    values = set().union(*pool.values())
    if len(pool) < minimum or len(values) != 1:
        return None
    return values.pop(), sorted(pool)


def compile_table():
    ref = read(PROFILE)
    covered = set(verify(ref))
    for block in ('variantRows', 'historicalRows', 'modelRows', 'heldRows'):
        covered.update((r['territory'], r['instance']) for r in ref[block])
    layout = read(SPAWNS / '1036.hp.json')['hp']
    covered.update((1036, int(key)) for key in layout)
    ambient, zones, placement, counts = {}, {}, {}, Counter()
    for t, cfc in DUTIES.items():
        source = read(SPAWNS / f'{t}.json')
        catalog = read(DATA / 'duties' / f'cfc-{cfc}.json')
        d = catalog['duty']
        require((d['cfc'], d['territoryType'], d['bg'], d['totalPlayers'], d['parties'])
                == (cfc, t, source['territory']['bg'], 4, 1) and
                source['territory']['territoryType'] == t, f'wrong duty {t}')
        zones[t] = dict(territory=t, cfc=cfc, bg=d['bg'], level=d['levelRequired'],
                        sync=d['levelSync'], kind=d['dutyClass'], groups=[])
        ds = {}
        for group in source['ambient']:
            for p in group['points']:
                n, b = group['bnpcName']['id']['value'], group['bnpcBase']['value']
                require(p['instanceId'] not in ds, f'duplicate position {t}')
                ds[p['instanceId']] = n, b, p
        ambient[t] = ds
        placement[t] = catalog

    def add(t, n, b, count, hp, method, source, note, *, role='normal', body=None, ids=None):
        zone = zones[t]
        points = [p for name, base, p in ambient[t].values() if (name, base) == (n,b)
                  and (ids is None or p['instanceId'] in ids)]
        sites = sorted(p['instanceId'] for p in points)
        require(len(sites) == count and all((t,i) not in covered for i in sites)
                and all(p['level'] == zone['level'] for p in points), f'stale or occupied {t}/{n}/{b}')
        layers = sorted({p['layer'] for p in points})
        if role == 'normal':
            require(all('boss' not in key.lower() for key in layers), f'add mixed into lane {t}/{n}/{b}')
        elif role == 'mid':
            require(len(sites) == 1, 'unresolved mid-boss')
        require(type(hp) is int and hp > 0, 'invalid HP')
        counts[method] += len(sites)
        zone['groups'].append(dict(name=n, base=b, body=body or b, level=zone['level'], hp=hp, role=role,
                                   method=method, source=source, instances=sites, layers=layers, note=note))
        covered.update((t,i) for i in sites)

    # Two variants of movement. Reference and three known peers agree on HP.
    reavers = [i for i, (n,b,_) in ambient[1036].items() if (n,b)==(344,982) and str(i) in layout]
    require(len(reavers) == 3 and {layout[str(i)] for i in reavers} == {905}, 'review 982 donors')
    add(1036,344,982,2,905,'layout-peer','sastasha',
        'Same body, level and three layout values plus group list. Movement differs. Not a raw behavior match.',
        ids={3981872,4106627})
    for base, count, value, layer, nonpop, role in (
        (127,3,172,'LVD_BNPC_Dungeon_boss',1,'add'), (1350,6,980,'LVD_BNPC_Dungeon_02',0,'normal')):
        require(all((p['layer'],p['nonpopRaw']) == (layer,nonpop)
                    for n,b,p in ambient[1037].values() if (n,b) == (111,base)), 'ambiguous miteling')
        add(1037,111,base,count,value,'encounter','tam',
            'Final summons three mitelings at 172. Six ordinary positions use the other endpoint of the 172-980 range.',
            role=role)
    for t, assignments in NORMAL.items():
        for name, base, count in assignments:
            result = consensus(ref['rows'],t,zones[t]['level'],target=name)
            require(result is not None, f'no unanimous ordinary tier for {t}')
            value, donors = result
            add(t,name,base,count,value,'consensus','toto' if t==1039 else 'manor',
                f'Unanimous ordinary names {donors}. Same duty, same level. Older playthrough kept separate.')
    # Name 1296 has the same translated display text. Do not match it.
    add(1041,1282,425,1,702,'encounter','sable',
        'Single Runstop Frontblock add listing and adjacent group. Not base 1050 in the ordinary lane.',role='add')

    # Shared packs are evidence for a tier, not observations of every spawn.
    raw, _, _ = pack_peers.hp.load(ref)
    match = pack_peers.scenario(raw, 1041, 32, 1289, 1043)
    require(match == (2258, [1287, 1288], 3, 6), 'review 1289 pack donors')
    add(1041,1289,1043,9,match[0],'encounter','seedkin',
        'Two ordinary names 1287 (Beastkin) and 1288 (Seedkin) agree in three of six packs. Estimate by name and base, not a per-site measurement.')
    blue = [r for r in ref['rows'] if r['territory']==1041 and r['name']==1281 and r['role']=='add']
    require([(r['instance'],r['base'],r['hp']) for r in blue]==[(4102260,424,702)], 'changed 1281 add')
    birds = [p for name,b,p in ambient[1041].values() if (name,b) in ((1281,424),(1282,425),(1283,426))]
    require(len(birds)==3 and all(p['x_arr']['packId']=='1041:legacy:pack002' and p['level']==32
        and abs(p['position'][2]+25.5)<0.25 for p in birds), 'split add pack')
    add(1041,1283,426,1,702,'encounter','violet',
        'Violet Back 702-3360. This pack contains the 702 Blue Back in the first arena. Select lower add endpoint only.',
        role='add',ids={4102276})

    # 6.1 changed these duties. Body IDs refer to contemporary observations in
    # the local duty file. A legacy coordinate is NOT an observed numeric HP.
    def modern(t,n,b,body,count,hp,role='normal',source='machines',site=None):
        cfc = DUTIES[t]
        encounter = read(DATA / 'encounters' / 'e28-arr-d4' / f'{cfc}.json')
        bosses = encounter['bosses']
        adds = {a['bnpcBase'] for boss in bosses for a in boss['actors'] if not a['helper']}
        if role == 'phase':
            require(body in bosses[0]['phaseBodies'].values(), 'unknown phase')
        else:
            grp, = (g for g in placement[t]['monsterGroups'] if g['groupKey']==f'{t}.ambient.{n}.{b}')
            candidates = set(grp['model']['observedBasesForThisName']) - {9020}
            if role == 'mid':
                owner, = (x for x in bosses if x['bnpcNameId']==n and x['role']=='mid')
                require(body in {a['bnpcBase'] for a in owner['creditBases']}, 'wrong mid')
            if role == 'normal':
                candidates -= adds
            if role == 'add':
                candidates &= adds
            require(candidates == {body}, f'unresolved form {t}/{b} {candidates}')
        selected = None if site is None else {site}
        if role == 'normal':
            selected = {i for i,(name,base,p) in ambient[t].items() if (name,base)==(n,b)
                        and 'boss' not in p['layer'].lower()}
        add(t,n,b,count,hp,'mapped',source,
            f'4-player catalog CFC {cfc}. Use body {body} for {role} only, retaining placement base {b}.',
            role=role,body=body,ids=selected)

    modern(1043,557,1882,14538,1,66977,'mid',site=4248226)
    modern(1043,2116,1883,14541,1,77022,'mid',site=4248840)
    modern(1043,2113,1878,14576,5,6161,source='hounds')
    modern(1043,2111,1871,14574,6,7663,source='mages')
    modern(1043,2109,1869,14572,5,7663,source='mages')
    modern(1043,2121,2250,14577,17,11521)
    modern(1043,297,2249,14664,10,19210)
    modern(1044,2134,1972,14450,1,62291,'mid',site=4304853)
    modern(1044,2089,1966,14564,10,12116)
    modern(1044,297,2252,14565,7,12116)
    modern(1044,2092,2251,14562,11,12116)
    modern(1044,2121,2253,14563,10,8077)
    modern(1044,2121,1973,14452,1,1812,'add',site=4326208)
    modern(1048,2137,1974,14587,1,262421,'phase',site=4305689)
    modern(1048,2137,1975,14592,1,244634,'phase',site=4305719)
    blend.apply(zones, placement, ambient, raw, add)
    return dict(schema='duty-hp-cohorts-v1',sources=SOURCES,zones=list(zones.values())), dict(counts)


def render(table):
    sources = json.dumps(table['sources'],indent=2).replace('\n','\n  ')
    header = '{"schema": "duty-hp-cohorts-v1",\n  "sources": ' + sources + ',\n  "zones": [\n'
    blocks = []
    for z in table['zones']:
        meta = json.dumps({k:v for k,v in z.items() if k!='groups'})[:-1]
        groups = ',\n'.join('      ' + json.dumps(g) for g in z['groups'])
        blocks.append('    ' + meta + ', "groups": [\n' + groups + '\n    ]}')
    return header + ',\n'.join(blocks) + '\n  ]\n}\n'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true',help='regenerate only the reviewed group artifact')
    args = parser.parse_args()
    table, counts = compile_table()
    payload = render(table)
    require(json.loads(payload)==table,'serialization mismatch')
    print(counts, 'total', sum(counts.values()))
    print('Reviewed SHA256',hashlib.sha256(payload.encode('utf8')).hexdigest().upper())
    if args.write:
        TARGET.write_text(payload,encoding='utf-8',newline='\n')
    elif TARGET.read_text(encoding='utf-8') != payload:
        raise SystemExit('Stale groups. Recheck the evidence before updating the published digest.')
