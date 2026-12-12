"""Re-extract the local TC signboard conditions. Exercise only a private in-memory estate."""
from collections import Counter
from dataclasses import replace
from hashlib import sha256
import json
import os
from pathlib import Path
import sqlite3
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
HOUSING=HERE.parent
ROOT=HERE.parents[4]
ASSETS=ROOT.parent/"nj4h96"
sys.path.insert(0,str(HOUSING.parent/"solo-round2"))
from native import rows, Exh, load_page, read_col, SCHEMA

LAYERS=["rules.patch","estate-services/estate-services.patch","storage-evidence/storage-rule.patch",
        "lottery/lottery.patch","combined-estate/combined.patch","round25-prices/prerequisites.patch"]
TERRITORIES={339:"海霧村",340:"薰衣草苗圃",341:"高腳孤丘",641:"白銀鄉",979:"穹頂皓天"}
QUESTS={641:68005,979:67783}


def source_text():
    titles=["少甲士","少牙士","少鬥士"]
    expected={
        "CmnDefHousingSignboard_00135":{0:["個人","Gil","任意職業升至50級"],1:titles,
                                        3:["白銀鄉","乘風破浪"],5:["穹頂皓天","絕命怒嚎"]},
        "ComDefHousingOfficer_00136":{46:["個人","公會","條件不同"],47:["個人","任意職業升至50級"],
                                      48:titles,50:["白銀鄉","乘風破浪"],51:["門牌","價格"],
                                      52:["每過6個小時降價一次"],53:["先後順序"],92:["個人房間","任意職業升至50級"],93:titles},
        "CmnDefHousingPersonalRoomEntrance_00178":{4:["個人房間","Gil","任意職業升至50級"],5:titles,6:["增建個人房間","不會被退回"]}}
    company=rows("GrandCompany",["Name"])
    assert [company[i]["Name"] for i in range(1,4)]==["黑渦團","雙蛇黨","不滅隊"]
    evidence={}
    for name,want in expected.items():
        key="custom/001/"+name
        h=Exh(key)
        found={}
        for start,_ in h.pages:
            _,path,page,records=load_page(key,start)
            for idx,_,_,_,body in records:
                if idx not in want:continue
                text=read_col(h,body,1)
                assert all(a in text for a in want[idx]),(name,idx)
                if want[idx]==titles:
                    for i,title in enumerate(titles,1):
                        assert "所屬"+company[i]["Name"]+"的情況下，軍銜需在「"+title+"」以上" in text
                found[idx]=dict(page=path.name,sha256=sha256(page).hexdigest(),anchors=want[idx])
        assert set(found)==set(want)
        evidence[name]=found
    rank=rows("GrandCompanyRank",["Order"])
    assert {k:v["Order"] for k,v in rank.items()}=={i:i for i in range(20)}
    ranks=[]
    for i,city in enumerate(["Limsa","Gridania","Uldah"],1):
        for sex in ("Male","Female"):
            sheet=f"GCRank{city}{sex}Text"
            match,=[j for j,r in rows(sheet,["Singular"]).items() if r["Singular"]==titles[i-1]]
            assert rank[match]["Order"]==9
            ranks.append(dict(company=i,table=sheet,row=match,title=titles[i-1]))
    jobs={k for k,v in rows("ClassJob",["Name"]).items() if v["Name"]}
    assert jobs==set(range(1,43))
    quests={k:v["Name"] for k,v in rows("Quest",["Name"]).items() if v["Name"] in ("乘風破浪","絕命怒嚎")}
    assert quests=={68005:"乘風破浪",67783:"絕命怒嚎"}
    return dict(sourceText=evidence,ranks=ranks,classJobIds=sorted(jobs),quests=quests)


def signs(raw):
    """Resolve raw LGB layer and object tables, independent of scene conversion output."""
    def number(pos):
        assert 0<=pos<=len(raw)-4
        return struct.unpack_from("<i",raw,pos)[0]
    assert raw[:4]==b"LGB1"
    base=next(c for c in (12,32) if raw[c:c+4]==b"LGP1")+8
    layers=base+number(base+8)
    result={}
    for i in range(number(base+12)):
        layer=layers+number(layers+4*i)
        objects=layer+number(layer+8)
        for j in range(number(layer+12)):
            entry=objects+number(objects+4*j)
            if number(entry)!=45 or number(entry+48)!=2002736:continue
            identifier=number(entry+4)
            assert identifier not in result
            result[identifier]=dict(offset=entry,layer=number(layer))
    return result


