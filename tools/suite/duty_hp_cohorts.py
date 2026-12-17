"""Read the same reviewed opt-in groups as DutyHpCohorts, without game state."""
from hashlib import sha256
import json
import math

from duty_hp_model import held_sites

RULE = 'duty-hp-cohorts-v1'
REVIEWED = '6D8C7A459FC224C827289A180F2FBA0B105C9FA137E666DEF1CA2E527A1928B8'
OMITTED = {1042: {4270034,4240177,4240179,4240180}, 1043: {4249676},
           1044: {4329522,4329501,4312515,4323731,4334406,4305689,4305719,4305720,4331588}}
PHASES = {4305689: (1974,14587), 4305719: (1975,14592)}


def require(ok, reason):
    if not ok:
        raise ValueError(f"{RULE}: {reason}")


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, 'duplicate JSON key')
        result[key] = value
    return result


def read(path):
    return json.loads(path.read_bytes().decode('utf-8-sig'),object_pairs_hook=unique)


def read_area(raw, territory):
    normalized = raw.replace(b'\r\n',b'\n')
    require(sha256(normalized).hexdigest().upper()==REVIEWED,'unreviewed input')
    root = json.loads(normalized.decode('utf-8'),object_pairs_hook=unique)
    require(root['schema']==RULE,'unknown schema')
    zones, duties, selected = set(), set(), None
    for area in root['zones']:
        z = area['territory']
        c = area['cfc']
        require(z not in zones and c not in duties,'duplicate duty')
        zones.add(z)
        duties.add(c)
        if z == territory:
            selected = area
            for g in area['groups']:
                require(root['sources'][g['source']].startswith('https://'),'bad source')
    return selected


def parse(area, catalog, doc):
    t,c,level,sync,kind = (area[k] for k in ('territory','cfc','level','sync','kind'))
    d = catalog['duty']
    phases = t == 1048
    require(all(type(v) is int and v>0 for v in (t,c,level,sync)) and level<=sync<=50 and
            (t, area['bg']) == (doc['territory']['territoryType'],doc['territory']['bg']) and
            (c,t,area['bg'],kind,level,sync,4,1) == tuple(d[k] for k in
            ('cfc','territoryType','bg','dutyClass','levelRequired','levelSync','totalPlayers','parties')) and
            ((c,kind,area['bg'])==(830,'trial','w1d5') if phases else kind=='dungeon' and c!=830),
            'map or duty mismatch')
    placements, groups, seen, result = {}, set(), set(), {}
    for group in doc['ambient']:
        key = f"{t}.ambient.{group['bnpcName']['id']['value']}.{group['bnpcBase']['value']}"
        require(key==group['groupKey'] and key not in groups,'wrong ambient identity')
        groups.add(key)
        for p in group['points']:
            i = p['instanceId']
            require(type(i) is int and i>0 and i not in placements, 'duplicate placement')
            placements[i] = (key,p)
    for g in area['groups']:
        n,b,body,hp = (g[k] for k in ('name','base','body','hp'))
        key = f"{t}.ambient.{n}.{b}"
        require(key not in seen and g['level']==level and g['source'].strip() and g['note'].strip() and
                all(type(v) is int and 0<v<2**31 for v in (n,b,body,hp)) and
                g['method'] in ('layout-peer','encounter','consensus','mapped','blend') and
                ((not phases and (body!=b)==(t in (1043,1044))) if g['method']=='blend'
                 else (body!=b) == (g['method']=='mapped')) and
                (g['role']=='phase' if phases else g['role'] in ('normal','add','mid') or
                 (g['role']=='final' and g['method']=='blend' and
                  (t,n,b,body) in ((1043,2118,1438,14542),(1044,2136,1441,14453)))),
                f'duplicate or invalid grouping {key}')
        seen.add(key)
        if not phases:
            group, = (x for x in catalog['monsterGroups'] if x['groupKey']==key)
            place, model = group['placement'],group['model']
            observed = model['observedBasesForThisName']
            require(place['bnpcNameId']==n and model['bnpcBase']==b and body!=9020 and body in observed and
                    len(set(observed))==len(observed) and all(v>0 for v in observed),'body mismatch')
        layers = set()
        for i in g['instances']:
            found,p = placements[i]
            layer = p['layer']
            require(type(i) is int and key==found and p['level']==level and i not in OMITTED.get(t,()) and
                    i not in result and layer and layer.strip()==layer,'wrong or omitted placement')
            if g['method']=='blend':
                require((g['role']=='normal' and 'boss' not in layer.lower()) or
                        (g['role']=='mid' and (t,n,i) in ((1041,1280,3992765),(1041,1284,4102301),(1044,2135,4305469))) or
                        (g['role']=='final' and (t,i) in ((1043,4302710),(1044,4305650))),
                        'wrong approximate role')
            if phases:
                require(n==2137 and PHASES.get(i)==(b,body),'phase mismatch')
                sample, = (v for v in catalog['observedOnlyNames'] if v['bnpcNameId']==n and v['bnpcBase']==body)
                xyz, pos = sample['centroid'],p['position']
                require(sample['rows']>0 and len(xyz)==len(pos)==3 and all(map(math.isfinite,xyz+pos))
                        and abs(xyz[1]-pos[1])<=2,'phase floor mismatch')
            else:
                q, = (q for q in place['points'] if q['instanceId']==i)
                require(place['level']==[level,level] and q['layer']==layer,'catalog mismatch')
            layers.add(layer)
            result[i] = ((b,n,level),hp,'cohort')
        require(layers and len(layers)==len(g['layers']) and layers==set(g['layers']),'layer mismatch')
    require(result and (not phases or len(result)==2),'empty groups or incomplete phases')
    return result


def apply(profile, directory, territory, indexed):
    file = directory / 'duty-hp-cohorts.json'
    if not file.is_file():
        return indexed
    area = read_area(file.read_bytes(),territory)
    if area is None:
        return indexed
    cat = read(directory.parent.parent / 'duties' / f"cfc-{area['cfc']}.json")
    pending = parse(area,cat,read(directory/f'{territory}.json'))
    layout = directory / f'{territory}.hp.json'
    fixed = set(map(int,read(layout)['hp'])) if layout.is_file() else set()
    blocked = held_sites(profile,territory)
    for i in pending:
        require(i not in indexed and i not in fixed and (territory,i) not in blocked,
                f'competing or held HP placement {i}')
    return {**indexed,**pending}
