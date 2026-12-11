"""Audit exact legacy quest points for each historical candidate and known decision."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path

def read(p):
    return json.loads(p.read_bytes())

def inspect(root, native_path):
    evidence = root/'work/e25d/out/kill-evidence.json'
    historical = read(evidence)['rows']
    native = {(r['quest'],r['seq'],r['base']):r for r in read(native_path)['rows']}
    lookup = defaultdict(set)
    for territory in sorted({t for r in historical for t in r['territories']}):
        path = root/f'data/original-client/spawns/{territory}.json'
        if not path.is_file():
            continue
        document = read(path)
        if document['territory']['territoryType'] != territory:
            raise ValueError(path)
        for g in document['separate']['legacyQuest']:
            for p in g['points']:
                lookup[territory,p['instanceId']].add((g['bnpcBase']['value'],g['bnpcName']['id']['value'],g['groupKey']))
    candidates,controls = [],[]
    for r in historical:
        q,s,b,lv = (r[k] for k in ('questId','seq','bnpcBaseId','layoutLevelRow'))
        points=sorted({hit for t in r['territories'] for hit in lookup[t,lv]})
        ids={n for base,n,k in points if base==b and str(n) in r['pairs']}
        if r['decision']!='candidate':
            if r['decision'] in ('bind','bind-sole') and ids:
                controls.append({'quest':q,'seq':s,'base':b,'level':lv,'names':sorted(ids),'expected':r['bnpcNameId']})
            continue
        nrow=native[q,s,b]
        slots=[]
        for v in nrow['slots']:
            if v['ActorSpawnSeq']!=s:continue
            row=v['level'] or {}
            nearby=sorted(lookup[row.get('Territory'),v['ConditionValue']])
            slots.append({'level':v['ConditionValue'],'type':row.get('Type'),'base':row.get('Object'),
                          'territory':row.get('Territory'),'legacy':nearby})
        if not points: status='no-exact-instance'
        elif len(ids)!=1:status='base-or-name-conflict'
        elif r['stepNamesOtherMonsters']:status='review-step-text'
        else: status='inferred'
        # A flattened historical Level can belong to another step. Check all native same-stage
        # targets and all legacy candidates before assigning a quest-wide (quest,seq,base) name.
        decision=status
        if status=='inferred' and (not slots or lv not in {v['level'] for v in slots}
           or not all(v['type']==9 and v['base']==b and v['territory'] in r['territories']
                      and {(a,n) for a,n,k in v['legacy']}=={(b,next(iter(ids)))} for v in slots)):
            decision='review-native-membership'
        candidates.append(dict(quest=q,seq=s,base=b,level=lv,territories=r['territories'],exactPoints=points,
                               legacyNames=sorted(ids),otherStepNames=r['stepNamesOtherMonsters'],
                               rawSlots=slots,historicalJoin=status,decision=decision))
    if len(candidates)!=59 or len(controls)!=64 or any(c['names']!=[c['expected']] for c in controls):
        raise ValueError('historical population or hold-out changed')
    return {'evidence_sha256':hashlib.sha256(evidence.read_bytes()).hexdigest(),'historical':dict(Counter(c['historicalJoin'] for c in candidates)),
            'decisions':dict(Counter(c['decision'] for c in candidates)),'controls':controls,'rows':candidates}

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    here=Path(__file__).resolve().parent
    doc=inspect(args.root,here.parent/'native-levels.json')
    args.out.write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(doc['historical'],doc['decisions'])
