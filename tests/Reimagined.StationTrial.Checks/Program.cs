// E26-stations engineering checks (switches OF_QUEST_EVENT_ENEMIES / OF_QUEST_BATTLE, default off): StationTrial.cs, the QuestHost members it
// sets, and rules walks of the allow-listed pilots (data/original-client/quests/station-trial.json) on a RunService. They read the project
// data (read-only) and write only under REIMAGINED_STATION_TMP (default work/e26/tmp/station-checks). Nothing here was run in the original
// client; what the client sends for an event object, a battle prompt or an emote is a front matter (work/original-client-run/test_station_flow.py).
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront;
using Reimagined.Runs;

var project = args.Length > 0 ? args[0] : FindUp("docs/MASTER-SPEC-V3.1.md");
var tmpRoot = Environment.GetEnvironmentVariable("REIMAGINED_STATION_TMP") ?? Path.Combine(project, "work", "e26", "tmp", "station-checks");
if (!tmpRoot.Replace('\\', '/').Contains("/tmp/")) { Console.WriteLine("refusing to write outside a tmp directory: " + tmpRoot); return 2; }
Directory.CreateDirectory(tmpRoot);
var playable = Path.Combine(project, "data/original-client/quests/playable.json");
var itemsJson = Path.Combine(project, "data/original-client/items/items.json");
var cat = ItemCatalog.Load(itemsJson);
var starters = StarterData.Load(project);
var shops = ShopCatalog.Load(Path.Combine(project, "data/original-client/items/shops.json"), itemsJson);
var skills = JobData.LoadManifest(Path.Combine(project, "data/jobs"));
var plain = QuestCatalog.Load(playable);
var list = JsonNode.Parse(File.ReadAllBytes(Path.Combine(project, "data/original-client/quests/station-trial.json")))!;
var pilots = list["quests"]!.AsArray().Select(q => q!).ToList();
int[] install = pilots.Where(q => !(bool)q["listed"]!).Select(q => (int)q["questId"]!).ToArray();
var failed = 0; var total = 0;

void Check(string name, Action body)
{
    total++;
    try { body(); Console.WriteLine("PASS " + name); }
    catch (Exception e) { failed++; Console.WriteLine("FAIL " + name + ": " + e.Message); }
}
void True(bool c, string what = "condition") { if (!c) throw new Exception("expected true: " + what); }
void Eq<T>(T expected, T actual, string what = "") { if (!EqualityComparer<T>.Default.Equals(expected, actual)) throw new Exception($"{what} expected {expected} got {actual}"); }

Check("weakness survives world clock reset without duration inflation", () =>
{
    var clock = new WeaknessClock(true);
    var legacy = new WeaknessClock(false);
    foreach (long elapsed in new long[] { 1848, 2935 })
    {
        // Tenths of a second. World restarts at zero after one second of travel.
        long until = elapsed + 1000;
        Eq(until, until - legacy.Now(true, 43, 0, elapsed + 10));
        Eq(990L, until - clock.Now(true, 43, 0, elapsed + 10));
        Eq(44, WeaknessClock.Next(clock.Now(true, 43, 0, elapsed + 10), until, 0));
        Eq(44, WeaknessClock.Next(clock.Now(true, 44, 0, until - 1), 0, until));
        Eq(43, WeaknessClock.Next(clock.Now(true, 44, 0, until), 0, until));
        Eq(12L, clock.Now(false, 43, 12, until));
        Eq(12L, clock.Now(true, 48, 12, until));
    }
});

Check("single zero-qty talk todo uses a proven distinct target count only", () =>
{
    var saved = Environment.GetEnvironmentVariable("OF_TALK_COUNTER_MAX");
    try
    {
        foreach (var mode in new[] { "0", "1" })
        {
            Environment.SetEnvironmentVariable("OF_TALK_COUNTER_MAX", mode);
            var catalog = QuestCatalog.Load(playable);
            var rules = new QuestRules(catalog);
            foreach (var (id, seqNo, count) in new[] { (66313,1,4), (66379,1,2), (66474,1,4), (66496,1,3),
                         (66499,1,3), (66284,1,3), (66155,2,1), (66711,1,1) })
            {
                var quest = catalog.Find(id)!;
                var progress = new QuestProgress { Seq = seqNo };
                var log = new ClientQuestLog();
                log.Active.Add(id, progress);
                var targets = quest.Step(seqNo)!.TargetNpcs.Distinct().ToArray();
                var needed = mode == "1" ? count : 1;
                for (var j = 0; j < needed; j++)
                {
                    Eq(seqNo, progress.Seq);
                    True(rules.Talk(log, quest, targets[j]).Ok, id.ToString());
                    if (j + 1 < needed)
                        True(!rules.Talk(log, quest, targets[j]).Ok, "duplicate " + id);
                }
                Eq(quest.NextSeq(seqNo), progress.Seq, id.ToString());
            }
        }
    }
    finally { Environment.SetEnvironmentVariable("OF_TALK_COUNTER_MAX", saved); }
});

Check("duty result contracts isolate shared CFC and quest keys", () =>
{
    var root = Path.Combine(tmpRoot, Guid.NewGuid().ToString("N"));
    Directory.CreateDirectory(root);
    const int cfc = 59, territory = 292;
    foreach (int id in new[] { 1, 2 })
        File.WriteAllText(Path.Combine(root, id == 1 ? "59.json" : "59-extra.json"), JsonSerializer.Serialize(new {
            cfc, territory, quest = id, clearSequence = new[] { 1 },
            objectives = new[] { new { seq = 1, result = 5010000, territories = new[] { territory } } }
        }));
    var template = plain.Find(66284)!;
    var catalog = new QuestCatalog(new[] { 1, 2, 3 }.Select(i => template with { Id = i, InstanceCfcIds = [cfc] }),
        new Dictionary<int, HashSet<int>>());
    foreach (bool enabled in new[] { false, true })
    {
        var contracts = new DutyQuestResults(root, enabled);
        var log = new ClientQuestLog();
        foreach (int id in new[] { 1, 2, 3 }) log.Active.Add(id, new QuestProgress { Seq = 1 });
        var def = new DutyDef(cfc, "fixture", territory, 8, 1, 1, 10, 0, [new DutyBoss("final", 1, "fixture")], [], null, null, 0);
        var session = new DutySession(def, 1, [], (1,2,3,4,5));
        session.Enter(0);
        Eq(0, contracts.Apply(catalog, log, session, territory).Count);
        session.BossDown(1);
        Eq(0, contracts.Apply(catalog, log, session, territory + 1).Count);
        Eq(enabled ? 2 : 1, contracts.Apply(catalog, log, session, territory).Count);
        Eq(1, log.Active[3].Seq);
        Eq(0, contracts.Apply(catalog, log, session, territory).Count);
    }
});

Check("66726 guard loss, retry, stale arrivals and reconnect cannot award progress", () =>
{
    var log=new ClientQuestLog();
    var q=new QuestProgress {Seq=4};
    log.Active.Add(66726,q);
    var station=new RunService.FieldStation("owner","character",66726,1,4,152);
    var escort=new MoogleEscort();
    MoogleEscort.Attempt? Begin(bool confirmed=true,int npc=1008276)=>
        escort.Begin(station,log,npc,4491855,4515258,"guard",confirmed);
    MoogleEscort.Contact Touch(MoogleEscort.Attempt? a,bool? alive=true,int obj=2003347,int row=4550125)=>
        escort.Inspect(station,log,obj,row,a,alive);
    True(Begin(false)==null && Begin(npc:1008277)==null);
    var first=Begin()!;
    True(first!=null && Begin()==null);
    Eq(MoogleEscort.Contact.Waiting,Touch(first));
    foreach(var other in new[]{station with {Character="other"},station with {Owner="other"},
        station with {Attempt=2},station with {Territory=140},station with {Stage=5}})
        True(!escort.ObserveArrival(first!,other,log));
    Eq(MoogleEscort.Contact.Ignore,Touch(first,null));
    Eq(MoogleEscort.Contact.Lost,Touch(first,false));
    True(!escort.ObserveArrival(first!,station,log));
    var retry=Begin()!;
    True(retry!=first && !escort.Revoke(first!));
    Eq(MoogleEscort.Contact.Ignore,Touch(first,false));
    True(escort.ObserveArrival(retry,station,log) && !escort.ObserveArrival(retry,station,log));
    Eq(MoogleEscort.Contact.Ignore,Touch(retry,true,2003057,4517325));
    Eq(MoogleEscort.Contact.Ignore,Touch(retry,true,2003046,4516242));
    Eq(MoogleEscort.Contact.ArrivalCandidate,Touch(retry));
    q.Counters["UI8AL"]=1;
    Eq(MoogleEscort.Contact.Ignore,Touch(retry));
    q.Counters.Clear();
    escort=new MoogleEscort();
    True(!escort.ObserveArrival(retry,station,log));
    Eq(MoogleEscort.Contact.Ignore,Touch(retry));
    Eq(MoogleEscort.Contact.Lost,Touch(null,false));
    Eq(MoogleEscort.Contact.Waiting,Touch(Begin()));
    Eq(4,q.Seq);
    True(!log.Completed.Contains(66726));
});

