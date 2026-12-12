"""Audit native type 7 for all named quests; replay the R10 examples as independent comparison inputs."""
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
import gzip,hashlib,importlib.util,json,subprocess,sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
WORK=ROOT/"work/codex"
sys.path[:0]=[str(WORK/"systems/solo-round2"),str(WORK/"sb-base/tools")]
from native import rows
from routes import scan,EXD

def build():
    r10=ROOT.parent/"FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10/modules/quest_execution/data"
    inventory=rows("Quest",["Name","ItemRewardType","Expansion"])
    ids={q for q,v in inventory.items() if v["Name"] and v["ItemRewardType"]==7}
    optional=[f"OptionalItemReward[{i}]" for i in range(5)]
    fields=["Name","Expansion","ItemRewardType","BeastTribe","BeastReputationRank"]+optional
    for i in range(7):
        fields.extend([f"Reward[{i}]",f"ItemCountReward[{i}]",f"Unknown{i}",f"RewardStain[{i}]"])
    quests=rows("Quest",fields,ids)
    support=json.loads((r10/"reward_support_tables.json").read_bytes())["tables"]
    tribe=dict(scan("BeastTribe",list(range(20))))[8]
    bonus=dict(scan("BeastRankBonus",list(range(17))))[2]
    assert next(r["values"] for r in support["BeastRankBonus"] if r["row_id"]==2)==bonus
    assert next(r["values"] for r in support["BeastTribe"] if r["row_id"]==8)==tribe[:11]
    rates=rows("BeastRankBonus",["Item"]+[f"ItemQuantity[{i}]" for i in range(8)],{2})[2]
    counts=[rates[f"ItemQuantity[{i}]"] for i in range(8)]
    assert counts==bonus[9:17]==[1,1,1,2,2,2,3,3] and rates["Item"]==bonus[8]==tribe[9]==21080
    levels={k:v for k,v in scan("BeastReputationRank",[1,2]) if k in range(1,9)}
    item=rows("Item",["Name","CanBeHq","DyeCount"],{21080})[21080]
    assert item["Name"]=="精雕咕波果幣" and not item["CanBeHq"] and not item["DyeCount"]
    study=[]
    for q,v in sorted(quests.items()):
        assert (v["Expansion"],v["ItemRewardType"],v["BeastTribe"],v["Reward[0]"],v["ItemCountReward[0]"])==(1,7,8,2,1)
        assert not any(v[k] for k in optional) and not any(v[f"Unknown{i}"] or v[f"RewardStain[{i}]"] for i in range(7))
        assert not any(v[f"Reward[{i}]"] or v[f"ItemCountReward[{i}]"] for i in range(1,7))
        assert v["BeastReputationRank"] in levels
        study.append(dict(quest=q,name=v["Name"],questRank=v["BeastReputationRank"]))
    evidence={}
    with gzip.open(r10/"native_fixed_reward_cases.jsonl.gz","rt",encoding="utf8") as stream:
        for line in stream:
            r=json.loads(line)
            if r.get("item_reward_type")!=7 or r["quest_id"] not in ids:continue
            rank=r["context"]["beast_ranks"]["8"];res=r["portable"]["resolution"]
            key=(r["quest_id"],rank)
            assert key not in evidence and 1<=rank<=8 and res["rank"]==rank and res["row_id"]==2
            assert r["native_matches_portable"] and len(r["native_display_items"])==1
            expected=dict(item_id=21080,count=counts[rank-1],hq=False,stain=0)
            assert r["native_display_items"]==[expected] and res["multiplier"]==expected["count"]
            evidence[key]=expected
    assert set(evidence)=={(q,r) for q in ids for r in levels}
    return study,counts,evidence,dict(tribe=dict(id=8,name=tribe[11],currency=tribe[9]),bonusRow=2,rankNames=levels,item=item,
        headers={n:hashlib.sha256((EXD/(n+".exh")).read_bytes()).hexdigest() for n in ("Quest","BeastRankBonus","BeastTribe","BeastReputationRank","Item")})

def main():
    study,counts,cases,sources=build()
    ids=sorted(r["quest"] for r in study)
    src=(HERE/"template.py.txt").read_text("utf-8-sig").replace("QUEST_IDS",repr(tuple(ids))).replace("RANK_COUNTS",repr(tuple(counts)))
    name="beast_rank_rewards.py";lines=src.splitlines()
    patch=HERE/"preview.patch"
    patch.write_text(f"diff --git a/{name} b/{name}\nnew file mode 100644\n--- /dev/null\n+++ b/{name}\n@@ -0,0 +1,{len(lines)} @@\n"+"".join("+"+s+"\n" for s in lines),"utf8",newline="\n")
    with TemporaryDirectory(dir=HERE) as td:
        root=Path(td);subprocess.run(["git","init","-q"],cwd=root,check=True);subprocess.run(["git","apply",patch],cwd=root,check=True)
        spec=importlib.util.spec_from_file_location("beast_reward_preview",root/name);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
        q=ids[0];who="synthetic-character";R=m.CurrentRank
        for (q,rank),v in cases.items():
            snapshot=R(who,8,rank)
            assert m.preview(who,q,snapshot) is None
            value=m.preview(who,q,snapshot,enabled=True)
            assert (value.item_id,value.count,value.high_quality,value.stain)==(v["item_id"],v["count"],v["hq"],v["stain"])
            assert value==m.preview(who,q,snapshot,enabled=True)
        q=ids[0];snapshot=R(who,8,1)
        rejects=[(q,R(who,8,r)) for r in (0,9,-1,True,1.0,None)]+[(q,R(who,1,1)),(q,R("other",8,1)),(q,None),(0,snapshot),(True,snapshot),(70058,snapshot)]
        for id,state in rejects:assert m.preview(who,id,state,enabled=True) is None
    report=dict(scope=len(study),quests=study,sources=sources,quantityByRank=counts,nativeCaseComparisons=len(cases),refusals=len(rejects),
                rankAttribution="R10 varies all tribes together; per-character tribe-8 context checked against the local Quest.BeastTribe and BeastTribe currency.",
                issuedRewards=0)
    (HERE/"verified.json").write_text(json.dumps(report,ensure_ascii=False,indent=1)+"\n","utf8")
    print(len(study),len(cases),len(rejects),counts)
if __name__=="__main__":main()
