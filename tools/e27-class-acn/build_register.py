"""Build data/original-client/quests/e27-class-ACN/register.json from the local quest data (writes only the path given by --out).

Usage: python -I -B -X utf8 build_register.py [--root <repo>] [--out <register.json>] [--no-sheet]
Default-off by construction: the register is a data file nothing loads. `quests` lists definition files that may be registered
(a quest that needs only served capabilities AND is not already in playable.json); `alreadyPlayable` lists quests that need nothing
but are already in playable.json (so no second definition is authored); `blocked` has the exact blockers.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as C

TOL = 0.01


def _same_pos(a, b):
    return a is not None and b is not None and len(a) == 3 and len(b) == 3 and all(abs(x - y) <= TOL for x, y in zip(a, b))


def _eobj_actors(cstep, ids):
    """Level-sheet placement rows of EObj ids in one class-file step (placementLabel client-sheet), de-duplicated."""
    out, seen = [], set()
    for a in cstep.get('actors', []):
        if a.get('kind') == 'EObj' and a['id'] in ids and a.get('levelId') and (a['id'], a['levelId']) not in seen:
            seen.add((a['id'], a['levelId']))
            out.append(dict(eobjId=a['id'], levelId=a['levelId'], territoryId=a['territoryId'], position=a['position'], radius=a.get('radius'),
                            levelType=a.get('levelType'), label=a.get('placementLabel')))
    return out


def step_blockers(root, d, c, s, cs):
    """Blocker entries for one step (definition step `s`, class-file step `cs`)."""
    out = []
    t = s['type']
    eobj_ids = sorted({e['eobjId'] for e in s['targetEobj']})
    if (t in ('interact-eobj', 'wait-at-location', 'investigate', 'use-emote') or (t == 'kill' and eobj_ids)) and eobj_ids:
        placed = {str(k): [list(x) for x in v] for k, v in C.eobj_placements(root, eobj_ids).items() if v}
        lvl = _eobj_actors(cs, set(eobj_ids))
        unplaced = [i for i in eobj_ids if str(i) not in placed and not any(r['eobjId'] == i for r in lvl)]
        todo = s['todos'][0] if s['todos'] else {}
        out.append(dict(seq=s['seq'], type=t, blocker={'interact-eobj': 'event object interaction / skill hit on an event object',
                                                      'wait-at-location': 'wait-at-location (stay in an EObj area)',
                                                      'investigate': 'investigate event object',
                                                      'use-emote': 'emote on a target (also lists event objects)',
                                                      'kill': 'event-enemy step triggered by an event object (調查 / 打開)'}[t],
                        todoText=todo.get('text'), count=todo.get('qty'), counter=todo.get('counter'), counterMax=todo.get('counterMax'),
                        eobjBaseIds=eobj_ids, eobjNames=sorted({e['name'] or '(no EObjName row)' for e in s['targetEobj']}),
                        placementsInNpcsDatasets=placed or None, levelSheetPlacements=lvl, eobjWithoutAnyPlacement=unplaced,
                        waitAction=next(({k: v} for k, v in sorted(c['defines'].items()) if k.startswith('EVENT_ACTION_WAITING')), None) if t == 'wait-at-location' else None))
    if t == 'use-emote':
        tgt = [a for a in cs.get('actors', []) if a.get('role') == 'target']
        out.append(dict(seq=s['seq'], type=t, blocker='emote', emoteName=cs.get('emoteName'), emoteIds=cs.get('emoteIds'),
                        todoText=(s['todos'] or [{}])[0].get('text'),
                        target=[dict(kind=a['kind'], id=a['id'], name=a['name'], territoryId=a.get('territoryId'), levelId=a.get('levelId'),
                                     position=a.get('position'), label=a.get('placementLabel')) for a in tgt[:1]]))
    if t == 'deliver-item':
        out.append(dict(seq=s['seq'], type=t, blocker='hand-over (served; needs %s)' % C.SWITCHED['hand-over'],
                        todoText=(s['todos'] or [{}])[0].get('text'),
                        targets=[dict(id=e['enpcBaseId'], name=e['name'], territoryId=e['territoryId']) for e in s['targetEnpc']]))
    if t == 'talk' and eobj_ids:
        out.append(dict(seq=s['seq'], type=t, blocker='talk step that also lists event objects (note only; the NPC is the target)',
                        eobjBaseIds=eobj_ids, placed={str(k): [list(x) for x in v] for k, v in C.eobj_placements(root, eobj_ids).items() if v} or None))
    ev = {}
    for k in s['kills']:
        if k.get('eventEnemy'):
            e = k['eventEnemy']
            ev[e['levelRow']] = dict(levelRow=e['levelRow'], territoryId=e['placement']['territoryId'], position=e['placement']['position'],
                                     bnpcBaseId=k['bnpcBaseId'], bnpcNameId=k['bnpcNameId'], name=k['name'], nameEvidence=k['nameEvidence'],
                                     copies=0)
            ev[e['levelRow']]['copies'] += 1
    if ev:
        for row in ev.values():
            row['copies'] = sum(1 for k in s['kills'] if (k.get('eventEnemy') or {}).get('levelRow') == row['levelRow'])
        listener = sorted({r['conditionValue'] for k in cs.get('kill', []) for r in k.get('rawListenerRows', []) if r.get('conditionType') == 3})
        out.append(dict(seq=s['seq'], type=t, blocker='event enemies (Level-row spawns that appear during the step; kill credit rule OPEN)',
                        todoText=(s['todos'] or [{}])[0].get('text'), eventEnemies=sorted(ev.values(), key=lambda r: r['levelRow']),
                        listenerLevelRows=listener, listenerRowsMissingFromDefinitions=[r for r in listener if r not in ev],
                        nameBinding='BNpcName bound only where the data gives one (bnpcNameId); a BNpcBase without BNpcName stays OPEN'))
    return out


def kills_of(root, s, cs):
    out = []
    for k in s['kills']:
        if k.get('eventEnemy') or not k.get('bnpcNameId'):
            continue
        todo = next(t for t in cs['todos'] if t['todoIndex'] == k['todoIndex'])
        area = sorted({a['territoryId'] for a in todo.get('areaLevelRows', [])})
        terr = sorted(set(k.get('spawnTerritories') or []))
        out.append(dict(seq=s['seq'], todoIndex=k['todoIndex'], todoText=todo['text'], areaTerritories=area, bnpcNameId=k['bnpcNameId'],
                        name=k['name'], bnpcBaseId=k['bnpcBaseId'], qty=k['qty'], counter=k['counter'], nameEvidence=k['nameEvidence'],
                        spawn=[C.spawn_summary(root, t, k['bnpcNameId']) for t in sorted(set(terr) | set(area))]))
    return out


def npc_rows(root, d):
    rows = []
    seen = set()
    for s in d['steps']:
        for t in s['targetEnpc']:
            key = (t['enpcBaseId'], t['territoryId'])
            if key in seen:
                continue
            seen.add(key)
            n = C.npc_placement(root, t['territoryId'], t['enpcBaseId'])
            rows.append(dict(seq=s['seq'], id=t['enpcBaseId'], name=t['name'], territoryId=t['territoryId'], levelRow=t['levelRow'],
                             placedInNpcsDataset=bool(n and n.get('instanceId') == t['levelRow'] and _same_pos(n.get('position'), t['position']))))
    return rows


def build(root, use_sheet=True):
    root = Path(root)
    defs = {q['questId']: q for q in C.jload(root, C.QUESTS + '/definitions-e25d.json')['quests']}
    cls = {q['questId']: q for q in C.jload(root, C.CLASS_FILE)['quests']}
    front, rules = C.served_capabilities(root)
    playable = C.playable_ids(root)
    sh = C.sheets(root, use_sheet)
    entries = {}
    for qid in C.CHAIN:
        d, c = defs[qid], cls[qid]
        caps = list(d['capabilities'])
        step_needs = {C.UNSERVED_STEP[s['type']] for s in d['steps'] if s['type'] in C.UNSERVED_STEP}
        if d.get('questBattles'):
            step_needs.add('quest-battle')
        needs = sorted((set(caps) - front) | step_needs)
        by_seq = {s['seq']: s for s in c['steps']}
        blockers, kills = [], []
        for s in d['steps']:
            cs = by_seq[s['seq']]
            blockers += step_blockers(root, d, c, s, cs)
            kills += kills_of(root, s, cs)
        for qb in d.get('questBattles', []):
            qj = C.jload(root, 'data/original-client/quest-battles/%d.json' % qb['questBattleId'])
            cq = [b for b in c['questBattles'] if b['questBattleId'] == qb['questBattleId']]
            blockers.append(dict(seq=None, type='quest-battle', blocker='quest battle (not served; the OF_QUEST_BATTLE aid-win is a test aid with no fight)',
                                 questBattleId=qb['questBattleId'], territoryTypeIds=qj['territory']['territoryTypeIds'],
                                 sheetName=qj['territory']['sheetName'], battleFileQuestId=qj['quest']['id'],
                                 classFileLinkedQuest=[b['linkedQuest'] for b in cq],
                                 entryScenes=[x for b in cq for x in b['entryScenes']['scenes']], placement=qb['evidence']['placement'],
                                 battleBehaviourComplete=c['completeness']['battleBehaviourComplete'],
                                 evidence='quest-battles/%d.json + class-ACN-SMN-SCH.json questBattles; enemy behaviour never complete' % qb['questBattleId']))
        entries[qid] = dict(questId=qid, name=d['name'], level=d['level'], nativeId=d['nativeId'], previous=d['requirements']['previous'],
                            previousJoin=d['requirements']['previousJoin'],
                            issuer=dict(id=d['issuer']['enpcBaseId'], name=d['issuer']['name'], territoryId=d['issuer']['territoryId'], levelRow=d['issuer']['levelRow']),
                            receiver=dict(id=d['receiver']['enpcBaseId'], name=d['receiver']['name'], territoryId=d['receiver']['territoryId'], levelRow=d['receiver']['levelRow']),
                            definitionCapabilities=caps, definitionTier=d['tier'], definitionGates=d.get('gates') or [],
                            stepTypes=[[s['seq'], s['type']] for s in d['steps']], needs=needs, inPlayableJson=qid in playable,
                            npcs=npc_rows(root, d), blockers=blockers, kills=kills)

    def reachable(qid, stack=()):
        """True when the quest and its prerequisite chain need only served capabilities (prerequisites outside the chain are the Lv1 quests in playable.json)."""
        e = entries.get(qid)
        if e is None:
            return qid in playable
        if e['needs'] or qid in stack:
            return False
        prev = [reachable(p, stack + (qid,)) for p in e['previous']]
        return (any(prev) if e['previousJoin'] == 'any' else all(prev)) if prev else True
    for qid, e in entries.items():
        e['reachableFromServedOnly'] = reachable(qid)
    eligible = [e for e in entries.values() if not e['needs'] and not e['inPlayableJson']]
    already = [dict(questId=e['questId'], name=e['name'], reachableFromServedOnly=e['reachableFromServedOnly'],
                    previous=e['previous'], previousJoin=e['previousJoin'],
                    why='needs no unserved capability and is already in playable.json (no second definition authored); its prerequisites are blocked')
               for e in entries.values() if not e['needs'] and e['inPlayableJson']]
    blocked = [e for e in entries.values() if e['needs']]
    return {
        'schema': 'e27-class-acn-register/1',
        'status': 'DATA ONLY; inert (nothing loads this file); nothing was run in a client or server',
        'servedCapabilities': sorted(front),
        'servedCapabilitiesRulesSide': sorted(rules),
        'scope': 'ACN class quests Lv5-30 (class-ACN-SMN-SCH.json order, phase class): ' + ', '.join(map(str, C.CHAIN)),
        'quests': [dict(questId=e['questId'], file='%d.json' % e['questId']) for e in eligible],
        'alreadyPlayable': already,
        'blocked': blocked,
        'sheetChecked': sh is not None,
    }


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default=str(C.ROOT))
    ap.add_argument('--out', required=True)
    ap.add_argument('--no-sheet', action='store_true')
    a = ap.parse_args(argv)
    reg = build(a.root, not a.no_sheet)
    Path(a.out).write_text(json.dumps(reg, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print('register: %d eligible, %d already playable, %d blocked -> %s' % (len(reg['quests']), len(reg['alreadyPlayable']), len(reg['blocked']), a.out))


if __name__ == '__main__':
    main()
