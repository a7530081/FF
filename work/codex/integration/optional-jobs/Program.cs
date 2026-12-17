using System.Text.Json;
using Reimagined.Combat;
using Reimagined.Runs;

internal static partial class Checks
{
    private const string Selection = "DRK,MCH,AST,SGE-B,VPR-B,SAM,GNB,RPR,DNC,PCT";
    private static int assertions;
    private static void Check(bool ok, string label)
    {
        if (!ok) throw new InvalidDataException("Check failed: " + label);
        assertions++;
    }

    private static void Refuses<T>(Action action, string label) where T : Exception
    {
        try { action(); }
        catch (T) { assertions++; return; }
        throw new InvalidDataException("Expected refusal: " + label);
    }

    public static int Main(string[] args)
    {
        var prior = Environment.GetEnvironmentVariable(OptionalJobCatalog.Flag);
        try
        {
            var jobs = Path.Combine(args.Single(), "data", "jobs");
            SkillCatalog? Selected(string? codes, string directory)
            {
                Environment.SetEnvironmentVariable(OptionalJobCatalog.Flag, codes);
                return OptionalJobCatalog.Load(directory);
            }
            foreach (var off in new string?[] { null, "", " ", "0" })
                Check(Selected(off, "missing-root") is null, "off skips all file reads");
            foreach (var bad in new[] { "*", "1", "DRK,DRK", "BLU", "WHM", "DRK,", "../MCH", "DRK,unknown", "RDM", "VPR,VPR-B", "SGE,SGE-B" })
                Refuses<InvalidDataException>(() => Selected(bad, jobs), "invalid selection " + bad);
            Refuses<IOException>(() => Selected("MCH", Path.Combine(jobs, "nonexistent")), "missing root");
            var main = JobData.LoadManifest(jobs);
            var before = JsonSerializer.Serialize(main);
            var selectors = Selection.Split(',');
            var codes = selectors.Select(s => s.Split('-')[0]).ToArray();
            foreach (var selector in selectors.Concat(new[] { "VPR", "SGE" }))
            {
                var code = selector.Split('-')[0];
                var single = Selected(selector, jobs)!;
                Check(single.Jobs.Count == 1 && single.Job(code).Id == code, "isolated selection " + code);
                Check(OptionalJobCatalog.Source(single, code) != null && OptionalJobCatalog.Source(main, code) is null, "source isolation");
                Check(!main.Jobs.Any(j => j.Id == code), "no registration " + code);
            }
            var catalog = Selected(Selection, jobs)!;
            var reload = JobData.LoadManifest(jobs);
            Check(before == JsonSerializer.Serialize(main) && before == JsonSerializer.Serialize(reload), "manifest unchanged with flag enabled");
            Check(catalog.Jobs.Count == codes.Length && catalog.Kits.Count == codes.Length, "complete selection");
            Check(catalog.JobQuests.Count + catalog.JobQuestIndex.Count + catalog.NativeItems.Count + catalog.QuestRewards.Count == 0,
                "no quest, item or reward registrations");
            Check(!OptionalJobCatalog.Known(new JobDefinition { Id = "DRK" }, "shieldBreakStatus"), "unmarked job denied");
            Check(!OptionalJobCatalog.TryGameplayKey(new AbilityDefinition { Id = "drk.tbn", JobIds = ["DRK"] }, "shieldBreakStatus", out _),
                "untagged ability denied");
            Check(!OptionalJobCatalog.TryGameplayKey(catalog.Ability("drk.tbn"), "detonates", out _), "foreign handler denied");
            Check(!OptionalJobCatalog.Known(catalog.Job("MCH"), "invented"), "unknown handler denied");
            Console.WriteLine("Missing behaviour: " + string.Join(",",catalog.Abilities.Where(a => !CombatCapabilities.Supports(a)).Select(a=>a.Id)));
            Check(catalog.Abilities.Where(a => !CombatCapabilities.Supports(a)).Select(a => a.Id).ToHashSet().SetEquals(
                ["ast.earthly_star", "sam.iaijutsu", "sam.tsubame_gaeshi", "rpr.regress"]), "incomplete behaviours remain blocked");
            foreach (var code in codes) VerifyJob(catalog, code);
            Specific(catalog);
            NewJobs(catalog);
            DancerAndCanvas(catalog);
            Sage(catalog);
            Console.WriteLine($"PASS {assertions} assertions. {main.Jobs.Count} normal jobs unchanged. {catalog.Jobs.Count} isolated jobs, {catalog.Abilities.Count} rows, {catalog.Abilities.Count(a=>a.RequiredQuestId>0)} action locks.");
            return 0;
        }
        catch (Exception ex) { Console.Error.WriteLine(ex); return 1; }
        finally { Environment.SetEnvironmentVariable(OptionalJobCatalog.Flag, prior); }
    }

