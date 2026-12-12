"""Static evidence for 67131; no x-hw-1 data, quest registration or route mutation."""
from pathlib import Path
import argparse
import hashlib
import json
import math
import struct
import sys

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as batch
from verify import driver
BASE="e5349750"
PATCH=HERE/"look.patch"
CS="src/Reimagined.Runs/CloudLookout67131.cs"

def sha(path):
    return hashlib.sha256(path.read_text(encoding="utf8").encode()).hexdigest()

def collect():
    patch=PATCH.read_text(encoding="utf8")
    hashes={"look.patch":sha(PATCH),"Probe.cs":sha(HERE/"Probe.cs")}
    assert hashes=={"look.patch":"d286a3c7a5707ddf2ceef77a93aeb22c418173f64f0246c76efbbd93c349a953",
                    "Probe.cs":"5bc299ca73ed5217d98e51239b914ce4e30384d2d736521d5a26c1a943862a4b"}
    assert "bool enabled=false" in patch and patch.count("diff --git")==1
    short=batch.module(HAND/"short-main")
    audit=batch.module(WORK/"sb-base/68060-intro")
    (n,t,q,_,_,ops,tab,_,digest),=short.sources([67131])
    assert n==67131 and not q["enabled"] and t["Name"]==q["name"]=="自雲中來"
    assert digest=="21668031bab30e7d4d4cfeabac9c0803602a3fa78b010e239ed4e891af3b3020"
    assert t["QuestParams[5].ScriptArg"]==tab["POPRANGE0"]==5905332
    layout,buf,_,_,layers=audit.area_layout(401)
    assert layout=="bg/ex1/03_abr_a2/fld/a2f1/level/planevent.lgb"
    eo=short.u.native("EObj",{2005418,2005419})
    assert eo[2005418]==eo[2005419] and eo[2005418]["Column9"]==n
    lv=short.u.native("Level",{5857954,5857955,5936139,5936140,5905332})
    assert [lv[5905332][key] for key in ("Type","Object","Territory")]==[40,0,401]
    def xyz(row):
        return [row[c] for c in "XYZ"]
    points=[]
    for slot in range(2):
        stage=slot+1
        base=2005418+slot
        level=5857954+slot
        marker=5936139+slot
        assert f"new({slot},401,{base},{level},{marker})" in patch
        assert [(i,t[f"QuestListenerParams[{i}].ActorSpawnSeq"]) for i in range(64)
                if t.get(f"QuestListenerParams[{i}].Listener")==base]==[(slot,stage)]
        assert [t[f"QuestListenerParams[{slot}]."+key] for key in
                ("ConditionType","ConditionValue","Behavior","ActorDespawnSeq")]==[0,0,0,slot]
        assert [t[f"TodoParams[{slot}]."+key] for key in
                ("ToDoCompleteSeq","ToDoQty","ToDoLocation[0]")]==[stage,1,marker]
        step=q["steps"][stage]
        target,=step["targetEobj"]
        assert (step["seq"],step["type"],target["eobjId"],target["levelRow"])==(stage,"interact-eobj",base,None)
        assert step["areaRows"]==[dict(todoIndex=slot,rows=[marker])]
        assert "張望" in step["todos"][0]["text"]
        point=lv[level]
        area=lv[marker]
        assert [point[key] for key in ("Type","Object","Territory","Map")]==[45,base,401,215]
        assert [area[key] for key in ("Type","Object","Territory","Map","Radius")]==[51,0,401,215,203]
        (layer,obj),=[(l,o) for l in layers for o in l.get("objects",[])
            if audit.local.u32(buf,o["at"])==45 and audit.local.u32(buf,o["at"]+48)==base]
        at=obj["at"]
        assert (layer["name"],layer["id"],obj["id"],at)==("QST_HeaVna116",113772,level,27484+68*slot)
        assert audit.local.u32(buf,at+4)==level
        pos=struct.unpack_from("<3f",buf,at+12)
        assert math.dist(pos,xyz(point))<.001
        points.append(dict(stage=stage,slot=slot,base=base,level=level,area=401,map=215,
            position=xyz(point),layer=layer["id"],offset=at,levelType=45,marker=marker,
            markerType=51,markerPosition=xyz(area),markerRadius=area["Radius"],action=None))
    definitions=[]
    for i,(symbol,value) in enumerate([("EOBJECT0",2005418),("EVENT_ACTION_LOOKOUT_LONG",41),
            ("EOBJECT1",2005419),("EVENT_ACTION_LOOKOUT_MIDDLE",50)],1):
        assert t[f"QuestParams[{i}].ScriptInstruction"]==symbol
        assert t[f"QuestParams[{i}].ScriptArg"]==tab[symbol]==value
        assert all(v[3]!=symbol for method in ops.values() for v in method)
        definitions.append(dict(index=i,symbol=symbol,value=value))
    sheet=short.u.native("EventAction",{41,50})
    assert [[sheet[a][f"Column{i}"] for i in range(6)] for a in (41,50)]==[
        ["實行",61104,10,175,176,177],["張望",61104,5,175,176,177]]
    look=[(f,i) for f,r in ops.items() for i,v in enumerate(r) if v[3]=="ACTION_TIMELINE_EMOTE_LOOKOUT"]
    assert look==[("OnScene00005",76),("OnScene00005",139)]
    assert [(i,v[3]) for i,v in enumerate(ops["IsAcceptEvent"]) if str(v[3]).startswith("SEQ_")]==[
        (5,"SEQ_3"),(47,"SEQ_4"),(56,"SEQ_FINISH")]
    gimmick=ops["GetGimmickState"]
    assert [gimmick[i][3] for i in (9,13,28)]==["SEQ_1","SEQ_2","IsBattleNpcTriggerOwner"]
    assert gimmick[12]==gimmick[16]==("JMP",0,28,0)
    return dict(base=BASE,quest=n,enabled=False,registered=False,live=False,patches=[PATCH.relative_to(WORK).as_posix()],
        sha256LF=hashes,measured=dict(points=points,layout=layout,scriptSha256=digest,questParams=definitions,
        eventAction=sheet,timelineScenePC=look,gimmickCommonPC=28,otherPopRange=5905332),
        inferred="QuestParams adjacency only: 1->41 and 2->50. Not used as an authorization.",
        open=["per-point-action","dispatch","interaction-distance","current-host-binding","credit","live"])

def run(static=False):
    record=collect()
    if not static:
        def setup(tree):
            assert (tree/CS).read_text(encoding="utf8")==''.join(
                line[1:] for line in PATCH.read_text(encoding="utf8").splitlines(True)[5:])
        result=driver.replay(HERE,BASE,[PATCH],setup)
        assert result==dict(checks=204,denied=200,accepted=4),result
        record.update(synthetic=True,result=result)
        (HERE/"verified.json").write_text(json.dumps(record,ensure_ascii=False,indent=1)+"\n",encoding="utf8",newline="\n")
        print(result)
    else:
        print(json.dumps(record,ensure_ascii=False,indent=1))

if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    args=argparse.ArgumentParser()
    args.add_argument("--static",action="store_true",help="print source evidence only, no compilation or writes")
    run(args.parse_args().static)
