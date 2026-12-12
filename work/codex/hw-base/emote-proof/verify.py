from pathlib import Path
import json,sys,hashlib
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
HAND=WORK/"expansion-handoff"
BASE="875044fd"
def run():
    sys.path.insert(0,str(WORK/"systems/solo-round2"))
    import native
    n=67775
    e=native.rows("Quest",["EmoteReward"],{n})[n]["EmoteReward"]
    assert e==122
    link=native.rows("Emote",["UnlockLink"],{e})[e]["UnlockLink"]
    assert link==306
    sys.path.insert(0,str(HERE.parent/"67153-service"))
    from walking import scope,driver,read,write_patch,batch
    scope.BASE=scope.full.BASE=BASE
    assert read(WORK.parents[1]/"data/story/msq/quests/67775.json")["rewards"]["emote"]["id"]==e
    patch=write_patch(HERE/"derived.patch","QuestLinkEvidence",(HERE/"Rule.cs.in").read_text(encoding="utf8").replace("__QUEST__",str(n)).replace("__LINK__",str(link)))
    def setup(tree):
        assert scope.extract(tree)==read(HAND/"duty-service/scope.json")
        (tree/"src/Reimagined.Runs/Fixture.cs").write_bytes((HAND/"reward-row-replay/Fixture.cs.in").read_bytes()+b"""
public sealed partial class RunService
{
    public int ReadLinkValue(Operation op,bool enabled) =>
        store.Mutate(op,new {kind="inspect-link",op.CharacterId,enabled},state=>{
            var c=Own(state,op);
            return QuestLinkEvidence.Derive(LogOf(c),c.RewardedQuestIds,enabled) ?? -1;
        });
    public int? ReadLink(Operation op,bool enabled) => ReadLinkValue(op,enabled) is var x && x>0 ? x:null;
}
""")
    guard=HERE.parent/"late-endpoints/require-row.patch"
    result=driver.replay(HERE,BASE,[guard,patch],setup,batch.module(HAND/"contact-settlement").extra())
    assert result["checks"]>=20 and result["reopened"]==3
    record=dict(base=BASE,quest=n,emote=e,link=link,live=False,enabled=False,registered=False,synthetic=True,
        forcedReport=True,result=result,sha256LF={p.relative_to(WORK).as_posix():hashlib.sha256(p.read_text(encoding="utf8").encode()).hexdigest() for p in [guard,patch]})
    (HERE/"verified.json").write_bytes((json.dumps(record,indent=1)+"\n").encode())
    print(result)
if __name__=="__main__":
    if not __debug__:raise RuntimeError()
    run()
