using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.Combat;
using Reimagined.Runs;

try
{
    if (args.Length != 1) throw new ArgumentException("Expected the project root.");
    new Checks(Path.Combine(Path.GetFullPath(args[0]), "data", "jobs")).Verify();
    return 0;
}
catch (Exception ex)
{
    Console.Error.WriteLine(ex);
    return 1;
}

sealed partial class Checks(string jobs)
{
    const int Gate = 67567, TraitOnly = 9090001;
    const string FormSkill = "pgl.bootshine", Balance = "mnk.perfect_balance", Blitz = "mnk.elixir_field";
    int n;
    static void Check(bool good, string detail)
    {
        if (!good) throw new InvalidDataException(detail);
    }

    static CombatWorld Spawn(SkillCatalog catalog, RunState run)
    {
        var world = new CombatWorld(catalog, rules: new CombatRules(MovementInterruptsHardcasts: true, SpecRotations: true));
        world.AddActor("p", run, new CombatPoint(0, 0));
        world.SetAutoCast("p", false);
        world.AddEnemy(new EnemyDefinition("dummy", "dummy", new CombatPoint(0, 2), 50_000_000, false, 0, "", [], "inert")
            { Level = run.PermanentLevelAtEntry }, "p");
        world.SetTarget("p", "dummy");
        return world;
    }

    static void Use(CombatWorld world, string action, string? target = null)
    {
        var result = world.RequestAbility("p", action, target);
        Check(result.Accepted, $"{action}: {result.Reason}");
    }

    static int Beast(CombatWorld world) => world.Snapshot().Actors.Single().Resources?.GetValueOrDefault("beastChakra")?.Value ?? 0;

    static long Kick(CombatWorld world, int expected)
    {
        Use(world, Balance);
        world.Advance(CombatWorld.TicksPerSecond);
        Use(world, FormSkill, "dummy");
        world.Advance();
        var me = world.Snapshot().Actors.Single();
        Check(Beast(world) == expected, $"Expected {expected} Beast Chakra, observed {Beast(world)}.");
        var kind = me.Resources?.GetValueOrDefault("beastFromOpo")?.Value ?? 0;
        Check(kind == expected, $"Incorrect form gauge {kind}, expected {expected}.");
        return me.NextCastAt - world.Tick;
    }

    static void Auto(SkillCatalog catalog, RunState run, bool expectBlitz)
    {
        var world = Spawn(catalog, run);
        world.SetAutoCast("p", true);
        world.Advance(60 * CombatWorld.TicksPerSecond);
        var events = new List<CombatEvent>();
        world.EventsSince(0, events);
        var chosen = events.Where(e => e.Kind == "strategy-rule" && e.ActorId == "p").Select(e => e.AbilityId!).ToList();
        var damage = events.Where(e => e.Kind == "damage" && e.ActorId == "p" && e.AbilityId != null).ToList();
        Check(chosen.Count > 0 && damage.Count > 0, "No automatic rotation / damage.");
        Check(chosen.All(run.Abilities.ContainsKey), "Planner selected an unowned action.");
        var blitz = damage.Count(e => catalog.Abilities.Any(a => a.Id == e.AbilityId && a.RequiredQuestId == Gate));
        Check((blitz > 0) == expectBlitz, $"Lv{run.PermanentLevelAtEntry}: {blitz} locked hits, expected active={expectBlitz}. Actions {string.Join(',', chosen.Distinct())}");
        Console.WriteLine($"PASS Lv{run.PermanentLevelAtEntry} auto rotation, decisions={chosen.Count}, hits behind quest {Gate}={blitz}");
    }

