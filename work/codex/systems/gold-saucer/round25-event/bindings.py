"""Read only the TC event layers, item limits, machine prize labels and exchange prompts."""
from base64 import b64decode
import gzip
from hashlib import sha256
import json
import math
from pathlib import Path
import struct
import sys

HERE=Path(__file__).resolve().parent
WORK=HERE.parents[2]
sys.path.insert(0,str(WORK/"hw-base/multi-talk-placements"))
import collect as local
from native import rows,SCHEMA
from exdio import Exh,load_page

OBJECTS={2004804:2359297,2005036:2359298,2005035:2359299,2005029:2359300}
PLACES={2359297:[5038690,5572104],2359298:[5460148,5646183],
        2359299:[5460142,5646182],2359300:[5460149,5646184]}
AWARDS={2359297:{"1分～2分":20,"3分～4分":30,"5分以上":50},
        2359298:{"大球":10,"小球":25},2359299:{"打得好":10,"打得漂亮":15,"全力一擊":25},
        2359300:{"打得好":10,"打得漂亮":15,"全力一擊":25}}


def text_check(sheet,ids,columns):
    h=Exh(sheet)
    assert sha256(h.raw).hexdigest()==local.read(SCHEMA/f"{sheet}.json")["header_sha256"]
    native={}
    for page,_ in h.pages:
        for key,off,_,_,body in load_page(sheet,page)[3]:
            if key not in ids:continue
            raw=[]
            for n in columns:
                code,offset=h.cols[n]
                assert code==0
                start=h.dsz+struct.unpack_from(">I",body,offset)[0]
                raw.append(body[start:body.index(0,start)])
            native[key]=(off,raw)
    locations={}
    with gzip.open(SCHEMA.parent/"data/rows"/(sheet.lower()+"_tc.jsonl.gz"),"rt",encoding="utf8") as f:
        for line,s in enumerate(f,1):
            entry=json.loads(s)
            key=entry["row_id"]
            if key not in ids:continue
            values=[entry["values"][n] for n in columns]
            compare=[b64decode(v["raw_base64"],validate=True) if type(v)==dict else v.encode("utf8") for v in values]
            assert native[key]==(entry["page_row_offset"],compare)
            locations[key]=[line,native[key][0]]
    assert set(locations)==set(ids)
    return locations


def placements():
    result=[]
    hashes={}
    def load(path):
        data,_=local.archives.read(path)
        hashes[path]=sha256(data).hexdigest()
        return data
    bg=rows("TerritoryType",["Bg"],{144})[144]["Bg"]
    assert bg=="ffxiv/wil_w1/evt/w1eb/level/w1eb"
    lvb=load("bg/"+bg+".lvb")
    u32=local.u32
    header=20+u32(lvb,32)
    first=header+u32(lvb,header)
    sets={u32(lvb,first+28*i+4):u32(lvb,first+28*i+16) for i in range(u32(lvb,header+4))}
    table=20+u32(lvb,40)
    files=[local.cstr(lvb,table+u32(lvb,table+4*i)) for i in range(u32(lvb,44))]
    for stem,target,ids in [("planmap",45,set(OBJECTS)),("planevent",8,{1011038})]:
        key="bg/"+bg.rsplit("/",1)[0]+"/"+stem+".lgb"
        assert key in files
        data=load(key)
        group,=local.parse(data,objects=True)["groups"]
        for layer in group["layers"]:
            for obj in layer.get("objects",[]):
                pos=obj["at"]
                if obj["type"]!=target or u32(data,pos+48) not in ids:continue
                base=layer["at"]
                ref=base+u32(data,base+20)
                assert struct.unpack_from("<4I",data,ref)==(1,12,1,97642) and sets[97642]==144
                assert (u32(data,pos),u32(data,pos+4))==(target,obj["id"])
                result.append(dict(file=stem,offset=pos,layer=layer["id"],include=97642,
                                   instance=obj["id"],kind=target,object=u32(data,pos+48),
                                   xyz=struct.unpack_from("<3f",data,pos+12)))
    assert len(result)==9
    levels=rows("Level",["Object","Type","Territory","X","Y","Z"],{p["instance"] for p in result})
    assert set(levels)=={5038690,5580999}
    for p in result:
        i=p["instance"]
        if i in levels:
            r=levels[i]
            assert (r["Object"],r["Type"],r["Territory"])==(p["object"],p["kind"],144)
            assert math.dist(p["xyz"],[r[a] for a in "XYZ"])<0.001
    assert [p["instance"] for p in result if p["object"]==1011038]==[5580999]
    return result,hashes


def collect():
    points,digests=placements()
    items=rows("Item",["Name","StackSize"],{1,29})
    assert items=={1:dict(Name="Gil",StackSize=999999999),29:dict(Name="金碟幣",StackSize=9999999)}
    assert rows("ENpcResident",["Singular"],{1011038})[1011038]["Singular"]=="金碟幣兌換員"
    how=rows("HowToPage",["Text[0]"],{1941})[1941]["Text[0]"]
    assert "1金碟幣比10Gil" in how and "不到500時，可以使用Gil兌換至500" in how and "達到500或以上時，無法使用Gil兌換" in how
    add=rows("Addon",["Text"],{9320,9321,9506,9987,9988,9989,9990})
    assert "已繳交的金碟幣不會予以返還" in add[9320]["Text"] and "需要金碟幣" in add[9321]["Text"]
    assert "金碟幣無法兌換成Gil" in add[9506]["Text"]
    objects=rows("EObj",["Data","Target"],set(OBJECTS))
    machine=rows("GoldSaucerArcadeMachine",["Unknown20","Unknown21"],set(PLACES))
    labels={2359297:9987,2359298:9990,2359299:9989,2359300:9988}
    out={}
    for obj,id_ in OBJECTS.items():
        assert objects[obj]==dict(Data=id_,Target=True)
        assert sorted(p["instance"] for p in points if p["object"]==obj)==PLACES[id_]
        name=machine[id_]["Unknown20"]
        assert name==add[labels[id_]]["Text"]
        info=machine[id_]["Unknown21"].split("\x02\x10\x01\x03")
        assert info[info.index("獎勵")+1:]==[f"{key}：{n}金碟幣" for key,n in AWARDS[id_].items()]
        out[id_]=dict(name=name,object=obj,placements=PLACES[id_])
    catalog=dict(rate=10,exchangeLimit=500,maxGil=items[1]["StackSize"],maxMgp=items[29]["StackSize"],machines=out)
    r10={"GoldSaucerArcadeMachine":text_check("GoldSaucerArcadeMachine",set(PLACES),[39,40]),
         "HowToPage":text_check("HowToPage",{1941},[4]),"Addon":text_check("Addon",set(add),[0])}
    return dict(catalog=catalog,awards=AWARDS,points=points,digests=digests,linesAndOffsets=r10,
                registered=False,live=False,observedPrice=False)
