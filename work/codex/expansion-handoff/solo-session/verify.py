"""Replay 33 distinct cases, all with isolated dependencies and a deterministic monotonic host clock."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json,subprocess,sys
HERE=Path(__file__).resolve().parent
CODEX=HERE.parents[1]
patches=[HERE.parent/"r10-roundcheck/waypoints/entrances.patch", CODEX/"arr-post/solo-prompts/prompt.patch",
         HERE.parent/"solo-prompts/solo-prompts.patch",HERE.parent/"director-families/director-families.patch",HERE/"session.patch"]
with TemporaryDirectory(dir=HERE) as t:
    root=Path(t)
    subprocess.run(["git","init","-q"],cwd=root,check=True)
    for p in patches:
        subprocess.run(["git","apply",p],cwd=root,check=True)
    sys.path[:0]=[str(root),str(root/"tools/solo-entrance-observation")]
    from solo_session import SoloSessions,ROUTES
    entries={r["quest"]:r for r in json.loads((root/"tools/solo-entrance-observation/entrances.json").read_bytes())}
    assert len(entries)==len(ROUTES)==33
    clock=[0];mgr=SoloSessions(enabled=True,clock=lambda:clock[0]);disabled=SoloSessions()
    output=[]
    for idx,(q,r) in enumerate(sorted(ROUTES.items()),1):
        e=entries[q]
        c,zone,scene,seq,content=(r[k] for k in ("cfc","zone","scene","sequence","content"))
        src=(q,seq,e["territory"],e["actor"],e["level"],99)
        proto=(q,scene,content)
        inst=1000+idx;director="DIRECTOR_RESULT_ID_INSTANCE_CONTENT"
        finish=(q,seq,c,zone,inst,director,content)
        char=100+idx;wrong=char+10000
        assert not disabled.source(char,1,*src,ttl=20)
        assert not mgr.source(char,1,q,seq,e["territory"],e["actor"],e["level"]+1,99,ttl=20)
        assert mgr.source(char,1,*src,ttl=20) and not mgr.source(char,2,*src,ttl=20)
        assert not mgr.answer(char,1,True) and not mgr.scene(wrong,1,*proto)
        assert not mgr.scene(char,1,q,scene+1,content) and mgr.scene(char,1,*proto)
        assert not mgr.arrival(char,1,c,zone,inst)
        assert mgr.answer(char,1,False)
        assert not mgr.arrival(char,1,c,zone,inst) and not mgr.result(char,1,*finish)
        assert not mgr.source(char,1,*src,ttl=20)
        assert mgr.source(char,2,*src,ttl=20) and mgr.scene(char,2,*proto) and mgr.answer(char,2,True)
        assert not mgr.answer(char,2,True) and not mgr.result(char,2,*finish)
        assert not mgr.arrival(wrong,2,c,zone,inst) and not mgr.arrival(char,2,c,zone+1,inst)
        assert not mgr.arrival(char,2,c+1,zone,inst) and not mgr.arrival(char,2,c,zone,0)
        assert mgr.arrival(char,2,c,zone,inst) and not mgr.arrival(char,2,c,zone,inst)
        assert not mgr.result(wrong,2,*finish) and not mgr.result(char,1,*finish)
        for pos in range(len(finish)):
            bad=list(finish);bad[pos]="other" if pos==5 else bad[pos]+1
            assert not mgr.result(char,2,*bad)
        assert mgr.result(char,2,*finish) and not mgr.result(char,2,*finish)
        for attempt in (3,4,5):
            assert mgr.source(char,attempt,*src,ttl=20) and mgr.scene(char,attempt,*proto) and mgr.answer(char,attempt,True)
            assert not mgr.arrival(char,attempt,c,zone,inst)
            if attempt==3:
                assert mgr.arrival(char,attempt,c,zone,inst+1000)
                assert mgr.close(char,attempt) and not mgr.close(char,attempt)
                assert not mgr.result(char,attempt,q,seq,c,zone,inst+1000,director,content)
            else:
                if attempt==5:assert mgr.arrival(char,attempt,c,zone,inst+2000)
                clock[0]+=20
                assert not mgr.arrival(char,attempt,c,zone,inst+2000)
                assert not mgr.result(char,attempt,q,seq,c,zone,inst+2000,director,content)
        output.append({"quest":q,"seq":seq,"sourceTerritory":e["territory"],"actor":e["actor"],"level":e["level"],
                       "scene":scene,"cfc":c,"zone":zone,"instance":inst,"recognized":True})
    print(json.dumps(dict(count=len(output),recognized=output,scope="synthetic trusted host observations only"),indent=2))
