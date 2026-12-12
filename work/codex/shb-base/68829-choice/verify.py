"""Static only. Read the TC tables and decoded Lua instructions, never run the callbacks."""
from pathlib import Path
import json,sys
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as batch
BASE="501c7e7"

def collect():
    if not __debug__:raise RuntimeError("assertions required")
    source=batch.module(HAND/"short-main")
    n,t,q,line,ref,ops,tab,seqs,digest=next(source.sources([68829]))
    old=batch.read(HERE.parent/"object-routes/verified.json")
    previous,=[p for p in old["plans"] if p["Id"]==n]
    assert previous["Sha"]==digest and not q["enabled"] and q["nativeId"]=="LucKma303_03293"
    assert [s["Scenes"] for s in previous["Steps"]]==[[0,1],[],[],[],[21,22]]
    assert [s["Actor"]["Npc"] for s in previous["Steps"] if s["Stage"]==1]==[2009934,2009935,2009936]
    texts=source.u.native("quest/032/LucKma303_03293",None)
    scene=ops["OnScene00005"]
    assert scene[:3]==[("SELF",4,0,"BindCharacter"),("GETTABLE",6,0,"LOC_BIND_ACTOR5"),("CALL",4,3,2)]
    lv=tab["LOC_BIND_ACTOR5"]
    pt=source.u.native("Level",{lv})[lv]
    assert (lv,pt["Type"],pt["Object"],pt["Territory"])==(7943706,8,1030384,815)
    assert t["QuestListenerParams[4].Listener"]==1030384 and t["QuestListenerParams[4].ActorSpawnSeq"]==1
    assert scene[25]==("SELF",4,0,"Menu") and scene[30]==("CALL",4,6,2)
    for pc,row in [(19,66),(26,67),(27,68),(28,69),(29,70),(42,72),(52,71)]:
        assert scene[pc][0]=="GETTABLE" and scene[pc][3]==texts[row]["Column0"]
    assert [texts[i]["Column1"] for i in (68,69,70)]==["銅礦石！","鐵礦石！","錫礦石！"]
    assert scene[34:36]==[("EQ",0,4,2),("JMP",0,46,0)]
    assert scene[37][3]=="ACTION_TIMELINE_EVENT_JOY" and scene[45]==("JMP",0,57,0)
    assert scene[47][3]=="ACTION_TIMELINE_EVENT_THINK"
    assert scene[55:]==[("SELF",5,0,"CancelEventScene"),("CALL",5,2,1),("RETURN",0,1,0)]
    assert "鐵礦石" in texts[72]["Column1"] and "不太對" in texts[71]["Column1"]
    # EQ A=0 skips the following JMP on equality. Check the complete jump set too.
    assert [i for i,x in enumerate(scene) if x[0] in ("JMP","RETURN")]==[35,45,57]
    branches=[]
    for answer in (1,2,3):
        pc=36 if answer==scene[34][3] else scene[35][2]
        cancelled=False
        while pc<57:
            op=scene[pc]
            if op[3]=="CancelEventScene":cancelled=True
            pc=op[2] if op[0]=="JMP" else pc+1
        assert cancelled==(answer!=2)
        branches.append(dict(index=answer,row=67+answer,cancelled=cancelled))
    usable=ops["IsEventItemUsable"]
    assert usable[5][3]=="GetBaseId" and usable[7][3]=="GetLayoutId"
    for pc,reg,key in [(9,5,"SEQ_1"),(12,6,"ACTOR4"),(15,3,"ITEM0")]:
        assert usable[pc:pc+3]==[("GETTABLE",8,0,key),("EQ",0,reg,8),("JMP",0,20,0)]
    assert usable[18:22]==[("LOADBOOL",8,1,0),("RETURN",8,2,0),("LOADBOOL",8,0,0),("RETURN",8,2,0)]
    assert (tab["ITEM0"],tab["ITEM1"],tab["ACTOR4"])==(2002717,2002618,5010000)
    items=source.u.native("EventItem",{2002717,2002618})
    assert [items[x]["Column0"] for x in (2002717,2002618)]==["卡薩德的筆記","訂購商品"]
    slots=[i for i in range(64) if t.get(f"QuestListenerParams[{i}].Listener")==5010000]
    assert slots==[10,11]
    for i,value in zip(slots,[1,8]):
        assert [t[f"QuestListenerParams[{i}].{f}"] for f in
                ("ActorSpawnSeq","ConditionType","ConditionValue","QuestUInt8A")]==[1,2,815,value]
    assert ops["IsAcceptEvent"][113][3]=="ACTOR4"
    cond=ops["GetConditionId"]
    assert [cond[i][3] for i in (5,8,10,13)]==["SEQ_1","GetBaseId","ACTOR4","EVENT_STATE_MOUNT_NORMAL"]
    inv=ops["GetEventItems"]
    assert [inv[i][3] for i in (16,20,21,25,26,32,36,37,41,42)]==["SEQ_1","ITEM1","GetQuestUI8BH",
        "ITEM0","GetQuestUI8BL","SEQ_FINISH","ITEM1","GetQuestUI8BH","ITEM0","GetQuestUI8BL"]
    memo=ops["OnScene00019"]
    for pc,row in ((0,55),(4,56)):
        assert memo[pc][3]=="SystemTalk" and memo[pc+1][3]==texts[row]["Column0"]
    assert "鐵礦石" in texts[55]["Column1"] and "任務道具" in texts[54]["Column1"]
    trade=ops["getNpcTradeItemInfo"]
    assert (trade[11][3],tab[trade[14][3]],trade[18][3],trade[19][2])==("SEQ_FINISH",1028976,"ITEM1",3)
    assert ops["OnScene00021"][43][3]=="NpcTrade"
    report=ops["OnScene00022"]
    assert [report[i][3] for i in (716,722,728)]==["QuestReward","QuestCompleted","CancelNpcTrade"]
    assert report[720:722]==[("TEST",7,0,0),("JMP",0,728,0)]
    return dict(base=BASE,quest=n,line=line,sha=digest,scene5=branches,bind=[1030384,lv,4],
                usable=[1,5010000,2002717],listeners=slots,memoRows=[55,56],trade=[1028976,2002618,3]),[
                "item-to-scene19-dispatch","listener-selection","scene5-to-object","credit","item-consumption","live"]

if __name__=="__main__":
    evidence,pending=collect()
    print(json.dumps(dict(evidence=evidence,open=pending),ensure_ascii=False,indent=2))
