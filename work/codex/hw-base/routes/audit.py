"""Read the local TC sheet projections used by build_msq; preserve all prerequisite edges."""
from collections import Counter,defaultdict
from pathlib import Path
import hashlib
import json
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
EXD=ROOT.parent/"FINAL FANTASY XIV TC/素材提取/named_tables/exd"
sys.path.insert(0,str(ROOT/"tools/story"))
import _msq_schema as sheets

def read(path):
    return json.loads(path.read_bytes())

def write(name,data):
    (HERE/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf8")

def sheet(name,fields):
    sheets.MISSING_PAGES.clear()
    result=sheets.read(EXD,name,want=fields)
    if sheets.MISSING_PAGES or not result:raise ValueError((name,sheets.MISSING_PAGES))
    return result

def main():
    layout=read(ROOT/"tools/story/tc-layout.json")["sheets"]["Quest"]
    assert hashlib.sha256((EXD/"Quest.exh").read_bytes()).hexdigest()==layout["headerSha256"]
    physical={(k,o):n for n,k,o,_ in sheets.named_columns(EXD,"Quest",None)[1]}
    col={physical[tuple(v)]:k for k,v in layout["fields"].items()}
    quest={i:{col[c]:v for c,v in r.items() if c in col} for i,r in sheet("Quest",set(col)).items()}
    tree=sheet("ScenarioTree",{"Column0","Column6"})
    genre=sheet("JournalGenre",{"Column3","Column1"})
    expansions=sheet("ExVersion",{"Column0"})
    def deps(i):
        return [quest[i][f"PreviousQuest.{j}"] for j in range(3) if quest[i][f"PreviousQuest.{j}"]]
    def short(i):
        q=quest.get(i,{})
        return dict(id=i,name=q.get("Name"),expansion=q.get("Expansion"),genre=q.get("JournalGenre"),scenario=i in tree)
    def node(i):
        q=quest[i]
        return dict(**short(i),nativeId=q["Id"],level=q["ClassJobLevel.0"],journal=genre[q["JournalGenre"]]["Column3"],
                    previousJoin=q["PreviousQuestJoin"],previous=[short(p) for p in deps(i)])
    source={i for i in tree if i in quest and quest[i]["Expansion"]==1}
    release={i for i in source if quest[i]["JournalGenre"]==3}
    assert len(release)==94 and len(source)==138
    inverse=defaultdict(list)
    for i in tree:
        if i in quest:
            for p in deps(i):inverse[p].append(i)
    arr=[]
    for i in sorted(source,key=lambda i:(tree[i]["Column6"],i)):
        assert all(tree[p]["Column6"]<tree[i]["Column6"] for p in deps(i) if p in tree)
        arr.append(dict(**node(i),order=tree[i]["Column6"],branch=tree[i]["Column0"],nextScenario=[short(n) for n in sorted(inverse[i])]))
    def metrics(group):
        edges=[(p,i) for i in group for p in deps(i) if p in group]
        outside=sorted({p for i in group for p in deps(i) if p not in group})
        return dict(count=len(group),edges=len(edges),roots=[short(i) for i in sorted(i for i in group if not set(deps(i))&group)],
                    ends=[short(i) for i in sorted(i for i in group if not set(inverse[i])&group)],outside=[short(i) for i in outside],
                    fanOut=[{"quest":i,"children":sorted(set(inverse[i])&group)} for i in sorted(group) if len(set(inverse[i])&group)>1],
                    multiParent=[{"quest":i,"join":quest[i]["PreviousQuestJoin"],"previous":deps(i)} for i in sorted(group) if len(deps(i))>1],
                    joinHistogram=dict(Counter(quest[i]["PreviousQuestJoin"] for i in group)),uniqueOrderKeys=len({tree[i]["Column6"] for i in group}))
    summary={"nativeExVersion":expansions[1]["Column0"],"initial":metrics(release),"post":metrics(source-release),"all":metrics(source)}
    jobs=defaultdict(list)
    for f in sorted((ROOT/"data/story/jobquests").glob("*.json")):
        obj=read(f)
        for r in obj.get("chain",[]):
            jobs[r["id"]].append(f.stem)
    classids={i for i,q in quest.items() if q["Expansion"]==1 and 154<=q["JournalGenre"]<=195}
    mapped={i for i in jobs if i in quest and quest[i]["Expansion"]==1}
    summary["classByGenre"]={genre[g]["Column3"]:sum(quest[i]["JournalGenre"]==g for i in classids) for g in sorted({quest[i]["JournalGenre"] for i in classids})}
    summary["classIdCount"]=len(classids)
    summary["jobFileMappedCount"]=len(mapped)
    summary["classNotInJobFile"]=sorted(classids-mapped)
    summary["jobFileOtherGenre"]=[short(i) for i in sorted(mapped-classids)]
    summary["classCrossExpansion"]=[{"id":i,"previous":[short(p) for p in deps(i) if p not in quest or quest[p]["Expansion"]!=1]} for i in sorted(classids) if any(p not in quest or quest[p]["Expansion"]!=1 for p in deps(i))]
    summary["sideGenreCounts"]={genre[g]["Column3"]+f" [{g}]":n for g,n in sorted(Counter(q["JournalGenre"] for i,q in quest.items() if q["Expansion"]==1 and i not in source|classids and q["Name"] and q["JournalGenre"] in genre).items())}
    summary["sourceOnlyJournalIds"]=[short(i) for i,q in quest.items() if q["Expansion"]==1 and q["JournalGenre"] in {3,4,5} and i not in source]
    sideids=sorted(i for i,q in quest.items() if q["Expansion"]==1 and i not in source|classids and q["Name"])
    write("side.json",[node(i) for i in sideids])
    summary["otherNamed"]=len(sideids)
    summary["allClassJoin"]=dict(Counter(quest[i]["PreviousQuestJoin"] for i in classids))
    summary["unnamedRows"]=sum(q["Expansion"]==1 and not q["Name"] for q in quest.values())
    write("main.json",arr)
    write("jobs.json",[dict(**node(i),jobFiles=jobs[i]) for i in sorted(classids|mapped)])
    write("summary.json",summary)
    print("scope",len(arr),len(classids),len(mapped),"side gen",len(summary["sideGenreCounts"]))
    for label in ("initial","post","all"):
        m=summary[label]
        print(label,m["count"],m["edges"],m["fanOut"],m["multiParent"],"external",[(x["id"],x["name"]) for x in m["outside"]],m["joinHistogram"],m["uniqueOrderKeys"])
    print("job deltas",len(classids-mapped),len(mapped-classids),"classCross",len(summary["classCrossExpansion"]),"journal unmatched",len(summary["sourceOnlyJournalIds"]))

if __name__=="__main__":main()
