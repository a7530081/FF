using System.Text.Json;
using Reimagined.Runs;
using static Reimagined.Runs.RelicFirstStep;

Directory.SetCurrentDirectory(args[0]);
var catalog = QuestCatalog.Load(args[1]);
var quest = catalog.Find(Id)!;
var skills = JobData.LoadManifest("data/jobs");
using var service = new RunService(skills, Path.GetFullPath("synthetic.json"));
service.AttachQuests(catalog);
service.AttachItems(ItemCatalog.Load("data/original-client/items/items.json"), StarterData.Load(Environment.CurrentDirectory));
int serial = 0;
Operation Op(string who = "main") => new($"relic-{++serial}", "owner-" + who, who);
void Check(bool ok, string label)
{
    if (!ok) throw new InvalidDataException(label);
}
int Stage() => service.GetQuestSnapshot(Op()).Active.Single(e => e.Quest == Id).Seq;
foreach (var who in new[] { "main", "other" })
{
    service.CreateCharacter(Op(who), "GLA");
    service.FixtureVeteran(Op(who), true);
}
Check(!catalog.Reachable(Id), "disabled");
Check(service.QuestAccept(Op(), Id, 1016135).Reason == "prerequisite", "missing 67747");
Check(service.QuestAccept(Op(), 67747, 1013713).Entry?.Seq == 255, "previous quest");
Check(service.QuestComplete(Op(), 67747, 1016135, 0).Reward?.Gil == 1071, "conditional previous turn-in");
var accept = Op();
var accepted = service.QuestAccept(accept, Id, 1016135);
Check(accepted.Entry is { Seq: 1, AcceptJob: 19 }, "entry job and first step");
var gil = service.GetInventorySnapshot(Op()).Gil;
var current = new Session("main", accept.Id, 19);
var owner = current.Character;
var run = current.Acceptance;
var rowena = new Scene(owner, run, Id, 1, 19, 156, 4374262, 1001304, 2, true);
var syndony = new Scene(owner, run, Id, 2, 19, 156, 6111977, 1016289, 3, true);
var trade = new Scene(owner, run, Id, 255, 19, 402, 6084431, 1016135, 4, false);
int invalid = 0;
foreach (var scene in new[] { rowena, syndony })
{
    Check(service.QuestTalk(Op(), Id, scene.Npc).Reason == "not-a-talk-step", "plain talk");
    Check(service.QuestComplete(Op(), Id, trade.Npc, 0).Reason == "not-ready", "no early claim");
    Check(service.TryRelicTalk(Op("other"), run, scene, true) is null, "wrong character");
    Check(service.TryRelicTalk(Op(), run, scene, false) is null, "disabled");
    foreach (var bad in new[] { scene with { Character = "other" }, scene with { Acceptance = "old" },
        scene with { Quest = 67747 }, scene with { Job = 20 }, scene with { Seq = 255 },
        scene with { Level = 6149002 }, scene with { Territory = 402 }, scene with { Npc = 1016135 },
        scene with { Number = 4 }, scene with { Completed = false } })
    {
        Check(service.TryRelicTalk(Op(), run, bad, true) is null && Stage() == scene.Seq, "unsafe advance");
        invalid++;
    }
    Check(Qualified(current, scene.Seq, scene.Npc, null, true) == true, "no early item check");
    var operation = Op();
    int next = scene.Seq == 1 ? 2 : 255;
    Check(service.TryRelicTalk(operation, run, scene, true)?.Seq == next && Stage() == next, "talk advance");
    Check(service.TryRelicTalk(operation, run, scene, true)?.Seq == next && Stage() == next, "same receipt");
    Check(service.TryRelicTalk(Op(), run, scene, true) is null && Stage() == next, "stale scene return");
}
var log = new ClientQuestLog();
var snapshot = service.GetQuestSnapshot(Op());
var state = snapshot.Active.Single();
log.Active.Add(state.Quest, new QuestProgress { Seq = state.Seq, Slot = state.Slot, AcceptJob = state.AcceptJob });
int combinations = 0;
foreach (int? a in new int?[] { null, -1, 0, 1, 3 })
foreach (int? b in new int?[] { null, -1, 0, 1, 3 })
{
    var counts = new Dictionary<ItemQuery, int>();
    if (a.HasValue) counts.Add(new ItemQuery(13575, Filter, false, true), a.Value);
    if (b.HasValue) counts.Add(new ItemQuery(13576, Filter, false, true), b.Value);
    var inventory = new Inventory(current, Id, 255, counts);
    bool? expected = a is null or < 0 ? null : a == 0 ? false : b is null or < 0 ? null : b > 0;
    Check(Qualified(current, 255, trade.Npc, inventory, true) == expected, "pair");
    Check(CanShowTrade(log, current, trade, inventory, 0, true) == (expected == true), "preview readiness");
    Check(!CanShowTrade(log, current, trade, inventory, null, true), "unknown SEQ_0");
    Check(!CanShowTrade(log, current, trade, inventory, 255, true), "SEQ_0 collision");
    Check(!CanShowTrade(log, current, trade, inventory, 0), "default off");
    Check(!CanShowTrade(log, current, trade with { Level = 6149002 }, inventory, 0, true), "wrong marker");
    Check(!CanShowTrade(log, current, trade, inventory with { Session = current with { Character = "other" } }, 0, true), "other inventory");
    Check(!CanShowTrade(log, current, trade, inventory with { Quest = 67747 }, 0, true), "foreign quest");
    var changed = current with { CurrentJob = 20 };
    Check(!CanShowTrade(log, changed, trade with { Job = 20 }, inventory with { Session = changed }, 0, true), "job lock");
    combinations++;
}
foreach (var wrong in new[] { new ItemQuery(13575, "HQ", false, true), new ItemQuery(13575, Filter, true, true),
    new ItemQuery(13575, Filter, false, false), new ItemQuery(13576, Filter, false, true) })
{
    var inventory = new Inventory(current, Id, 255, new Dictionary<ItemQuery, int> { [wrong] = 1 });
    Check(Qualified(current, 255, trade.Npc, inventory, true) is null, "wrong lookup");
}
var receipt = trade with { Completed = true };
Check(DisplayAfterTrade(log, current, receipt) == null, "display disabled");
Check(DisplayAfterTrade(log, current, trade, true) == null, "no positive return");
Check(DisplayAfterTrade(log, current, receipt with { Acceptance = "old" }, true) == null, "stale receipt");
Check(DisplayAfterTrade(log, current, receipt with { Level = 6149002 }, true) == null, "wrong source");
Check(DisplayAfterTrade(log, current with { CurrentJob = 20 }, receipt with { Job = 20 }, true) == null, "current job");
Check(DisplayAfterTrade(log, current, receipt, true)?.SequenceEqual(new[] { 13611, 13624 }) == true, "PLD slots");
var displays = new Dictionary<int, int[]>();
foreach (var job in Enumerable.Range(1, 42))
{
    var simulated = new ClientQuestLog();
    simulated.Active.Add(Id, new QuestProgress { Seq = 255, Slot = 0, AcceptJob = job });
    var slots = DisplayAfterTrade(simulated, current with { CurrentJob = job }, receipt with { Job = job }, true);
    Check((slots != null) == Category107(job), "job display");
    if (slots != null) displays.Add(job, slots);
}
Check(!service.QuestHandOver(Op(), Id, trade.Npc).Accepted, "unverified hand-in");
Check(service.QuestComplete(Op(), Id, trade.Npc, 0).Reason == "not-ready", "missing trade receipt");
Check(Stage() == 255 && service.GetInventorySnapshot(Op()).Gil == gil, "no payout");
Console.WriteLine(JsonSerializer.Serialize(new { priorTurnInConditional = true, accepted = state.AcceptJob,
    stages = new[] { 1, 2, 255 }, invalid, combinations, additionalGil = 0, completed = false,
    displays }));