Check("66726 CFC 66 needs a cleared contract and advances only 7 to 8", () =>
{
    const int id = 66726, cfc = 66, territory = 1067;
    var source = Path.Combine(project, "data/original-client/quests/e27-gap-data-1/66726.json");
    var copy = Path.Combine(Dir("moogle-result"), "playable.json");
    File.WriteAllText(copy, JsonSerializer.Serialize(new { quests = new[] { JsonNode.Parse(File.ReadAllBytes(source)) } }));
    var catalog = QuestCatalog.Load(copy);
    var quest = catalog.Find(id)!;
    foreach (int stage in new[] { 7, 8 })
    {
        Eq("instance-entry", quest.Step(stage)!.Type);
        True(quest.Step(stage)!.DutyClearCfcId is null, "source has no result authority");
    }
    var rules = new QuestRules(catalog);
    var log = new ClientQuestLog();
    var progress = new QuestProgress { Seq = 7 };
    log.Active.Add(id, progress);
    Eq(0, rules.DutyCleared(log, cfc).Count, "raw CFC");
    Eq(7, progress.Seq);
    var contracts = new DutyQuestResults(Path.Combine(project, "data/original-client/duties/result-contracts"));
    // Real contract and quest, synthetic combat only. Boss 1 is a fixture.
    var def = new DutyDef(cfc, "fixture", territory, 8, 1, 1, 10, 0, [new DutyBoss("final", 1, "fixture")], [], null, null, 0);
    var session = new DutySession(def, 1, [], (1,2,3,4,5));
    session.Enter(0);
    Eq(0, contracts.Apply(catalog, log, session, territory).Count, "entry alone");
    Eq(7, progress.Seq);
    session.BossDown(1);
    Eq(DutyPhase.Cleared, session.Phase);
    Eq(0, contracts.Apply(catalog, log, session, 152).Count, "wrong observed territory");
    Eq(7, progress.Seq);
    Eq(id, contracts.Apply(catalog, log, session, territory).Single().QuestId);
    Eq(8, progress.Seq);
    Eq(0, contracts.Apply(catalog, log, session, territory).Count, "duplicate result");
    Eq(0, rules.DutyCleared(log, cfc).Count, "no skip over second instance-entry");
    Eq(8, progress.Seq);
    True(contracts.ArrivedAfterDuty(catalog,log,id,1,1067)==null);
    session.Leave();
    Eq(255,contracts.ArrivedAfterDuty(catalog,log,id,1,152)!.Seq);
    True(progress.PendingDutyReturn==null);
});

Check("2.4 and 2.5 clear receipts require the correct party, stage and actual return", () =>
{
    using var raw=JsonDocument.Parse(File.ReadAllBytes(Path.Combine(project,"data/original-client/quests/definitions-e25d.json")));
    var contracts=new DutyQuestResults(Path.Combine(project,"data/original-client/duties/result-contracts"));
    foreach(var (id,cfc,zone,party,stage,destination,receiver) in new[]{
        (65611,27,1062,4,4,155,1009996),(65620,79,377,8,4,155,1010042),
        (65902,32,1063,4,3,156,1010858),(65905,84,426,8,3,351,1011000)})
    {
        var row=raw.RootElement.GetProperty("quests").EnumerateArray().Single(q=>q.GetProperty("questId").GetInt32()==id);
        var file=Path.Combine(Dir("return-"+id),"playable.json");
        File.WriteAllText(file,JsonSerializer.Serialize(new {quests=new[]{row}}));
        var catalog=QuestCatalog.Load(file);
        var quest=catalog.Find(id)!;
        var rules=new QuestRules(catalog);
        var log=new ClientQuestLog();
        var p=new QuestProgress{Seq=stage};
        log.Active[id]=p;
        const int run=33;
        var def=new DutyDef(cfc,"fixture",zone,party,1,1,10,0,[new DutyBoss("final",1,"fixture")],[],null,null,0);
        var attempt=new DutySession(def,run,[],(destination,0,0,0,0));
        attempt.Enter(0);
        Eq(0,contracts.Apply(catalog,log,attempt,zone,run).Count);
        var wrong=new DutySession(def with {TotalPlayers=12-party},run,[],attempt.Launch);
        wrong.Enter(0);
        wrong.BossDown(1);
        Eq(0,contracts.Apply(catalog,log,wrong,zone,run).Count);
        attempt.BossDown(1);
        foreach(var st in quest.Steps.Where(st=>st.Type=="instance-entry"))
        {
            p.Seq=st.Seq;
            Eq(0,rules.DutyCleared(log,cfc).Count);
            if(st.Seq!=stage) Eq(0,contracts.Apply(catalog,log,attempt,zone,run).Count);
            True(contracts.ArrivedAfterDuty(catalog,log,id,run,destination)==null);
        }
        p.Seq=stage;
        Eq(0,contracts.Apply(catalog,log,attempt,zone,run+1).Count);
        Eq(stage+1,contracts.Apply(catalog,log,attempt,zone,run).Single().Entry.Seq);
        Eq(0,contracts.Apply(catalog,log,attempt,zone,run).Count);
        attempt.Leave();
        log=JsonSerializer.Deserialize<ClientQuestLog>(JsonSerializer.Serialize(log))!;
        True(rules.CompleteBlock(log,quest,receiver)!=null);
        True(contracts.ArrivedAfterDuty(catalog,log,id,run,zone)==null);
        True(contracts.ArrivedAfterDuty(catalog,log,id,run+1,destination)==null);
        Eq(id==65902?5:255,contracts.ArrivedAfterDuty(catalog,log,id,run,destination)!.Seq);
        True(contracts.ArrivedAfterDuty(catalog,log,id,run,destination)==null);
        if(id==65902)
        {
            True(!rules.Talk(log,quest,1010857).Ok);
            True(rules.Talk(log,quest,1010881).Ok && rules.Talk(log,quest,1010857).Ok);
        }
        True(rules.CompleteBlock(log,quest,receiver)==null,"report "+id);
        True(!log.Completed.Contains(id));
    }
});

