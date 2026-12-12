"""68822 static evidence. Reads native records and disassembles callbacks without executing them."""
import hashlib
import json
import math
from pathlib import Path
import struct
import sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b

def collect():
    if not __debug__:
        raise RuntimeError("assertions required")
    src=b.module(HAND/"short-main")
    audit=b.module(WORK/"sb-base/68060-intro")
    n,t,k,line,ref,ops,tab,seqs,digest=next(src.sources([68822]))
    assert n==68822 and t["Id"]=="LucKma205_03286" and not k["enabled"]
    assert [s["seq"] for s in k["steps"]]==list(range(10))+[255]
    raw=(src.m.ARCH/b.read(HAND/"objective-args/sources.json")[str(n)]["raw"]).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==digest
    fn=src.m.registered(raw)
    ev=ops["IsAcceptEvent"]
    todo=ops["IsTodoChecked"]
    slots={}
    def listener(i,stage,actor):
        prefix=f"QuestListenerParams[{i}]."
        v={key[len(prefix):]:val for key,val in t.items() if key.startswith(prefix)}
        assert (v["Listener"],v["ActorSpawnSeq"])==(actor,stage)
        slots[i]=v
        return v
    for stage in (1,2,5,6,7):
        p=f"TodoParams[{stage-1}]."
        assert (t[p+"ToDoCompleteSeq"],t[p+"ToDoQty"])==(stage,1)
        pc=12+11*(stage-1)
        assert todo[pc-2]==("EQ",0,2,stage-1) and todo[pc][3]=="GetQuestUI8AL"
        cmp=todo[pc+3]
        assert cmp[0]=="LE" and cmp[2]>=256 and fn["IsTodoChecked"].consts[cmp[2]-256]==1
    keys={7929607,7929764,7929610,8051279,7981125,7929612,7795976,7929616,7929617,7929619,7929620,7929757,7981127}
    lv=src.u.native("Level",keys)
    assert set(lv)==keys
    def point(row,zone,kind,obj=0):
        v=lv[row]
        assert (v["Territory"],v["Type"],v["Object"])==(zone,kind,obj)
        return [v[a] for a in "XYZ"]
    layers={}
    for z,lid,sid,want in [(814,243275,154377,{7929607}),(820,243278,151848,{7929616,7929617,7929619,7929610,8051279,7981125})]:
        path,buf,lvb,sets,ll=audit.area_layout(z)
        layer,=[x for x in ll if x["name"]=="QST_LucKma205"]
        assert layer["id"]==lid
        at=layer["at"]
        read=audit.local.u32
        assert struct.unpack_from("<4I",buf,at+read(buf,at+20))==(1,12,1,sid) and sets[sid]==z
        found={}
        for row in sorted(want):
            o,=[v for v in layer["objects"] if v["id"]==row]
            off=o["at"]
            kind=lv[row]["Type"]
            assert (read(buf,off),read(buf,off+4))==(kind,row)
            if kind==45:
                assert read(buf,off+48)==lv[row]["Object"]
            d=math.dist(struct.unpack_from("<3f",buf,off+12),[lv[row][a] for a in "XYZ"])
            assert d<.001
            found[row]=dict(offset=off,delta=d)
        assert not any(read(buf,o["at"])==49 for o in layer["objects"])
        layers[z]=dict(path=path,sha256=hashlib.sha256(buf).hexdigest(),lvbSha256=hashlib.sha256(lvb).hexdigest(),
                       layer=lid,layerSet=sid,placements=found)
    objects=src.u.native("EObj",set(range(2009964,2009968)))
    assert [objects[i]["Column9"] for i in range(2009964,2009968)]==[n]*4
    for stage,i in [(1,1),(2,5)]:
        listener(i,stage,2009964)
        a,=k["steps"][stage]["targetEobj"]
        assert (a["eobjId"],a["levelRow"],a["territoryId"])==(tab["EOBJECT0"],7929607,814)
    assert tab["EOBJECT0"]==2009964 and tab["EVENTACTION0"]==12
    point(7929607,814,45,2009964)
    point(7929764,814,51)
    assert [t[x] for x in ("TodoParams[0].ToDoLocation[0]","TodoParams[1].ToDoLocation[0]","TodoParams[1].ToDoLocation[1]")]==[7929607,7929764,7929607]
    def gate(pc,key,flag):
        assert ev[pc][3]==key and ev[pc+3][2]==1 and ev[pc+4][3]=="GetQuestUI8AL"
        assert ev[pc+7][0]=="LE" and ev[pc+11][3]=="GetQuestBitFlag8" and ev[pc+13][2]==flag
        assert ev[pc+15][0]=="EQ" and ev[pc+15][3] is False
    gate(38,"EOBJECT0",1)
    assert ev[35][3]=="SEQ_1" and ev[71][3]=="SEQ_2" and ev[74][3]=="BASE_ID_TERRITORY_TYPE"
    assert ev[77]==("LOADBOOL",7,1,0) and ev[78][0]=="RETURN"
    assert ev[80][3]=="EOBJECT0" and ev[83][3]=="GetQuestUI8AL" and ev[86][0]=="LT"
    assert fn["IsAcceptEvent"].consts[ev[86][3]-256]==1
    territory=listener(4,2,5020000)
    assert territory["ConditionValue"]==territory["ConditionType"]==0
    assert tab["TERRITORYTYPE0"]==820 and not any(x[3]=="TERRITORYTYPE0" for r in ops.values() for x in r)
    assert [tab[f"POPRANGE{i}"] for i in range(3)]==[7929610,8051279,7981125]
    for row in (7929610,8051279,7981125):point(row,820,40)
    listener(6,3,1029824)
    point(7929612,820,8,1029824)
    assert t["TodoParams[2].ToDoLocation[0]"]==7929612 and tab["ACTOR3"]==1029824
    listener(10,5,1027526)
    point(7795976,820,8,1027526)
    assert (tab["ACTOR7"],tab["ITEM0"],tab["ITEM1"])==(1027526,2002700,2002575)
    trade=ops["getNpcTradeItemInfo"]
    assert [trade[i][3] for i in (23,26,30)]==["SEQ_5","ACTOR7","ITEM0"] and trade[31][:3]==("LOADK",8,1)
    assert [ops["OnScene00013"][i][3] for i in (39,40)]==["NpcTrade","NPC_TRADE_INVENTORY_MODE_EVENT"]
    items=ops["GetEventItems"]
    assert [items[i][3] for i in (25,29,30,36,40,41,45,46,52,56,57,63,67,68)]==[
        "SEQ_4","ITEM0","GetQuestUI8BH","SEQ_5","ITEM1","GetQuestUI8BH","ITEM0","GetQuestUI8BL",
        "SEQ_6","ITEM1","GetQuestUI8BH","SEQ_7","ITEM1","GetQuestUI8BH"]
    assert ev[158][3]=="SEQ_6" and tab["EVENTACTION1"]==45
    point(7929620,820,51)
    choices=[]
    for j,row in enumerate([7929616,7929617,7929619]):
        key=f"EOBJECT{j+1}"
        actor=2009965+j
        assert t[f"TodoParams[5].ToDoLocation[{j}]"]==7929620
        assert tab[key]==actor==k["steps"][6]["targetEobj"][j]["eobjId"]
        gate(161+j*21,key,j+1)
        listener(12+j,6,actor)
        point(row,820,45,actor)
        choices.append(dict(slot=12+j,object=actor,instance=row,flag=j+1))
    assert tab["ACTOR9"]==5010000 and ev[236][3]=="SEQ_7" and ev[239][3]=="ACTOR9"
    for i in (17,18):
        v=listener(i,7,5010000)
        assert (v["ConditionType"],v["ConditionValue"])==(2,820)
    use=ops["IsEventItemUsable"]
    assert [use[i][3] for i in (9,12,15,18)]==["SEQ_7","ACTOR9","ITEM1","GetQuestBitFlag8"]
    assert use[20][2]==1 and use[22]==("EQ",1,8,False)
    assert t["TodoParams[6].ToDoLocation[0]"]==7929757 and lv[7929757]["Radius"]==2
    marker=point(7929757,820,51)
    assert tab["LOC_MARKER_01"]==7981127 and math.dist(point(7981127,820,5),point(7981125,820,40))<.001
    return dict(quest=n,enabled=False,live=False,registered=False,replayed=False,line=line,scriptSha256=digest,
                layers=layers,levels=lv,listeners=slots,sharedObject=2009964,
                trade=dict(actor=1027526,item=2002700,count=1,scene=13),choices=choices,
                eventItem=dict(base=5010000,item=2002575,flag=1,zone=820,marker=7929757,
                               popRange2Distance=math.dist(marker,point(7981125,820,40))),
                open=["stage-2-arrival-trigger","arrival-point","stage-5-transfer-result","stage-6-active-object",
                      "stage-7-target-slot","stage-7-spatial-boundary","consumption","dispatch","live"])

if __name__=="__main__":
    data=collect()
    (HERE/"verified.json").write_text(json.dumps(data,indent=1)+"\n",encoding="utf8",newline="\n")
    print(data["quest"],len(data["choices"]),data["open"])
