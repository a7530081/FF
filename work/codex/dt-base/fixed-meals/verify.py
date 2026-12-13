"""Verify six conditional follow-ups against local source rows and the isolated service."""
from pathlib import Path
import sys,shutil,json,struct,math
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,read,driver
BASE="16c85243"
# Scene chains are test conditions. Native scripts do not establish dispatch order.
routes={
 70428:[[0,1],[10,12,14],[23,24],[37],[43]],
 70431:[[0,1],[9],[17]],
 70463:[[0,1],[6],[11],[17,19,21],[29],[35],[37],[39,40],[46]],
 70482:[[0,1],[3,4],[6],[9],[12],[15],[18]],
 70783:[[0,1],[8,9],[19,20],[34,35],[49],[55]],
 70908:[[0,1],[6],[10],[11],[14],[16]]
}
def collect():
    short=b.module(HAND/"short-main")
    u=short.u
    extra={}
    plans=[]
    for n,t,k,line,ref,ops,tab,seqs,digest in short.sources(list(routes)):
        assert k["requirements"]["previous"]==[n-1]
        assert t["ExpFactor"]==(400 if n<70783 else 0) and not k["enabled"]
        assert not k["rewards"]["systemRewards"] and not k["rewards"]["optionalItems"]
        opts=[a["itemId"] for a in k["rewards"]["items"]]
        assert opts=={70463:[44086],70482:[44092]}.get(n,[])
        if opts:
            assert (t["Reward[0]"],t["ItemCountReward[0]"])==(opts[0],2)
            assert "hq" not in k["rewards"]["items"][0]
        choices=[]
        pairs={70463:[(2013817,10411826),(2013818,10411827),(2013819,10411828)],
               70783:[(2014471,11041629),(2014472,11041631),(2014474,11041635),(2014475,11041636)],
               70908:[(1054612,11860973)]}.get(n,[])
        if pairs:
            audit=b.module(WORK/"sb-base/68060-intro")
            zone=1254 if n==70783 else 1191
            _,buf,_,_,layers=audit.area_layout(zone)
            extra[n]=[]
            for npc,lv in pairs:
                (layer,at),=[(l["name"],o["at"]) for l in layers for o in l.get("objects",[]) if o["id"]==lv]
                if n==70908:
                    assert (audit.local.u32(buf,at),audit.local.u32(buf,at+48))==(8,npc)
                    assert not u.native("Level",{lv}).get(lv)
                    marker=u.native("Level",{11860975})[11860975]
                    assert (marker["Type"],marker["Object"],marker["Territory"])==(51,0,1191)
                    pos=struct.unpack_from("<3f",buf,at+12)
                    assert math.dist([pos[0],pos[2]],[marker["X"],marker["Z"]])<4
                    extra[n].append([npc,lv,layer,at,"layout-only",pos])
                    continue
                point=u.native("Level",{lv})[lv]
                assert (point["Type"],point["Object"],point["Territory"])==(8 if n==70908 else 45,npc,zone)
                assert (audit.local.u32(buf,at),audit.local.u32(buf,at+48))==(point["Type"],npc)
                assert math.dist(struct.unpack_from("<3f",buf,at+12),[point[key] for key in "XYZ"])<.002
                extra[n].append([npc,lv,layer,at])
        if n==70783:
            r=ops["GetEventItems"]
            assert all(tab[r[i][3]]==2003709 for i in (19,30,41,52))
            assert [r[i][3] for i in (20,31,42,53)]==["GetQuestUI8CH"]+["GetQuestUI8BH"]*3
            assert ops["IsTodoChecked"][23][3]=="GetQuestUI8AH"
        def slots(actor,stage):
            return [i for i in range(64) if t.get(f"QuestListenerParams[{i}].Listener")==actor and t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==stage]
        ev=ops["IsAcceptEvent"]
        stages=[]
        for step,scenes in zip(k["steps"],routes[n],strict=True):
            stage=step["seq"]
            team=[]
            if (n,stage) in [(70428,1),(70463,3)]:
                assert step["todos"][0]["qty"]==3
                import hashlib
                m=b.module(WORK/"sb-base/68005-intro")
                raw=(m.ARCH/read(HAND/"objective-args/sources.json")[str(n)]["raw"]).read_bytes()
                assert hashlib.sha256(raw).hexdigest()==digest
                f=m.registered(raw)["IsTodoChecked"]
                pc=15 if n==70428 else 37
                cmp=ops["IsTodoChecked"][pc]
                assert cmp[0]=="LE" and cmp[2]>=256 and f.consts[cmp[2]-256]==3
                contacts=pairs if n==70463 else [(a["enpcBaseId"],a["levelRow"]) for a in step["targetEnpc"]]
                for npc,lv in contacts:
                    point=u.native("Level",{lv})[lv]
                    assert point["Object"]==npc and point["Type"]==(45 if n==70463 else 8)
                    slot,=slots(npc,stage)
                    team.append(dict(Npc=npc,Level=lv,Area=point["Territory"],Slot=slot))
                assert len(team)==3
            if (n,stage) in [(70463,3),(70783,1),(70783,2),(70908,3)]:
                actor,level=pairs[1 if (n,stage)==(70783,2) else 0];z=zone
            elif step["targetEobj"]:
                a,=step["targetEobj"]
                actor,level,z=a["eobjId"],a["levelRow"],a["territoryId"]
            else:
                a=step["targetEnpc"][0]
                actor,level,z=a["enpcBaseId"],a["levelRow"],a["territoryId"]
            if (n,stage)!=(70908,3):
                l=u.native("Level",{level})[level]
                assert (l["Object"],l["Territory"],l["Type"])==(actor,z,45 if step["targetEobj"] else 8)
            indices=slots(actor,stage)
            assert len(indices)==(0 if stage==0 else 1)
            missing=[];bound=[];made=[];movies=[];calls=[]
            for scene in scenes:
                r=ops[f"OnScene{scene:05d}"]
                for i,v in enumerate(r[:-1]):
                    if v[0]=="GETTABLE" and v[3]=="CancelEventScene":
                        assert r[i+1]==("CALL",v[1],1,1)
                        calls.append([scene,i,v[3]])
                    if v[0]!="SELF":continue
                    method=v[3]
                    if method in ["QuestReward","QuestCompleted","QuestOffer","QuestAccepted","YesNo","CancelEventScene","Menu"]:
                        calls.append([scene,i,method])
                    if method not in ("BindCharacter","CreateCharacter","PlayCutScene"):continue
                    token=r[i+1][3]
                    if token not in tab:
                        assert n==70783 and method=="BindCharacter" and token.startswith("BIND_ACTOR_")
                        missing.append(f"{scene}/{i}/{token}")
                        continue
                    key=tab[token]
                    if method=="BindCharacter":
                        bnd=u.native("Level",{key})[key]
                        assert bnd["Type"]==8
                        matches=slots(bnd["Object"],stage)
                        assert len(matches)<=1
                        bound.append(dict(Npc=bnd["Object"],Level=key,Area=bnd["Territory"],Slot=matches[0] if matches else None))
                    elif method=="CreateCharacter":made.append(key)
                    else:movies.append(key)
            if n==70482 and stage==0:
                assert ops["OnScene00001"][1590:1593]==[("LOADK",13,"QuestAccepted",0),("SELF",11,0,13),("CALL",11,2,1)]
                calls.append([1,1591,"QuestAccepted"])
            if n==70428 and stage==255:
                r=ops["OnScene00043"]
                for pc,method in [(1393,"QuestReward"),(1400,"QuestCompleted")]:
                    assert r[pc][2]==method and r[pc+1][0]=="SELF" and r[pc+1][3]==r[pc][1]
                    calls.append([43,pc+1,method])
            if stage==0:assert [x[2] for x in calls if x[2]!="Menu"]==["QuestOffer","QuestAccepted"]
            if stage==255:assert [x[2] for x in calls][-2:]==["QuestReward","QuestCompleted"]
            gate=any(c[2]=="YesNo" for c in calls)
            menu=any(c[2]=="Menu" for c in calls)
            count=0
            if menu:
                scene,pc,count=1,1070,2
                r=ops[f"OnScene{scene:05d}"]
                assert r[pc][3]=="Menu" and r[pc+count+2][0]=="CALL"
                assert all("_A" in r[j][3] for j in range(pc+2,pc+2+count))
            sym="SEQ_FINISH" if stage==255 else f"SEQ_{stage}"
            has=any(v[3]==sym for v in ev)
            assert has or (n,stage) in ((70908,2),(70463,255))
            stages.append(dict(Stage=stage,Kind=step["type"],Actor=dict(Npc=actor,Level=level,Area=z,Slot=indices[0] if indices else None),
                Scenes=scenes,Bound=bound,Made=made,Movies=movies,HasBranch=has,Gate=gate,Menu=menu,Choices=count,Team=team,Missing=missing,Calls=calls))
        plans.append(dict(Id=n,Level=k["level"],Factor=t["ExpFactor"],Prior=k["requirements"]["previous"][0],Gil=t["GilReward"],Fixed=opts,Options=choices,Steps=stages,Line=line,Sha=digest))
    return plans,extra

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
    patch=walking.write_patch(HERE/"dawntrail.patch","DawnTrailJourney",(HERE/"DawnTrailJourney.cs.in").read_text(encoding="utf8").replace("__ROWS__",rows))
    stack=[WORK/p for p in read(HAND/"direct-start/verified.json")["patches"]]+[patch]
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for p in plans:
            q=book[p["Id"]]
            assert not q["enabled"] and [s["seq"] for s in q["steps"]]==[s["Stage"] for s in p["Steps"]]
        (tree/"dawntrail.json").write_text(json.dumps(plans),encoding="utf8")
        shutil.copyfile(WORK/"ew-base/70284-service/BeforeChain.cs.in",tree/"src/Reimagined.Runs/BeforeChain.cs")
    result=driver.replay(HERE,BASE,stack,setup,b.module(HAND/"contact-settlement").extra())
    assert result["checks"]>result["denied"]>0 and [result[k] for k in ("paid","menus","gates")]==[25,4,0],result
    record=dict(base=BASE,live=False,registered=False,synthetic=True,plans=plans,placements=extra,
                open=["dispatch","choice","cast","quality","key-consumption","partial-credit","live"],
                patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(record,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    run()
