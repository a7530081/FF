"""Check native layer files and packaged filter evidence, without treating a filter as activation."""
from collections import Counter,defaultdict
import gzip
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sqlite3
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
sys.path.insert(0,str(HERE.parent/"duty-return"))
import collect_pairs as cp
ARCH=cp.branch.ARCHIVE
R10=cp.terms.R10
read=cp.read


def raw_asset(cur,name,kind):
    (rel,),=cur.execute("SELECT raw FROM assets WHERE game_path=? AND kind=?",(name,kind))
    path=(ARCH/rel).resolve()
    assert (ARCH/"raw"/kind).resolve() in path.parents
    raw=path.read_bytes()
    assert raw[:4]==(kind.upper()+"1").encode()
    return raw


def confirm_titan(cur):
    history=read(HERE.parent/"duty-identity/verified.json")["spawnScope"]["candidates"]
    ids={x[1] for x in history}
    assert len(ids)==32 and not cp.src.native("Level",ids,{"Territory","Object","Type"})
    with gzip.open(R10/"modules/enemies/data/spawn_candidates.jsonl.gz","rt",encoding="utf8") as stream:
        selected=[(n,json.loads(t)) for n,t in enumerate(stream,1) if 9190<=n<=9221]
    assert [[n,r["instance_id"],int(r["bnpc_name_id"]),int(r["bnpc_base_id"])] for n,r in selected]==history
    assert all(r["territory_code"]=="s1fa_2" and r["nonpop"]==1 and r["layer_name"]=="LVD_BNPC_02"
               and not r["tw_runtime_verified"] for _,r in selected)
    files={}
    for game,file in cur.execute("SELECT game_path,json FROM scenes WHERE game_path LIKE '%/s1fa/level/%.lgb'").fetchall():
        path=(ARCH/file).resolve()
        assert (ARCH/"scenes/lgb").resolve() in path.parents
        scene=read(path)
        assert scene["source"]==game
        actors=[i for g in scene["groups"] for l in g["layers"] for i in l["instances"]]
        assert not ids.intersection(i["id"] for i in actors)
        files[game]=len(actors)
    assert len(files)==6
    lvb="bg/ffxiv/sea_s1/fld/s1fa/level/s1fa.lvb"
    for name in [*files,lvb]:
        data=raw_asset(cur,name,name[-3:])
        assert not any(struct.pack("<I",n) in data for n in ids)
    return dict(candidates=len(ids),decodedObjects=files,rawLvb=lvb,rawMatches=0,levelMatches=0)


def layer_evidence(cur,layout,keys,stats):
    path=(ARCH/layout["local"]).resolve()
    assert (ARCH/"scenes/lgb").resolve() in path.parents
    raw=path.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==layout["sha256"]
    src=json.loads(raw)
    assert src["source"]==layout["source"]
    blob=raw_asset(cur,src["source"],"lgb")
    layers=[]
    for group in src["groups"]:
        for layer in group["layers"]:
            if "BNPC" not in layer["name"].upper():continue
            word=struct.pack("<I",layer["id"])
            assert blob.count(word)==1
            offset=blob.index(word)
            header=struct.unpack_from("<13I",blob,offset)
            assert blob[offset+header[1]:].split(b"\0",1)[0]==layer["name"].encode()
            types=Counter(obj["type"] for obj in layer["instances"])
            assert header[3]==sum(types.values())
            stats.update(types)
            fmt,delta,count=struct.unpack_from("<3I",blob,offset+header[5])
            assert delta==12 and count<1000
            refs=struct.unpack_from(f"<{count}I",blob,offset+header[5]+delta)
            layers.append(dict(id=layer["id"],name=layer["name"],offset=offset,types=types,
                               rawCount=header[3],modeRaw=fmt,keysRaw=refs,matches=sorted(set(refs)&keys)))
    return dict(rawPlanDigest=hashlib.sha256(blob).hexdigest(),layers=layers)


