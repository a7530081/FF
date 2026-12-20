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
// Match the host's spawn-dataset preflight. The reviewed homes are candidates,
// not proof that the player visited the zone or defeated anything.
var supplySites = new List<FieldSpawn>();
if (ExpansionQuestTrials.RequestsSupply(Environment.GetEnvironmentVariable("OF_EXPANSION_QUEST_TRIAL")) &&
    zones.FieldMaps.TryGetValue(397,out var map397) && FieldWorlds.ReviewedSupplyDataset(root) is {} file397)
{
    supplySites = FieldTerritory.ReadDatasetSpawns(map397, file397,
        new Dictionary<int,Reimagined.Combat.EnemyDefinition>(), []);
}
bool supplyReady = supplySites.Count==14 && supplySites.Select(s=>s.InstanceId).Distinct().Count()==14 &&
    supplySites.All(s=>FieldWorlds.SupplySite(s.InstanceId) && s.BNpcBaseId==4803 && s.BNpcNameId==3471 && s.Level==50);
var expansion = ExpansionQuestBridge.Attach(original, root, Map, Console.Error.WriteLine, items, supplyReady);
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
    var found = zones.Npcs.Find(territory, npc, instance);
    placements.Add(new { territory, npc, instance, map = Map(territory),
        actor = found != null, layer = found?.LayerClass, levelRow = found?.LevelRow,
        position = found == null ? null : new[] {found.Position.X, found.Position.Y, found.Position.Z} });
}

// Server-only objective. A synthetic direct request must fail even at a valid
// site. Real one-use field credits are exercised in integration/field-objectives.
var field = new List<object>();
var emotes = new List<object>();
var fieldRows = request["field"]!.AsArray();
var emoteRows = request["emotes"]!.AsArray();
if (fieldRows.Count != (catalog.Find(67121)==null ? 0 : 1) ||
    emoteRows.Count != (catalog.Find(67129)==null ? 0 : 3))
    throw new InvalidDataException("Missing or unexpected non-dialogue objectives");

foreach (var node in fieldRows)
{
    var row = node!.AsObject();
    int id=(int)row["questId"]!, seq=(int)row["seq"]!, zone=(int)row["zone"]!;
    int baseId=(int)row["base"]!, nameId=(int)row["nameId"]!, quantity=(int)row["quantity"]!, item=(int)row["item"]!;
    var def=catalog.Find(id) ?? throw new InvalidDataException("Supply route not loaded");
    if (!supplyReady || (id,seq,zone,baseId,nameId,quantity,item)!=(67121,2,397,4803,3471,3,2001572) ||
        def.Step(seq) is not {Type:"kill",Kills:[{BNpcNameId:3471, Qty:3, Counter:"UI8BH"}]})
        throw new InvalidDataException("Unreviewed supply objective");
    QuestSnapshot Snapshot() => new([new QuestEntry(0,id,seq,0,7,new int[6],new())],
        def.Previous.ToList(),[],def.Level,"THM",7);
    var site = supplySites[0];
    var attempt = new JsonObject { ["type"]="quest-op", ["op"]="field-kill", ["questId"]=id, ["seq"]=seq,
        ["instance"]=site.InstanceId, ["base"]=baseId, ["nameId"]=nameId, ["result"]=1 };
    bool Denied(int territory) => !expansion.Allow(id,"field-kill",attempt,territory,site.Home,Snapshot);
    bool denied=Denied(zone), wrongZoneDenied=Denied(401);
    var noSupply=ExpansionQuestBridge.Attach(original,root,Map,_=>{},items,supplyReady:false);
    bool missingDataDenied=noSupply.Catalog.Find(id)==null;
    if (!denied || !wrongZoneDenied || !missingDataDenied)
        throw new InvalidDataException("Supply objective accepted an unverified route");
    field.Add(new {id,seq,zone,baseId,nameId,quantity,item,sites=supplySites.Count,denied,wrongZoneDenied,missingDataDenied});
}

// Targeted emotes come from the field command, never quest-op or NPC dialogue.
var emoteSites=new HashSet<(int,int)>();
foreach (var node in emoteRows)
{
    var row = node!.AsObject();
    int id=(int)row["questId"]!, seq=(int)row["seq"]!, zone=(int)row["zone"]!, job=(int)row["job"]!;
    int npc=(int)row["npc"]!, instance=(int)row["instance"]!, emote=(int)row["emote"]!;
    var pos=row["position"]!.AsArray();
    var feet=new Vector3((float)pos[0]!, (float)pos[1]!, (float)pos[2]!);
    var def=catalog.Find(id) ?? throw new InvalidDataException("Emote route not loaded");
    if ((id,seq,zone,emote)!=(67129,1,401,30) || !emoteSites.Add((npc,instance)) ||
        def.Step(seq) is not {Type:"use-emote",Qty:3,EmoteIds:[30]})
        throw new InvalidDataException("Unexpected or repeated emote site");
    QuestSnapshot Snapshot() => new([new QuestEntry(0,id,seq,0,job,new int[6],new())],
        def.Previous.ToList(),[],def.Level,jobs.Single(p=>p.Value==job).Key,job);
    var target=$"placed:{npc}:{instance}";
    var site=expansion.EmoteTarget(emote,target,zone,feet,Snapshot);
    bool ok=site?.Npc==npc && site.Instance==instance;
    bool wrongZoneRejected=expansion.EmoteTarget(emote,target,397,feet,Snapshot)==null;
    bool wrongTargetRejected=expansion.EmoteTarget(emote,$"placed:{npc}:9999999",zone,feet,Snapshot)==null;
    bool wrongEmoteRejected=expansion.EmoteTarget(emote+1,target,zone,feet,Snapshot)==null;
    bool outOfRangeRejected=expansion.EmoteTarget(emote,target,zone,feet+Vector3.UnitX*7,Snapshot)==null;
    var attempted=new JsonObject { ["type"]="quest-op", ["op"]="emote", ["questId"]=id, ["seq"]=seq,
        ["emote"]=emote, ["npc"]=npc, ["instance"]=instance, ["result"]=1 };
    bool directOpRejected=!expansion.Allow(id,"emote",attempted,zone,feet,Snapshot);
    if (!(ok && wrongZoneRejected && wrongTargetRejected && wrongEmoteRejected && outOfRangeRejected && directOpRejected))
        throw new InvalidDataException($"Incorrect emote gate for {instance}");
    emotes.Add(new {id,seq,npc,instance,ok,wrongZoneRejected,wrongTargetRejected,wrongEmoteRejected,outOfRangeRejected,directOpRejected});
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
    int patrolMask=(int?)row["patrolMask"] ?? 0;
    if (patrolMask!=(id==67128 && seq==255 ? 7 : 0))
        throw new InvalidDataException("Unexpected patrol fixture");
    if (id==67128 && seq==2 && (action!="interact" || (int?)command["npc"]!=0 ||
        !def.Step(seq)!.TargetEobjPlacements.Contains(((int)command["eobj"]!, (int)command["instance"]!))))
        throw new InvalidDataException("Invalid patrol interaction");
    QuestSnapshot Snapshot() => new(seq == 0 ? [] : [new QuestEntry(0, id, seq, 0, job, vars, new()) { PatrolMask=patrolMask }],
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
Console.WriteLine("QUEST_AUDIT " + JsonSerializer.Serialize(new { rows, placements, results, sessions, openingControl, field, emotes }, options));
