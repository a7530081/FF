"""Read TC data and existing histories only. Never apply a patch or execute a gameplay test."""
from pathlib import Path
from hashlib import sha256
import gzip
import importlib.util
import json
import sys

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
W=HERE.parents[1]
H=W/"expansion-handoff"
spec=importlib.util.spec_from_file_location("prior_boundary",W/"shb-base/69179-boundary/verify.py")
prior=importlib.util.module_from_spec(spec)
spec.loader.exec_module(prior)
roles=prior.mod("dt_todo","expansion-handoff/duty-objective-roles/collect_roles.py")
read,tc,rows,c,u=prior.read,prior.tc,prior.rows,prior.intro.c,prior.intro.u

# stage, content, instance, director listener, return zone/slot/pc, screen scene/pc/image
PATHS={
    70495:{827:(2,95,1199,7,1221,12,125,5,1059,1254),984:(4,20095,1202,14,1185,17,191,13,50,1257)},
    70840:{1027:(2,101,1266,12,1275,20,173,7,717,1387),1030:(4,20100,1270,22,1274,26,245,21,37,1388)}}
PORTS={827:(1192,10406999,2013791,854751,1900853),984:(1221,10601213,2013792,854752,1900856),
       1027:(1186,11555207,2014676,854988,1900861),1030:(1275,11556915,2014677,854992,1900870)}
FIRST={827:(31,77,38700,12729,16846),1027:(33,96,42114,13749,18318)}
SECOND={984:(740,16,39800,13029,16832,{9020:56,16832:4,16833:39,16834:14,16836:41,17527:2}),
        1030:(781,44,42300,13861,18371,{9020:26,18371:7})}


def local_callbacks(meta):
    raw=(c.branch.ARCHIVE/meta["raw"]).resolve()
    assert (c.branch.ARCHIVE/"raw/luac").resolve() in raw.parents
    buf=raw.read_bytes()
    assert sha256(buf).hexdigest()==meta["sha256"]
    fs={f.path:f for f in u.iter_protos(u.parse(buf))}
    out={}
    for f in fs.values():
        ops=u.instructions(f)
        for a,b in zip(ops,ops[1:]):
            if a[0]=="CLOSURE" and b[0]=="SETTABLE" and b[1]==0 and b[3]==a[1]:
                out[b[2]]=u.instructions(fs[f"{f.path}.{a[2]}"])
    return buf,out


def physical():
    # Find all registered object chains to these four duties, including other guide choices.
    guides={i:r["Column0"] for i,r in tc("InstanceContentGuide",None,{"Column0"}).items()}
    arrays=tc("ArrayEventHandler",None)
    wanted={v[1]:k for route in PATHS.values() for k,v in route.items()}
    matches=[]
    for obj,r in tc("EObj",None,{"Column9"}).items():
        h=r["Column9"]
        choices=[(j,arrays[h][f"Column{j}"]) for j in range(16)] if h in arrays else [(None,h)]
        hit=[(j,g) for j,g in choices if g in guides]
        for j,g in hit:
            if guides[g] not in wanted:continue
            assert j==0 and len(hit)==1
            matches.append((wanted[guides[g]],obj,h,g))
    assert sorted(matches)==sorted((k,*v[2:]) for k,v in PORTS.items())
    levels=tc("Level",None,{"Type","Territory","Object"})
    for z,i,o,h,g in PORTS.values():
        assert [(v["Territory"],k) for k,v in levels.items() if v["Object"]==o and v["Type"]==45]==[(z,i)]
    dawn=tc("DawnContent",None)
    assert sorted((r["Column0"],i) for i,r in dawn.items() if r["Column0"] in PORTS)==[(827,31),(1027,33)]
    for k,(i,*_) in FIRST.items():
        q=next(q for q,v in PATHS.items() if k in v)
        assert [dawn[i][f"Column{j}"]for j in (8,9,10,11)]==[q,2,PORTS[k][2],0]
    return levels


