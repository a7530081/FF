using System.Numerics;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront;
using Reimagined.Runs;
using Reimagined.Server;

// In-process rules only. Load the same gates in the same order as Bridge.Load.
string root = Directory.GetCurrentDirectory();
string source = Path.Combine(root, "data", "original-client");
var items = ItemCatalog.Load(Path.Combine(source, "items", "items.json"));
var skills = JobData.LoadManifest(Path.Combine(root, "data", "jobs"));
if (Environment.GetEnvironmentVariable("OF_DOH") == "1") skills.AttachArtisans(root, items);
var zones = TerritoryCatalog.Load(root, eager: false);
bool Map(int id) => zones.Map(id) is not null;
var original = QuestCatalog.Load(Path.Combine(source, "quests", "playable.json"));
var expansion = ExpansionQuestBridge.Attach(original, root, Map, Console.Error.WriteLine, items);
var unlock = UnlockRouteBridge.Attach(expansion.Catalog, root, Map, Console.Error.WriteLine, items);
var artisan = ArtisanRouteGate.Attach(unlock.Catalog, skills.Artisans, root, zones, Console.Error.WriteLine);
var catalog = artisan.Catalog;
var rules = new QuestRules(catalog);
var request = JsonNode.Parse(Console.In.ReadToEnd())!.AsObject();
var options = new JsonSerializerOptions { PropertyNamingPolicy = JsonNamingPolicy.CamelCase };
var jobs = QuestCatalog.ClassJobIds;
var placements = new List<object>();
var results = new List<object>();
var rows = new List<object>();

foreach (var q in catalog.Quests.Values.OrderBy(q => q.Id))
{
    // Isolate the class and capacity checks. Direct prerequisites in these in-memory logs
    // are hypothetical, including ones not currently offered in an uninterrupted run.
    var log = new ClientQuestLog { Completed = new SortedSet<int>(q.Previous) };
    var guild = q.Steps.Count == 1 && q.Steps[0].Type == "guild-join-dialogue";
    var start = q.StartClassJobId > 0 ? q.StartClassJobId : 7;
    string? Block(string job, int original)
    {
        string? result = rules.AcceptBlock(log, q, job, 100, original);
        return guild && result == "quest-log-full" ? null : result;
    }
    var jobResults = jobs.ToDictionary(p => p.Value, p => Block(p.Key, start));
    var selected = jobs.FirstOrDefault(p => jobResults[p.Value] is null);
    if (selected.Key == null) selected = new KeyValuePair<string, int>("THM", 7);
    var otherOriginal = Block(selected.Key, start == 7 ? 3 : 7);
    for (int slot = 0; slot < ClientQuestLog.Slots; slot++)
        log.Active[-1-slot] = new QuestProgress { Slot = slot, Seq = 1 };
    var noSpace = Block(selected.Key, start);
    var missing = q.Rewards.Items.Concat(q.Rewards.OptionalItems)
        .Where(i => items.Find(i.ItemId) == null).Select(i => i.ItemId).Distinct().ToArray();
    var blocked = jobs.Where(p => !QuestRules.ClassAllows(q, p.Key, start)).Select(p=>p.Value).ToArray();
    var wrongStart = !QuestRules.ClassAllows(q, selected.Key, start == 7 ? 3 : 7);
    rows.Add(new {
        q.Id, q.Level, q.IssuerNpc, q.ReceiverNpc, q.Previous, q.PreviousJoin, q.StartClassJobId, q.IsTrial,
        jobResults, selected = selected.Value, otherOriginal, noSpace, missing, guild, blocked, wrongStart,
        options = q.Rewards.OptionalItems.Select(i => i.ItemId),
        steps = q.Steps.Select(s => new { s.Seq, s.Type, targets = s.TargetNpcs }),
        unsupported = q.Capabilities.Where(c => !catalog.ServedFor(q,c)),
        reachable = catalog.Reachable(q.Id)
    });
}

foreach (var node in request["placements"]!.AsArray())
{
    var p = node!.AsArray();
    int territory = (int)p[0]!, npc = (int)p[1]!, instance = (int)p[2]!;
    placements.Add(new { territory, npc, instance, map = Map(territory),
        actor = zones.Npcs.Find(territory, npc, instance) != null });
}

