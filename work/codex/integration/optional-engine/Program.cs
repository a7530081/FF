using System.Reflection;
using System.Text.Json;
using Reimagined.Combat;
using Reimagined.Runs;
using Reimagined.Server;

internal static class Program
{
    private const string Owner = "synthetic-optional-engine";
    private record Kit(string Job, int ClassId, int Lead, int Promotion, int Stone, int Weapon, int Body, int Legs, int Actions, int Locks);
    private static readonly Kit[] Plans =
    [
        new("DRK", 32, 67646, 67589, 8839, 10400, 3102, 3370, 41, 10),
        new("MCH", 31, 67645, 67232, 8574, 10462, 3100, 3367, 40, 10),
        new("AST", 33, 67659, 67548, 8840, 10524, 3090, 3355, 47, 6)
    ];
    private static readonly List<object> Samples = new();
    private static readonly List<object> Sources = new();
    private static readonly List<object> Entry = new();
    private static readonly Dictionary<string, string> FlagRoute = new();
    private static int serial, assertions, gateChecks;

    private static void Need(bool ok, string detail)
    {
        if (!ok) throw new InvalidDataException(detail);
        assertions++;
    }

    private static Operation Op(string id) => new("optional-" + ++serial, Owner, id);

    private static int Main(string[] args)
    {
        try
        {
            if (args.Length != 2 || !args[1].StartsWith("optional-engine-", StringComparison.Ordinal) ||
                !Guid.TryParseExact(args[1]["optional-engine-".Length..], "N", out _))
                throw new InvalidDataException("Use Run-Checks.ps1 with a fresh test directory.");
            var root = Path.GetFullPath(args[0]);
            var scratch = Path.Combine(root, "work/e27/suite/results", args[1], "synthetic");
            if (Path.Exists(scratch)) throw new IOException("Refusing to reuse a test character.");
            Directory.CreateDirectory(scratch);
            // The harness is its own process. Ignore ambient host switches, including test grants.
            foreach (var k in Environment.GetEnvironmentVariables().Keys.Cast<string>().Where(k => k.StartsWith("OF_")).ToArray())
                Environment.SetEnvironmentVariable(k, null);
            Environment.SetEnvironmentVariable("OF_QUEST_LOCK_INTERIM", "0");
            var jobs = Path.Combine(root, "data/jobs");
            var before = JobData.LoadManifest(jobs);
            var fingerprint = JsonSerializer.Serialize(before);
            Need(before.Jobs.Count == 19 && OptionalJobCatalog.Load(jobs) == null, "baseline catalogue");
            Environment.SetEnvironmentVariable(OptionalJobCatalog.Flag, "DRK,MCH,AST");
            var catalog = OptionalJobCatalog.Load(jobs) ?? throw new InvalidDataException("Optional kits unavailable.");
            Need(catalog.Jobs.Count == 3 && catalog.Abilities.Count == 128, "isolated kit count");
            Need(catalog.JobQuests.Count == 0 && catalog.NativeItems.Count == 0 && catalog.QuestRewards.Count == 0,
                "unexpected registration in optional catalogue");
            Need(JsonSerializer.Serialize(JobData.LoadManifest(jobs)) == fingerprint, "baseline changed when enabled");
            var items = ItemCatalog.Load(Path.Combine(root, "data/original-client/items/items.json"));
            var starter = StarterData.Load(root);
            var stats = PlayerStatPipeline.Load(root) ?? throw new InvalidDataException("No stat reference");
            foreach (var plan in Plans)
            {
                var gear = VerifySources(root, plan, catalog, items, stats);
                ProbeEntry(scratch, plan, catalog, items, starter);
                Need(OptionalJobCatalog.Source(before, plan.Job) == null && !before.Jobs.Any(j => j.Id == plan.Job),
                    plan.Job + " registered outside selected catalogue");
                foreach (var mode in new[] { SaveMode.WriteThrough, SaveMode.Deferred })
                    Run(scratch, plan, catalog, items, starter, gear, mode);
            }
            Environment.SetEnvironmentVariable(OptionalJobCatalog.Flag, null);
            Need(OptionalJobCatalog.Load(jobs) == null && JsonSerializer.Serialize(before) == fingerprint &&
                 JsonSerializer.Serialize(JobData.LoadManifest(jobs)) == fingerprint, "baseline not restored");
            var result = new { assertions, gateChecks, entry = Entry, sources = Sources, samples = Samples };
            File.WriteAllText(Path.Combine(scratch, "summary.json"),
                JsonSerializer.Serialize(result, new JsonSerializerOptions { WriteIndented = true }) + "\n");
            Console.WriteLine($"PASS {assertions} assertions, {gateChecks} individual gate checks, {Samples.Count} automatic-combat samples. No live job registration.");
            return 0;
        }
        catch (Exception ex)
        {
            Console.Error.WriteLine(ex);
            return 1;
        }
    }