    private static void VerifyJob(SkillCatalog catalog, string id)
    {
        var source = OptionalJobCatalog.Source(catalog, id)!;
        var job = catalog.Job(id);
        Check(source.RequiredLevel >= source.StartingLevel && job.RequiredUnlocks.SequenceEqual(new[] { $"jobquest.{source.QuestId}" }),
            id + " qualification");
        if (id is "DRK" or "MCH" or "AST") Check(source is { RequiredLevel: 50, StartingLevel: 30 }, "separate acquisition and start levels");
        var kit = catalog.Kits[id];
        Check(kit.Generated != null && kit.Strategy != null && kit.Curated != null && kit.Spec != null && job.DraftPoolIds is { Count: > 0 }, id + " engine data");
        var abilities = catalog.Abilities.Where(a => a.JobIds.Contains(id)).ToArray();
        foreach (var ability in abilities)
            Check(kit.Generated!.Actions[ability.SourceActionIds.Single()].UnlockLink == ability.RequiredQuestId, id + " gate " + ability.Id);
        var run = Actor(catalog, id, 100);
        var world = World(catalog, run);
        var foreign = catalog.Abilities.First(a => !a.JobIds.Contains(id));
        run.Abilities[foreign.Id] = 1;
        Refuses<ArgumentException>(()=> world.SyncLoadout("self", run), id + " wrong job");
        run.Abilities.Remove(foreign.Id);
        foreach (var a in abilities.Where(a => a.RequiredQuestId != 0))
        {
            run.AbilityQuestsAtEntry.Remove(a.RequiredQuestId);
            Refuses<ArgumentException>(() => world.SyncLoadout("self", run), id + " missing required quest " + a.Id);
            run.AbilityQuestsAtEntry.Add(a.RequiredQuestId);
        }
        var low = Actor(catalog, id, source.StartingLevel);
        var lowWorld = World(catalog, low);
        var high = abilities.First(a => a.MinPermanentLevel > low.PermanentLevelAtEntry);
        low.Abilities[high.Id] = 1;
        Refuses<ArgumentException>(() => lowWorld.SyncLoadout("self", low), id + " level gate");
        Check(!lowWorld.RequestAbility("self", high.Id, "dummy").Accepted, id + " refused loadout not published");
        foreach (var level in new[] {source.StartingLevel, 100})
        {
            var sim = World(catalog, Actor(catalog, id, level), true);
            sim.Advance(CombatWorld.TicksPerSecond * 15);
            var state = sim.Snapshot();
            Check(state.Enemies.Single().Health < state.Enemies.Single().MaxHealth, id + " dummy damage " + level);
            var actor = state.Actors.Single();
            Check(actor.Health>0 && actor.Mana>=0 && actor.Mana<=actor.MaxMana, id + " resources " + level);
            foreach (var gauge in actor.Resources!.Values)
                Check(gauge.Value>=0 && (gauge.Maximum<=0 || gauge.Value<=gauge.Maximum), id + " gauge range");
        }
        Console.WriteLine($"{id} {abilities.Length} abilities, {abilities.Count(a=>a.RequiredQuestId>0)} locked, Lv{source.RequiredLevel} qualification, Lv{source.StartingLevel}/100 simulated.");
    }

    // Synthetic actors only. No service, player, save, client, host, database, credentials or network.
    private static RunState Actor(SkillCatalog catalog, string id, int level)
    {
        var run = new RunState { Id = "fixture-" + id, JobId = id, PermanentLevelAtEntry = level,
            BuildId = catalog.Builds.Single(b => b.JobIds.Contains(id)).Id, OriginalKit = true, AutoLimitBreak = false };
        foreach (var a in catalog.Abilities.Where(a => a.JobIds.Contains(id) && a.MinPermanentLevel <= level))
        {
            run.Abilities.Add(a.Id, 1);
            if (a.RequiredQuestId > 0) run.AbilityQuestsAtEntry.Add(a.RequiredQuestId);
        }
        return run;
    }

    private static CombatWorld World(SkillCatalog catalog, RunState run, bool auto = false)
    {
        var encounter = new EncounterDefinition("probe", "Probe", [new EnemyDefinition("dummy", "Dummy", new CombatPoint(0, 2), 5_000_000, true, 100, Attacks: [])]);
        var world = new CombatWorld(catalog, encounter, rules: new CombatRules(SpecRotations: true));
        world.AddActor("self", run, new CombatPoint(0, 0));
        world.SetAutoCast("self", auto);
        Check(world.SetTarget("self", "dummy").Accepted, run.JobId + " selected target");
        return world;
    }

