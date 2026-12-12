using System.Runtime.CompilerServices;
using System.Text.Json;
using Reimagined.Runs;

Directory.SetCurrentDirectory(args.Single());
var json = new JsonSerializerOptions { PropertyNameCaseInsensitive = true, WriteIndented = true };
var packs = JsonSerializer.Deserialize<Pack[]>(File.ReadAllBytes("replay/versions.json"), json)!;
var merged = QuestCatalog.Load("replay/merged.json");
var playable = QuestCatalog.Load("data/original-client/quests/playable.json");
var shipped = DutyCatalog.Load("data/original-client/duties");
void Check(bool truth, string message) { if (!truth) throw new InvalidDataException(message); }
Check(merged.Quests.Count == 737 && !merged.Quests.Keys.Intersect(playable.Quests.Keys).Any(), "catalog overlap");
var rules = new QuestRules(merged);
var prerequisiteChecks = 0;
var boundary = new List<object>();
var expectedRoute = JsonSerializer.Deserialize<RouteRow[]>(File.ReadAllBytes("replay/routes.json"), json)!;
var byId = expectedRoute.ToDictionary(row => row.Id);
Check(byId.Count == merged.Quests.Count, "route coverage");
foreach (var row in expectedRoute)
{
    var quest = merged.Find(row.Id)!;
    Check(quest.Previous.SequenceEqual(row.Previous) && (quest.Previous.Count <= 1 || quest.PreviousJoin == row.Join), $"route mismatch {row.Id}");
    var log = new ClientQuestLog();
    string? Block() => rules.AcceptBlock(log, quest, "PLD", 100, 1);
    log.Completed.UnionWith(row.Previous);
    Check(Block() is null, $"full prerequisites {row.Id}: {Block()}");
    prerequisiteChecks++;
    foreach (var previous in row.Previous)
    {
        log.Completed.Remove(previous);
        bool blocked = row.Join != "any" || row.Previous.Length == 1;
        Check(Block() == (blocked ? "prerequisite" : null), $"leave-one-out {row.Id}/{previous}");
        log.Completed.Add(previous);
        prerequisiteChecks++;
        if (!byId.TryGetValue(previous, out var prior) || prior.Tag != row.Tag)
            boundary.Add(new {row.Tag, quest=row.Id, previous});
    }
    log.Completed.Clear();
    Check(Block() == (row.Previous.Length > 0 ? "prerequisite" : null), $"no prerequisites {row.Id}");
    prerequisiteChecks++;
}
Check(boundary.Count == 5, "expansion boundaries");
var postIds = JsonSerializer.Deserialize<int[]>(File.ReadAllBytes("replay/post-ids.json"))!;
var failed = new Dictionary<int,string>();
foreach (var id in postIds.Where(id => playable.Find(id) is null))
{
    try { Check(QuestCatalog.Load($"replay/post-{id}.json").Find(id) != null, $"missing {id}"); }
    catch (Exception error) when (error is InvalidOperationException or InvalidDataException or KeyNotFoundException)
    {
        failed.Add(id, error.Message);
    }
}
var input = System.Text.Json.Nodes.JsonNode.Parse(File.ReadAllText("replay/post-registration-probe.json"))!;
var selected = input["quests"]!.AsArray();
for (int i = selected.Count - 1; i >= 0; --i)
    if (failed.ContainsKey((int)selected[i]!["questId"]!)) selected.RemoveAt(i);
