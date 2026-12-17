"""Diagnostic for ordinary enemies sharing packs. Never learns from an estimate."""
from collections import defaultdict
from statistics import mean

import estimate_hp as hp
from check_references import SPAWNS, read


def stage_packs(zone):
    packs = {}
    for g in read(SPAWNS / f'{zone}.json')['ambient']:
        n = g['bnpcName']['id']['value']
        b = g['bnpcBase']['value']
        for p in g['points']:
            site, level = p['instanceId'], p['level']
            pack = p.get('x_arr', {}).get('packId')
            if site in packs or not pack or not pack.startswith(f'{zone}:'):
                raise ValueError(f'invalid or duplicate pack site {zone}/{site}')
            packs[site] = (level, n, b, pack)
    return packs


def groups(rows, zone, packs):
    names = defaultdict(set)
    evidence = defaultdict(set)
    for row in rows:
        if row.zone != zone or row.role != 'normal':
            continue
        lv, n, b, pack = packs[row.site]
        if (lv, n, b) != (row.level, row.name, row.base):
            raise ValueError('pack identity differs from reference')
        names[lv, n].add(row.hp)
        evidence[lv, n].add(pack)
    return names, evidence


def predict(level, name, targets, pool, minimum=2):
    """Hold out the entire target name, including any other base. One donor per name."""
    values, available = pool
    if not targets or type(minimum) is not int or minimum < 1:
        raise ValueError('missing pack or invalid minimum')
    donors = {}
    for key, health in values.items():
        lv, n = key
        if n == name or lv != level or not targets.intersection(available[key]):
            continue
        if len(health) != 1:
            return None
        donors[n] = next(iter(health))
    if len(donors) < minimum or len(set(donors.values())) != 1:
        return None
    return next(iter(donors.values())), sorted(donors)


def assess(minimum=2):
    rows, _, _ = hp.load()
    total = 0
    result = []
    for zone in sorted({r.zone for r in rows if r.role == 'normal'}):
        packs = stage_packs(zone)
        names, evidence = pool = groups(rows, zone, packs)
        for (level, name), amounts in sorted(names.items()):
            if len(amounts) != 1:
                continue
            total += 1
            value = predict(level, name, evidence[level, name], pool, minimum)
            if value:
                result.append((zone, name, next(iter(amounts)), *value))
    return total, result


def scenario(rows, zone, level, name, base, minimum=2):
    packs = stage_packs(zone)
    targets = {p for l, n, b, p in packs.values() if (l,n,b) == (level,name,base)}
    pool = groups(rows, zone, packs)
    result = predict(level, name, targets, pool, minimum)
    if not result:
        return None
    value, donors = result
    shared = targets.intersection(set().union(*(pool[1][level,n] for n in donors)))
    return value, donors, len(shared), len(targets)


if __name__ == '__main__':
    for minimum in (1, 2):
        total, result = assess(minimum)
        err = [abs(v - r) / r for z, n, r, v, d in result]
        print(minimum, total, len(result), err.count(0), mean(err), max(err))
        print('exceptions', [r for r in result if r[2] != r[3]])
    rows, _, _ = hp.load()
    for n,b in [(1289,1043), (1293,1047), (1295,1049), (1296,1050)]:
        print(n, scenario(rows,1041,32,n,b,1))
