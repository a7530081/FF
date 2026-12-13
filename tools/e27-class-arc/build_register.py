"""Build data/original-client/quests/e27-class-ARC/register.json from the local quest data (writes only the path given by --out).

Usage: python -I -B -X utf8 build_register.py [--root <repo>] [--out <register.json>] [--no-sheet]
Default-off by construction: the register is a data file nothing loads; `quests` is the list of definition files that may be registered
(empty: no ARC class quest of Lv5-30 needs only served capabilities).
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as C


def build(root, use_sheet=True):
    root = Path(root)
    defs = {q['questId']: q for q in C.jload(root, C.QUESTS + '/definitions-e25d.json')['quests']}
    cls = {q['questId']: q for q in C.jload(root, C.QUESTS + '/class-ARC-BRD.json')['quests']}
    front, rules = C.served_capabilities(root)
    sh = C.sheets(root, use_sheet)
    blocked, eligible = [], []
    for qid in C.CHAIN:
        d, c = defs[qid], cls[qid]
        caps = list(d['capabilities'])
        step_needs = sorted({C.UNSERVED_STEP[s['type']] for s in d['steps'] if s['type'] in C.UNSERVED_STEP})
        for qb in d.get('questBattles', []):
            step_needs = sorted(set(step_needs) | {'quest-battle'})
        needs = sorted(set(caps) - front | set(step_needs))
        blockers, kills = [], []
        by_seq = {(s['seq'], s['type']): s for s in c['steps']}
        for s in d['steps']:
            if s['type'] == 'interact-eobj' or s['type'] == 'wait-at-location':
                ids = sorted({e['eobjId'] for e in s['targetEobj']})
                placed = C.eobj_placements(root, ids)
                cs = by_seq[(s['seq'], s['type'])]
                rows = sorted({(a['levelId'], a['territoryId'], a['levelType'], a['radius']) for t in cs['todos'] for a in t.get('areaLevelRows', [])})
                todo = s['todos'][0] if s['todos'] else {}
                b = dict(seq=s['seq'], type=s['type'],
                         blocker='wait-at-location' if s['type'] == 'wait-at-location' else 'event-object skill-hit (todo text names the skill; not a click)',
                         todoText=todo.get('text'), count=todo.get('qty'), counter=todo.get('counter'),
                         eobjBaseIds=ids, eobjNames=sorted({e['name'] for e in s['targetEobj']}),
                         placementsInNpcsDatasets={str(k): v for k, v in placed.items() if v} or None,
                         searchAreaLevelRows=[dict(levelId=r[0], territoryId=r[1], levelType=r[2], radius=r[3]) for r in rows],
                         placementEvidence='OPEN: no instance of these EObj bases in data/original-client/npcs/*.json eobjs; the Level rows are area (type 51/45) search volumes, not object positions')
                blockers.append(b)
            elif s['type'] == 'investigate':
                blockers.append(dict(seq=s['seq'], type=s['type'], blocker='investigate (event object search)'))
            if s['type'] == 'kill':
                cs_kill = by_seq[(s['seq'], 'kill')]
                for k in s['kills']:
                    terr = sorted(set(k.get('spawnTerritories') or []))
                    todo = next(t for t in cs_kill['todos'] if t['todoIndex'] == k['todoIndex'])
                    area = sorted({a['territoryId'] for a in todo.get('areaLevelRows', [])})
                    kills.append(dict(seq=s['seq'], todoIndex=k['todoIndex'], todoText=todo['text'], areaTerritories=area, bnpcNameId=k['bnpcNameId'], name=k['name'], qty=k['qty'], counter=k['counter'],
                                      nameEvidence=k['nameEvidence'], spawn=[C.spawn_summary(root, t, k['bnpcNameId']) for t in terr]))
        for qb in d.get('questBattles', []):
            qj = C.jload(root, 'data/original-client/quest-battles/%d.json' % qb['questBattleId'])
            blockers.append(dict(seq=None, type='quest-battle', blocker='quest battle (not served; OF_QUEST_BATTLE prompt/aid-win is a test aid with no fight)',
                                 questBattleId=qb['questBattleId'], territoryTypeIds=qj['territory']['territoryTypeIds'],
                                 entryScenes=[x for q2 in c['questBattles'] if q2['questBattleId'] == qb['questBattleId'] for x in q2['entryScenes']['scenes']],
                                 placement=qb['evidence']['placement'], battleBehaviourComplete=c['completeness']['battleBehaviourComplete'],
                                 evidence='quest-battles/%d.json + class-ARC-BRD.json questBattles; enemy behaviour never complete' % qb['questBattleId']))
        entry = dict(questId=qid, name=d['name'], level=d['level'], nativeId=d['nativeId'], previous=d['requirements']['previous'],
                     previousJoin=d['requirements']['previousJoin'],
                     issuer=dict(id=d['issuer']['enpcBaseId'], name=d['issuer']['name'], territoryId=d['issuer']['territoryId'], levelRow=d['issuer']['levelRow']),
                     receiver=dict(id=d['receiver']['enpcBaseId'], name=d['receiver']['name'], territoryId=d['receiver']['territoryId'], levelRow=d['receiver']['levelRow']),
                     definitionCapabilities=caps, needs=needs, stepTypes=[[s['seq'], s['type']] for s in d['steps']], blockers=blockers, kills=kills)
        (eligible if not needs else blocked).append(entry)
    return {
        'schema': 'e27-class-arc-register/1',
        'status': 'DATA ONLY; inert (nothing loads this file); nothing was run in a client or server',
        'servedCapabilities': sorted(front),
        'servedCapabilitiesRulesSide': sorted(rules),
        'scope': 'ARC class quests Lv5-30 (class-ARC-BRD.json order, phase class): ' + ', '.join(map(str, C.CHAIN)),
        'quests': [dict(questId=e['questId'], file='%d.json' % e['questId']) for e in eligible],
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
    print('register: %d eligible, %d blocked -> %s' % (len(reg['quests']), len(reg['blocked']), a.out))


if __name__ == '__main__':
    main()
