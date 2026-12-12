"""Cross-check identities only. No game code, coordinates, statistics or module implementations are imported."""
import ast
import base64
from collections import Counter,defaultdict
import gzip
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
HAND=HERE.parent
WORK=HAND.parent
ROOT=WORK.parents[1]
sys.path.insert(0,str(HAND/"duty-return"))
import collect_pairs as cp
spec=importlib.util.spec_from_file_location("settings",WORK/"reference/r10-duty-settings/verify.py")
settings=importlib.util.module_from_spec(spec)
spec.loader.exec_module(settings)
R10=cp.terms.R10
FIXED="c7c326c"
BASE="f850f82"
ENCOUNTERS="data/original-client/spawns/encounters"


def source_policy(records):
    def git(*args):
        return subprocess.check_output(["git",*args],cwd=ROOT).decode("utf8")
    zones={x["instanceZone"] for x in records}
    assert len(zones)==73
    counts={}
    for rev in [FIXED,BASE]:
        existing={int(Path(p).stem) for p in git("ls-tree","-r","--name-only",rev,"--",ENCOUNTERS).splitlines()
                  if p.endswith(".json") and Path(p).stem.isdecimal()}
        assert not existing & zones
        counts[rev]=len(existing)
    code=git("show",FIXED+":work/lane-duty/tools/build_duties.py")
    tree=ast.parse(code)
    table,=[a.value for a in tree.body if isinstance(a,ast.Assign) and any(getattr(t,"id",None)=="BOSSCFG" for t in a.targets)]
    ids=[k.value for k in table.keys]
    assert not set(ids)&{r["cfc"] for r in records}
    assert 'g["bnpcName"]["id"]["value"] == candidate and g["points"]' in code
    assert 'if candidate and matches and bnpc_name(candidate) else []' in code
    return dict(fixedAssignments=ids,existingTerritories=counts,overlap=0)


def match_text():
    text=cp.src.native("InstanceContentTextData",{8604})[8604]["Column0"]
    assert text=="打倒至尊無影"
    raw=cp.src.native("ContentFinderConditionTransient",{90})[90]
    desc=bytes.fromhex(raw["Column0RawHex"])
    assert all(t.encode("utf8") in desc for t in ("托爾丹七世","騎神"))
    lines={}
    for f,id in [("instancecontenttextdata_tc",8604),("contentfinderconditiontransient_tc",90)]:
        with gzip.open(R10/f"legacy/r6/catalog/data/rows/{f}.jsonl.gz","rt",encoding="utf8") as stream:
            for no,line in enumerate(stream,1):
                r=json.loads(line)
                if r["row_id"]!=id:continue
                field=r["values"][0]
                if id==90:
                    assert base64.b64decode(field["raw_base64"],validate=True)==desc
                else:
                    assert field==text
                lines[f]=no
                break
    assert len(lines)==2
    return lines


