"""Offline 70284 audit. Read table rows and decode Lua instructions as data only."""
from pathlib import Path
import gzip
import hashlib
import importlib.util
import json
import sys

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
H=HERE.parents[1]/'expansion-handoff'
spec=importlib.util.spec_from_file_location('stage_evidence',H/'duty-stage-links/verify.py')
tr=importlib.util.module_from_spec(spec)
spec.loader.exec_module(tr)
p=tr.c
u=p.src
read=u.read
Q=70284
ARCH=p.branch.ARCHIVE
STAGES=[0,1,2,3,4,5,6,255]
ZONES={0:1162,1:1164,2:1184,3:1184,4:1181,5:1168,6:1162,255:1162}


def get_ref():
    with gzip.open(p.branch.ROUTES,'rt',encoding='utf8') as stream:
        for n,line in enumerate(stream,1):
            r=json.loads(line)
            if r['quest_id']==Q:
                assert r['official_server_progression_verified'] is False
                assert [s['sequence'] for s in r['steps']]==[0,1,3,5,255]
                return r,n
    raise ValueError(Q)


def scenes(raw,tab,trace,ref,tc,levels):
    fs={f.path:f for f in u.iter_protos(u.parse(raw))}
    regs={}
    for f in fs.values():
        ops=u.instructions(f)
        for a,b in zip(ops,ops[1:]):
            if a[0]=='CLOSURE' and b[0]=='SETTABLE' and b[1]==0 and b[3]==a[1]:
                k=b[2]
                if isinstance(k,str) and k.startswith('OnScene') and k[7:].isdigit():
                    num=int(k[7:])
                    assert num not in regs
                    regs[num]=fs[f'{f.path}.{a[2]}']
    code={num:p.callbacks.instructions(fn) for num,fn in regs.items()}
    local={r['scene']:r['steps'] for r in read(u.ROOT/f'data/story/scenes/{Q}.json')['scenes']}
    rows={j:(k,text) for j,k,text in read(ARCH/trace['textTable'])['rows']}
    assert rows[26][1]==rows[27][1]=='和零對話' and '穿過大門' in rows[4][1]
    assert rows[24][1]==rows[25][1] and rows[28][1]==rows[29][1]
    key=rows[68][0]
    choice,=[v['value'] for r in ref['steps'] if r['sequence']==3 for v in r['remaining_consumers']
             if v.get('field')=='DialogueChoices']
    assert choice==[{'Prompt':key,'Type':'YesNo','Yes':True}]
    assert [v['scene'] for v in trace['yesNo'] if v['textKey']==key]==[17]
    assert code[17][57:64]==[
        ('SELF',6,0,'YesNo'),('GETTABLE',8,0,key),('CALL',6,3,2),
        ('EQ',0,6,False),('JMP',0,64,0),('SELF',7,0,'CancelEventScene'),('CALL',7,2,1)]
    assert code[17][60][-1] is False and code[17][72]==('RETURN',6,2,0)
    assert all(not (x[1]==6 and x[0]!='RETURN') for x in code[17][64:72])
    bind=[x['args'][0]['define'] for x in local[17] if x['method']=='BindCharacter']
    assert bind==['BIND_ACTOR04','BIND_ACTOR05','BIND_ACTOR06']
    cohort=[]
    for j,symbol in enumerate(bind):
        v=tab[symbol]
        co=levels[v]
        assert symbol in regs[17].consts and co['Territory']==1184 and co['Type']==8
        slots=[p.listener(tc,ref,i,co['Object'])['slot'] for i in (3,4)]
        assert slots==[20+j,28+j]
        cohort.append([symbol,v,co['Object'],slots])
    def call(num,pc,a,method,symbol):
        assert code[num][pc:pc+3]==[
            ('SELF',a,0,method),('GETTABLE',a+2,0,symbol),('CALL',a,3,1)]
        assert any(x['method']==method and x['args'][0]['define']==symbol for x in local[num])
    assert {k for k,fn in regs.items() if 'LogMessageContentOpen' in fn.consts}=={1,25}
    logs=[]
    for num,reg,pc,i,content in [(1,7,493,0,91),(25,3,17,1,20091)]:
        symbol=f'INSTANCEDUNGEON{i}'
        image=f'SCREENIMAGE_{i}'
        call(num,pc-8,reg,'ScreenImage',image)
        call(num,pc,reg,'LogMessageContentOpen',symbol)
        assert tab[symbol]==content and tab[image]==1212+i
        logs.append(dict(scene=num,path=regs[num].path,pc=pc,screen=tab[image],content=content))
    cut={}
    for n,expected in [(13,[3168]),(24,[3169,3170]),(38,[3171,3172,3173])]:
        cuts=[x['args'][0]['define'] for x in local[n] if x['method']=='PlayCutScene']
        assert [tab[v] for v in cuts]==expected and set(cuts)<=set(regs[n].consts)
        cut[n]=expected
    call(24,11,3,'PlayCutScene','CUT_SCENE_02')
    call(24,17,3,'PlayCutScene','CUT_SCENE_03')
    assert {k for k,fn in regs.items() if 'QuestReward' in fn.consts}=={43}
    assert 'QuestCompleted' in regs[43].consts
    prompts={v['scene']:v['textRow'] for v in trace['yesNo']}
    assert [prompts[num] for num in (26,27,33,34,35)]==[52,69,52,69,70]
    assert code[28][-3:]==[('LOADBOOL',3,1,0),('RETURN',3,2,0),('RETURN',0,1,0)]
    assert set(x[3] for x in code[28] if x[0]=='SELF')=={'FadeOut','WaitForFade','Skip'}
    return dict(table=trace['textTable'],journalRows=[3,4,5],todoRows=[26,27,28],
                yesNo=dict(scene=17,path=regs[17].path,row=68,pc=57,cancelPC=62,returnPC=72,
                           binds=cohort,prompt=key),travelRows=prompts,fadeOnly=28,
                cutscenes=cut,contentMessages=logs,rewardScene=43,serverSceneSelection='OPEN')


