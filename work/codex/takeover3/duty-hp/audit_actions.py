"""Read-only static ARR encounter audit. No spawn, combat, or live verification."""
import argparse
from collections import defaultdict
import json
from math import isfinite
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
DATA = ROOT / 'data/original-client'


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def objects(node):
    if isinstance(node, dict):
        yield node
        node = node.values()
    elif not isinstance(node, list):
        return
    for child in node:
        yield from objects(child)


def candidates_inline(item):
    return any('effectRange' in (item.get(k) or {}) for k in ('tc', 'sheet')) or 'effectRange' in item


def candidates(doc):
    # d1/d2 inline, d3 sheet, d4 tc (also visited recursively).
    rows = defaultdict(set)
    for item in objects(doc):
        aid = item.get('actionId')
        if type(aid) is not int or aid <= 0:
            continue
        info = item.get('sheet') or item
        radius = info.get('effectRange')
        cast = info.get('castSec', info.get('castSeconds'))
        if all(type(v) in (int, float) and isfinite(v) and v >= 0 for v in (radius, cast)):
            rows[aid].add((radius, cast))
    return rows


def match(group, mobs):
    name = group['bnpcName']['id']['value']
    base = group['bnpcBase']['value']
    actions = mobs.get(str(name), {}).get('actions', [])
    named = {a['actionId'] for a in actions}
    # MonsterSkills.cs Attacks selects by name, optional bases, then first auto.
    bound, explicit = set(), set()
    auto = False
    for a in actions:
        if a.get('bases') and base not in a['bases']:
            continue
        if a['isAuto'] and auto:
            continue
        auto |= a['isAuto']
        bound.add(a['actionId'])
        if name > 0 and base > 0 and a.get('bases'):
            explicit.add(a['actionId'])
    return named, bound, explicit


def audit(row, docs, mobs, spawn):
    cfc, territory = row['cfc'], row['territory']
    values = defaultdict(set)
    casters = defaultdict(set)
    for doc in docs:
        duty = doc.get('duty', doc)
        if (duty['cfc'], duty['territoryType']) != (cfc, territory):
            raise ValueError(f'candidate identity mismatch: {cfc}')
        for item in objects(doc):
            if 'actionId' in item and candidates_inline(item):
                casters[item['actionId']].add(item.get('casterBase'))
        for aid, variants in candidates(doc).items():
            values[aid].update(variants)
    cast = {aid for aid, variants in values.items() if any(r > 0 and t > 0 for r, t in variants)}
    conflicts = {aid for aid in cast if len(values[aid]) != 1}
    if spawn is not None and spawn['territory']['territoryType'] != territory:
        raise ValueError(f'placement territory mismatch: {territory}')
    groups = []
    matched = defaultdict(list)
    named, bound, explicit = set(), set(), set()
    for g in spawn['ambient'] if spawn is not None else []:
        if not g['points']:
            continue
        n, b, e = match(g, mobs)
        named.update(n)
        bound.update(b)
        explicit.update(e)
        name, base = g['bnpcName']['id']['value'], g['bnpcBase']['value']
        for aid in b & cast:
            actions = [a for a in mobs[str(name)]['actions'] if a['actionId'] == aid]
            ok = (len(actions) == 1 and aid in e and aid not in conflicts and casters[aid] == {base}
                  and not actions[0]['isAuto'] and mobs[str(name)]['bnpcNameId'] == name
                  and (actions[0].get('effectRange'), actions[0]['castSeconds']) in values[aid])
            matched[aid].append((ok, name, base))
        groups.append(dict(key=g['groupKey'], points=len(g['points']),
                           nameId=g['bnpcName']['id']['value'], baseId=g['bnpcBase']['value'],
                           named=len(n), bound=len(b), explicit=len(e),
                           boundIds=sorted(b), nameMatches=sorted(n & cast),
                           overlap=sorted(b & cast), explicitOverlap=sorted(e & cast)))
    confirmed = sorted(a for a, hit in matched.items() if len(hit) == 1 and hit[0][0])
    return dict(cfc=cfc, territory=territory, files=len(docs), hasPlacement=spawn is not None,
                groups=groups, sheetIds=sorted(values),
                castRange=[dict(id=i, rangeCastPairs=sorted(values[i])) for i in sorted(cast)],
                conflicting=sorted(conflicts), nameMatches=sorted(named & cast),
                boundIds=sorted(bound), overlap=sorted(bound & cast),
                explicitOverlap=sorted(explicit & cast), staticMatch=confirmed,
                unbound=sorted(cast - bound) if groups else [], unknown=sorted(cast) if not groups else [])


def report():
    route = read(ROOT / 'work/codex/arr-base/15-duty-coverage/coverage.json')['rows']
    wanted = {row['cfc'] for row in route}
    if len(wanted) != 23 or len(route) != 23:
        raise ValueError('expected 23 distinct ARR duties')
    mobs = read(DATA / 'monster-skills.json')['mobs']
    index = defaultdict(list)
    for path in sorted((DATA / 'encounters').glob('e28-arr-d*/*.json')):
        if path.name == 'index.json':
            continue
        doc = read(path)
        index[doc.get('duty', doc)['cfc']].append(doc)
    results = []
    for row in route:
        path = DATA / 'spawns/encounters' / f"{row['territory']}.json"
        results.append(audit(row, index.get(row['cfc'], []), mobs, read(path) if path.is_file() else None))
    counts = {key: sum(len(d[key]) for d in results) for key in
              ('groups', 'sheetIds', 'castRange', 'nameMatches', 'boundIds', 'overlap',
               'explicitOverlap', 'conflicting', 'staticMatch', 'unbound', 'unknown')}
    counts.update(duties=len(results), withCast=sum(bool(d['castRange']) for d in results),
                  withPlacement=sum(d['hasPlacement'] for d in results),
                  withOverlap=sum(bool(d['overlap']) for d in results),
                  uniqueCast=len({a['id'] for d in results for a in d['castRange']}))
    return dict(scope='Static ambient groups only. Counts per CFC. Explicit = kit name+base allowlist; '
                      'staticMatch checks casterBase, unique group and range/cast only, no live proof. No implicit auto, scripted spawn or floor checks.',
                counts=counts, outsideRoute=sorted(set(index) - wanted), duties=results)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--json', action='store_true')
    if parser.parse_args().json:
        print(json.dumps(report(), sort_keys=True))
    else:
        data = report()
        print(data['scope'])
        print('CFC area groups sheet cast named bound overlap explicit castIds / boundIds')
        for d in data['duties']:
            print(d['cfc'], d['territory'], *(len(d[k]) for k in
                  ('groups', 'sheetIds', 'castRange', 'nameMatches', 'boundIds', 'overlap', 'explicitOverlap')),
                  [x['id'] for x in d['castRange']], '/', d['boundIds'])
        print(data['counts'])
