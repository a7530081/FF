# Offline banquet trial. Without options, check source evidence in memory only.
import argparse
import json
from math import dist
from pathlib import Path

QUESTS = Path(__file__).resolve().parents[4] / 'data/original-client/quests'


def read(name):
    return json.loads((QUESTS / name).read_bytes())


def require(ok, what):
    if not ok:
        raise ValueError('Banquet: ' + what)


def build():
    out={}
    definitions=read('definitions-e25d.json')['quests']
    layouts={z:read(f'../npcs/{z}.json') for z in [130,131,141,155]}
    actions=read('../../../work/codex/lookups/05-event-actions.json')['declared_parameter_ids']
    plans={
        65962:[(0,131,1010992,5608162,[0,1]),(1,130,1001353,3146810,[6]),
               (2,141,2005069,5608173,[8]),(3,141,2005070,5608174,[12]),
               (4,141,2005072,5572886,[16]),(255,130,1001353,3146810,[19,20])],
        65963:[(0,130,1001353,3146810,[0,1,2]),(1,131,1010997,5608170,[3,4]),
               (2,141,1010998,5608517,[7,8]),(255,155,1006384,4261335,[10])]}
    for qid,route in plans.items():
        q,=[v for v in definitions if v['questId']==qid]
        sheet=read(f'../../story/msq/quests/{qid}.json')
        lua=read(f'../../story/scenes/{qid}.json')
        doc=read(('e27-msq2x-255/' if qid==65963 else '')+f'scenes/{qid}.json')
        require(qid==sheet['id']==lua['questId']==doc['questId'] and
                q['requirements']['previous']==[v['id'] for v in sheet['requirements']['previousQuests']]==[qid-1] and
                q['requirements']['categoryId']==142 and q['level']==50,'handoff')
        for r in (q['rewards'],sheet['rewards']):
            require(r['gil']==(869 if qid==65962 else 1502) and r['expFactor']==20 and
                    not r['items'] and not r['optionalItems'],'reward')
        scenes={s['scene']:s['steps'] for s in lua['scenes']}
        defs={k:v.get('value') for k,v in lua['defines'].items()}
        for method,index in [('QuestOffer',0),('QuestAccepted',1),('QuestReward',route[-1][-1][-1]),
                             ('QuestCompleted',route[-1][-1][-1])]:
            require([i for i,v in scenes.items() if any(s['method']==method for s in v)]==[index],method)
        if qid==65962:
            require(defs['ITEM0']==2001545 and defs['ACTOR5']==1001353 and
                    any(v['method']=='NpcTrade' for v in scenes[19]),'trade')
            trade=lua['hooks']['getNpcTradeItemInfo']['steps'][0]
            require(trade['condition'].endswith('p2 == SEQ_FINISH and p3 == ACTOR5') and
                    trade['args'][0]['expr'].startswith('{1={1=ITEM0, 2=1,'),'quantity')
            unverified=['Wait 8 and 12 and investigation 16 with actions 12/13/20 inferred.',
                        'Scene 15 and object 2005071 not assigned. Verify fades, item timing and trade.']
        else:
            prompt,=[v for v in scenes[3] if v['method']=='YesNo']
            require(prompt['args'][-1]=={'define':'DEFAULT_NO'} and
                    any(v['method']=='CancelEventScene' and v['condition']==f"ret#{prompt['id']} == false"
                        for v in scenes[3]),'consent')
            unverified=['Scene order 0/1/2, 3/4 and 7/8 inferred. Require explicit approval at 3.',
                        'Playback, fades, cancellation and zone transitions unverified.']
        require(len(q['gates'])==1 and 'order-dp' in q['gates'][0],'gate')
        active=[]
        roles={s['scene']:s['role'] for it in doc['interactions'] for s in it['scenes']}
        roles.update({s['scene']:s['role'] for s in doc['unusedScenes']})
        for st,(seq,zone,actor,row,plan) in zip(q['steps'],route,strict=True):
            require(st['seq']==seq,'sequence')
            it,=[v for v in doc['interactions'] if v['sequence']==seq and v['actor']['id']==actor]
            rule,=[v for v in st['interactions'] if v['actorId']==actor]
            if qid==65963:
                mapped=read('e27-msq2x-255/65963.json')
                rule,=[v for step in mapped['steps'] if step['seq']==seq
                       for v in step['interactions'] if v['actorId']==actor]
            require(it['playPlan']==rule['playPlan'] and [v['scene'] for v in rule['playPlan']]==plan
                    and [v['scene'] for v in it['scenes']]==plan,'plan')
            if seq==0 or len(plan)>1 and qid==65962:
                gate=rule['playPlan'][1]['when']
                require((gate['returnIndex'],gate['op'],gate['value'])==(0,'==',1),'approval')
            if actor>=2000000:
                key,action={2:('EVENT_ACTION_WAITING2_MIDDLE',12),3:('EVENT_ACTION_WAITING3_LONG',13),
                            4:('EVENT_ACTION_LEVEL_SQUAT_SHORT',20)}[seq]
                source,=[v for v in actions if v['id']==defs[key]==action]
                target,=[v for v in st['targetEobj'] if v['eobjId']==actor]
                mark,=[v for v in layouts[zone]['eobjs'] if v['instanceId']==row]
                require(mark['layer']=='QST_GaiUse614' and mark['eobjBaseId']==actor and target['levelRow']==row
                        and target['territoryId']==zone and dist(target['position'],mark['position'])<.01 and
                        dict(questId=qid,seq=seq,role='target') in mark['questUses'],'object')
                target.update(layoutInstanceId=row,position=mark['position'],yaw=mark['yaw'],layer=mark['layer'])
                st.update(targetEobj=[target],eventActionId=action,eventAction=source['row'],areaRows=[])
                if seq in (2,3):
                    require([v['method'] for v in scenes[plan[0]]]==['LookAt','SystemTalk','return'],'wait')
                    rule.update(completesStep=True)
                    it.update(completesStep=True,nextSequenceOnComplete=seq+1)
            else:
                npc,=st['targetEnpc']
                ref,=[v for v in layouts[zone]['npcs'] if v['instanceId']==row and v['enpcBaseId']==actor]
                require(npc['levelRow']==row and npc['enpcBaseId']==actor and npc['territoryId']==zone and
                        dist(npc['position'],ref['position'])<.01,'npc placement')
            if qid==65962 and seq==255:
                for source in (it,rule):
                    item,=source['tradeItems']
                    require(item['eventItemId']==2001545 and source['confidence']=='structure','report')
                    item['count']=1
            if qid==65963 and seq==1:
                for source in (it,rule):
                    source['requiresConfirmationScene']=3
            for scene in it['scenes']:
                fades=[v['method'] for v in scenes[scene['scene']] if v['method'] in ('FadeIn','FadeOut')]
                if fades and fades[-1]=='FadeOut':
                    scene['fadeOutWithoutFadeIn']=True
                    it['needsFadeOrZoneMove']=True
            rule['placement']=it['placement']=dict(territoryId=zone,levelRow=row)
            st['interactions']=[rule]
            st['scenes']=[{k:v[k] for k in ('scene','offer','accepted','reward','completed')} for v in it['scenes']]
            active.append(it)
        used={s['scene'] for it in active for s in it['scenes']}
        doc.update(interactions=active,unusedScenes=[dict(scene=i,role=roles[i]) for i in sorted(scenes) if i not in used],
                   override='OF_BANQUET only. Offline stage order inferred.')
        doc['readiness'].update(mappedForPlay=False,mappedButUnconfirmed=True)
        q.update(gates=[],sceneMapFile=f'trial/scenes/{qid}.json',sceneDispatch='inferred',
                 trial=dict(switch='OF_BANQUET',requires=f'OF_QUEST_TRIAL={qid}',source='TC objectives, layouts, definitions-e25d and scene maps',
                            unverified=unverified))
        out[f'trial/{qid}.json']=q
        out[f'trial/scenes/{qid}.json']=doc
    return out

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--check',action='store_true')
    mode.add_argument('--write',action='store_true')
    args=parser.parse_args()
    for name,value in build().items():
        path=QUESTS/name
        blob=(json.dumps(value,ensure_ascii=False,indent=1)+'\n').encode()
        require(json.loads(blob)==value,'round trip '+name)
        if args.check:
            require(path.read_bytes()==blob,'stale '+name)
        elif args.write:
            path.write_bytes(blob)
    print('PASS 65962-65963 offline candidates. Dispatch and action bindings inferred.')
