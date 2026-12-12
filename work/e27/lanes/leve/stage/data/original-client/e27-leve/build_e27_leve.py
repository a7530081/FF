"""E27 leve lane: builds the battle-leve dossier (191 BattleLeve rows) from existing tracked data. Offline, writes next to this file only.

Inputs (all read-only, repo relative): work/lane-leves/leves.json (earlier offline extract of the installed TC 7.3 sheets Leve/BattleLeve/
BNpcName/Level/ENpcBase/LeveRewardItem...; this lane's checker re-reads the sheets independently), data/original-client/spawns/<territory>.json
(spawn candidates; NOT client truth), data/original-client/npcs/<territory>.json (client layout).
Run: work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 build_e27_leve.py   (set REPO_ROOT when run from a staged copy)
Tags: sheet = TC EXD value; layout = data/original-client; candidate = legacy/observation spawn data (not 7.3 truth); inferred; OPEN.
"""
import json
import math
import os
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent


def find_repo():
    d = Path(os.environ.get('REPO_ROOT') or HERE)
    while True:
        if (d / 'docs' / 'MASTER-SPEC-V3.1.md').exists():
            return d
        if d.parent == d:
            raise SystemExit('repo root not found (set REPO_ROOT)')
        d = d.parent


ROOT = find_repo()


def J(p):
    return json.loads((ROOT / p).read_text(encoding='utf8'))


leves = [l for l in J('work/lane-leves/leves.json')['leves'] if l['type'] == 'battle']
SP = {}
for f in sorted((ROOT / 'data/original-client/spawns').glob('[0-9]*.json')):
    SP[int(f.stem)] = json.loads(f.read_text(encoding='utf8'))
try:
    open_ids = {x['id'] for x in J('work/e27/lanes/open-levequest/stage/data/original-client/e27-open-levequest/arr-battle-leves-lv1-15.json')['leves']}
except Exception:
    open_ids = None   # overlap flag only; absent in a bare checkout


def dist(a, b):
    return round(math.hypot(a[0] - b[0], a[2] - b[2]), 1)


def spawn_evidence(terr, center, nid, base):
    """Evidence tiers for a (start territory, BNpcName, BNpcBase). Positions are legacy/observed candidates, never 7.3 client truth."""
    d = SP.get(terr)
    if d is None:
        return {'tier': 'none', 'reason': 'no data/original-client/spawns/%d.json (territory not covered by the spawn dataset)' % terr}
    out = {'ambientByName': None, 'ambientByBaseOnly': None, 'observedByName': None, 'otherLayerByName': []}
    pts = []
    lv = []
    for g in d['ambient']:
        gid = g['bnpcName']['id']['value']
        if gid == nid:
            pts += [p['position'] for p in g['points']]
            lv.append(g['levelRange']['value'])
    if pts:
        out['ambientByName'] = {'points': len(pts), 'levelRanges': sorted({tuple(x) for x in lv}), 'nearestToLeveStartM': min(dist(p, center) for p in pts),
                                'pointsWithin60mOfStart': sum(1 for p in pts if dist(p, center) <= 60), 'tag': 'candidate:legacy_layout_candidate (sapphire_33_reference)'}
    else:
        bp = []
        for g in d['ambient']:
            if g['bnpcBase']['value'] == base:
                bp += [p['position'] for p in g['points']]
        if bp:
            out['ambientByBaseOnly'] = {'points': len(bp), 'nearestToLeveStartM': min(dist(p, center) for p in bp),
                                        'tag': 'candidate: same BNpcBase, different BNpcName (a leve-specific name variant is not proven placed there)'}
    for c in d['candidateClusters']:
        if c['bnpcName']['id']['value'] == nid:
            cs = [x['centroid'] for x in c['clusters']]
            out['observedByName'] = {'clusters': len(cs), 'levelsObserved': c['levelsObserved'], 'nearestToLeveStartM': min(dist(p, center) for p in cs),
                                     'tag': 'candidate:observation_cluster (community Mappy, version unknown)'}
            break
    for k, arr in d['separate'].items():
        if not isinstance(arr, list):
            continue
        for g in arr:
            b = g.get('bnpcName')
            if isinstance(b, dict) and isinstance(b.get('id'), dict) and b['id'].get('value') == nid:
                out['otherLayerByName'].append({'kind': k, 'layer': g.get('layer'), 'count': g.get('count')})
    if out['ambientByName']:
        tier = 'A'
    elif out['observedByName'] or out['otherLayerByName']:
        tier = 'B'
    elif out['ambientByBaseOnly']:
        tier = 'C'
    else:
        tier = 'none'
    out['tier'] = tier
    out['ambientNameInOtherTerritories'] = sorted(t for t, dd in SP.items() if t != terr and any(g['bnpcName']['id']['value'] == nid for g in dd['ambient']))
    return out


