"""Cross-check the four doors against TC EXD and LGB plus R10 projection, then replay only synthetic evidence."""
from collections import Counter
import gzip
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import os
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
ROOT=WORK.parents[1]
sys.path.insert(0,str(WORK/"expansion-handoff/quest-link-markers"))
import collect as markers
read=markers.read
R10=markers.R10


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


terms=load("terms_for_doors",WORK/"expansion-handoff/r10-roundcheck/duty-terms/verify.py")
cross=terms.crosscheck


def fields(name):
    return [v["name"] for v in read(R10.parent/f"legacy/r6/catalog/schema/{name}.json")["fields"]]


def routes():
    result={}
    ids={2001711,2001715,2001716,2001717}
    with gzip.open(R10/"quest_execution/data/quest_progress_execution.jsonl.gz","rt",encoding="utf8") as fp:
        for i,text in enumerate(fp,1):
            if not any(str(k) in text for k in ids):
                continue
            row=json.loads(text)
            for index,s in enumerate(row["steps"]):
                refs=s["remaining_consumers"]
                hits=[r for r in refs if r.get("actor_id") in ids]
                if not hits:
                    continue
                ref,=hits
                assert s["interaction"]=="Interact" and not row["official_server_progression_verified"]
                value,=[r["value"] for r in refs if r["field"]=="TargetTerritoryId"]
                opt=[r["value"] for r in refs if r["field"]=="SkipConditions"]
                assert len(opt)<=1 and s["step_id"] not in result
                result[s["step_id"]]=dict(quest=row["quest_id"],seq=s["sequence"],line=i,index=index,
                           door=ref["actor_id"],target=value,skip=opt[0] if opt else None,name=row["name_tc"])
    assert len(result)==71
    quest_ids={v["quest"] for v in result.values()}
    quests=markers.rows("Quest",["Name"],quest_ids)
    assert len(quest_ids)==50 and all(quests[r["quest"]]["Name"]==r["name"] for r in result.values())
    return result


def build():
    steps=routes()
    object_ids={r["door"] for r in steps.values()}
    obj,ol,_=cross("EObj",["Data"],object_ids,"eobj.jsonl.gz")
    array,al,_=cross("ArrayEventHandler",fields("ArrayEventHandler"),{852117,852119},"arrayeventhandler.jsonl.gz")
    warp_ids=set(range(131088,131092))
    fields_w=["TerritoryType","PopRange","Question","ConditionFailEvent","WarpCondition","WarpLogic"]
    warp,wl,_=cross("Warp",fields_w,warp_ids,"warp_tc.jsonl.gz")
    cond,cl,_=cross("WarpCondition",fields("WarpCondition"),{1,7,21},"warpcondition.jsonl.gz")
    assert {warp[i]["WarpLogic"] for i in warp}=={1}
    assert [cond[21][f"RequiredQuest{j}"] for j in range(1,5)]==[66045,0,0,65879]
    labels=markers.rows("EObjName",["Singular"],object_ids)
    zones=markers.tc("TerritoryType",{140,212},{"Column1"})
    wc=markers.tc("Warp",warp_ids,{"Column0","Column1"})
    refs={}
    with gzip.open(R10/"world_server/data/travel_layout_resolutions.jsonl.gz","rt",encoding="utf8") as fp:
        for no,text in enumerate(fp,1):
            if '"Warp"' not in text:
                continue
            row=json.loads(text)
            if row["source_row"] in warp_ids and row["source_sheet"]=="Warp":
                refs[row["source_row"]]=(no,row)
    found,hashes=markers.verify_pop(warp_ids,wc,refs,zones)
    placed={}
    for t in sorted(zones):
        path="bg/"+zones[t]["Column1"].rsplit("/",1)[0]+"/planevent.lgb"
        raw,_=markers.assets.read(path)
        assert sha256(raw).hexdigest()==hashes[path]
        group,=markers.lgb(raw,objects=True)["groups"]
        npc=read(ROOT/f"data/original-client/npcs/{t}.json")
        assert npc["territory"]==t
        for door in npc["eobjs"]:
            k=door["eobjBaseId"]
            if k not in object_ids:
                continue
            assert k not in placed
            ob,=[v for layer in group["layers"] for v in layer.get("objects",[]) if v["type"]==45 and v["id"]==door["instanceId"]]
            addr=ob["at"]
            assert markers.u32(raw,addr+48)==k
            xyz=list(struct.unpack_from("<3f",raw,addr+12))
            assert max(abs(a-b) for a,b in zip(xyz,door["position"],strict=True))<0.001
            handler=obj[k]["Data"]
            members=[v for v in array[handler].values() if v] if handler in array else [handler]
            w,=[j for j in members if j in warp_ids]
            n=warp[w]["WarpCondition"]
            assert (found[w]["zone"],found[w]["pop"])==(warp[w]["TerritoryType"],warp[w]["PopRange"])
            placed[k]={"name":labels[k]["Singular"],"from":t,"instance":ob["id"],"at":addr,"path":path,
                       "data":handler,"members":members,"warp":w,"to":found[w]["zone"],"pop":found[w]["pop"],
                       "destination":found[w],"question":warp[w]["Question"],"condition":n,"fail":warp[w]["ConditionFailEvent"],
                       "sourceLines":{"object":ol[k][0],"array":al[handler][0] if handler in al else None,
                                      "warp":wl[w][0],"condition":cl[n][0]}}
    assert placed.keys()==object_ids and all(placed[s["door"]]["to"]==s["target"] for s in steps.values())
    assert len({r["pop"] for r in placed.values()})==4
    known=read(HERE.parent/"two-step-zero/cases.json")
    for i in (66551,66561,66583):
        q=known[str(i)]
        step,=[r for r in steps.values() if r["quest"]==i]
        assert (step["door"],step["seq"])==(q["unverifiedDoor"]["object"],q["unverifiedDoor"]["seq"])
        if i!=66583:
            assert step["skip"]=={"StepIf":{"InTerritory":[212]}}
        else:
            assert step["door"]==2001717 and step["skip"] is None
            endpoints=markers.rows("Level",["Territory","Map","Object"],{q[t]["levelRow"] for t in ("issuer","receiver")})
            for key in ("issuer","receiver"):
                p=q[key]
                assert endpoints[p["levelRow"]]==dict(Territory=212,Map=107,Object=p["enpcBaseId"])
    return dict(doors=placed,hashes=hashes,conditions=cond,steps=steps)