def plots():
    sheet=rows("TerritoryType",["TerritoryIntendedUse","Bg","PlaceName"])
    assert {k for k,v in sheet.items() if v["TerritoryIntendedUse"]==13}==set(TERRITORIES)
    assert sheet[136]["Bg"]==sheet[339]["Bg"] and sheet[136]["TerritoryIntendedUse"]==0
    labels=rows("PlaceName",["Name"],{sheet[k]["PlaceName"] for k in TERRITORIES})
    assert rows("EObjName",["Singular"],{2002736})[2002736]["Singular"]=="門牌"
    header=SCHEMA/"HousingLandSet.json"
    hints={f["name"]:f["original_index"] for f in json.loads(header.read_bytes())["fields"]}
    columns=[f"LandSet[{i}].{field}" for i in range(60) for field in ("PlacardId","PlotSize","InitialPrice")]
    data=rows("HousingLandSet",columns)
    old=json.loads((HOUSING/"estate-services/catalog.json").read_bytes())["plots"]
    assert len(old)==300 and len({p["placard"] for p in old})==300
    for p in old:
        group,slot=p["group"],p["slot"]
        field=f"LandSet[{slot}]."
        assert hints[field+"PlacardId"]==120+slot
        assert [data[group][field+k] for k in ("PlacardId","PlotSize","InitialPrice")]==[
            p["placard"],p["size"],p["initialPrice"]]
    result=[]
    plans={}
    uri=(ASSETS/"index/assets.sqlite").resolve().as_uri()+"?mode=ro&immutable=1"
    db=sqlite3.connect(uri,uri=True)
    try:
        for zone,name in TERRITORIES.items():
            source=sheet[zone]
            assert labels[source["PlaceName"]]["Name"]==name
            game_path="bg/"+(Path(source["Bg"]).parent/"planmap.lgb").as_posix()
            (rawfile,),=db.execute("SELECT raw FROM assets WHERE kind='lgb' AND game_path=?",(game_path,))
            file=(ASSETS/rawfile).resolve()
            assert (ASSETS/"raw/lgb").resolve() in file.parents and file.stat().st_size<500000
            raw=file.read_bytes()
            instances=signs(raw)
            found=[p for p in old if p["placard"] in instances]
            group,={p["group"] for p in found}
            assert len(found)==60 and {p["slot"] for p in found}==set(range(60))
            plans[zone]=dict(name=name,group=group,path=game_path,local=rawfile,sha256=sha256(raw).hexdigest(),
                             questRequired=QUESTS.get(zone),instances=instances)
            for p in found:
                result.append([group,p["slot"],zone,p["placard"],["small","medium","large"][p["size"]],QUESTS.get(zone)])
    finally:db.close()
    assert len({tuple(r[:2]) for r in result})==300
    return sorted(result),plans


def patch(records):
    diff=[]
    for name,body in [("personal_purchase.py",(HERE/"personal_purchase.py").read_text(encoding="utf8")),
                      ("personal_plots.json",json.dumps(records,separators=(",",":")))]:
        lines=body.rstrip().splitlines()
        diff.extend([f"diff --git a/{name} b/{name}","new file mode 100644","--- /dev/null","+++ b/"+name,
                     f"@@ -0,0 +1,{len(lines)} @@",*["+"+s for s in lines]])
    (HERE/"prerequisites.patch").write_text("\n".join(diff)+"\n",encoding="utf8",newline="\n")