    private static ItemRow[] VerifySources(string root, Kit plan, SkillCatalog catalog,
        ItemCatalog items, PlayerStatPipeline stats)
    {
        string id = plan.Job;
        var source = OptionalJobCatalog.Source(catalog, id)!;
        Need(source is { RequiredLevel: 50, StartingLevel: 30 } && source.ClassJobId == plan.ClassId &&
            source.SoulCrystalItemId == plan.Stone && source.QuestId == plan.Promotion, id + " qualification");
        var job = catalog.Job(id);
        Need(job.BaseJobId == null && job.PromotionLevel == source.StartingLevel &&
             job.RequiredUnlocks.SequenceEqual([$"jobquest.{source.QuestId}"]) && catalog.ProgressionTrack(id) == id,
             id + " job and training track");
        string FileFor(int number) => Path.Combine(root, "data/original-client/quests/e27-hw-jobs", number + ".json");
        using var lead = JsonDocument.Parse(File.ReadAllBytes(FileFor(plan.Lead)));
        using var offer = JsonDocument.Parse(File.ReadAllBytes(FileFor(plan.Promotion)));
        var q = offer.RootElement;
        foreach (var (row, expected, previous) in new[] {(lead.RootElement, plan.Lead, 65964), (q, plan.Promotion, plan.Lead)})
        {
            Need(row.GetProperty("questId").GetInt32() == expected && row.GetProperty("level").GetInt32() == 50 &&
                 !row.GetProperty("enabled").GetBoolean() && !row.GetProperty("registered").GetBoolean(),
                 id + " qualification data was changed");
            Need(row.GetProperty("sheet").GetProperty("PreviousQuest").EnumerateArray().Select(x => x.GetInt32())
                .SequenceEqual([previous]), id + " source chain");
        }
        Need(q.GetProperty("unlocks").GetProperty("job").GetString() == id &&
             q.GetProperty("unlocks").GetProperty("soulCrystal").GetProperty("itemId").GetInt32() == plan.Stone,
            id + " crystal and role");
        var rows = q.GetProperty("reward").GetProperty("items").EnumerateArray().ToArray();
        int[] expectedIds = [plan.Stone, plan.Weapon, plan.Body, plan.Legs];
        Need(rows.Select(r => r.GetProperty("itemId").GetInt32()).SequenceEqual(expectedIds) &&
             rows.All(r => r.GetProperty("count").GetInt32() == 1), id + " source rewards");
        var gear = expectedIds.Select(i => items.Find(i) ?? throw new InvalidDataException("Unknown equipment")).ToArray();
        int[] slots = [13, 0, 3, 6];
        for (int i = 0; i < gear.Length; i++)
        {
            var row = gear[i];
            var level = id == "AST" && i >= 2 ? 27 : 30;
            Need(row.Name == rows[i].GetProperty("name").GetString() && row.Slots.SequenceEqual([slots[i]]) &&
                row.LevelEquip == level && row.ItemLevel == level && items.UsableBy(row, id),
                $"{id} invalid item {row.Id}");
            if (i <= 1) Need(Plans.All(p => items.UsableBy(row, p.Job) == (p.Job == id)), id + " cross-job weapon or crystal");
        }
        Need(items.StartingWeapons.TryGetValue(id, out var weapon) && weapon == 0 && gear[1].TwoHanded,
            id + " main hand must come from the qualification reward");
        var actions = catalog.Abilities.Where(a => a.JobIds.Contains(id)).ToArray();
        var locked = actions.Where(a => a.RequiredQuestId > 0).ToArray();
        Need(actions.Length == plan.Actions && locked.Length == plan.Locks, id + " kit counts");
        foreach (var ability in actions)
        {
            var original = catalog.Kits[id].Generated!.Actions[ability.SourceActionIds.Single()];
            Need(original.Name == ability.Name && original.UnlockLink == ability.RequiredQuestId &&
                 Math.Max(1, original.UnlockLevel) == ability.MinPermanentLevel, id + " invalid action binding");
        }
        var unusable = actions.Where(a => !CombatCapabilities.Supports(a)).Select(a => a.Id).ToArray();
        var statsKnown = stats.Knows(id, 30);
        var reference = stats.ReferenceK(id, 30) > 0;
        var cap = actions.Where(a => a.MinPermanentLevel <= 30).Select(a => a.Id).ToArray();
        Sources.Add(new { id, source, plan.Lead, expectedIds, statsKnown, reference, unusable, at30 = cap.Length,
            locks = locked.Select(a => new { a.Id, a.RequiredQuestId, a.MinPermanentLevel }) });
        Console.WriteLine($"{id} rows={actions.Length} gates={locked.Length} data30={cap.Length} " +
            $"stats30={statsKnown} reference30={reference} unsupported={string.Join(',', unusable)}");
        return gear;
    }

