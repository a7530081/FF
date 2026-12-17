using System.Numerics;
using Reimagined.Combat;
using Reimagined.Server;
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront;
using Reimagined.Runs;

// No client or listener. Each run owns a brand new directory, never a player's save.
var dir = new DirectoryInfo(Directory.GetCurrentDirectory());
while (dir != null && !File.Exists(Path.Combine(dir.FullName, "data/jobs/catalog-manifest.json"))) dir = dir.Parent;
var project = dir?.FullName ?? throw new InvalidOperationException("Run from the project.");
var scratch = Path.Combine(AppContext.BaseDirectory, "synthetic-artisan-" + Guid.NewGuid().ToString("N"));
Directory.CreateDirectory(scratch);
var original = Environment.GetEnvironmentVariable("OF_DOH");
var originalField = Environment.GetEnvironmentVariable("OF_DOH_FIELD");
var originalIntro = Environment.GetEnvironmentVariable("OF_DOH_INTRO");
var originalScenes = Environment.GetEnvironmentVariable("OF_SCENES_NEW");
var count = 0;
void Check(bool condition, string label)
{
    count++;
    if (!condition) throw new InvalidDataException(label);
}
void Denied(Action operation, string code)
{
    try { operation(); }
    catch (RuleException ex) when (ex.Code == code) { count++; return; }
    throw new InvalidDataException($"expected {code}");
}