    public void Verify()
    {
        foreach (var name in new[] { "OF_E28_KITS", "OF_E28_KIT_WAR", "OF_E28_BLM_KIT", "OF_E28_WHM_KIT",
                                      "OF_MRD_CLASS_SPEC", "OF_THM_SPEC_OVERLAY", "OF_ROLE_ACTIONS", "OF_SOUL_CRYSTALS" })
            Environment.SetEnvironmentVariable(name, null);
        var baseline = JobData.LoadManifest(jobs);
        Check(baseline.Kits["MNK"].AdditionalData?.ContainsKey("e28Monk") != true && !baseline.Abilities.Any(a => a.Id == Blitz),
            "Optional kit unexpectedly loaded.");
        Console.WriteLine("PASS optional overlay off");
        Environment.SetEnvironmentVariable("OF_E28_KITS", "MNK");
        var catalog = JobData.LoadManifest(jobs);
        var kit = catalog.Kits["MNK"];
        var extra = kit.AdditionalData!;
        var original = extra["e28Monk"];
        var pb = original.GetProperty("perfectBalance");
        var sheet = JsonNode.Parse(File.ReadAllText(Path.Combine(jobs, "generated", "mnk", "traits.json")))!["traits"]!.AsArray()
            .Single(t => (int)t!["id"]! == 433)!["sheet"]!;
        Check(pb.GetProperty("requiredQuestId").GetInt32() == Gate && (int)sheet["quest"]!["id"]! == Gate &&
              (int)sheet["level"]! == pb.GetProperty("fromLevel").GetInt32() && catalog.Ability(Blitz).RequiredQuestId == Gate,
              "Trait / action / overlay disagree.");
        // One test-only passive, intentionally not shared with any action. It never enters the shipped job data.
        Check(catalog.Abilities.All(a => a.RequiredQuestId != TraitOnly), "Test gate no longer unique.");
        kit.Traits.Add(new TraitDefinition { TraitId = TraitOnly, Level = 60, RequiredQuestId = TraitOnly,
            Effects = [new TraitEffect { AbilityId = FormSkill, Key = "gcdSeconds", Value = 1.5 }] });

        var scratch = Directory.CreateDirectory(Path.Combine(AppContext.BaseDirectory, "scratch", Guid.NewGuid().ToString("N")));
        using var runs = new RunService(catalog, Path.Combine(scratch.FullName, "synthetic.json"), saveMode: SaveMode.Deferred)
            { OriginalKitRuns = true, QuestLockInterim = false };
        Check(runs.QuestLockInterimList().Single(t => t.QuestId == TraitOnly).AbilityIds.Count == 0, "Missing trait-only diagnostic.");
        var job = catalog.Job("MNK");
        var build = catalog.Builds.First(b => b.JobIds.Contains(job.Id)).Id;
        var gates = catalog.Abilities.Select(a => a.RequiredQuestId).Where(q => q > 0).ToHashSet();
        var earlier = catalog.Abilities.Where(a => a.RequiredQuestId > 0 && a.RequiredQuestId != Gate &&
            RunService.PermanentlyEligible(job, 100, gates, a)).Select(a => a.RequiredQuestId).Distinct().ToList();
        Operation Op(bool ai = false) => new("owned-" + ++n, ai ? "companions-test" : "owner-test", ai ? "companion-test" : "player-test");
        void New(bool ai)
        {
            runs.CreateCharacter(Op(ai), "PGL");
            runs.GrantCareerExperience(Op(ai), "PGL", Enumerable.Range(1, 59).Sum(l => (long)RunService.CareerExperienceToNext(l)));
            foreach (var flag in job.RequiredUnlocks) runs.GrantUnlockFlag(Op(ai), flag);
            if (!ai) foreach (var q in earlier) runs.GrantUnlockFlag(Op(), "jobquest." + q);
            runs.UnlockJob(Op(ai), "MNK");
            runs.SelectJob(Op(ai), "MNK");
        }
        RunState Enter(bool ai = false, int cap = 0) => runs.EnterFieldRun(Op(ai), "test-field", build, 123UL, cap).Run!;

        New(false);
        var before = Enter();
        Check(before.PermanentLevelAtEntry == 60 && before.Abilities.ContainsKey(Balance) && !before.Abilities.ContainsKey(Blitz)
            && !before.AbilityQuestsAtEntry.Contains(TraitOnly), "Incorrect initial grants.");
        var world = Spawn(catalog, before);
        Check(world.RequestAbility("p", Blitz, "dummy").Reason == "ability-not-acquired", "Unlearned ability cast.");
        var normal = Kick(Spawn(catalog, before), 0);
        Auto(catalog, before, false);
        // Legacy overlays preserve their level-only behaviour. Invalid explicit gates fail closed.
        var changed = JsonNode.Parse(original.GetRawText())!;
        changed["perfectBalance"]!.AsObject().Remove("requiredQuestId");
        extra["e28Monk"] = JsonSerializer.SerializeToElement(changed);
        Kick(Spawn(catalog, before), 1);
        changed["perfectBalance"]!["requiredQuestId"] = "bad";
        extra["e28Monk"] = JsonSerializer.SerializeToElement(changed);
        Kick(Spawn(catalog, before), 0);
        extra["e28Monk"] = original;
        Console.WriteLine("PASS strict pre-quest, legacy overlay and malformed gate");

        runs.GrantUnlockFlag(Op(), "jobquest." + TraitOnly);
        var passive = runs.RefreshOriginalKit(Op()).Run!;
        Check(passive.AbilityQuestsAtEntry.Contains(TraitOnly) && !passive.Abilities.ContainsKey(Blitz), "Trait-only quest not recorded.");
        world.SyncLoadout("p", passive);
        var reduced = Kick(world, 0);
        Check(reduced > 0 && reduced < normal, $"Same-level passive failed to shorten recast: {normal} -> {reduced}.");
        Console.WriteLine($"PASS same-level passive refresh, GCD {normal} -> {reduced} ticks remaining");

        world = Spawn(catalog, passive);
        runs.GrantUnlockFlag(Op(), "jobquest." + Gate);
        var learned = runs.RefreshOriginalKit(Op()).Run!;
        Check(learned.PermanentLevelAtEntry == 60 && learned.Abilities.ContainsKey(Blitz), "Same-level action missing.");
        world.SyncLoadout("p", learned);
        Check(world.RequestAbility("p", Blitz, "dummy").Reason != "ability-not-acquired", "Manual route still locked.");
        Kick(world, 1);
        Auto(catalog, learned, true);
        var rejected = Spawn(catalog, passive);
        var invalid = runs.RefreshOriginalKit(Op()).Run!;
        invalid.PermanentLevelAtEntry++;
        invalid.Abilities[Balance] = 0;
        try { rejected.SyncLoadout("p", invalid); throw new InvalidDataException("Accepted invalid rank."); }
        catch (ArgumentException) { }
        Check(rejected.ActorRunLevel("p", "MNK") == 60, "Rejected update leaked a level.");
        passive.AbilityQuestsAtEntry.Add(Gate);
        Kick(rejected, 0);
        Console.WriteLine("PASS rejected snapshot and detached field state");

        runs.EndFieldRun(Op(), learned.Id);
        var synced = Enter(cap: 59);
        Check(synced.PermanentLevelAtEntry == 59 && !synced.Abilities.ContainsKey(Blitz), "Synced action unlocked.");
        Check(Kick(Spawn(catalog, synced), 0) > reduced, "Synced passive still granted.");
        Auto(catalog, synced, false);
        var refreshed = runs.RefreshOriginalKit(Op()).Run!;
        Check(refreshed.PermanentLevelAtEntry == 59 && !refreshed.Abilities.ContainsKey(Blitz), "Refresh bypassed level cap.");
        runs.EndFieldRun(Op(), synced.Id);
        Check(Enter().Abilities.ContainsKey(Blitz), "Permanent unlock lost after sync.");
        New(true);
        var ai = Enter(true);
        Check(ai.Abilities.ContainsKey(Blitz) && ai.AbilityQuestsAtEntry.Contains(TraitOnly), "Companion gate exemption lost.");
        Kick(Spawn(catalog, ai), 1);
        Auto(catalog, ai, true);
        runs.EndFieldRun(Op(true), ai.Id);
        var lowAi = Enter(true, 59);
        Check(!lowAi.Abilities.ContainsKey(Blitz), "Companion bypassed sync.");
        Kick(Spawn(catalog, lowAi), 0);
        Console.WriteLine("PASS companion quest exemption, level sync and re-entry");
        Environment.SetEnvironmentVariable("OF_E28_KIT_WAR", "1");
        Environment.SetEnvironmentVariable("OF_E28_BLM_KIT", "1");
        Environment.SetEnvironmentVariable("OF_E28_WHM_KIT", "1");
        var extended = JobData.LoadManifest(jobs);
        Check(E28BlmKit.Apply(extended, jobs) && E28WhmKit.Apply(extended, jobs), "Combined host overlays failed.");
        UpgradeChains(extended, scratch);
        HighLevels(baseline, scratch, "baseline");
        HighLevels(extended, scratch, "overlay");
    }
}
