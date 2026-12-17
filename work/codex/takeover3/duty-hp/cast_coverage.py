"""Read-only ARR cast input coverage. Run python -B cast_coverage.py [--json]."""
import argparse
from collections import Counter
import json
from math import dist, isfinite

import audit_actions as audit


RULES = audit.DATA / 'spawns/encounters/duty-cast-rules.json'


def require(test, message):
    if not test:
        raise ValueError(message)


def unique(items, key):
    out = {}
    for item in items:
        value = item[key]
        require(type(value) is int and value > 0 and value not in out, f'duplicate/invalid {key} {value}')
        out[value] = item
    return out


def name(b):
    return b.get('bnpcNameId', b.get('bnpcName'))


def actions(b):
    auto = b.get('autoAttack')
    for a in ([auto] if auto else []) + (b.get('abilities') or []):
        info = a.get('sheet') or a.get('tc') or a
        aid = a.get('actionId')
        if type(aid) is not int or aid <= 0:
            continue
        require(info.get('actionId', aid) == aid, 'nested action mismatch')
        owner = a.get('casterIsBoss', a.get('caster') in ('Boss', 'BossSecond', 'BossFirst'))
        is_auto = a is auto or a.get('isAuto') or a.get('use') == 'auto-attack' or info.get('actionCategory') == 1
        shape = info.get('castType'), info.get('castSec', info.get('castSeconds')), info.get('effectRange')
        positive = all(type(v) in (int,float) and isfinite(v) and v > 0 for v in shape[1:])
        kind = 'auto' if is_auto else 'cast' if positive else 'other'
        yield aid, owner, kind, shape, a


def check_d4(rule, actor, boss, spawn, groups):
    n, base, site, level, caster = (actor[k] for k in ('name','base','instance','level','casterBase'))
    key = f"{rule['territory']}.ambient.{n}.{base}"
    require(level == rule['level'] == rule['sync'] == 50 and actor['role'] == 'mid'
            and not boss.get('phaseBodies') and [r['bnpcBase'] for r in boss['creditBases']] == [caster],
            'unreviewed d4 body')
    matches = [g for g in groups if g['placement']['bnpcNameId'] == n]
    require(len(matches)==1 and matches[0]['groupKey']==key, 'missing or ambiguous catalog group')
    model = matches[0]['model']
    require(matches[0]['placement']['count']==1 and model['bnpcBase']==base and caster in model['observedBasesForThisName'], 'catalog base disagreement')
    require(len(boss.get('placements') or [])==1, 'ambiguous encounter placement')
    place = boss['placements'][0]
    require(place['groupKey']==key and place['legacyBnpcBase']==base and caster in place['observedBases'],
            'legacy base or observed caster mismatch')
    for source in (place, matches[0]['placement']):
        points = source['points']
        require(source['level']==[level,level] and len(points)==1 and points[0]['instanceId']==site
                and dist(points[0]['position'],actor['position'])<.001, 'd4 site mismatch')
    require([(g['groupKey'],p['instanceId']) for g in spawn['ambient']
             if g['bnpcName']['id']['value']==n for p in g['points']] == [(key,site)], 'nonunique d4 body')
    for aid in [actor['auto']] + [c['action'] for c in actor['casts']]:
        entries = [a for a in boss['abilities'] if a['actionId']==aid]
        require(len(entries)==1, 'missing or ambiguous d4 ability')
        a = entries[0]
        auto = aid == actor['auto']
        require(a['caster']=='Boss' and a['casterIsBoss'] is True and a['casterIsHelper'] is False
                and a['casterOids']==[caster] and a['use']==('auto-attack' if auto else 'cast')
                and a['tc']['tcRow'] is True and a['tc']['actionId']==aid
                and (a['tc']['actionCategory']==1 if auto else a['tc']['castType']==13),
                'd4 caster or action mismatch')