TIER_LEGEND = {
    'A': 'same BNpcName id has legacy ambient spawn points in the leve start territory (candidate positions; nearest distance to the LevelStart circle given)',
    'B': 'no ambient points for the name, but an observation cluster or another layer (quest/guard/fate) carries the name there',
    'C': 'only the same BNpcBase has ambient points; the leve BNpcName variant has no placement evidence (server must pick; label newly created)',
    'none': 'no spawn evidence in the dataset for this territory/name/base; the content stays closed until a source or an owner-labelled newly created placement exists',
}

entries = []
for l in sorted(leves, key=lambda x: x['id']):
    obj = l['objective']
    st = l['start']['levelRow']
    terr = st['territory']
    center = [st['x'], st['y'], st['z']]
    slots = []
    for s in obj['slots']:
        if s['bnpcName']:
            kind = 'monster'
            ev = spawn_evidence(terr, center, s['bnpcName']['id'], s['baseId'])
        elif s.get('baseIdKind') == 'EObj/EventItem-range':
            kind = 'eobj'
            ev = {'tier': 'n/a', 'reason': 'EObj slot, not a BNpc (BaseID is an EObj/EventItem-range id; EObjName %s); object placement OPEN' % s.get('eobjName')}
        else:
            kind = 'param-only'
            ev = {'tier': 'n/a', 'reason': 'no BNpcName/base; only ToDoParam %s (meaning OPEN; scripts read it as a parameter)' % s['toDoParam']}
        slots.append({
            'slot': s['slot'], 'slotKind': kind, 'bnpcNameId': s['bnpcName']['id'] if s['bnpcName'] else None,
            'displayName': s['bnpcName']['name'] if s['bnpcName'] else None, 'eobjName': s.get('eobjName'),
            'baseId': s['baseId'], 'baseIdKind': s.get('baseIdKind'), 'enemyLevel': s['enemyLevel'],
            'toDoNumberInvolved': s['toDoNumberInvolved'], 'toDoParam': s['toDoParam'], 'toDoSequence': s['toDoSequence'],
            'numOfAppearance': s['numOfAppearance'], 'appearanceTotal': sum(s['numOfAppearance']),
            'eventItem': s.get('itemInvolved'), 'eventItemQty': s['itemInvolvedQty'], 'itemDropRate': s['itemDropRate'],
            'spawnEvidence': ev,
        })
    rw = l['rewards']
    mete = l['levemete']
    npc = mete['npc']
    e = {
        'leveId': l['id'], 'name': l['name'], 'description': l['description'], 'leveDataId': l['dataId'], 'battleLeveRow': obj['battleLeveRow'],
        'rule': obj['rule'], 'ruleVariant': obj['variant'], 'objectives': [o['text'] for o in obj['objectives']],
        'classJobLevel': l['classJobLevel'], 'classJobCategory': l['classJobCategory'], 'maxDifficulty': l['maxDifficulty'],
        'timeLimitMinutes': l['timeLimitMinutes'], 'allowanceCost': l['allowanceCost'], 'canCancel': l['canCancel'],
        'town': l['town'], 'leveClient': l['leveClient'], 'journalGenre': l['journalGenre'],
        'levemete': {'npcId': npc['id'], 'name': npc['name'], 'title': npc['title'], 'handlers': npc['handlers'],
                     'levelRow': mete['levelRow']['levelRow'], 'territory': mete['levelRow']['territory'],
                     'position': [mete['levelRow']['x'], mete['levelRow']['y'], mete['levelRow']['z']],
                     'placeName': mete['levelRow']['placeName'], 'placedInClientLayout': npc['placedInClientLayout'],
                     'role': mete['role']},
        'start': {'levelRow': st['levelRow'], 'territory': terr, 'position': center, 'radiusM': st['radius'], 'objectType': st['objectType'],
                  'placeName': st['placeName'], 'placeNameStart': l['start']['placeNameStart'], 'placeNameIssued': l['start']['placeNameIssued'],
                  'sameTerritoryAsLevemete': terr == mete['levelRow']['territory'], 'tag': 'sheet:Leve.LevelStart -> Level (Type 51)'},
        'monsters': slots,
        'killTotalInferred': sum(s['appearanceTotal'] for s in slots),
        'rewards': {'expReward': rw['expReward'], 'expFactor': rw['expFactor'], 'gil': rw['gil'], 'rewardItemRow': rw['rewardItemRow'],
                    'groups': [{'slot': g['slot'], 'groupRow': g['groupRow'], 'probabilityPercent': g['probabilityPercent'],
                                'items': [{'itemId': i['item']['id'], 'name': i['item']['name'], 'count': i['count'], 'hq': i['hq']} for i in g['items']]}
                               for g in rw['groups']],
                    'expAmount': 'OPEN (ExpReward is 0 in every battle row; only ExpFactor exists)'},
        'overlap': {'inOpenLevequestLv1to15': (l['id'] in open_ids) if open_ids is not None else None},
    }
    tiers = [s['spawnEvidence']['tier'] for s in slots if s['slotKind'] == 'monster']
    if any(s['slotKind'] == 'eobj' for s in slots):
        tiers.append('none')   # EObj slots have no placement evidence either
    e['spawnTierWorst'] = 'none' if 'none' in tiers else ('C' if 'C' in tiers else ('B' if 'B' in tiers else ('A' if tiers else 'n/a')))
    e['spawnTiers'] = tiers
    if e['rule']['name'] in ('BattleLeveSweep',):
        e['ruleClass'] = 'kill-only'
    elif e['rule']['name'] == 'BattleLeveDrop':
        e['ruleClass'] = 'kill-plus-event-item-roll'
    else:
        e['ruleClass'] = 'needs-rule-mechanics'
    e['openStatus'] = 'closed'
    e['closedReasons'] = ['no leve window / director 0x8001 / journal packets (OPEN)', 'ExpReward = 0 (formula OPEN)']
    if e['spawnTierWorst'] in ('C', 'none'):
        e['closedReasons'].append('monster placement: worst tier %s' % e['spawnTierWorst'])
    if e['ruleClass'] == 'needs-rule-mechanics':
        e['closedReasons'].append('rule mechanics not modelled: ' + e['rule']['name'])
    entries.append(e)

