"""Check referenced TC shared-group files. Do not infer NPC spawns from layer names."""
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import json
import sqlite3
import struct

HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
ARCH=WORK.parents[1].parent/"nj4h96"
TYPE={"BG":1,"Light":3,"VFX":4,"SharedGroup":6,"Sound":7,"BattleNPC":9,"CollisionBox":57,"TargetMarker":68,70:70}


def fetch(path,folder):
    path=(ARCH/path).resolve()
    assert (ARCH/folder).resolve() in path.parents and path.stat().st_size<4_000_000
    return path.read_bytes()


def objects(document):
    for g in document["groups"]:
        for l in g["layers"]:
            for x in l["instances"]:
                yield l,x


def collect(db):
    sources=json.loads((WORK/"reference/r10-duty-settings/verified.json").read_bytes())["rows"]
    focus=[]
    edges=Counter()
    roots={}
    for r in sources:
        content=fetch(r["layout"]["local"],"scenes/lgb")
        assert sha256(content).hexdigest()==r["layout"]["sha256"]
        doc=json.loads(content)
        refs=[]
        for layer,x in objects(doc):
            assert x["type"] not in ("BattleNPC",9)
            if x["type"]!="SharedGroup":continue
            edges[x["asset"]]+=1
            refs.append(x["asset"])
            if "BNPC" in layer["name"].upper():
                focus.append(dict(cfc=r["cfc"],layer=layer["name"],id=x["id"],asset=x["asset"]))
        roots[r["cfc"]]=sorted(set(refs))
    assert len(roots)==73 and sum(edges.values())==984 and len(edges)==189
    assert Counter(r["cfc"] for r in focus)=={88:6,1008:2}
    names=sorted({r["asset"] for r in focus})
    assert len(names)==3
    seen={}
    depth=[]
    kinds=Counter()
    frontier=set(edges)
    while frontier:
        depth.append(len(frontier))
        children=set()
        for file in sorted(frontier):
            (j,b),=db.execute("SELECT s.json,a.raw FROM scenes s JOIN assets a ON a.game_path=s.game_path "
                             "WHERE s.game_path=? AND a.kind='sgb'",(file,))
            body=fetch(j,"scenes/sgb")
            raw=fetch(b,"raw/sgb")
            doc=json.loads(body)
            assert raw.startswith(b"SGB1") and doc["source"]==file
            kindsHere=Counter()
            sub=[]
            for layer,x in objects(doc):
                code=TYPE[x["type"]]
                assert code!=9
                # The pair can occur at multiple offsets. Check consistency only.
                assert struct.pack("<II",code,x["id"]) in raw
                key=str(x["type"])
                kindsHere[key]+=1
                kinds[key]+=1
                if code==6:
                    sub.append(x["asset"])
                    children.add(x["asset"])
            seen[file]=dict(sha256=sha256(raw).hexdigest(),local=b,decoded=j,types=kindsHere,children=sub)
        frontier=children-set(seen)
    assert depth==[189,36,18,14] and len(seen)==257 and sum(kinds.values())==1083
    assert all(not seen[f]["children"] for f in names)
    assert {k:dict(seen[f]["types"]) for f in names for k in [Path(f).stem]}=={
        "sgpl_a2fa_core":{"TargetMarker":5,"70":1},
        "sgbg_x6d6_a3_gmc06":{"BG":1,"Sound":1},
        "sgvf_x6d6_b3412":{"Sound":2,"VFX":1}}
    reached={}
    for c,first in roots.items():
        pending=set(first)
        visited=set()
        while pending:
            n=pending.pop()
            visited.add(n)
            pending.update(set(seen[n]["children"])-visited)
        reached[c]=dict(first=first,uniqueReachable=len(visited),
                        unknown70=sum(seen[n]["types"].get("70",0) for n in visited))
    return dict(focus=focus,sourceRefs=sum(edges.values()),levels=depth,groups=len(seen),typeCounts=kinds,
                total=sum(kinds.values()),unresolved70=sum(r["unknown70"]>0 for r in reached.values()),
                directBattleNpc=0,live=False,byDuty=reached,files=seen)


if __name__=="__main__":
    db=sqlite3.connect((ARCH/"index/assets.sqlite").resolve().as_uri()+"?mode=ro&immutable=1",uri=True)
    try:
        data=collect(db)
    finally:
        db.close()
    (HERE/"verified.json").write_text(json.dumps(data,ensure_ascii=False,indent=1)+"\n",encoding="utf8",newline="\n")
    print(data["levels"],data["total"],data["typeCounts"],data["unresolved70"])