input["count"] = selected.Count;
File.WriteAllText("replay/post-loadable.json", input.ToJsonString());
var overlay = QuestCatalog.Load("replay/post-loadable.json");
Check(postIds.Length == 80 && overlay.Quests.Count == playable.Quests.Count + 43 - failed.Count, "post-ARR overlay size");
var postRules = new QuestRules(overlay);
var postChecks = 0;
foreach (var id in postIds.Where(id => !failed.ContainsKey(id)))
{
    var q = overlay.Find(id)!;
    var log = new ClientQuestLog();
    log.Completed.UnionWith(q.Previous);
    Check(postRules.AcceptBlock(log, q, "PLD", 100, 1) is null, $"post-ARR all {id}");
    postChecks++;
    foreach (var previous in q.Previous)
    {
        log.Completed.Remove(previous);
        Check(postRules.AcceptBlock(log, q, "PLD", 100, 1) == "prerequisite", $"post-ARR missing {id}/{previous}");
        postChecks++;
        log.Completed.Add(previous);
    }
}
var postRegistrationProbe = new {
    postChecks, registeredBefore=postIds.Count(id => playable.Find(id) != null),
    rawRejected=failed, registeredInFixture=postIds.Length-failed.Count, reachableBefore=postIds.Count(playable.Reachable),
    reachableInFixture=postIds.Count(overlay.Reachable),
    externalStartReachable=overlay.Reachable(70058), lastReachable=overlay.Reachable(65964),
    unsupported=postIds.Where(id => !failed.ContainsKey(id)).ToDictionary(id => id, id => overlay.Find(id)!.Capabilities.Except(QuestCatalog.FrontServedCapabilities).ToArray())
                       .Where(row => row.Value.Length > 0).ToDictionary(row => row.Key, row => row.Value)
};
var dispatcher = new ScopedResults();
var definitions = new Dictionary<(string,int),DutyDef>();
var all = new List<(string Tag, Binding Rule)>();
var summary = new List<object>();
foreach (var pack in packs)
{
    var quests = pack.Definitions.SelectMany(p => QuestCatalog.Load(p).Quests.Keys).ToHashSet();
    int rawRefused=0;
    var single=Directory.CreateDirectory($"replay/raw-{pack.Tag}").FullName;
    using(var index=JsonDocument.Parse(File.ReadAllBytes($"replay/{pack.Tag}/index.json")))
    foreach(var record in index.RootElement.GetProperty("duties").EnumerateArray())
    {
        string? raw=record.GetProperty("original").GetString(), adapted=record.GetProperty("file").GetString();
        int cfc=record.GetProperty("cfc").GetInt32();
        File.WriteAllText(Path.Combine(single,"index.json"),JsonSerializer.Serialize(new{duties=new[]{new{file=raw}}}));
        try { Check(DutyCatalog.Load(single).Duties.ContainsKey(cfc) && raw==adapted,"unexpected raw result"); }
        catch(InvalidOperationException) when(raw!=adapted) { rawRefused++; }
    }
    var duties = DutyCatalog.Load($"replay/{pack.Tag}");
    Check(quests.Count == pack.Quests && duties.Duties.Count == pack.Duties, pack.Tag);
    foreach (var pair in duties.Duties) definitions.Add((pack.Tag,pair.Key),pair.Value);
    foreach (var b in pack.Contracts)
    {
        Check(quests.Contains(b.Quest) && duties.Duties[b.Cfc].Territory == b.Zone, "foreign binding");
        dispatcher.Add(pack.Tag,b);
        all.Add((pack.Tag,b));
    }
    summary.Add(new { pack.Tag, rawRefused, quests=quests.Count, duties=duties.Duties.Count, contracts=pack.Contracts.Length,
        confirmed=pack.Contracts.Count(b=>b.Steps.Length>0), empty=pack.Contracts.Where(b=>b.Steps.Length==0).Select(b=>new{b.Quest,b.Cfc}) });
}
var overlap = all.GroupBy(x=>x.Rule.Cfc).Where(g=>g.Count()>1).ToArray();
int valid=0, rejectedStage=0, fullChecks=0, otherQuestCases=0;
foreach (var (tag,b) in all)
{
    var quest = merged.Find(b.Quest)!;
    foreach (var step in quest.Steps)
    {
        var log = new ClientQuestLog();
        log.Active.Add(b.Quest,new QuestProgress {Seq=step.Seq});
        var others = all.Where(x=>x.Rule.Cfc==b.Cfc && x.Rule.Quest!=b.Quest).ToList();
        foreach(var other in others)
            log.Active.TryAdd(other.Rule.Quest,new QuestProgress{Seq=other.Rule.Steps.FirstOrDefault()});
        var before = log.Active.ToDictionary(e=>e.Key,e=>e.Value.Seq);
        var def=definitions[(tag,b.Cfc)] with { Bosses=[new DutyBoss("final",1,"synthetic")] };
        // A synthetic death drives phase only. It cannot prove that an observed encounter was won.
        var session=new DutySession(def,1,[],(132,1,2,3,4));
        Check(!dispatcher.Register("unknown",b.Quest,merged,log,session),"unknown intent");
        bool match=b.Steps.Contains(step.Seq);
        Check(dispatcher.Register(tag,b.Quest,merged,log,session)==match,"admission");
        foreach(var other in others)
            if(match) Check(!dispatcher.Register(other.Tag,other.Rule.Quest,merged,log,session),"rebound");
        session.Enter(0);
        Check(!dispatcher.Apply(log,session,b.Zone),"early clear");
        session.BossDown(1);
        Check(!dispatcher.Apply(new ClientQuestLog(),session,b.Zone),"foreign log");
        Check(!dispatcher.Apply(log,session,b.Zone+10000),"wrong territory");
        Check(dispatcher.Apply(log,session,b.Zone)==match,"settlement");
        Check(log.Active[b.Quest].Seq==(match?quest.NextSeq(step.Seq):step.Seq),"quest advance");
        Check(!dispatcher.Apply(log,session,b.Zone),"duplicate");
        session.Leave();
        Check(!dispatcher.Apply(log,session,b.Zone),"left");
        Check(before.All(e=>e.Key==b.Quest || log.Active[e.Key].Seq==e.Value),"cross quest advance");
        if(others.Count>0 && match) otherQuestCases++;
        if(match) valid++; else rejectedStage++;
        fullChecks++;
    }
}
var arrProbes=JsonSerializer.Deserialize<Binding[]>(File.ReadAllBytes("replay/arr-probes.json"),json)!;
foreach (var arr in arrProbes)
{
    var arrRules=new DutyQuestResults(arr.Dir);
    foreach(var (tag,b) in all.Where(x=>x.Rule.Cfc==arr.Cfc))
    {
        Check(arr.Zone==b.Zone && arr.Steps.Length==0,"ARR reference stage");
        var d=definitions[(tag,b.Cfc)] with {Bosses=[new DutyBoss("final",1,"synthetic")]};
        var session=new DutySession(d,1,[],(132,1,2,3,4));
        var log=new ClientQuestLog();
        log.Active.Add(arr.Quest,new QuestProgress{Seq=1});
        log.Active.Add(b.Quest,new QuestProgress{Seq=b.Steps.FirstOrDefault()});
        Check(!dispatcher.Register("arr",arr.Quest,merged,log,session),"ARR reference registered");
        Check(dispatcher.Register(tag,b.Quest,merged,log,session)==(b.Steps.Length>0),"misrouted expansion");
        session.Enter(0);
        session.BossDown(1);
        Check(arrRules.Apply(playable,log,session,b.Zone).Count==0,"ARR reference advanced");
        Check(dispatcher.Apply(log,session,b.Zone)==(b.Steps.Length>0) && log.Active[arr.Quest].Seq==1,"cross-era advance");
    }
}
bool collisionThrows=false;
if(overlap.Length>0)
{
    Directory.CreateDirectory("replay/flat-negative");
    int n=0;
    foreach(var a in overlap[0].Take(2))
        File.Copy(Path.Combine(a.Rule.Dir,"contract.json"),$"replay/flat-negative/{++n}.json");
    try { _=new DutyQuestResults("replay/flat-negative"); }
    catch(ArgumentException) { collisionThrows=true; }
    Check(collisionThrows,"flat duplicate did not fail");
}
File.WriteAllText("replay/results.json",JsonSerializer.Serialize(new {
    ultima=UltimaStages.Run(), postRegistrationProbe, prerequisiteChecks, boundary, versions=summary, combinedQuests=merged.Quests.Count, shippedQuests=playable.Quests.Count,
    shippedDuties=shipped.Duties.Count, uniqueDuties=definitions.Keys.Select(k=>k.Item2).Distinct().Count(),
    reusedCfc=overlap.ToDictionary(g=>g.Key,g=>g.Select(x=>new {x.Tag,x.Rule.Quest,x.Rule.Zone,x.Rule.Steps})),
    overlapShipped=definitions.Keys.Where(k=>shipped.Duties.ContainsKey(k.Item2)).Select(k=>new{tag=k.Item1,cfc=k.Item2}),
    flatContractLoadRejected=collisionThrows,fullChecks,valid,rejectedStage,otherQuestCases
},json));
record RouteRow(string Tag, int Id, int[] Previous, string Join);
record Pack(string Tag,string[] Definitions,int Quests,int Duties,Binding[] Contracts);
record Binding(int Quest,int Cfc,int Zone,int[] Steps,string Dir);