def check_actor(rule, actor, bosses, spawn, catalog_bosses, groups=()):
    n, base, site, level = (actor[k] for k in ('name','base','instance','level'))
    caster = actor.get("casterBase", base)
    require(type(caster) is int and caster > 0, 'invalid casting base')
    if caster != base:
        require(rule['adapter'] in ('d1','d4'), 'unreviewed caster remap')
    matches = [b for b in bosses if name(b) == n]
    require(len(matches) == 1 and matches[0]['role'] == actor['role'], 'ambiguous/missing boss or role')
    b = matches[0]
    placement = b.get('placement')
    if rule['adapter']=='d4':
        require('casterBase' in actor, 'missing d4 caster')
        check_d4(rule,actor,b,spawn,groups)
    elif rule['adapter'] == 'd3':
        require(b['bossBase']['value'] == base and b['level']['value'] == level, 'boss identity')
        candidates = [p for p in placement['legacy'] if p['base']==base and p['level']==level]
        require([p['instanceId'] for p in candidates] == [site], 'ambiguous legacy placement')
    else:
        require(b['creditBases'] == [caster], 'credit base')
        if rule['adapter'] == 'd1':
            catalog = [entry for entry in catalog_bosses if entry['bnpcNameId'] == n]
            require(len(catalog) == 1 and catalog[0]['role'] == actor['role']
                    and catalog[0]['placementBaseCandidates'] == [base], 'catalog boss identity')
            seen = catalog[0]['observedBases'].get(str(caster))
            require(type(seen) is int and seen > 0, 'unobserved caster')
            require([p['instanceId'] for g in spawn['ambient'] if g['bnpcName']['id']['value'] == n
                     for p in g['points']] == [site], 'nonunique dungeon body')
            auto = b.get('autoAttack') or {}
            require(auto.get('caster') == 'Boss' and auto.get('casterBase') == caster
                    and auto.get('actionId') == actor['auto'], 'auto caster mismatch')
            require(len(placement)==1, 'ambiguous instance')
            placement = placement[0]
            require((placement['instanceId'],placement['bnpcBase'],placement['bnpcNameId'],placement['level'])
                    == (site,base,n,level), 'placement identity')
        else:
            require(placement['instanceIds'] == [site], 'ambiguous instance')
    found = [(g,p) for g in spawn['ambient'] for p in g['points'] if p['instanceId'] == site]
    require(len(found) == 1, 'missing or duplicate placement')
    g,p = found[0]
    require((g['bnpcName']['id']['value'],g['bnpcBase']['value'],p['level']) == (n,base,level)
            and dist(p['position'],actor['position']) < .001, 'spawn identity')
    offered = {}
    for aid, owner, kind, shape, a in actions(b):
        if owner and kind != 'other':
            required = None if rule['adapter'] == 'd1' else base
            if rule['adapter']=='d4' and aid != actor['auto'] and not any(c['action']==aid for c in actor['casts']):
                continue
            require((rule['adapter']=='d4' or a.get('casterBase', required) == caster)
                    and aid not in offered, 'caster mismatch or duplicate ability')
            offered[aid] = (kind,shape)
    require(offered.get(actor['auto'], (None,))[0] == 'auto', 'missing auto')
    # Match DutyCastSchedule.Compile per actor. Only a resolved one-shot can
    # release a later step, even when its key was assigned implicitly.
    require(0 < len(actor['casts']) <= 64, 'invalid cast count')
    issued = {f"duty-{site}-auto"}
    once, bound, reuse = {}, {}, []
    for cast in actor['casts']:
        aid = cast['action']
        shape = cast['type'],cast['seconds'],cast['range']
        require(type(aid) is int and offered.get(aid) == ('cast',shape), 'ability or shape mismatch')
        key = cast.get('key')
        if key is None:
            key = f"duty-{site}-{aid}"
        require(isinstance(key,str) and key.strip() and len(key.encode('utf-16-le')) <= 160
                and key not in issued, 'invalid or duplicate phase')
        issued.add(key)
        after = cast.get('after')
        single = cast.get('once', False)
        below = cast.get('below', 0)
        require(type(single) is bool and type(below) in (int,float) and 0 <= below < 1,
                'invalid phase threshold or one-shot flag')
        if after is not None:
            require(isinstance(after,str) and after in once, 'missing earlier one-shot phase')
            require(once[after] == 0 or 0 < below <= once[after], 'phase threshold order')
        if aid in bound:
            require(after == bound[aid], 'unexplained duplicate cast')
            reuse.append([n,aid,key])
        bound[aid] = key
        if single:
            once[key] = below
    return {(n,a) for a in bound}, (n,actor['auto']), reuse


