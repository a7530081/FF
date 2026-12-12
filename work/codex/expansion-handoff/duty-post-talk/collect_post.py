"""Check the exact 13 post-duty conversations offline, without running game bytecode."""
from pathlib import Path
import sys
import hashlib
import gzip
import json

HERE=Path(__file__).resolve().parent
H=HERE.parent
sys.path.insert(0,str(H/'duty-return'))
import collect_pairs as p
u=p.src
CAND={67152:24,67176:21,68025:6,68089:16,68610:18,68719:8,69190:37,69313:35,69985:43,70284:17,70415:22,70481:32,70907:34}
SPEAKER={67152:"ICEHEART",67176:"TEMPLEKNIGHT01640",68025:"LYSE",68089:"LYSE",
         68610:"HIEN",68719:"RAUBAHN",69313:"MYSTERYVOICE",69985:"FOURCHENAULT",
         70284:"MYSTERIOUSPERSON",70415:"WUKLAMAT",70481:"YSHTOLA",70907:"ALPHINAUD"}


def branch(fn,stage,key,seqs,tab):
    a=p.callbacks.instructions(fn)
    end=len(a)-3
    assert a[:5]==p.old.HEADER and a[end:]==p.old.FALSE_END
    history={}
    pos=5
    while pair:=p.old.selector(a,pos,6):
        label,after=pair
        assert label not in history and after<=end
        if label!="SEQ_0":
            assert seqs[label]==tab.get(label,seqs[label])
        if label==f"SEQ_{stage}":
            pc=pos+3
            assert p.old.selector(a,pc,3)==(key,pc+21) and pc+21<=after
            assert a[pc+15][3] is False
            assert a[pc+3:pc+21]==[
                ("LOADK",7,1,0),("SELF",8,1,"GetQuestUI8AL"),("MOVE",10,5,0),
                ("CALL",8,3,2),("LE",0,7,8),("JMP",0,pc+11,0),
                ("LOADBOOL",9,0,0),("RETURN",9,2,0),
                ("SELF",9,1,"GetQuestBitFlag8"),("MOVE",11,5,0),
                ("LOADK",12,1,0),("CALL",9,4,2),("EQ",1,9,False),
                ("JMP",0,pc+18,0),("LOADBOOL",9,0,1),("LOADBOOL",9,1,0),
                ("RETURN",9,2,0),("JMP",0,end,0)]
            return dict(path=fn.path,pc=pos,actorPC=pc,uiPC=pc+4,flagPC=pc+11,prior=history)
        if label!="SEQ_0":
            assert seqs[label]!=stage
        history[label]=pos
        pos=after
    assert pos==end and "SEQ_4" in history and "SEQ_6" in history and stage==5
    return dict(path=fn.path,pc=None,prior=history)


