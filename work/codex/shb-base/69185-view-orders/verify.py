"""Verify 69185 in TC data. Host event routing, current slot and effective counters stay conditional."""
from pathlib import Path
import sys,json,math,struct
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,read,driver
BASE="e0ba9513"

def collect():
    source=b.module(HAND/"short-main")
    n,t,k,line,ref,o,tab,seqs,digest=next(source.sources([69185]))
    assert not k["enabled"] and k["requirements"]["previous"]==[69184] and k["requirements"]["previousJoin"]=="all"
    assert (k["level"],t["ExpFactor"],t["GilReward"])==(79,400,968)
    assert not any(k["rewards"][f] for f in ("items","optionalItems","systemRewards"))
    assert [(s["seq"],s["type"]) for s in k["steps"]]==[(0,"accept"),(1,"talk"),(2,"interact-eobj"),(3,"talk"),(4,"interact-eobj"),(255,"report")]
    assert [tab[x] for x in ("ITEM0","ITEM1","ACTOR2","SNIPE0","EVENTACTION0","EVENT_PICTURE_01")]==[2002673,2002674,5010000,36,50,731]
    tc=source.u.native("quest/036/LucKmf106_03649",None)
    assert "先做哪個都行" in tc[54]["Column1"] and "無法" in tc[57]["Column1"] and "張望" in tc[85]["Column1"]
    assert source.u.native("EventAction",{50})[50]["Column0"]=="張望"
    items=source.u.native("EventItem",{2002673,2002674})
    assert [items[x]["Column0"] for x in (2002673,2002674)]==["秘銀小刀","奇坦那複製畫"]
    ev=o["IsAcceptEvent"]
    assert [ev[i][3] for i in (5,8,12,29,33,56,59,63,80)]==["SEQ_2","EOBJECT0","GetQuestUI8AL","EOBJECT1","GetQuestUI8BH","SEQ_4","EOBJECT2","GetQuestUI8AL","ACTOR2"]
    assert [ev[i][2] for i in (21,42,72)]==[1,2,1]
    assert [o["GetTodoArgs"][i][3] for i in (21,29,45)]==["GetQuestUI8AL","GetQuestUI8BH","GetQuestUI8AL"]
    usable=o["IsEventItemUsable"]
    assert usable[7]==('SELF',7,2,'GetLayoutId') and usable[8]==('CALL',7,2,2)
    assert ev[36]==('LE',0,7,8) and ev[40][3]=='GetQuestBitFlag8' and ev[44]==('EQ',1,9,False)
    for slot,expected in [(2,{'ActorDespawnSeq','QuestUInt8A'}),(7,{'QuestUInt8A'})]:
        def fields(s):
            prefix=f'QuestListenerParams[{s}].'
            return {key[len(prefix):]:val for key,val in t.items() if key.startswith(prefix)}
        left,right=fields(slot),fields(slot+1)
        assert left.keys()==right.keys() and {f for f in left if left[f]!=right[f]}==expected
    assert [usable[i][3] for i in (9,12,15,18,28,31,34)]==["SEQ_2","EOBJECT1","ITEM0","GetQuestBitFlag8","SEQ_4","ACTOR2","ITEM1"]
    assert usable[20][2]==2 and o["GetConditionId"][25][3]=="EVENT_STATE_MOUNT_NORMAL"
    assert [o["GetEventItems"][i][3] for i in (25,26,47,48)]==["ITEM0","GetQuestUI8BL","ITEM1","GetQuestUI8BH"]
    for slot,expected in [(2,[2010142,2,255,1,0,0]),(3,[2010142,2,2,8,0,0]),(7,[5010000,4,255,1,2,818]),(8,[5010000,4,255,8,2,818])]:
        assert [t[f"QuestListenerParams[{slot}].{f}"] for f in ("Listener","ActorSpawnSeq","ActorDespawnSeq","QuestUInt8A","ConditionType","ConditionValue")]==expected
    r=o["OnScene00004"]
    assert r[4][3]=="Snipe" and r[5][3]=="SNIPE0" and r[8][3]=="SNIPE_RESULT_SUCCESS"
    assert r[9:12]==[("EQ",1,3,4),("JMP",0,14,0),("SELF",4,0,"CancelEventScene")]
    assert o["OnScene00003"][1][3]==tc[56]["Column0"] and o["OnScene00005"][0][3]=="Inventory" and o["OnScene00006"][1][3]==tc[57]["Column0"]
    assert o["OnScene00008"][465][3]=="Menu" and o["OnScene00008"][470]==("CALL",3,6,2)
    r=o["OnScene00010"]
    assert r[17][3]=="LoadEventPicture" and r[18][3]=="EVENT_PICTURE_01" and r[76][3]=="ACTION_TIMELINE_EVENT_TAKE_LOOK"
    assert [tab[r[i][3]] for i in (47,66)]==[1026571,1026571]
    r=o["OnScene00011"]
    assert r[1][3]=="EVENT_PICTURE_01" and r[11][3]=="EventPicture" and [r[i][3] for i in (18,22)]==[tc[j]["Column0"] for j in (86,87)]
    assert o["OnScene00000"][3][3]=="QuestOffer" and o["OnScene00001"][77][3]=="QuestAccepted"
    assert o["OnScene00013"][25][3]=="QuestReward" and o["OnScene00013"][31][3]=="QuestCompleted"
    audit=b.module(WORK/"sb-base/68060-intro")
    _,buf,_,_,layers=audit.area_layout(818)
    steps=[];places=[]
    for step in k["steps"]:
        stage=step["seq"]
        for a in step["targetEnpc"]+step["targetEobj"]:
            npc=a.get("enpcBaseId",a.get("eobjId"))
            lv=a["levelRow"] if npc!=2010143 else 7950498
            point=source.u.native("Level",{lv})[lv]
            kind=45 if npc>=2000000 else 8
            assert (point["Object"],point["Type"],point["Territory"])==(npc,kind,818)
            (layer,at),=[(l["name"],v["at"]) for l in layers for v in l.get("objects",[]) if v["id"]==lv]
            assert (audit.local.u32(buf,at),audit.local.u32(buf,at+48))==(kind,npc)
            assert math.dist(struct.unpack_from("<3f",buf,at+12),[point[x] for x in "XYZ"])<.002
            slots=[i for i in range(64) if t.get(f"QuestListenerParams[{i}].Listener")==npc and t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==stage]
            places.append([stage,layer,at,npc,lv,slots])
            scenes=([3,4] if npc==2010141 else [5,6]) if stage==2 else {0:[0,1],1:[2],3:[8],4:[10],255:[13]}[stage]
            for slot in slots or [None]:
                steps.append(dict(Stage=stage,Actor=dict(Npc=npc,Level=lv,Area=818,Slot=slot),Scenes=scenes,Made=[1026571,1026571] if stage==4 else []))
    assert [x["Actor"]["Slot"] for x in steps]==[None,0,1,2,3,5,6,9]
    return [dict(Id=n,Steps=steps,Line=line,Sha=digest)],{n:dict(places=places,snipe=36,picture=731,viewSlots=[7,8],look=50)}