foreach (var node in request["operations"]!.AsArray())
{
    var row = node!.AsObject();
    var command = row["command"]!.AsObject();
    var id = (int)command["questId"]!;
    var action = (string)command["op"]!;
    var seq = (int)command["seq"]!;
    var job = (int)row["job"]!;
    var zone = (int)row["zone"]!;
    var pos = row["position"]!.AsArray();
    var feet = new Vector3((float)pos[0]!, (float)pos[1]!, (float)pos[2]!);
    var def = catalog.Find(id) ?? throw new InvalidDataException($"Not registered {id}");
    var vars = row["vars"]!.AsArray().Select(x => (int)x!).ToArray();
    QuestSnapshot Snapshot() => new(seq == 0 ? [] : [new QuestEntry(0, id, seq, 0, job, vars, new())],
        def.Previous.ToList(), [], def.Level, jobs.Single(p=>p.Value==job).Key, job);
    bool Authorize(JsonObject msg, int territory) =>
        (expansion.Contains(id) || unlock.Contains(id) || artisan.Contains(id)) &&
        (!expansion.Contains(id) || expansion.Allow(id, action, msg, territory, feet, Snapshot)) &&
        (!unlock.Contains(id) || unlock.Allow(id, action, msg, territory, feet, Snapshot)) &&
        (!artisan.Contains(id) || artisan.Allow(id, action, msg, territory, feet, Snapshot));
    var incorrect = command.DeepClone().AsObject();
    incorrect["instance"] = -1;
    var wrongChoice = command.DeepClone().AsObject();
    wrongChoice["choice"] = int.MaxValue;
    results.Add(new { id, seq, action,
        ok = Authorize(command, zone), wrongZone = Authorize(command, 0),
        wrongTarget = Authorize(incorrect, zone),
        invalidChoice = action == "complete" && Authorize(wrongChoice, zone)
    });
}
// A separate, synthetic roster in the probe's own ignored temporary directory.
var idKey = Guid.NewGuid().ToString("N");
var temp = Directory.CreateDirectory(Path.Combine(root, "work/codex/integration/quest-path-audit/tmp", "roster-" + idKey));
var sessions = new List<JsonObject>();
using (var service = new RunService(skills, Path.Combine(temp.FullName, "synthetic.json"), saveMode: SaveMode.Deferred))
{
    service.AttachItems(items, StarterData.Load(root));
    service.AttachQuests(catalog);
    service.OriginalSoulCrystals = Environment.GetEnvironmentVariable("OF_SOUL_CRYSTALS") == "1" &&
        Environment.GetEnvironmentVariable("OF_CLASS_CHANGE") != "0";
    string actor = "a";
    int serial = 0;
    Operation Op(string tag) => new($"q-{++serial}-{tag}", "fixture", actor);
    var host = new QuestHost(service, Op, _ => { });
    JsonObject ToJson(object o) => JsonSerializer.SerializeToNode(o)!.AsObject();
    void Sync(int expected, bool startThm, bool startGla)
    {
        var projected = ToJson(host.Sync());
        var denied = projected["classBlocked"]!.AsArray().Select(j => (int)j!).ToArray();
        if ((int?)projected["jobId"] != expected || denied.Contains(65881) == startThm ||
            denied.Contains(65789) == startGla || !denied.SequenceEqual(denied.Distinct().Order()))
            throw new InvalidDataException("Invalid roster projection");
        sessions.Add(projected);
    }
    service.CreateCharacter(Op("create"), "THM");
    Sync(7, true, false);
    var stale = service.GetQuestSnapshot(Op("before"));
    var start = catalog.Find(65789)!;
    var forged = new JsonObject { ["type"]="quest-op", ["op"]="accept", ["questId"]=65789,
                            ["npc"]=start.IssuerNpc, ["classBlocked"]=new JsonArray(), ["ctx"]=1 };
    if ((bool?)ToJson(host.Handle(forged)!)["accepted"] != false)
        throw new InvalidDataException("Untrusted class gate");
    var guild = catalog.Find(65713)!;
    if (!service.QuestComplete(Op("join"), guild.Id, guild.IssuerNpc, 0).Accepted)
        throw new InvalidDataException("Guild join failed");
    service.SelectJob(Op("select"), "GLA");
    if (service.QuestClassBlocks(Op("stale"), stale).Length != catalog.Quests.Count)
        throw new InvalidDataException("Stale mirror must not authorize any offer");
    Sync(1, false, false);
    if (service.QuestAccept(Op("wrong"), start.Id, start.IssuerNpc).Accepted)
        throw new InvalidDataException("Selected class incorrectly became the original class");
    actor = "b";
    service.CreateCharacter(Op("create"), "GLA");
    Sync(1, false, true);
    if (!service.QuestAccept(Op("start"), start.Id, start.IssuerNpc).Accepted)
        throw new InvalidDataException("Valid class offer failed");
    Sync(1, false, true);
    actor = "a";
    service.SelectJob(Op("back"), "THM");
    Sync(7, true, false);
}
// Keep baseline map results above. This separate, in-memory control follows the existing
// opening registration only; it does not change the live flags or visit the zones.
var openingControl = OpeningData.Load(root).OrderBy(t => t.OpeningTerritory).Select(t => new
{
    zone = t.OpeningTerritory, city = t.CityTerritory,
    registered = zones.RegisterOpening(t.OpeningTerritory, t.CityTerritory) && Map(t.OpeningTerritory)
}).ToArray();
Console.WriteLine("QUEST_AUDIT " + JsonSerializer.Serialize(new { rows, placements, results, sessions, openingControl }, options));
