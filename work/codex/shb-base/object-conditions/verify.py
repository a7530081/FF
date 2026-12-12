"""Check listener and script conditions only. Never advance or pay."""
from pathlib import Path
import sys,shutil,json,struct,math
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,read,driver
from itertools import product
short=b.module(HAND/"short-main")
output={}
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources([68872,69185]):
    assert not k["enabled"]
    ev=ops["IsAcceptEvent"]
    def slot(i):
        return [t[f"QuestListenerParams[{i}].{key}"] for key in ("Listener","ActorSpawnSeq","ConditionType","ConditionValue")]
    places=read(HAND/"multi-coverage/verified.json")["objects"][str(n)]
    for p in places:
        (level,zone,typ),=p["matches"]
        a=short.u.native("Level",{level})[level]
        assert (a["Object"],a["Type"],a["Territory"])==(p["id"],45,zone) and typ==45
        for j in p["slots"]:assert slot(j)[:2]==[p["id"],p["seq"]]
    row=output[n]=dict(enabled=False,status="OPEN",line=line,sha=digest,objects=places)
    if n==68872:
        assert [tab[a] for a in ("EOBJECT2","EOBJECT1","EOBJECT0","STATUS0","CARRY0")]==[2010217,2010218,2010219,404,20]
        assert [ev[i][3] for i in (125,128,132,139,149,152,153,167,170,171)]==["SEQ_3","EOBJECT2","GetQuestUI8AL","GetQuestBitFlag8","EOBJECT1","IsStatus","STATUS0","EOBJECT0","IsStatus","STATUS0"]
        assert [slot(i)[:2] for i in (5,9,10,11)]==[[2010218,2],[2010217,3],[2010218,3],[2010219,3]]
        ranges=[]
        for i in range(12):
            pc=185+19*i
            key=f"EVENTRANGE{i}"
            assert [ev[pc+j][3] for j in (0,3,4,9,10,12)]==[key,"IsStatus","STATUS0","GetStatusSystemParam","STATUS0","CARRY0"]
            assert ev[pc+7]==("EQ",0,7,True) and ev[pc+13]==("EQ",1,7,8)
            assert slot(12+i)==[5000000,3,3,tab[key]]
            ranges.append(dict(pc=pc,slot=12+i,id=tab[key]))
        valid={v["id"] for v in ranges}
        assert len(valid)==12
        cases=list(product([*valid,0,None],[True,False,None],[20,19,None]))
        def match(r,present,param):return r in valid and present is True and param==20
        assert sum(match(*v) for v in cases)==12
        row.update(ranges=ranges,statusId=404,param=20,probes=len(cases),eligibleOnly=12,missing=["carry-source","drop-or-reset","finish-object"])
    else:
        assert [tab[a] for a in ("EOBJECT0","EOBJECT1","EOBJECT2","ACTOR2","ITEM0","ITEM1")]==[2010141,2010142,2010143,5010000,2002673,2002674]
        for i,counter in enumerate(["GetQuestUI8AL","GetQuestUI8BH"]):
            pc=8+21*i
            assert [ev[pc+j][3] for j in (0,4,11)]==[f"EOBJECT{i}",counter,"GetQuestBitFlag8"]
            assert ev[pc+13][2]==i+1 and ops["IsTodoChecked"][23+11*i][3]==counter
        assert slot(7)==slot(8)==[5010000,4,2,818]
        assert [ops["IsEventItemUsable"][i][3] for i in (9,12,15,18,28,31,34)]==["SEQ_2","EOBJECT1","ITEM0","GetQuestBitFlag8","SEQ_4","ACTOR2","ITEM1"]
        def record(al,bh,obj,item):
            if obj==2010141 and al==0 and item is None:return (1,bh)
            if obj==2010142 and bh==0 and item==2002673:return (al,1)
            return None
        cases=list(product([0,1],[0,1],[2010141,2010142,2010143,5010000],[None,2002673,2002674]))
        assert sum(record(*v)!=None for v in cases)==4
        for order in [[(2010141,None),(2010142,2002673)],[(2010142,2002673),(2010141,None)]]:
            state=(0,0)
            for pair in order:
                state=record(*state,*pair)
                assert record(*state,*pair) is None
            assert state==(1,1)
        row.update(counters=["AL","BH"],probes=len(cases),eligibleOnly=4,missing=["slot-2-or-3","5010000-identity","stage-4-transition"])
(HERE/"verified.json").write_text(json.dumps(output,indent=1)+"\n",encoding="utf8",newline="\n")
print([(n,r["probes"],r["eligibleOnly"]) for n,r in output.items()])
