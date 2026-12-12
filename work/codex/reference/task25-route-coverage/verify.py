"""Count R10 route evidence only after matching original TC Quest IDs and display names."""
import gzip
import json
import sys
from collections import Counter,defaultdict
from pathlib import Path

HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
ROOT=WORK.parents[1]
R10=ROOT.parent/"FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10/modules"
sys.path[:0]=[str(WORK/"systems/solo-round2"),str(WORK/"sb-base/tools")]
from native import rows
from routes import scan


def records(path):
    with gzip.open(R10/path,"rt",encoding="utf8") as stream:
        for line_number,text in enumerate(stream,1):
            yield line_number,json.loads(text)


def main():
    native={q:(name,v) for q,(name,v) in scan("Quest",[0,2]) if name}
    seen=set()
    by_version=defaultdict(Counter)
    flags=Counter()
    focus={}
    without=[]
    for line,r in records("quest_execution/data/quest_progress_execution.jsonl.gz"):
        q=r["quest_id"]
        if q not in native:
            continue
        name,v=native[q]
        assert q not in seen and name==r["name_tc"]
        seen.add(q)
        state=r["official_server_progression_verified"]
        assert type(state) is bool
        flags[str(state)]+=1
        steps=r["steps"]
        assert len(steps)==r["route_step_count"]
        c=by_version[v]
        c["named"]+=1
        c["withSteps"]+=bool(steps)
        c["withoutSteps"]+=not steps
        c["steps"]+=len(steps)
        if not steps:
            without.append(q)
        if q==70058:
            focus=dict(quest=q,name=name,line=line,sequences=sorted({s["sequence"] for s in steps}),
                       sourceMatchedStages=[3,5,7],serverProgress=state)
    assert seen==set(native) and focus["sequences"]==[0,1,2,4,6,255]
    duties={r["cfc_id"]:dict(r10Line=line,name=r["name_tw"],zone=r["territory_id"],liveClears=r["live_clears"],
                            steps=r["route_steps"]) for line,r in records("duties/data/required_cfc_evidence.jsonl.gz")}
    original=rows("ContentFinderCondition",["Name","TerritoryType"],set(duties))
    assert all((original[c]["Name"],original[c]["TerritoryType"])==(r["name"],r["zone"]) for c,r in duties.items())
    result=dict(source="modules/quest_execution/data/quest_progress_execution.jsonl.gz",
                byExpansion=by_version,officialServerProgressionVerified=flags,focus=focus,
                dutySource="modules/duties/data/required_cfc_evidence.jsonl.gz",duties=duties,
                missingRouteQuestIds=sorted(without))
    (HERE/"verified.json").write_text(json.dumps(result,ensure_ascii=False,indent=1)+"\n",encoding="utf8",newline="\n")
    print(len(seen),len(without),sum(c["steps"] for c in by_version.values()),flags,len(duties),sum(r["liveClears"] for r in duties.values()))


if __name__=="__main__":
    main()