Check("69421 one eight-player clear and independent territory 152 return survive reload", () =>
{
    const int id=69421, cfc=77, territory=374, instance=23;
    using var raw=JsonDocument.Parse(File.ReadAllBytes(Path.Combine(project,"data/original-client/quests/definitions-e25d.json")));
    var row=raw.RootElement.GetProperty("quests").EnumerateArray().Single(q=>q.GetProperty("questId").GetInt32()==id);
    var copy=Path.Combine(Dir("ramuh-result"),"playable.json");
    File.WriteAllText(copy,JsonSerializer.Serialize(new { quests=new[]{row} }));
    var catalog=QuestCatalog.Load(copy);
    var quest=catalog.Find(id)!;
    True(quest.Previous.SequenceEqual([66984]));
    var contracts=new DutyQuestResults(Path.Combine(project,"data/original-client/duties/result-contracts"));
    var log=new ClientQuestLog();
    var progress=new QuestProgress{Seq=5};
    log.Active[id]=progress;
    var def=new DutyDef(cfc,"fixture",territory,8,1,1,10,id,[new DutyBoss("final",1,"fixture")],[],null,null,0);
    var session=new DutySession(def,instance,DutyParty.Plan(8,"tank")!,(152,0,0,0,0));
    var rules=new QuestRules(catalog);
    Eq(0,rules.DutyCleared(log,cfc).Count);
    Eq(0,contracts.Apply(catalog,log,session,territory,instance).Count);
    session.Enter(0);
    Eq(0,contracts.Apply(catalog,log,session,territory,instance).Count);
    session.BossDown(1);
    foreach(var bad in new[]{def with {TotalPlayers=4},def with {Cfc=72},def with {Territory=281},def with {UnlockQuest=66897}})
    {
        var other=new DutySession(bad,instance,DutyParty.Plan(bad.TotalPlayers,"tank")!,(152,0,0,0,0));
        other.Enter(0);
        other.BossDown(1);
        Eq(0,contracts.Apply(catalog,log,other,bad.Territory,instance).Count);
    }
    Eq(DutyPhase.Cleared,session.Phase);
    var originalSlot=session.Party[0];
    session.Party[0]=originalSlot with {Role="damage"};
    Eq(0,contracts.Apply(catalog,log,session,territory,instance).Count,"wrong role balance");
    session.Party.Clear();
    Eq(0,contracts.Apply(catalog,log,session,territory,instance).Count,"empty party");
    session.Party.AddRange(DutyParty.Plan(8,"tank")!);
    var stale=new DutyReturnReceipt(id,cfc,instance-1,territory,6,152);
    progress.PendingDutyReturn=stale;
    Eq(0,contracts.Apply(catalog,log,session,territory,instance).Count,"pending receipt");
    True(progress.PendingDutyReturn==stale,"pending receipt overwritten");
    progress.PendingDutyReturn=null;
    Eq(0,contracts.Apply(catalog,log,session,152,instance).Count);
    Eq(0,contracts.Apply(catalog,log,session,territory,instance+1).Count);
    Eq(5,progress.Seq);
    progress.Seq=6;
    True(contracts.ArrivedAfterDuty(catalog,log,id,instance,152)==null,"no receipt");
    progress.Seq=5;
    Eq(6,contracts.Apply(catalog,log,session,territory,instance).Single().Entry.Seq);
    log=JsonSerializer.Deserialize<ClientQuestLog>(JsonSerializer.Serialize(log))!;
    Eq(0,contracts.Apply(catalog,log,session,territory,instance).Count);
    Eq(0,rules.DutyCleared(log,cfc).Count);
    session.Leave();
    True(contracts.ArrivedAfterDuty(catalog,log,id,instance,territory)==null);
    True(contracts.ArrivedAfterDuty(catalog,log,id,instance+1,152)==null);
    Eq(6,log.Active[id].Seq);
    Eq("not-ready",rules.CompleteBlock(log,quest,1009097));
    var held=log.Active[id].PendingDutyReturn!;
    foreach(var bad in new[]{held with {Cfc=66},held with {Quest=66726},held with {Territory=1067},
        held with {Sequence=5},held with {Destination=374}})
    {
        log.Active[id].PendingDutyReturn=bad;
        True(contracts.ArrivedAfterDuty(catalog,log,id,instance,152)==null);
        Eq(6,log.Active[id].Seq);
    }
    log.Active[id].PendingDutyReturn=held;
    Eq(255,contracts.ArrivedAfterDuty(catalog,log,id,instance,152)!.Seq);
    True(log.Active[id].PendingDutyReturn==null);
    True(contracts.ArrivedAfterDuty(catalog,log,id,instance,152)==null);
    True(!log.Completed.Contains(id),"report remains required");
    True(rules.CompleteBlock(log,quest,1009097)==null);
    True(rules.CompleteBlock(log,quest,1009098)!=null);
});

Check("66897 CFC 72 requires a matching cleared session and advances only 1 to report", () =>
{
    const int id = 66897, cfc = 72, territory = 281, instance = 19;
    var source = Path.Combine(project, "data/original-client/quests/e27-gap-cap-2/66897.json");
    var copy = Path.Combine(Dir("leviathan-result"), "playable.json");
    File.WriteAllText(copy, JsonSerializer.Serialize(new { quests = new[] { JsonNode.Parse(File.ReadAllBytes(source)) } }));
    var catalog = QuestCatalog.Load(copy);
    var quest = catalog.Find(id)!;
    var entry = quest.Step(1)!;
    Eq("instance-entry", entry.Type);
    True(entry.DutyClearCfcId is null, "source has no result authority");
    Eq("report", quest.Step(255)!.Type);
    var contracts = new DutyQuestResults(Path.Combine(project, "data/original-client/duties/result-contracts"));
    var log = new ClientQuestLog();
    var progress = new QuestProgress { Seq = 1 };
    log.Active.Add(id, progress);
    QuestCatalog Replace(QuestStepDef replacement) => new QuestCatalog(
        new[] { quest with { Steps = quest.Steps.Select(s => s.Seq == replacement.Seq ? replacement : s).ToList() } },
        new Dictionary<int, HashSet<int>>());
    Eq(0, new QuestRules(catalog).DutyCleared(log, cfc).Count, "raw CFC");
    Eq(0, new QuestRules(Replace(entry with { DutyClearCfcId = cfc })).DutyCleared(log, cfc).Count, "raw explicit CFC");
    Eq(1, progress.Seq);

    // Simulate Cleared only. Boss 1 is not a binding for the live trial.
    var def = new DutyDef(cfc, "fixture", territory, 8, 1, 1, 10, id, [new DutyBoss("final", 1, "fixture")], [], null, null, 0);
    var session = new DutySession(def, instance, DutyParty.Plan(8,"tank")!, (1,2,3,4,5));
    void Reject(string reason, DutySession attempt, int zone = territory, int run = instance, QuestCatalog? alternative = null)
    {
        int before = progress.Seq;
        Eq(0, contracts.Apply(alternative ?? catalog, log, attempt, zone, run).Count, reason);
        Eq(before, progress.Seq, reason);
    }
    Reject("registration only", session);
    session.Enter(0);
    Reject("entry alone", session);
    session.BossDown(2);
    Reject("unknown boss", session);
    var abandoned = new DutySession(def, instance, DutyParty.Plan(8,"tank")!, (1,2,3,4,5));
    abandoned.Enter(0);
    abandoned.Leave();
    Reject("withdrawn", abandoned);
    session.BossDown(1);
    Eq(DutyPhase.Cleared, session.Phase);
    var originalSlot = session.Party[0];
    session.Party[0] = originalSlot with { Role = "damage" };
    Reject("wrong role balance", session);
    session.Party.Clear();
    Reject("empty party", session);
    session.Party.AddRange(DutyParty.Plan(8,"tank")!);
    Reject("wrong observed instance", session, run: instance + 1);
    Reject("wrong observed territory", session, zone: territory + 1);
    foreach (var (wrong, run) in new[] { (def with { Cfc = 66 }, instance), (def with { Territory = 282 }, instance),
        (def with { TotalPlayers = 4 }, instance), (def with { UnlockQuest = 69421 }, instance), (def, 0) })
    {
        var other = new DutySession(wrong, run, DutyParty.Plan(wrong.TotalPlayers,"tank")!, (1,2,3,4,5));
        other.Enter(0);
        other.BossDown(1);
        Eq(DutyPhase.Cleared, other.Phase);
        Reject("invalid duty or zero instance", other, wrong.Territory, run);
    }
    foreach (int assigned in new[] { 0, 66 })
        Reject("existing result authority", session, alternative: Replace(entry with { DutyClearCfcId = assigned }));
    Reject("wrong entry type", session, alternative: Replace(entry with { Type = "talk" }));
    Reject("wrong destination", session, alternative: Replace(quest.Step(255)! with { Type = "talk" }));
    progress.Seq = 0;
    Reject("not at entry step", session);
    progress.Seq = 1;
    Eq(id, contracts.Apply(catalog, log, session, territory, instance).Single().QuestId);
    Eq(255, progress.Seq);
    Reject("duplicate result", session);
    session.Leave();
    progress.Seq = 1;
    Reject("left after clear", session);
});

