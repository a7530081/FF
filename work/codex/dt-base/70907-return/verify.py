"""Read TC files and the untrusted R10 hints, then test only the two local proposals."""
from collections import Counter
from dataclasses import replace
import gzip
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
PAIR=HERE.parents[1]/"expansion-handoff/duty-return"
sys.path.insert(0,str(PAIR))
import collect_pairs as p

src=p.src
archive=p.branch.ARCHIVE
RULES={
    70907:("EOBJECT0",2014847,11860629,45,1192,11860775,1312,[22,31,33],[21,32]),
    70481:("ACTOR10",1048145,10416084,8,1191,10494790,1220,[18,20,30],[17,29])
}


def registered(raw):
    fs={f.path:f for f in src.iter_protos(src.parse(raw))}
    reg={}
    for f in fs.values():
        ops=src.instructions(f)
        for a,b in zip(ops,ops[1:]):
            if a[0]=="CLOSURE" and b[:2]==("SETTABLE",0) and b[3]==a[1]:
                reg[b[2]]=fs[f"{f.path}.{a[2]}"]
    return reg


def path(fn,stage,key,table,hint):
    ops=p.callbacks.instructions(fn)
    assert fn.nparams==5 and ops[:5]==p.old.HEADER and ops[-3:]==p.old.FALSE_END
    pos=5
    for earlier in range(stage+1):
        symbol,after=p.old.selector(ops,pos,6)
        assert symbol==f"SEQ_{earlier}" and symbol not in table
        if earlier<stage:pos=after
    pc=pos+3
    assert "BASE_ID_PLAYER" not in table and p.old.BASE not in table
    constants={**table,"BASE_ID_PLAYER":5010000,p.old.BASE:5020000}
    while pc<after:
        symbol,dest=p.old.selector(ops,pc,3)
        if symbol==key:break
        assert constants[symbol]!=table[key]
        pc=dest
    assert pc<after and symbol==key
    end=len(ops)-3
    expected=[("LOADBOOL",7,0,0),("RETURN",7,2,0)] if hint else [
        ("SELF",7,1,"GetQuestUI8AL"),("MOVE",9,5,0),("CALL",7,3,2),("LT",1,7,1),
        ("JMP",0,pc+9,0),("LOADBOOL",7,0,1),("LOADBOOL",7,1,0),("RETURN",7,2,0)]
    expected.append(("JMP",0,end,0))
    assert ops[pc+3:pc+3+len(expected)]==expected
    return dict(function=fn.path,stagePC=pos,sourcePC=pc)


def scenes(q,reg):
    if q==70907:
        prompt=[31]
        text="053/KinGmi108_05371"
        key="TEXT_KINGMI108_05371_SYSTEM_000_135"
        f=p.callbacks.instructions(reg["OnScene00031"])
        assert f[:7]==[("SELF",3,0,"YesNo"),("GETTABLE",5,0,key),("CALL",3,3,2),("EQ",0,3,False),
                       ("JMP",0,7,0),("SELF",4,0,"CancelEventScene"),("CALL",4,2,1)]
        assert f[3][3] is False
        reveal=22
        op=p.callbacks.instructions(reg["OnScene00022"])
        assert op[48:52]==[("SELF",3,0,"InstanceDungeonOpenDisplay"),("GETTABLE",5,0,"INSTANCEDUNGEON1"),
                           ("GETTABLE",6,0,"UNLOCK_IMAGE_02"),("CALL",3,4,1)]
    else:
        prompt=[21,33,46]
        text="049/KinGme114_04945"
        key="TEXT_KINGME114_04945_SYSTEM_000_095"
        a,b,c=[p.callbacks.instructions(reg[f"OnScene{s:05d}"]) for s in prompt]
        assert a==b==c
        assert a[18:23]==[("SELF",3,0,"YesNo"),("GETTABLE",5,0,key),("CALL",3,3,2),("EQ",0,3,True),("JMP",0,31,0)]
        assert a[21][3] is True and a[31]==("RETURN",3,2,0)
        reveal=19
        op=p.callbacks.instructions(reg["OnScene00019"])
        assert op[17:20]==[("SELF",3,0,"LogMessageContentOpen"),("GETTABLE",5,0,"INSTANCEDUNGEON1"),("CALL",3,3,1)]
    sheet=src.read(archive/"tables/quest"/(text+".json"))["rows"]
    line,=[r[0] for r in sheet if r[1]==key and r[2]]
    evidence=[r[0] for r in sheet if r[0] in (3,4,5) and ("再次前往" if q==70907 else "其魯薩") in r[2]]
    assert evidence==([3,4] if q==70907 else [3,5])
    return dict(promptCandidates=prompt,textSheet=text,promptRow=line,journalReentry=evidence,secondDutyDisplay=reveal)


