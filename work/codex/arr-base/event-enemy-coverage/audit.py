"""Reconcile each ARR event-enemy step with generated named and unnamed spawn rows."""
import json
import sys
from collections import defaultdict
from pathlib import Path

ARR = Path(__file__).resolve().parent.parent


def load(path):
    return json.loads(path.read_bytes())


def inventory(root):
    model = load(ARR / 'roadmap.json')
    ids = set(next(r['quest_ids'] for r in model['counts'] if r['token'] == 'event-enemy'))
    data = root / 'data/original-client/quests'
    defs = {r['questId']:r for r in load(data / 'definitions-e25d.json')['quests']}
    spawns = load(data / 'spawn-groups-e25d.json')
    named = defaultdict(list)
    unnamed = defaultdict(set)
    for g in spawns['groups']:
        for p in g['placements']:
            named[g['questId'],g['seq'],p.get('bnpcBaseId'),p.get('levelRow')].append(
                dict(name=g.get('bnpcNameId'), kind=g['kind'], territory=g.get('territoryId'),
                     spawn=p.get('spawnAtSeq'), despawn=p.get('despawnAtSeq')))
    for p in spawns['unnamedPlacements']:
        unnamed[p['questId'],p['seq']].add((p.get('bnpcBaseId'),p.get('levelRow')))
    rows = []
    statuses = load(ARR / 'quest-status.json')
    for node in statuses:
        qid=node['id']
        if qid not in ids:
            continue
        steps=[]
        for step in defs.get(qid,{}).get('steps',[]):
            seq=step['seq']
            by_member={}
            for k in step.get('kills',[]):
                e=k.get('eventEnemy')
                if not e:
                    continue
                base, level=k.get('bnpcBaseId'),e.get('levelRow')
                key=base,level
                if key not in by_member:
                    by_member[key]=dict(base=base, level=level, catalogName=k.get('bnpcNameId'),
                                        quantity=k.get('qty'), counter=k.get('counter'), todo=k.get('todoIndex'),
                                        placement=(e.get('placement') or {}).get('territoryId'),
                                        groups=named[qid,seq,base,level], unnamed=key in unnamed[qid,seq],
                                        definitionRows=0)
                by_member[key]['definitionRows']+=1
            if by_member:
                steps.append(dict(seq=seq, type=step['type'], talkTargets=[n['enpcBaseId'] for n in step.get('targetEnpc',[])],
                                  members=list(by_member.values())))
        rows.append(dict(id=qid,name=node['name'],stations=node['stations'],steps=steps,
                         remaining='需同一階段、同一 Level 的觸發、死亡及去重證據；重進、離區與重生另驗'
                         if steps else 'E25d 此任務無 eventEnemy 步驟，需核對原始監聽列或缺失定義'))
    assert len(rows)==127
    return rows


if __name__=='__main__':
    print(json.dumps(inventory(Path(sys.argv[1])),ensure_ascii=False,indent=2))