var seq = 0;
Operation Op() => new("sop-" + ++seq, "owner", "character");
string Dir(string tag) { var d = Path.Combine(tmpRoot, tag + "-" + Guid.NewGuid().ToString("N")); Directory.CreateDirectory(d); return d; }
Check("66992 QB89 prompt at sequence two only, adapted waves, retry and persisted report", () =>
{
    const int id=66992;
    var source=Path.Combine(project,"data/original-client/quests/e27-gap-data-4/66992.json");
    var copy=Path.Combine(Dir("duel89"),"playable.json");
    File.WriteAllText(copy,JsonSerializer.Serialize(new {quests=new[]{JsonNode.Parse(File.ReadAllBytes(source))}}));
    var catalog=QuestCatalog.Load(copy);
    var def=QuestBattleDef.Load(Path.Combine(project,"data/original-client/quest-battles/89.json"));
    var q=catalog.Find(id)! with {IsTrial=true};
    var rules=new QuestRules(catalog);
    var log=new ClientQuestLog();
    True(plain.Find(id)==null);
    string? Block()=>rules.AcceptBlock(log,q,"MRD",50,3);
    True(Block()!=null);
    log.Completed.Add(66989);
    foreach(int old in new[]{66990,66991})
    {
        log.Active[old]=new();
        True(Block()!=null);
        log.Active.Remove(old);
        log.Completed.Add(old);
    }
    Eq<string?>(null,Block(),"duel candidate");
    True(rules.AcceptBlock(log,catalog.Find(id)!,"MRD",50,3)!=null);
    rules.Accept(log,q,3);
    Duel89? Start(int npc=1009282,int scene=4,bool yes=true)=>Duel89.Begin(log,q,def,10,156,npc,4759661,scene,yes);
    True(Start()==null);
    True(!rules.Talk(log,q,1008969).Ok && rules.Talk(log,q,1008980).Ok);
    True(!rules.Talk(log,q,1009282).Ok && !rules.BattleResult(log,q,89,true).Ok);
    True(Start(1008969,3)==null && Start(scene:3)==null && Start(yes:false)==null);
    True(Duel89.Begin(log,q,def with {Waves=[]},10,156,1009282,4759661,4,true)==null);
    var attempt=Start()!;
    True(Start()==null);
    const string first="INIT_POP_1ST_01",second="INIT_POP_2ST_01";
    Eq(first,attempt.Start().Spawn.Single().Param);
    True(attempt.Observe(log,q,156,11,defeated:first)==null);
    Eq("not-in-current-wave",attempt.Observe(log,q,379,11,defeated:second)!.Reason);
    Eq(second,attempt.Observe(log,q,379,12,defeated:first)!.Spawn.Single().Param);
    Eq("lost",attempt.Observe(log,q,379,13,true,second)!.Phase);
    Eq(2,log.Active[id].Seq);
    Eq("lost",Start()!.Observe(log,q,379,1810,defeated:first)!.Phase);
    var interrupted=Start()!;
    log=JsonSerializer.Deserialize<ClientQuestLog>(JsonSerializer.Serialize(log))!;
    var win=Start()!;
    True(interrupted.Observe(log,q,379,11,defeated:first)==null);
    Eq("running",win.Observe(log,q,379,11,defeated:first)!.Phase);
    Eq("not-in-current-wave",win.Observe(log,q,379,12,defeated:first)!.Reason);
    True(rules.CompleteBlock(log,q,1009021)!=null);
    Eq("won",win.Observe(log,q,379,13,defeated:second)!.Phase);
    True(win.Observe(log,q,379,14,defeated:second)==null);
    log=JsonSerializer.Deserialize<ClientQuestLog>(JsonSerializer.Serialize(log))!;
    Eq(255,log.Active[id].Seq);
    True(rules.CompleteBlock(log,q,1009021)==null && rules.CompleteBlock(log,q,1008969)!=null);
    log.Active[id].Duel89Won=false;
    True(rules.CompleteBlock(log,q,1009021)!=null);
});

Check("66993 three city interviews, guard against stale contacts, reload and follow to 66994", () =>
{
    const int id=66993;
    string[] keys=["OF_RECRUITMENT","OF_QUEST_VARS","OF_QUEST_VARS_SEED","OF_SCENES_NEW","OF_QUEST_TRIAL","OF_QUEST_VARS_COMPLETE"];
    var saved=keys.ToDictionary(k=>k,k=>Environment.GetEnvironmentVariable(k));
    try
    {
        foreach(var k in keys) Environment.SetEnvironmentVariable(k,"1");
        Environment.SetEnvironmentVariable("OF_QUEST_TRIAL","66993");
        Environment.SetEnvironmentVariable("OF_QUEST_VARS_COMPLETE",null);
        QuestCatalog Load()=>QuestCatalog.LoadTrial(QuestTrial.Resolve(playable,project,Dir("recruit"),[id],Console.WriteLine),playable);
        True(plain.Find(id)==null);
        foreach(var k in keys)
        {
            var value=Environment.GetEnvironmentVariable(k);
            Environment.SetEnvironmentVariable(k,k=="OF_QUEST_VARS_COMPLETE"?"first":k=="OF_QUEST_VARS_SEED"?"off":"0");
            True(Load().Find(id)==null,"unsafe recruitment "+k);
            Environment.SetEnvironmentVariable(k,value);
        }
        var catalog=Load();
        True(catalog.Find(id) is {IsTrial:true});
        var data=JsonNode.Parse(File.ReadAllBytes(Path.Combine(project,"data/original-client/quests/trial/66993.json")))!;
        // Add only to this isolated catalog. No quest grant between the duel and recruitment.
        var duelSource=Path.Combine(project,"data/original-client/quests/e27-gap-data-4/66992.json");
        var copy=Path.Combine(Dir("duel-chain"),"playable.json");
        File.WriteAllText(copy,JsonSerializer.Serialize(new {quests=new[]{JsonNode.Parse(File.ReadAllBytes(duelSource))}}));
        var duel=QuestCatalog.LoadTrial(copy,playable).Find(66992)! with {IsTrial=true};
        var before=catalog;
        catalog=before.WithIsolatedTrial(duel);
        True(before.Find(66992)==null && catalog.Find(66992)==duel && catalog.Quests.Count==before.Quests.Count+1);
        True(before.QuestExp!=null && ReferenceEquals(before.QuestExp,catalog.QuestExp));
        True(ReferenceEquals(before.Battles,catalog.Battles));
        True(before.Aliases.Count>0 && before.Aliases.Count==catalog.Aliases.Count &&
            before.Aliases.All(p=>catalog.Aliases[p.Key].SetEquals(p.Value) && !ReferenceEquals(catalog.Aliases[p.Key],p.Value)));
        var def=QuestBattleDef.Load(Path.Combine(project,"data/original-client/quest-battles/89.json"));
        foreach(int pick in new[]{0,1,2})
        {
            var path=Path.Combine(Dir("recruit-run"),"careers.json");
            RunService Open()
            {
                var runs=new RunService(skills,path);
                runs.AttachItems(cat,starters);
                runs.AttachQuests(catalog,shops);
                return runs;
            }
            var s=Open();
            s.CreateCharacter(Op(),"MRD");
            s.GrantCareerExperience(Op(),"MRD",Enumerable.Range(1,49).Sum(RunService.CareerExperienceToNext));
            True(!s.QuestAccept(Op(),id,1009021).Accepted);
            s.QuestGrant(Op(),[69421]);
            True(!s.QuestAccept(Op(),66992,1008969).Accepted);
            True(s.QuestAccept(Op(),66989,1009097).Accepted);
            True(s.QuestTalk(Op(),66989,1003027).Accepted);
            True(s.QuestTalk(Op(),66989,1009096).Accepted);
            True(s.QuestComplete(Op(),66989,1008969,-1).Accepted);
            s=Open();
            True(s.QuestAccept(Op(),66992,1008969).Accepted);
            True(s.QuestTalk(Op(),66992,1008980).Accepted);
            True(!s.QuestTalk(Op(),66992,1009282).Accepted);
            True(!s.QuestBattleResult(Op(),66992,89,true).Accepted);
            QuestOutcome Replay(params RunService.DuelObservation[] events)=>
                s.ReplayDuel89(Op(),def,156,1009282,4759661,4,true,events);
            var first=new RunService.DuelObservation(1,379,false,"INIT_POP_1ST_01");
            var second=new RunService.DuelObservation(2,379,false,"INIT_POP_2ST_01");
            True(!Replay(first).Accepted && !Replay(first,second with {Down=true}).Accepted);
            Eq("not-in-current-wave",Replay(second with {Seconds=0},first,second).Reason,"wrong wave");
            Eq("invalid-observation",Replay(first,second with {Seconds=0}).Reason,"time regression");
            True(!Replay(first,first,second).Accepted,"duplicate wave was ignored");
            Eq("events-after-end",Replay(first,second,second with {Seconds=3,Down=true}).Reason,"terminal suffix");
            s=Open();
            True(!s.QuestComplete(Op(),66992,1009021,0).Accepted);
            foreach(var time in new[]{double.NaN,double.PositiveInfinity,double.NegativeInfinity})
                Eq("invalid-observation",Replay(first,second with {Seconds=time}).Reason,"non-finite observation");
            var receipt=Op();
            QuestOutcome Settle(RunService.DuelObservation last) =>
                s.ReplayDuel89(receipt,def,156,1009282,4759661,4,true,observations:[first,last]);
            True(Settle(second).Accepted);
            s=Open();
            True(Settle(second).Accepted,"same settlement after reload");
            try
            {
                Settle(second with {Down=true});
                throw new InvalidDataException("altered duel settlement accepted");
            }
            catch(RuleException ex) when(ex.Code=="operation-conflict") {}
            s=Open();
            True(!Replay(first,second).Accepted && !s.QuestAccept(Op(),id,1009021).Accepted);
            True(!s.QuestComplete(Op(),66992,1009021,-1).Accepted);
            var prize=s.QuestComplete(Op(),66992,1009021,pick);
            int[] awards=[5677,5682,5717];
            True(prize.Accepted && prize.Reward is {Gil:1220,Items:[{Count:1}]} &&
                prize.Reward.Items[0].ItemId==awards[pick],"duel award "+prize);
            s=Open();
            True(!s.QuestComplete(Op(),66992,1009021,2).Accepted);
            int zone=0;
            System.Numerics.Vector3 feet=default;
            QuestHost HostAt()=>new(s,_=>Op(),Console.WriteLine){RecruitmentTrial=true,CurrentTerritory=()=>zone,
                TownPosition=()=>feet};
            var host=HostAt();
            int[][] scenes=[[0],[2],[3,4,6,8,10],[12],[13],[14,15,17,19],[22],[25],[26,27,29,31,33],[35],[38]];
            foreach(var step in data["steps"]!.AsArray())
            {
                int stage=(int)step!["seq"]!;
                var targets=step["targetEnpc"]!.AsArray();
                int seen=0,mask=0;
                foreach(int index in Enumerable.Range(0,targets.Count).Select(i=>pick==0?i:pick==1?targets.Count-1-i:(i+1)%targets.Count))
                {
                    var t=targets[index]!;
                    zone=(int)t["territoryId"]!;
                    var pos=t["position"]!;
                    feet=new((float)pos[0]!, (float)pos[1]!, (float)pos[2]!);
                    int scene=scenes[stage==255?10:stage][index];
                    var m=new JsonObject{["type"]="quest-op",["op"]=stage==0?"accept":stage==255?"complete":"talk",
                        ["questId"]=id,["seq"]=stage,["npc"]=(int)t["enpcBaseId"]!,["instance"]=(int)t["levelRow"]!,
                        ["scene"]=scene,["choice"]=-1,["result"]=1};
                    JsonObject Send()=>J(host.Handle(m)!);
                    zone++;
                    True(!(bool)Send()["accepted"]!);
                    zone--;
                    m["scene"]=stage==9?25:99;
                    True(!(bool)Send()["accepted"]!);
                    m["scene"]=scene;
                    var reply=Send();
                    True((bool)reply["accepted"]!,"stage "+stage+" "+reply);
                    seen++;
                    mask|=1<<index;
                    s=Open();
                    host=HostAt();
                    True(!(bool)Send()["accepted"]!,"replay");
                    if (seen<targets.Count)
                    {
                        var e=s.GetQuestSnapshot(Op()).Active.Single(x=>x.Quest==id);
                        Eq(stage,e.Seq);
                        Eq(mask,e.Counters["recruitmentMask"]);
                        Eq(seen,e.Vars[0]);
                    }
                    if (stage==255) Eq(5000L,(long)reply["reward"]!["gil"]!);
                }
            }
            True(s.GetQuestSnapshot(Op()).Completed.Contains(id));
            True(s.QuestAccept(Op(),66994,1008969).Accepted);
            True(!s.QuestComplete(Op(),66994,1006384,-1).Accepted);
            True(s.QuestTalk(Op(),66994,1006530).Accepted);
            s=Open();
            var r=s.QuestComplete(Op(),66994,1006384,-1);
            True(r.Accepted && r.Reward?.Gil==433);
            True(!s.QuestComplete(Op(),66994,1006384,-1).Accepted);
        }
    }
    finally {foreach(var kv in saved) Environment.SetEnvironmentVariable(kv.Key,kv.Value);}
});

