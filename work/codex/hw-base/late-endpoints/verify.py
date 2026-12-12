"""Endpoint regression for existing service. No live state or registration."""
from pathlib import Path
import sys,json,hashlib
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
sys.path.insert(0,str(HAND/"duty-batch"))
import verify as b
from verify import scope,driver,read
BASE="f61df076"
def run():
    ids=[67699,67775]
    sources=[]
    for n,t,q,line,ref,ops,tab,seqs,digest in b.module(HAND/"short-main").sources(ids):
        assert q["requirements"]["previous"]==[t["PreviousQuest[0]"]]==[n-1]
        assert q["level"]==t["ClassJobLevel[0]"]==60
        assert not q["enabled"] and q["requirements"]["categoryId"]==142
        assert q["rewards"]["gil"]==t["GilReward"]
        own=read(WORK.parents[1]/f"data/story/msq/quests/{n}.json")["rewards"]
        assert own["gil"]==t["GilReward"]
        def rows(key):return [[x["itemId"],x["count"]] for x in own[key]]
        sources.append(dict(id=n,issuer=t["IssuerStart"],receiver=t["TargetEnd"],line=line,sha256=digest,
            gil=t["GilReward"],fixed=rows("items"),options=rows("optionalItems"),emote=(own["emote"] or {}).get("id")))
    assert sorted(s["id"] for s in sources)==ids
    scope.BASE=scope.full.BASE=BASE
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        (tree/"input.json").write_text(json.dumps(sources),encoding="utf8")
        dest=tree/"src/Reimagined.Runs"
        (dest/"BeforeChain.cs").write_bytes((WORK/"ew-base/70284-service/BeforeChain.cs.in").read_bytes())
        (dest/"Fixture.cs").write_bytes((HERE/"Fixture.cs.in").read_bytes())
    import subprocess,difflib
    rel="src/Reimagined.Runs/RunService.Quests.cs"
    old=subprocess.check_output(["git","show",BASE+":"+rel],cwd=WORK.parents[1]).decode().replace("\r\n","\n")
    needle='        var itemRules = ItemRules();\n        var inv = InventoryOf(career, itemRules, notes).Clone();'
    assert old.count(needle)==1
    new=old.replace(needle,needle.splitlines()[0]+"""
        // Proposal only. Require all chosen items before making any changes.
        if (Environment.GetEnvironmentVariable("CODEX_REQUIRE_REWARD_ROWS") == "1" &&
            !career.RewardedQuestIds.Contains(questId) &&
            q.Rewards.Items.Concat(pick >= 0 ? [optional[pick]] : []).Any(it => itemRules.Items.Find(it.ItemId) is null))
            return Refuse("complete", questId, "missing-reward-row");\n"""+needle.splitlines()[1])
    patch=HERE/"require-row.patch"
    patch.write_bytes(("diff --git a/"+rel+" b/"+rel+"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),"a/"+rel,"b/"+rel))).replace("\n \n","\n\n").encode())
    result=driver.replay(HERE,BASE,[patch],setup,b.module(HAND/"contact-settlement").extra())
    assert result["paid"]==20 and result["skipped"]==8 and result["held"]==8 and result["reselected"]==8 and result["denied"]>=120
    record=dict(base=BASE,registered=False,live=False,synthetic=True,forcedReportStage=True,sources=sources,result=result)
    (HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError()
    run()
