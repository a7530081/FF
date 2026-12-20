using System.Numerics;
using System.Text.Json;
using System.Text.Json.Serialization;
using Reimagined.Combat;
using Reimagined.Runs;
using Reimagined.Server;

internal static class FieldChecks
{
    // A new generated character inside this build's results directory. Only prerequisites
    // are granted. All actions after accepting 70057 use the game's rule and combat services.
    public static void Run(string root, SkillCatalog catalog)
    {
        const string prefix = "archon-field-";
        string owner = "", player = "", job = "";
        var output = new DirectoryInfo(AppContext.BaseDirectory).Parent?.Parent?.Parent;
        if (output == null || output.Parent?.FullName != Path.Combine(root, "work", "e27", "suite", "results") ||
            !output.Name.StartsWith(prefix, StringComparison.Ordinal) ||
            !Guid.TryParseExact(output.Name[prefix.Length..], "N", out _) ||
            output.Attributes.HasFlag(FileAttributes.ReparsePoint)) throw new InvalidOperationException("isolated build required");
        var data = Path.Combine(output.FullName, "generated-" + Guid.NewGuid().ToString("N") + ".json");
        if (File.Exists(data)) throw new InvalidOperationException("fresh fixture required");
        int n = 0;
        long tick = 10;
        Operation Op() => new("field-" + ++n, owner, player);
        static void Need(bool valid, string reason) { if (!valid) throw new InvalidDataException(reason); }

        foreach (var key in new[] { "OF_QB_PROMPT", "OF_DUTY", "OF_DUTY_COMBAT", "OF_QUEST_VARS",
            "OF_SCENES_NEW", "OF_QUEST_EOBJ", "OF_QUEST_EOBJ_SPAWN", "OF_QB5060" })
            Environment.SetEnvironmentVariable(key, "1");
        Environment.SetEnvironmentVariable("OF_QUEST_TRIAL", "70057");
        Environment.SetEnvironmentVariable("OF_QUEST_BATTLE", "instance");
        var quests = QuestCatalog.LoadOfflineContinuation(root);
        using var runs = new RunService(catalog, data, saveMode: SaveMode.Deferred)
            { OriginalKitRuns = true, QuestLockInterim = false };
        runs.AttachItems(ItemCatalog.Load(Path.Combine(root, "data/original-client/items/items.json")), StarterData.Load(root));
        runs.AttachQuests(quests);
        Need(runs.ArchonReady, "gate not ready");
        void Register(string next)
        {
            job = next;
            owner = "field-fixture-" + job;
            player = "archon-tester-" + job;
            runs.CreateCharacter(Op(), job);
            runs.GrantCareerExperience(Op(), job, Enumerable.Range(1, 48).Sum(RunService.CareerExperienceToNext));
            runs.QuestGrant(Op(), [66058, 66236]);
            Need(runs.QuestAccept(Op(), 70057, 1006690).Accepted && runs.QuestTalk(Op(), 70057, 1006578).Accepted &&
                runs.QuestTalk(Op(), 70057, 1006633).Accepted && Seq() == 3 && runs.ArchonEntryReady(Op()), "marker eligibility");
        }
        // Equip a class-specific weapon via the real inventory service.
        void Equip(int weapon)
        {
            var old = runs.GetInventorySnapshot(Op()).Slots.SingleOrDefault(i =>
                i.Container == InvContainers.Equipped && i.Slot == 0 && i.Quantity > 0);
            if (old?.ItemId == weapon) return;
            Need(runs.GrantItem(Op(), weapon, 1).Result.Accepted, "fixture weapon");
            var src = runs.GetInventorySnapshot(Op()).Slots.First(i =>
                i.ItemId == weapon && i.Quantity == 1 && i.Container != InvContainers.Equipped);
            var move = new InventoryRequest(old == null ? "move" : "exchange", src.Container, src.Slot, SrcItem: weapon,
                DstContainer: InvContainers.Equipped, DstSlot: 0, DstItem: old?.ItemId ?? 0);
            Need(runs.InventoryOperate(Op(), move).Result.Accepted, "equip weapon");
        }
        Register("PGL");
        Equip(1708);
        Career Current() => runs.GetCharacter(owner, player).Career;
        int Seq() => Current().ClientQuests!.Active[70057].Seq;

        var json = new JsonSerializerOptions { PropertyNameCaseInsensitive = true };
        json.Converters.Add(new JsonStringEnumConverter(JsonNamingPolicy.CamelCase));
        T Read<T>(string path) => JsonSerializer.Deserialize<T>(File.ReadAllBytes(Path.Combine(root, path)), json)!;
        var routes = Read<EncounterSet[]>("config/travel/field-hunts.json");
        var travel = new FieldTravel(Read<HuntingGround[]>("config/travel/fields.json"), Read<RideBook>("config/travel/mounts.json"),
            Path.Combine(root, "state/conversion-cache/field-hunts"), routes, FieldFlight.Load(Path.Combine(root, "config/travel/flight.json")));
        var maps = TerritoryCatalog.Load(root, eager: false);
        var host = maps.Map(140) ?? throw new InvalidDataException("territory 140 not installed");
        var health = Read<JsonElement>("data/original-client/level-health.json").GetProperty("maxHp");
        var fields = new FieldWorlds(maps, runs, catalog, travel, new Dictionary<string, EquipmentDefinition>(), routes)
        {
            AutoAttacks = true, ClientLoadingHold = false, OriginalCastMovement = true, SpecRotations = true,
            LevelHealth = (id, level) => health.TryGetProperty(id, out var row) ? row[level - 1].GetInt32() : 1000
        };
        fields.LevelSync[1049] = 50;
        var launch = new TownLocation(140, -662.24, 62.3475, -805.4759, 0);
        var def = Story(Read<JsonElement>("data/original-client/quest-battles/instance-qb5060.json").GetProperty("battles")[0]);

        void Denied(Action start)
        {
            try { start(); }
            catch (RuleException)
            {
                Need(!fields.InQuestBattle(player) && fields.TakeArchonVictory(player) == null && Seq() == 3,
                    "admission rejection leaked");
                return;
            }
            throw new InvalidDataException("unexpected entry");
        }
        Denied(() => fields.StartQuestBattle(Current(), def, 3, host, launch, tick));
        Denied(() => fields.StartQuestBattleInstance(Current(), def, host, launch, tick, true));
        Denied(() => fields.StartArchon(Current(), def with { WinParams = ["opening"] }, host, launch, tick));
        Denied(() => fields.StartArchon(Current(), def, host, launch with { X = 0 }, tick));
        Denied(() => fields.StartArchon(Current(), def with { Enemies = def.Enemies.Select(e => e.Param == "b" ?
            e with { LevelId = 4267201 } : e).ToArray() }, host, launch, tick));
        Environment.SetEnvironmentVariable("OF_QB5060", "0");
        Denied(() => fields.StartArchon(Current(), def, host, launch, tick));
        Environment.SetEnvironmentVariable("OF_QB5060", "1");

        foreach (var reason in new[] { "timeout", "abandoned", "lost" })
        {
            fields.StartArchon(Current(), def, host, launch, ++tick);
            fields.Tick(++tick);
            Need(fields.QuestBattleEnemiesAlive(player) == 1 && !fields.EndQuestBattle(player, "won", tick) &&
                fields.EndQuestBattle(player, reason, tick) && fields.TakeArchonVictory(player) == null, "fail " + reason);
            fields.Leave(player, reason, ++tick, launch);
            Need(Seq() == 3 && fields.TakeArchonVictory(player) == null, "stale " + reason);
        }
        Console.WriteLine("PASS direct field admission, disabled, malformed, timeout, abandonment, loss and forced-win rejection");

        foreach (var (actor, weapon, active, atDeadline) in new[]
        {
            ("PGL", 1708, false, false), ("PGL", 1708, true, false), ("PGL", 1733, true, true),
            ("PGL", 1733, true, false), ("THM", 2097, true, false)
        })
        {
            if (actor != job) Register(actor);
            Equip(weapon);
            runs.SetAutoBattle(Op(), active);
            var career = Current();
            int power = runs.EquippedFieldWeaponPower(career, job, 49);
            Need(power > 0 && career.AutoBattle == active, "weapon or controls");
            Console.WriteLine($"field job={job} auto={active} weapon={weapon} power={power}");
            int checksAtEnd = 0;
            fields.StartArchon(career, def, host, launch, ++tick, () => { checksAtEnd++; return atDeadline; });
            var paths = fields.WaitQuestBattleRoutes(player, TimeSpan.FromSeconds(30));
            Need(paths.Missing.Count == 0, "unreachable placement");
            long max = tick + 300 * CombatWorld.TicksPerSecond;
            bool bound = false;
            int last = -1, previous = -1, damage = 0, healing = 0;
            var taken = new List<int>();
            string? target = null;
            while (fields.QuestBattleOutcome(player) == null && tick < max)
            {
                fields.Tick(++tick);
                var frame = fields.View(career, tick) ?? throw new InvalidDataException("session missing");
                if (frame.QuestBattle?.Wave is int wave && wave != last)
                {
                    Console.WriteLine($"field tick={tick} wave={wave} health={frame.Self.Health}");
                    last = wave;
                }
                if (previous > 0 && previous != frame.Self.Health)
                {
                    var amount = previous - frame.Self.Health;
                    if (amount > 0) { damage += amount; taken.Add(amount); }
                    else healing -= amount;
                }
                previous = frame.Self.Health;
                var next = frame.Monsters.Where(m => m.Health > 0)
                    .OrderBy(m => Math.Pow(m.X - frame.Self.X, 2) + Math.Pow(m.Z - frame.Self.Z, 2)).FirstOrDefault();
                if (tick % (10 * CombatWorld.TicksPerSecond) == 0)
                    Console.WriteLine($"field tick={tick} hp={frame.Self.Health} next={next?.Id} enemy={next?.Health}");
                if (active && next != null && target != next.Id &&
                    Math.Pow(next.X - frame.Self.X, 2) + Math.Pow(next.Z - frame.Self.Z, 2) < 16 * 16)
                {
                    target = next.Id;
                    Need(fields.Command(career, Op(), "target", JsonSerializer.SerializeToElement(new { targetId = target }),
                        tick, out _), "target");
                }
                if (!bound && fields.Combat(player)!.Actors.Single().Statuses?.Any(s => s.Id == "bind") == true)
                {
                    var shifted = new Vector3((float)frame.Self.X + 1, (float)frame.Self.Y, (float)frame.Self.Z);
                    Need(!fields.SyncClientWalk(player, shifted, 0, .2) && !fields.SyncClientPosition(player, shifted, 0), "bind ignored");
                    bound = true;
                }
            }
            var battle = fields.View(career, tick)?.QuestBattle;
            Console.WriteLine($"weapon={weapon} outcome={battle?.Outcome} hp={previous} damage={damage} healing={healing} hits={string.Join(',', taken)}");
            if (!active)
            {
                Need(battle is { Outcome: "lost", OutcomeReason: "qb5060:actor" } && previous == 0 &&
                    fields.TakeArchonVictory(player) == null, "actual player KO");
                fields.Leave(player, "lost", ++tick, launch);
                Need(Seq() == 3, "KO advanced progress");
                continue;
            }
            Need(fields.TakeArchonVictory(player) == null, "cannot transfer an unreported result");
            if (atDeadline)
            {
                Need(checksAtEnd == 1 && bound && battle is { Outcome: "timeout", OutcomeReason: "qb5060:time-limit" } &&
                    battle.Enemies.Count(e => e.State == "dead") == 6, "deadline at the final survival check");
                fields.Leave(player, "timeout", ++tick, launch);
                Need(Seq() == 3, "tied deadline advanced");
                Console.WriteLine("PASS host deadline veto after final survival check, before any victory");
                continue;
            }
            if (weapon == 1708)
            {
                Need(battle?.Outcome is "won" or "lost" && damage > 0 && Seq() == 3, "under-level weapon");
                for (int i = 0; i < FieldWorlds.QuestBattleReturnSeconds * CombatWorld.TicksPerSecond; i++) fields.Tick(++tick);
                Need(fields.TakeFinishedQuestBattles(tick).Count == 1, "low-weapon report");
                var stale = fields.TakeArchonVictory(player);
                Need((battle?.Outcome == "won") == (stale != null), "low-weapon verdict");
                fields.Leave(player, "disconnect", ++tick, launch);
                Need(fields.TakeArchonVictory(player) == null && Seq() == 3, "discarded verdict");
                if (stale != null)
                {
                    fields.StartArchon(Current(), def, host, launch, ++tick);
                    Need(fields.EndQuestBattle(player, "timeout", ++tick), "expired run");
                    fields.Leave(player, "timeout", ++tick, launch);
                    Need(stale.Replay() == null && Seq() == 3, "receipt revived on retry");
                }
                continue;
            }
            Need(damage > 0 && (job != "THM" || healing == 0), "damage and no-healer control");
            Need(checksAtEnd == 1 && battle is { Outcome: "won", Wave: 3 } && bound && battle.Enemies.Count(e => e.State == "dead") == 6 &&
                fields.KillEvents.Count == 0 && Seq() == 3,
                $"unexpected {battle?.Outcome} {battle?.OutcomeReason} tick {tick}, wave {battle?.Wave}, bound {bound}");
            for (int i = 0; i < FieldWorlds.QuestBattleReturnSeconds * CombatWorld.TicksPerSecond; i++) fields.Tick(++tick);
            Need(fields.TakeFinishedQuestBattles(tick) is [{ QuestId: 70057, Outcome: "won" }] &&
                fields.TakeFinishedQuestBattles(tick).Count == 0, "one result");
            var victory = fields.TakeArchonVictory(player) ?? throw new InvalidDataException("missing verdict after report");
            Need(fields.TakeArchonVictory(player) == null && Seq() == 3, "double transfer");
            fields.Leave(player, "won", ++tick, launch);
            Need(Seq() == 3 && fields.TakeArchonVictory(player) == null && victory.Replay() is { Accepted: true, Entry.Seq: 4 } &&
                victory.Replay() == null && Seq() == 4, "single replay after Leave");
            Console.WriteLine($"PASS 5060 field, 6 defeats, bound, reported, transferred once, leave, single replay 3->4 at {tick}");
        }
    }

