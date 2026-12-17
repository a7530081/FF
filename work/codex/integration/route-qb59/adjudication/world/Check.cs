using System.Numerics;
using System.Text.Json;
using Reimagined.Combat;
using Reimagined.Runs;
using Reimagined.Server;

try
{
    if (args.Length != 2) throw new ArgumentException("Use check.ps1");
    string root = Path.GetFullPath(args[0]), scratch = Path.GetFullPath(args[1]);
    var sandbox = new DirectoryInfo(scratch);
    const string tag = "qb59-world-";
    if (!sandbox.Exists || sandbox.Parent?.FullName != Path.Combine(root, "work", "e27", "suite", "results") ||
        sandbox.Attributes.HasFlag(FileAttributes.ReparsePoint) ||
        !sandbox.Name.StartsWith(tag, StringComparison.Ordinal) ||
        !Guid.TryParseExact(sandbox.Name[tag.Length..], "N", out _)) throw new ArgumentException("Unsafe test folder");
    string fixture = Path.Combine(scratch, "synthetic-" + Guid.NewGuid().ToString("N"));
    if (Path.Exists(fixture)) throw new IOException("Fixture already exists");
    Directory.CreateDirectory(fixture);
    foreach (string key in Environment.GetEnvironmentVariables().Keys)
        if (key.StartsWith("OF_", StringComparison.OrdinalIgnoreCase)) Environment.SetEnvironmentVariable(key, null);
    foreach (var key in new[] { "OF_SCENES_NEW", "OF_QB_PROMPT", "OF_DUTY", "OF_QB59", "OF_QB59_CONTEST" })
        Environment.SetEnvironmentVariable(key, "1");
    Environment.SetEnvironmentVariable("OF_QUEST_BATTLE", "instance");
    int checks = 0;
    void Need(bool passed, string reason)
    {
        if (!passed) throw new InvalidDataException(reason);
        ++checks;
    }
    string Local(string p) => Path.Combine(root, p);
    JsonElement Read(string p)
    {
        using var doc = JsonDocument.Parse(File.ReadAllBytes(Local(p)));
        return doc.RootElement.Clone();
    }
    static int Num(JsonElement row, string key) => row.GetProperty(key).GetInt32();
    static string Str(JsonElement row, string key) => row.GetProperty(key).GetString()!;
    static Vector3 At(JsonElement row)
    {
        var xyz = row.GetProperty("position");
        return new(xyz[0].GetSingle(), xyz[1].GetSingle(), xyz[2].GetSingle());
    }

    const string Cache = "state/conversion-cache/territories/s1f2/";
    var index = Read("data/territories/served-index.json").GetProperty("territories").GetProperty("s1f2");
    var collision = TerritoryCollision.Load(Local(Cache + "collision/collision.rcol"), "s1f2");
    var parsed = TerritoryCatalog.ReadMap(135, Str(index, "city"), Local(Cache + "scene/markers.json"), collision);
    var host = new TerritoryMap { TerritoryId = parsed.TerritoryId, BgPath = parsed.BgPath, BgName = parsed.BgName,
        Kind = Str(index, "served"), PlaceName = Str(index, "placeName"), CityId = parsed.CityId,
        Collision = parsed.Collision, Exits = parsed.Exits, Pops = parsed.Pops };
    var maps = new TerritoryCatalog();
    ((IDictionary<int, TerritoryMap>)maps.FieldMaps).Add(host.TerritoryId, host);
    Need(ReferenceEquals(maps.QuestBattleHost(66347, 59, 307, 135), host), "Private map binding");
    var row = Read("data/original-client/quest-battles/instance-qb59.json").GetProperty("battles")[0];
    var start = At(row.GetProperty("start"));
    var enemies = row.GetProperty("enemies").EnumerateArray().Select(e => new StoryBattleEnemy(
        Str(e, "param"), Num(e, "levelRow"), Num(e, "bnpcBaseId"), Num(e, "bnpcNameId"), Str(e, "name"),
        Str(e, "status"), "instance-qb59.json", Num(e, "wave"), e.GetProperty("boss").GetBoolean(),
        At(e).X, At(e).Y, At(e).Z, e.GetProperty("yaw").GetDouble(), 0, 1)).ToArray();
    string Id(long rowId) => "qb59." + enemies.Single(e => e.LevelId == rowId).Param;
    string large = Id(4295470), small = Id(4295472), rival = Id(4295469), bomb = Id(4295473);
    var waves = enemies.GroupBy(e => e.Wave).OrderBy(g => g.Key).Select(g => new StoryBattleWave(
        g.Key, g.Key == 1 ? "battle-start" : "contest-bomb", g.Select(e => e.Param).ToArray(), "fixture")).ToArray();
    var story = new StoryQuestBattle(Num(row, "questId"), Str(row, "questName"), Num(row, "questBattleId"),
        Num(row, "territoryTypeId"), Str(row, "territoryName"), Str(row, "hostBg"), 0, 0,
        Num(row, "promptScene"), null, Num(row, "questLevel"), "quest level", "test",
        start.X, start.Y, start.Z, row.GetProperty("start").GetProperty("yaw").GetDouble(), "candidate",
        waves, enemies, ["NO_ORDINARY_VICTORY"], "race", "test", "player-ko", "test", [], [], [], [], []);
    var keeper = Read("data/story/msq/quests/66347.json").GetProperty("objectives").GetProperty("todos")[0]
        .GetProperty("levelDetails")[0];
    var position = FieldTerritory.Stand(collision, At(keeper)) ?? throw new InvalidDataException("No launch");
    var launch = new TownLocation(135, position.X, position.Y, position.Z, 0);
    var jobs = JobData.LoadManifest(Local("data/jobs"));
    var settings = new JsonSerializerOptions(JsonSerializerDefaults.Web);
    settings.Converters.Add(new System.Text.Json.Serialization.JsonStringEnumConverter(JsonNamingPolicy.CamelCase));
    var standard = Read("config/dungeons/totorak-study.json").Deserialize<EncounterSet>(settings)!;
    var equipment = new EncounterSettings([standard],
        questEquipment: jobs.NativeItems.Where(i => i.Slot != null).Select(i => i.AsEquipment())).Equipment;
    using var runs = new RunService(jobs, Path.Combine(fixture, "synthetic.json"), CombatCapabilities.Supports,
        saveMode: SaveMode.Deferred) { OriginalKitRuns = true, QuestLockInterim = false };
    runs.AttachItems(ItemCatalog.Load(Local("data/original-client/items/items.json")), StarterData.Load(root));
    runs.AttachQuests(QuestCatalog.Load(Local("data/original-client/quests/playable.json")));
    Need(runs.QuestContestReady, "No verified binding");
    var travel = new FieldTravel([], new RideBook([], 0), fixture, [], FieldFlight.Load(Local("config/travel/flight.json")));
    int seq = 0, notices = 0;
    var fields = new FieldWorlds(maps, runs, jobs, travel, equipment, [])
        { ClientLoadingHold = false, EngageSameGround = true, NonceSource = () => "race-" + ++seq };
    fields.KillListener = (_, _, _, _) => ++notices;
    fields.LevelSync[307] = Num(row, "levelSync");
    const string owner = "offline";
    long tick = 0;
    foreach (var mode in new[] { "victory", "idle", "explosion", "defuse", "rival", "retreat", "knockout",
        "timeout", "leave", "abandon", "victory-discarded", "revoked", "tick-gap", "suspend", "replaced" })
    {
        string actor = "race-" + mode;
        Operation Op() => new("op-" + ++seq, owner, actor);
        Career Career() => runs.GetCharacter(owner, actor).Career;
        int Stage() => runs.GetQuestSnapshot(Op()).Active.Single(e => e.Quest == 66347).Seq;
        runs.CreateCharacter(Op(), "THM");
        runs.GrantCareerExperience(Op(), "THM", Enumerable.Range(1, 29).Sum(RunService.CareerExperienceToNext));
        var staff = equipment["starter.thm.staff"];
        runs.GrantEquipment(Op(), staff.Id);
        runs.Equip(Op(), staff);
        runs.SetAutoBattle(Op(), false);
        runs.SaveTownLocation(owner, actor, launch);
        runs.QuestGrant(Op(), [66346]);
        Need(runs.QuestAccept(Op(), 66347, 1006264).Accepted && Stage() == 1, "Fixture prerequisite");
        var attempt = runs.BeginQuestContest(Op(), 135, 1006265, 4259892) ?? throw new InvalidDataException("Admission");
        void Reject(StoryQuestBattle invalid, TownLocation home)
        {
            try { fields.StartQuestContest(Career(), invalid, host, home, ++tick, attempt); }
            catch (Exception e) when (e is RuleException or ArgumentException)
            {
                Need(!fields.Present(actor) && attempt.Active && Stage() == 1, "Invalid entry mutated");
                return;
            }
            throw new InvalidDataException("Invalid entry accepted");
        }
        if (mode == "victory")
        {
            Reject(story with { WinParams = [] }, launch);
            Reject(story with { WinParams = [enemies[1].Param] }, launch);
            Reject(story with { Enemies = [.. enemies.Skip(1)] }, launch);
            Reject(story with { Enemies = [enemies[0] with { X = enemies[0].X + 1 }, .. enemies.Skip(1)] }, launch);
            Reject(story with { Enemies = [enemies[0] with { BNpcNameId = 2074 }, .. enemies.Skip(1)] }, launch);
            Reject(story, launch with { X = launch.X + 40 });
            Environment.SetEnvironmentVariable("OF_QB59_CONTEST", null);
            Reject(story, launch);
            Environment.SetEnvironmentVariable("OF_QB59_CONTEST", "1");
        }
        fields.StartQuestContest(Career(), story, host, launch, ++tick, attempt);
        var world = fields.WorldOf(actor);
        Need(fields.InQuestBattle(actor) && fields.TerritoryOf(actor) == 307 && world.ActorIds.Count == 1 &&
             fields.TakeQuestContestVictory(actor) == null, "Private launch");
        Need(!fields.EndQuestBattle(actor, "won", tick) && !fields.EndQuestBattle(actor, "WON", tick) &&
             fields.QuestBattleOutcome(actor) == null, "Test win got through");
        fields.Tick(++tick);
        Need(fields.QuestBattleOutcome(actor) == null && fields.QuestBattleEnemiesAlive(actor) == 3 &&
            world.TargetOf(actor) == large && !world.EnemyIds.Contains(bomb) && fields.EngageFailures.Count == 0,
            "Initial race roster");
        var t0 = world.Tick;
        long armed = -1;
        bool defused = false;
        switch (mode)
        {
            case "leave": fields.Leave(actor, "interrupted", ++tick, launch); break;
            case "suspend": fields.Suspend(actor, ++tick); break;
            case "revoked": attempt.Cancel(); break;
            case "retreat": fields.RetreatForCheck(actor, large, ++tick); break;
            case "replaced":
                Need(world.TryGetEnemy(large, out var origin, out _, out _) && world.RemoveEnemy(large, "defeated"),
                    "Prepare adversarial re-use");
                world.AddEnemy(new EnemyDefinition(large, "probe", origin, 1, ExperienceReward: 0, Attacks: []), actor);
                Need(world.SetTarget(actor, large).Accepted, "Same-key replacement");
                world.SetAutoCast(actor, true);
                break;
            case "knockout": world.SetHealthForTestAid(actor, 0); break;
            case "tick-gap": world.Advance(2); break;
            case "abandon": fields.AbandonQuestBattle(actor, ++tick); break;
            case "timeout": Need(fields.EndQuestBattle(actor, "timeout", ++tick), "Timeout"); break;
            case "idle": break;
            case "rival": Need(world.SetTarget(actor, rival).Accepted, "Rival target"); world.SetAutoCast(actor, true); break;
            default: world.SetAutoCast(actor, true); break;
        }
        if (mode is "leave" or "suspend")
        {
            Need(!attempt.Active && fields.TakeQuestContestVictory(actor) == null && Stage() == 1, mode);
            continue;
        }
        while (fields.QuestBattleOutcome(actor) == null && world.Tick - t0 < 70 * CombatWorld.TicksPerSecond)
        {
            fields.Tick(++tick);
            if (armed < 0 && world.EnemyIds.Contains(bomb))
            {
                armed = world.Tick;
                if (mode is "explosion" or "defuse")
                {
                    world.SetAutoCast(actor, false);
                    world.CancelCastByClient(actor);
                    if (mode == "defuse")
                    {
                        Need(world.SetTarget(actor, bomb).Accepted, "Defuse aiming");
                        world.SetAutoCast(actor, true);
                    }
                }
            }
            if (mode == "defuse" && armed >= 0 && fields.MonsterState_(actor, bomb) == "Dead") defused = true;
        }
        var result = fields.QuestBattleOutcome(actor);
        var events = new List<CombatEvent>();
        world.EventsSince(0, events);
        var strikes = events.Count(e => e.Kind == "objective-strike" && e.ActorId == rival && e.TargetId == small);
        var reason = fields.View(Career(), tick)?.QuestBattle?.OutcomeReason;
        Console.WriteLine($"{mode}: {result} reason={reason} tick={world.Tick - t0} arm={(armed < 0 ? -1 : armed - t0)} strikes={strikes} defuse={defused}");
        Need(notices == 0 && fields.TakeDefeats(actor, world, tick).Length == 0 && Stage() == 1, "No early settlement");
        if (mode == "replaced") Need(reason == "qb59-contest:contest-actor-removed", "Replacement was not rejected");
        if (mode == "idle") Need(strikes > 0 && events.All(e => e.Kind != "enemy-defeated") &&
            fields.MonsterState_(actor, small) == "Dead", "Rival did not win by small objective");
        if (mode == "explosion") Need(armed >= 0 && world.Tick - armed == 30 * CombatWorld.TicksPerSecond,
            "Unconfirmed detonation deadline");
        if (mode == "defuse" && result != "won") foreach (var e in events.Where(e => e.Kind is "enemy-defeated" or "cast-started" or "target-selected" or "damage"))
            Console.WriteLine($"{e.Tick} {e.Kind} {e.TargetId} {e.Amount} {e.AbilityId}");
        if (mode == "defuse") Need(defused && events.Any(e => e.Kind == "enemy-defeated" && e.TargetId == bomb &&
            e.ActorId == actor), "Defuse missing");
        if (mode is "victory" or "victory-discarded" or "defuse")
        {
            Need(result == "won" && events.Count(e => e.Kind == "enemy-defeated" && e.TargetId == large &&
                e.ActorId == actor) == 1 && events.All(e => e.Kind != "enemy-hit"), "No legitimate large-first proof");
            if (mode == "victory-discarded")
            {
                fields.Leave(actor, "no-return", ++tick, launch);
                Need(!attempt.Active && fields.TakeQuestContestVictory(actor) == null && Stage() == 1, "Discarded victory");
                continue;
            }
            var proof = fields.TakeQuestContestVictory(actor);
            Need(proof?.Attempt == attempt && attempt.Active && fields.TakeQuestContestVictory(actor) == null,
                "Single-use result");
            fields.Leave(actor, "return", ++tick, launch);
            Need(attempt.Active && Stage() == 1, "Leave cannot advance");
            fields.EnterAt(Career(), 135, position, 0, ++tick);
            Need(runs.ReturnQuestContest(Op(), proof, 135).Accepted && Stage() == 255 && !attempt.Active &&
                 !runs.ReturnQuestContest(Op(), proof, 135).Accepted, "Verified return");
            fields.Leave(actor, "done", ++tick, launch);
        }
        else
        {
            string expected = mode == "abandon" ? "abandoned" : mode == "timeout" ? "timeout" : "lost";
            Need(result == expected && !attempt.Active && fields.TakeQuestContestVictory(actor) == null,
                mode + " result mismatch");
            fields.Leave(actor, "done", ++tick, launch);
            Need(Stage() == 1, mode + " changed quest");
        }
    }
    Console.WriteLine($"PASS QB59 world {checks} checks");
    return 0;
}
catch (Exception e)
{
    Console.Error.WriteLine(e);
    return 1;
}
