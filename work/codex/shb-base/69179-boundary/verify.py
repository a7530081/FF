"""Read only TC metadata, R10 evidence and the existing proposals. No patch application or service tests."""
from pathlib import Path
import importlib.util
import sys
import gzip
import json
from hashlib import sha256

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"


def mod(name,path):
    spec=importlib.util.spec_from_file_location(name,WORK/path)
    m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


intro=mod("light","shb-base/69179-intro/verify.py")
settings=mod("settings","reference/r10-duty-settings/verify.py")
read,tc,rows=intro.read,intro.u.native,intro.c.terms.rows


def evidence():
    verified=read(HERE.parent/"69179-intro/verified.json")
    a=verified["quests"]["69179"]
    p,q=a["duties"]
    assert p["entry"]["cfc"]==659 and p["candidate"]==[8262,10190] and p["following"]==4
    assert a["arrival"]["area"]==880 and a["arrival"]["range"]==9941946
    assert [q["entry"][k] for k in ("stage","cfc","content","instanceZone","slot")]==[5,666,20064,846,26]
    assert q["resultPC"]==28 and q["following"]==255 and not q["objectiveIds"] and q["candidate"] is None
    assert rows("ContentFinderCondition",["TerritoryType","Content"],{666})[666]==dict(TerritoryType=846,Content=20064)
    instance=tc("InstanceContent",{20064})[20064]
    cols={k:instance[f"Column{k}"] for k in (8,13,14,15,64,70)}
    assert cols=={8:666,13:0,14:22400,15:22414,64:0,70:0}
    roles,=[v for v in read(HAND/"duty-objective-roles/verified.json")["rows"] if v["cfc"]==666]
    assert roles["mode"]=="noTodo" and roles["todo"]==0 and not roles["objectives"]
    assert roles["candidate"] is None and roles["binding"]==[69179,5,20064,846]
    words=tc("InstanceContentTextData",set(range(22400,22415)))
    assert len(words)==15
    name=rows("BNpcName",["Singular"],{8353})[8353]["Singular"]
    assert name=="無瑕靈君"
    mentions=sorted(i for i,row in words.items() if name in row["Column0"])
    assert mentions==[22412]
    assert not any(w in row["Column0"] for row in words.values() for w in ("打倒","勝利","消滅","擊敗"))
    # A string match cannot supply the missing typed objective or an actor ID.
    return dict(cfc=666,content=20064,zone=846,stage=5,slot=26,pc=28,columns=cols,
                textCount=len(words),mentions=mentions,contentTodo=None,lastActor=None)


def identities():
    duty,=[r for r in read(HAND/"duty-return/verified.json")["bindings"] if r["cfc"]==666]
    assert [duty[k] for k in ("quest","sequence","content","instanceZone")]==[69179,5,20064,846]
    source,local=settings.local_proposal(duty)
    assert local["duty"]["totalPlayers"]==8 and local["monsterGroups"]==local["bosses"]==[]
    names=[r for r in local["observedOnlyNames"] if r["bnpcNameId"]==8353]
    counts={r["bnpcBase"]:r["rows"] for r in names}
    assert len(names)==4 and counts=={9020:13,10491:7,10494:17,11245:2}
    assert all(r["tier"]=="observation_cluster" and r["tcName"]=="無瑕靈君" for r in names)
    bases=rows("BNpcBase",["ModelChara","Rank"],set(counts))
    assert {k:(v["ModelChara"],v["Rank"]) for k,v in bases.items()}=={
        9020:(480,0),10491:(2514,2),10494:(2515,2),11245:(1862,0)}
    path="legacy/r6/encounters/data/cfc_evidence.jsonl.gz"
    with gzip.open(intro.c.terms.R10/path,"rt",encoding="utf8") as stream:
        r=json.loads(next(s for i,s in enumerate(stream,1) if i==450))
    assert [r[k] for k in ("cfc_id","territory_id","content_id","name_tw")]==[666,846,20064,duty["dutyName"]]
    assert r["live_clears"]==0 and r["layout_ancestor_activation_verified"] is False
    assert r["complete_server_AI_verified"] is False
    tags={k:[] for k in counts}
    for tag,evidence in r["module_registrations_by_snapshot"].items():
        for e in evidence:
            if (e["group_type"],e["group_id"])!=("CFC",666):continue
            assert e["name_id"]==8353
            tags[e["primary_oid_candidate"]].append(tag)
    tags={k:sorted(set(v)) for k,v in tags.items()}
    assert tags=={9020:[],10491:["bossmod_current","reborn_current"],10494:["bossmod_current"],11245:[]}
    prior,=[r for r in read(HAND/"duty-identity/verified.json")["rows"] if r["cfc"]==666]
    assert prior["field13"]==0 and prior["r10EvidenceLine"]==450
    assert len(prior["pairs"])==2 and {v["baseId"] for v in prior["pairs"]}=={10491,10494}
    for v in prior["pairs"]:
        k=v["baseId"]
        assert v["nameId"]==8353 and v["source"]=="laterOnly" and v["snapshots"]==tags[k]
        assert v["matchingRows"]==counts[k] and v["model"]==bases[k]["ModelChara"]
    return dict(nameId=8353,local=source,r10=path,line=450,global73Matches=0,
                observations=[dict(base=k,model=bases[k]["ModelChara"],rank=bases[k]["Rank"],
                                   rows=counts[k],sources=tags[k]) for k in sorted(counts)])


