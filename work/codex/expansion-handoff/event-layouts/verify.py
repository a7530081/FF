"""Join unique quest IDs and reverse-index object placement candidates without running the game."""
from collections import Counter
from pathlib import Path
import sys,json,hashlib
if not __debug__:raise RuntimeError("assertions required")
here=Path(__file__).resolve().parent
h=here.parent
w=h.parent
sys.path.insert(0,str(h/'duty-batch'))
import verify as b
read=b.read
a=b.module(h/'quest-reward-quality-audit')
q={k:v[1] for k,v in a.proposals().items()}

sys.path.insert(0,str(w/"systems/solo-round2"))
from native import rows as native_rows
from collections import defaultdict
import math,struct,zlib,csv,zipfile
root=w.parents[1].parent/"FINAL FANTASY XIV TC/素材提取"
g=read(h/"object-coverage/verified.json")["unresolved"]
u=b.module(h/"short-main").u
selected=[(int(n),a) for n,rows in g.items() for a in rows if a["tag"]=="object"]
assert len(selected)==62
zones={v["Territory"] for _,row in selected for i,v in row["locations"] if v}
zones.update({1024,1207})
byzip=defaultdict(dict)
for zone,r in u.native("TerritoryType",zones).items():
    bg=r["Column1"]
    ex,group=bg.split("/")[:2]
    assert ex in ("ex1","ex2","ex3","ex4","ex5") and group[:2].isdigit()
    path="bg/"+bg.rsplit("/",1)[0]+"/planevent.lgb"
    key=f"{zlib.crc32(path.lower().encode())^0xffffffff:08x}"
    byzip[root/ex/("020"+ex[-1]+group[:2])][key]=(zone,path)
def extract(data):
    def word(p):return struct.unpack_from("<I",data,p)[0]
    if not (data[:4]==b"LGB1" and data[12:16]==b"LGP1" and word(4)==len(data) and word(8)==1):return None
    start=20+word(28)
    out=defaultdict(list)
    assert start+word(32)*4<=len(data)
    for i in range(word(32)):
        layer=start+word(start+i*4)
        base=layer+word(layer+8)
        assert base+word(layer+12)*4<=len(data)
        for j in range(word(layer+12)):
            p=base+word(base+4*j)
            if word(p)!=45:continue
            pos=struct.unpack_from("<3f",data,p+12)
            assert all(math.isfinite(v) for v in pos)
            out[word(p+48)].append(dict(instance=word(p+4),pos=pos,offset=p,layer=word(layer)))
    return out
sources={}
results={}
for file,keys in byzip.items():
    with file.with_suffix(".csv").open(encoding="utf-8-sig") as f:
        matches=[r for r in csv.DictReader(f) if r["hash"] in keys and r["status"]=="ok"]
    assert len(matches)==len(set(m["hash"] for m in matches))
    with zipfile.ZipFile(file.with_suffix(".zip")) as archive:
        for m in matches:
            key=m["hash"]
            zone,path=keys[key]
            info=archive.getinfo(m["archive_file"])
            assert info.file_size==int(m["bytes"])<16000000
            data=archive.read(info)
            sources[zone]=dict(archive=file.name,path=path,key=key,sha256=hashlib.sha256(data).hexdigest())
            results[zone]=extract(data)
rows=[]
transfer_data=u.native("Quest",{69932,70835})
short=b.module(h/"short-main")
callbacks={entry[0]:entry[5]["IsAcceptEvent"] for entry in short.sources([69932,70835])}
for n,row in selected:
    seq=row["stage"]
    s,=[s for s in q[n]["steps"] if s["seq"]==seq]
    assert s["type"]=="unresolved" and not q[n]["enabled"]
    candidates=sorted({v["Territory"] for i,v in row["locations"] if v})
    for target in s["targetEobj"]:
        oid=target["eobjId"]
        slots=[i for i,v in row["listeners"] if v==oid]
        found=[dict(zone=z,**v) for z in candidates for v in (results.get(z) or {}).get(oid,[])]
        transfer=None
        if (n,seq) in ((69932,2),(70835,2)):
            assert not found
            src,=q[n]["steps"][1]["targetEobj"]
            assert src["eobjId"]==oid and src["territoryId"] not in candidates
            zone=src["territoryId"]
            v,=results[zone][oid]
            assert v["instance"]==src["levelRow"]
            slot,=[i for i,a in row["listeners"] if a==5020000]
            tab=u.params(transfer_data[n],"QuestParams",50,"ScriptArg")
            assert tab["EOBJECT0"]==oid and [tab["TERRITORYTYPE0"]]==candidates
            pc=146 if n==69932 else 44
            ev=callbacks[n]
            assert [ev[i][3] for i in (pc-3,pc,pc+6,pc+8)]==["SEQ_2","BASE_ID_TERRITORY_TYPE","GetCurrentTerritoryType","TERRITORYTYPE0"]
            transfer=dict(source=zone,slot=slot,pc=pc,destination=candidates[0])
            found=[dict(zone=zone,**v)]
        status="transfer" if transfer else "missing" if not found else "multiple" if len(found)>1 else "confirmed" if target["levelRow"]==found[0]["instance"] else "conflict" if target["levelRow"] else "candidate"
        rows.append(dict(transfer=transfer,quest=n,stage=seq,id=oid,slots=slots,level=target["levelRow"],zones=candidates,found=found,status=status))
counts=Counter(x["status"] for x in rows)
assert counts==dict(candidate=59,confirmed=49,transfer=2) and len(sources)==len(zones)
print(len(sources),len(zones),counts,sorted(zones-set(sources)))
report=["# 未解段的事件物件","","|任務|段|物件|監聽列|區域／實例|核對|","|---|---|---|---|---|---|"]
for x in rows:
    ids="、".join(str(a["zone"])+"/"+str(a["instance"]) for a in x["found"])
    report.append("|"+"|".join(map(str,[x["quest"],x["stage"],x["id"],x["slots"],ids or "OPEN",x["status"]]))+"|")
(here/"objects.md").write_text("\n".join(report)+"\n",encoding="utf8",newline="\n")
(here/"verified.json").write_text(json.dumps(dict(sources=sources,counts=counts,rows=rows,live=False,registered=False),indent=1)+"\n",encoding="utf8",newline="\n")