    private static ActorSnapshot Me(CombatWorld world) => world.Snapshot().Actors.Single();
    private static int Gauge(CombatWorld world, string id) => Me(world).Resources?.GetValueOrDefault(id)?.Value ?? 0;
    private static int Stacks(CombatWorld world, string id) => Me(world).EffectStatuses?.Where(s=>s.Id==id).Sum(s=>s.Stacks) ?? 0;

    private static void Command(CombatWorld world, string name, bool success, string target = "dummy", int ticks = 60)
    {
        var result = world.RequestAbility("self", name, target);
        Check(result.Accepted == success, $"{name} expected {success}, got {result.Reason}");
        world.Advance(ticks);
    }

    private static void Specific(SkillCatalog catalog)
    {
        var dark = World(catalog, Actor(catalog, "DRK", 100));
        Command(dark, "drk.bloodspiller", false);
        Command(dark, "drk.delirium", true, "self");
        Check(Stacks(dark, "delirium") == 3, "DRK stack start");
        Command(dark, "drk.bloodspiller", true);
        Check(Stacks(dark, "delirium") == 2 && Gauge(dark, "bloodGauge") == 10, "DRK waiver spends one stack and grants gauge");
        var mch = World(catalog, Actor(catalog, "MCH", 100));
        Command(mch, "mch.hypercharge", false);
        Command(mch, "mch.heated_split_shot", true);
        Command(mch, "mch.barrel_stabilizer", true, "self");
        var heat = Gauge(mch, "heat");
        Command(mch, "mch.hypercharge", true, "self");
        Check(Gauge(mch, "heat") == heat && Stacks(mch, "hypercharged") == 0 && Stacks(mch, "overheated") == 5, "MCH free hypercharge once");
        Command(mch, "mch.blazing_shot", true);
        Check(Stacks(mch, "overheated") == 4, "MCH overheated spend");
        var wildfire = World(catalog, Actor(catalog, "MCH", 100));
        Command(wildfire, "mch.wildfire", true);
        Command(wildfire, "mch.heated_split_shot", true);
        var health = wildfire.Snapshot().Enemies.Single().Health;
        Command(wildfire, "mch.detonator", true);
        Check(wildfire.Snapshot().Enemies.Single().Health < health, "MCH counted hit detonates");
        Command(wildfire, "mch.detonator", false);
        var reborn = World(catalog, Actor(catalog, "MCH", 100));
        Command(reborn, "mch.wildfire", true);
        Command(reborn, "mch.heated_split_shot", true);
        reborn.SpawnEncounter(new EncounterDefinition("again", "Again", [new EnemyDefinition("dummy", "Dummy", new CombatPoint(0, 2), 100_000, true, 100, Attacks: [])]));
        reborn.Advance(12 * CombatWorld.TicksPerSecond);
        Check(reborn.Snapshot().Enemies.Single().Health == 100_000, "MCH cannot transfer deferred damage across encounter ids");
        var ast = World(catalog, Actor(catalog, "AST", 100));
        Command(ast, "ast.earthly_star", false);
        Command(ast, "ast.umbral_draw", false);
        Command(ast, "ast.astral_draw", true, "self");
        Check(Gauge(ast, "balance") == 1 && Gauge(ast, "umbralDraw") == 1, "AST first hand");
        Command(ast, "ast.the_balance", true, "self");
        Check(Gauge(ast, "balance") == 0, "AST play one");
        ast.Advance(55 * CombatWorld.TicksPerSecond);
        Command(ast, "ast.astral_draw", false, "self");
        Command(ast, "ast.umbral_draw", true, "self");
        Check(Gauge(ast, "arrow") == 0 && Gauge(ast, "spear") == 1 && Gauge(ast, "umbralDraw") == 0, "AST replace unused cards");
    }