def duty(row, doc, adapter, spawn, catalog, rule, mobs, catalog_bosses=(), catalog_groups=()):
    cfc, t = row['cfc'], row['territory']
    raw = audit.audit(row, [doc] if doc else [], mobs, spawn)
    bosses = doc['bosses'] if doc else []
    unique(bosses, 'order')
    candidates, autos, nonboss, other = set(), set(), set(), set()
    repeats = Counter()
    existing, shared = set(), set()
    for boss in bosses:
        n = name(boss)
        for aid, owner, kind, _, ability in actions(boss):
            if kind == 'other':
                continue
            if not owner:
                (nonboss if kind == 'cast' else other).add((n,aid))
                continue
            pair = n,aid
            if kind == 'cast' and '/' in ability.get('caster',''):
                shared.add(pair)
            repeats[pair] += 1
            (autos if kind == 'auto' else candidates).add(pair)
            if kind == 'cast' and aid in raw['staticMatch']:
                if any(g['nameId']==n and g['baseId']==ability.get('casterBase')
                       and aid in g['explicitOverlap'] for g in raw['groups']):
                    existing.add(pair)
    casts, assigned_autos, phases = set(), set(), []
    remapped = []
    if rule is not None:
        require(doc and spawn and catalog and rule['actors'], 'missing rule inputs')
        require(rule['adapter']==adapter and rule['cfc']==cfc and rule['territory']==t, 'rule identity')
        require((catalog['cfc'],catalog['territoryType'],catalog['bg'],catalog['dutyClass'],
                 catalog['levelRequired'],catalog['levelSync'],catalog['totalPlayers'],catalog['parties'])
                == (cfc,t,rule['bg'],rule['kind'],rule['level'],rule['sync'],rule['groupSize'],1)
                and spawn['territory']['bg']==rule['bg'], 'catalog identity')
        unique(rule['actors'], 'instance')
        for actor in unique(rule['actors'], 'name').values():
            bound,auto,reused = check_actor(rule,actor,bosses,spawn,catalog_bosses,catalog_groups)
            if actor.get('casterBase',actor['base']) != actor['base']:
                remapped.append((actor['name'],actor['instance'],actor['base'],actor['casterBase']))
            casts.update(bound)
            assigned_autos.add(auto)
            phases.extend(reused)
    require(casts <= candidates and assigned_autos <= autos, 'unmatched rule')
    covered = casts | existing
    require(not covered & shared, 'shared caster requires review')
    return dict(cfc=cfc, territory=t, missingProposal=not doc, missingSpawn=not spawn,
                sheetCastIds=[v['id'] for v in raw['castRange']],
                bossCast=sorted(candidates), sharedCasterSubset=sorted(shared), bossAuto=sorted(autos), ruleAuto=sorted(assigned_autos),
                nonBossCast=sorted(nonboss), nonBossAuto=sorted(other),
                duplicateProposal=[k for k,v in repeats.items() if v>1],
                dualBaseActors=remapped, phaseReuse=phases, globalCast=sorted(existing), additional=sorted(casts-existing),
                overlap=sorted(casts & existing), covered=sorted(covered),
                absentFromRules=sorted(candidates-casts), unbound=sorted(candidates-covered),
                unresolvedIds=sorted(set(v['id'] for v in raw['castRange'])-{a for _,a in covered}))


def report(profile=None):
    if profile is None:
        profile = audit.read(RULES)
    require(profile['schema']=='duty-cast-rules-v1' and profile['duties'], 'missing duty rules')
    rules = unique(profile['duties'], 'cfc')
    unique(profile['duties'], 'territory')
    route = unique(audit.read(audit.ROOT/'work/codex/arr-base/15-duty-coverage/coverage.json')['rows'],'cfc')
    require(len(route)==23 and rules.keys() <= route.keys(), 'route mismatch')
    docs = {}
    for path in sorted((audit.DATA/'encounters').glob('e28-arr-d*/*.json')):
        if path.name == 'index.json':
            continue
        doc = audit.read(path)
        cfc = doc.get('duty',doc)['cfc']
        require(cfc not in docs, 'duplicate encounter')
        docs[cfc] = (doc,path.parent.name.split('-')[-1])
    mobs = audit.read(audit.DATA/'monster-skills.json')['mobs']
    results = []
    for cfc,row in route.items():
        doc, adapter = docs.get(cfc, (None,None))
        path = RULES.parent / f"{row['territory']}.json"
        spawn = audit.read(path) if path.is_file() else None
        catalog = audit.read(audit.DATA/'duties'/f'cfc-{cfc}.json')
        results.append(duty(row,doc,adapter,spawn,catalog['duty'],rules.get(cfc),mobs,catalog['bosses'],catalog.get('monsterGroups',())))
    counts = {k:sum(len(r[k]) for r in results) for k,v in results[0].items() if isinstance(v,list)}
    counts.update(duties=len(results), ruleDuties=len(rules),
                  missingProposal=sum(r['missingProposal'] for r in results),
                  missingSpawn=sum(r['missingSpawn'] for r in results))
    return dict(scope="Static inputs only. Pairs are boss name ID + action within CFC. Positive cast time and range only for casts. Boss includes shared caster proposals, reported as a subset. "
                "Non-boss pairs use enclosing boss, not caster identity. Sheet IDs collapse all owners; unresolvedIds is "
                "not an actor count. No floor, switch, timeline, damage, or live verification.", counts=counts, duties=results)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--json',action='store_true')
    result = report()
    if cli.parse_args().json:
        print(json.dumps(result,sort_keys=True))
    else:
        print(result['scope'])
        print(result['counts'])
        for r in result['duties']:
            print(r['cfc'], 'global',r['globalCast'],'added',r['additional'],'unbound',r['unbound'])
