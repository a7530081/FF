from pathlib import Path
import sys,struct,math,json,copy
from replay import ROOT,WORK,BASE,test,patch,save,dump,blob
HERE=Path(__file__).resolve().parent
work=WORK
ORIG=ROOT/"data/original-client"
QD=ORIG/"quests"
def read(path):
    raw=blob(path.relative_to(ROOT))
    assert path.read_bytes().replace(b"\r\n",b"\n")==raw.replace(b"\r\n",b"\n")
    return json.loads(raw)
D=read(QD/"definitions-e25d.json")
P=read(QD/"playable.json")
trial=read(QD/"station-trial.json")
defs={v["questId"]:v for v in D["quests"]}
play={v["questId"]:v for v in P["quests"]}
needed={65915:(148,{2000688:3687683,2000689:3687684}),66003:(134,{2001237:3929266,2001238:3929267,2001239:3929268}),
        66086:(141,{2001853:4236105}),65856:(141,{2001851:4217146}),69389:(141,{2001740:4164999}),
        65917:(148,{2001006:3838947}),65938:(134,{2001256:3927155,2001257:3927157,2001258:3927159,2001259:3927160})}

sys.path.insert(0,str(work/'expansion-handoff/duty-batch'))
import verify as b
audit=b.module(work/'sb-base/68060-intro')
u=audit.u

def evidence():
    tc=u.native("Quest",set(needed)|{66079})
    assert u.params(tc[66079],"QuestParams",50,"ScriptArg")["QUESTBATTLE0"]==35
    for catalog in [play,defs]:
        q=catalog[66079]
        assert q["questBattles"]==[] and [(s["seq"],s["questBattleId"]) for s in q["steps"] if s["type"]=="quest-battle"]==[(2,35)]
    lv=u.native("Level",{i for _,vs in needed.values() for i in vs.values()})
    assert len(lv)==6
    changes=[]
    for z in [134,141,148]:
        name,buf,lvb,sets,layers=audit.area_layout(z)
        objects=read(ORIG/f"npcs/{z}.json")["eobjs"]
        for n,(area,pairs) in needed.items():
            if area!=z:continue
            for oid,lid in pairs.items():
                r,=[r for r in objects if r["instanceId"]==lid and r["eobjBaseId"]==oid]
                layer,obj=[(l,o) for l in layers for o in l.get("objects",[]) if o["id"]==lid][0]
                at=obj["at"]
                assert (audit.local.u32(buf,at),audit.local.u32(buf,at+48))==(45,oid)
                ptr=layer["at"]+audit.local.u32(buf,layer["at"]+20)
                mode,ofs,num,key=struct.unpack_from("<4I",buf,ptr)
                assert (mode,ofs,num,sets[key])==(1,12,1,z)
                pos=struct.unpack_from("<3f",buf,at+12)
                assert math.dist(pos,r["position"])<.001
                if lid in lv:
                    row=lv[lid]
                    assert [row["Type"],row["Object"],row["Territory"]]==[45,oid,z]
                    assert math.dist(pos,[row[v] for v in "XYZ"])<.01
                else:assert area==134
                slots={tc[n][f"QuestListenerParams[{i}].ActorSpawnSeq"]:i for i in range(64) if tc[n][f"QuestListenerParams[{i}].Listener"]==oid}
                steps=[s["seq"] for s in defs[n]["steps"] if any(o["eobjId"]==oid for o in s["targetEobj"])]
                assert sorted(slots)==steps and steps
                changes.append(dict(id=n,object=oid,level=lid,zone=z,steps=steps,slots=list(slots.values()),position=r["position"],
                    radius=round(lv[lid]["Radius"],4) if lid in lv else None,levelSheet=lid in lv,
                    layout=name,layer=layer["id"],offset=at,layerSet=key))
    assert len(changes)==13 and sum(len(v["steps"]) for v in changes)==19
    return dict(enabled=False,battle=dict(id=66079,seq=2,questBattleId=35),placements=changes)


def project(rows,doc,enabled=False):
    # Projection only. No file or active registry is modified.
    out=copy.deepcopy(rows)
    if not enabled:return out
    if doc!=evidence_cache:raise ValueError("unsupported data revision")
    for q in out:
        n=q["questId"]
        if n==66079:
            assert [s["questBattleId"] for s in q["steps"] if s["seq"]==2]==[35] and q["questBattles"]==[]
            q["questBattles"]=[dict(questBattleId=35,evidence={"type":"client-sheet","placement":"unknown"})]
        for v in doc["placements"]:
            if v["id"]!=n:continue
            for stage in v["steps"]:
                step,=[s for s in q["steps"] if s["seq"]==stage]
                item,=[o for o in step["targetEobj"] if o["eobjId"]==v["object"]]
                assert all(item[k] is None for k in ("levelRow","territoryId","position","radius"))
                item.update(levelRow=v["level"],territoryId=v["zone"],position=v["position"],radius=v["radius"],
                            evidence="client-layout")
    assert [q["capabilities"] for q in out]==[q["capabilities"] for q in rows]
    return out


def main():
    global evidence_cache
    evidence_cache=evidence()
    path="data/original-client/proposals/stations/targets.json"
    p=HERE/"targets.patch"
    save(p,patch(path,dump(evidence_cache)))
    def setup(tree):
        overlay=json.loads((tree/path).read_bytes())
        assert not overlay["enabled"] and overlay==evidence_cache
        select=[defs[k] for k in [66079,*needed]]
        assert project(select,overlay)==select
        bad=copy.deepcopy(overlay)
        bad["placements"][0]["level"]+=1
        try:project(select,bad,True)
        except ValueError:pass
        else:raise AssertionError("wrong placement accepted")
        trials=[read(QD/f"trial/{n}.json") for n in needed if (QD/f"trial/{n}.json").is_file()]
        assert len(trials)==4
        for name,rows in [("selected",select),("trials",trials),("playable",[play[66079]])]:
            save(tree/(name+".json"),dump(dict(quests=project(rows,overlay,True))))
        save(tree/"original.json",dump(dict(quests=select)))
    result=test(HERE,[p],setup)
    assert result["refs"]==19 and result["trials"]==16 and result["after"]==255
    save(HERE/"verified.json",dump(dict(base=BASE,live=False,enabled=False,result=result)))
    print(result)


if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    main()
