"""TC Level/LGB placement and callback evidence. No dispatch or registration."""
import json,math,struct,sys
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
    n,t,q,line,ref,ops,tab,seqs,digest=next(short.sources([67193]))
    assert line==1658 and digest=="e96e0c575adb9545f3208ef66d775bc1b8093fa06314a7dab03b02221d3d53d0"
    assert t["Id"]=="HeaVna608_01657" and t["Name"]==q["name"]=="不戰自勝的熟人"
    assert not q["enabled"] and [(r["seq"],r["type"]) for r in q["steps"]]==[(0,"accept"),(1,"unresolved"),(2,"talk"),(255,"report")]
    assert q["level"]==t["ClassJobLevel[0]"]==58 and t["ClassJobCategory0"]==142
    assert q["requirements"]["previous"]==[67192] and t["PreviousQuest[0]"]==67192
    assert short.q[67194]["requirements"]["previous"]==[67193]
    actor,=q["steps"][1]["targetEnpc"]
    assert actor["enpcBaseId"]==tab["ACTOR3"]==1012416 and actor["levelRow"] is None
    native=short.u.native
    lv=native("Level",None)
    assert [i for i,v in lv.items() if v["Type"]==8 and v["Object"]==1012416]==[5860084]
    npcs=native("ENpcResident",{1012416,1012097,1012418,1012287})
    assert npcs[1012416]["Column0"]==actor["name"]=="布雷福洛克斯"
    assert native("EObj",{2005422})[2005422]["Column9"]==67193
    assert native("EObjName",{2005422})[2005422]["Column0"]==""
    assert (tab["EOBJECT0"],t["IssuerStart"],t["IssuerLocation"],t["TargetEnd"])==(2005422,1012097,5864082,1012097)
    slots=[[r["slot"],r["actor_spawn_seq"],r["listener_raw"]] for r in ref["raw_listeners"]]
    assert slots==[[i,t[f"QuestListenerParams[{i}].ActorSpawnSeq"],t[f"QuestListenerParams[{i}].Listener"]]
        for i in range(64) if t.get(f"QuestListenerParams[{i}].Listener")]
    assert [slots[i] for i in (2,3,5,7)]==[[2,1,1012416],[3,1,2005422],[5,2,1012418],[7,255,1012097]]
    assert [t[f"TodoParams[{i}].ToDoLocation[0]"] for i in range(3)]==[5864081,5860088,5864082]
    coords=lambda i:[lv[i][k] for k in "XYZ"]
    assert [lv[5864081][k] for k in ("Type","Object","Territory","Map")]==[51,0,399,213]
    points={}
    spec={399:[(5860084,1012416,114554,21868),(5860158,2005422,114554,22132),
               (5860087,1012417,114554,21956),(5860088,1012418,114554,22044)],
          478:[(5864082,1012097,114864,8996),(5863807,1012409,114858,25124),(5863813,1012410,114858,25212)]}
    for zone,entries in spec.items():
        path,buf,_,_,layers=layout.area_layout(zone)
        for idx,base,layer,offset in entries:
            group,obj=next((l,o) for l in layers for o in l.get("objects",[]) if o["id"]==idx)
            assert (group["id"],obj["at"])==(layer,offset)
            kind=45 if base==2005422 else 8
            assert [lv[idx][k] for k in ("Type","Object","Territory")]==[kind,base,zone]
            assert struct.unpack_from("<II",buf,offset)==(kind,idx) and struct.unpack_from("<I",buf,offset+48)[0]==base
            position=struct.unpack_from("<3f",buf,offset+12)
            assert math.dist(position,coords(idx))<.001
            if zone==399:assert group["name"]=="QST_HeaVna608" and lv[idx]["Map"]==213
            points[str(idx)]=dict(type=kind,actor=base,territory=zone,map=lv[idx]["Map"],position=coords(idx),
                source=path,sha256=sha256(buf).hexdigest(),layer=layer,layerName=group["name"],offset=offset)
    assert math.dist(coords(5860084),coords(5860158))<.001
    assert ref["steps"][1]["remaining_consumers"][0]["actor_id"]==1012287
    assert lv[5873405]["Object"]==1012287 and not any(a==1012287 for _,_,a in slots)
    assert [tab[f"QST_ACTOR{i}"] for i in range(3)]==[5863807,5863813,5860087]
    pc={}
    def check(name,expected):
        assert all(ops[name][i][3]==label for i,label in expected.items()),name
        pc[name]=expected
    check("IsAcceptEvent",{5:"SEQ_0",8:"ACTOR0",41:"SEQ_1",44:"ACTOR3",65:"EOBJECT0",
        77:"SEQ_2",80:"ACTOR4",101:"ACTOR5",107:"SEQ_FINISH",110:"ACTOR0"})
    ev=ops["IsAcceptEvent"]
    for p in [11,47,83]:
        assert ev[p]==("LOADK",7,1,0) and ev[p+1][3]=="GetQuestUI8AL" and ev[p+4:p+7]==[("LE",0,7,8),("JMP",0,p+8,0),("LOADBOOL",9,0,0)]
        assert ev[p+8][3]=="GetQuestBitFlag8" and ev[p+10]==("LOADK",12,1,0)
        assert ev[p+12:p+16]==[("EQ",1,9,False),("JMP",0,p+15,0),("LOADBOOL",9,0,1),("LOADBOOL",9,1,0)]
    assert ev[68:70]==[("LOADBOOL",7,1,0),("RETURN",7,2,0)]
    check("OnScene00000",{3:"QuestOffer"})
    check("OnScene00001",{0:"BindCharacter",1:"QST_ACTOR0",4:"BindCharacter",5:"QST_ACTOR1",149:"QuestAccepted"})
    check("OnScene00004",{0:"YesNoQuestBattle",1:"QUESTBATTLE0",8:"FadeOut"})
    assert ops["OnScene00004"][3:5]==[("TEST",3,0,0),("JMP",0,11,0)]
    check("IsAcceptDirectorResult",{6:"SEQ_1",10:"DIRECTOR_RESULT_ID_QUEST_BATTLE_1"})
    assert ops["IsAcceptDirectorResult"][8]==ops["IsAcceptDirectorResult"][12]==("JMP",0,15,0)
    check("OnScene00007",{0:"BindCharacter",1:"QST_ACTOR2",20:"TEXT_HEAVNA608_01657_YSHTOLA_000_030"})
    check("OnScene00009",{36:"QuestReward",42:"QuestCompleted"})
    assert ops["OnScene00009"][40:42]==[("TEST",3,0,0),("JMP",0,44,0)]
    qb=native("QuestBattle",{112})[112]
    assert tab["QUESTBATTLE0"]==112 and tab["TERRITORYTYPE0"]==485
    assert [qb[k] for k in ("Quest","LevelSync","TimeLimit","QuestBattleScene")]==[67193,60,30,1]
    enemies=[qb[k.replace("Instruction","Value")] for k,v in qb.items() if k.endswith("ScriptInstruction") and str(v).startswith("BNPC_ENEMY")]
    assert enemies==[5886499,5886500,5886501,5886502,5886545,*range(5886547,5886553),*range(5886563,5886567),*range(5886568,5886572)] and all(lv[i]["Type"]==9 and lv[i]["Territory"]==485 for i in enemies)
    return dict(quest=n,name=q["name"],live=False,registered=False,callbackSha256=digest,referenceLine=line,listeners=slots,
        levels=points,marker=dict(row=5864081,type=51,position=coords(5864081)),pc=pc,actorGuard={"stages":[0,1,2],"al":"<1","bit1":False},
        battle=dict(id=112,area=485,sync=60,limit=30,enemies=enemies),referenceOnlyActor=1012287,
        open=["NPC vs EObj trigger at the same position","scene dispatch","host victory and exit receipt","actual return position","live"])

if __name__=="__main__":
    data=json.dumps(collect(),ensure_ascii=False,indent=2)+"\n"
    output=HERE/"evidence.json"
    assert sys.argv[1:] in ([],["--emit"])
    if sys.argv[1:]:output.write_bytes(data.encode())
    assert output.read_text(encoding="utf8")==data
    print("67193 Level, LGB, slots, callbacks and QB112 verified statically")