def no_downgrade():
    # Pin the audited sources and locate the rejection before the only victory call.
    files={"duty-paired-evidence/paired-objective.patch":"c9e636c2af7dd1dadb942e30a48189d555eb8b55b3b5daa9f0a9eb1c56e67a1c",
           "duty-evidence/objective-win.patch":"d33fc9bd851e4c6a316af956ca839bd4885bbdad9f1150f8016dab0824232c3f",
           "duty-paired-evidence/Probe.cs":"b394dcddde83e841ef5e739a4dcf97b2a9b0b224e51ff4287a90378b34b51966"}
    lines=[]
    for f,h in files.items():
        source=(HAND/f).read_text(encoding="utf8")
        assert sha256(source.encode("utf8")).hexdigest()==h,f
        lines.append(source.splitlines())
    paired,objective,probe=lines
    assert "[659]=new(69179,3,70,822,4," in objective[21] and all("[666]" not in s for s in objective)
    assert "!Rules.TryGetValue(t.Cfc,out var r)" in objective[50] and "return null;" in objective[52]
    assert "spawn!=death" in objective[59]
    assert "!PairedAdmission.Authorizes(" in paired[31] and 'Refused("unverified-admission")' in paired[32]
    assert "D.Consistent(active,p.Seq,proof,true) is not true" in paired[33]
    assert 'Refused("unverified-objective")' in paired[34] and "return S.Victory(" in paired[35]
    assert sum("S.Victory(" in s for s in paired)==1
    assert not any(k in s for s in paired for k in ("PairedDutyWon(","StoryDutyWon(","StoryDutyVerified("))
    assert 'Open("second-control")' in probe[105]
    assert 'Check(P.Authorizes(' in probe[117] and 'legitimate second' in probe[117]
    assert 'PairedObjectiveWon(Op(),second,next,true).Reason=="unverified-objective"' in probe[118]
    assert 'At(svc,pair.Second.Stage)' in probe[119]
    history=read(HAND/"duty-paired-evidence/verified.json")
    assert history["synthetic"] and not history["live"] and not history["registered"]
    prior,=[r for r in history["result"]["paths"] if r["id"]==69179]
    assert prior==dict(id=69179,first=659,firstAccepted=True,second=666,secondAccepted=False)
    admitted,=[r for r in read(HAND/"duty-admission/verified.json")["result"]["paths"] if r["id"]==69179]
    assert admitted==dict(id=69179,after=255,type="report")
    return dict(sourceHashesLF=files,priorSynthetic=prior,admissionOnlyControl=admitted,
                secondCheck="unverified-objective",holdAt=5,fallbackAllowed=False)


if __name__=="__main__":
    if not __debug__:raise RuntimeError("assertions required")
    data=dict(base="8e74e4f",staticOnly=True,registered=False,live=False,
              duty=evidence(),identity=identities(),boundary=no_downgrade())
    (HERE/"verified.json").write_bytes((json.dumps(data,ensure_ascii=False,indent=2)+"\n").encode())
    print(data["duty"]["mentions"],[v["base"] for v in data["identity"]["observations"]],
          data["boundary"]["secondCheck"],data["boundary"]["holdAt"])