def support_and_return(q,refs,levels):
    info=read(H/"objective-args/sources.json")[str(q)]
    raw,ops=local_callbacks(info)
    native=tc("Quest",{q})[q]
    tab=u.params(native,"QuestParams",50,"ScriptArg")
    seqs={r["Column0"]:r["Column1"]for r in tc("QuestSystemDefine",None).values()}
    assert "SEQ_0" not in seqs
    _,director=c.director(raw,tab,seqs)
    assert set(director)=={2,4}
    menus=sorted(int(name[7:]) for name,body in ops.items() for s in body if s[0]=="SELF" and s[3]=="OpenDawnUI")
    assert menus=={70495:[9,11,12],70840:[15,17,18]}[q]
    line,ref=refs[q]
    assert line=={70495:4960,70840:5305}[q] and info["sha256"]in ref["callback_source_hashes"]
    assert ref["official_server_progression_verified"] is False
    duties=read(H/"duty-return/verified.json")["bindings"]
    old=read(H/"duty-dawn-bindings/verified.json")
    cf=rows("ContentFinderCondition",["TerritoryType","Content","ContentMemberType","AllowUndersized"],set(PATHS[q]))
    members=tc("ContentMemberType",{2,3})
    out=[]
    for j,(k,(stage,ic,z,slot,zone,rs,rpc,scene,pc,img)) in enumerate(PATHS[q].items()):
        d,=[v for v in duties if v["cfc"]==k]
        assert [d["quest"],d["sequence"],d["content"],d["instanceZone"],d["sha256"]]==[q,stage,ic,z,info["sha256"]]
        assert d["listener"]==c.listener(native,ref,stage,5010000) and d["listener"]["slot"]==slot
        assert director[stage]==dict(pc=6+22*j,constant=f"INSTANCEDUNGEON{j}",content=ic)
        arrival=d["area"]
        assert arrival["listener"]==c.listener(native,ref,stage+1,5020000) and arrival["listener"]["slot"]==rs
        assert [arrival[s]for s in ("stage","territory","pc","bit","needsSeqZero")]==[stage+1,zone,rpc,1,True]
        branch=ops["IsAcceptEvent"]
        assert [branch[rpc+x][3]for x in (-3,0,3,6,8)]==[
            f"SEQ_{stage+1}","BASE_ID_TERRITORY_TYPE","OBJ_KIND_PC","GetCurrentTerritoryType",f"TERRITORYTYPE{j}"]
        assert tab[f"TERRITORYTYPE{j}"]==zone
        scene_ops=ops[f"OnScene{scene:05}"]
        method="LogMessageContentOpen" if q==70495 else "InstanceDungeonOpenDisplay"
        assert scene_ops[pc][0]=="SELF" and scene_ops[pc][3]==method and scene_ops[pc+1][3]==f"INSTANCEDUNGEON{j}"
        if q==70495:assert scene_ops[pc-8][3]=="ScreenImage"
        assert tab[scene_ops[pc-7 if q==70495 else pc+2][3]]==img
        assert cf[k]==dict(TerritoryType=z,Content=ic,ContentMemberType=2+j,AllowUndersized=False)
        players=4*(j+1)
        assert members[2+j]["Column6"]==members[2+j]["Column7"]==players
        source,local=prior.settings.local_proposal(d)
        dawn=FIRST[k][0] if k in FIRST else None
        assert [local["duty"][s]for s in ("totalPlayers","allowUndersized","dawnContentRow")]==[players,False,dawn]
        assert local["bosses"]==local["monsterGroups"]==[]
        marker,=[native[f"TodoParams[{i}].ToDoLocation[0]"] for i in range(24)
                 if native[f"TodoParams[{i}].ToDoCompleteSeq"]==stage-1]
        chain,=[x for x in old["chains"]if x["cfc"]==k]
        assert tuple(chain[s]for s in ("zone","level","eobj","handler","guide"))==PORTS[k]
        assert chain["zone"]==levels[marker]["Territory"] and chain["arraySlot"]==0
        hint,=[a["known_step_fields"] for step in ref["steps"] if step["sequence"]==stage and step["interaction"]=="Duty"
               for a in step["remaining_consumers"] if "DutyOptions" in (a.get("known_step_fields") or {})]
        assert hint["TerritoryId"]==chain["zone"] and hint["DutyOptions"]["ContentFinderConditionId"]==k
        assert hint["DutyOptions"]["Enabled"] is (j==0)
        scope,=[r for r in read(H/"duty-service/scope.json") if r["cfc"]==k]
        assert [(s["seq"],s["type"])for s in scope["steps"]]==[(stage,"unresolved"),(stage+1,"unresolved"),
                                                                  (4,"unresolved") if j==0 else (255,"report")]
        out.append(dict(stage=stage,cfc=k,content=ic,instance=z,slot=slot,source=source,opening=[method,scene,pc,img],
                        arrival=[stage+1,zone,rs,rpc],director=director[stage],entrance=chain,previousMarker=marker,
                        dawnRow=dawn,players=players,allowUndersized=False,r10Enabled=hint["DutyOptions"]["Enabled"]))
    return dict(quest=q,sha256=info["sha256"],r10Line=line,menuScenes=menus,route=out)