    private static void NewJobs(SkillCatalog catalog)
    {
        foreach (var level in new[] { 52, 62 })
        {
            var sam = World(catalog, Actor(catalog, "SAM", level));
            Command(sam, "sam.hakaze", true, ticks: 200);
            Check(Gauge(sam, "kenki") == (level == 52 ? 0 : 5), "SAM kenki level boundary");
            Command(sam, "sam.yukikaze", true, ticks: 200);
            Check(Gauge(sam, "kenki") == (level == 52 ? 10 : 20) && Gauge(sam, "setsu") == 1 && Gauge(sam, "sen") == 1, "SAM combo and sen");
        }
        var rpr = World(catalog, Actor(catalog, "RPR", 70));
        foreach (var (skill, value) in new[] { ("rpr.slice", 10), ("rpr.waxing_slice", 20), ("rpr.infernal_slice", 30) })
        {
            Command(rpr, skill, true, ticks: 200);
            Check(Gauge(rpr, "soul") == value, "RPR soul " + skill);
        }
        var gated = catalog.Abilities.Where(a=>a.SourceActionIds.Contains(24394)).ToArray();
        Check(gated.Length==2 && gated.All(a=>a.RequiredQuestId==69614), "RPR both conditional branches retain quest lock");
        foreach (var level in new[] { 85, 94 })
        {
            var gnb = World(catalog, Actor(catalog, "GNB", level));
            Command(gnb, "gnb.bloodfest", true);
            Check(Gauge(gnb, "cartridge") == (level == 85 ? 2 : 3), "GNB max cartridges");
            Command(gnb, "gnb.burst_strike", true);
            Check(Gauge(gnb, "cartridge") == (level == 85 ? 1 : 2), "GNB cartridge use");
            Check(Stacks(gnb, "ready_to_blast") == (level == 85 ? 0 : 1), "GNB follow-up level gate");
            Command(gnb, "gnb.hypervelocity", level == 94);
            Check(Stacks(gnb, "ready_to_blast") == 0, "GNB follow-up consumed");
            Command(gnb, "gnb.superbolide", true, "self");
            Check(Me(gnb).Health * 2 == Me(gnb).MaxHealth, "GNB HP cap");
        }
        foreach (var level in new[] { 90, 96 })
        {
            var vpr = World(catalog, Actor(catalog, "VPR", level));
            Command(vpr, "vpr.hunters_sting", false);
            Command(vpr, "vpr.steel_fangs", true, ticks: 200);
            Command(vpr, "vpr.hunters_sting", true, ticks: 200);
            Command(vpr, "vpr.reawaken", false);
            Command(vpr, "vpr.serpents_ire", true);
            Check(Stacks(vpr, "vpr_ready_reawaken") == 1, "VPR status allows waiver");
            Command(vpr, "vpr.reawaken", true);
            Check(Stacks(vpr, "vpr_ready_reawaken") == 0 && Gauge(vpr, "vpr_tribute") == (level == 90 ? 4 : 5), "VPR spend and level cap");
        }
    }

    private static void DancerAndCanvas(SkillCatalog catalog)
    {
        var dnc = World(catalog, Actor(catalog, "DNC", 60));
        Command(dnc, "dnc.emboite", false);
        Command(dnc, "dnc.standard_step", true, "self", 10);
        var step = Me(dnc).SkillRecasts!["dnc.emboite"];
        Check(step.Shared && step.ReadyAt - step.StartedAt == 90 && step.ReadyAt == Me(dnc).NextCastAt, "DNC shared recast exposed");
        Command(dnc, "dnc.emboite", false, "self", 90);
        var mismatch = dnc.RequestAbility("self", "dnc.entrechat", "self");
        Check(!mismatch.Accepted && mismatch.Reason == "dance-step-mismatch" && Gauge(dnc, "dance_steps") == 0, "DNC wrong order is inert");
        Command(dnc, "dnc.emboite", true, "self", 90);
        Check(Gauge(dnc, "dance_steps") == 1, "DNC step 1");
        Command(dnc, "dnc.entrechat", true, "self", 90);
        Check(Gauge(dnc, "dance_steps") == 2, "DNC step 2");
        Command(dnc, "dnc.double_standard_finish", true);
        Check(Gauge(dnc, "dance_steps") == 0 && Stacks(dnc, "standard_finish") == 1, "DNC finish resets dance");
        var expired = World(catalog, Actor(catalog, "DNC", 100));
        Command(expired, "dnc.standard_step", true, "self", 100);
        Command(expired, "dnc.emboite", true, "self", 900);
        Check(Gauge(expired, "dance_steps") == 0, "DNC timeout does not leak steps");
        Command(expired, "dnc.entrechat", false, "self");
        var mover = World(catalog, Actor(catalog, "DNC", 100));
        Command(mover, "dnc.en_avant", false, "self", 0);
        mover.SetMoveInput("self", 1, 0);
        Command(mover, "dnc.en_avant", true, "self", 0);
        Check(Me(mover).Position.X == 10, "DNC supplied ten-metre dash");

        var pct = World(catalog, Actor(catalog, "PCT", 80));
        Command(pct, "pct.pom_motif", true, "self", 0);
        Check(Me(pct).SkillRecasts!["pct.pom_motif"] is { Shared: true, ReadyAt: 240 }, "PCT shared recast exposed");
        Check(Me(pct).Cast == null && Gauge(pct,"creatureCanvas") == 1 && Me(pct).NextCastAt == 240, "PCT instant motif, 4s shared recast");
        pct.Advance(240);
        Command(pct, "pct.pom_motif", false, "self");
        Command(pct, "pct.pom_muse", true);
        Check(Gauge(pct, "creatureCanvas") == 0 && Gauge(pct, "creatureNext") == 1, "PCT muse consumes canvas");
        Command(pct, "pct.pom_muse", false);
        var mobile = World(catalog, Actor(catalog, "PCT", 100));
        mobile.SetMoveInput("self", 0, 1);
        Command(mobile, "pct.smudge", true, "self", 0);
        Check(Me(mobile).Position.Z == 15 && Stacks(mobile, "smudge") == 1, "PCT movement and status");
    }

