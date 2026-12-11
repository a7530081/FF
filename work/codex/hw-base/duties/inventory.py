"""Read-only join of local TC sheets, tracked quest exports, and ARR duty inventory."""
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0,str(ROOT/"tools/store"))
from exdio import EXD, Exh, load_page, read_col


def scan(sheet, cols):
    h=Exh(sheet)
    for start,_ in h.pages:
        for key,_,_,_,body in load_page(sheet,start)[3]:
            yield key,[read_col(h,body,i) for i in cols]


def read(path):
    return json.loads((ROOT/path).read_bytes())


def main():
    trees=dict(scan("ScenarioTree",[4,6]))
    cfcs=dict(scan("ContentFinderCondition",[1,2,3,17,43,45]))
    indexed={d["cfc"] for d in read("data/original-client/duties/index.json")["duties"]}
    arr={d["cfc"] for d in read("work/codex/arr-base/roadmap.json")["duties"]}
    rows=[]
    version_counts=Counter()
    hints=[]
    for qid,v in scan("Quest",[0,1,2,1514]+list(range(50,150))):
        name,script,expansion,genre=v[:4]
        if expansion!=1 or genre not in (3,4,5) or qid not in trees:
            continue
        image,order=trees[qid]
        version=image.split("_")[1]
        version_counts[version]+=1
        local=read(f"data/story/msq/quests/{qid}.json")
        assert (local["name"],local["scenarioTree"]["imageKey"])==(name,image)
        links={instr:arg for instr,arg in zip(v[4:54],v[54:104]) if instr.startswith("INSTANCEDUNGEON")}
        facts=local["content"]["instanceContent"]
        assert set(links.values())=={f["instanceContentId"] for f in facts}
        suffix=script.rsplit("_",1)[1]
        sheet=f"quest/{int(suffix)//100:03}/{script}"
        objectives=[(row,tag,text) for row,(tag,text) in scan(sheet,[0,1]) if "_TODO_" in tag and text]
        if not facts:
            for row,tag,text in objectives:
                if any(word in text for word in ("突破","完成","討伐","殲滅")) and any(
                    f[4] and f[4] in text and f[5] in (2,4) for f in cfcs.values()):
                    hints.append([qid,row,text])
        for f in facts:
            c=f["cfcId"]
            terr,link,instance,level,duty_name,kind=cfcs[c]
            assert (terr,link,instance,level,duty_name)==(f["territoryId"],1,links[f["instruction"]],f["levelRequired"],f["name"])
            short=duty_name.replace(" ","")
            matches=[dict(row=row,tag=tag,text=text) for row,tag,text in objectives if
                     (short in text.replace(" ","") or c in (86,88,90) and "討伐蠻神" in text)]
            assert matches, (qid,c)
            rows.append(dict(quest=qid,questName=name,questSheet=sheet,nativeInstruction=f["instruction"],
                             genre=genre,imageKey=image,order=order,cfc=c,instance=instance,name=duty_name,
                             type=kind,territory=terr,level=level,objectives=matches,arrRequired=c in arr,
                             currentCatalog=c in indexed,currentFile=(ROOT/f"data/original-client/duties/cfc-{c}.json").is_file()))
    payload=dict(versionQuestCounts=dict(sorted(version_counts.items())),indexed=sorted(indexed),
                 arrRequiredCount=len(arr),unboundExactObjectiveHints=hints,
                 assignments=sorted(rows,key=lambda r:(r["order"],r["nativeInstruction"])))
    (HERE/"inventory.json").write_text(json.dumps(payload,ensure_ascii=False,indent=2)+"\n","utf-8")
    print(version_counts, len(rows),len(hints))


if __name__=="__main__":
    main()