def facts():
    prior=src.read(PAIR/"verified.json")["bindings"]
    meta=src.read(PAIR.parent/"objective-args/sources.json")
    rows=src.native("Quest",set(RULES))
    defs=src.native("QuestSystemDefine",set(range(1,6)))
    assert all((defs[i]["Column0"],defs[i]["Column1"])==(f"SEQ_{i}",i) for i in range(1,6))
    with gzip.open(p.branch.ROUTES,"rt",encoding="utf8") as stream:
        refs={r["quest_id"]:(i,r) for i,line in enumerate(stream,1) if (r:=json.loads(line))["quest_id"] in RULES}
    extracted=src.read(archive/"tables/Level.json")["rows"]
    out={}
    for q,(key,source,level,kind,zone,marker,target,slots,area_slots) in RULES.items():
        tc=rows[q]
        script=meta[str(q)]
        rawpath=(archive/script["raw"]).resolve()
        assert (archive/"raw/luac").resolve() in rawpath.parents
        raw=rawpath.read_bytes()
        digest=hashlib.sha256(raw).hexdigest()
        line,ref=refs[q]
        assert digest==script["sha256"] and digest in ref["callback_source_hashes"]
        assert ref["official_server_progression_verified"] is False
        assert not any(s["sequence"] in (3,5) for s in ref["steps"])
        reg=registered(raw)
        table=src.params(tc,"QuestParams",50,"ScriptArg")
        assert table[key]==source and table["TERRITORYTYPE0"]==target
        locations=src.native("Level",{marker,level},{"Object","Type","Territory","Radius"})
        assert [r[0] for r in extracted if r[7]==source and r[6]==kind]==[level]
        assert [(locations[i]["Object"],locations[i]["Type"],locations[i]["Territory"]) for i in (level,marker)]==[
            (source,kind,zone),(0,51,target)]
        names="EObjName" if kind==45 else "ENpcResident"
        label,=[r[1] for r in src.read(archive/"tables"/(names+".json"))["rows"] if r[0]==source]
        contacts=[]
        for stage,slot in enumerate(slots,3):
            assert p.listener(tc,ref,stage,source)["slot"]==slot
            contacts.append(dict(stage=stage,slot=slot,accept=path(reg["IsAcceptEvent"],stage,key,table,False),
                                 announce=path(reg["IsAnnounce"],stage,key,table,True)))
        duties=sorted((d for d in prior if d["quest"]==q),key=lambda d:d["sequence"])
        assert len(duties)==2
        for n,d in enumerate(duties):
            stage=3+n*2
            assert d["sequence"]==stage-1 and d["sha256"]==digest and d["r10Line"]==line
            assert d["content"]==table["INSTANCEDUNGEON"+str(n)]
            assert d["area"]["stage"]==stage and d["area"]["territory"]==target
            assert p.listener(tc,ref,stage,5020000)["slot"]==area_slots[n]==d["area"]["listener"]["slot"]
            assert tc[f"TodoParams[{stage-1}].ToDoCompleteSeq"]==stage
            assert tc[f"TodoParams[{stage-1}].ToDoLocation[0]"]==marker
        out[q]=dict(sha256=digest,r10Line=line,source=source,sourceName=label,sourceLevel=level,
                    marker=marker,levels=locations,territory=target,areaSlots=area_slots,
                    interaction=contacts,sceneHints=scenes(q,reg),duties=duties)
    return out