def replay(records):
    from combined_estate import EstateWorld
    from estate_lottery import Lottery,Round,Standing
    from personal_purchase import Character,Offer,PersonalSales,qualified,private_room

    labels=Counter()
    def check(k,v):
        assert v,k
        labels[k]+=1
    full=frozenset(QUESTS.values())
    person=Character("A",((1,18),(8,50)),1,9,full)
    check("off",qualified("A",person) is None)
    for company in range(1,4):
        for job in range(1,43):
            for level in (49,50,51):
                for rank in (8,9,10):
                    case=replace(person,company=company,levels=((job,level),),rank=rank)
                    expected=rank>=9 and level>=50
                    check("jobRank",qualified("A",case,enabled=True) is expected)
                    check("privateRoom",private_room("A",case,100,100,enabled=True,room_authorized=True) is expected)
    for case in [replace(person,rank=v) for v in (True,0,20,None)]+[
            replace(person,company=0),replace(person,company=True),replace(person,levels=()),
            replace(person,levels=((10,49),(10,50))),replace(person,levels=((43,50),)),
            replace(person,levels=((True,50),)),replace(person,levels=((10,101),))]:
        check("unverified",qualified("A",case,enabled=True) is None)
    check("off",private_room("A",person,100,100,room_authorized=True) is None)
    check("noRoomRights",private_room("A",person,100,100,enabled=True) is None)
    check("noRoomFunds",private_room("A",person,100,99,enabled=True,room_authorized=True) is False)
    check("noRoomQuote",private_room("A",person,None,100,enabled=True,room_authorized=True) is None)

    def fixture(row,mode="lottery",balance=413,use="either"):
        g,s,zone,board,size,_=row
        plot=(2,g,s)
        wallets={"A":balance}
        draw=Lottery({1:Round(plot,413,use,100,200,300)},wallets,999999999,{plot},enabled=True)
        world=EstateWorld(draw,{plot:size},{plot:mode},wallets,{},None,None,None,None,enabled=True)
        return world,Offer("A",plot,zone,board,413,1 if mode=="lottery" else None,True)

    def snapshot(w):
        draw=w.lottery
        return (dict(draw.purse),dict(draw.pending),dict(draw.bids),dict(draw.owners),
                set(draw.vacant),list(w.service.estates))

    def refuse(world,name,call):
        before=snapshot(world)
        try:call()
        except ValueError:
            check(name,snapshot(world)==before)
            return
        raise AssertionError("unexpected acceptance "+name)

    for row in records:
        world,offer=fixture(row)
        api=PersonalSales(world)
        def enter(c=person,o=offer):
            return api.enter("A",c,o,1,100)
        refuse(world,"default",enter)
        api.enabled=True
        for invalid in [replace(offer,approved=False),replace(offer,actor="B"),replace(offer,territory=136),
                        replace(offer,price=414),replace(offer,round_id=True),replace(offer,placard=row[3]+1),
                        replace(offer,plot=(1,row[0],row[1])),replace(offer,plot=(2,row[0],True))]:
            refuse(world,"offerMismatch",lambda:enter(o=invalid))
        for bad in [replace(person,actor="B"),replace(person,rank=8),replace(person,levels=((8,49),))]:
            refuse(world,"eligibility",lambda:enter(bad))
        if row[5] is not None:
            wrong=replace(person,completed=full-{row[5]})
            refuse(world,"wrongStory",lambda:enter(wrong))
            current=replace(person,completed=frozenset([row[5]]))
        else:
            current=replace(person,completed=frozenset())
        check("entered",enter(current)==1 and world.lottery.purse["A"]==0)
        refuse(world,"duplicate",enter)
        world.lottery.publish(1,1,200)
        refuse(world,"currentRank",lambda:api.claim("A",replace(current,rank=8),offer,200))
        refuse(world,"priceChanged",lambda:api.claim("A",current,replace(offer,price=400),200))
        if row[5] is not None:
            refuse(world,"claimWithoutStory",lambda:api.claim("A",wrong,offer,200))
        check("claimed",api.claim("A",current,offer,200)==("personal","A") and world.lottery.purse["A"]==0)
        refuse(world,"doubleClaim",lambda:api.claim("A",current,offer,200))
        w,o=fixture(row,"direct")
        a=PersonalSales(w,enabled=True)
        if row[5] is not None:
            refuse(w,"directWithoutStory",lambda:a.direct("A",wrong,o))
        check("direct",a.direct("A",current,o)==("personal","A") and w.lottery.purse["A"]==0)
        refuse(w,"doubleDirect",lambda:a.direct("A",current,o))
    w,o=fixture(records[0],balance=412)
    api=PersonalSales(w,enabled=True)
    refuse(w,"funds",lambda:api.enter("A",person,o,1,100))
    w,o=fixture(records[0])
    api=PersonalSales(w,enabled=True)
    w.enter(1,o.plot,"A","guild",Standing(True,"guild",4,-31*86400,True),1,100)
    w.lottery.publish(1,1,200)
    refuse(w,"guildReceipt",lambda:api.claim("A",person,o,200))
    w,o=fixture(records[0],use="guild")
    api=PersonalSales(w,enabled=True)
    refuse(w,"guildOnly",lambda:api.enter("A",person,o,1,100))
    return labels


def main():
    evidence=source_text()
    records,plans=plots()
    patch(records)
    with TemporaryDirectory(dir=HERE) as tmp:
        for filename in LAYERS:
            for args in (["--check"],[]):
                subprocess.run(["git","apply","--no-index",*args,str(HOUSING/filename)],cwd=tmp,
                               env=dict(os.environ,GIT_CEILING_DIRECTORIES=str(HERE)),check=True)
        sys.path.insert(0,tmp)
        tests=replay(records)
    evidence.update(registered=False,live=False,order=LAYERS,districts=plans,boardCount=len(records),
                    checks=tests,total=sum(tests.values()),syntheticQuote=413)
    (HERE/"verified.json").write_text(json.dumps(evidence,ensure_ascii=False,indent=1)+"\n",encoding="utf8",newline="\n")
    print(len(records),sum(tests.values()),dict(tests))


if __name__=="__main__":
    main()