Check("66989 requires 69421, two ordered talks, reload and one payout", () =>
{
    const int id=66989;
    var path=Path.Combine(Dir("after-ramuh"),"careers.json");
    var s=new RunService(skills,path);
    s.AttachItems(cat,starters);
    s.AttachQuests(plain,shops);
    s.CreateCharacter(Op(),"MRD");
    s.GrantCareerExperience(Op(),"MRD",Enumerable.Range(1,49).Sum(RunService.CareerExperienceToNext));
    True(!s.QuestAccept(Op(),id,1009097).Accepted);
    s.QuestGrant(Op(),[69421]);
    True(s.QuestAccept(Op(),id,1009097).Accepted);
    True(!s.QuestTalk(Op(),id,1009096).Accepted);
    True(s.QuestTalk(Op(),id,1003027).Accepted);
    s=new RunService(skills,path);
    s.AttachItems(cat,starters);
    s.AttachQuests(plain,shops);
    True(!s.QuestComplete(Op(),id,1008969,-1).Accepted);
    True(s.QuestTalk(Op(),id,1009096).Accepted);
    var result=s.QuestComplete(Op(),id,1008969,-1);
    True(result.Accepted && result.Reward?.Gil==658);
    True(!s.QuestComplete(Op(),id,1008969,-1).Accepted);
    True(s.GetQuestSnapshot(Op()).Completed.Contains(id));
});

Check("65949 trial is opt-in with three talk stages", () =>
{
    var root = Dir("limsa-trial");
    Eq(playable, QuestTrial.Resolve(playable, project, root, [], _ => {}));
    True(plain.Find(65949) is null);
    var catalog = QuestCatalog.Load(QuestTrial.Resolve(playable, project, root, [65949], _ => {}));
    var q = catalog.Find(65949)!;
    True(q.Previous.SequenceEqual(new[] { 65951 }));
    var rules = new QuestRules(catalog);
    var log = new ClientQuestLog();
    var (progress, _) = rules.Accept(log, q, 26);
    foreach (int stage in new[] { 1, 2, 3 })
    {
        Eq(stage, progress.Seq);
        True(!rules.Talk(log, q, -1).Ok);
        True(rules.Talk(log, q, q.Step(stage)!.TargetNpcs.First()).Ok);
    }
    Eq(255, progress.Seq);
});
var merged = QuestCatalog.Load(QuestTrial.Resolve(playable, project, Dir("merged"), install, _ => { }));
RunService Fresh(string tag, QuestCatalog quests, int level, params int[] done)
{
    var s = new RunService(skills, Path.Combine(Dir(tag), "careers.json"));
    s.AttachItems(cat, starters);
    s.AttachQuests(quests, shops);
    s.CreateCharacter(Op(), "MRD");
    if (level > 1) s.GrantCareerExperience(Op(), "MRD", Enumerable.Range(1, level - 1).Sum(RunService.CareerExperienceToNext));
    if (done.Length > 0) s.QuestGrant(Op(), done);
    Eq(level, s.GetQuestSnapshot(Op()).Level, "character level");
    return s;
}
JsonObject J(object o) => JsonNode.Parse(JsonSerializer.Serialize(o))!.AsObject();
JsonObject Msg(QuestHost host, string op, int quest, string extra = "") =>
    J(host.Handle(JsonNode.Parse("{\"type\":\"quest-op\",\"ctx\":7,\"op\":\"" + op + "\",\"questId\":" + quest + extra + "}")!.AsObject())!);
(QuestHost Host, List<string> Said, List<IReadOnlyList<StoryQuestSpawn>> Spawns) Host(RunService s, QuestCatalog quests, StationTrial.Switches sw)
{
    var said = new List<string>(); var spawns = new List<IReadOnlyList<StoryQuestSpawn>>();
    var host = new QuestHost(s, _ => Op(), said.Add, spawns.Add);
    if (sw.Any)      // the same three lines as Program.cs Load
    {
        var station = new StationTrial(sw, quests, s, _ => Op(), said.Add);
        host.StationEventEnemies = station.EventEnemies;
        if (station.BattleMode is not null) { host.StationBattleEnter = station.BattleEnter; host.StationBattleCheck = station.BattleCheck; }   // E28: + battle-check
    }
    return (host, said, spawns);
}
int Seq(RunService s, int quest) => s.GetQuestSnapshot(Op()).Active.FirstOrDefault(e => e.Quest == quest)?.Seq ?? -1;
JsonNode Pilot(int id) => pilots.Single(q => (int)q["questId"]! == id);

Check("switches_are_parsed_per_call_and_a_battle_mode_must_be_named", () =>
{
    var e0 = Environment.GetEnvironmentVariable(StationTrial.EventEnemiesSwitch); var b0 = Environment.GetEnvironmentVariable(StationTrial.BattleSwitch);
    try
    {
        Environment.SetEnvironmentVariable(StationTrial.EventEnemiesSwitch, null); Environment.SetEnvironmentVariable(StationTrial.BattleSwitch, null);
        True(StationTrial.FromEnvironment() == StationTrial.Switches.Off && !StationTrial.FromEnvironment().Any, "unset = off");
        Environment.SetEnvironmentVariable(StationTrial.EventEnemiesSwitch, "1");
        True(StationTrial.FromEnvironment() is { EventEnemies: true, BattleMode: null }, "event enemies only");
        Environment.SetEnvironmentVariable(StationTrial.EventEnemiesSwitch, "true"); True(!StationTrial.FromEnvironment().Any, "only the exact value 1 is on");
        foreach (var bad in new[] { "1", "yes", "win", "" }) { Environment.SetEnvironmentVariable(StationTrial.BattleSwitch, bad); True(!StationTrial.FromEnvironment().Any, "battle value '" + bad + "' is off"); }
        Environment.SetEnvironmentVariable(StationTrial.BattleSwitch, " Prompt "); Eq("prompt", StationTrial.FromEnvironment().BattleMode, "prompt");
        Environment.SetEnvironmentVariable(StationTrial.BattleSwitch, "aid-win"); Eq("aid-win", StationTrial.FromEnvironment().BattleMode, "aid-win");
        Eq("OF_QUEST_BATTLE=aid-win", StationTrial.FromEnvironment().Describe(), "describe");
    }
    finally { Environment.SetEnvironmentVariable(StationTrial.EventEnemiesSwitch, e0); Environment.SetEnvironmentVariable(StationTrial.BattleSwitch, b0); }
});