def replay(observation,facts):
    import gate as g
    n=Counter()
    def expect(label,actual,value):
        assert actual==value,(label,actual,value)
        n[label]+=1
    for q,d in facts.items():
        visits=[]
        for i,duty in enumerate(d["duties"]):
            s=2+2*i
            t=g.Ticket(12,71,q,s,100+i,duty["cfc"],duty["content"],duty["instanceZone"])
            result=g.Result(t,t,t,p.FAMILY,duty["listener"]["slot"],False,True,True)
            a=g.Arrival(12,71,q,s+1,t.instance,d["areaSlots"][i],5020000,1,d["territory"],True,False,0)
            visits.append(observation.Visit(t.instance,10+i*10,12+i*10,result,a))
        first,second=visits
        def compare(a,b):
            return observation.same_zone_pair(12,71,q,a,b,enabled=True)
        expect("off",observation.same_zone_pair(12,71,q,first,second),None)
        expect("pair",compare(first,second),True)
        for a,b in [(first,first),(second,first),(first,replace(second,result_order=first.arrival_order)),
                    (replace(first,arrival_order=30),second),(replace(first,instance=True),second),
                    (first,replace(second,arrival=first.arrival)),(first,replace(second,result=first.result)),
                    (first,replace(second,result=replace(second.result,won=False))),
                    (first,replace(second,result_order=0))]:
            expect("orderOrReceipt",compare(a,b) is True,False)
        for field,value in [("seq_zero",None),("seq_zero",1),("seq_zero",5),("attempt",72),("actor",13),
                            ("source",d["source"]),("slot",d["areaSlots"][0]),("slot",d["interaction"][2]["slot"]),
                            ("flag1",True),("origin_instance",100),("stage",3),("territory",d["marker"])]:
            bad=replace(second,arrival=replace(second.arrival,**{field:value}))
            expect("collision",compare(first,bad) is True,False)
        for contact in d["interaction"]:
            stage=contact["stage"]
            args=[12,71,q,stage,12,71,contact["slot"],d["source"],d["sourceLevel"],d["levels"][d["sourceLevel"]]["Territory"]]
            def possible(*a):
                return observation.reentry(*a,enabled=True,seq_zero=0)
            expect("off",observation.reentry(*args,0,seq_zero=0),None)
            for v in range(256):
                expect("ui8al",possible(*args,v),(v==0,False))
            for bad in (None,True,-1,256,0.0):
                expect("counter",possible(*args,bad),None)
            for value in (None,False,stage,256):
                expect("unknown",observation.reentry(*args,0,enabled=True,seq_zero=value),None)
            for i,v in [(4,13),(5,72),(6,d["areaSlots"][0]),(7,5020000),(8,d["marker"]),(9,d["territory"])]:
                modified=args.copy()
                modified[i]=v
                expect("reentry",possible(*modified,0),None)
    return dict(n)


def main():
    data=facts()
    name="tools/quest-duty-return/same_zone.py"
    lines=(HERE/"same_zone.py").read_text(encoding="utf8").splitlines()
    diff=[f"diff --git a/{name} b/{name}","new file mode 100644","--- /dev/null","+++ b/"+name,
          f"@@ -0,0 +1,{len(lines)} @@",*["+"+s for s in lines]]
    patch=HERE/"same-zone.patch"
    patch.write_text("\n".join(diff)+"\n",encoding="utf8",newline="\n")
    with TemporaryDirectory(dir=HERE) as tmp:
        for file in (PAIR/"pairs.patch",patch):
            for flag in (["--check"],[]):
                subprocess.run(["git","apply","--no-index",*flag,str(file)],cwd=tmp,check=True,
                               env=dict(os.environ,GIT_CEILING_DIRECTORIES=str(HERE)))
        sys.path.insert(0,str(Path(tmp)/"tools/quest-duty-return"))
        import same_zone
        checks=replay(same_zone,data)
    result=dict(registered=False,live=False,checks=checks,total=sum(checks.values()),quests=data)
    (HERE/"verified.json").write_text(json.dumps(result,ensure_ascii=False,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result["total"],checks)


if __name__=="__main__":
    main()