def trial(path,data):
    m=load("observe_doors",path/"observe.py")
    assert m.DATA==data
    failures=0
    for token,row in data["steps"].items():
        d=data["doors"][str(row["door"])]
        src=dict(actor="test",session="same",event=token,zone=d["from"],instance=d["instance"],
                 base=row["door"],resolvedWarp=d["warp"],allowed=True,order=1)
        dest=dict(actor="test",session="same",event=token,zone=d["to"],pop=d["pop"],confirmed=True,order=2)
        q,s=row["quest"],row["seq"]
        current=m.Observations()
        assert current.add(q,s,token,src,dest) is None
        alt=4148347 if d["pop"]==4148350 else 4148350
        for arg in (dict(zone=0),dict(instance=src["base"]),dict(base=src["instance"]),dict(allowed=1),
                    dict(resolvedWarp=0),dict(event="old"),dict(order=2)):
            assert current.add(q,s,token,src|arg,dest,enabled=True) is None
            failures+=1
        for arg in (dict(actor="other"),dict(session="other"),dict(confirmed=1),dict(pop=alt),dict(zone=-1),
                    dict(order=0),dict(event="other")):
            assert current.add(q,s,token,src,dest|arg,enabled=True) is None
            failures+=1
        assert current.add(q+1,s,token,src,dest,enabled=True) is None
        assert current.add(q,s+1,token,src,dest,enabled=True) is None
        result=current.add(q,s,token,src,dest,enabled=True)
        assert result["arrival"]==d["pop"] and result["questProgress"] is False
        assert current.add(q,s,token,src,dest,enabled=True) is None
        failures+=4
    return dict(accepted=len(data["steps"]),refused=failures,changedQuest=0,live=False)


def main():
    generated=build()
    payload=json.dumps(generated,ensure_ascii=False,sort_keys=True,indent=2)+"\n"
    (HERE/"doors.json").write_text(payload,encoding="utf8",newline="\n")
    parts=[]
    for file in ("doors.json","observe.py"):
        dst="tools/room-observer/"+file
        lines=(HERE/file).read_text(encoding="utf8").splitlines()
        parts.extend([f"diff --git a/{dst} b/{dst}","new file mode 100644","--- /dev/null","+++ b/"+dst,
                      f"@@ -0,0 +1,{len(lines)} @@",*["+"+s for s in lines]])
    patch=HERE/"observation.patch"
    patch.write_text("\n".join(parts)+"\n",encoding="utf8",newline="\n")
    with TemporaryDirectory(dir=HERE) as temp:
        env=os.environ|dict(GIT_CEILING_DIRECTORIES=str(HERE))
        subprocess.run(["git","apply","--no-index",str(patch)],cwd=temp,env=env,check=True)
        result=trial(Path(temp)/"tools/room-observer",json.loads(payload))
    result.update(byDoor=Counter(v["door"] for v in generated["steps"].values()),
                  skip=sum(v["skip"] is not None for v in generated["steps"].values()))
    (HERE/"verified.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf8",newline="\n")
    print(result)


if __name__=="__main__":
    main()