def identity(leg,evidence):
    k=leg["cfc"]
    line,talk,lo,name,base,counts=SECOND[k]
    x=evidence[line]
    assert [x[v] for v in ("cfc_id","territory_id","content_id")]==[k,leg["instance"],leg["content"]]
    assert x["live_clears"]==0 and not x["layout_ancestor_activation_verified"] and not x["complete_server_AI_verified"]
    matches={(src,r["name_id"],r["primary_oid_candidate"])for src,group in x["module_registrations_by_snapshot"].items()
             for r in group if (r["group_type"],r["group_id"])==("CFC",k)}
    assert matches=={(s,name,base)for s in ("bossmod_current","reborn_current","reborn_global73")}
    d,=[r for r in read(H/"duty-return/verified.json")["bindings"]if r["cfc"]==k]
    _,data=prior.settings.local_proposal(d)
    observed=[a for a in data["observedOnlyNames"]if a["bnpcNameId"]==name]
    label=rows("BNpcName",["Singular"],{name})[name]["Singular"]
    assert all(a["tcName"]==label and a["tier"]=="observation_cluster" for a in observed)
    assert len(observed)==len(counts) and {a["bnpcBase"]:a["rows"]for a in observed}==counts
    native=rows("BNpcBase",["ModelChara","Rank"],set(counts))
    assert [b for b,r in native.items()if r["Rank"]==2]==[base]
    previous,=[r for r in read(H/"duty-identity/verified.json")["rows"]if r["cfc"]==k]
    match,=previous["pairs"]
    assert [match[v]for v in ("source","nameId","baseId","model","rank","matchingRows")]==[
        "global73",name,base,native[base]["ModelChara"],2,counts[base]]
    return dict(r10EvidenceLine=line,global73=[name,base],tcName=label,
                sameName=[dict(base=b,rows=n,**native[b])for b,n in counts.items()],
                observedRuntimeLife=None,deathConfirmed=None)


def objectives(paths):
    ic=tc("InstanceContent",{95,20095,101,20100})
    tasks=roles.subrows("ContentTodo",{77,96})
    talk=roles.subrows("ContentDirectorBattleTalk",{16,44})
    with gzip.open(c.terms.R10/"legacy/r6/encounters/data/cfc_evidence.jsonl.gz","rt",encoding="utf8") as f:
        clues={i:json.loads(line)for i,line in enumerate(f,1)if i in (740,781)}
    old=read(H/"duty-objective-roles/verified.json")["rows"]
    for p in paths:
        for leg in p["route"]:
            k=leg["cfc"]
            raw=ic[leg["content"]]
            v,=[row for row in old if row["cfc"]==k]
            assert v["binding"]==[p["quest"],leg["stage"],leg["content"],leg["instance"]]
            assert [raw[f"Column{i}"]for i in (8,13,14,15,64,70)]==[k,0,*v["range"],v["todo"],v["group"]]
            if k in FIRST:
                _,group,lo,name,base=FIRST[k]
                assert v["todo"]==group and v["mode"]=="literal" and v["candidate"]==[name,base]
                ids=[s["values"][1]for s in tasks[group]]
                assert ids==list(range(lo,lo+6))==[s["text"]for s in v["objectives"]]
                assert all(s["values"]==[6,ids[j],1,j,False]for j,s in enumerate(tasks[group]))
                label=rows("BNpcName",["Singular"],{name})[name]["Singular"]
                assert tc("InstanceContentTextData",{ids[-1]})[ids[-1]]["Column0"]=="打倒"+label
                leg.update(todo=group,texts=ids,candidate=[name,base])
                continue
            _,g,lo,name,_,_=SECOND[k]
            assert (v["mode"],v["todo"],v["objectives"],v["candidate"])==("noTodo",0,[],None)
            assert v["group"]==g and v["range"]==[lo,lo+38] and len(talk[g])=={984:29,1030:40}[k]
            dialogue=[r["values"][0]for r in talk[g]]
            assert dialogue==[r["text"]for r in v["dialogue"]]
            outside=[v for v in dialogue if v and not lo<=v<=lo+38]
            assert outside==([] if k==984 else [42339])
            words=tc("InstanceContentTextData",set(range(lo,lo+39)))
            assert len(words)==39 and not any(w["Column0"].startswith("打倒") for w in words.values())
            hints=identity(leg,clues)
            named=sorted(n for n,w in words.items() if hints["tcName"] in w["Column0"])
            assert named==([] if k==984 else [42301,42315,42328,42337,42338])
            leg.update(todo=0,texts=[],candidate=None,battleTalk=g,dialogueRows=len(dialogue),
                       outside=outside,mentions=named,hints=hints)


