"""One clean build, one disabled 5,239-quest book, one dispatch rule for all identified groups."""
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
HAND=HERE.parent
WORK=HAND.parent
ROOT=WORK.parents[1]
ARR=WORK/"arr-post"
SEVEN=HAND/"multi-talk-rules"
MOG=WORK/"hw-base/mog-dialogues"
FLAGS=HAND/"multi-talk-flags"
BASE="8b1272449130708655bd46a0e8ee8e19270d261f"
sys.path.insert(0,str(FLAGS))
import driver

def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(spec)
    sys.modules[name]=m
    spec.loader.exec_module(m)
    return m


def read(p):return json.loads(p.read_bytes())


PATCHES=[ARR/"five-sages/five.patch",ARR/"three-talks/three.patch",ARR/"two-talks/pair.patch",
         MOG/"independent.patch",MOG/"mog.patch",MOG/"counters.patch",FLAGS/"flags.patch",
         SEVEN/"talk.patch",SEVEN/"counters.patch",HERE/"dispatch.patch"]


def setup(tree):
    seven=module("supplement",SEVEN/"verify.py")
    seven.BASE=BASE
    groups=seven.facts()
    assert {str(k):v for k,v in groups.items()}==read(SEVEN/"verified.json")["groups"]
    seven.prepare(tree,groups)
    project=sys.modules["project"]
    audit=module("flag_check",FLAGS/"audit.py")
    checked=audit.check()
    assert checked==read(FLAGS/"evidence.json")
    raw=read(tree/"whole/export/catalog.json")
    overlay=module("counters_7",tree/"tools/quest-proposals/group_counters.py")
    with7=overlay.project(raw,groups,enabled=True)
    mog=module("counters_mog",tree/"tools/quest-proposals/mog_counters.py")
    updated=mog.project(with7,enabled=True)
    changed={a["questId"] for a,b in zip(raw["quests"],updated["quests"],strict=True) if a!=b}
    assert changed==set(seven.NAMES)|{67159}
    assert not updated["registered"] and len(raw["quests"])==len(updated["quests"])==5239
    project.write(tree/driver.BOOK/"complete.json",updated)
    project.write(tree/"roles.json",role_matrix(project,checked))
    people={}
    def put(k,seq,p):
        key=(k,seq,p["npc"])
        assert key not in people
        people[key]=p
    for k,v in groups.items():
        for p in v["people"]:put(k,v["seq"],p)
    for p in read(MOG/"verified.json")["evidence"]["contacts"]:
        put(67159,1,dict(p,territory=400,bound=[5888314,5888313] if p["scene"]==5 else []))
    for p in read(ARR/"five-sages/verified.json")["simulatedContacts"]:put(66711,1,dict(p,level=p["instance"]))
    for k,m in read(ARR/"three-talks/verified.json")["native"].items():
        for p in m["plan"]["people"]:put(int(k),m["plan"]["sequence"],dict(p,level=p["instance"]))
    for p in read(HAND/"multi-talk-evidence/verified.json")["results"]["65855"]["people"]:
        put(65855,2,dict(p,territory=p["layout"]["Territory"],scene=p["sceneCandidates"][0]))
    for p in read(WORK/"hw-base/multi-talk-placements/verified.json")["targets"]:
        if p["quest"] in (67189,68816,69987):put(p["quest"],p["sequence"],dict(p,level=p["instance"],scene=-1))
    plans=[]
    for row in read(HAND/"multi-talk-audit/verified.json")["rows"]:
        if row["tag"]!="independent-first":continue
        q=row["quest"]
        s=row["seq"]
        members=[]
        for case in row["tests"]:
            npc=case["npc"]
            p=people.pop((q,s,npc))
            flag,=[v for v in checked["rows"] if (v["quest"],v["seq"],v["npc"])==(q,s,npc)]
            assert p.get("counter",flag["counter"])==flag["counter"]
            members.append(dict(npc=npc,level=p["level"],territory=p["territory"],scene=p["scene"],
                           counter=flag["counter"],bit=flag["bit"],bound=p.get("bound",[]),created=p.get("created",[])))
        plans.append(dict(quest=q,seq=s,after=case["next"],members=members))
    assert not people and len(plans)==18
    project.write(tree/"plans.json",plans)


def role_matrix(project,checked):
    jobs=project.rows("ClassJob",["Abbreviation"],set(range(1,43)))
    cats=project.rows("ClassJobCategory",[v["Abbreviation"] for v in jobs.values()],{4,26,29,96,130,142})
    result={}
    for k in sorted({x["quest"] for x in checked["rows"]}):
        req=read(ROOT/f"data/story/quests/quests/{k}.json")["requirements"]
        category=cats[req["classJobCategory"]["id"]]
        result[k]=[i for i,j in jobs.items() if category[j["Abbreviation"]]]
    return result


def main():
    paths=["data/jobs","data/original-client/items","data/original-client/charamake-tc.json",
           driver.BOOK/"quest-exp.json",driver.BOOK/"playable.json"]
    result=driver.replay(HERE,BASE,PATCHES,setup,paths)
    data=dict(base=BASE,registered=False,live=False,patches=[dict(path=p.relative_to(WORK).as_posix(),
        sha256=sha256(p.read_bytes().replace(b"\r\n",b"\n")).hexdigest()) for p in PATCHES],result=result)
    (HERE/"verified.json").write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf8",newline="\n")
    print(result)


if __name__=="__main__":
    main()