    // Reproduce only post-qualification career state; never stage a run or an ability.
    // This method can only reach the fresh RunService constructed below.
    private static void ChangeFixture(RunService runs, string id, Action<SortedDictionary<string, Career>> change)
    {
        var store = typeof(RunService).GetField("store", BindingFlags.Instance | BindingFlags.NonPublic)!.GetValue(runs)!;
        Func<object, bool> seed = state =>
        {
            var careers = (SortedDictionary<string, Career>)state.GetType().GetProperty("Careers")!.GetValue(state)!;
            change(careers);
            return true;
        };
        var method = store.GetType().GetMethod("Mutate")!.MakeGenericMethod(typeof(bool));
        Need((bool)method.Invoke(store, [Op(id), new { kind = "standalone-fixture", id }, seed])!, "setup failed");
    }

    // Probe the generic services in a separate file. This path is not used to prepare the combat samples.
    private static void ProbeEntry(string scratch, Kit plan, SkillCatalog catalog, ItemCatalog items, StarterData starter)
    {
        var id = plan.Job;
        var previous = Plans.First(p => p.Job != id);
        var source = OptionalJobCatalog.Source(catalog, id)!;
        using var runs = new RunService(catalog, Path.Combine(scratch, $"entry-{id}.json"), saveMode: SaveMode.Deferred)
            { OriginalKitRuns = true, OriginalSoulCrystals = true, QuestLockInterim = false };
        runs.AttachItems(items, starter);
        ChangeFixture(runs, id, careers =>
        {
            Need(careers.Count == 0, "entry fixture was not empty");
            var c = new Career { CharacterId = id, OwnerId = Owner, SelectedJobId = previous.Job, StartingJobId = "THM",
                ClientInventory = new(), ClientQuests = new() };
            c.UnlockedJobs.Add(previous.Job);
            c.QualifiedJobs.Add(previous.Job);
            c.Progress[previous.Job] = new JobProgress { Level = source.RequiredLevel };
            c.ClientQuests.Completed.UnionWith([65964, previous.Lead, previous.Promotion, plan.Lead, plan.Promotion]);
            c.RewardedQuestIds.UnionWith(c.ClientQuests.Completed);
            c.ClientInventory.Set(0, 0, new ItemStack { ItemId = plan.Stone });
            c.ClientInventory.Set(InvContainers.Equipped, 0, new ItemStack { ItemId = plan.Weapon });
            careers.Add(id, c);
        });
        void RejectGeneric()
        {
            try
            {
                runs.UnlockJob(Op(id), id);
                throw new InvalidDataException(id + " generic unlock bypassed job qualification");
            }
            catch (RuleException ex) when (ex.Code == "hw-entry-mainhand-only") { assertions++; }
        }
        RejectGeneric();
        runs.GrantUnlockFlag(Op(id), "jobquest." + plan.Promotion);
        RejectGeneric();
        var career = runs.GetCharacter(Owner, id).Career;
        var actualLevel = career.Progress.GetValueOrDefault(id)?.Level;
        var qualified = career.QualifiedJobs.Contains(id);
        Need(!qualified && actualLevel is null && !career.UnlockedJobs.Contains(id) &&
            career.SelectedJobId == previous.Job, id + " generic route created progress");
        var move = new InventoryRequest("move", 0, 0, SrcQty: 1, SrcItem: plan.Stone,
            DstContainer: InvContainers.Equipped, DstSlot: 13);
        var preview = runs.PreviewSoulChange(Owner, id, move, blocked: false).Result;
        Need(!preview.Accepted && preview.Reason == "soul-job-locked", id + " unexpected crystal preview");
        Need(runs.EquippedGear(Owner, id).Gear.All(p => p.Slot != 13), id + " preview changed gear");
        Entry.Add(new { job = id, priorJob = previous.Job, priorLevel = source.RequiredLevel,
            expectedLevel = source.StartingLevel, actualLevel, qualified, crystalPreview = preview.Reason });
        Console.WriteLine($"PASS {id} generic unlock refused with and without flag, crystal preview={preview.Reason}");
    }