def verify():
    data=tr.added_json(HERE.parent/'definitions/definitions.patch')
    entry,=[x for x in data['quests'] if x['questId']==Q]
    assert not entry['enabled'] and not entry['clientEvidenceComplete']
    digest=tr.digest(entry)
    assert [r['seq'] for r in entry['steps']]==STAGES
    steps={x['seq']:x for x in entry['steps']}
    assert [steps[i]['type'] for i in STAGES]==[
        'accept','unresolved','unresolved','talk','unresolved','unresolved','unresolved','report']
    meta=read(H/'objective-args/sources.json')[str(Q)]
    file=(ARCH/meta['raw']).resolve()
    assert (ARCH/'raw/luac').resolve() in file.parents and file.suffix=='.luac'
    raw=file.read_bytes()
    ref,line=get_ref()
    sha=hashlib.sha256(raw).hexdigest()
    assert sha==meta['sha256'] and sha in ref['callback_source_hashes']
    tc=u.native('Quest',{Q})[Q]
    tab=u.params(tc,'QuestParams',50,'ScriptArg')
    seqs={r['Column0']:r['Column1'] for r in u.native('QuestSystemDefine',None).values()}
    assert 'SEQ_0' not in seqs and 'SEQ_0' not in tab and seqs['SEQ_FINISH']==255
    sysdefs=u.native('EventSystemDefine',{427,428,476})
    assert [(v['Column0'],v['Column1']) for _,v in sorted(sysdefs.items())]==[
        ('BASE_ID_PLAYER',5010000),('BASE_ID_TERRITORY_TYPE',5020000),('OBJ_KIND_PC',1)]
    ev,trace=tr.functions(entry,meta)
    marks={s:tc[f'TodoParams[{i}].ToDoLocation[0]'] for i,s in enumerate(STAGES[1:])}
    marks[0]=tc['IssuerLocation']
    objs={2013408:10160207,2013409:10110229,2013412:10110421,2013504:10113386}
    source={row[7]:row[0] for row in read(ARCH/'tables/Level.json')['rows'] if row[7] in objs}
    assert objs==source
    names={row[0]:row[1] for row in read(ARCH/'tables/EObjName.json')['rows'] if row[0] in objs}
    levels=u.native('Level',set(marks.values())|set(objs.values())|
                    {n for k,n in tab.items() if k.startswith(('POPRANGE','BIND_ACTOR'))},
                    {'Territory','Type','Object'})
    placements={}
    for base,lv in objs.items():
        assert levels[lv]['Object']==base and levels[lv]['Type']==45
        placements[base]=dict(name=names[base],level=lv,zone=levels[lv]['Territory'])
    assert [r['zone'] for r in placements.values()]==[959,1162,1184,1181]
    assert levels[tab['POPRANGE3']]=={'Object':0,'Type':40,'Territory':1181}
    places={k:r['PlaceName'] for k,r in p.terms.rows('TerritoryType',['PlaceName'],set(ZONES.values())|{959}).items()}
    assert places[1164]==places[1184]==4431 and places[1168]==places[1181]==4441
    placeNames={x[0]:x[1] for x in read(ARCH/'tables/PlaceName.json')['rows'] if x[0] in places.values()}
    assert placeNames[4431]=='月面地下溪谷' and placeNames[4441]=='紅月深處'

    assert [tr.targets(steps[k]) for k in [0,3,255]]==[[1045662],[1045667],[1045671]]
    assert [tc['IssuerStart'],tc['TargetEnd']]==[1045662,1045671]
    assert levels[marks[0]]['Object']==tc['IssuerStart']
    assert levels[marks[255]]['Object']==tc['TargetEnd']
    talk,=[x for x in read(H/'duty-post-talk/verified.json')['rows'] if x['quest']==Q]
    assert talk['sha256']==sha and talk['nextStage']==4 and talk['scene']['number']==17
    assert talk['accept']['pc']==173 and talk['announce']['pc']==131
    assert talk['npc']==levels[marks[3]]['Object']==1045667 and talk['extra']['choice']
    assert talk['finish']['rewardScene']==43
    by_stage={i:steps[i]['type'] for i in STAGES}
    catalog=[x for x in read(H/'duty-service/scope.json') if x['quest']==Q]
    assert [x['seq'] for x in catalog]==[1,5] and all(x['sha256']==digest for x in catalog)
    links={s['seq']:s for seg in catalog for s in seg['steps']}
    assert set(links)=={1,2,3,5,6,255}
    route=[]
    for i,s in enumerate(STAGES):
        step=steps[s]
        level=levels[marks[s]]
        assert level['Territory']==ZONES[s]
        assert level['Type']==(8 if s in [0,3,255] else 51)
        if not s:
            route.append(dict(stage=s,level=marks[s],zone=ZONES[s],kind='accept',npc=tc['IssuerStart']))
            continue
        todo,=step['todos']
        key=f'TodoParams[{i-1}].'
        assert tc[key+'ToDoCompleteSeq']==s and todo['index']==i-1
        assert todo['qty']==tc[key+'ToDoQty']==1 and todo['counter'] is None
        assert step['areaRows']==[dict(todoIndex=i-1,rows=[marks[s]])]
        assert meta['arms'][str(i-1)]['pair']==['AL',0]
        assert not any(step[k] for k in ('interactions','kills','scenes'))
        projected=dict(seq=s,type=by_stage[s],todos=[1],
                       npcs=[x['enpcBaseId'] for x in step['targetEnpc']],
                       objects=[x['eobjId'] for x in step['targetEobj']],kills=0,interactions=0)
        if s in links:
            assert links[s]==projected
        else:
            assert s==4 and projected['npcs']==[1045667] and projected['objects']==[2013408,2013409]
            gap=projected
        route.append(dict(stage=s,kind=by_stage[s],level=marks[s],zone=ZONES[s],
                          targets=tr.targets(step),todo=i-1))
    bridge=tr.stage(steps[4],'area',1181,tc,levels,ev,tab,seqs)
    assert [c['slot'] for c in bridge['contacts']]==[26,24,25]
    assert [c['accept']['actorPC'] for c in bridge['contacts']]==[296,272,284]
    assert [c['announce']['actorPC'] for c in bridge['contacts']]==[212,200,206]
    for c in bridge['contacts']:
        assert c['accept']['result']=='UI8AL<1' and c['announce']['result']=='false'
        assert p.listener(tc,ref,4,c['actor'])['slot']==c['slot']
        lv=marks[3] if c['actor']==1045667 else objs[c['actor']]
        c.update(level=lv,territory=levels[lv]['Territory'])
        assert c['territory']!=1181
    assert [tc[f'QuestListenerParams[{j}].Listener'] for j in range(27,31)]==[
        1045666,1045668,1045669,1045670]
    assert all(tc[f'QuestListenerParams[{j}].ActorDespawnSeq']==255 for j in range(27,31))
    assert tc['QuestListenerParams[26].ActorDespawnSeq']==3
    areas={}
    for rec in read(H/'territory-branches/verified.json')['rows']:
        if rec['quest']!=Q:
            continue
        proof=p.branch.analyze(Q,rec['function'],rec['basePc'],meta,tc,seqs)
        s=proof['stage']
        assert proof['territory']==ZONES[s] and proof['bit']==1 and proof['needsSeqZero']
        assert proof['predicate']=='territory_and_unset_bit' and proof['slots']==rec['slots']
        assert p.listener(tc,ref,s,5020000)['slot']==proof['slots'][0]
        areas[s]=dict(slot=proof['slots'][0],pc=proof['basePc'],zone=proof['territory'],
                      stagePC=proof['guard'][0],bit=1,needsSeqZero=True)
    assert [(s,a['slot'],a['pc']) for s,a in sorted(areas.items())]==[(2,12,119),(4,23,248),(6,37,392)]
    assert areas[4]['stagePC']==245 and talk['extra']['areaPC']==248
    directors,assign=p.director(raw,tab,seqs)
    assert set(assign)=={1,5}
    cf=p.terms.rows('ContentFinderCondition',['TerritoryType','Content','ContentLinkType'],{823,964})
    ic=p.terms.rows('InstanceContent',['ContentFinderCondition'],{91,20091})
    prior={d['sequence']:d for d in read(H/'duty-return/verified.json')['bindings'] if d['quest']==Q}
    duty=[]
    for s,cfc,content,slot,pc,pre in [(1,823,91,5,6,1162),(5,964,20091,31,28,1181)]:
        old=prior[s]
        assert old['sha256']==sha and old['function']==directors and old['cfc']==cfc
        assert assign[s]['content']==content==old['content'] and assign[s]['pc']==pc==old['pc']
        assert p.listener(tc,ref,s,5010000)['slot']==slot
        assert cf[cfc]==dict(Content=content,TerritoryType=ZONES[s],ContentLinkType=1)
        assert ic[content]['ContentFinderCondition']==cfc
        assert old['instanceZone']==ZONES[s] and old['area']['territory']==ZONES[s+1]
        hint,=[v['known_step_fields'] for r in ref['steps'] if r['sequence']==s
               for v in r['remaining_consumers'] if v.get('interaction')=='Duty']
        assert hint['TerritoryId']==pre==ZONES[s-1] and hint['DutyOptions']['ContentFinderConditionId']==cfc
        assert hint['DutyOptions']['Enabled'] is (s==1)
        duty.append(dict(stage=s,slot=slot,pc=pc,cfc=cfc,content=content,zone=ZONES[s],
                         hintZone=pre,hintEnabled=hint['DutyOptions']['Enabled']))
    info=scenes(raw,tab,trace,ref,tc,levels)
    assert [x['content'] for x in info['contentMessages']]==[x['content'] for x in duty]
    service=(H/'duty-service/duty-service.patch').read_text(encoding='utf8')
    contact=(H/'duty-talk-service/contact.patch').read_text(encoding='utf8')
    assert '[(70284,1)]=new(823,91,1164,5,1184,12,true,3,"talk")' in service
    assert '[(70284,5)]=new(964,20091,1168,31,1162,37,true,255,"report")' in service
    assert '[(70284,4)]' not in service
    assert '[70284]=new(1,823,91,1164,3,4,1045667,10110405,1184,16,17,true,true,null,[])' in contact
    assert 'r.Choice ? t.Agreed is true' in contact
    return dict(quest=Q,raw=meta['raw'],sha256=sha,definitionSha256=digest,r10Line=line,
                route=route,missingScopeStep=gap,areas=areas,duties=duty,extraContacts=bridge['contacts'],
                objectSources=placements,placeNames=placeNames,territoryNames=places,
                popRangeCandidate=dict(level=tab['POPRANGE3'],zone=1181),scenes=info,
                hostDispatch='OPEN',automaticCompletion=False)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    result=verify()
    (HERE/'verified.json').write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode('utf8'))
    print('70284', [x['stage'] for x in result['route']], result['areas'][4],
          [a['slot'] for a in result['extraContacts']], [a['content'] for a in result['duties']])
