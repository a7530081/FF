from pathlib import Path
import sys,json
WORK=Path("work/codex").resolve()
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
short=b.module(HAND/"short-main")
sys.path.insert(0,str(WORK/'systems/solo-round2'))
import native
lv=native.rows('Level',['Object','Territory','Type'])
from copy import deepcopy
from check import compare
here=Path(__file__).resolve().parent
if not __debug__:raise RuntimeError()
def prior(folder):return json.loads((HAND/folder/"verified.json").read_bytes())
final=prior("final-dispatch")
journeys={x["id"]:x for x in prior("eighteen-journeys")["quests"]}
assert final["open"]==[67170,68043,69210,69934,69973,69985,70213]
duties=native.rows("ContentFinderCondition",["TerritoryType","Content"],{39,240,692,802,787,786,790,886})
wind={v["Quest"]:i for i,v in native.rows("AetherCurrent",["Quest"]).items() if v["Quest"] in final["open"]}
assert wind[67170]==2818093 and set(wind)=={67170,69973}
plans=[]
for n,t,k,line,ref,ops,tab,seqs,digest in short.sources(final["open"]):
    f,=[x for x in final["details"] if x["quest"]==n]
    assert not k["enabled"] and f["sha256"]==digest and f["group"]=="fallthrough"
    stages={s["seq"]:s for s in k["steps"]}
    def key(i,a):return t[f"QuestListenerParams[{i}]."+a]
    def slot(s,o):
        i,=[i for i in range(64)if key(i,"ActorSpawnSeq")==s and key(i,"Listener")==o]
        return i
    def marker(s):
        a,=[v for r in stages[s]["areaRows"]for v in r["rows"]]
        return a
    steps=[]
    for j,d in enumerate(journeys[n]["duties"]):
        s,c=d["stage"],d["cfc"]
        area=duties[c]["TerritoryType"]
        assert tab[f"INSTANCEDUNGEON{j}"]==duties[c]["Content"]
        assert lv[marker(s)]["Territory"]==area and lv[marker(s+1)]["Territory"]==d["area"]
        steps.extend([dict(event="enter",stage=s,cfc=c,zone=area,slot=slot(s,5010000)),
                      dict(event="win",cfc=c,zone=area,victory=True),
                      dict(event="return",stage=s+1,cfc=c,zone=d["area"],slot=slot(s+1,5020000))])
    z=f["zone"]
    target=f["receiver"]
    assert slot(255,target)==f["slot"] and not key(f["slot"],"ConditionBool")
    assert marker(255)==f["level"] and lv[f["level"]]==dict(Object=target,Type=8,Territory=z)
    for func,c in f["callbacks"].items():
        assert c["stagePC"] is None and ops[func][c["falsePC"]][0]=="LOADBOOL" and ops[func][c["falsePC"]][2]==0, (n,func,ops[func][c["falsePC"]])
    scene=f["scene"]
    r=ops["OnScene%05d"%scene["scene"]]
    assert r[scene["rewardPC"]][3]=="QuestReward" and r[scene["completePC"]][3]=="QuestCompleted"
    assert scene["rewardPC"]<scene["completePC"]<scene["skipPC"]
    steps.append(dict(event="dispatch",stage=255,zone=z,slot=f["slot"],target=target,level=f["level"],scene=scene["scene"]))
    steps.append(dict(event="result",scene=scene["scene"],rewardAccepted=True,questCompleted=True))
    rewards=k["rewards"]
    fixed=[[x["itemId"],x["count"],False]for x in rewards["items"]]
    for item,count,_ in fixed:
        assert count>0 and not native.rows("Item",["CanBeHq"],{item})[item]["CanBeHq"]
    choices=[[x["itemId"],x["count"],x["hq"]]for x in rewards["optionalItems"]] or [[]]
    steps.append(dict(event="receipt",gilDelta=rewards["gil"],fixed=fixed,current=wind.get(n),completed=True))
    plans.append(dict(quest=n,hash=digest,choices=choices,steps=steps))
assert len(plans)==7 and sum(len(p["steps"]) for p in plans)==45

def synthetic(p,choice):
    records=[]
    j=0
    for i,s in enumerate(p["steps"],1):
        row=dict(session="test",character="anon",attempt="test1",order=i,quest=p["quest"],**deepcopy(s))
        if s["event"]=="enter":j+=1
        if s["event"] in ("enter","win","return"):row["instance"]=str(j)
        if s["event"]=="dispatch":row["origin"]="synthetic"
        if s["event"]=="receipt":row["selected"]=choice
        records.append(row)
    return records
positive=negative=0
for p in plans:
    for choice in p["choices"]:
        rows=synthetic(p,choice)
        assert compare(rows,plans)=="disabled"
        assert compare(rows,plans,True)=="consistent-only"
        positive+=1
        def reject(v):
            global negative
            assert compare(v,plans,True)!="consistent-only",v
            negative+=1
        for i,row in enumerate(rows):
            reject(rows[:i]+rows[i+1:])
            reject(rows[:i]+[row]+rows[i:])
            for field in row:
                copy=deepcopy(rows)
                del copy[i][field]
                reject(copy)
                copy=deepcopy(rows)
                copy[i][field]="other" if field in ("instance","attempt","session","character") else {"bad":1}
                reject(copy)
        copy=deepcopy(rows)
        copy[-3]["origin"]="unknown"
        reject(copy)
        if len(rows)==9:
            copy=deepcopy(rows)
            for i in (3,4,5):copy[i]["instance"]="1"
            reject(copy)
example=synthetic(plans[0],plans[0]["choices"][0])
assert example[0]["quest"]==67170
(here/"synthetic.json").write_bytes((json.dumps(example,indent=2)+"\n").encode())
result=dict(enabled=False,live=False,plans=plans,positive=positive,negative=negative)
(here/"verified.json").write_bytes((json.dumps(result,indent=2,ensure_ascii=False)+"\n").encode())
print(positive,negative)