    private static void Stage(RunService runs, Kit plan, ItemRow[] gear, int start)
    {
        string id = plan.Job;
        ChangeFixture(runs, id, careers =>
        {
            Need(careers.Count == 0, "test store was not empty");
            var c = new Career { CharacterId = id, OwnerId = Owner, StartingJobId = "THM", SelectedJobId = id,
                ClientInventory = new(), ClientQuests = new(), AutoLimitBreak = false };
            c.QualifiedJobs.Add(id);
            c.UnlockedJobs.Add(id);
            c.Progress[id] = new JobProgress { Level = start };
            c.ClientQuests.Completed.UnionWith([65964, plan.Lead, plan.Promotion]);
            c.RewardedQuestIds.UnionWith(c.ClientQuests.Completed);
            c.UnlockFlags.Add("jobquest." + plan.Promotion);
            foreach (var item in gear)
                c.ClientInventory.Set(InvContainers.Equipped, item.Slots.Single(), new ItemStack { ItemId = item.Id });
            careers.Add(id, c);
        });
    }

    private static void Run(string scratch, Kit plan, SkillCatalog catalog, ItemCatalog items, StarterData starter,
        ItemRow[] gear, SaveMode mode)
    {
        var id = plan.Job;
        using var runs = new RunService(catalog, Path.Combine(scratch, $"{mode}-{id}.json"), saveMode: mode)
            { OriginalKitRuns = true, QuestLockInterim = false, OriginalSoulCrystals = true };
        runs.AttachItems(items, starter);
        try
        {
            runs.CreateCharacter(Op(id), id);
            throw new InvalidDataException(id + " was selectable at creation");
        }
        catch (RuleException ex) when (ex.Code == "starting-job-locked") { assertions++; }
        var start = OptionalJobCatalog.Source(catalog, id)!.StartingLevel;
        Stage(runs, plan, gear, start);
        var actual = runs.EquippedGear(Owner, id).Gear;
        Need(actual.Count == gear.Length && gear.All(r => actual.Any(e => e.Slot == r.Slots.Single() && e.ItemId == r.Id)),
            id + " equipped slots mismatch");
        bool ready = actual.Any(e => e.Slot == 0 && e.ItemId == plan.Weapon && items.UsableBy(items.Find(e.ItemId)!, id));
        Need(ready, id + " invalid weapon");
        string build = catalog.Builds.Single(b => b.JobIds.Contains(id)).Id;
        var actions = catalog.Abilities.Where(a => a.JobIds.Contains(id)).ToArray();
        var locks = actions.Where(a => a.RequiredQuestId > 0).ToArray();
        RunState Begin(int cap = 0) => runs.EnterFieldRun(Op(id), "probe", build, 987UL, cap).Run!;
        var initial = Begin();
        Sample(catalog, initial, mode, "post-qualification", start, ready);
        Sample(catalog, initial, mode, "weapon-not-ready", start, false);
        runs.EndFieldRun(Op(id), initial.Id);
        runs.GrantCareerExperience(Op(id), id, Enumerable.Range(start, 100 - start).Sum(l => (long)RunService.CareerExperienceToNext(l)));
        var strict = Begin();
        var missing = locks.Where(a => !strict.AbilityQuestsAtEntry.Contains(a.RequiredQuestId)).ToArray();
        Need(missing.Length == plan.Locks && missing.All(a => !strict.Abilities.ContainsKey(a.Id)), id + " leaked gated action");
        var world = Sample(catalog, strict, mode, "before-quests", 100, ready);
        // Check both supported evidence paths independently. This is synthetic input, not a quest completion claim.
        var refreshed = strict;
        var expectedGates = strict.AbilityQuestsAtEntry.ToHashSet();
        foreach (var gate in missing.OrderBy(a => a.MinPermanentLevel).Select(a => a.RequiredQuestId).Distinct())
        {
            if (mode == SaveMode.WriteThrough) runs.GrantUnlockFlag(Op(id), "jobquest." + gate);
            else ChangeFixture(runs, id, careers =>
            {
                var c = careers[id];
                Need(c.OwnerId == Owner && !c.UnlockFlags.Contains("jobquest." + gate) &&
                     c.ClientQuests!.Completed.Add(gate), id + " invalid journal fixture");
            });
            expectedGates.Add(gate);
            refreshed = runs.RefreshOriginalKit(Op(id)).Run!;
            Need(refreshed.AbilityQuestsAtEntry.SetEquals(expectedGates) &&
                missing.Where(a => !expectedGates.Contains(a.RequiredQuestId)).All(a => !refreshed.Abilities.ContainsKey(a.Id)),
                id + " quest granted an unrelated action " + gate);
            world.SyncLoadout("self", refreshed);
        }
        Need(refreshed.Id == strict.Id && locks.All(a => refreshed.AbilityQuestsAtEntry.Contains(a.RequiredQuestId)) &&
            missing.Any(a => refreshed.Abilities.ContainsKey(a.Id)), id + " quest refresh ignored");
        var full = refreshed.Abilities.Keys.ToHashSet();
        Need(runs.RefreshOriginalKit(Op(id)).Run!.Abilities.Keys.ToHashSet().SetEquals(full), id + " repeated refresh changed grants");
        Sample(catalog, refreshed, mode, "after-quests", 100, ready);
        runs.EndFieldRun(Op(id), refreshed.Id);
        foreach (int cap in new[] {18, 30, 50, 60, 70, 80, 90, 0})
        {
            var synced = Begin(cap);
            Need(synced.LevelCap == cap, id + " unexpected cap");
            Sample(catalog, synced, mode, cap > 0 ? "sync" : "restored", cap > 0 ? cap : 100, ready);
            if (cap == 0) Need(full.SetEquals(synced.Abilities.Keys), id + " kit not restored");
            runs.EndFieldRun(Op(id), synced.Id);
        }
        // Some level-100 actions replace the originally taught action. Probe each gate at its own learning level.
        foreach (int cap in missing.SelectMany(a => new[] { a.MinPermanentLevel - 1, a.MinPermanentLevel }).Distinct().Order())
        {
            var probe = Begin(cap);
            Need(probe.PermanentLevelAtEntry == cap, id + " incorrect gate probe level");
            foreach (var a in missing.Where(a => a.MinPermanentLevel == cap || a.MinPermanentLevel == cap + 1))
            {
                Need(probe.Abilities.ContainsKey(a.Id) == (cap == a.MinPermanentLevel), $"gate {a.Id} at {cap}");
                if (cap == a.MinPermanentLevel) gateChecks++;
            }
            runs.EndFieldRun(Op(id), probe.Id);
        }
        Console.WriteLine($"{id} {mode} direct locks checked={missing.Length} full kit={full.Count}");
    }