# ---- levemete aggregate ----
by = defaultdict(list)
for e in entries:
    by[e['levemete']['npcId']].append(e)
levemetes = []
for nid, es in sorted(by.items()):
    m = es[0]['levemete']
    levemetes.append({'npcId': nid, 'name': m['name'], 'title': m['title'], 'territory': m['territory'], 'placeName': m['placeName'], 'position': m['position'],
                      'levelRow': m['levelRow'], 'handlers': m['handlers'], 'placedInClientLayout': bool(m['placedInClientLayout']),
                      'town': es[0]['town'], 'leveCount': len(es), 'leveIds': [x['leveId'] for x in es],
                      'levelBands': sorted({x['classJobLevel'] for x in es}), 'startTerritories': sorted({x['start']['territory'] for x in es}),
                      'tag': 'sheet:Level + ENpcResident + ENpcBase.ENpcData; layout placement from data/original-client/npcs'})

summary = {
    'battleLeves': len(entries),
    'levemetes': len(levemetes),
    'byRule': dict(Counter(e['rule']['name'] for e in entries)),
    'byRuleClass': dict(Counter(e['ruleClass'] for e in entries)),
    'bySpawnTierWorst': dict(Counter(e['spawnTierWorst'] for e in entries)),
    'slots': sum(len(e['monsters']) for e in entries),
    'slotKinds': dict(Counter(s['slotKind'] for e in entries for s in e['monsters'])),
    'slotTiers': dict(Counter(s['spawnEvidence']['tier'] for e in entries for s in e['monsters'])),
    'distinctBNpcNames': len({s['bnpcNameId'] for e in entries for s in e['monsters'] if s['bnpcNameId']}),
    'startTerritories': dict(Counter(str(e['start']['territory']) for e in entries)),
    'territoriesWithoutSpawnData': sorted({e['start']['territory'] for e in entries if e['start']['territory'] not in SP}),
    'levemetesNotPlacedInClientLayout': [x['name'] + ':' + str(x['npcId']) for x in levemetes if not x['placedInClientLayout']],
    'zeroGilRows': sum(1 for e in entries if e['rewards']['gil'] == 0),
    'rowsWithoutRewardGroups': sum(1 for e in entries if not e['rewards']['groups']),
    'overlapInOpenLevequest': sum(1 for e in entries if e['overlap']['inOpenLevequestLv1to15']),
}
(HERE / 'battle-leves.json').write_text(json.dumps({'schema': 'e27-leve/1', 'tierLegend': TIER_LEGEND, 'summary': summary, 'leves': entries}, ensure_ascii=False, indent=1) + '\n', encoding='utf8', newline='\n')
(HERE / 'levemetes.json').write_text(json.dumps({'schema': 'e27-leve/1', 'levemetes': levemetes}, ensure_ascii=False, indent=1) + '\n', encoding='utf8', newline='\n')
print(json.dumps(summary, ensure_ascii=False, indent=1))