// One server-owned character and immutable routing choice per session. All mutation by the
// host of a character's active quest log must already run on that character's same event loop.
sealed class ScopedResults
{
    private readonly Dictionary<(string,int,int), (Binding Binding,DutyQuestResults Rules)> routes=[];
    private readonly ConditionalWeakTable<DutySession,Ticket> tickets=new();
    private sealed class Ticket(QuestCatalog catalog,ClientQuestLog log,int quest,int stage,DutyQuestResults rules)
    {
        public readonly QuestCatalog Catalog=catalog;
        public readonly ClientQuestLog Log=log;
        public readonly int Quest=quest,Stage=stage;
        public readonly DutyQuestResults Rules=rules;
        public bool Used;
    }
    public void Add(string tag,Binding binding)
    {
        var rules=new DutyQuestResults(binding.Dir);
        if(binding.Steps.Length>0) routes.Add((tag,binding.Quest,binding.Cfc),(binding,rules));
    }
    public bool Register(string serverExpansion,int trackedQuest,QuestCatalog catalog,ClientQuestLog log,DutySession session)
    {
        if(session.Phase!=DutyPhase.Registered || !routes.TryGetValue((serverExpansion,trackedQuest,session.Duty.Cfc),out var route)
            || route.Binding.Zone!=session.Duty.Territory || !log.Active.TryGetValue(trackedQuest,out var p)
            || !route.Binding.Steps.Contains(p.Seq) || catalog.Find(trackedQuest)?.InstanceCfcIds.Contains(session.Duty.Cfc)!=true)
            return false;
        return tickets.TryAdd(session,new Ticket(catalog,log,trackedQuest,p.Seq,route.Rules));
    }
    public bool Apply(ClientQuestLog log,DutySession session,int observedZone)
    {
        if(!tickets.TryGetValue(session,out var ticket) || !ReferenceEquals(ticket.Log,log)) return false;
        lock(ticket)
        {
            if(ticket.Used || !log.Active.TryGetValue(ticket.Quest,out var p) || p.Seq!=ticket.Stage) return false;
            ticket.Used=ticket.Rules.Apply(ticket.Catalog,log,session,observedZone).Count==1;
            return ticket.Used;
        }
    }
}
