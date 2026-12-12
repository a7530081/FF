from collections import Counter
import hashlib
import importlib.util
import json
from pathlib import Path
import re

HERE=Path(__file__).resolve().parent
HANDOFF=HERE.parent
ROOT=HERE.parents[3]
WORK=ROOT/"work/codex"

def module(path, name):
    spec=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m

def read(path):
    return json.loads(path.read_bytes())

def write(path, data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=1)+"\n",encoding="utf8")

def definition():
    patch=(HANDOFF/"job-quests/job-quests.patch").read_text(encoding="utf8").splitlines()
    assert sum(line.startswith("@@") for line in patch)==1
    return json.loads("\n".join(line[1:] for line in patch if line.startswith("+") and not line.startswith("+++")))

def audit():
    family=module(HANDOFF/"director-families/verify.py","family_evidence")
    prompts=module(HANDOFF/"solo-prompts/verify.py","prompt_evidence")
    doc=definition()
    scope={x["quest"]:x for x in read(HANDOFF/"job-quests/scope.json")}
    actions={(x["quest"],x["sequence"]) for x in read(HANDOFF/"job-objectives/evidence.json")}
    remaining={(q["questId"],s["seq"]) for q in doc["quests"] for s in q["steps"] if s["type"]=="unresolved"}-actions
    assert len(scope)==153 and len({v["job"] for v in scope.values()})==12 and len(remaining)==305
    prior={(r["quest"],r["content"]) for r in read(HANDOFF/"director-families/evidence.json")}
    prior.update((r["quest"],r["battle"]) for r in read(WORK/"arr-base/quest-battle-coverage/matrix.json"))
    native={q:x for q,x in family.scan("Quest",[1]+list(range(50,150))) if q in scope}
    battles=dict(family.scan("QuestBattle",[0]))
    instances=dict(family.scan("InstanceContent",[8]))
    finder=dict(family.scan("ContentFinderCondition",[1,2,3,43]))
    system={name:value for _,(name,value) in family.scan("QuestSystemDefine",[0,1])}
    assert native.keys()==scope.keys()
    facts={};unbound=[]
    for quest in doc["quests"]:
        q=quest["questId"]
        args=native[q]
        symbols={k:v for k,v in zip(args[1:51],args[51:]) if re.fullmatch(r"QUESTBATTLE\d+",k)}
        d=read(ROOT/f"data/story/scenes/{q}.json")
        src=d["source"]
        assert d["nativeId"]==args[0] and any(p.endswith("/"+args[0].lower()+".luab") for p in src["gamePath"].split("|"))
        raw=(ROOT.parent/"nj4h96"/src["raw"]).read_bytes()
        assert len(raw)==src["bytes"]
        hook,branches=family.inspect_hook(raw,"QUESTBATTLE0")
        if not branches:
            if symbols or quest["instances"]:
                unbound.append(dict(quest=q,instances=quest["instances"],symbols=symbols,reason="no-matching-result-branch"))
            continue
        assert len(branches)==len(symbols)==1
        branch,=branches
        seq=branch["sequence"]
        content=symbols["QUESTBATTLE0"]
        assert d["defines"]["QUESTBATTLE0"]["value"]==content
        assert system[f"SEQ_{seq}"]==seq
        key=(q,content)
        assert key not in prior and (q,seq) not in actions
        tag=branch["director"]
        if tag==family.QB:
            assert battles[content]==[q]
            cfc=None
            sheet=dict(table="QuestBattle",row=content,owner=q,otherTableCandidate=instances.get(content))
        else:
            assert tag==family.IC and content not in battles
            cfc,=instances[content]
            assert [cid for cid,r in finder.items() if r[1:3]==[1,content]]==[cfc]
            sheet=dict(table="InstanceContent",row=content,cfc=cfc,territory=finder[cfc][0],name=finder[cfc][3])
        prompt=prompts.audit(dict(quest=q,content=content,cfc=cfc),symbols)
        step,=[s for s in quest["steps"] if s["seq"]==seq]
        typ=step["type"]
        assert typ in ("talk","unresolved") and ((q,seq) in remaining)==(typ=="unresolved")
        facts[q]=dict(job=scope[q]["job"],quest=q,sequence=seq,originalType=typ,scene=prompt["scene"],family=tag,
                      content=content,sheet=sheet,targets=[a["enpcBaseId"] for a in step["targetEnpc"]],
                      prompt=prompt,resultProto=hook,resultBranch=branch,
                      resultReadsContent=branch["contentPC"] is not None)
    return facts,unbound

if __name__=="__main__":
    facts,unbound=audit()
    write(HERE/"evidence.json",dict(stages=list(facts.values()),unbound=unbound))
    print(Counter((r["originalType"],r["family"]) for r in facts.values()),unbound)
