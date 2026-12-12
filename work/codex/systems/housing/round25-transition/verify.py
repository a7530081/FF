"""Validate local TC construction evidence and replay on a fresh, unregistered patch stack."""
from collections import Counter
from dataclasses import replace
from hashlib import sha256
import gzip
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
H=HERE.parent
prior=runpy.run_path(str(H/"round25-prices/verify.py"))
from native import Exh,load_page,read_col,rows,SCHEMA

LAYERS=prior["LAYERS"]+["round25-transition/construction.patch"]
SIZES=("small","medium","large")


def corroborate(sheet,suffix,native,fields):
    schema=json.loads((SCHEMA/(sheet+".json")).read_bytes())
    assert sha256(Exh(sheet).raw).hexdigest()==schema["header_sha256"]
    columns={r["name"]:r["original_index"] for r in schema["fields"]}
    path=SCHEMA.parent/"data/rows"/(sheet.lower()+suffix+".jsonl.gz")
    lines={}
    with gzip.open(path,"rt",encoding="utf8") as f:
        for line,text in enumerate(f,1):
            entry=json.loads(text)
            k=entry["row_id"]
            if k not in native:continue
            assert k not in lines
            for name in fields:
                assert entry["values"][columns[name]]==native[k][name],(sheet,k,name)
            lines[k]=line
    assert set(lines)==set(native)
    return dict(file=path.name,fields=fields,lines=lines)


def collect():
    source="custom/001/ComDefHousingOfficer_00136"
    h=Exh(source)
    officer={k:read_col(h,b,1) for p,_ in h.pages for k,_,_,_,b in load_page(source,p)[3]}
    clues={42:["購入「土地」"],43:["大、中、小"],44:["土地的面積大小相吻合"],
           67:["需要「房產證書」"],68:["面積和住宅區所在地"],69:["土地面積、住宅區所在地","無法建造房屋"],
           70:["持有房產證書","購入的土地","建造房屋"]}
    for k,terms in clues.items():assert all(term in officer[k] for term in terms)
    addon=rows("Addon",["Text"],{6312,6313,6314})
    assert "HousingPreset" in addon[6312]["Text"] and "返還房產證書" in addon[6313]["Text"]
    assert "沒有房產證書" in addon[6314]["Text"]

    plots,plans=prior["plots"]()
    zones=set(plans)
    indoor=rows("HousingIndoorTerritory",["Unknown0"])
    territories=rows("TerritoryType",["TerritoryIntendedUse","PlaceName","PlaceNameZone"],zones|set(indoor))
    names=rows("PlaceName",["Name"],{v["PlaceName"] for v in territories.values()})
    def name(zone):
        return names[territories[zone]["PlaceName"]]["Name"]
    interiors={}
    unknown=[]
    for dest,r in indoor.items():
        size=r["Unknown0"]
        if size not in (0,1,2):continue
        if not name(dest):
            unknown.append(dest)
            continue
        assert territories[dest]["TerritoryIntendedUse"]==14
        zone,=[z for z in zones if territories[z]["PlaceNameZone"]==territories[dest]["PlaceNameZone"]]
        assert name(dest)==name(zone)+"私人"+("小屋","公館","別墅")[size]
        assert (zone,size) not in interiors
        interiors[zone,size]=dest
    assert sorted(unknown)==[1249,1250,1251] and len(interiors)==15

    fields=["Singular","PlaceName","HousingSize","ExteriorRoof","ExteriorWall","ExteriorWindow","ExteriorDoor"]
    presets={k:v for k,v in rows("HousingPreset",fields).items() if v["Singular"]}
    ids={k for k,v in rows("Item",["AdditionalData"]).items() if v["AdditionalData"] in presets}
    assert len(ids)==len(presets)==45
    items=rows("Item",["Name","AdditionalData","ItemUICategory","Description"],ids)
    assert {v["AdditionalData"] for v in items.values()}==set(presets)
    mapping=[]
    area_codes={}
    for k,v in items.items():
        preset=v["AdditionalData"]
        row=presets[preset]
        assert v["Name"]==row["Singular"]+"房產證書" and v["ItemUICategory"]==64
        assert all(row[f]>0 for f in fields[3:])
        desc="".join(v["Description"].split())
        zone,=[z for z in zones if "僅在"+name(z)+"有效" in desc]
        size=row["HousingSize"]
        grade="小中大"[size]
        assert "建築尺寸："+grade in desc and grade+"型住宅" in desc
        assert area_codes.setdefault(zone,row["PlaceName"])==row["PlaceName"]
        mapping.append([k,preset,zone,SIZES[size],interiors[zone,size]])
    assert len(set(area_codes.values()))==5
    assert Counter((m[2],m[3]) for m in mapping)=={(z,s):3 for z in zones for s in SIZES}
    r10=[corroborate("HousingPreset","_tc",presets,fields),
         corroborate("HousingIndoorTerritory","",indoor,["Unknown0"]),
         corroborate("Item","_tc",items,["Name","AdditionalData","ItemUICategory"])]
    return plots,sorted(mapping),dict(source=source,rows=sorted(clues),addon=sorted(addon),
                districts={z:[interiors[z,i] for i in range(3)] for z in sorted(zones)},
                presetPlaceName=area_codes,unnamedOpen=sorted(unknown),r10=r10)


