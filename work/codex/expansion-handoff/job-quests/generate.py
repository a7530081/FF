"""Build static job definitions from the local TC story projections; verify identity and prerequisites on EXD."""
from collections import Counter,defaultdict
import importlib.util
import json
from pathlib import Path
import re,subprocess,sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
CODEX=ROOT/"work/codex"
sys.path.insert(0,str(CODEX/"hw-base/routes"))
import audit as tc
def read(p):return json.loads(p.read_bytes())
def module(path,name):
    spec=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
npc=module(CODEX/"hw-base/01-definitions/generate.py","hw_defs").npc
jobs={"MCH":1,"DRK":1,"AST":1,"SAM":2,"RDM":2,"BLU":2,"GNB":3,"DNC":3,"SGE":4,"RPR":4,"VPR":5,"PCT":5}
leadins={"MCH":67645,"DRK":67646,"AST":67659}
TARGET="data/original-client/quests/proposals/new-job-definitions.json"
def existing_catalogs():
    seen=defaultdict(set)
    def collect(name,doc):
        if not isinstance(doc,dict):return
        for v in doc.get("quests",[]):
            if isinstance(v,dict) and {"questId","steps","requirements","rewards","issuer","receiver"}<=v.keys():
                seen[v["questId"]].add(name)
    folder=ROOT/"data/original-client/quests"
    for p in [*folder.glob("playable*.json"),folder/"definitions-e25d.json",folder/"definitions-e25c.json",*folder.glob("proposals/**/*.json")]:collect(str(p.relative_to(ROOT)),read(p))
    paths=subprocess.check_output(["git","ls-files","work/codex/*"],cwd=ROOT).decode().splitlines()
    for rel in paths:
        if not rel.endswith(".patch") or "/job-quests/" in rel:continue
        p=ROOT/rel
        if not p.is_file():continue
        for block in p.read_bytes().split(b"diff --git ")[1:]:
            header=block.split(b"\n",1)[0]
            if b"data/original-client/quests/" not in header or not header.rstrip().endswith(b".json") or b'"questId"' not in block or b'"requirements"' not in block:continue
            # All existing standalone loadable proposals are complete new JSON files.
            if b"--- /dev/null" not in block[:800]: continue
            text=b"\n".join(l[1:] for l in block.splitlines() if l.startswith(b"+") and not l.startswith(b"+++"))
            collect(rel,json.loads(text))
    return seen
