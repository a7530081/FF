"""Recheck direct unlocks, reverse requirements and other rewards independently."""
from collections import Counter
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
PRIOR=HERE.parent/"two-step-scenes"
sys.path.insert(0,str(PRIOR))
from build import ROOT, core, run, write
terms=core.module("duty_terms",WORK/"expansion-handoff/r10-roundcheck/duty-terms/verify.py")
cross=terms.crosscheck
BASE="ca04c6e4f3e7300f2da51e6be34a930fdb13a31e"


def sources():
    # Count from actual local rows, including those with no R10 progression script.
    quests=core.rows("Quest",["Name","Expansion","InstanceContentUnlock","OtherReward"])
    named={i:v for i,v in quests.items() if v["Name"]}
    assert len(named)==5239
    q,qloc,qsha=cross("Quest",list(next(iter(named.values()))),set(named),"quest_tc.jsonl.gz")
    direct={i:v["InstanceContentUnlock"] for i,v in q.items() if v["InstanceContentUnlock"]}
    other={i:v["OtherReward"] for i,v in q.items() if v["OtherReward"]}
    assert len(direct)==42 and len(other)==163 and not direct.keys()&other.keys()
    rewards,rloc,rsha=cross("QuestRewardOther",["Name","Icon"],set(other.values()),"questrewardother_tc.jsonl.gz")
    rev={i:r["UnlockQuest"] for i,r in core.rows("ContentFinderCondition",["UnlockQuest"]).items() if r["UnlockQuest"]}
    assert len(rev)==84
    instance,iloc,isha=cross("InstanceContent",["ContentFinderCondition"],set(direct.values()),"instancecontent.jsonl.gz")
    ids=set(rev)|{r["ContentFinderCondition"] for r in instance.values()}
    cf,cloc,csha=cross("ContentFinderCondition",["Name","Content","UnlockQuest","TerritoryType","ContentLinkType"],
                       ids,"contentfindercondition_tc.jsonl.gz")
    extra={r["Content"] for r in cf.values() if r["ContentLinkType"]==1}-instance.keys()
    extra_rows,xloc,_=cross("InstanceContent",["ContentFinderCondition"],extra,"instancecontent.jsonl.gz")
    instance.update(extra_rows)
    iloc.update(xloc)
    data=dict(exh={"Quest":qsha,"QuestRewardOther":rsha,"ContentFinderCondition":csha,"InstanceContent":isha},
              named=len(q),direct={},other={},reverse={})
    def entry(i):
        return dict(name=q[i]["Name"],expansion=q[i]["Expansion"],questLineAndOffset=qloc[i])
    for i,ic in sorted(direct.items()):
        c=instance[ic]["ContentFinderCondition"]
        f=cf[c]
        valid=f["ContentLinkType"]==1 and f["Content"]==ic and bool(f["Name"]) and bool(f["TerritoryType"])
        assert not f["UnlockQuest"]
        data["direct"][i]=dict(**entry(i),instance=ic,cfc=c,territory=f["TerritoryType"],content=f["Name"],
                               linked=valid,cfcLineAndOffset=cloc[c],instanceLineAndOffset=iloc[ic])
    for i,r in sorted(other.items()):
        data["other"][i]=dict(**entry(i),reward=r,label=rewards[r]["Name"],icon=rewards[r]["Icon"],rewardLineAndOffset=rloc[r])
    for c,i in sorted(rev.items()):
        f=cf[c]
        assert f["UnlockQuest"]==i
        tag=f["ContentLinkType"]
        ic=f["Content"]
        if tag==1:
            assert instance[ic]["ContentFinderCondition"]==c
        data["reverse"][c]=dict(quest=i,knownQuest=i in named,questName=q.get(i,{}).get("Name"),
                                cfcLineAndOffset=cloc[c],questLineAndOffset=qloc.get(i),content=f["Name"],
                                territory=f["TerritoryType"],linkType=tag,value=ic,instanceLineAndOffset=iloc[ic] if tag==1 else None)
    assert {i for i,r in data["direct"].items() if not r["linked"]}=={66640,66641,66642}
    assert {i for i,r in data["other"].items() if r["reward"]==7}=={67928}
    assert {c for c,r in data["reverse"].items() if not r["knownQuest"]}=={1042}
    assert not set(direct)&set(rev.values())
    return data


def package():
    native=sources()
    previous=core.read(PRIOR/"cases.json")
    keys={int(i) for i,v in previous.items() if v["kind"]=="effect"}
    assert keys=={67644,67739,67790,67825,67876,67928}
    rows=[]
    for i in sorted(keys):
        p=previous[str(i)]
        if i in native["direct"]:
            r=native["direct"][i]
            ref=p["additional"]["instanceContentUnlock"]
            assert r["linked"] and (r["instance"],r["cfc"],r["territory"],r["content"])==(
                ref["instanceContentId"],ref["cfcId"],ref["territoryId"],ref["name"])
            marker=[r["instance"],r["cfc"],r["territory"],0]
        else:
            r=native["other"][i]
            assert (r["reward"],r["label"],r["icon"])==(7,"天書奇談",25987)
            assert p["additional"]["otherReward"]==dict(id=r["reward"],name=r["label"])
            marker=[0,0,0,r["reward"]]
        assert 19 in p["jobs"] and not p["reward"]["items"] and not p["reward"]["expFactor"]
        rows.append(f'            {i} => new({i}, {", ".join(map(str,marker))}),')
    write(HERE/"mapping.json",native)
    text=(HERE/"Effects.cs.txt").read_text(encoding="utf8").replace("{{ROWS}}","\n".join(rows))
    dst="src/Reimagined.Runs/OptionalQuestEffects.cs"
    lines=text.rstrip().splitlines()
    patch=HERE/"effects.patch"
    patch.write_text("\n".join([f"diff --git a/{dst} b/{dst}","new file mode 100644","--- /dev/null","+++ b/"+dst,
                              f"@@ -0,0 +1,{len(lines)} @@",*["+"+s for s in lines]])+"\n",encoding="utf8",newline="\n")
    return patch,native


if __name__=="__main__":
    doc=sources()
    print(Counter(v["linked"] for v in doc["direct"].values()),Counter(v["linkType"] for v in doc["reverse"].values()))
