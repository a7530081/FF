"""Recheck TC licensing, then exercise only disposable personal households."""
from base64 import b64decode
from collections import Counter
from dataclasses import replace
import gzip
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
H=HERE.parent
WORK=HERE.parents[2]
spec=importlib.util.spec_from_file_location("cross",WORK/"expansion-handoff/r10-roundcheck/duty-terms/verify.py")
cross=importlib.util.module_from_spec(spec)
spec.loader.exec_module(cross)
from native import SCHEMA,rows,Exh,load_page,read_col

LAYERS=[H/s for s in json.loads((H/"round25-transition/verified.json").read_bytes())["order"]]
LAYERS.extend([WORK/"systems/solo-round2/retainers/rules.patch",HERE/"yard-staff.patch"])


def text(key,needed):
    h=Exh(key)
    data={i:read_col(h,b,1) for p,_ in h.pages for i,_,_,_,b in load_page(key,p)[3] if i in needed}
    for i,terms in needed.items():
        assert all(t in data[i] for t in terms),(key,i)
    return sorted(data)


def sources():
    clues={}
    for key,need in {
        "custom/001/ComDefHousingOfficer_00136":{
            109:["安排僱員","僱員營業證書"],110:["佈置在庭院","待命"],111:["市場中出售"],
            112:["自己的僱員","隨時"],113:["解僱","不會自行離開"],114:["許可權"]},
        "custom/002/CmnDefHousingRetainer_00224":{
            1:["出售列表"],2:["出售記錄"],5:["姿勢設定"],6:["替換僱員"],7:["形象及裝備"],18:["選擇姿勢"]},
    }.items():clues[key]=text(key,need)
    for key,need in {"Addon":{6445:"無法回收已經使用掉的營業證書",6447:"安排僱員",6448:"讓僱員離開",
                              8457:"使用該庭具之後可以安排僱員"},
                     "LogMessage":{4091:"無法在庭院中安排僱員",4106:"安排下了僱員",4177:"切換了僱員的姿勢"}}.items():
        values=rows(key,["Text"],set(need))
        for i,s in need.items():assert s in values[i]["Text"]
        clues[key]=sorted(need)
    item,iline,_=cross.crosscheck("Item",["Name","AdditionalData","ItemUICategory","StackSize"],{8837},"item_tc.jsonl.gz")
    assert item[8837]==dict(Name="僱員營業證書",AdditionalData=131180,ItemUICategory=61,StackSize=1)
    local=rows("Item",["Description"],{8837})[8837]["Description"]
    assert "住宅區庭院" in local and "限制數量隨房屋尺寸" in local and "小號：1名／中號：2名／大號：3名" in local
    h=Exh("Item")
    assert h.cols[8][0]==0
    for p,_ in h.pages:
        records=load_page("Item",p)[3]
        for i,off,_,_,b in records:
            if i!=8837:continue
            start=h.dsz+int.from_bytes(b[h.cols[8][1]:h.cols[8][1]+4],"big")
            raw=b[start:b.index(0,start)]
            assert off==iline[8837][1] and raw.decode("utf8")==local
    with gzip.open(SCHEMA.parent/"data/rows/item_tc.jsonl.gz","rt",encoding="utf8") as f:
        remote=json.loads(next(s for i,s in enumerate(f,1) if i==iline[8837][0]))
    assert remote["row_id"]==8837 and b64decode(remote["values"][8]["raw_base64"],validate=True)==raw
    yard,yline,_=cross.crosscheck("HousingYardObject",["Item","UsageType","DestroyOnRemoval","HousingItemCategory"],
                                  {131180},"housingyardobject.jsonl.gz")
    assert yard[131180]==dict(Item=8837,UsageType=6,DestroyOnRemoval=False,HousingItemCategory=17)
    assert {k for k,v in rows("HousingYardObject",["UsageType","Item"]).items()
            if v["UsageType"]==6 or v["Item"]==8837}=={131180}
    assert all(v["Item"]!=8837 for v in rows("HousingFurniture",["Item"]).values())
    pose=rows("HouseRetainerPose",["ActionTimeline"])
    checked,pline,_=cross.crosscheck("HouseRetainerPose",["ActionTimeline"],set(pose),"houseretainerpose.jsonl.gz")
    assert pose==checked
    ids={k:v["ActionTimeline"] for k,v in pose.items()}
    timelines=rows("ActionTimeline",["Key"],set(ids.values()))
    assert len(timelines)==len(ids)==6 and all(t["Key"] for t in timelines.values())
    return dict(text=clues,item=iline,yard=yline,poseRows=pline,poses=ids,limits={"small":1,"medium":2,"large":3})


