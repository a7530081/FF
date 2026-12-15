"""Opt-in 65605. No arguments verifies the trial in memory."""
import argparse
import json
from math import dist
from pathlib import Path

QUESTS = Path(__file__).resolve().parents[4] / 'data/original-client/quests'


def read(name):
    return json.loads((QUESTS / name).read_bytes())


def require(ok, what):
    if not ok:
        raise ValueError('65605: ' + what)


def build():
    q=read('e27-gap-order-6/65605.json')
    doc=read('scenes/65605.json')
    sheet=read('../../story/msq/quests/65605.json')
    lua=read('../../story/scenes/65605.json')
    require(sheet['id']==lua['questId']==doc['questId']==q['questId']==65605 and q['level']==50 and
            q['requirements']['previous']==[65598] and
            [v['id'] for v in read('../../story/msq/quests/65610.json')['requirements']['previousQuests']]==[65605],
            'handoff')
    for rew in (q['rewards'],sheet['rewards']):
        require(rew['gil']==517 and rew['expFactor']==20 and
                [(r['itemId'],r['count']) for r in rew['items']]==[(9331,1)] and
                [(r['itemId'],r['count']) for r in rew['optionalItems']]==[(7324,1),(7334,1),(7344,1),(5825,2)],
                'fixed reward and options')
    scenes={r['scene']:r['steps'] for r in lua['scenes']}
    steps={s['seq']:s for s in q['steps']}
    require(list(steps)==doc['sequences']==[0,1,2,3,4,255],'route')
    defs={k:v.get('value') for k,v in lua['defines'].items()}
    hooks=lua['hooks']['IsAcceptEvent']['steps']
    for method,index in [('QuestOffer',0),('QuestAccepted',1),('QuestReward',25),('QuestCompleted',25)]:
        require([i for i,v in scenes.items() if any(s['method']==method for s in v)]==[index],method)
    layout=read('../npcs/155.json')
    issuer,=[v for v in layout['npcs'] if v['instanceId']==4261568 and v['enpcBaseId']==1006444]
    for seq,plan in [(0,[0,1]),(255,[25])]:
        st=steps[seq]
        npc,=st['targetEnpc']
        require(npc['enpcBaseId']==defs['ACTOR0']==1006444 and npc['levelRow']==4261568 and
                npc['territoryId']==155 and dist(issuer['position'],npc['position'])<.01,'issuer')
        rule,=[v for v in st['interactions'] if v['completesStep']]
        it,=[v for v in doc['interactions'] if v['sequence']==seq and v['completesStep']]
        require(it['actor']['id']==rule['actorId']==1006444 and it['playPlan']==rule['playPlan'] and
                [v['scene'] for v in rule['playPlan']]==plan,'issuer plan')
        rule['placement']=it['placement']=dict(territoryId=155,levelRow=4261568)
    actions=read('../../../work/codex/lookups/05-event-actions.json')['declared_parameter_ids']
    for index in (2,11,16):
        require([v['method'] for v in scenes[index]]==['LookAt','return'],'look only')
    require([v['method'] for v in scenes[21]]==['return'],'empty handler')
    for index in (2,3,4,11,12,16,17,21,22):
        require([v['args'] for v in scenes[index] if v['method']=='return']==[[]],'empty return')
    for index in (3,22):
        fades=[v['method'] for v in scenes[index] if v['method'] in ('FadeOut','FadeIn')]
        require(scenes[index][0]['method']=='PlayQuestGimmickReaction' and fades[-1]=='FadeOut','tail fade')
    require(any(s['method']=='FadeIn' for s in scenes[4]) and
            any(s['method']=='Skip' and s['args']==[dict(define='SKIP_FINALIZE_AUTO_FADEIN')]
                for s in scenes[3]),'fade transition')
    require({s.get('speakerKey') for s in scenes[22] if s['method']=='Talk'}==
            {'HERETICLANCER00069','HERETIC00069'},'meeting')
    for seq,(level,last) in enumerate([(5033626,4),(5033627,12),(5033628,17),(5033631,22)],1):
        st=steps[seq]
        obj,=st['targetEobj']
        oid=2004651+seq
        row,=[v for v in layout['eobjs'] if v['instanceId']==level and v['eobjBaseId']==oid]
        todo=sheet['objectives']['todos'][seq-1]
        loc,=todo['levelDetails']
        require(defs[f'EOBJECT{seq-1}']==oid==obj['eobjId']==loc['object'] and
                loc['levelId']==obj['levelRow']==level and loc['levelType']==45 and
                loc['territoryId']==obj['territoryId']==155 and row['layer']=='QST_GaiUse406' and
                dist(obj['position'],row['position'])<.01 and dist(loc['position'],row['position'])<.01,'location')
        obj.update(layoutInstanceId=level,yaw=row['yaw'],layer=row['layer'],position=row['position'])
        prefix=f'== SEQ_{seq} and p3 == EOBJECT{seq-1}'
        require(any(s['args']==[True] and s.get('condition','').endswith(prefix) for s in hooks) and
                any(s['args']==[False] and prefix+' and 1 <= p1:GetQuestUI8AL' in s.get('condition','')
                    for s in hooks),'object gate')
        if seq<4:
            symbol,aid,name,time='EVENT_ACTION_WAITING2_MIDDLE',12,'等待',5
            msg,=[s for s in scenes[last] if s['method']=='SystemTalk']
            require(st['type']=='wait-at-location' and '等待' in todo['text'] and
                    msg['textKey'].endswith(f'SYSTEM_000_0{2*seq}0') and '離開了' in msg['text'],'wait order')
            for index in ([3,4] if seq==1 else [last]):
                require(any(s['method']=='BindCharacter' and s['args']==[dict(define=f'LUA_ACTOR_GAIUSE{1413+seq}')]
                            for s in scenes[index]),'same lancer')
        else:
            symbol,aid,name,time='EVENT_ACTION_LOOKOUT_LONG',41,'實行',10
            require(st['type']=='interact-eobj' and '張望' in todo['text'],'lookout')
        action,=[a for a in actions if a['id']==aid]
        spec=action['row']
        require(defs[symbol]==aid and any(v['quest']==65605 and v['symbol']==symbol for v in action['uses']) and
                (spec['Name'],spec['CastTime'],spec['StartAnimation'],spec['LoopAnimation'],spec['EndAnimation'])==
                (name,time,175,176,177),'native event action')
        st.update(eventActionId=aid,eventAction=spec)
        rule,=[v for v in st['interactions'] if v['actorId']==oid]
        it,=[v for v in doc['interactions'] if v['sequence']==seq and v['actor']['id']==oid]
        require(rule['headScene']==it['headScene']==rule['e27Basis']['use']==last and
                rule['playPlan']==it['playPlan'] and rule['completesStep']==it['completesStep']==(seq==4),
                'original object interaction')
        if seq==1:
            # The original summary has only scene 4. No measured scene flags exist for the transition.
            it['scenes'].insert(0,dict(scene=3,role='fade-transition',returns=[dict(cond=None,args='[]')],
                isCutscene=False,cutscenes=[],fadeOutWithoutFadeIn=True,hasFade=True,handsOverItems=False,
                startsQuestBattle=None,speakers=[],talkLines=0,offer=False,accepted=False,reward=False,
                completed=False,empty=False))
            doc['unusedScenes']=[v for v in doc['unusedScenes'] if v['scene']!=3]
            plan=[dict(scene=3,playAfter=None,when=None),
                  dict(scene=4,playAfter=3,when=dict(returnIndex=None,op='any',value=None,
                                                   meaning='after transition returns'))]
        else:
            plan=rule['playPlan']
        if seq==4:
            it['scenes'][0]['fadeOutWithoutFadeIn']=True
        for v in (it,rule):
            v.update(headScene=plan[0]['scene'],playPlan=plan,completesStep=True,confidence='e27-inferred',
                     placement=dict(territoryId=155,levelRow=level))
        it.update(nextSequenceOnComplete=seq+1 if seq<4 else 255,needsFadeOrZoneMove=seq in (1,4),
                  basis=['E27 objective order and matching Lua actors. Only the final scene advances.'])
        require([v['scene'] for v in it['scenes']]==[v['scene'] for v in plan] and
                plan[-1]['scene']==last and sum(r['completesStep'] for r in st['interactions'])==1,'advance once')
    q.pop('e27',None)
    q.update(sceneMapFile='trial/scenes/65605.json',gates=[],capabilities=[],sceneDispatch='inferred',
             trial=dict(switch='OF_TRAITOR',requires='OF_QUEST_TRIAL=65605',
                        source='e27-gap-order-6, TC quest and layout, Lua, 05-event-actions declared_parameter_ids',
                        contract=['Only 4, 12, 17, 22 complete object interactions. All return [].',
                                  'EventAction 12 CastTime 5 then 41 CastTime 10. Animation rows 175/176/177.'],
                        unverified=['3 to 4 inferred by same bound actor and fade. LookAt 2/11/16 and empty 21 omitted.',
                                    'Time units, transitions, recovery after scenes 3 and 22 and rewards OPEN.']))
    doc.update(override='Trial only. INFERRED first wait transition and three final messages. Live verification OPEN.')
    doc['readiness'].update(mappedForPlay=False,mappedButUnconfirmed=True,stepsWithOrderDpOnly=[],stepsWithoutMapping=[])
    return {'trial/65605.json':q,'trial/scenes/65605.json':doc}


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
    print('PASS 65605: three waits, lookout, original returns, event actions and rewards. Live OPEN.')
