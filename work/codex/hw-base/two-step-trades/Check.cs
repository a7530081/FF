using System.Text.Json;
using Reimagined.Runs;

var original = new QuestRules(QuestCatalog.Load(args[0]));
var guarded = new QuestRules(QuestCatalog.Load(args[1]));
using var samples = JsonDocument.Parse(File.ReadAllBytes(args[2]));
int checks = 0;
int assignments = 0;
var journal = new EventTradeJournal();

void Check(bool ok, string why)
{
    if (!ok) throw new InvalidDataException(why);
    ++checks;
}

foreach (var sample in samples.RootElement.EnumerateArray())
{
    int Get(string key) => sample.GetProperty(key).GetInt32();
    int id = Get("quest"), item = Get("item"), npc = Get("receiver");
    int level = Get("level"), zone = Get("territory");
    var q = guarded.Catalog.Find(id)!;
    var job = sample.GetProperty("fixtureJob");
    var log = new ClientQuestLog();
    var actor = new Career { OwnerId="local-fixture", CharacterId="character-A", ClientQuests=log };
    Check(!guarded.Catalog.Reachable(id), "guarded catalog reachable");
    Check(guarded.AcceptBlock(log,q,job.GetProperty("code").GetString()!,q.Level,0)=="prerequisite",
          "expected missing prior history");
    foreach (var previous in q.Previous) log.Completed.Add(previous);
    Check(guarded.AcceptBlock(log,q,job.GetProperty("code").GetString()!,q.Level,0)==null,"fixture ineligible");
    var (progress,entry) = guarded.Accept(log,q,job.GetProperty("id").GetInt32());
    Check(entry.Seq==255 && progress.Seq==255, "did not reach report naturally");
    Check(original.CompleteBlock(log,original.Catalog.Find(id)!,npc)==null,"unprotected check changed");
    Check(guarded.CompleteBlock(log,q,npc)=="not-ready", "bypass by complete");
    Check(!guarded.Talk(log,q,npc).Ok && !guarded.HandOver(log,q,npc).Ok, "bypass by talk or handover");

    Operation Op(string step) => new($"{id}-{step}",actor.OwnerId,actor.CharacterId);
    var accepted = new TradeAttempt(Op("accept"),id);
    var request = Op("report");
    var issued = new EventIssue(accepted,$"{id}-issued",item,1);
    var trade = new EventTrade(accepted,$"{id}-trade",issued.Id,item,1,npc,level,zone,2,1);
    var reply = new TradeReply(accepted,trade.Id,npc,3,true);
    var debit = new TradeDebit(accepted,$"{id}-debit",issued.Id,trade.Id,item,1);
    var stale = accepted with { Accepted=Op("older-accept") };

    EventTradeJournal? Submit(EventIssue? grant, EventTrade? submitted, TradeReply? answer, TradeDebit? spent,
        int? zero=0, bool enable=true, Operation? op=null, Career? source=null, int? target=null,
        int? position=null, int? territory=null, TradeAttempt? attempt=null) =>
        journal.Propose(guarded,source ?? actor,attempt ?? accepted,op ?? request,target ?? npc,
                        position ?? level,territory ?? zone,zero,grant,submitted,answer,spent,enable);
    Check(journal.Propose(guarded,actor,accepted,request,npc,level,zone,0,issued,trade,reply,debit)==null, "default");
    Check(Submit(issued,trade,reply,debit,null)==null, "unknown SEQ_0");
    Check(Submit(issued,trade,reply,debit,255)==null, "SEQ_0 branch");
    Check(Submit(issued,trade,reply,debit,target:npc+1)==null, "wrong receiver");
    Check(Submit(issued,trade,reply,debit,position:level+1)==null, "wrong placement");
    Check(Submit(issued,trade,reply,debit,territory:zone+1)==null, "wrong territory");
    Check(Submit(issued,trade,reply,debit,attempt:stale)==null, "abandoned and retaken");
    Check(Submit(issued,trade,reply,debit,op:request with { CharacterId="B" })==null, "wrong requesting character");
    Check(Submit(issued,trade,reply,debit,op:request with { OwnerId="B" })==null, "wrong requesting owner");
    Check(Submit(issued,trade,reply,debit,source:new Career { OwnerId=actor.OwnerId,CharacterId="B",ClientQuests=log })==null, "wrong log");
    Check(Submit(issued,trade,reply,debit,source:new Career { OwnerId=actor.OwnerId,CharacterId=actor.CharacterId })==null, "missing log");
    Check(Submit(null,trade,reply,debit)==null && Submit(issued,null,reply,debit)==null &&
          Submit(issued,trade,null,debit)==null && Submit(issued,trade,reply,null)==null, "incomplete receipts");
    foreach (var bad in new[] { issued with { Attempt=stale }, issued with { Quantity=0 }, issued with { Item=item+1 } })
        Check(Submit(bad,trade,reply,debit)==null, "invalid acquisition");
    foreach (var bad in new[] { trade with { Attempt=stale }, trade with { Item=item+1 }, trade with { Quantity=2 },
        trade with { Receiver=npc+1 }, trade with { Territory=zone+1 }, trade with { LevelRow=level+1 },
        trade with { Scene=3 }, trade with { Result=0 }, trade with { IssueId="different-issue" } })
        Check(Submit(issued,bad,reply,debit)==null, "invalid trade");
    foreach (var bad in new[] { reply with { Confirmed=false }, reply with { Scene=2 }, reply with { Receiver=npc+1 },
        reply with { TradeId="older-trade" }, reply with { Attempt=stale } })
        Check(Submit(issued,trade,bad,debit)==null, "invalid reply");
    foreach (var bad in new[] { debit with { Id="" }, debit with { Id=trade.Id }, debit with { TradeId="older-trade" },
        debit with { IssueId="older-issue" }, debit with { Attempt=stale }, debit with { Quantity=0 }, debit with { Item=item+1 } })
        Check(Submit(issued,trade,reply,bad)==null, "invalid debit");
    actor.RewardedQuestIds.Add(id);
    Check(Submit(issued,trade,reply,debit)==null, "already awarded");
    actor.RewardedQuestIds.Remove(id);
    var proposal = Submit(issued,trade,reply,debit);
    Check(proposal != null,"valid transaction declined");
    // Discarding an uncommitted proposal must leave its source journal usable.
    Check(Submit(issued,trade,reply,debit)!=null,"failed transaction consumed evidence");
    journal = proposal!;
    ++assignments;
    Check(Submit(issued,trade,reply,debit)==null,"same completion replay");
    Check(Submit(issued,trade,reply,debit,op:Op("other-request"))==null,"fresh completion ID bypass");
    Check(Submit(issued with { Attempt=stale },trade with { Attempt=stale },reply with { Attempt=stale },
        debit with { Attempt=stale },attempt:stale,op:Op("later-request"))==null,"evidence reused across attempts");
    Check(guarded.CompleteBlock(log,q,npc)=="not-ready" && !log.Completed.Contains(id) &&
          log.Active[id].Seq==255 && actor.RewardedQuestIds.Count==0, "proposal mutated quest or rewards");
}
Check(assignments==9,"unexpected supported scope");
Console.WriteLine(JsonSerializer.Serialize(new { checks,assignments,awards=0 }));
