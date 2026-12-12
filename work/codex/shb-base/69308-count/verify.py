"""69308, quantity-dependent dialogue. Only inspect local data and decoded instructions."""
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def collect():
    if not __debug__:
        raise RuntimeError("assertions required")
    src=b.module(HAND/"short-main")
    n,t,k,line,ref,ops,tab,seqs,digest=next(src.sources([69308]))
    from luab_decode import decode_ins
    meta=b.read(HAND/"objective-args/sources.json")[str(n)]
    raw=(src.m.ARCH/meta["raw"]).read_bytes()
    assert sha(raw)==digest and not k["enabled"]
    registered=src.m.registered(raw)
    previous=HERE.parent/"69308-route/verified.json"
    old=b.read(previous)
    plan,=[p for p in old["plans"] if p["Id"]==69308]
    assert not old["live"] and not old["registered"] and plan["Sha"]==digest
    s,=[r for r in plan["Steps"] if r["Stage"]==3]
    assert s["Scenes"]==[58,59] and s["Actor"]["Npc"]==tab["ACTOR7"]==1033808
    assert t["QuestListenerParams[43].ActorSpawnSeq"]==3 and t["QuestListenerParams[43].Listener"]==1033808
    for i,key,num in [(7,"ITEM0",2003001),(16,"ITEM1",2003002)]:
        assert t[f"QuestParams[{i}].ScriptInstruction"]==key
        assert t[f"QuestParams[{i}].ScriptArg"]==tab[key]==num
    assert t["TodoParams[1].ToDoCompleteSeq"]==2 and t["TodoParams[1].ToDoQty"]==3
    assert t["TodoParams[2].ToDoCompleteSeq"]==3 and t["TodoParams[2].ToDoQty"]==1
    ct=ops["IsTodoChecked"]
    assert ct[21]==("EQ",0,2,1) and ct[23][3]=="GetQuestUI8AH" and ct[26]==("LE",1,263,5)
    assert registered["IsTodoChecked"].consts[7]==3
    assert ct[32]==("EQ",0,2,2) and ct[34][3]=="GetQuestUI8AL" and ct[37][0]=="LE"
    assert registered["IsTodoChecked"].consts[ct[37][2]-256]==1
    items=ops["GetEventItems"]
    fields=[]
    for stage,start,j,key,field in [(2,21,25,"ITEM0","DL"),(2,21,30,"ITEM1","EH"),(3,37,41,"ITEM1","BH"),
                                   (4,48,52,"ITEM1","BH"),(255,59,63,"ITEM1","BH")]:
        assert items[start][3]==("SEQ_FINISH" if stage==255 else f"SEQ_{stage}")
        assert items[j][3]==key and items[j+1][3]=="GetQuestUI8"+field
        assert items[j+3]==("CALL",items[j+1][1],3,2)
        fields.append(dict(stage=stage,item=tab[key],field=field,pc=j))
    assert not {"getNpcTradeItemInfo","GetNpcTradeItems"}.intersection(registered)
    assert not any("NpcTrade" in fn.consts for fn in registered.values())
    scene=ops["OnScene00059"]
    fn=registered["OnScene00059"]
    assert list(scene[7:10])==[("SELF",3,1,"GetNumOfItems"),("GETTABLE",5,0,"ITEM1"),("CALL",3,3,2)]
    assert not any(x[1]==3 for x in scene[10:876])
    assert decode_ins(fn.code[384])==("LE",0,307,3) and fn.consts[307-256]==8
    assert decode_ins(fn.code[619])==("EQ",0,3,408) and fn.consts[408-256]==7
    for pc,dest in [(385,619),(618,1175),(620,860),(859,1175)]:
        assert scene[pc]==("JMP",0,dest,0)
    _,trace=src.m.links.functions(k,meta)
    path=trace["textTable"]
    assert path=="tables/quest/037/LucKmi102_03772.json"
    text=src.m.ARCH/path
    rows={idx:(key,value) for idx,key,value in b.read(text)["rows"]}
    table=[]
    for idx,key,sc,pc,markers in [
        (25,"TODO_01",None,None,["3","牙"]),
        (72,"ALISAIE_000_083",7,87,["3"]),
        (73,"ALISAIE_000_084",7,93,["牙","贏"]),
        (85,"RYNE_000_121",58,18,["牙","交"]),
        (88,"RYNE_000_124",59,339,["7"]),
        (89,"RYNE_000_125",59,397,["<20>","獲勝"]),
        (92,"RYNE_000_128",59,632,["7","平手"]),
        (95,"RYNE_000_131",59,871,["<20>","阿莉塞","獲勝"])]:
        label,value=rows[idx]
        assert label=="TEXT_LUCKMI102_03772_"+key and all(m in value for m in markers)
        if sc is not None:
            assert ops[f"OnScene{sc:05d}"][pc][3]==label
        table.append(dict(row=idx,key=key,scene=sc,pc=pc))
    for pc in [397,632,871]:
        assert scene[pc-3]==("SELF",9,2,"Talk")
        if pc==632:
            assert scene[pc+4]==("CALL",9,10,1)
        else:
            assert scene[pc+4]==("MOVE",19,3,0) and scene[pc+5]==("CALL",9,11,1)
    return dict(quest=n,registered=False,enabled=False,live=False,replayed=False,
                previousSha256=sha(previous.read_bytes()),scriptSha256=digest,routeLine=line,
                textTable=path,textSha256=sha(text.read_bytes()),rows=table,fields=fields,
                scene=59,quantitySource=dict(item=2003002,getter="GetNumOfItems",pc=7,register=3),
                branches=[dict(pc=384,constantIndex=51,minimum=8,row=89,result="win"),
                          dict(pc=619,constantIndex=152,equals=7,row=92,result="draw"),
                          dict(pc=860,maximum=6,row=95,result="loss")],
                open=["drop-count","EH-to-BH","quantity-at-scene-entry","deduction","dispatch","live"])

if __name__=="__main__":
    data=collect()
    (HERE/"verified.json").write_text(json.dumps(data,indent=1)+"\n",encoding="utf8",newline="\n")
    print(data["quest"],data["branches"])
