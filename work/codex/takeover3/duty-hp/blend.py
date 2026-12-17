"""Round estimates for reviewed four-member placements. No runtime curve fitting."""
from statistics import median

import estimate_hp
from check_references import DATA, read

# From a single 6.1 minimum item-level run of CFC 16. Chapter durations
# include movement and adds. Use only as a weak check on the order of magnitude.
REFERENCE_FILM = 'https://www.youtube.com/watch?v=YYZDCR-v3EA'
CHAPTERS = ((9*60+19,11*60+40), (19*60+35,22*60+32))
TARGETS = (
    (1043,15,2118,1438,14542,4302710,'final'),
    (1044,16,2135,1437,14451,4305469,'mid'),
    (1044,16,2136,1441,14453,4305650,'final'),
)


def require(condition, why):
    if not condition:
        raise ValueError(why)


def rounded(value, increment):
    return int(value / increment + .5) * increment


def ratios(raw, anchors):
    # One vote per duty. No older endpoints, helper bodies or estimates.
    names, _ = estimate_hp.group_samples(raw)
    finals, seconds = {}, {}
    for zone in (1036,1037,1038,1041,1042):
        end, = names['final'][zone]
        mid = {r.name:r.hp for r in names['mid'][zone]}
        require(bool(mid) and all(v>0 for v in mid.values()), 'missing or invalid middle boss')
        finals[zone] = end.hp / median(mid.values())
        if zone == 1036:
            seconds[zone] = mid[1382] / mid[1204]
        elif zone == 1042:
            seconds[zone] = mid[1678] / mid[1677]
    first, second, _ = anchors
    seconds[1043] = second / first
    return finals, seconds


def level50(raw, anchors):
    """Use measured positions only as inputs. Never use estimated Nero to fit Gaius."""
    if len(anchors) != 3 or not all(type(h) is int and h > 0 for h in anchors):
        raise ValueError('three positive anchors required')
    finals, seconds = ratios(raw, anchors)
    first, second, mark = anchors
    factor = median(finals.values())
    time = [end - begin for begin,end in CHAPTERS]
    nero = median((mark * median(seconds.values()), mark * time[1]/time[0]))
    return {4302710: rounded(median([first,second]) * factor,500),
            4305469: rounded(nero,500),
            4305650: rounded(mark * factor,500)}


def apply(zones, placements, ambient, raw, add):
    def anchor(zone, name, body, role):
        row, = (r for r in zones[zone]['groups'] if r['name']==name and r['body']==body
                and r['role']==role and r['method']=='mapped')
        return row['hp']

    anchors = (anchor(1043,557,14538,'mid'), anchor(1043,2116,14541,'mid'),
               anchor(1044,2134,14450,'mid'))
    estimated = level50(raw, anchors)
    for z, cfc, name, base, body, site, role in TARGETS:
        b, = (x for x in read(DATA/'encounters/e28-arr-d4'/f'{cfc}.json')['bosses']
              if x['bnpcNameId']==name and x['role']==role)
        require([v['bnpcBase'] for v in b['creditBases']]==[body], 'wrong boss form')
        require(any(row['legacyBnpcBase']==base and any(p['instanceId']==site for p in row['points'])
                    for row in b['placements']), 'unknown placement')
        add(z,name,base,1,estimated[site],'blend','film' if role=='mid' else 'machines',
            'Approximation. Same duty mid(s) times median final/mid ratio.' if role=='final' else
            'Approximation. Average of second/first boss ratios and chapter duration scenario.',
            role=role,body=body,ids={site})

    def lane(z, name, base, body, reference, source, note):
        ids = {i for i,(n,b,p) in ambient[z].items()
               if (n,b)==(name,base) and 'boss' not in p['layer'].lower()}
        require(ids,'no eligible lane placement')
        group, = (g for g in placements[z]['monsterGroups'] if g['groupKey']==f'{z}.ambient.{name}.{base}')
        require(body in group['model']['observedBasesForThisName'], 'missing observed body')
        add(z,name,base,len(ids),reference,'blend',source,note,body=body,ids=ids)

    # Use local infantry where known. Keep the mechanical tier, heavies, bosses,
    # unobserved legacy rows and summons out of this transfer.
    soldier = anchor(1043,2111,14574,'normal')
    require(soldier==anchor(1043,2109,14572,'normal'), 'mixed caster tier')
    for n,b,body in [(2105,1865,14568),(2106,1866,14569),(2107,1867,14570),
                     (2108,1868,14571),(2110,1870,14573)]:
        lane(1043,n,b,body,rounded(soldier,50),'mages','Approximate ordinary infantry from two casters. Lane only.')
    regular = anchor(1044,2121,14563,'normal')
    for n,b,body in [(2124,1952,14557),(2125,1953,14558),(2126,1954,14559),(2128,1956,14560)]:
        lane(1044,n,b,body,rounded(median((regular,soldier)),50),'mages',
             'Approximate infantry from CFC 15 casters and the local lighter ordinary tier. Lane only.')

    def known(z,role,n):
        values = {x.hp for x in raw if (x.zone,x.role,x.name)==(z,role,n)}
        v, = values
        return v
    for n,b in [(1672,1462),(1673,1463),(1674,1464)]:
        lane(1042,n,b,b,rounded(known(1042,'normal',1675),50),'dragons',
             'Approximate ordinary lane from a single known peer, 1675. No boss rooms.')
    low,high = known(1041,'normal',1287),known(1041,'normal',1294)
    lane(1041,1295,1049,1049,rounded(high,50),'surf','One shared pack with 1294. Low confidence.')
    lane(1041,1293,1047,1047,rounded(median((low,high)),50),'surf','Midpoint of two ordinary tiers. Low confidence.')
    for name,base in [(1280,423),(1284,990)]:
        add(1041,name,base,1,rounded(known(1041,'mid',1286),500),'blend','hellbender',
            'One same-zone middle boss. Excludes the separate dragon and retreating form.',role='mid')
    lane(1040,633,276,276,rounded(known(1040,'normal',431)/2,50),'maid',
         'Legacy maid tier roughly half the ordinary lane. Scaled from the local ordinary tier.')