Check("the_environment_is_read_by_main_only_and_never_by_the_quest_host", () =>
{
    var program = File.ReadAllText(Path.Combine(project, "src/Reimagined.OriginalFront/Program.cs"));
    Eq(1, program.Split("StationTrial.FromEnvironment()").Length - 1, "Program.cs reads the switches in exactly one place");
    True(program.Contains("bridge.StationSwitches = StationTrial.FromEnvironment();"), "and that place is the live Bridge of Main");
    True(program.Contains("new Bridge(a) { QuestTrialIds = QuestTrial.FromEnvironment() }"), "the E26-testplay line is unchanged");
    var host = File.ReadAllText(Path.Combine(project, "src/Reimagined.OriginalFront/QuestHost.cs"));
    True(!host.Contains("GetEnvironmentVariable(\"" + StationTrial.EventEnemiesSwitch) && !host.Contains("GetEnvironmentVariable(\"" + StationTrial.BattleSwitch)
        && !host.Contains("GetEnvironmentVariable(StationTrial."), "QuestHost.cs reads neither variable");
    var station = File.ReadAllText(Path.Combine(project, "src/Reimagined.OriginalFront/StationTrial.cs"));
    True(!station.Contains("static bool") && !station.Contains("static readonly bool") && !station.Contains("static string? "), "no cached static switch value");
    Eq(1, station.Split("Environment.GetEnvironmentVariable(EventEnemiesSwitch)").Length - 1, "one environment read (FromEnvironment)");
});

Check("capability_lists_and_catalog_are_untouched_and_the_trial_quests_stay_unreachable", () =>
{
    True(QuestCatalog.FrontServedCapabilities.SetEquals(new[] { "guild-join", "scene-zone-move", "hand-over", "cutscene", "quest-var-sync", "quest-battle", "event-abort-cleanup" }), "seven listed capabilities (E28 + quest-var-sync, served only with OF_QUEST_VARS=1; + quest-battle, served only with OF_QB_PROMPT=1 in instance mode, per quest; + event-abort-cleanup, served only with OF_EVENT_ABORT on, carried by no quest)");
    True(!QuestHost.EventEnemiesEnabled, "the served-capability switch of the K1 wiring is still off");
    Eq(plain.Quests.Count + install.Length, merged.Quests.Count, "merged = playable + the not-listed pilots");
    foreach (var q in plain.Quests.Values) Eq(plain.Reachable(q.Id), merged.Reachable(q.Id), $"reachable {q.Id}");
    foreach (var p in pilots)
    {
        var id = (int)p["questId"]!; var q = merged.Find(id)!;
        True(q.Name == (string)p["name"]! && q.Level == (int)p["level"]!, $"{id} name / level as in the data");
        True(q.Capabilities.SequenceEqual(p["capabilities"]!.AsArray().Select(c => (string)c!)), $"{id} keeps its capabilities");
        True(q.Capabilities.Any(c => !QuestCatalog.FrontServedCapabilities.Contains(c)) && !merged.Reachable(id), $"{id} has a closed capability and is not reachable");
    }
    var a = Fresh("lock-a", plain, 1); var b = Fresh("lock-b", merged, 1);
    True(a.QuestLockInterimList().Select(x => x.QuestId).SequenceEqual(b.QuestLockInterimList().Select(x => x.QuestId)), "interim skill lock list unchanged");
});

Check("off_battle_enter_is_unknown_op_and_no_event_enemy_is_spawned_or_credited", () =>
{
    var s = Fresh("off", merged, 10, 65999, 65933);
    var (host, said, spawns) = Host(s, merged, StationTrial.Switches.Off);
    True(host.StationBattleEnter is null && !host.StationEventEnemies, "members default off");
    True((bool)Msg(host, "accept", 66079, ",\"npc\":1002626")["accepted"]!, "accept 66079 (accept never checks capabilities)");
    var r = Msg(host, "battle-enter", 66079, ",\"questBattleId\":35,\"eobj\":2001582,\"instance\":4081044");
    True(!(bool)r["accepted"]! && (string)r["reason"]! == "unknown-op", "battle-enter: " + r["reason"]);
    var c = Msg(host, "battle-check", 66079, ",\"questBattleId\":35,\"eobj\":2001582,\"instance\":4081044,\"kind\":10");
    True(host.StationBattleCheck is null && !(bool)c["accepted"]! && (string)c["reason"]! == "unknown-op", "E28 battle-check off: unknown-op (" + c["reason"] + ")");
    Eq(1, Seq(s, 66079), "quest unchanged");
    True((bool)Msg(host, "accept", 65938, ",\"npc\":1003239")["accepted"]!, "accept 65938");
    host.Sync(); host.RefreshSpawns();
    Eq(0, host.OnEnemyDefeated(962, "off-1", "qq65938.1.3927183.1").Count, "no credit");
    Eq(0, spawns.Count, "spawn sink never called");
    True(!(bool)Msg(host, "abandon", 65938)["accepted"]!, "abandon stays unknown-op");
    Eq(1, Seq(s, 65938), "65938 unchanged");
});

Check("k1_event_enemies_spawn_and_credit_with_the_switch", () =>
{
    foreach (var (quest, done, npcTalk) in new[] { (65938, 65933, 0), (69389, 65866, 0), (65951, 65948, 1002456) })
    {
        var p = Pilot(quest); var ee = p["eventEnemies"]!.AsArray().First()!;
        int name = (int)ee["bnpcNameId"]!, row = (int)ee["levelRow"]!, at = (int)ee["seq"]!, terr = (int)ee["territoryId"]!;
        var s = Fresh("k1-" + quest, merged, 10, done);
        var (host, said, spawns) = Host(s, merged, new(true, null));
        True((bool)Msg(host, "accept", quest, ",\"npc\":" + (int)p["issuer"]!["enpcBaseId"]!)["accepted"]!, $"accept {quest}");
        if (npcTalk != 0) { Eq(0, spawns[^1].Count, "no spawn before the K1 step"); True((bool)Msg(host, "talk", quest, ",\"npc\":" + npcTalk)["accepted"]!, "talk step"); }
        Eq(at, Seq(s, quest), "at the K1 step");
        var want = spawns[^1];
        Eq(quest==65938 ? 2 : 1, want.Count, $"{quest}: distinct event enemies");
        True(want[0].QuestId == quest && want[0].TodoIndex == at && want[0].LayoutInstanceId == row && want[0].BNpcNameId == name && want[0].TerritoryId == terr, "spawn identity from the Level row");
        Eq((string)ee["name"]!, want[0].Name, "TC name verbatim from the quest data");
        Eq((int)p["level"]!, want[0].Level, "quest level stats (INFERRED)");
        var id = $"qq{quest}.{at}.{row}.1";
        True(QuestHost.TryEventIdentity(id, out var iq, out var iseq, out var irow) && iq == quest && iseq == at && irow == row, "the id the field gives it parses back");
        Eq(0, host.OnEnemyDefeated(name, "ambient-" + quest, "m" + terr + ".1").Count, "an ambient monster of the same name is not a member");
        Eq(0, host.OnEnemyDefeated(name + 1, "wrong-" + quest, id).Count, "wrong BNpcName refused");
        var up = host.OnEnemyDefeated(name, "kill-" + quest, id);
        Eq(1, up.Count, "one quest-update");
        Eq("quest-update", (string)J(up[0])["type"]!, "message type");
        if (quest==65938)
        {
            Eq(3927183,row,"first listener");
            Eq(at,Seq(s,quest),"first kill alone cannot finish the K1 group");
            Eq(3927184,spawns[^1].Single().LayoutInstanceId,"second listener remains");
            Eq(0,host.OnEnemyDefeated(name,"repeat-first",id).Count,"no repeat credit");
            Eq(1,host.OnEnemyDefeated(name,"second","qq65938.1.3927184.1").Count,"second kill credited");
        }
        True(Seq(s, quest) != at, $"{quest} left the K1 step (now {Seq(s, quest)})");
        Eq(0, spawns[^1].Count, "nothing wanted any more");
        Eq(0, host.OnEnemyDefeated(name, "kill-" + quest, id).Count, "the same kill key never counts twice");
        Eq(0, host.OnEnemyDefeated(name, "late-" + quest, $"qq{quest}.{at}.{row}.2").Count, "a stale member of the finished step is ignored");
    }
});

