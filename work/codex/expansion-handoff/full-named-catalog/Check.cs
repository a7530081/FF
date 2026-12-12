using System.Text.Json;
using Reimagined.Runs;

var published=QuestCatalog.Load(args[0]);
var book=QuestCatalog.Load(args[1]);
using var manifest=JsonDocument.Parse(File.ReadAllBytes(args[2]));
var rows=manifest.RootElement.GetProperty("native");
var opts=manifest.RootElement.GetProperty("optional").EnumerateArray().Select(r=>r.GetInt32()).ToHashSet();
void Require(bool ok,string context) { if (!ok) throw new InvalidDataException(context); }

Require(book.Quests.Count==rows.GetArrayLength(),"official count disagrees with the native identity ledger");
foreach (var r in rows.EnumerateArray()) {
    var id=r[0].GetInt32();
    Require(book.Find(id)?.Name==r[1].GetString(),$"native name mismatch {id}");
}
foreach (var (id,original) in published.Quests)
    Require(JsonSerializer.Serialize(book.Find(id))==JsonSerializer.Serialize(original),$"published row changed {id}");
Require(book.Aliases.Count==published.Aliases.Count && published.Aliases.All(pair=>
    book.Aliases.TryGetValue(pair.Key,out var other)&&pair.Value.SetEquals(other)),"aliases changed");
Require(published.QuestExp!=null && book.QuestExp!=null && JsonSerializer.Serialize(published.QuestExp)==JsonSerializer.Serialize(book.QuestExp),"sibling EXP lookup changed");
var rules=new QuestRules(book);
var counts=new Dictionary<string,int>();
var probes=0;
var acceptEligible=0;
foreach(var id in opts) {
    var q=book.Find(id)!;
    Require(!book.Reachable(id),$"optional considered reachable {id}");
    if(rules.AcceptBlock(new ClientQuestLog(),q,"PLD",100,19)==null)acceptEligible++;
    foreach(var step in q.Steps) {
        counts[step.Type]=counts.GetValueOrDefault(step.Type)+1;
        if (step.Seq is 0 or 255)continue;
        Require(step.Type=="unresolved",$"unverified type {id}/{step.Seq}");
        var progress=new QuestProgress{Seq=step.Seq};
        var log=new ClientQuestLog();
        log.Active.Add(id,progress);
        Require(!rules.Talk(log,q,q.ReceiverNpc).Ok && !rules.Interact(log,q,0).Ok &&
                progress.Seq==step.Seq && progress.Counters.Count==0 && log.Completed.Count==0,$"advanced {id}/{step.Seq}");
        probes++;
    }
}
var guarded=0;
foreach(var row in manifest.RootElement.GetProperty("guarded").EnumerateArray()) {
    var id=row.GetProperty("quest").GetInt32();
    var seq=row.GetProperty("sequence").GetInt32();
    var actor=row.GetProperty("actor").GetInt32();
    var q=book.Find(id)!;
    var step=q.Step(seq)!;
    var p=new QuestProgress{Seq=seq};
    var log=new ClientQuestLog();
    log.Active[id]=p;
    Require(!rules.Talk(log,q,actor).Ok && !rules.Interact(log,q,actor).Ok && p.Seq==seq,$"entry credited {id}/{seq}");
    guarded++;
}
Console.WriteLine(JsonSerializer.Serialize(new { loaded=book.Quests.Count,shipped=published.Quests.Count,aliases=book.Aliases.Count,
    aliasEdges=book.Aliases.Values.Sum(s=>s.Count),optional=opts.Count,optionalReachable=0,syntheticAcceptBlockPermitted=acceptEligible,
    ordinaryTalkRejected=probes,ordinaryInteractRejected=probes,guardedEntryStages=guarded,counts }));