def boundary(paths):
    # The reference case pins all three files and checks the exact rejection order and separate test fixtures.
    old=prior.no_downgrade()
    assert old["holdAt"]==5 and not old["fallbackAllowed"]
    admission=(H/"duty-admission/admission.patch").read_text(encoding="utf8")
    h=sha256(admission.encode()).hexdigest()
    assert h=="97481ba6d7303133acf6c4be135653ba337518cf9c06ce32702f21fde2c2b296"
    assert all(x in admission for x in ("host.CurrentAttempt!=active.Attempt","ticket.Session!=active",
              "result.Registered!=ticket || result.Entered!=ticket || result.Reported!=ticket",
              "earlier.Instance==active.Instance","(earlier with {Instance=active.Instance})!=active",
              "won.Checkpoint!=leg.Victory","back.Accepted && scratch.Seq==route.Second"))
    rule=(H/"duty-evidence/objective-win.patch").read_text(encoding="utf8")
    assert all(x in rule for x in ("spawn!=death","spawn.Ticket!=t","spawn.RuntimeId<=0",
              "new Mark(t,r.Group,i,r.Texts[i],true)","proof.Verdict.Entered!=t || proof.Verdict.Reported!=t"))
    paired=(H/"duty-paired-evidence/paired-objective.patch").read_text(encoding="utf8")
    assert 'seen?.Marks is not {Length:>=1 and <=7}' in paired and 'Refused("missing-paired-evidence")' in paired
    strict=read(H/"duty-paired-evidence/verified.json")["result"]["paths"]
    control=read(H/"duty-admission/verified.json")["result"]["paths"]
    for p in paths:
        q=p["quest"]
        a,b=p["route"]
        assert f"[{q}]=new(2,4)" in admission
        signature=[q,2,a["content"],a["instance"],a["todo"],a["texts"],*a["candidate"]]
        args=",".join(json.dumps(v,separators=(",",":")) for v in signature)
        assert f'[{a["cfc"]}]=new({args})' in rule and f'[{b["cfc"]}]' not in rule
        x,=[r for r in strict if r["id"]==q]
        y,=[r for r in control if r["id"]==q]
        assert x==dict(id=q,first=a["cfc"],firstAccepted=True,second=b["cfc"],secondAccepted=False)
        assert y==dict(id=q,after=255,type="report")
        p.update(priorSynthetic=x,entryOnlyControl=y,holdAt=4,reason="unverified-objective",fallbackAllowed=False)
    return dict(comparison=old,admissionHashLF=h,emptyMarks="missing-paired-evidence",authority="OPEN")


def extract():
    with gzip.open(c.branch.ROUTES,"rt",encoding="utf8") as f:
        refs={r["quest_id"]:(line,r)for line,s in enumerate(f,1) if (r:=json.loads(s))["quest_id"]in PATHS}
    levels=physical()
    paths=[support_and_return(q,refs,levels)for q in PATHS]
    objectives(paths)
    result=boundary(paths)
    return dict(base="30c8f4d",staticOnly=True,live=False,registered=False,paths=paths,checks=result)


if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    data=extract()
    (HERE/"verified.json").write_bytes((json.dumps(data,ensure_ascii=False,indent=1)+"\n").encode())
    print([(p["quest"],p["holdAt"],len(p["route"][1]["hints"]["sameName"]),p["reason"])for p in data["paths"]],"OPEN")
