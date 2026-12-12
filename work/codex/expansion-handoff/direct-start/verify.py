"""Exercise actual acceptance and next offer with one host session per synthetic character."""
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import json
import shutil
HERE=Path(__file__).resolve().parent
HAND=HERE.parent
WORK=HAND.parent
BASE="ab42a96"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import read,scope,driver


def person(p,level,zone,slot=None):
    return dict(npc=p,level=level,area=zone,slot=slot)


def code(r):
    return "new("+",".join(json.dumps(v) for v in r.values())+")"


def prepare():
    starts={r["quest"]:r for r in read(HAND/"remaining-intros/verified.json")["quests"] if not r["stages"]}
    assert set(starts)=={70065,70427}
    physical={r["quest"]:r for r in b.module(HAND/"duty-physical-entry").inputs()[0] if r["quest"] in starts}
    assert all(v["located"] for v in physical.values())
    report={r["quest"]:r for r in b.module(HAND/"duty-turn-in").build()[0]}
    objectives={r["quest"]:r for r in b.objective_cases(b.module(HAND/"duty-service").bindings()) if r["quest"] in starts}
    rewards={r["id"]:r for r in read(HAND/"duty-reward-quality/verified.json")["rows"]}
    audit=b.module(HAND/"quest-reward-quality-audit")
    ids={70065,70066,70427,70428}
    fields={"IssuerStart","IssuerLocation","ClassJobLevel[0]","ClassJobCategory0","PreviousQuest[0]","PreviousQuest[1]"}
    fields.update(f"QuestListenerParams[{i}].{name}" for i in range(64) for name in ("ActorSpawnSeq","Listener"))
    tc=audit.u.native("Quest",ids,fields)
    levels=audit.u.native("Level",{v["IssuerLocation"] for v in tc.values()}|{9159991,9159993,9159994,9159995},
                          {"Territory","Object","Type"})
    ew=read(WORK/"ew-base/70065-intro/verified.json")
    dt=read(WORK/"dt-base/70427-intro/verified.json")
    assert ew["bind"]==[9159991,9159993,9159994,9159995] and ew["create"]==[1038053]
    assert [(v["quest"],v["scene"],v["cut"]) for v in ew["cuts"]]==[(70065,11,2815),(70066,1,2816)]
    assert ew["returnArea"]["slot"]==10 and ew["report"]["scene"]==report[70065]["scene"]==13
    assert dt["opening"]==dict(scene=2,image=1250,content=92) and dt["reward"]["scene"]==report[70427]["scene"]==16
    assert [(q,s,c) for q,s,_,c in dt["cutscenes"] if q==70427]==[(70427,1,3300),(70427,15,3301)]
    assert dt["options"]==[[v["item"],v["count"]] for v in rewards[70427]["optionalItems"]] and dt["wind"]["quest"]==0
    assert not any(v["hq"] for v in rewards[70427]["optionalItems"])
    for n in ids:
        src=(ew if n<70427 else dt)["quests"][str(n)]
        assert tc[n]["IssuerStart"]==src["issuer"]
        assert (src["accepted"] if n<70427 else src["acceptScene"])==(2 if n==70427 else 1)
    out=[]
    lines=[]
    for q,r in starts.items():
        c=report[q]
        leg=physical[q]
        obj=objectives[q]
        assert c["eligible"] and c["wind"]==0 and c["zero"] and c["needsZero"] and c["after"]==255
        assert all(c[k]==leg[k] for k in ("stage","cfc","content","zone","slot","areaSlot","area"))
        assert obj["candidate"] and len(obj["texts"])==6
        visits=[]
        early=q==70065
        for k,n in zip((q,q+1),(r["start"],r["next"]),strict=True):
            t=tc[k]
            assert n["id"]==k and n["previous"]==[k-1] and t["PreviousQuest[0]"]==k-1 and not t["PreviousQuest[1]"]
            assert n["minimum"]==t["ClassJobLevel[0]"]==(90 if early else 93)
            assert t["ClassJobCategory0"]==142 and t["IssuerStart"]==n["actor"] and t["IssuerLocation"]==n["level"]
            issue=person(n["actor"],n["level"],n["zone"])
            assert levels[n["level"]]==dict(Type=8,Object=n["actor"],Territory=n["zone"])
            issuer_rows=[(i,t[f"QuestListenerParams[{i}].ActorSpawnSeq"]) for i in range(64)
                         if n["actor"]==t[f"QuestListenerParams[{i}].Listener"]]
            assert issuer_rows==([(6,1)] if k==70065 else [])
            bindings=[]
            if k==70065:
                for i,level in enumerate([9159991,9159993,9159994,9159995]):
                    v=levels[level]
                    assert v["Territory"]==957 and v["Type"]==8 and t[f"QuestListenerParams[{i}].Listener"]==v["Object"]
                    assert t[f"QuestListenerParams[{i}].ActorSpawnSeq"]==0
                    bindings.append(person(v["Object"],level,957,i))
            created=[1038053] if k==70065 else []
            movies={70066:[2816],70427:[3300]}.get(k,[])
            scene=2 if k==70427 else 1
            prompt=leg["expected"] if k==q else None
            if prompt:assert prompt["scene"]==scene and prompt["content"]==leg["content"]
            def arr(seq):return "["+",".join(str(s) for s in seq)+"]"
            cast=f"new({scene},{arr(map(code,bindings))},{arr(created)},{arr(movies)})"
            opening=code(prompt) if prompt else "null"
            lines.append(f"        [{k}]=new({k-1},{code(issue)},{cast},{opening}),")
            visits.append(dict(issuer=issue,scene=scene,bound=bindings,created=created,movies=movies))
        assert not rewards[q]["items"] and rewards[q]["gil"]==(4839 if early else 5111)
        out.append(dict(**c,prior=q-1,minimum=r["start"]["minimum"],following=q+1,visits=visits,
                        door=leg["obj"],prompt=leg["expected"],goal=obj["todo"],texts=obj["texts"],candidate=obj["candidate"],
                        before=11 if early else 15,movie=2815 if early else 3301,gil=rewards[q]["gil"],
                        options=rewards[q]["optionalItems"]))
    return out,lines