import subprocess
def reviewed_catalog(tree):
    import shutil
    from hashlib import sha256
    stable=scope.full.stable
    temp=tree/"book"
    temp.mkdir()
    shutil.copyfile(stable.HERE/"stable.patch",tree/"stable.patch")
    stable.HERE=tree
    shared=stable.isolate(temp)
    full=shared.module("full",HAND/"full-named-catalog/verify.py")
    assert full.common is shared
    def compose(ref,name):
        full.BASE=ref
        dst=tree/name
        dst.mkdir()
        book,_,_,report=full.compose(dst)
        return shared.read(book/"catalog.json"),report["sha256"]
    old,original=compose("052d98a7","reviewed")
    assert original in {read(HAND/"multi-talk-audit/verified.json")["fullDigest"],"cb11a72a78e3f95847b7f8e4a7a8a060652ea86fe7dd6581dd216cd0be22dffc"}
    rows,current=compose(BASE,"whole")
    def playable(ref):
        return json.loads(subprocess.check_output(["git","show",ref+":data/original-client/quests/playable.json"],cwd=WORK))
    a,c=playable("052d98a7"),playable(BASE)
    extra=c["quests"][len(a["quests"]):]
    assert [x["questId"] for x in extra]==[66284,66086]
    assert dict(c,quests=c["quests"][:-2])==a
    replaced={x["questId"]:x for x in extra}
    assert len(rows["quests"])==5239 and rows["registered"] is False
    diff=[x["questId"] for x,y in zip(old["quests"],rows["quests"],strict=True) if x!=y]
    print("catalog diff",diff,original,current,flush=True)
    assert set(diff)==set(replaced)
    assert dict(old,quests=[replaced.get(x["questId"],x) for x in old["quests"]])==rows
    (tree/driver.BOOK).mkdir(exist_ok=True,parents=True)
    shared.write(tree/driver.BOOK/"complete.json",rows)
    (HERE/"catalog-check.json").write_text(json.dumps(dict(source="052d98a7",base=BASE,original=original,current=current,changed=diff,unchanged=5239-len(diff)),indent=1)+"\n",encoding="utf8")
scope.full.catalog=reviewed_catalog
def run():
    scope.BASE=scope.full.BASE=BASE
    plans,extra=collect()
    def emit(v):
        if isinstance(v,dict):return "new("+",".join(emit(val) for key,val in v.items() if key not in ("Calls","Line","Sha"))+")"
        if isinstance(v,list):return "["+",".join(map(emit,v))+"]"
        return json.dumps(v)
    rows=",\n        ".join(str(p["Id"])+"=>"+emit(p) for p in plans)+","
    sys.path.insert(0,str(WORK/"hw-base/67153-service"))
    import walking
    patch=walking.write_patch(HERE/"look69185.patch","Look69185Journey",(HERE/"Look69185Journey.cs.in").read_text(encoding="utf8").replace("__ROWS__",rows))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
    def setup(tree):
        scope.BASE=scope.full.BASE=BASE
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for p in plans:
            q=book[p["Id"]]
            assert not q["enabled"] and [s["seq"] for s in q["steps"]]==sorted(set(s["Stage"] for s in p["Steps"]))
        (tree/"look69185.json").write_text(json.dumps(plans),encoding="utf8")
        fixture=(WORK/"ew-base/70284-service/BeforeChain.cs.in").read_text(encoding="utf8")
        (tree/"src/Reimagined.Runs/BeforeChain.cs").write_text(fixture,encoding="utf8")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["checks"]>result["denied"]>0 and [result[k] for k in ("paid","routes")]==[60,1],result

    assert result["runs"]==[12]*5 and result["cancelled"]==60 and result["views"]==72 and result["credits"]==120,result
    record=dict(base=BASE,live=False,registered=False,synthetic=True,plans=plans,placements=extra,
                open=["after-bit","slot-2-or-3","5010000-identity","view-slot","scene-dispatch","stage-4-transition","event-inventory","host-attribution","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
