"""Check local layout types and exact SGB/LGB table entries. No source program is executed."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import struct

HERE=Path(__file__).resolve().parent
CODEX=HERE.parents[1]
ROOT=CODEX.parents[1]
ASSETS=ROOT.parent/"nj4h96"
LUMINA=ROOT/"work/engine_route/Lumina-master/src/Lumina/Data/Parsing/Layer"
COUNTS={88:6,243:1,652:1,746:9,790:6}


def read(path):
    return json.loads(path.read_bytes())


def source(path,folder):
    file=(ASSETS/path).resolve()
    assert (ASSETS/folder).resolve() in file.parents and 0<file.stat().st_size<4_000_000
    return file.read_bytes()


def definitions():
    enum=LUMINA/"LayerEnums.cs"
    reader=LUMINA/"LayerCommon.cs"
    legacy=ROOT/"tools/scene_bridge/lgb_probe.py"
    extracted=ASSETS/"batch_scene.py"
    symbols={}
    # TargetType also declares SharedGroup with another value. Read only LayerEntryType.
    lines=enum.read_text(encoding="utf-8-sig").splitlines()
    start,=[j for j,line in enumerate(lines) if line.strip()=="public enum LayerEntryType"]
    assert lines[start+1].strip()=="{"
    for i,line in enumerate(lines[start+2:],start+3):
        if line.strip()=="}":
            break
        m=re.fullmatch(r"\s*(\w+)\s*=\s*0x([a-fA-F0-9]+),?\s*",line)
        if m and m[1] in ("BattleNPC","SharedGroup","TargetMarker","ChairMarker","ClickableRange","PrefetchRange"):
            symbols[m[1]]=dict(line=i,code=int(m[2],16))
    assert {k:v["code"] for k,v in symbols.items()}==dict(BattleNPC=9,SharedGroup=6,TargetMarker=68,
            ChairMarker=69,ClickableRange=70,PrefetchRange=71)
    data=reader.read_text(encoding="utf-8-sig")
    assert "case LayerEntryType.BattleNPC:" in data and "case LayerEntryType.ClickableRange:" not in data
    assert "public struct ClickableRangeInstanceObject" in data
    # Historical probe disagrees with both its neighbors and the local enum. Never use its table for classification.
    assert '0x46: "PrefetchRange"' in legacy.read_text(encoding="utf8")
    block=extracted.read_text(encoding="utf8").split("TYPES = {",1)[1].split("}",1)[0]
    assert "9:'BattleNPC'" in block and "68:'TargetMarker'" in block and "71:'PrefetchRange'" in block
    assert not re.search(r"\b70\s*:",block)
    return dict(symbols=symbols,legacyProbe46="PrefetchRange",readerDecodesClickableBody=False,
                hashes={path.name:sha256(path.read_bytes()).hexdigest() for path in [enum,reader,legacy,extracted]})


def ints(buf,pos,count=1):
    assert 0<=pos<=len(buf)-count*4
    return struct.unpack_from("<"+str(count)+"i",buf,pos)


def at(buf,table,index):
    offset=table+ints(buf,table+4*index)[0]
    assert 0<=offset<len(buf)
    return offset


def entries(buf,doc,sgb):
    """Follow area-specific layer and instance offset tables. Do not search raw type/id pairs."""
    magic,chunk=(b"SGB1",b"SCN1") if sgb else (b"LGB1",b"LGP1")
    assert buf[:4]==magic
    cursor=next(o for o in (12,32) if buf[o:o+4]==chunk)+8
    if sgb:
        start,count=ints(buf,cursor,2)
        assert count==len(doc["groups"])
        groups=[cursor+start+i*16 for i in range(count)]
    else:
        assert len(doc["groups"])==1
        groups=[cursor]
    for gi,group in enumerate(doc["groups"]):
        header=groups[gi]
        off,nlayers=ints(buf,header+8,2)
        assert nlayers==len(group["layers"])
        for li,layer in enumerate(group["layers"]):
            addr=at(buf,header+off,li)
            lid,_,start,count=ints(buf,addr,4)
            assert lid==layer["id"] and count==len(layer["instances"])
            for i,x in enumerate(layer["instances"]):
                pos=at(buf,addr+start,i)
                kind,instance=ints(buf,pos,2)
                assert instance==x["id"]
                if sgb:
                    assert (kind==70)==(x["type"]==70) and kind!=9
                else:
                    assert (kind==6)==(x["type"]=="SharedGroup")
                if kind not in (6,70):
                    continue
                if kind==6:
                    string=pos+ints(buf,pos+48)[0]
                    assert 0<=string<len(buf)
                    assert buf[string:buf.index(b"\0",string)].decode("utf8")==x["asset"]
                if kind==70:
                    vector=struct.unpack_from("<9f",buf,pos+12)
                    assert all(abs(a-b)<0.000011 for a,b in zip(vector,x["pos"]+x["rot"]+x["scale"],strict=True))
                yield kind,dict(offset=pos,layer=layer["name"],layerId=lid,id=instance,groupIndex=gi,
                                layerIndex=li,entryIndex=i),x


def main():
    prior=read(HERE.parent/"duty-shared-groups/verified.json")
    routes=read(CODEX/"reference/r10-duty-settings/verified.json")["rows"]
    formats=definitions()
    files={key:d for key,d in prior["files"].items() if d["types"].get("70")}
    assert len(files)==10 and prior["typeCounts"]["70"]==10
    seen={}
    for name,d in files.items():
        raw=source(d["local"],"raw/sgb")
        assert sha256(raw).hexdigest()==d["sha256"]
        doc=json.loads(source(d["decoded"],"scenes/sgb"))
        assert doc["source"]==name
        record,=[item for code,item,x in entries(raw,doc,True) if code==70]
        body=record["offset"]+48
        seen[name]=dict(raw=d["local"],sha256=d["sha256"],record=record,
                        typeCode=ints(raw,record["offset"])[0],payloadPrefix=raw[body:body+16].hex(),
                        peers={k:v for k,v in d["types"].items() if k!="70"})
    duty={}
    usage=Counter()
    for r in routes:
        c=r["cfc"]
        if c not in COUNTS:continue
        src=r["layout"]
        decoded=source(src["local"],"scenes/lgb")
        assert sha256(decoded).hexdigest()==src["sha256"]
        doc=json.loads(decoded)
        assert doc["source"]==src["source"]
        path=Path("raw/lgb")/Path(src["local"]).relative_to("scenes/lgb").with_suffix(".lgb")
        raw=source(path,"raw/lgb")
        refs=[]
        for kind,record,x in entries(raw,doc,False):
            if kind!=6 or x["asset"] not in files:continue
            refs.append(dict(**record,asset=x["asset"]))
            usage[x["asset"]]+=1
        assert len(refs)==COUNTS[c]
        assert len({ref["asset"] for ref in refs})==prior["byDuty"][str(c)]["unknown70"]
        duty[c]=dict(raw=path.as_posix(),sha256=sha256(raw).hexdigest(),source=src["source"],references=refs)
    assert set(duty)==set(COUNTS) and set(usage)==set(seen) and sum(usage.values())==23
    result=dict(live=False,registered=False,directEnemies=0,localFormat=fmt_name(formats),
                references=sum(usage.values()),instances=len(seen),definitions=formats,files=seen,duties=duty)
    (HERE/"verified.json").write_text(json.dumps(result,ensure_ascii=False,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result["localFormat"],result["instances"],result["references"],result["directEnemies"])


def fmt_name(formats):
    name,=[k for k,v in formats["symbols"].items() if v["code"]==70]
    return name


if __name__=="__main__":
    main()
