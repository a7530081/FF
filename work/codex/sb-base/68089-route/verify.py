"""Recheck the source then exercise the unapplied proposal in a private temporary directory."""
from collections import Counter
from copy import deepcopy
import importlib.util
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from collect import HERE,build

TARGET="tools/sb-quest-observations/68089"


def fixture():
    out=[]
    for seq in range(1,6):
        common=dict(quest=68089,sequence=seq,actor=10,attempt=21)
        if seq in (1,3):
            cfc,content,zone=(247,56,1146) if seq==1 else (239,20045,679)
            held=common|dict(cfc=cfc,territory=zone,instance=300+seq)
            row=common|dict(flag1=False,registered=held.copy(),entered=held.copy(),result=held.copy(),
                            cleared=True,family="DIRECTOR_RESULT_ID_INSTANCE_CONTENT",content=content)
        elif seq in (2,4):
            row=common|dict(flag1=False,source=5020000,kind=1,zone=727 if seq==2 else 621,observedAreaEvent=True)
        else:
            row=common|dict(flag1=False,source=1020356,zone=621,layout=6870785,ui8al=0,scene=16,talkCompleted=True)
        out.append(row)
    return out


def playback(rule,events):
    checks=Counter()
    def deny(seq,record):
        assert rule.gate(68089,seq,10,21,record,enabled=True) is False
        checks["rejected"]+=1
    for seq,r in enumerate(events,1):
        assert rule.gate(68089,seq,10,21,r) is None
        assert rule.gate(68089,seq,10,21,r,enabled=1) is None
        assert rule.gate(68089,seq,10,21,r,enabled=True) is True
        checks["disabled"]+=2
        checks["acceptedObservation"]+=1
        for field in r:
            deny(seq,{k:v for k,v in r.items() if k!=field})
        for key,value in (("quest",68088),("sequence",seq+1),("actor",11),("attempt",22),
                          ("flag1",True),("flag1",None),("flag1",0)):
            deny(seq,r|{key:value})
        if seq in (1,3):
            for phase in ("registered","entered","result"):
                for key in r[phase]:
                    altered=deepcopy(r)
                    altered[phase][key]+=1
                    deny(seq,altered)
            for field,bad in (("cleared",False),("cleared",1),("content",55),("content",r["result"]["cfc"]),
                              ("family","QUEST_BATTLE"),("family",5010000)):
                deny(seq,r|{field:bad})
            assert rule.director(68089,seq,r["family"],r["content"],False,enabled=True) is True
            assert rule.director(68089,seq,r["family"],r["content"],True,enabled=True) is False
        if seq in (2,4):
            for key,value in (("observedAreaEvent",False),("kind",5),("source",1023616),("zone",679),
                              ("zone",621 if seq==2 else 727)):
                deny(seq,r|{key:value})
        if seq==5:
            for key,bad in (("ui8al",1),("ui8al",False),("source",1021704),("scene",30),("scene",45),
                            ("layout",6870611),("zone",727),("talkCompleted",False)):
                deny(seq,r|{key:bad})
    for seq in range(1,6):
        for cid in (56,55,20045,247,242,239,5010000):
            for bit in (True,False):
                expected=not bit and (seq,cid) in ((1,56),(3,20045))
                assert rule.director(68089,seq,"DIRECTOR_RESULT_ID_INSTANCE_CONTENT",cid,bit,enabled=True) is expected
                checks["director"]+=1
    for seq in (2,4):
        for zone in (621,679,727,1146):
            for bit in (True,False):
                allowed=not bit and (seq,zone) in ((2,727),(4,621))
                assert rule.event(68089,seq,5020000,kind=1,zone=zone,flag1=bit,enabled=True)==(allowed,True)
                checks["territory"]+=1
    for count in (0,1,2,255):
        for bit in (True,False):
            expected=count==0 and not bit
            assert rule.event(68089,5,1020356,ui8al=count,flag1=bit,enabled=True)==(expected,expected)
            assert rule.event(68089,2,1023616,ui8al=count,flag1=bit,enabled=True)==(True,False)
            assert rule.event(68089,3,1023616,ui8al=count,flag1=bit,enabled=True)==(count==0,False)
            checks["talk"]+=3
    for n in rule.SPEC["companions5"]:
        assert rule.event(68089,5,n,enabled=True)==(True,False)
        checks["talk"]+=1
    return dict(checks)


def addition(name,text):
    lines=text.splitlines()
    return "\n".join([f"diff --git a/{name} b/{name}","new file mode 100644","--- /dev/null",
                     "+++ b/"+name,f"@@ -0,0 +1,{len(lines)} @@",*["+"+line for line in lines]])+"\n"


def output(name,text):
    path=HERE/name
    if not path.exists():
        with path.open("xb") as f:f.write(text.encode())
    if path.read_bytes()!=text.encode():raise ValueError("Check changes to "+name)


def main():
    if not __debug__:raise RuntimeError("Enable assertions")
    proposal,proof=build()
    spec=json.dumps(proposal,ensure_ascii=False,indent=1,sort_keys=True)+"\n"
    output("stages.json",spec)
    output("route.patch",addition(TARGET+"/stages.json",spec)+
           addition(TARGET+"/rule.py",(HERE/"rule.py").read_text(encoding="utf8")))
    proof["fixture"]=fixture()
    with TemporaryDirectory(dir=HERE) as temp:
        subprocess.run(["git","apply","--no-index",str(HERE/"route.patch")],cwd=temp,check=True,
                       env=os.environ|{"GIT_CEILING_DIRECTORIES":str(HERE)})
        loc=importlib.util.spec_from_file_location("route68089",Path(temp)/TARGET/"rule.py")
        mod=importlib.util.module_from_spec(loc)
        loc.loader.exec_module(mod)
        assert mod.SPEC==proposal
        proof["checks"]=playback(mod,proof["fixture"])
    output("verified.json",json.dumps(proof,ensure_ascii=False,indent=1,sort_keys=True)+"\n")
    print("Only synthetic gates",proof["checks"],"real progression OPEN")


if __name__=="__main__":main()