Check("k1_switch_does_not_leak_into_other_quests_or_ops", () =>
{
    var s = Fresh("k1-leak", merged, 10, 65999);
    var (host, said, spawns) = Host(s, merged, new(true, null));
    True((bool)Msg(host, "accept", 66079, ",\"npc\":1002626")["accepted"]!, "accept 66079");
    Eq(0, spawns[^1].Count, "a quest without event enemies wants no spawn");
    Eq("unknown-op", (string)Msg(host, "battle-enter", 66079, ",\"questBattleId\":35,\"eobj\":2001582")["reason"]!, "battle-enter still needs its own switch");
    True((bool)Msg(host, "abandon", 66079)["accepted"]!, "abandon is enabled with event enemies (documented side effect)");
});

Check("event_object_rules_walks_65913_65915_66003", () =>
{
    var s = Fresh("eobj", merged, 10, 65912, 66002);
    var (host, said, _) = Host(s, merged, StationTrial.Switches.Off);     // the interact op needs no switch on the host
    True((bool)Msg(host, "accept", 65913, ",\"npc\":1000435")["accepted"]!, "accept 65913");
    var objs = Pilot(65913)["eventObjects"]!.AsArray().Select(o => ((int)o!["eobjBaseId"]!, (int)o["placements"]![0]!["instanceId"]!)).ToList();
    Eq(4, objs.Count, "four objects");
    for (var i = 0; i < objs.Count; i++)
    {
        var r = Msg(host, "interact", 65913, $",\"eobj\":{objs[i].Item1},\"instance\":{objs[i].Item2}");
        True((bool)r["accepted"]!, $"object {i}: {r["reason"]}");
        Eq(i == 3 ? 255 : 1, (int)r["entry"]!["seq"]!, "sequence");
        if (i < 3)
        {
            Eq(i + 1, (int)r["entry"]!["counters"]!["UI8AL"]!, "counter");
            Eq("already-credited", (string)Msg(host, "interact", 65913, $",\"eobj\":{objs[i].Item1},\"instance\":{objs[i].Item2}")["reason"]!, "same object again");
        }
    }
    True((bool)Msg(host, "complete", 65913, ",\"npc\":1000436")["accepted"]!, "report 65913");
    True((bool)Msg(host, "accept", 65915, ",\"npc\":1000436")["accepted"]!, "accept 65915");
    True((bool)Msg(host, "talk", 65915, ",\"npc\":1000748")["accepted"]!, "65915 seq 1 talk");
    host.CurrentTerritory=()=>132;
    Eq("wrong-survey-zone", (string)Msg(host, "interact", 65915, ",\"eobj\":2000689,\"instance\":3687684")["reason"]!, "pouch outside Central Shroud");
    host.CurrentTerritory=()=>148;
    Eq("wrong-pouch-site", (string)Msg(host, "interact", 65915, ",\"eobj\":2000689,\"instance\":3687683")["reason"]!, "pouch at campfire");
    Eq("wrong-eobj", (string)Msg(host, "interact", 65915, ",\"eobj\":2000748,\"instance\":3800559")["reason"]!, "an object of another quest");
    var one = Msg(host, "interact", 65915, ",\"eobj\":2000689,\"instance\":3687684");
    True((bool)one["accepted"]! && (int)one["entry"]!["seq"]! == 255, "65915 seq 2 object -> report step");
    True((bool)Msg(host, "accept", 66003, ",\"npc\":1002627")["accepted"]!, "accept 66003");
    True((bool)Msg(host, "talk", 66003, ",\"npc\":1002629")["accepted"]!, "66003 seq 1 talk");
    var three = Pilot(66003)["eventObjects"]!.AsArray().Select(o => ((int)o!["eobjBaseId"]!, (int)o["placements"]![0]!["instanceId"]!)).ToList();
    for (var i = 0; i < 3; i++)
    {
        var r = Msg(host, "interact", 66003, $",\"eobj\":{three[i].Item1},\"instance\":{three[i].Item2}");
        True((bool)r["accepted"]! && (int)r["entry"]!["seq"]! == (i == 2 ? 255 : 2), $"66003 object {i}: {r["reason"]}");
        if (i < 2) Eq(i + 1, (int)r["entry"]!["counters"]!["UI8AH"]!, "counter UI8AH");
    }
});

Check("battle_prompt_mode_refuses_and_changes_nothing", () =>
{
    var s = Fresh("prompt", merged, 5, 65999);
    var (host, said, _) = Host(s, merged, new(false, StationTrial.BattlePrompt));
    True((bool)Msg(host, "accept", 66079, ",\"npc\":1002626")["accepted"]!, "accept");
    var r = Msg(host, "battle-enter", 66079, ",\"questBattleId\":35,\"eobj\":2001582,\"instance\":4081044");
    True(!(bool)r["accepted"]! && (string)r["reason"]! == StationTrial.NotServed && (string)r["op"]! == "battle-enter" && (long)r["ctx"]! == 7, r.ToJsonString());
    Eq(1, Seq(s, 66079), "quest unchanged");
    True(said.Any(x => x.Contains("not served") && x.Contains("quest unchanged")), "the host says why");
    Eq("wrong-battle", (string)Msg(host, "battle-enter", 66079, ",\"questBattleId\":36,\"eobj\":2001582")["reason"]!, "a battle of another quest");
    Eq("not-active", (string)Msg(host, "battle-enter", 65938, ",\"questBattleId\":35")["reason"]!, "inactive quest");
    Eq("unknown-quest", (string)Msg(host, "battle-enter", 1, ",\"questBattleId\":35")["reason"]!, "unknown quest");
    // E28 qb-entry-ct9003: the CT 9003 check answers the same refusal and changes nothing
    var c = Msg(host, "battle-check", 66079, ",\"questBattleId\":35,\"eobj\":2001582,\"instance\":4081044,\"kind\":10");
    True(!(bool)c["accepted"]! && (string)c["reason"]! == StationTrial.NotServed && (string)c["op"]! == "battle-check" && (long)c["ctx"]! == 7, c.ToJsonString());
    Eq("wrong-battle", (string)Msg(host, "battle-check", 66079, ",\"questBattleId\":36,\"eobj\":2001582")["reason"]!, "check: a battle of another quest");
    Eq(1, Seq(s, 66079), "quest unchanged by the checks");
});

Check("battle_aid_win_passes_the_prompt_step_and_the_battle_step_once", () =>
{
    var s = Fresh("aid", merged, 5, 65999);
    var (host, said, _) = Host(s, merged, new(false, StationTrial.BattleAidWin));
    True((bool)Msg(host, "accept", 66079, ",\"npc\":1002626")["accepted"]!, "accept");
    var bad = Msg(host, "battle-enter", 66079, ",\"questBattleId\":35,\"eobj\":2001583,\"instance\":4081044");
    True(!(bool)bad["accepted"]! && (string)bad["reason"]! == "wrong-eobj" && Seq(s, 66079) == 1, "wrong object: refused, quest unchanged (" + bad["reason"] + ")");
    var none = Msg(host, "battle-enter", 66079, ",\"questBattleId\":35");
    True(!(bool)none["accepted"]! && (string)none["reason"]! == "prompt-step-not-passable" && Seq(s, 66079) == 1, "no object named: refused");
    // E28 qb-entry-ct9003: battle-check accepts the passable prompt without touching the quest, refuses the unpassable one
    var ck = Msg(host, "battle-check", 66079, ",\"questBattleId\":35,\"eobj\":2001582,\"instance\":4081044,\"kind\":10");
    True((bool)ck["accepted"]! && ck["reason"] is null && ck["entry"] is null && Seq(s, 66079) == 1, "check accepted, quest unchanged: " + ck.ToJsonString());
    Eq("prompt-step-not-passable", (string)Msg(host, "battle-check", 66079, ",\"questBattleId\":35")["reason"]!, "check with no object named");
    var r = Msg(host, "battle-enter", 66079, ",\"questBattleId\":35,\"eobj\":2001582,\"instance\":4081044");
    True((bool)r["accepted"]! && (string)r["op"]! == "battle-enter" && (int)r["entry"]!["seq"]! == 255, r.ToJsonString());
    Eq(255, Seq(s, 66079), "report step");
    True(said.Any(x => x.Contains("TEST AID") && x.Contains("no fight")), "labelled TEST AID in the host log");
    Eq("not-a-battle-prompt-step", (string)Msg(host, "battle-enter", 66079, ",\"questBattleId\":35,\"eobj\":2001582,\"instance\":4081044")["reason"]!, "second enter refused");
    // a save that is already on the battle step (the prompt step was passed by a plain interact): only the result is applied
    var s2 = Fresh("aid2", merged, 5, 65999);
    var (host2, _, _) = Host(s2, merged, new(false, StationTrial.BattleAidWin));
    True((bool)Msg(host2, "accept", 66079, ",\"npc\":1002626")["accepted"]!, "accept");
    True((bool)Msg(host2, "interact", 66079, ",\"eobj\":2001582,\"instance\":4081044")["accepted"]! && Seq(s2, 66079) == 2, "plain interact -> battle step");
    True((bool)Msg(host2, "battle-enter", 66079, ",\"questBattleId\":35")["accepted"]! && Seq(s2, 66079) == 255, "battle step passed");
});