def run():
    cases,lines=prepare()
    patch=driver.patch(HERE,"direct.patch","DirectJourney.cs.in",lines)
    prefix=read(HAND/"contact-settlement/verified.json")["patches"][:-1]
    stack=[WORK/p for p in prefix]+[HAND/"duty-evidence/objective-win.patch",HAND/"duty-physical-entry/physical.patch",patch]
    scope.BASE=scope.full.BASE=BASE
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        book={q["questId"]:q for q in read(tree/driver.BOOK/"complete.json")["quests"]}
        for c in cases:
            for n in (c["quest"],c["following"]):
                assert book[n]["requirements"]["previous"]==[n-1] and book[n]["level"]==c["minimum"]
        (tree/"direct.json").write_text(json.dumps(cases),encoding="utf8")
        shutil.copyfile(WORK/"ew-base/70284-service/BeforeChain.cs.in",tree/"src/Reimagined.Runs/BeforeChain.cs")
    extra=["data/jobs","data/original-client/items","data/original-client/charamake-tc.json",
           driver.BOOK/"quest-exp.json",driver.BOOK/"playable.json"]
    result=driver.replay(HERE,BASE,stack,setup,extra)
    assert result["paid"]==result["following"]==5 and result["targets"]==30
    proof=dict(base=BASE,live=False,registered=False,synthetic=True,patches=[p.relative_to(WORK).as_posix() for p in stack],result=result)
    (HERE/"verified.json").write_text(json.dumps(proof,indent=1)+"\n",encoding="utf8",newline="\n")
    print({k:v for k,v in result.items() if k!="paths"})


if __name__=="__main__":
    if not __debug__:raise RuntimeError("Assertions required")
    run()