def patch(mapping):
    diff=[]
    for file,body in [("construction.py",(HERE/"construction.py").read_text(encoding="utf8")),
                      ("permit_map.json",json.dumps(mapping,separators=(",",":")))]:
        lines=body.rstrip().splitlines()
        diff.extend([f"diff --git a/{file} b/{file}","new file mode 100644","--- /dev/null","+++ b/"+file,
                     f"@@ -0,0 +1,{len(lines)} @@",*["+"+s for s in lines]])
    (HERE/"construction.patch").write_text("\n".join(diff)+"\n",encoding="utf8",newline="\n")


def replay(plots,mapping):
    from construction import ConstructionWorld,Site,Design,compatible
    from estate_lottery import Lottery,Round
    from personal_purchase import Character,Offer,PersonalSales,_catalogue

    counts=Counter()
    def check(k,v):
        assert v,k
        counts[k]+=1

    assert _catalogue()=={(g,s):(zone,board,size,req) for g,s,zone,board,size,req in plots}
    for g,s,zone,board,size,_ in plots:
        for item,preset,district,grade,interior in mapping:
            match=compatible((2,g,s),item,enabled=True)
            if size==grade and zone==district:
                check("match",match==Design(item,preset,district,grade,interior))
            else:
                check("wrongDistrictOrSize",match is None)
    assert counts["match"]==900 and counts["wrongDistrictOrSize"]==12600
    person=Character("A",((8,50),),1,9,frozenset({68005,67783}))
    pos=(0,0,0,0)
    for item,preset,zone,size,interior in mapping:
        g,s,_,board,_,_=next(r for r in plots if r[2]==zone and r[4]==size)
        plot=(2,g,s)
        check("queryOff",compatible(plot,item) is None)
        for mode in ("direct","lottery"):
            funds={"A":413}
            bag={item:2,6686:1,6601:1}
            lottery=Lottery({1:Round(plot,413,"personal",100,200,300)},funds,999999999,{plot},enabled=True)
            world=ConstructionWorld(lottery,{plot:size},{plot:mode},funds,{"A":bag},None,
                    {"inside":{6601},"yard":{6686}},lambda p,a,x:p==plot and x==pos,
                    lambda a,x:(a,x) in [("inside",6601),("yard",6686)],enabled=True)
            offer=Offer("A",plot,zone,board,413,1 if mode=="lottery" else None,True)
            sales=PersonalSales(world,enabled=True)
            if mode=="direct":
                title=sales.direct("A",person,offer)
            else:
                sales.enter("A",person,offer,1,100)
                lottery.publish(1,1,200)
                title=sales.claim("A",person,offer,200)
            check(mode,title==("personal","A") and funds["A"]==0 and not world.buildings)
            yard=Site("A",plot,board,zone,True)
            inside=replace(yard,territory=interior)
            def snapshot():
                return (dict(funds),dict(bag),dict(world.positions),dict(world.buildings),
                        set(world.used_tokens),dict(world.service.estates[plot].furnishings),
                        {k:dict(v) for k,v in world.service.storage.items()})
            def refuse(label,fn,*args,**kwargs):
                before=snapshot()
                try:fn(*args,**kwargs)
                except ValueError:
                    check(label,snapshot()==before)
                    return
                raise AssertionError("unexpected acceptance "+label)
            def build(actor="A",proof=yard,it=item,design=preset,ok=True):
                return world.build(actor,plot,it,design,site=proof,approved=ok)
            def go(area,proof=None,actor="A"):
                return world.travel(actor,plot,area,site=proof)
            refuse("defaultOff",go,"yard",yard)
            world.construction_enabled=True
            refuse("outside",build)
            refuse("unconfirmed",go,"yard")
            refuse("wrongOwner",go,"yard",replace(yard,actor="B"),"B")
            check("arrived",go("yard",yard)=="yard")
            refuse("beforeBuild",go,"inside",inside)
            refuse("beforeBuild",world.place,"A",plot,"x",6686,pos)
            refuse("beforeBuild",world.deposit,"A",plot,"x")
            refuse("beforeBuild",world.withdraw,"A",plot,"x")
            for bad in [None,replace(yard,actor="B"),replace(yard,plot=(1,g,s)),
                        replace(yard,plot=(2,g,True)),replace(yard,placard=board+1),
                        replace(yard,confirmed=1),inside]:
                refuse("badSite",build,proof=bad)
            refuse("cancelled",build,ok=False)
            refuse("wrongOwner",build,"B",replace(yard,actor="B"))
            refuse("mismatch",build,design=preset+1)
            refuse("mismatch",build,it=True)
            for other in [next(m for m in mapping if m[2]!=zone and m[3]==size),
                          next(m for m in mapping if m[2]==zone and m[3]!=size)]:
                bag[other[0]]=1
                refuse("mismatch",build,it=other[0],design=other[1])
                del bag[other[0]]
            for v in (0,-1,True,None):
                bag[item]=v
                refuse("noPermit",build)
            bag[item]=2
            lottery.owners.pop(plot)
            refuse("missingTitle",build)
            lottery.owners[plot]=title
            check("built",build()==Design(item,preset,zone,size,interior) and bag[item]==1)
            refuse("duplicate",build)
            refuse("wrongInterior",go,"inside",yard)
            refuse("wrongInterior",go,"inside",replace(inside,territory=1249))
            refuse("wrongInterior",go,"inside",replace(inside,territory=interior+1))
            for area,obj in (("yard",6686),("inside",6601)):
                if area=="inside":
                    check("interior",go(area,inside)==area)
                world.place("A",plot,area,obj,pos)
                world.deposit("A",plot,area)
                check("stored",bag[obj]==0 and world.service.storage[plot,area][area]==obj)
                world.withdraw("A",plot,area)
                check("withdrawn",bag[obj]==1 and not world.service.storage[plot,area])
            refuse("wrongReturn",go,"yard",inside)
            check("return",go("yard",yard)=="yard" and go("outside",yard)=="outside")
            check("conserved",not world.positions and funds["A"]==0 and bag[item]==1
                  and world.buildings[plot][2].item==item and len(world.buildings)==1)
    return counts


def main():
    plots,mapping,evidence=collect()
    patch(mapping)
    with TemporaryDirectory(dir=HERE) as tmp:
        for filename in LAYERS:
            for flags in (["--check"],[]):
                subprocess.run(["git","apply","--no-index",*flags,str(H/filename)],cwd=tmp,
                               env=dict(os.environ,GIT_CEILING_DIRECTORIES=str(HERE)),check=True)
        sys.path.insert(0,tmp)
        checks=replay(plots,mapping)
    evidence.update(registered=False,live=False,order=LAYERS,checks=checks,total=sum(checks.values()),
                    plots=len(plots),permits=len(mapping),syntheticLandQuote=413)
    (HERE/"verified.json").write_text(json.dumps(evidence,ensure_ascii=False,indent=1)+"\n",encoding="utf8",newline="\n")
    print(sum(checks.values()),dict(checks))


if __name__=="__main__":
    main()
