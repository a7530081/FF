"""From an accepted quest through trusted synthetic observations to one completion, no listeners."""
from hashlib import sha256
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import zipfile

HERE=Path(__file__).resolve().parent
SB=HERE.parent
WORK=SB.parent
ROOT=WORK.parents[1]
HAND=WORK/"expansion-handoff"
SOURCE=SB/"68089-route"
BASE="1759dd91e89005a7bf62f7a7a9dc438dddbfaa64"
sys.path.insert(0,str(HAND/"multi-talk-flags"))
import driver


def read(path):return json.loads(path.read_bytes())


def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    obj=importlib.util.module_from_spec(spec)
    sys.modules[name]=obj
    spec.loader.exec_module(obj)
    return obj


def prep(tree):
    handoff=module("multi_contact",HAND/"multi-talk-handoff/verify.py")
    handoff.BASE=BASE
    handoff.setup(tree)
    import project
    route=module("observation",tree/"tools/sb-quest-observations/68089/rule.py")
    previous=read(SOURCE/"verified.json")
    rows=previous["fixture"]
    assert len(rows)==5
    plan=read(tree/driver.BOOK/"complete.json")
    q,=[q for q in plan["quests"] if q["questId"]==68089]
    assert q["enabled"] is False and not plan["registered"]
    assert [s["type"] for s in q["steps"]]==["accept"]+["unresolved"]*4+["talk"]*3+["report"]
    path=tree/"data/original-client/proposals/sb-duties"
    events=[]
    for i,r in enumerate(rows,1):
        assert route.gate(68089,i,10,21,r) is None
        assert route.gate(68089,i,10,21,r,enabled=True) is True
        e=dict(owner=str(r["actor"]),quest=r["quest"],seq=r["sequence"],attempt=r["attempt"],flag1=r["flag1"])
        if i in (1,3):
            v=r["registered"]
            c=v["cfc"]
            contract=read(path/f"contracts/68089/{c}.json")
            duty=read(path/f"duties/cfc-{c}.json")["duty"]
            assert contract["registered"] is False and contract["clearSequence"]==[i]
            assert contract["partySize"]==duty["totalPlayers"]==(4 if i==1 else 8)
            assert contract["territory"]==v["territory"]==duty["territoryType"]
            assert r["content"]==duty["instanceContentRow"] and c==duty["cfc"]
            tickets={}
            for name in ("registered","entered","result"):
                t=r[name]
                tickets[name]=dict(owner=str(t["actor"]),quest=t["quest"],seq=t["sequence"],attempt=t["attempt"],
                                   instance=t["instance"],cfc=t["cfc"],territory=t["territory"])
            e.update(source=5010000,territory=v["territory"],duty=dict(**tickets,instanceContent=r["content"],won=r["cleared"]))
        elif i in (2,4):
            e.update(source=r["source"],territory=r["zone"],kind=r["kind"],observedArea=r["observedAreaEvent"])
        else:
            e.update(source=r["source"],territory=r["zone"],level=r["layout"],scene=r["scene"],
                     sceneConfirmed=r["talkCompleted"],priorCounter=r["ui8al"])
        events.append(e)
    raw=read(ROOT/"data/story/scenes/68089.json")
    root=ROOT.parent/"nj4h96"
    source=(root/raw["source"]["raw"]).resolve()
    assert (root/"raw/luac").resolve() in source.parents
    assert sha256(source.read_bytes()).hexdigest()==previous["sha256"]
    from luab_decode import parse,iter_protos
    callbacks=module("prior_binding",SOURCE/"callbacks.py")
    assert callbacks.inspect(source.read_bytes())
    from generate import prior
    native=prior.native
    funcs={f.path:f for f in iter_protos(parse(source.read_bytes()))}
    roles={}
    for n,want in ((0,"QuestOffer"),(1,"QuestAccepted"),(16,"Talk"),(45,"PathWalkOut"),(57,"QuestReward"),(58,"PlayCutScene")):
        f,=native.registered(funcs,"OnScene%05d"%n)
        calls=callbacks.instructions(f)
        roles[n]=[i for i,(op,a,b,c) in enumerate(calls) if op=="SELF" and c==want]
        assert roles[n]
        if n in (16,45,57):
            assert any("_LYSE_" in str(c) for c in f.consts)
        if n==57:
            assert any(i>roles[n][0] and op=="SELF" and c=="QuestCompleted" for i,(op,a,b,c) in enumerate(calls))
    pcs={}
    for name,start in [("IsAcceptEvent",344),("IsAnnounce",362)]:
        f,=native.registered(funcs,name)
        op=callbacks.instructions(f)
        assert op[start:start+3]==callbacks.seq(7,start+90)
        assert op[start+3:start+23]==[
            ("GETTABLE",7,0,"ACTOR7"),("EQ",0,3,7),("JMP",0,start+24,0),("LOADK",7,1,0),
            ("SELF",8,1,"GetQuestUI8AL"),("MOVE",10,5,0),("CALL",8,3,2),("LE",0,7,8),
            ("JMP",0,start+14,0),("LOADBOOL",9,0,0),("RETURN",9,2,0),("SELF",9,1,"GetQuestBitFlag8"),
            ("MOVE",11,5,0),("LOADK",12,1,0),("CALL",9,4,2),("EQ",1,9,False),("JMP",0,start+21,0),
            ("LOADBOOL",9,0,1),("LOADBOOL",9,1,0),("RETURN",9,2,0)]
        assert op[start+18][3] is False
        pcs[name]=start+14
    fields=project.fields()
    tc=project.rows("Quest",fields,{68089})[68089]
    args={tc[f"QuestParams[{i}].ScriptInstruction"]:tc[f"QuestParams[{i}].ScriptArg"] for i in range(50)}
    assert [args["ACTOR"+str(i)] for i in (0,7,20)]==[1021724,1020356,1021728]
    assert [tc[f"TodoParams[{i}].ToDoLocation[0]"] for i in (4,9,10)]==[6870785,6870785,6870806]
    levels=project.rows("Level",["Territory","Object","Type"],{6870716,6870785,6870806})
    assert [(v["Territory"],v["Object"],v["Type"]) for _,v in sorted(levels.items())]==[
         (621,1021724,8),(621,1020356,8),(635,1021728,8)]
    assert tc["GilReward"]==7500 and tc["OtherReward"]==2
    assert project.rows("QuestRewardOther",["Name"],{2})[2]["Name"]=="風脈泉"
    assert project.rows("AetherCurrent",["Quest"],{2818158})[2818158]["Quest"]==68089
    group=project.rows("AetherCurrentCompFlgSet",["Territory","AetherCurrents[0]"],{11})[11]
    assert group=={"Territory":621,"AetherCurrents[0]":2818158},group
    e7=dict(events[-1],seq=7,scene=45)
    project.write(tree/"events.json",events+[e7])
    project.write(tree/"bridge-proof.json",dict(scenePC=roles,seq7BitPC=pcs))