    private static void Sage(SkillCatalog catalog)
    {
        const string area = "sge.eukrasian_dyskrasia";
        foreach (var level in new[] { 82, 85, 100 })
            Check(catalog.TryLevelValue("SGE", area, "dotPotency", level, out var tick) && tick == 40, "SGE 37032 level table " + level);
        var test = new EncounterDefinition("dot", "DoT targets",
            [new EnemyDefinition("near", "Near", new CombatPoint(0, 2), 10000, Attacks: []),
             new EnemyDefinition("edge", "Edge", new CombatPoint(0, 5), 10000, Attacks: []),
             new EnemyDefinition("far", "Far", new CombatPoint(0, 6), 10000, Attacks: [])]);
        var dot = new CombatWorld(catalog, test);
        dot.AddActor("self", Actor(catalog, "SGE", 100), new CombatPoint(0, 0));
        dot.SetAutoCast("self", false);
        Command(dot, area, true, "self", 0);
        Check(Me(dot).Mana == Me(dot).MaxMana - 400 && Me(dot).NextCastAt == 240, "SGE spell cost and shared recast");
        dot.Advance(179);
        Check(dot.Snapshot().Enemies.All(e => e.Health == 10000), "SGE no opening direct hit");
        dot.Advance();
        Check(dot.Snapshot().Enemies.All(e => e.Health == (e.Id == "far" ? 10000 : 9960)), "SGE first tick and radius");
        dot.Advance(27 * CombatWorld.TicksPerSecond);
        Check(dot.Snapshot().Enemies.All(e => e.Health == (e.Id == "far" ? 10000 : 9600)), "SGE ten ticks in thirty seconds");

        var incoming = new EncounterDefinition("barrier", "Barrier",
            [new EnemyDefinition("dummy", "Enemy", new CombatPoint(0, 2), 100_000, Attacks:
                [new EnemyAttackDefinition("hit", Shape: "single", TelegraphSeconds: 0.5, Damage: 200, RecoverySeconds: 1.0)])]);
        var shield = new CombatWorld(catalog, incoming);
        shield.AddActor("self", Actor(catalog, "SGE", 100), new CombatPoint(0, 0));
        shield.AddActor("ally", Actor(catalog, "GNB", 94), new CombatPoint(0, 1));
        shield.SetAutoCast("self", false);
        shield.SetAutoCast("ally", false);
        Check(shield.RequestAbility("ally", "gnb.keen_edge", "dummy").Accepted, "ally draws threat");
        Command(shield, "sge.eukrasian_diagnosis", true, "ally", 0);
        ActorSnapshot Party(string id) => shield.Snapshot().Actors.Single(a => a.Id == id);
        int Sting() => Party("self").Resources!.GetValueOrDefault("addersting")?.Value ?? 0;
        var initial = Party("ally").Barrier;
        Check(initial > 200 && Sting() == 0, "SGE shield applied to teammate");
        for (var n = 0; n < 900 && Party("ally").Barrier == initial; n++) shield.Advance();
        Check(Party("ally").Barrier > 0 && Party("ally").Barrier < initial && Sting() == 0, "SGE no reward on partial absorption");
        for (var n = 0; n < 500 && Party("ally").Barrier > 0; n++) shield.Advance();
        Check(Party("ally").Barrier == 0 && Sting() == 1, "SGE caster earns one after full break");
        shield.Advance(240);
        Check(Sting() == 1, "SGE no repeat reward");
        Command(shield, "sge.toxikon_ii", true);
        Check(Sting() == 0, "SGE sting consumed");
    }
}