def acquire(cur):
    titan=confirm_titan(cur)
    matrix=read(WORK/"reference/r10-duty-settings/verified.json")["rows"]
    zones={r["territory"] for r in matrix}
    bg=cp.terms.rows("TerritoryType",["Bg"])
    roots={k:"bg/"+r["Bg"]+".lvb" for k,r in bg.items() if k in zones}
    assert len(set(roots.values()))==len(matrix)==73
    refs=defaultdict(list)
    with gzip.open(R10/"modules/world_server/data/scene_filters.jsonl.gz","rt",encoding="utf8") as stream:
        for n,t in enumerate(stream,1):
            row=json.loads(t)
            if row["asset_path"] in roots.values():
                refs[row["asset_path"]].append((n,row))
    data=[]
    types=Counter()
    for r in matrix:
        zone=r["territory"]
        asset=roots[zone]
        blob=raw_asset(cur,asset,"lvb")
        digest=hashlib.sha256(blob).hexdigest()
        candidates=[]
        for n,row in refs[asset]:
            assert digest==row["source_sha256"]
            at=row["file_offset"]
            values=struct.unpack_from("<7I",blob,at)
            assert list(values)==row["raw_words"]
            assert values[1]==row["key"] and values[4]==row["territory_type_id_raw"]
            assert row["runtime_rules_verified"] is False and row["automatic_territory_assignment"] is False
            if values[4]==zone:
                assert row["content_finder_condition_id_raw"]==0
                candidates.append(dict(key=values[1],offset=at,line=n))
        shared=sorted(k for k,x in bg.items() if x["Bg"]==bg[zone]["Bg"])
        keys={x["key"] for x in candidates}
        assert len(keys)==len(candidates) and keys
        data.append(dict(cfc=r["cfc"],zone=zone,asset=asset,sha256=digest,shared=shared,filters=candidates,
                         **layer_evidence(cur,r["layout"],keys,types)))
    assert [r["cfc"] for r in data if len(r["filters"])>1]==[676,783]
    focus,=[r for r in data if r["cfc"]==60]
    assert focus["shared"]==[293,296,954,1046]
    a,=[l for l in focus["layers"] if l["name"]=="LVD_BNPC_02"]
    assert a["rawCount"]==0 and not a["types"] and a["id"]==89848 and a["matches"]==[92165]
    layers=[l for r in data for l in r["layers"]]
    stats=dict(rawFilters=sum(map(len,refs.values())),zoneFilters=sum(len(r["filters"]) for r in data),
               shared=sum(len(r["shared"])>1 for r in data),layers=len(layers),
               decodedEmpty=sum(not l["types"] for l in layers),rawEmpty=sum(l["rawCount"]==0 for l in layers),
               matchedLayers=sum(bool(l["matches"]) for l in layers),decodedTypes=types)
    assert stats["layers"]==225 and stats["rawEmpty"]==201 and not types["BattleNPC"]
    return dict(titan=titan,stats=stats,rows=data)


def verify(data):
    records=[[r["cfc"],r["zone"],r["sha256"],[f["key"] for f in r["filters"]]] for r in data["rows"]]
    bundle=[]
    for name,body in [("filter_keys.py",(HERE/"filter_keys.py").read_text(encoding="utf8")),
                      ("filters.json",json.dumps(records,separators=(",",":")))]:
        path="tools/duty-candidate-review/"+name
        lines=body.rstrip().splitlines()
        bundle.extend([f"diff --git a/{path} b/{path}","new file mode 100644","--- /dev/null","+++ b/"+path,
                       f"@@ -0,0 +1,{len(lines)} @@",*["+"+s for s in lines]])
    patch=HERE/"filters.patch"
    patch.write_text("\n".join(bundle)+"\n",encoding="utf8",newline="\n")
    checks=Counter()
    with TemporaryDirectory(dir=HERE) as tmp:
        for p in [HERE.parent/"duty-identity/identity.patch",patch]:
            for option in (["--check"],[]):
                subprocess.run(["git","apply","--no-index",*option,p],cwd=tmp,check=True,
                               env=dict(os.environ,GIT_CEILING_DIRECTORIES=str(HERE)))
        spec=importlib.util.spec_from_file_location("observed",Path(tmp)/"tools/duty-candidate-review/filter_keys.py")
        mod=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        for c,z,sha,keys in records:
            assert mod.candidates(c,z,sha) is None and mod.candidates(c,z,sha,enabled=True)==tuple(keys)
            checks["lists"]+=2
            for key in keys:
                assert mod.observed_key(c,z,sha,key,enabled=True) is True
                assert mod.observed_key(c,z,sha,key) is None
                assert mod.observed_key(c,z,sha,999999999,enabled=True) is False
                checks["key"]+=3
                for v in [(c+1,z,sha,key),(c,z+1,sha,key),(c,z,"wrong",key),(c,z,sha,True),(c,z,sha,None)]:
                    assert mod.observed_key(*v,enabled=True) is None
                    checks["invalid"]+=1
            row,=[r for r in data["rows"] if r["cfc"]==c]
            for other in row["shared"]:
                if other!=z:
                    assert mod.candidates(c,other,sha,enabled=True) is None
                    checks["shared"]+=1
    return dict(total=sum(checks.values()),**checks)


if __name__=="__main__":
    con=sqlite3.connect((ARCH/"index/assets.sqlite").resolve().as_uri()+"?mode=ro&immutable=1",uri=True)
    try:
        result=acquire(con)
    finally:
        con.close()
    result["checks"]=verify(result)
    (HERE/"verified.json").write_text(json.dumps(result,ensure_ascii=False,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result["stats"],result["checks"])
