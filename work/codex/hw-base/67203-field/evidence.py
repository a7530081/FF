"""Static layout and counting evidence; no name bindings, registration or execution."""
import math,struct,json,sys
from pathlib import Path
from hashlib import sha256
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as batch

def collect():
    if not __debug__:raise RuntimeError("assertions required")
    short=batch.module(HAND/"short-main")
    layout=batch.module(WORK/"sb-base/68060-intro")
    n,t,q,line,ref,ops,tab,seqs,digest=next(short.sources([67203]))
    assert not q["enabled"] and line==1668 and t["Id"]=="HeaVna705_01667"
    assert digest=="ae40895f5060f54d29cb628b233a45d0074495e18e4dc35a951220668eb8cd50"
    src=batch.read(HAND/"objective-args/sources.json")[str(n)]["raw"]
    raw=(short.m.ARCH/src).read_bytes()
    assert sha256(raw).hexdigest()==digest
    consts=short.m.registered(raw)["IsTodoChecked"].consts
    assert [(st["seq"],st["type"],st["todos"][0]["qty"])for st in q["steps"][1:3]]==[(1,"unresolved",1),(2,"unresolved",7)]
    assert [t[f"TodoParams[{j}].{key}"] for j in range(2) for key in ("ToDoCompleteSeq","ToDoQty","ToDoLocation[0]")]==[1,1,5867829,2,7,5934974]
    ids=[5867945,5867947,5867948,5867949,5867950,5867951,5867952]
    bases=[4391,4392,4393,4393,4394,4395,4396]
    lv=short.u.native("Level",{*ids,5867829,5867837,5932938,5934974})
    assert [lv[5934974][c]for c in ("Type","Object","Territory")]==[51,0,402]
    def slot(i,stage,actor):
        prefix=f"QuestListenerParams[{i}]."
        row,=[a for a in ref["raw_listeners"] if a["slot"]==i]
        assert (row["actor_spawn_seq"],row["listener_raw"])==(t[prefix+"ActorSpawnSeq"],t[prefix+"Listener"])==(stage,actor)
        return row,prefix
    def xyz(r):return [lv[r][k] for k in "XYZ"]
    ev=ops["IsAcceptEvent"]
    assert [(i,x[3])for i,x in enumerate(ev) if str(x[3]).startswith("SEQ_")]==[(5,"SEQ_1"),(41,"SEQ_2"),(154,"SEQ_3")]
    enemies=[]
    for j,(level,base) in enumerate(zip(ids,bases,strict=True)):
        i=4+j
        row,prefix=slot(i,2,base)
        assert row["condition_type"]==t[prefix+"ConditionType"]==3
        assert row["condition_value"]==t[prefix+"ConditionValue"]==tab[f"ENEMY{j}"]==level
        assert t[prefix+"QuestUInt8A"]==5 and t[prefix+"ActorDespawnSeq"]==255
        assert [lv[level][c] for c in ("Type","Object","Territory")]==[9,base,402]
        pc=57+13*j
        assert ev[pc:pc+13]==[("GETTABLE",7,0,f"ENEMY{j}"),("EQ",0,4,7),("JMP",0,pc+13,0),
            ("LOADK",7,7,0),("SELF",8,1,"GetQuestUI8AL"),("MOVE",10,5,0),("CALL",8,3,2),
            ("LT",1,8,7),("JMP",0,pc+10,0),("LOADBOOL",9,0,1),("LOADBOOL",9,1,0),("RETURN",9,2,0),("JMP",0,183,0)]
        enemies.append(dict(level=level,base=base,slot=i,area=402,pc=pc))
    for p in [11,160]:
        assert ev[p]==("LOADK",7,1,0) and ev[p+1][3]=="GetQuestUI8AL"
        assert ev[p+4:p+7]==[("LE",0,7,8),("JMP",0,p+8,0),("LOADBOOL",9,0,0)]
        assert ev[p+8][3]=="GetQuestBitFlag8" and ev[p+10]==("LOADK",12,1,0)
        assert ev[p+12:p+16]==[("EQ",1,9,False),("JMP",0,p+15,0),("LOADBOOL",9,0,1),("LOADBOOL",9,1,0)]
    assert [ev[p][3] for p in (8,44,148,157)]==["ACTOR1","ACTOR4","EOBJECT0","ACTOR4"]
    assert ev[47:55]==[("SELF",7,1,"GetQuestBitFlag8"),("MOVE",9,5,0),("LOADK",10,1,0),("CALL",7,4,2),
        ("EQ",1,7,False),("JMP",0,54,0),("LOADBOOL",7,0,1),("LOADBOOL",7,1,0)]
    assert ev[151:153]==[("LOADBOOL",7,1,0),("RETURN",7,2,0)]
    todo=ops["IsTodoChecked"]
    thresholds=[]
    for i,pc in enumerate([12,23,34]):
        assert todo[pc-2]==("EQ",0,2,i) and todo[pc][3]=="GetQuestUI8AL"
        op,a,b,c=todo[pc+3]
        assert (op,a,c)==("LE",1,5) and b>=256
        thresholds.append(consts[b-256])
        assert todo[pc+4:pc+7]==[("JMP",0,pc+6,0),("LOADBOOL",5,0,1),("LOADBOOL",5,1,0)]
    assert thresholds==[1,7,1]
    assert ops["GetTodoArgs"][19:24]==[("EQ",0,2,1),("JMP",0,25,0),("LOADK",5,0,0),("LOADK",6,0,0),("RETURN",5,3,0)]
    scene=ops["OnScene00006"]
    assert [scene[i][3]for i in (0,6,14)]==["IsBattleNpcOwner","IsBattleNpcTriggerOwner","EVENT_NOT_TALK"]
    assert scene[4:6]==[("EQ",1,3,True),("JMP",0,13,0)] and scene[11:13]==[("EQ",0,3,True),("JMP",0,17,0)]
    assert all(ops[f"OnScene{i:05d}"]==ops["OnScene00007"] for i in range(8,14))
    assert ops["OnScene00003"][3][3]=="CUT_SCENE_N_01" and tab["CUT_SCENE_N_01"]==894
    name,buf,_,_,layers=layout.area_layout(402)
    actors=[]
    for i,stage,key,base,level,kind in [(0,1,"ACTOR1",1012829,5867829,8),(3,2,"ACTOR4",1012827,5867837,8),
                                      (11,2,"EOBJECT0",2006357,5932938,45),(12,3,"ACTOR4",1012827,5867837,8)]:
        slot(i,stage,base)
        assert tab[key]==base and [lv[level][c] for c in ("Type","Object","Territory")]==[kind,base,402]
        at,=[o["at"] for l in layers if l["id"]==113923 and l["name"]=="QST_HeaVna705" for o in l.get("objects",[]) if o["id"]==level]
        assert struct.unpack_from("<II",buf,at)==(kind,level) and layout.local.u32(buf,at+48)==base
        assert math.dist(struct.unpack_from("<3f",buf,at+12),xyz(level))<.001
        actors.append(dict(stage=stage,slot=i,actor=base,level=level,offset=at))
    return dict(quest=n,registered=False,live=False,callbackSha256=digest,routeLine=line,source=src,
        enemies=enemies,thresholds=thresholds,actors=actors,layout=name,marker=5934974,
        guards=dict(first="AL < 1 and bit1 false",secondTalk="bit1 false",enemy="layout id and AL < 7",
                    nextTalk="AL < 1 and bit1 false",scene6Reject=["IsBattleNpcOwner","IsBattleNpcTriggerOwner"]),
        open=["spawn timing","per-instance deduplication","counter and bit writes","scene order","advance and reset"])

if __name__=="__main__":
    data=json.dumps(collect(),ensure_ascii=False,indent=2)+"\n"
    path=HERE/"evidence.json"
    assert sys.argv[1:] in ([],["--emit"])
    if sys.argv[1:]:path.write_bytes(data.encode())
    assert path.read_text(encoding="utf8")==data
    print("67203: 7 instances, 6 bases; AL thresholds 1/7/1; static only")
