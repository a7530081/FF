"""One isolated offline verification. Does not run the game, the server or native scripts."""
from copy import deepcopy
from itertools import product
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from collect import HERE, CODEX, build

HANDOFF=CODEX/"expansion-handoff"
PATCHES=[HANDOFF/"r10-roundcheck/waypoints/entrances.patch",HERE.parent/"solo-prompts/prompt.patch",
         HANDOFF/"solo-prompts/solo-prompts.patch",HANDOFF/"director-families/director-families.patch",
         HANDOFF/"solo-session/session.patch",HERE.parent/"ultima/rules.patch",
         HANDOFF/"ultima-return/return-observation.patch",HERE/"first-outside.patch"]


def fixture():
    events=[
        dict(phase="source",sequence=6,zone=1053,actor=1039201,level=9164247,classLevel=50,ui8al=0,flag1=False),
        dict(phase="scene",scene=24,content=5061),
        dict(phase="answer",yes=True),
        dict(phase="arrival",cfc=867,zone=1052,instance=300),
        dict(phase="result",sequence=6,cfc=867,zone=1052,instance=300,
             family="DIRECTOR_RESULT_ID_INSTANCE_CONTENT",content=5061,outcome="synthetic-unknown"),
        dict(phase="firstOutside",fromZone=1052,fromInstance=300,zone=1053,sequence=6,flag1=False)]
    return [dict(character=1,attempt=2,quest=70058,ordinal=i,tick=i,**row) for i,row in enumerate(events)]


def compare(path,data):
    if not isinstance(data,str):
        data=json.dumps(data,ensure_ascii=False,indent=1,sort_keys=True)+"\n"
    target=HERE/path
    if sys.argv[1:]==["--generate"] and not target.exists():
        with target.open("xb") as stream:stream.write(data.encode())
    if target.read_bytes()!=data.encode():raise ValueError("Review source changes in "+path)


def tests():
    from ultima_probe import stage_six,manual_exit,observe
    events=fixture()
    counts=dict(callbacks=0,manual=0,firstOutside=0,refused=0)
    assert observe(events,ttl=10) is None and observe(events,enabled=1,ttl=10) is None
    for base,ui,flag in product((1039201,1006669,1006670,2002544,2012580,5020000,2011739),
                                (0,1,2,255),(True,False)):
        actual=stage_six(70058,6,base,ui8al=ui,flag1=flag,enabled=True)
        gate=base==1039201 and ui==0 and not flag
        assert actual==(gate or base in (1006669,1006670,2002544,2012580),gate or base==2012580)
        assert stage_six(70058,6,base,ui8al=ui,flag1=flag) is None
        counts["callbacks"]+=1
    assert stage_six(70058,6,1039201,enabled=True) is None
    assert stage_six(70058,7,1039201,enabled=True) is None
    for layout,base,warp in ((9164251,2011729,131468),(9164253,2011739,131469)):
        fields=[1053,layout,base,warp,147,9164270]
        assert manual_exit(*fields) is None and manual_exit(*fields,enabled=True)
        counts["manual"]+=1
        for i in range(6):
            wrong=fields.copy()
            wrong[i]-=1
            assert manual_exit(*wrong,enabled=True) is False
            counts["manual"]+=1
    for outcome,zone,seq,flag in product(("synthetic-win","synthetic-loss","synthetic-unknown"),
                                          (1053,147,212),(6,7,255),(False,True)):
        trial=deepcopy(events)
        trial[4]["outcome"]=outcome
        trial[5].update(zone=zone,sequence=seq,flag1=flag)
        row=observe(trial,ttl=10,enabled=True)
        assert row==dict(recordedOutcome=outcome,observedZone=zone,observedSequence=seq,
                         ifStageSevenAreaEvent=(zone==212 and not flag,True) if seq==7 else None,
                         progression="OPEN")
        counts["firstOutside"]+=1

    def reject(record,ttl=10):
        assert observe(record,ttl=ttl,enabled=True) is None
        counts["refused"]+=1
    reject(events,5)
    reject(events+events[-1:])
    for i in range(6):
        reject(events[:i]+events[i+1:])
        for k in ("character","attempt","quest","ordinal"):
            wrong=deepcopy(events)
            wrong[i][k]+=1
            reject(wrong)
    for i,field,value in (
            (0,"flag1",True),(0,"ui8al",1),(0,"zone",1052),(0,"actor",2012580),(0,"level",9224259),
            (0,"classLevel",49),(1,"scene",25),(2,"yes",False),(3,"zone",1053),(3,"cfc",830),
            (4,"instance",301),(4,"family","other"),(4,"content",20082),(4,"sequence",7),
            (5,"tick",1),(5,"fromZone",1053),(5,"fromInstance",301),(5,"zone",1052),
            (5,"phase","manualExit"),(5,"sequence",7.0),(5,"flag1",1)):
        wrong=deepcopy(events)
        wrong[i][field]=value
        reject(wrong)
    return counts


def main():
    if not __debug__:raise RuntimeError("Enable assertions")
    evidence=build()
    filename="tools/quest-return-observation/ultima_probe.py"
    script=(HERE/"observer.py").read_text(encoding="utf8").splitlines()
    compare("first-outside.patch","\n".join([f"diff --git a/{filename} b/{filename}","new file mode 100644",
            "--- /dev/null","+++ b/"+filename,f"@@ -0,0 +1,{len(script)} @@",*["+"+s for s in script]])+"\n")
    with TemporaryDirectory(dir=HERE) as td:
        root=Path(td)
        for patch in PATCHES:
            subprocess.run(["git","apply","--no-index",str(patch)],cwd=root,check=True,
                           env=os.environ|{"GIT_CEILING_DIRECTORIES":str(HERE)})
        sys.path[:0]=[str(root),str(root/"tools/solo-entrance-observation"),str(root/"tools/quest-return-observation")]
        evidence["syntheticCases"]=tests()
    evidence["syntheticFixture"]=fixture()
    evidence["order"]=[p.relative_to(CODEX).as_posix() for p in PATCHES]
    compare("verified.json",evidence)
    print("Only synthetic observation replay",evidence["syntheticCases"],"progression OPEN")


if __name__=="__main__":main()