def build():
    sys.path.insert(0,str(CODEX/"systems/solo-round2"))
    from native import rows
    codes=["GLA","CRP",*jobs]
    categories=rows("ClassJobCategory",codes)
    sources=existing_catalogs()
    selector=read(ROOT/"tools/story/tc-layout.json")["sheets"]["Quest"]["fields"]
    physical={(t,o):n for n,t,o,_ in tc.sheets.named_columns(tc.EXD,"Quest",None)[1]}
    names={physical[tuple(v)]:k for k,v in selector.items() if k in ("Name","Id","PreviousQuestJoin","ClassJobLevel.0","Expansion") or k.startswith("PreviousQuest.")}
    quest={i:{names[k]:v for k,v in d.items() if k in names} for i,d in tc.sheet("Quest",set(names)).items()}
    defs=[];matrix=[];existing={}
    for job,intro in jobs.items():
        chain=read(ROOT/f"data/story/jobquests/{job}.json")["chain"]
        ids=[v["id"] for v in chain]
        if job in leadins:
            assert leadins[job] in [p["id"] for p in chain[0]["previousQuests"]]
            ids.insert(0,leadins[job])
        assert all(not r["alternatives"] for r in chain)
        for i in ids:
            raw=read(ROOT/f"data/story/quests/quests/{i}.json")
            req=raw["requirements"];native=quest[i]
            previous=[p["id"] for p in req["previousQuests"]]
            nativeprev=[native[f"PreviousQuest.{j}"] for j in range(3) if native[f"PreviousQuest.{j}"]]
            assert previous==nativeprev
            level=req["classJobLevel"];exp=raw["expansion"]["id"];join=req["previousQuestJoinMeaning"]
            assert (native["Name"],native["Id"],native["Expansion"],native["ClassJobLevel.0"])==(raw["name"],raw["nativeId"],exp,level)
            assert {0:"unknown",1:"all",2:"any"}.get(native["PreviousQuestJoin"],"unknown")==join
            row=dict(job=job,quest=i,introduced=intro,sheetExpansion=exp,level=level,previous=previous,join=join,
                     category=req["classJobCategory"]["name"],leadIn=i==leadins.get(job),nativeJobFlags=categories[req["classJobCategory"]["id"]],sources=sorted(sources.get(i,())))
            matrix.append(row)
            if row["sources"]:
                existing[i]=row["sources"]
                continue
            issuer=npc(raw["issuer"]);receiver=npc(raw["target"]);obj=raw["objectives"]
            grouped=defaultdict(list)
            for t in obj["todos"]:grouped[t["completesSeq"]].append(t)
            listeners={s["seq"]:s["listeners"] for s in obj["sequences"]}
            steps=[]
            for seq in sorted(({k for k in grouped if k is not None}|set(listeners)|{0,255})):
                ts=grouped[seq]
                n={};e={};kind="unresolved"
                for t in ts:
                    for a in t["targets"]:
                        id_=a["id"];ps=[p for p in t.get("levelDetails",[]) if p and p.get("object")==id_]
                        for p in ps or [{}]:
                            if a["kind"]=="ENpcResident":n[id_,p.get("levelId")]=npc(dict(a,placement=p))
                            if a["kind"]=="EObj":e[id_,p.get("levelId")]=dict(eobjId=id_,levelRow=p.get("levelId"),territoryId=p.get("territoryId"))
                if seq in (0,255):
                    kind="accept" if seq==0 else "report";edge=issuer if seq==0 else receiver
                    n[edge["enpcBaseId"],edge["levelRow"]]=edge
                elif n and not e and all(t["targets"] and all(a["kind"]=="ENpcResident" for a in t["targets"]) and re.fullmatch(r"(?:與|和)[^，。、；！？\n]+(?:對話|交談)。?",t["text"]) for t in ts):kind="talk"
                steps.append(dict(seq=seq,type=kind,targetEnpc=list(n.values()),targetEobj=list(e.values()),kills=[],scenes=[],interactions=[],
                    todos=[dict(index=t["index"],text=t["text"],qty=t["qty"]) for t in ts]))
            rw=raw["rewards"]
            defs.append(dict(questId=i,nativeId=raw["nativeId"],name=raw["name"],level=level,job=job,enabled=False,clientEvidenceComplete=False,
                requirements=dict(categoryName=row["category"],categoryId=req["classJobCategory"]["id"],previous=previous,previousJoin=join,startClassJobId=(req["startClassVariant"] or {}).get("classJobId"),
                   classJobLevel2=req["classJobLevel2"],classJobRequired=req["classJobRequired"],questLock=req["questLock"],acceptChecks=req["acceptChecks"]),
                issuer=issuer,receiver=receiver,steps=steps,unassignedTodo=[t["index"] for t in grouped[None]],rewards={k:rw[k] for k in ("gil","expFactor","items","optionalItems")},
                capabilities=[name for name,found in (("quest-battle",raw["content"]["questBattles"]),("instance-duty",raw["content"]["instanceContent"]),("cutscene",raw["cutscenes"])) if found],questBattles=[dict(questBattleId=b["questBattleId"]) for b in raw["content"]["questBattles"]],
                instances=[dict(cfcId=r["cfcId"]) for r in raw["content"]["instanceContent"]]))
    assert len(matrix)==len({v["quest"] for v in matrix})
    return dict(quests=defs,registered=False),matrix
def main():
    doc,matrix=build()
    lines=json.dumps(doc,ensure_ascii=False,indent=1).splitlines()
    (HERE/"job-quests.patch").write_text(f"diff --git a/{TARGET} b/{TARGET}\nnew file mode 100644\n--- /dev/null\n+++ b/{TARGET}\n@@ -0,0 +1,{len(lines)} @@\n"+"".join("+"+l+"\n" for l in lines),encoding="utf8",newline="\n")
    (HERE/"scope.json").write_text(json.dumps(matrix,ensure_ascii=False,indent=1)+"\n",encoding="utf8",newline="\n")
    print("scope",len(matrix),"new",len(doc["quests"]),Counter(x["job"] for x in matrix),Counter(s["type"] for q in doc["quests"] for s in q["steps"]))
if __name__=="__main__":main()
