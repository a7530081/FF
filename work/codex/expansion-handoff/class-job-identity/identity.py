"""Reconcile native job identity, R10 field names and the pinned service catalog. No saved state."""
from base64 import b64decode
from collections import Counter
from hashlib import sha256
from pathlib import Path
import gzip
import json
import struct
import sys

HERE=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(HERE.parents[1]/"hw-base/two-step-trades"))
from audit import ROOT, core, native, route, instructions
run=route.run
BASE="e324d3ad29f81f07091389228ef2675d109e8c43"
R10=native.SCHEMA.parents[3]/"modules"
FOCUS={67087,69428}


def dump(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf8",newline="\n")


def git(path):
    return run(["git","show",BASE+":"+path],ROOT)


def records(relative):
    with gzip.open(R10/relative) as stream:
        for line in stream:
            yield json.loads(line)


def reference(sheet,source,key):
    names=[f["name"] for f in core.read(native.SCHEMA/f"{sheet}.json")["fields"]]
    table=core.rows(sheet,names)
    hints={}
    for row in records("jobs/data/"+source+".jsonl.gz"):
        i=row[key]
        assert i not in hints
        hints[i]=row
        ref=row["fields"].copy()
        for name,v in ref.items():
            if isinstance(v,dict):
                assert (i,name)==(162,"Name") and v["contains_control_or_sestring_payload"]
                ref[name]=b64decode(v["raw_base64"],validate=True).decode("utf8")
        assert ref==table[i],(sheet,i)
    assert table.keys()==hints.keys()
    return table,hints


def confirm_scripts(raw):
    # A class check in a scene may change the dialogue without changing the admission rules.
    docs={i:core.read(ROOT/f"data/story/scenes/{i}.json") for i in FOCUS}
    hashes={}
    scripts={}
    for i,s in docs.items():
        path=(ROOT.parent/"nj4h96"/s["source"]["raw"]).resolve()
        assert (ROOT.parent/"nj4h96/raw/luac").resolve() in path.parents
        scripts[i]=path.read_bytes()
        hashes[i]=sha256(scripts[i]).hexdigest()
    matches=[b["quest_id"] for b in records("quests/data/quest_script_bindings.jsonl.gz")
             if b["kind"]=="quest" and b["quest_id"] in FOCUS and b["raw_sha256"]==hashes[b["quest_id"]]
             and Path(b["logical_path"]).stem.lower()==raw[b["quest_id"]]["nativeId"].lower()]
    assert sorted(matches)==sorted(FOCUS)
    refs={(r["raw_sha256"],r["member"]):r for r in records("quests/data/quest_callback_contracts.jsonl.gz")
          if r["raw_sha256"] in hashes.values()}
    proof={}
    for i in sorted(FOCUS):
        fs={f.path:f for f in native.iter_protos(native.parse(scripts[i]))}
        def verified(name):
            f,=native.registered(fs,name)
            r=refs[hashes[i],name]
            assert f.path.replace(".","/")==r["function_prototype_path"]
            assert sha256(struct.pack("<"+"I"*len(f.code),*f.code)).hexdigest()==r["instruction_bytes_sha256"]
            return instructions(f)
        offer,accept,end=[verified(f"OnScene{j:05}") for j in range(3)]
        def find(code,key):
            pc,=[n for n,x in enumerate(code) if x[0]=="SELF" and x[3]==key]
            return pc
        entry=dict(script=docs[i]["source"]["raw"],sha256=hashes[i],offer=find(offer,"QuestOffer"),
                   accepted=find(accept,"QuestAccepted"),reward=find(end,"QuestReward"),completed=find(end,"QuestCompleted"))
        assert entry["completed"]==entry["reward"]+6
        assert docs[i]["defines"]["ACTOR0"]["value"]==raw[i]["issuer"]["id"]
        assert docs[i]["defines"]["ACTOR1"]["value"]==raw[i]["target"]["id"]
        if i==69428:
            assert accept[7:9]==[("SELF",15,1,"GetClassJob"),("CALL",15,2,2)]
            names="WOODWORKER BLACKSMITH ARMOURER GOLDSMITH TANNER WEAVER ALCHEMIST CULINARIAN".split()
            for index,name in enumerate(names):
                j=9+index*3
                assert accept[j:j+2]==[("GETTABLE",16,0,"CLASS_JOB_"+name),("EQ",int(index!=7),15,16)]
                assert j+3+accept[j+2][2]==(33 if index<7 else 34)
            assert accept[33]==("LOADBOOL",14,1,0)
            assert accept[997:999]==[("EQ",0,14,True),("JMP",0,9,0)]
            assert accept[1007]==("JMP",0,8,0)
            assert accept[1002][-1].endswith("_018") and accept[1011][-1].endswith("_019")
            assert accept[833][-1]=="IsQuestCompleted" and accept[834][-1]=="QST_SUBCTS650"
            assert docs[i]["defines"]["QST_SUBCTS650"]["value"]==69425
            event=verified("IsAcceptEvent")
            assert event[5][-1]=="SEQ_FINISH" and event[8][-1]=="ACTOR1" and event[14][-1]=="ACTOR0"
            assert event[11:13]==event[17:19]==[("LOADBOOL",7,1,0),("RETURN",7,2,0)]
            entry.update(dialogue=dict(crafting=accept[1002][-1],other=accept[1011][-1]),at255=["ACTOR1","ACTOR0"])
        proof[i]=entry
    return proof


def inspect():
    tc,hints=reference("ClassJob","jobs","job_id")
    cats,cat_hints=reference("ClassJobCategory","class_job_categories","category_id")
    codes={i:r["Abbreviation"] for i,r in tc.items() if r["Name"] and r["Abbreviation"]}
    assert set(tc)-set(codes)=={0,43,44,45} and set(codes)==set(range(1,43)) and len(set(codes.values()))==42
    assert len(cats)==206
    members={k:[i for i,code in codes.items() if row[code]] for k,row in cats.items()}
    assert all(v==cat_hints[k]["member_job_ids"] for k,v in members.items())
    assert members[35]==list(range(8,19))
    files=set(run(["git","ls-tree","-r","--name-only",BASE,"data/jobs"],ROOT).decode().splitlines())
    manifest=json.loads(git("data/jobs/catalog-manifest.json"))["files"]
    formal=[job["id"] for file in manifest for job in json.loads(git("data/jobs/"+file)).get("jobs",[])]
    assert len(formal)==len(set(formal))==19
    fields=["Name","Expansion","ClassJobCategory0","ClassJobCategory1","ClassJobLevel[0]","ClassJobLevel[1]",
            "ClassJobRequired","ClassJobUnlock"]
    quests={q:r for q,r in core.rows("Quest",fields).items() if r["Name"]}
    assert len(quests)==5239 and set(r["Expansion"] for r in quests.values())==set(range(6))
    identities=[]
    for i,code in codes.items():
        row=tc[i]
        assert hints[i]["name"]==row["Name"] and hints[i]["abbreviation"]==code
        unlock=row["UnlockQuest"]
        lower=code.lower()
        def has(file):return "data/jobs/"+file in files
        identities.append(dict(id=i,code=code,name=row["Name"],parent=row["ClassJobParent"],start=row["StartingLevel"],
            unlock=unlock,unlockExpansion=quests[unlock]["Expansion"] if unlock else None,
            unlockName=quests[unlock]["Name"] if unlock else None,manifest=code in formal,
            actions=has(f"generated/{lower}/actions.json"),curated=has(f"curated/{lower}.json"),
            kit=has(f"curated/{lower}.kit.json"),strategy=has(f"strategies/{lower}.json")))
    assert sum(r["actions"] for r in identities)==31
    assert all(r["manifest"]==(r["actions"] and r["curated"] and r["kit"] and r["strategy"]) for r in identities)
    host={r["id"] for r in identities if r["manifest"]}
    counts={v:Counter(definedOnly=0,partial=0,unavailableOnly=0,category35=0) for v in range(6)}
    unsupported={}
    category35={}
    for q,r in sorted(quests.items()):
        jobs=set(members[r["ClassJobCategory0"]])
        assert jobs
        n=counts[r["Expansion"]]
        n["total"]+=1
        if jobs<=host:n["definedOnly"]+=1
        elif jobs&host:n["partial"]+=1
        else:
            n["unavailableOnly"]+=1
            unsupported[q]=[r["Expansion"],r["ClassJobCategory0"]]
        if r["ClassJobCategory0"]==35:
            assert not any(r[k] for k in ("ClassJobCategory1","ClassJobLevel[1]","ClassJobRequired","ClassJobUnlock"))
            category35[q]=r["ClassJobLevel[0]"]
            n["category35"]+=1
    assert len(category35)==102
    raw={q:core.read(ROOT/f"data/story/quests/quests/{q}.json") for q in FOCUS}
    native_rows=core.rows("Quest",core.fields()+["IssuerLocation","IsRepeatable"],FOCUS)
    proof=confirm_scripts(raw)
    candidates=[]
    for q,r in sorted(native_rows.items()):
        row=core.check_and_project(q,raw[q],r)
        assert not r["IsRepeatable"] and q in category35
        assert [v["type"] for v in row["steps"]]==["accept","report"] and not row["enabled"]
        assert row["requirements"]["previous"]==[67634 if q==67087 else 69385]
        assert not row["requirements"]["acceptChecks"]
        npc=r["IssuerStart"]
        loc=r["IssuerLocation"]
        level,=core.rows("Level",["Type","Object","Territory"],{loc}).values()
        assert level["Type"]==8 and level["Object"]==npc and raw[q]["issuer"]["placement"]["levelId"]==loc
        proof[q].update(issuer=npc,location=loc,territory=level["Territory"],level=category35[q])
        row["steps"][1]["type"]="unresolved"
        row["openReasons"].append("formal-job-unavailable")
        candidates.append(row)
    return dict(base=BASE,jobs=identities,flagsCompared=len(cats)*42,categories=len(cats),counts=counts,
                primaryUnavailable=unsupported,category35=category35,proof=proof),candidates