def facts():
    out=[]
    seqs={r["Column0"]:r["Column1"] for r in u.native("QuestSystemDefine",None).values()}
    assert seqs['SEQ_FINISH']==255 and 'SEQ_0' not in seqs
    prior={(d["quest"],d["sequence"]):d for d in u.read(H/"duty-return/verified.json")["bindings"]}
    following={(d["quest"],d["stage"]):d for d in u.read(H/"territory-branches/verified.json")["rows"]}
    dt=u.read(H.parent/'dt-base/70907-return/verified.json')['quests']
    sb=u.read(H.parent/'sb-base/68089-replay/verified.json')['proof']['scenePC']['16']
    defs={k:v for q,j,k,v in u.read(p.branch.ARCHIVE/'tables/QuestDefineClient.json')['rows'] if q==70907}
    bindlevels=u.native("Level",set(range(11860651,11860657)),{"Type","Object","Territory"})
    index=u.read(H/"objective-args/sources.json")
    scope=[r for r in u.read(H/'duty-service/scope.json') if r["steps"][-1]["type"]=="talk"]
    ids={r['quest'] for r in scope}
    native=u.native('Quest',ids)
    with gzip.open(p.branch.ROUTES,'rt',encoding='utf-8') as f:
        ref={row['quest_id']:row for x in f if (row:=json.loads(x))['quest_id'] in ids}
    levels=u.native("Level",{v for t in native.values() for i in range(24) if (v:=t[f"TodoParams[{i}].ToDoLocation[0]"])},{"Type","Object","Territory"})
    names={r[0]:r[1] for r in u.read(p.branch.ARCHIVE/'tables/ENpcResident.json')['rows']}
    for r in scope:
        q=r["quest"];st=r['steps'][-1];s=st["seq"]
        tc=native[q]
        tab=u.params(tc,'QuestParams',50,'ScriptArg')
        file=(p.branch.ARCHIVE/index[str(q)]['raw']).resolve()
        assert (p.branch.ARCHIVE/'raw/luac').resolve() in file.parents
        raw=file.read_bytes()
        fs={f.path:f for f in u.iter_protos(u.parse(raw))}
        reg={}
        for f in fs.values():
            op=u.instructions(f)
            for a,b in zip(op,op[1:]):
                if a[0]=='CLOSURE' and b[0]=='SETTABLE' and b[3]==a[1]:reg[b[2]]=fs[f'{f.path}.{a[2]}']

        npc,=st["npcs"]
        key=[a for a,b in tab.items() if b==npc]
        todo=next(i for i in range(24) if tc[f'TodoParams[{i}].ToDoCompleteSeq']==s)
        lv=tc[f'TodoParams[{todo}].ToDoLocation[0]']
        ops=p.callbacks.instructions(reg["IsAcceptEvent"])

        sha=hashlib.sha256(raw).hexdigest()
        assert sha==index[str(q)]["sha256"] and sha in ref[q]["callback_source_hashes"]
        assert ref[q]["official_server_progression_verified"] is False
        assert any(x["interaction"]=="Interact" and x["sequence"]==s and
                   any(y.get("actor_id")==npc for y in x["remaining_consumers"]) for x in ref[q]["steps"])
        assert len(key)==1 and index[str(q)]["arms"][str(todo)]["pair"]==['AL',0]
        actor=key[0]
        assert [i for i in range(24) if tc[f'TodoParams[{i}].ToDoCompleteSeq']==s]==[todo]
        assert levels[lv]['Type']==8 and levels[lv]['Object']==npc
        zone=levels[lv]['Territory']
        pair=prior[q,s-2]
        area=pair["area"]
        assert pair['cfc']==r['cfc'] and pair['sha256']==sha and r['seq']==s-2 and area['stage']==s-1
        assert (zone!=area['territory'])==(q==70907)
        listener=p.listener(tc,ref[q],s,npc)
        slot=listener["slot"]
        a=branch(reg["IsAcceptEvent"],s,actor,seqs,tab)
        b=branch(reg["IsAnnounce"],s,actor,seqs,tab)
        enabled=a["pc"] is not None
        assert enabled==(b["pc"] is not None)==(q not in (67176,70415))
        assert listener['condition'] is enabled and tc[f"QuestListenerParams[{slot}].VisibleBool"] is enabled
        assert ('SEQ_0' in a['prior'])==('SEQ_0' in b['prior'])
        def positions(n):
            return [dict(level=val,**levels[val]) for i in range(24)
                    if tc[f'TodoParams[{i}].ToDoCompleteSeq']==n
                    for val in [tc[f'TodoParams[{i}].ToDoLocation[0]']]]
        ns=tc[f'TodoParams[{todo+1}].ToDoCompleteSeq']
        assert ns in (s+1,255)
        dest=positions(ns)
        extra={}
        if ns==255:
            kind="finish"
        elif q==68089:
            kind="four"
            assert [t["Object"] for t in dest]==[1021704,1022724,1021698,1021726]
            assert any(t['level']==lv and t['Object']==npc for t in positions(7))
            assert sb==[9,17,25,39]
            extra.update(repeatStage=7,scenePC=sb)
        elif q in (68610,70284):
            kind="area"
            t,=dest
            proof=following[q,ns]
            assert t['Type']==51 and t['Object']==0 and proof['sha256']==sha
            assert proof['territory']==t['Territory'] and proof['bit']==1
            extra.update(areaPC=proof['basePc'],areaSlots=proof['slots'])
        else:
            kind="talk"
            t,=dest
            assert t['Type']==8 and t['Object']!=npc
        if q in (70481,70907):
            old=dt[str(q)]
            assert old['sha256']==sha and old['territory']==area['territory'] and old['source']!=npc
            assert area['listener']['slot']==old['areaSlots'][-1]
            extra.update(reentry=old['source'],returnSlots=old['areaSlots'])
        final,=positions(255)
        assert final["Type"]==8 and npc!=final['Object']==tc['TargetEnd']
        fin=p.listener(tc,ref[q],255,tc['TargetEnd'])
        finpc=None
        if q!=69985:
            finpc,=[i for i,x in enumerate(ops) if x[3]=='SEQ_FINISH']
            assert p.old.selector(ops,finpc,6)[0]=='SEQ_FINISH'
            assert tab[p.old.selector(ops,finpc+3,3)[0]]==tc['TargetEnd']
            assert ops[finpc+6:finpc+8]==[('LOADBOOL',7,1,0),('RETURN',7,2,0)]
            assert fin['condition']
        else:
            assert not fin['condition'] and all(x[3]!='SEQ_FINISH' for x in ops)
        d=u.read(u.ROOT/f'data/story/scenes/{q}.json')
        assert d['defines'][actor]['value']==npc
        scenes={z['scene']:z['steps'] for z in d['scenes']}
        sc=CAND[q]
        f=reg[f'OnScene{sc:05d}']
        reward,=[num for num,steps in scenes.items() if any(x['method']=='QuestReward' for x in steps)]
        assert sc<reward and 'QuestReward' not in f.consts
        assert {'QuestReward','QuestCompleted'}<=set(reg[f'OnScene{reward:05d}'].consts)
        speaker='$11 (LOC_ACTOR_02)' if q==70907 else 'target'
        texts=[x['textKey'] for x in scenes[sc] if x.get('actor')==speaker and x.get('textKey')]
        if q==69190:
            assert not texts and {'PlayCutScene','CUTSCENE5','CUTSCENE6'}<=set(f.consts)
            mode='cutsceneOnly'
        else:
            assert texts and texts[0].split('_')[3]==SPEAKER[q] and all(t in f.consts for t in texts)
            mode='targetText'
        if q==70284:
            assert {'YesNo','CancelEventScene'}<=set(f.consts)
            extra['choice']=True
        if q==70907:
            binds=[x['args'][0]['define'] for x in scenes[sc] if x['method']=='BindCharacter']
            assert binds==[f'BIND_ACTOR_{i}' for i in range(13,19)]
            assert any(x['method']=='CreateCharacter' and x['id']==11 and
                       x['args'][0]['define']=='LOC_ACTOR_02' for x in scenes[sc])
            assert set(binds+['LOC_ACTOR_02'])<=set(f.consts)
            assert names[defs['LOC_ACTOR_02']]==names[npc] and defs['LOC_ACTOR_02']!=npc
            cohort=[]
            for k in binds:
                v=defs[k]
                row=bindlevels[v]
                assert row['Territory']==zone and row['Type']==8 and row['Object']!=npc
                co=p.listener(tc,ref[q],s,row['Object'])
                cohort.append([k,v,row['Object'],co['slot']])
            extra.update(bindings=cohort,sceneActor=defs['LOC_ACTOR_02'])
            mode='sixBindsAndLocalSpeaker'
        out.append(dict(quest=q,cfc=r['cfc'],sha256=sha,stage=s,previousArea=area['territory'],
            todo=todo,actor=actor,npc=npc,npcName=d['defines'][actor]['name'],level=lv,zone=zone,
            listener=listener,accept=a,announce=b,needsSeqZero='SEQ_0' in a['prior'],
            scene=dict(number=sc,path=f.path,mode=mode,textCount=len(texts),speaker=SPEAKER.get(q),
                       serverSelection="OPEN"),nextStage=ns,nextKind=kind,nextPositions=dest,
            finish=dict(listener=fin,pc=finpc,target=final,rewardScene=reward),
            authoritativeProgression="OPEN",directReward=False,extra=extra))
    assert len(out)==13 and ids==set(CAND)
    return out