    private static CombatWorld Sample(SkillCatalog catalog, RunState run, SaveMode mode, string scenario,
        int level, bool ready)
    {
        var job = catalog.Job(run.JobId);
        var info = $"{job.Id} {mode} {scenario}/{level}";
        Need(run.OriginalKit && run.PermanentLevelAtEntry == level && run.Abilities.Count > 0, info + " empty or wrong kit");
        bool Eligible(AbilityDefinition a) => RunService.PermanentlyEligible(job, level, run.AbilityQuestsAtEntry, a);
        Need(run.Abilities.All(p => p.Value == 1 && Eligible(catalog.Ability(p.Key))), info + " illegal grant");
        var world = new CombatWorld(catalog, rules: new CombatRules(MovementInterruptsHardcasts: true, SpecRotations: true));
        world.AddActor("self", run, new CombatPoint(0, 0), jobWeaponReady: ready);
        world.SetAutoCast("self", true);
        world.AddEnemy(new EnemyDefinition("dummy", "dummy", new CombatPoint(0, 2), 50_000_000, false, 0, "", [], "inert")
            { Level = level }, "self");
        world.SetTarget("self", "dummy");
        // Negative tests use the returned snapshot, never RunService's backing data.
        var foreign = catalog.Abilities.First(a => !a.JobIds.Contains(job.Id));
        var rejected = catalog.Abilities.Where(a => a.JobIds.Contains(job.Id) && !Eligible(a)).Append(foreign);
        foreach (var a in rejected)
        {
            run.Abilities.Add(a.Id, 1);
            try
            {
                world.SyncLoadout("self", run);
                throw new InvalidDataException(info + " accepted " + a.Id);
            }
            catch (ArgumentException) { assertions++; }
            finally { run.Abilities.Remove(a.Id); }
            Need(!world.RequestAbility("self", a.Id, "dummy").Accepted, info + " breached gate " + a.Id);
        }
        var unsupported = run.Abilities.Keys.Where(key => !CombatCapabilities.Supports(catalog.Ability(key))).ToArray();
        if (ready)
        {
            foreach (var key in unsupported)
                Need(world.RequestAbility("self", key, "dummy").Reason == "ability-effect-unimplemented",
                    info + " did not explicitly block unsupported action " + key);
        }
        else
        {
            var usable = run.Abilities.Keys.First(key => CombatCapabilities.Supports(catalog.Ability(key)));
            Need(world.RequestAbility("self", usable, "dummy").Reason == "weapon-job-mismatch",
                info + " missing weapon rejection");
        }
        world.Advance(30 * CombatWorld.TicksPerSecond);
        var events = new List<CombatEvent>();
        world.EventsSince(0, events);
        string[] Chosen(string kind) => events.Where(e => e.Kind == kind && e.ActorId == "self" && e.AbilityId != null)
            .Select(e => e.AbilityId!).Distinct().ToArray();
        var choices = Chosen("strategy-rule");
        var hits = Chosen("damage").Where(run.Abilities.ContainsKey).ToArray();
        Need(choices.All(run.Abilities.ContainsKey) && !choices.Intersect(unsupported).Any(), info + " invalid AI choice");
        Need((choices.Length > 0) == ready, info + " unexpected AI activity");
        if (ready)
            Need(hits.Length > 0, info + " no hit by an owned action");
        else
            Need(!events.Any(e => e.Kind == "damage" && e.ActorId == "self"), info + " attacked without a weapon");
        var keyForComparison = $"{job.Id} {scenario}/{level}";
        var snapshot = string.Join(',', run.Abilities.Keys.Order()) + "|" + string.Join(',', run.AbilityQuestsAtEntry.Order());
        if (mode == SaveMode.WriteThrough) FlagRoute.Add(keyForComparison, snapshot);
        else Need(FlagRoute[keyForComparison] == snapshot, info + " journal and flag route differ");
        Samples.Add(new { job = job.Id, mode = mode.ToString(), level, scenario, granted = run.Abilities.Keys.ToArray(),
            selected = choices, hits, unsupported, knownGates = run.AbilityQuestsAtEntry.ToArray() });
        return world;
    }
}
