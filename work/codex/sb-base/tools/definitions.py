from pathlib import Path
from collections import defaultdict
import hashlib,json,sys
from routes import CODEX,ROOT,DIRS,read
version=int(sys.argv[1])
slug=DIRS[version].split('-')[0]
HERE=CODEX/DIRS[version]/'definitions'
HERE.mkdir(exist_ok=True)
TARGET=f'data/original-client/quests/proposals/{slug}-definitions.json'
def npc(actor):
    p=actor.get('placement') or {}
    return dict(enpcBaseId=actor['id'],name=actor['name'],territoryId=p.get('territoryId'),
                levelRow=p.get('levelId'),position=p.get('position'),evidence='client-sheet')


def build():
    route={r['id']:r for r in read(HERE.parent/'routes/main.json')}
    items=[]
    for q,z in route.items():
        raw=read(ROOT/f'data/story/quests/quests/{q}.json')
        req=raw['requirements']
        assert [x['id'] for x in req['previousQuests']]==z['previous'] and req['previousQuestJoinMeaning']==z['previousJoin']
        issuer=npc(raw['issuer'])
        receiver=npc(raw['target'])
        rw=raw['rewards']
        rewards=dict(gil=rw['gil'],expFactor=rw['expFactor'],expAmount=rw['expAmount'],items=rw['items'],optionalItems=rw['optionalItems'],
                     systemRewards=rw['systemReward'],evidence='client-sheet')
        requirements=dict(categoryName=req['classJobCategory']['name'],categoryId=req['classJobCategory']['id'],
                          startClassJobId=(req['startClassVariant'] or {}).get('classJobId'),previous=z['previous'],
                          previousJoin=z['previousJoin'],evidence='client-sheet')
        by_seq=defaultdict(list)
        unassigned=[]
        for t in raw['objectives']['todos']:
            if t.get('completesSeq') is None:
                unassigned.append(t['index'])
            else:
                by_seq[t['completesSeq']].append(t)
        journal={r['key']:r['text'] for r in raw['text']['journal']}
        steps=[]
        for seq in sorted(set(by_seq)|{0,255}):
            ts=by_seq[seq]
            enpcs={}; eobjs={}; hints=set()
            for t in ts:
                for actor in t['targets']:
                    hints.add(actor['kind'])
                    id=actor['id']
                    levels=[p for p in t.get('levelDetails',[]) if p and p.get('object')==id]
                    for p in levels or [{}]:
                        if actor['kind']=='ENpcResident':
                            enpcs[id,p.get('levelId')]=npc(dict(actor,placement=p))
                        elif actor['kind']=='EObj':
                            eobjs[id,p.get('levelId')]=dict(eobjId=id,name=actor.get('name'),territoryId=p.get('territoryId'),levelRow=p.get('levelId'),position=p.get('position'),radius=p.get('radius'),evidence='client-sheet')
            if seq in (0,255):
                n=issuer if seq==0 else receiver
                enpcs[n['enpcBaseId'],n['levelRow']]=n
                kind='accept' if seq==0 else 'report'
            elif hints=={'ENpcResident'} and all((t['text'] or '').startswith(('和','與','找','向')) and ('對話' in t['text'] or '交談' in t['text']) for t in ts):
                kind='talk'
            elif hints=={'EObj'}:
                kind='interact-eobj'
            else:
                # Unknown stages are retained, unable to credit through any installed typed rule.
                kind='unresolved'
            steps.append(dict(seq=seq,type=kind,targetEnpc=list(enpcs.values()),targetEobj=list(eobjs.values()),
                    todos=[dict(index=t['index'],text=t['text'],qty=t['qty'],counter=None,counterMax=None) for t in ts],
                    areaRows=[dict(todoIndex=t['index'],rows=t['levels']) for t in ts if t['levels']],
                    kills=[],scenes=[],interactions=[],journalText=journal.get('SEQ_%02d'%seq)))
        parameters=[p['instruction'] for p in raw['questParams']]
        caps=sorted({k for k,found in [('quest-battle',raw['content']['questBattles']),('instance-duty',raw['content']['instanceContent']),('cutscene',raw['cutscenes']),('eobj-interact',raw['scriptEventObjects']),('emote',any(p.startswith('EMOTE') for p in parameters))] if found})
        items.append(dict(questId=q,name=z['name'],nativeId=z['nativeId'],level=z['level'],genre=z['journal'],groups=['msq:'+slug],
                requirements=requirements,issuer=issuer,receiver=receiver,steps=steps,rewards=rewards,sceneDispatch=None,clientEvidenceComplete=False,
                routeOrder=z['order'],questBattles=[dict(questBattleId=b['questBattleId'],placementCandidate=None,evidence='client-sheet') for b in raw['content']['questBattles']],
                instances=[dict(cfcId=i['cfcId'],name=i['name'],territoryId=i['territoryId'],levelRequired=i['levelRequired'],evidence='client-sheet') for i in raw['content']['instanceContent']],
                capabilities=caps,tier=None,sceneMapFile=None,sceneSchema=2,enabled=False,unassignedTodo=unassigned,
                gates=['OPEN: no verified scene dispatch, completion events or playable admission']))
    assert len(items)==len(route)>0
    return dict(schema='e25c-quest-definitions/1',note='Disabled proposal only. Never load as a playable catalog.',count=len(items),quests=items)


def main():
    result=build()
    text=json.dumps(result,ensure_ascii=False,indent=1)+'\n'
    lines=text.splitlines()
    patch=f'diff --git a/{TARGET} b/{TARGET}\nnew file mode 100644\n--- /dev/null\n+++ b/{TARGET}\n@@ -0,0 +1,{len(lines)} @@\n'
    (HERE/'definitions.patch').write_text(patch+''.join('+'+line+'\n' for line in lines),encoding='utf-8',newline='\n')
    print(len(result['quests']),len(lines),hashlib.sha256(text.encode()).hexdigest())


if __name__=='__main__':
    main()
