"""Apply the guard last over the original stack and instrument its synthetic probe."""
from pathlib import Path
from tempfile import TemporaryDirectory
import inspect, difflib, importlib.util, io, json, subprocess, sys, zipfile
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
SB=HERE.parent
WORK=SB.parent
HAND=WORK/"expansion-handoff"
REPLAY=SB/"68089-replay"
BASE="63e94e3509060dc06a560b624079c3ef10094ade"


def once(text,old,new):
    assert text.count(old)==1,old
    return text.replace(old,new)


def collect():
    out=""
    for file,name,quest in [(HAND/"multi-talk-handoff/dispatch.patch","GroupDialogue","e?.Talk?.Quest ?? 0"),
                            (REPLAY/"bridge.patch","TwoDutyRoute","TwoDutyRoute.Quest")]:
        path="src/Reimagined.Runs/"+name+".cs"
        lines=file.read_text(encoding="utf8").splitlines(keepends=True)
        assert lines[3].strip()=="+++ b/"+path and all(s.startswith("+") for s in lines[5:])
        raw="".join(s[1:] for s in lines[5:])
        guarded=once(raw,'            if (!enabled) return Refuse("talk",id,"off");\n','')
        guarded=once(guarded,'bool enabled=false) =>\n        store.Mutate(',
                     'bool enabled=false)\n    {\n        if (!enabled) return Refuse("talk",'+quest+',"off");\n        return store.Mutate(')
        guarded=once(guarded,'        });\n}', '        });\n    }\n}')
        if name=="GroupDialogue":
            guarded=once(guarded,"A blocked or rejected response","When enabled, a blocked or rejected response")
        out+=f"diff --git a/{path} b/{path}\n"
        out+="".join(difflib.unified_diff(raw.splitlines(True),guarded.splitlines(True),"a/"+path,"b/"+path,n=2))
    return out


def instrument():
    text=(REPLAY/"Probe.cs").read_text(encoding="utf8")
    text=once(text,'int checks=0,serial=0,bad=0;', 'int checks=0,serial=0,bad=0;\n'+(HERE/"Probe.cs").read_text(encoding="utf8"))
    text=once(text,'    Test(!s.TwoDutyStage(Op(),e.Attempt,e).Accepted,"off request");\n','')
    text=once(text,'    var ack=s.TwoDutyStage(ticket,e.Attempt,e,true);',
        '''    Guard(()=>s.TwoDutyStage(ticket,e.Attempt,e),()=>s.TwoDutyStage(ticket,e.Attempt,e,false));
    var ack=s.TwoDutyStage(ticket,e.Attempt,e,true);''')
    text=once(text,'    var ack=svc.GroupDialogueConfirmed(Op(),100+count,proof,true);',
        '''    var ticket=Op();
    Guard(()=>svc.GroupDialogueConfirmed(ticket,100+count,proof),()=>svc.GroupDialogueConfirmed(ticket,100+count,proof,false));
    var ack=svc.GroupDialogueConfirmed(ticket,100+count,proof,true);''')
    return once(text,'new {checks,bad,progress','new {guardCalls,checks,bad,progress')


# E26-live2 touched only 65939/2 in definitions-e25d: two nonterminal
# interactions with 2001260 and one deduplicated target at level 3929792.
OLD="bf9635caf37aceaac80c8d469ab1f90b49c5a0e829ee02b95b8f5f96f80530ab"
LIVE2="cb11a72a78e3f95847b7f8e4a7a8a060652ea86fe7dd6581dd216cd0be22dffc"


def reviewed_prepare(seven,seen):
    assert seven.READ(HAND/"multi-talk-audit/verified.json")["fullDigest"]==OLD
    assert '"'+LIVE2+'"' in (HAND/"duty-finish/verify.py").read_text(encoding="utf8")
    def require_reviewed(report,book):
        rows=seven.READ(book/"catalog.json")
        if report["sha256"] not in {OLD,LIVE2} or rows["registered"] is not False or len(rows["quests"])!=5239:
            raise ValueError("unreviewed book: "+report["sha256"])
        seen.append(report["sha256"])
    # Only replace the digest predicate in this invocation's private module.
    src=once(inspect.getsource(seven.prepare),
        'assert report["sha256"]==READ(HAND/"multi-talk-audit/verified.json")["fullDigest"]',
        'require_reviewed(report,book)')
    namespace=dict(vars(seven),require_reviewed=require_reviewed)
    exec(compile(src,"<68089-reviewed-prepare>","exec"),namespace)
    seven.prepare=namespace["prepare"]


def isolated_setup(bridge,seen):
    def setup(tree):
        original=bridge.module
        def load(name,path):
            handoff=original(name,path)
            if path==HAND/"multi-talk-handoff/verify.py":
                child=handoff.module
                def nested(key,file):
                    mod=child(key,file)
                    if file==HAND/"multi-talk-rules/verify.py":
                        reviewed_prepare(mod,seen)
                    return mod
                handoff.module=nested
            return handoff
        bridge.module=load
        try:
            bridge.prep(tree)
        finally:
            bridge.module=original
    return setup


def main():
    seen=[]
    patch=HERE/"off-guard.patch"
    assert patch.read_text(encoding="utf8")==collect()
    spec=importlib.util.spec_from_file_location("bridge",REPLAY/"verify.py")
    bridge=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bridge)
    bridge.BASE=BASE
    plan=bridge.module("baseplan",HAND/"multi-talk-handoff/verify.py")
    extra=["data/jobs","data/original-client/items","data/original-client/charamake-tc.json",
           bridge.driver.BOOK/"quest-exp.json",bridge.driver.BOOK/"playable.json","data/original-client/travel","config/travel/flight.json"]
    with TemporaryDirectory(dir=HERE) as loc:
        tmp=Path(loc)
        (tmp/"Probe.cs").write_text(instrument(),encoding="utf8")
        original=HAND/"flight-currents/flight-currents.patch"
        target="src/Reimagined.Runs/ClientTravel.cs"
        with zipfile.ZipFile(io.BytesIO(subprocess.check_output(["git","archive","--format=zip",BASE,target],cwd=bridge.ROOT))) as z:
            crlf=b"\r\n" in z.read(target)
        cs=original.read_bytes().replace(b"\r\n",b"\n")
        boundary=cs.index(b"diff --git ",10)
        hunk=cs[:boundary]
        if crlf:
            hunk=b"".join(line.replace(b"\n",b"\r\n") if line[:1] in (b"+",b"-",b" ") and not line.startswith((b"+++",b"---")) else line
                          for line in hunk.splitlines(keepends=True))
        flight=tmp/"local-flight.patch"
        flight.write_bytes(hunk+cs[boundary:])
        stack=plan.PATCHES+[SB/"duties/cfc-247.patch",SB/"duties/cfc-239.patch",bridge.SOURCE/"route.patch",flight,REPLAY/"bridge.patch",patch]
        result=bridge.driver.replay(tmp,BASE,stack,isolated_setup(bridge,seen),extra)
    assert result["guardCalls"]==20 and result["change"]==7500
    assert len(seen)==1
    report=dict(fullDigest=seen[0],base=BASE,registered=False,live=False,synthetic=True,result=result,
                order=[(original if p==flight else p).relative_to(WORK).as_posix() for p in stack])
    (HERE/"verified.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf8",newline="\n")
    print(result)


if __name__=="__main__":
    main()