def patch():
    body=(HERE/"yard_staff.py").read_text(encoding="utf8").rstrip().splitlines()
    lines=["diff --git a/yard_staff.py b/yard_staff.py","new file mode 100644","--- /dev/null","+++ b/yard_staff.py",
           f"@@ -0,0 +1,{len(body)} @@",*["+"+s for s in body]]
    (HERE/"yard-staff.patch").write_text("\n".join(lines)+"\n",encoding="utf8",newline="\n")


def replay(proof):
    from yard_staff import YardWorld,PERMIT,POSES,LIMITS,slot
    from personal_purchase import Character,Offer,PersonalSales,_catalogue
    from construction import Site,_permits
    from estate_lottery import Lottery,Round
    from retainers import Retainer

    assert (PERMIT,LIMITS,POSES)==(8837,proof["limits"],proof["poses"])
    assert len(_permits())==45 and len(_catalogue())==300
    stats=Counter()
    def check(name,ok):
        assert ok,name
        stats[name]+=1

    person=Character("A",((8,50),),1,9,frozenset({68005,67783}))
    for design in _permits().values():
        zone=design.district
        size=design.size
        limit=LIMITS[size]
        g,s=next(p for p,v in _catalogue().items() if (v[0],v[2])==(zone,size))
        plot=(2,g,s)
        board=_catalogue()[g,s][1]
        purse={"A":413}
        bag={design.item:1,PERMIT:limit+1,6686:1,5291:5}
        team={i:Retainer("A",True) for i in range(1,7)}
        team[7]=Retainer("B",True)
        team[8]=Retainer("A")
        member=team[1]
        member.transfer("A",bag,5291,2,True,2)
        policy={"active":True}
        draw=Lottery({1:Round(plot,413,"personal",100,200,300)},purse,999999999,{plot},enabled=True)
        world=YardWorld(draw,{plot:size},{plot:"direct"},purse,{"A":bag},None,
            {"yard":{6686,PERMIT},"inside":{6601}},lambda p,a,x:p==plot and a=="yard" and x[0] in range(1,9),
            lambda a,x:x==6686,enabled=True,construction_enabled=True,roster=team,
            authorize_yard=lambda a,p,t,r,op:policy["active"] and op!=policy.get("blocked"))
        sales=PersonalSales(world,enabled=True)
        sales.direct("A",person,Offer("A",plot,zone,board,413,None,True))
        site=Site("A",plot,board,zone,True)
        world.travel("A",plot,"yard",site=site)
        estate=world.service.estates[plot]
        def snap():
            return (dict(bag),dict(purse),dict(world.service.attendants),dict(world.posts),set(world.used_tokens),
                    dict(estate.furnishings),{k:dict(v) for k,v in world.service.storage.items()},
                    {k:(r.active,dict(r.stock)) for k,r in team.items()})
        def refuse(label,fn,*args,**kwargs):
            before=snap()
            try:fn(*args,**kwargs)
            except ValueError:
                check(label,snap()==before)
                return
            raise AssertionError(label)
        def appoint(rid=1,token="a",pose=0,x=1,actor="A",confirm=True):
            return world.assign(actor,plot,token,rid,pose,(x,0,0,0),confirmed=confirm)
        def change(post,rid,pose=0,confirm=True):
            return world.change("A",plot,post,rid,pose,confirmed=confirm)
        def remove(post,confirm=True):
            return world.remove("A",plot,post,confirmed=confirm)
        refuse("unbuilt",appoint)
        world.build("A",plot,design.item,design.preset,site=site,approved=True)
        refuse("off",appoint)
        world.staff_enabled=True
        refuse("outsideOwner",appoint,actor="B")
        refuse("cancel",appoint,confirm=False)
        refuse("badConfirmation",appoint,confirm=1)
        policy["active"]=False
        refuse("policy",appoint)
        policy["active"]=True
        for bad in (0,-1,True,None):
            bag[PERMIT]=bad
            refuse("noPermit",appoint)
        bag[PERMIT]=limit+1
        for wrong in (0,7,8,9,True):refuse("roster",appoint,wrong)
        team[9]=team[1]
        refuse("alias",appoint,9)
        del team[9]
        for pose in (True,-1,6):refuse("pose",appoint,pose=pose)
        refuse("invalidPosition",appoint,x=99)
        refuse("invalidPosition",appoint,x=float("nan"))
        refuse("generic",world.place,"A",plot,"other",PERMIT,(1,0,0,0))
        world.travel("A",plot,"inside",site=replace(site,territory=design.interior))
        refuse("indoors",appoint)
        world.travel("A",plot,"yard",site=site)
        # A synthetic indoor shop slot must not count as a yard appointment.
        world.service.attendants[plot,1]=999
        first=appoint()
        check("stationed",bag[PERMIT]==limit and (plot,"a") in world.used_tokens and "a" not in estate.furnishings)
        refuse("repeat",appoint)
        refuse("duplicateMember",appoint,1,"another")
        refuse("usedPermit",world.deposit,"A",plot,"a")
        refuse("usedPermit",world.withdraw,"A",plot,"a")
        others=[appoint(i,"b"+str(i),x=i) for i in range(2,limit+1)]
        check(size,len(world.posts)==limit and bag[PERMIT]==1)
        refuse("full",appoint,4,"extra",x=4)
        refuse("foreign",change,first,7)
        refuse("cancel",change,first,4,0,False)
        if others:refuse("alreadyStationed",change,first,others[0].retainer)
        policy["blocked"]="replacement"
        refuse("policy",change,first,4)
        del policy["blocked"]
        current=change(first,4)
        check("substitute",current.position==first.position and bag[PERMIT]==1 and len(world.posts)==limit)
        refuse("stale",remove,first)
        for pose in (1,2,3,4,5,0):
            current=change(current,4,pose)
            check("poses",world.service.attendants[plot,slot("a")]==("retainer",4,pose))
        # Even the same values after a cycle do not make an old reference current.
        refuse("copy",remove,replace(current))
        del team[4]
        check("retained",len(world.posts)==limit and world.service.attendants[plot,slot("a")]==("retainer",4,0))
        refuse("missingRoster",change,current,1)
        refuse("fullAfterDismissal",appoint,5,"x",x=5)
        refuse("cancel",remove,current,False)
        policy["active"]=False
        refuse("policy",remove,current)
        policy["active"]=True
        remove(current)
        refuse("stale",remove,current)
        refuse("reused",appoint)
        check("noRefund",bag[PERMIT]==1 and len(world.posts)==limit-1)
        new=appoint(1,"new",x=5)
        for entry in others+[new]:remove(entry)
        check("cleared",not world.posts and world.service.attendants=={(plot,1):999} and bag[PERMIT]==0)
        world.place("A",plot,"normal",6686,(6,0,0,0))
        world.deposit("A",plot,"normal")
        world.withdraw("A",plot,"normal")
        check("separateStock",member.stock=={5291:2} and member.active is None and bag[5291]==3
              and bag[6686]==1 and purse["A"]==0 and not estate.furnishings)
    return stats


if __name__=="__main__":
    evidence=sources()
    patch()
    with TemporaryDirectory(dir=HERE) as tmp:
        for file in LAYERS:
            for flags in (["--check"],[]):
                subprocess.run(["git","apply","--no-index",*flags,str(file)],cwd=tmp,
                               env=dict(os.environ,GIT_CEILING_DIRECTORIES=str(HERE)),check=True)
        sys.path.insert(0,tmp)
        tests=replay(evidence)
    evidence.update(baseline="469c81c",live=False,registered=False,checks=tests,total=sum(tests.values()),
                    order=[p.relative_to(WORK).as_posix() for p in LAYERS])
    (HERE/"verified.json").write_text(json.dumps(evidence,ensure_ascii=False,indent=1)+"\n",encoding="utf8",newline="\n")
    print(sum(tests.values()),dict(tests))