def main():
    baseplan=module("original_plan",HAND/"multi-talk-handoff/verify.py")
    extra=["data/jobs","data/original-client/items","data/original-client/charamake-tc.json",
           driver.BOOK/"quest-exp.json",driver.BOOK/"playable.json","data/original-client/travel","config/travel/flight.json"]
    evidence={}
    def collect(tree):
        prep(tree)
        evidence.update(read(tree/"bridge-proof.json"))
    with TemporaryDirectory(dir=HERE) as tmp:
        # Match only the existing hunk's line endings in git archive, not the newly added files.
        original=HAND/"flight-currents/flight-currents.patch"
        target="src/Reimagined.Runs/ClientTravel.cs"
        with zipfile.ZipFile(io.BytesIO(subprocess.check_output(["git","archive","--format=zip",BASE,target],cwd=ROOT))) as z:
            crlf=b"\r\n" in z.read(target)
        cs=original.read_bytes().replace(b"\r\n",b"\n")
        boundary=cs.index(b"diff --git ",10)
        hunk=cs[:boundary]
        if crlf:
            hunk=b"".join(line.replace(b"\n",b"\r\n") if line[:1] in (b"+",b"-",b" ") and not line.startswith((b"+++",b"---")) else line
                      for line in hunk.splitlines(keepends=True))
        flight=Path(tmp)/"local-flight.patch"
        flight.write_bytes(hunk+cs[boundary:])
        patches=baseplan.PATCHES+[SB/"duties/cfc-247.patch",SB/"duties/cfc-239.patch",SOURCE/"route.patch",flight,HERE/"bridge.patch"]
        result=driver.replay(HERE,BASE,patches,collect,extra)
    data=dict(base=BASE,registered=False,live=False,syntheticDuties=True,realPartyVerified=False,proof=evidence,result=result,
              order=[(original if p==flight else p).relative_to(WORK).as_posix() for p in patches])
    (HERE/"verified.json").write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf8",newline="\n")
    print(result)


if __name__=="__main__":
    main()