Check("battle_aid_win_on_an_npc_prompt_step_uses_talk", () =>
{
    // synthetic quest in the NPC-prompt shape (talk step, then the quest-battle step; the battle id only in the quest's list). No such
    // quest is allow-listed on the front: the station quests of this shape (65665, 66005, 65856) are blocked by data gaps.
    var q = new QuestDef(9401, "syn9401", 1, "", 0, [], "all", 100, 100,
        [new(0, "accept", [100], []), new(1, "talk", [101], []), new(2, "quest-battle", [], []), new(255, "report", [100], [])],
        new QuestRewardDef(0, 0, [], [])) { QuestBattleIds = [9] };
    var cat1 = new QuestCatalog([q], new Dictionary<int, HashSet<int>>());
    var s = Fresh("npc-prompt", cat1, 1);
    var (host, _, _) = Host(s, cat1, new(false, StationTrial.BattleAidWin));
    True((bool)Msg(host, "accept", 9401, ",\"npc\":100")["accepted"]!, "accept");
    Eq("wrong-battle", (string)Msg(host, "battle-enter", 9401, ",\"questBattleId\":8,\"npc\":101")["reason"]!, "not the quest's battle");
    Eq("wrong-npc", (string)Msg(host, "battle-enter", 9401, ",\"questBattleId\":9,\"npc\":100")["reason"]!, "the prompt NPC must be the step's target");
    Eq(1, Seq(s, 9401), "refusals change nothing");
    var r = Msg(host, "battle-enter", 9401, ",\"questBattleId\":9,\"npc\":101");
    True((bool)r["accepted"]! && Seq(s, 9401) == 255, $"prompt step and battle step passed ({r["reason"]})");
});

Check("emote_credit_names_the_npc_by_its_enpc_base_id_string", () =>
{
    var p = Pilot(69393); var step = p["emoteSteps"]!.AsArray().Single()!;
    var npcs = step["npcs"]!.AsArray().Select(n => (int)n!).ToArray(); var emote = (int)step["emoteIds"]![0]!; var at = (int)step["seq"]!;
    var q = merged.Find(69393)!;
    var s = Fresh("emote", merged, q.Level, q.Previous.ToArray());
    var (host, said, _) = Host(s, merged, StationTrial.Switches.Off);     // the emote credit needs no switch on the host
    True((bool)Msg(host, "accept", 69393, ",\"npc\":" + q.IssuerNpc)["accepted"]!, "accept 69393");
    for (var guard = 0; guard < 5 && Seq(s, 69393) != at; guard++) foreach (var n in q.Step(Seq(s, 69393))!.TargetNpcs) Msg(host, "talk", 69393, ",\"npc\":" + n);
    Eq(at, Seq(s, 69393), "at the emote step");
    True(host.OnEmote(emote, "m152.7") is null, "a rules actor id (what the front sends without the switch) credits nothing");
    True(host.OnEmote(emote + 1, npcs[0].ToString()) is null, "wrong emote");
    for (var i = 0; i < npcs.Length; i++)
    {
        var u = host.OnEmote(emote, npcs[i].ToString());
        True(u is not null, $"emote at {npcs[i]} credited");
        var e = J(u!)["entry"]!;
        if (i < npcs.Length - 1) { Eq(at, (int)e["seq"]!, "still on the step"); Eq(i + 1, (int)e["counters"]!["UI8AL"]!, "counter"); True(host.OnEmote(emote, npcs[i].ToString()) is null, "same NPC again"); }
        else True((int)e["seq"]! != at, "all NPCs done: next sequence");
    }
});

// Live3 counted three different sylphs, but only a target selection at the receiver.
// A valid server report here does not establish that the client sent a Talk.
Check("69393_all_orders_distinct_dances_then_single_report", () =>
{
    const int quest = 69393, receiver = 1006674;
    var q = merged.Find(quest)!;
    Eq(receiver, q.ReceiverNpc);
    int[] targets = [1000576, 1000563, 1000587];
    int routes = 0;
    foreach (int first in targets)
    foreach (int second in targets.Where(x => x != first))
    {
        int last = targets.Single(x => x != first && x != second);
        using var service = Fresh("dance", merged, q.Level, q.Previous.ToArray());
        var (host, _, _) = Host(service, merged, StationTrial.Switches.Off);
        True((bool)Msg(host, "accept", quest, ",\"npc\":" + q.IssuerNpc)["accepted"]!, "accept");
        JsonObject Report() => Msg(host, "complete", quest, ",\"npc\":" + receiver);
        int count = 0;
        foreach (int target in new[] { first, second, last })
        {
            True(!(bool)Report()["accepted"]!, "report before all three");
            var update = host.OnEmote(11, target.ToString());
            True(update is not null, $"missing credit for {target}");
            var step = J(update!)["entry"]!;
            Eq(++count < 3 ? 1 : 255, (int)step["seq"]!, "dance sequence");
            if (count < 3) Eq(count, (int)step["counters"]!["UI8AL"]!, "shared counter");
            True(host.OnEmote(11, target.ToString()) is null, "repeated dance");
        }
        Eq(255, Seq(service, quest), "await report");
        True(!(bool)Msg(host, "complete", quest, ",\"npc\":" + first)["accepted"]!, "wrong receiver");
        True((bool)Report()["accepted"]!, "receiver");
        True(!(bool)Report()["accepted"]!, "second report");
        routes++;
    }
    Eq(6, routes);
});

Check("quest_roam_follows_66069_counters_and_stops_at_report", () =>
{
    var log = new ClientQuestLog();
    log.Active.Add(66069, new QuestProgress { Seq = 2 });
    var rules = new QuestRules(plain);
    var targets = new[] { 262, 632, 318 };
    True(QuestRoam.Wanted(plain, log, false) is null, "off must not filter");
    True(QuestRoam.Wanted(null, log, true)!.Count == 0, "missing catalog");
    True(QuestRoam.Wanted(plain, null, true)!.Count == 0, "missing log");
    for (var i = 0; i < targets.Length; i++)
    {
        for (var n = 0; n < 3; n++)
        {
            var wanted = QuestRoam.Wanted(plain, log, true)!;
            True(wanted.SetEquals(targets.Skip(i)), "only unfilled objectives");
            True(!wanted.Overlaps(new[] { 0, 999999 }), "no eligible local spawn");
            Eq(1, rules.Kill(log, targets[i]).Count, "one actual credit");
        }
        Eq(0, rules.Kill(log, targets[i]).Count, "no overcredit");
    }
    Eq(255, log.Active[66069].Seq, "report");
    Eq(0, QuestRoam.Wanted(plain, log, true)!.Count, "no fallback at report");
    log.Active.Clear();
    Eq(0, QuestRoam.Wanted(plain, log, true)!.Count, "no fallback after hand-in");
    foreach (var seq in new[] { 1, 255 })
    {
        log.Active[69389] = new QuestProgress { Seq = seq };
        True(merged.Find(69389)!.Step(seq) is not null, "missing event fixture");
        Eq(0, QuestRoam.Wanted(merged, log, true)!.Count, "event enemy must not pull unrelated field monsters");
    }
});

// E27 quest-battle (OF_QUEST_BATTLE=instance): QuestBattleInstanceChecks.cs
var (qbPassed, qbTotal) = QuestBattleInstanceChecks.Run(project, tmpRoot); total += qbTotal; failed += qbTotal - qbPassed;

Console.WriteLine($"STATION TRIAL CHECKS {total - failed}/{total}");
return failed == 0 ? 0 : 1;

static string FindUp(string marker)
{
    var d = new DirectoryInfo(AppContext.BaseDirectory);
    while (d is not null && !File.Exists(Path.Combine(d.FullName, marker))) d = d.Parent;
    return d?.FullName ?? throw new InvalidOperationException("project root not found");
}