def collect():
    records=cp.read(HAND/"duty-return/verified.json")["bindings"]
    gen=source_policy(records)
    cand={r["cfc"]:settings.local_proposal(r)[1] for r in records}
    entries={r["cfc"]:r for r in records}
    assert len(cand)==len(entries)==73
    loc={}
    flags=Counter()
    hints=defaultdict(set)
    with gzip.open(R10/"legacy/r6/encounters/data/cfc_evidence.jsonl.gz","rt",encoding="utf8") as f:
        for no,line in enumerate(f,1):
            obj=json.loads(line)
            c=obj["cfc_id"]
            if c not in entries:continue
            assert c not in loc
            loc[c]=no
            e=entries[c]
            assert (obj["name_tw"],obj["territory_id"],obj["content_id"])==(e["dutyName"],e["instanceZone"],e["content"])
            assert obj["layout_ancestor_activation_verified"] is False and obj["complete_server_AI_verified"] is False
            assert obj["live_clears"]==0
            for tag,rows in obj["module_registrations_by_snapshot"].items():
                assert tag in ("bossmod_global73","reborn_global73","bossmod_current","reborn_current")
                for r in rows:
                    if r["group_type"]!="CFC" or r["group_id"]!=c:
                        flags["notCfc"]+=1
                        continue
                    pair=r["name_id"],r["primary_oid_candidate"]
                    if not all(type(x) is int and x>0 for x in pair):
                        flags["noPair"]+=1
                        continue
                    hints[c,*pair].add(tag)
    assert len(loc)==73 and len(hints)==230
    cols=["BNpcBaseBoss","InstanceContentTextDataObjectiveStart","InstanceContentTextDataObjectiveEnd"]
    content,positions,_=cp.terms.crosscheck("InstanceContent",cols,{r["content"] for r in records},"instancecontent.jsonl.gz")
    obs={c:{(x["bnpcNameId"],x["bnpcBase"]):x for x in d["observedOnlyNames"]} for c,d in cand.items()}
    assert all(len(obs[c])==len(d["observedOnlyNames"]) and not d["bosses"] and not d["monsterGroups"] for c,d in cand.items())
    names={n for block in obs.values() for n,b in block}|{n for c,n,b in hints}
    bases={b for block in obs.values() for n,b in block}|{b for c,n,b in hints}
    links={c:content[r["content"]]["BNpcBaseBoss"] for c,r in entries.items()}
    names.update(v for v in links.values() if v)
    name,npos,_=cp.terms.crosscheck("BNpcName",["Singular"],names,"bnpcname_tc.jsonl.gz")
    base,bpos,_=cp.terms.crosscheck("BNpcBase",["ModelChara","Rank"],bases|{3823},"bnpcbase.jsonl.gz")
    assert all((name[n]["Singular"] or "")==(x["tcName"] or "") for pairs in obs.values() for (n,b),x in pairs.items())
    models=defaultdict(set)
    for pairs in obs.values():
        for n,b in pairs:
            models[base[b]["ModelChara"]].add(n)
    assert base[3823]["ModelChara"]==1359 and len(models[480])==240
    assert links[38]==3823 and links[90]==0
    assert content[38][cols[1]]<=8604<=content[38][cols[2]]
    assert name[3823]["Singular"]=="至尊無影" and name[3632]["Singular"]=="騎神托爾丹"
    docs=[]
    accepted=[]
    for c,r in entries.items():
        link=links[c]
        assert (cand[c]["instanceContent"]["bossNameLink"]["bnpcNameId"] or 0)==link
        info=[]
        for (cid,n,b),tags in sorted(hints.items()):
            if cid!=c:continue
            same=obs[c].get((n,b))
            level="noLocalPair" if not same else ("global73" if any(s.endswith("_global73") for s in tags) else "laterOnly")
            flags[level]+=1
            if level=="global73":
                accepted.append((c,r["instanceZone"],n,b,base[b]["ModelChara"]))
            info.append(dict(nameId=n,tcName=name[n]["Singular"],baseId=b,model=base[b]["ModelChara"],rank=base[b]["Rank"],
                             matchingRows=same["rows"] if same else 0,source=level,snapshots=sorted(tags),
                             nameLineAndOffset=npos[n],baseLineAndOffset=bpos[b]))
        docs.append(dict(cfc=c,quest=r["quest"],territory=r["instanceZone"],name=r["dutyName"],
                         instanceContent=r["content"],field13=link,field13AsName=name[link]["Singular"] if link else None,
                         field13ObservedBases=sorted(b for n,b in obs[c] if n==link),r10EvidenceLine=loc[c],
                         instanceLineAndOffset=positions[r["content"]],pairs=info))
    assert flags=={"notCfc":4,"noPair":1,"global73":191,"laterOnly":26,"noLocalPair":13}
    assert len({row[0] for row in accepted})==55
    assert (38,1110,3823,15783,1047) in accepted and not any(row[0]==90 for row in accepted)
    linked=Counter()
    for row in docs:
        if not row["field13"]:continue
        proved=[x for x in row["pairs"] if x["nameId"]==row["field13"] and x["matchingRows"]]
        assert len(proved)<=1
        linked[proved[0]["source"] if proved else "missing"]+=1
    assert linked=={"global73":20,"laterOnly":1,"missing":2}
    return dict(generator=gen,sourceTextLines=match_text(),observationPairs=sum(map(len,obs.values())),
                observationNameIds=len({n for v in obs.values() for n,b in v}),observationBaseIds=len({b for v in obs.values() for n,b in v}),
                groups=flags,field13Matches=linked,verifiedPlacements=0,registered=False,live=False,rows=docs),accepted