    private static StoryQuestBattle Story(JsonElement b)
    {
        var start = b.GetProperty("start");
        var p = start.GetProperty("position");
        var waves = b.GetProperty("scriptWaves").EnumerateArray().Select((w, i) =>
            new StoryBattleWave(i + 1, "", w.EnumerateArray().Select(m => m.GetString()!).ToArray(), "")).ToArray();
        var enemies = b.GetProperty("enemies").EnumerateArray().Select(e =>
        {
            var id = e.GetProperty("param").GetString()!;
            var at = e.GetProperty("position");
            return new StoryBattleEnemy(id, e.GetProperty("levelRow").GetInt32(), e.GetProperty("bnpcBaseId").GetInt32(),
                e.GetProperty("bnpcNameId").GetInt32(), e.GetProperty("name").GetString()!, "bound", "",
                waves.Single(w => w.Members.Contains(id)).Wave, e.GetProperty("boss").GetBoolean(),
                at[0].GetDouble(), at[1].GetDouble(), at[2].GetDouble(), e.GetProperty("yaw").GetDouble(), 0, 1);
        }).ToArray();
        return new(70057, "fixture", 5060, 1049, "w1f1", "w1f1", 0, 0, 0, null, 49, "", "",
            p[0].GetDouble(), p[1].GetDouble(), p[2].GetDouble(), start.GetProperty("yaw").GetDouble(), "",
            waves, enemies, ["NO_ORDINARY_VICTORY"], "", "", "", "", [], [], [], [], []);
    }
}