try
{
    Environment.SetEnvironmentVariable("OF_DOH", null);
    var items = ItemCatalog.Load(Path.Combine(project, "data/original-client/items/items.json"));
    var starters = StarterData.Load(project);
    var jobs = JobData.LoadManifest(Path.Combine(project, "data/jobs"));
    var originalQuests = QuestCatalog.Load(Path.Combine(project, "data/original-client/quests/playable.json"));
    jobs.AttachArtisans("absent", items);
    Check(jobs.Artisans is null, "disabled read");
    Denied(() => jobs.Job("CRP"), "unknown-job");
    var originalJobs = jobs.Jobs.ToArray();
    Environment.SetEnvironmentVariable("OF_DOH", "1");
    jobs.AttachArtisans(project, items);
    var data = jobs.Artisans!;
    jobs.Validate();
    var quests = data.WithIntroductions(originalQuests);
    Check(quests.Quests.Count == originalQuests.Quests.Count + 22, "intro count");
    Check(jobs.Jobs.SequenceEqual(originalJobs) && data.Classes.Count == 11, "separate catalogue");
    Check(data.Classes.SelectMany(c => c.Actions).Select(a => a.Id).Distinct().Count() == 54, "action count");
    Check(data.Find("FSH")!.Actions.Count == 0, "no invented fisher action");
    Check(!quests.Quests.Keys.Except(originalQuests.Quests.Keys).Any(id =>
        !data.Classes.Any(c => c.GuildQuest == id || c.IntroQuest == id)), "no hand-in registration");
    try
    {
        new SkillCatalog { Jobs = [new JobDefinition { Id = "THM" }] }.Validate();
        throw new Exception("empty combat pool accepted");
    }
    catch (InvalidDataException e) when (e.Message.Contains("E-pool-empty")) { count++; }

    int sequence = 0;
    Operation Op() => new($"artisan-{++sequence}", "local-check", "character");
    RunService Open(string tag, SkillCatalog? overrideCatalog = null)
    {
        var runs = new RunService(overrideCatalog ?? jobs, Path.Combine(scratch, tag + ".json"));
        runs.AttachItems(items, starters);
        runs.AttachQuests(overrideCatalog is null ? quests : originalQuests);
        return runs;
    }
    Career Get(RunService s) => s.GetCharacter("local-check", "character").Career;
    InventoryRequest Equip(RunService s, int item)
    {
        var slots = s.GetInventorySnapshot(Op()).Slots;
        var found = slots.Single(e => e.ItemId == item && e.Container != InvContainers.Equipped);
        var old = slots.Single(e => e.Container == InvContainers.Equipped && e.Slot == 0);
        return new InventoryRequest("exchange", found.Container, found.Slot, 1, item, InvContainers.Equipped, 0, 1, old.ItemId);
    }
    void Learn(RunService s, ArtisanClass a)
    {
        Check(!s.QuestAccept(Op(), a.IntroQuest, a.Issuer).Accepted, "guild required");
        Check(!s.QuestComplete(Op(), a.GuildQuest, a.Receiver, -1).Accepted, "issuer");
        var guild = s.QuestComplete(Op(), a.GuildQuest, a.Issuer, -1);
        Check(guild.Accepted && !Get(s).UnlockedJobs.Contains(a.Job.Id), "guild without enrolment " + guild.Reason);
        var acceptance = s.QuestAccept(Op(), a.IntroQuest, a.Issuer);
        Check(acceptance.Accepted, "intro accept " + acceptance.Reason);
        Check(!s.QuestComplete(Op(), a.IntroQuest, a.Issuer, -1).Accepted, "receiver");
        var finish = Op();
        var completion = s.QuestComplete(finish, a.IntroQuest, a.Receiver, -1);
        Check(completion.Accepted && completion.Reward?.Items.Any(g => g.ItemId == a.ToolItem) == true,
            "intro finish " + completion.Reason);
        Check(s.QuestComplete(finish, a.IntroQuest, a.Receiver, -1).Accepted &&
            !s.QuestComplete(Op(), a.IntroQuest, a.Receiver, -1).Accepted &&
            Get(s).ClientInventory!.Count(a.ToolItem) == 1, "reward replay");
        Check(Get(s).UnlockedJobs.Contains(a.Job.Id) && Get(s).Progress[a.Job.Id].Level == 1 &&
            Get(s).SelectedJobId == "THM", "unlock without auto-equip");
    }
    foreach (var a in data.Classes)
    {
        var abbr = a.Job.Id;
        Check(a.Job.IsArtisan && jobs.Job(abbr).SourceClassJobId is >= 8 and <= 18 &&
            jobs.ProgressionTrack(abbr) == abbr && a.Job.AllowedSkillIds.Count == 0 &&
            !a.Job.CanUseClassSkill(new AbilityDefinition()), "combat boundary");
        using (var s = Open(abbr))
        {
            Denied(() => s.CreateCharacter(Op(), abbr), "starting-job-locked");
            s.CreateCharacter(Op(), "THM");
            Denied(() => s.UnlockJob(Op(), abbr), "artisan-enrollment-required");
            Check(s.QuestComplete(Op(), a.GuildQuest, a.Issuer, -1).Reason == "armoury-not-unlocked", "armoury required");
            // Isolated substitute for the completed level-ten battle class quest, never an artisan grant.
            s.GrantUnlockFlag(Op(), "armoury");
            Learn(s, a);
            Denied(() => s.SelectJob(Op(), abbr), "artisan-tool-required");
            var req = Equip(s, a.ToolItem);
            Check(s.ArtisanToolSource(Op(), req) == "THM", "adapter route");
            Check(!s.ArtisanToolChange(Op(), req, false).Result.Accepted && Get(s).SelectedJobId == "THM", "window");
            Check(!s.ArtisanToolChange(Op(), req with { SrcItem = req.SrcItem + 1 }, true).Result.Accepted &&
                Get(s).SelectedJobId == "THM", "stale tool");
            var swap = Op();
            var done = s.ArtisanToolChange(swap, req, true);
            Check(done.Result.Accepted && done.Job == abbr, "class change " + done.Result.Reason);
            Check(s.ArtisanToolChange(swap, req, true).Result.Accepted &&
                !s.ArtisanToolChange(Op(), req, true).Result.Accepted, "duplicate request");
            Denied(() => s.SelectJob(Op(), "THM"), "artisan-tool-required");
            Denied(() => s.EnterFieldRun(Op(), "field", jobs.Builds.First().Id, 42), "build-job-mismatch");
            Check(Get(s).ClientInventory!.Get(InvContainers.Equipped, 0)?.ItemId == a.ToolItem, "main hand");
            if (abbr == "FSH") Check(Get(s).ClientInventory!.Count(2585) == 99, "bait");
        }
        using (var s = Open(abbr))
        {
            var old = items.StartingWeapons["THM"];
            Check(Get(s).SelectedJobId == abbr && Get(s).Progress[abbr].Level == 1, "relog");
            var req = Equip(s, old);
            var notified = 0;
            var host = new InventoryHost(s, _ => Op(), _ => {})
            {
                ClassChange = _ => throw new Exception("non-atomic change"),
                ArtisanWindow = () => true,
                ArtisanChanged = outcome => { Check(outcome.Job == "THM", "notification"); notified++; }
            };
            var result = JsonSerializer.SerializeToElement(host.Operate(new JsonObject
            {
                ["op"] = "exchange", ["srcC"] = req.SrcContainer, ["srcS"] = req.SrcSlot, ["srcItem"] = req.SrcItem,
                ["dstC"] = req.DstContainer, ["dstS"] = req.DstSlot, ["dstItem"] = req.DstItem
            }));
            Check(result.GetProperty("accepted").GetBoolean() && Get(s).SelectedJobId == "THM" &&
                Get(s).ClientInventory!.Count(a.ToolItem) == 1 && notified == 1, "battle class return");
        }
    }
    // Interrupted transaction must leave the guild introduction active without paying or enrolling.
    using (var s = Open("no-room"))
    {
        s.CreateCharacter(Op(), "THM");
        var intro = data.Find("CRP")!;
        s.GrantUnlockFlag(Op(), "armoury");
        Check(s.QuestComplete(Op(), intro.GuildQuest, intro.Issuer, -1).Accepted, "enrollment before full inventory");
        Check(s.QuestAccept(Op(), intro.IntroQuest, intro.Issuer).Accepted, "accept before full inventory");
        var slots = s.GetInventorySnapshot(Op()).Slots;
        var occupied = slots.Count(e => (e.Container == 3500 || InvContainers.IsBag(e.Container)) && e.ItemId != 0);
        var remaining = InvContainers.Capacity(3500) + InvContainers.Bags.Sum(InvContainers.Capacity) - occupied;
        Check(s.GrantItem(Op(), items.StartingWeapons["THM"], remaining).Result.Accepted, "fill inventory");
        var before = Get(s);
        var result = s.QuestComplete(Op(), intro.IntroQuest, intro.Receiver, -1);
        Check(!result.Accepted && result.Reason == "reward-bag-full", "tool space " + result.Reason);
        var after = Get(s);
        Check(after.Gil == before.Gil && after.SelectedJobId == "THM" && !after.Progress.ContainsKey("CRP") &&
            !after.UnlockedJobs.Contains("CRP") && after.ClientQuests!.Active.ContainsKey(intro.IntroQuest) &&
            !after.RewardedQuestIds.Contains(intro.IntroQuest), "full inventory rollback");
    }
    using (var s = Open("borrowed"))
    {
        s.CreateCharacter(Op(), "THM");
        var a = data.Find("CRP")!;
        s.GrantItem(Op(), a.ToolItem, 1);
        var stolen = s.ArtisanToolChange(Op(), Equip(s, a.ToolItem), true);
        Check(!stolen.Result.Accepted && stolen.Result.Reason == "artisan-enrollment-required" &&
            Get(s).SelectedJobId == "THM", "owning tool alone does not qualify");
        Denied(() => s.ArtisanActions(new Operation("other", "other", "character")), "character-owner-mismatch");
    }

    using (var s = Open("another-tool"))
    {
        s.CreateCharacter(Op(), "THM");
        var a = data.Find("CRP")!;
        s.GrantUnlockFlag(Op(), "armoury");
        Learn(s, a);
        Check(s.ArtisanToolChange(Op(), Equip(s, a.ToolItem), true).Result.Accepted, "first tool");
        Check(s.GrantItem(Op(), a.ToolItem, 1).Result.Accepted, "separate tool");
        var req = Equip(s, a.ToolItem);
        var host = new InventoryHost(s, _ => Op(), _ => {})
        {
            ClassChange = _ => throw new Exception("same class upgrade"),
            ArtisanWindow = () => true,
            ArtisanChanged = _ => throw new Exception("same class zone refresh")
        };
        var answer = JsonSerializer.SerializeToElement(host.Operate(new JsonObject
        {
            ["op"] = "exchange", ["srcC"] = req.SrcContainer, ["srcS"] = req.SrcSlot, ["srcItem"] = req.SrcItem,
            ["dstC"] = req.DstContainer, ["dstS"] = req.DstSlot, ["dstItem"] = req.DstItem
        }));
        Check(answer.GetProperty("accepted").GetBoolean() && Get(s).SelectedJobId == "CRP" &&
            Get(s).ClientInventory!.Count(a.ToolItem) == 2, "same job tool exchange without switching class");
    }

    // In-process travel only, using one supplied field and its normal collision.
    var json = new JsonSerializerOptions { PropertyNameCaseInsensitive = true };
    json.Converters.Add(new System.Text.Json.Serialization.JsonStringEnumConverter(JsonNamingPolicy.CamelCase));
    T Read<T>(string path) => JsonSerializer.Deserialize<T>(File.ReadAllText(Path.Combine(project, path)), json)!;
    var territories = TerritoryCatalog.Load(project);
    Environment.SetEnvironmentVariable("OF_DOH_INTRO", "1");
    Environment.SetEnvironmentVariable("OF_SCENES_NEW", null);
    Check(ReferenceEquals(ArtisanRouteGate.Attach(originalQuests, data, project, territories, Console.WriteLine).Catalog,
        originalQuests), "no scene processing");
    Environment.SetEnvironmentVariable("OF_SCENES_NEW", "1");
    var route = ArtisanRouteGate.Attach(originalQuests, data, project, territories, Console.WriteLine);
    Check(route.Catalog.Quests.Count == quests.Quests.Count, "all introduction sites loaded");
    var missing = ArtisanRouteGate.Attach(originalQuests, data, scratch, territories, _ => {});
    Check(ReferenceEquals(missing.Catalog, originalQuests) && missing.Contains(65720), "unverified plans stay closed");
    var planned = Read<JsonElement>("work/codex/integration/artisan-front/plans.json");
    using (var s = new RunService(jobs, Path.Combine(scratch, "deferred.json"), saveMode: SaveMode.Deferred))
    {
        s.AttachItems(items, starters);
        s.AttachQuests(route.Catalog);
        s.CreateCharacter(Op(), "THM");
        Check(s.ArtisanEligible(Op()).Length == 0, "no eligibility before armoury");
        s.GrantUnlockFlag(Op(), "armoury");
        Check(s.ArtisanEligible(Op()).Length == 11, "11 eligible guilds");
        var host = new QuestHost(s, _ => Op(), Console.WriteLine);
        var state = JsonSerializer.SerializeToElement(host.Sync());
        Check(state.GetProperty("artisanEligible").GetArrayLength() == 11, "host enrollment state");
        foreach (var row in planned.GetProperty("quests").EnumerateArray())
        {
            int q = row.GetProperty("questId").GetInt32();
            var job = data.Find(row.GetProperty("class").GetString()!)!;
            foreach (var step in row.GetProperty("steps").EnumerateArray())
            {
                int I(string key) => step.GetProperty(key).GetInt32();
                var zoneId = I("territory"); var npc = I("npc"); var instance = I("instance");
                var site = territories.Npcs.Find(zoneId, npc, instance)!.Position;
                var name = step.GetProperty("op").GetString()!;
                int scene = step.GetProperty("scenes")[0].GetInt32();
                int choice = I("seq") == 0 ? 0 : -1;
                var message = new JsonObject
                {
                    ["type"] = "quest-op", ["ctx"] = 1, ["op"] = name, ["questId"] = q, ["npc"] = npc,
                    ["instance"] = instance, ["seq"] = I("seq"), ["scene"] = scene,
                    ["scenes"] = new JsonArray(scene), ["result"] = 1
                };
                if (name == "complete") message["choice"] = choice;
                QuestSnapshot Snapshot() => s.GetQuestSnapshot(Op());
                bool Valid(JsonObject m) => route.Allow(q, name, m, zoneId, site, Snapshot);
                Check(route.Contains(q) && Valid(message), $"stage {q} {name}");
                Check(!route.Allow(q, "grant", message, zoneId, site, Snapshot), "bad grant");
                Check(!route.Allow(q, name, message, zoneId + 1, site, Snapshot), "bad territory");
                Check(!route.Allow(q, name, message, zoneId, site + Vector3.UnitY * 7, Snapshot), "bad height");
                Check(!route.Allow(q, name, message, zoneId, new Vector3(float.NaN), Snapshot), "non-finite");
                foreach (var key in new[] { "choice", "npc", "instance", "result", "seq", "scene", "scenes", "cancelled", "items" })
                {
                    var corrupt = message.DeepClone().AsObject();
                    corrupt[key] = 9999;
                    Check(!Valid(corrupt), "bad " + key);
                }
                var noContext = message.DeepClone().AsObject();
                noContext.Remove("ctx");
                Check(!Valid(noContext), "missing request context");
                noContext["ctx"] = "1";
                Check(!Valid(noContext), "invalid request context");
                // The bridge receives parsed JSON. Keep the actual host dispatch and response schema in the test.
                var parsed = JsonNode.Parse(message.ToJsonString())!.AsObject();
                Check(Valid(parsed), "parsed bridge request");
                var gil = Get(s).Gil;
                var reply = JsonSerializer.SerializeToElement(host.Handle(parsed));
                Check(reply.GetProperty("accepted").GetBoolean() && reply.GetProperty("questId").GetInt32() == q,
                    "host reply");
                if (I("seq") == 255)
                {
                    var reward = reply.GetProperty("reward");
                    var loot = reward.GetProperty("loot");
                    var amount = route.Catalog.Find(q)!.Rewards.Gil;
                    Check(reward.GetProperty("gil").GetInt64() == amount && loot.GetProperty("gil").GetInt64() == gil + amount,
                        "separate gil reward and balance");
                    var money = loot.GetProperty("changed").EnumerateArray().Where(c => c.GetProperty("c").GetInt32() == 2000).ToArray();
                    Check(amount == 0 ? money.Length == 0 : money is [var coin] &&
                        coin.GetProperty("s").GetInt32() == 0 && coin.GetProperty("qty").GetInt64() == gil + amount &&
                        !coin.GetProperty("hq").GetBoolean() && coin.GetProperty("cond").GetInt32() == 30000,
                        "currency slot contains post-reward balance only when changed");
                }
                if (q is 66670 or 66643 or 65674 && args.Contains("--sample"))
                    Console.WriteLine("ARTISAN_REPLY " + reply.GetRawText());
                Check(!Valid(message), "replayed scene");
                Check(s.ArtisanEligible(Op()).Contains(job.GuildQuest) == (I("seq") == 0), "eligibility until award");
            }
        }
        Check(s.ArtisanEligible(Op()).Length == 0, "all guilds settled");
        Denied(() => s.ApplyCompanionPlan(Op(), new CompanionPlan("crafter", "CRP", "", 99, "mirror-leader")),
            "artisan-no-companion");
        var swap = s.ArtisanToolChange(Op(), Equip(s, data.Find("CRP")!.ToolItem), true);
        Check(swap.Result.Accepted && s.ArtisanActions(Op()).Count == 1, "deferred action gate");
    }
    using (var s = Open("deferred"))
    {
        Check(Get(s).SelectedJobId == "CRP" && data.Classes.All(c => Get(s).UnlockedJobs.Contains(c.Job.Id)) &&
            s.ArtisanEligible(Op()).Length == 0, "deferred persistence");
    }

    ArtisanHandInHostChecks.Run(project, scratch, items, starters, originalQuests, territories, Op, Check, Get, Learn, Equip, args.Contains("--sample"));
    ArtisanExchangeMatrix.Run(project, scratch, items, starters, originalQuests, territories, Op, Check, Get, Learn, Equip, args.Contains("--sample"));
    ArtisanHandInChecks.Run(project, scratch, items, starters, originalQuests, Op, Check, Get, Learn, Equip);
    var routes = Read<EncounterSet[]>("config/travel/field-hunts.json");
    var travel = new FieldTravel(Read<HuntingGround[]>("config/travel/fields.json"),
        Read<RideBook>("config/travel/mounts.json"), scratch, routes, FieldFlight.Load(Path.Combine(project, "config/travel/flight.json")));
    FieldWorlds Fields(RunService s) => new(territories, s, s.Catalog, travel,
        new Dictionary<string, EquipmentDefinition>(), routes)
        { ClientLoadingHold = false, NaturalRegen = true, AutoAttacks = true };
    const int zone = 140;
    Check(territories.FieldMaps.ContainsKey(zone), "required geometry for field 140");
    var held = "character";
    var routesTable = TravelCatalog.Load(Path.Combine(project, "data/original-client/travel"));
    int Crystal(int zoneId) => routesTable.Aetherytes.Values.First(a =>
        a.Territory == zoneId && a.TeleportListed && a.Arrival is not null).Id;
    var homeCrystal = Crystal(130);
    var fieldCrystal = Crystal(zone);
    var otherField = routesTable.Aetherytes.Values.First(a => a.Territory != zone && a.TeleportListed &&
        a.Arrival is not null && territories.FieldMaps.ContainsKey(a.Territory));

    // An active cast is rechecked after switches change. No fee or location is committed on refusal.
    using (var s = Open("travel"))
    {
        var fields = Fields(s);
        s.AttachTravel(routesTable);
        s.CreateCharacter(Op(), "THM");
        s.SaveTownLocation("local-check", held, new TownLocation(130, 1, 2, 3, 4));
        s.AetheryteAttune(Op(), fieldCrystal);
        s.ChangeGil(Op(), 5000);
        s.GrantUnlockFlag(Op(), "armoury");
        var m = data.Find("MIN")!;
        Learn(s, m);
        Check(s.ArtisanToolChange(Op(), Equip(s, m.ToolItem), true).Result.Accepted, "travel class");
        var origin = Get(s);
        var ctx = new TravelCtx(130, false);
        Environment.SetEnvironmentVariable("OF_DOH_FIELD", "1");
        Check(s.TeleportQuery(Op(), fieldCrystal, ctx).Reason == "artisan-field-unavailable", "no travel without authority");
        s.CanVisitAsArtisan = fields.CanVisitWithJob;
        Check(s.TeleportQuery(Op(), fieldCrystal, ctx).Accepted, "permitted field query");
        Environment.SetEnvironmentVariable("OF_DOH_FIELD", null);
        Check(s.TeleportCommit(Op(), ctx).Reason == "artisan-field-unavailable", "rechecked field access");
        Check(Get(s).TownLocation == origin.TownLocation && Get(s).Gil == origin.Gil &&
            s.GetInventorySnapshot(Op()).Gil == origin.Gil, "no partial travel");
        Check(!s.TeleportCommit(Op(), ctx).Accepted, "pending query consumed");
    }

    foreach (var code in new[] { "CRP", "MIN", "BTN", "FSH" })
    {
        var a = data.Find(code)!;
        Environment.SetEnvironmentVariable("OF_DOH", "1");
        Environment.SetEnvironmentVariable("OF_DOH_FIELD", null);
        using (var s = Open(code))
        {
            var fields = Fields(s);
            Check(s.ArtisanActions(Op()).Count == 0, "battle class does not see noncombat actions");
            Check(s.ArtisanToolChange(Op(), Equip(s, a.ToolItem), true).Result.Accepted, "return to " + code);
            Check(s.ArtisanActions(Op()).Select(x => x.Id).SequenceEqual(a.Actions.Where(x => x.Level == 1).Select(x => x.Id)),
                "skill references gated by current class and level");
            Check(!fields.CanVisitWithJob(Get(s), zone), "no field without opt in");
            Denied(() => fields.EnterAtArrival(Get(s), zone, 1, null), "artisan-field-unavailable");
            Environment.SetEnvironmentVariable("OF_DOH_FIELD", "1");
            if (code == "CRP")
            {
                Check(!fields.CanVisitWithJob(Get(s), zone), "craftsmen have no gathering route");
                continue;
            }
            Check(fields.CanVisitWithJob(Get(s), zone), "gatherer with evidence");
            Denied(() => s.EnterFieldRun(Op(), "instance.140", ArtisanField.VisitId, 3), "artisan-field-unavailable");
            Denied(() => s.EnterFieldRun(Op(), "field.140", ArtisanField.VisitId, 3, 18), "artisan-field-unavailable");
            fields.EnterAtArrival(Get(s), zone, 2, null);
            var run = s.GetCharacter("local-check", held).Run!;
            Check(ArtisanField.IsVisit(run) && fields.Present(held), "passive visit");
            var sim = new CombatWorld(jobs) { AutoAttacks = true };
            sim.AddActor(held, run, new CombatPoint(0, 0), true);
            sim.SetAutoCast(held, true);
            sim.SetAutoPilot(held, true);
            var actor = sim.Snapshot().Actors.Single();
            Check(!actor.AutoCast && !actor.AutoPilot && !actor.JobWeaponReady, "passive actor");
            Denied(() => s.AwardRunExperience(Op(), 100, 200), "artisan-no-battle-reward");
            Denied(() => s.AwardEnemyLoot(Op(), [new EnemyLoot("gear", true)]), "artisan-no-battle-reward");
            Denied(() => fields.Command(Get(s), Op(), "territory-engage", JsonSerializer.SerializeToElement(new {}), 2, out _),
                "artisan-no-combat");
            Denied(() => fields.Command(Get(s), Op(), "territory-companions", JsonSerializer.SerializeToElement(new {}), 2, out _),
                "artisan-no-combat");
            var before = fields.Positions().Single().Feet;
            for (long t = 3; t < 240; t++)
            {
                if (t < 93) fields.Command(Get(s), Op(), "territory-move", JsonSerializer.SerializeToElement(new { x = -0.7, z = 0.7 }), t, out _);
                fields.Tick(t);
            }
            var after = fields.Positions().Single().Feet;
            Check(Vector3.Distance(before, after) > .1, "movement");
            var v = fields.View(Get(s), 240)!;
            Check(v.Companions.Count == 0 && !v.Self.AutoBattle && !v.Self.Companions && v.Self.JobId == code, "no party");
            fields.Suspend(held, 241);
            Check(Get(s).TownLocation?.TerritoryId == zone, "saved field position");
        }
        Environment.SetEnvironmentVariable("OF_DOH", null);
        Environment.SetEnvironmentVariable("OF_DOH_FIELD", null);
        var disabled = JobData.LoadManifest(Path.Combine(project, "data/jobs"));
        using (var s = Open(code, disabled))
        {
            var fields = Fields(s);
            Check(s.ArtisanActions(Op()).Count == 0 && disabled.Artisans is null, "disabled resume is movement-only");
            Check(s.CanVisitArtisanField(Get(s), zone, resume: true) && !fields.CanVisitWithJob(Get(s), zone) &&
                !fields.CanVisitWithJob(Get(s), 141), "only saved field may resume");
            fields.Resume(s.GetCharacter("local-check", held), 1);
            for (long t = 2; t <= 215; t++) fields.Tick(t);
            Check(fields.View(Get(s), 216)!.Self.JobId == code, "disabled resume");
            s.AttachTravel(routesTable);
            s.CanVisitAsArtisan = fields.CanVisitWithJob;
            s.AetheryteAttune(Op(), homeCrystal);
            s.AetheryteAttune(Op(), otherField.Id);
            s.ChangeGil(Op(), 5000);
            var from = new TravelCtx(zone, false);
            var prior = Get(s);
            Check(s.TeleportQuery(Op(), otherField.Id, from).Reason == "artisan-field-unavailable" &&
                Get(s).TownLocation == prior.TownLocation && Get(s).Gil == prior.Gil, "refuse new destination");
            var query = s.TeleportQuery(Op(), homeCrystal, from);
            Check(query.Accepted && query.Fee > 0 && Get(s).Gil == prior.Gil, "allow town query " + query.Reason);
            var commit = s.TeleportCommit(Op(), from);
            var town = Get(s).TownLocation!;
            Check(commit.Accepted && town.TerritoryId == 130 && Get(s).Gil == prior.Gil - query.Fee, "town fee only once");
            Check(!fields.ArriveByClient(Get(s), town.TerritoryId, new Vector3((float)town.X, (float)town.Y, (float)town.Z),
                town.Facing, 217) && !fields.Present(held) && Get(s).ActiveRunId == null, "return to town");
            Check(!fields.CanVisitWithJob(Get(s), zone), "cannot re-enter with feature off");
            var next = s.ArtisanToolChange(Op(), Equip(s, items.StartingWeapons["THM"]), true);
            Check(next.Result.Accepted && next.Job == "THM", "recovery of previous weapon");
        }
    }
    Environment.SetEnvironmentVariable("OF_DOH", null);
    Environment.SetEnvironmentVariable("OF_DOH_FIELD", null);
    var townOnly = JobData.LoadManifest(Path.Combine(project, "data/jobs"));
    foreach (var a in data.Classes.Where(c => c.CraftType != null))
    {
        using var s = Open("hand-" + a.Job.Id, townOnly);
        var c = Get(s);
        Check(c.SelectedJobId == a.Job.Id && townOnly.Artisans == null &&
            townOnly.Job(a.Job.Id) is { IsArtisan: true, PartyRole: "crafter" }, "disabled town identity");
        Check(s.GetQuestSnapshot(Op()).Job == a.Job.Id && s.ArtisanActions(Op()).Count == 0 &&
            s.ArtisanEligible(Op()).Length == 0, "disabled town recovery only");
        Check(!Fields(s).CanVisitWithJob(c, zone), "disabled town stays outside encounters");
        var back = s.ArtisanToolChange(Op(), Equip(s, items.StartingWeapons["THM"]), true);
        Check(back.Result.Accepted && back.Job == "THM", "disabled town return to battle");
    }
    Console.WriteLine($"PASS Artisan: {count} checks, {data.Classes.Count} separate classes, 22 introductory quests, 54 noncombat action references, 11 persistent round trips, 3 passive field recoveries, 32 signed hand-in routes, 1 blocked double exchange.");
}
catch (Exception e)
{
    Console.Error.WriteLine("FAIL Artisan " + e);
    Environment.ExitCode = 1;
}
finally
{
    Environment.SetEnvironmentVariable("OF_DOH", original);
    Environment.SetEnvironmentVariable("OF_DOH_FIELD", originalField);
    Environment.SetEnvironmentVariable("OF_DOH_INTRO", originalIntro);
    Environment.SetEnvironmentVariable("OF_SCENES_NEW", originalScenes);
}
