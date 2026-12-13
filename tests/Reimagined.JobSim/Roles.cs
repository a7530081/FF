using System.Text;
using System.Text.Json;
using Reimagined.Combat;
using Reimagined.Runs;

/// <summary>
/// Healer, tank and outline-class rotation goldens (docs/auto-rotation-design.md plan steps 8 and 9, models healer-v1,
/// tank-v1, outline-v1 in src/Reimagined.Combat/RoleRotation.cs). Loop scenarios run the real kit against a stationary
/// training boss (actor placed in melee reach) or a 4-mob pack; party scenarios put a tank, a THM and the healer against a
/// boss with a tank buster, a poisoning raidwide and a flagged-interruptible cast, and down the THM once.
/// Assertions: no cancelled cast, no gauge overcap for a gauge the actor can spend, no idle GCD in loop scenarios, no DoT
/// refreshed with more than 3 s left, area actions at the pack breakpoint, and in party scenarios: the THM is raised (instant
/// after Swiftcast when owned), Esuna removes the poison, interrupts hit only the flagged cast, nobody else dies.
/// Engineering evidence only: nothing here is client or human-play evidence.
/// </summary>
static class Roles
{
    const long IdleGapTicks = 45;

    sealed record Scenario(string Name, string Job, int Level, string Shape, string? TankJob = null, int TankLevel = 0);

    static readonly Scenario[] Scenarios =
    [
        new("MRD L1 dummy", "MRD", 1, "dummy"), new("MRD L15 dummy", "MRD", 15, "dummy"), new("MRD L15 pack", "MRD", 15, "pack"),
        new("MRD L30 dummy", "MRD", 30, "dummy"), new("MRD L30 pack", "MRD", 30, "pack"),
        new("WAR L35 dummy", "WAR", 35, "dummy"), new("WAR L50 dummy", "WAR", 50, "dummy"), new("WAR L50 pack", "WAR", 50, "pack"),
        new("GLA L1 dummy", "GLA", 1, "dummy"), new("GLA L15 pack", "GLA", 15, "pack"), new("GLA L30 dummy", "GLA", 30, "dummy"),
        new("PLD L50 dummy", "PLD", 50, "dummy"), new("PLD L50 pack", "PLD", 50, "pack"),
        new("ARC L1 dummy", "ARC", 1, "dummy"), new("ARC L15 dummy", "ARC", 15, "dummy"), new("ARC L30 dummy", "ARC", 30, "dummy"),
        new("ARC L30 pack", "ARC", 30, "pack"), new("ARC L50 dummy", "ARC", 50, "dummy"),
        new("CNJ L1 dummy", "CNJ", 1, "dummy"), new("CNJ L30 dummy", "CNJ", 30, "dummy"), new("WHM L50 pack", "WHM", 50, "pack"),
        new("CNJ L12 party", "CNJ", 12, "party", "MRD", 15), new("CNJ L20 party", "CNJ", 20, "party", "MRD", 20),
        new("WHM L30 party", "WHM", 30, "party", "WAR", 30), new("WHM L50 party", "WHM", 50, "party", "WAR", 50),
        new("WHM L50 party PLD", "WHM", 50, "party", "PLD", 50),
    ];

    /// <summary>Starter-class and promoted-job scenarios (PGL/MNK, LNC/DRG, ROG/NIN, ACN/SMN/SCH): own golden, run by `starters`.</summary>
    static readonly Scenario[] StarterScenarios =
    [
        new("PGL L1 dummy", "PGL", 1, "dummy"), new("PGL L18 dummy", "PGL", 18, "dummy"), new("PGL L30 dummy", "PGL", 30, "dummy"),
        new("MNK L30 dummy", "MNK", 30, "dummy"), new("MNK L50 dummy", "MNK", 50, "dummy"), new("MNK L50 pack", "MNK", 50, "pack"),
        new("LNC L1 dummy", "LNC", 1, "dummy"), new("LNC L18 dummy", "LNC", 18, "dummy"), new("LNC L30 dummy", "LNC", 30, "dummy"),
        new("DRG L50 dummy", "DRG", 50, "dummy"), new("DRG L50 pack", "DRG", 50, "pack"),
        new("ROG L1 dummy", "ROG", 1, "dummy"), new("ROG L30 dummy", "ROG", 30, "dummy"), new("ROG L38 pack", "ROG", 38, "pack"),
        new("NIN L50 dummy", "NIN", 50, "dummy"), new("NIN L50 pack", "NIN", 50, "pack"),
        new("ACN L1 dummy", "ACN", 1, "dummy"), new("ACN L10 dummy", "ACN", 10, "dummy"), new("ACN L30 dummy", "ACN", 30, "dummy"), new("ACN L30 pack", "ACN", 30, "pack"),
        new("SMN L50 dummy", "SMN", 50, "dummy"), new("SMN L50 pack", "SMN", 50, "pack"),
        new("SCH L30 dummy", "SCH", 30, "dummy"), new("SCH L50 dummy", "SCH", 50, "dummy"),
        new("SCH L30 party", "SCH", 30, "party", "MRD", 30), new("SCH L50 party", "SCH", 50, "party", "WAR", 50),
        new("SCH L50 party PLD", "SCH", 50, "party", "PLD", 50),
    ];

    static RunState Kit(SkillCatalog catalog, string job, int level, string id) =>
        Golden.FullKit(catalog, job, catalog.Builds.First(b => b.JobIds.Contains(job)).Id, level, false, id);

    static EncounterDefinition PartyBoss() => new("roles-party", "Roles party",
        [new EnemyDefinition("boss", "Roles boss", new CombatPoint(0, 10), 400_000, true, 100, Attacks:
        [
            new EnemyAttackDefinition("buster", "single", 2.5, 1, Damage: 260, RecoverySeconds: 6),
            // Boss-centred 12 m: autopilot (Planning.ThinkMovement) steps out of any telegraph it stands in, so a 40 m
            // "raidwide" would make the healer walk out of spell range mid-cast. Everyone starts inside and is hit.
            new EnemyAttackDefinition("raidwide", "circle", 3, 12, Damage: 120, RecoverySeconds: 6, TargetsPlayerPosition: false, DamageKind: "magical",
                Poison: new PoisonEffectDefinition("venom", 20, 12, 3, Removable: true)),
            new EnemyAttackDefinition("slam", "circle", 3, 3, Damage: 120, RecoverySeconds: 5, Interruptible: false),
            new EnemyAttackDefinition("chant", "circle", 3, 3, Damage: 120, RecoverySeconds: 5, Interruptible: true),
        ])]);

    public static int Run(string project, bool update, bool starters = false)
    {
        var catalog = JobData.LoadManifest(Path.Combine(project, "data/jobs"));
        var scenarios = starters ? StarterScenarios : Scenarios;
        var golden = new StringBuilder("# Healer/tank/outline rotation golden (JobSim roles). tick actor ability(TC id) rule; \"+\" = off-GCD/utility\n");
        var failures = new List<string>();
        foreach (var s in scenarios)
        {
            void Fail(string message) => failures.Add(s.Name + ": " + message);
            var world = new CombatWorld(catalog, s.Shape == "pack" ? Golden.Pack(false) : s.Shape == "party" ? PartyBoss() : Golden.Boss(false));
            var main = s.Shape == "party" ? "healer" : "sim";
            if (s.Shape == "party")
            {
                world.AddActor("tank", Kit(catalog, s.TankJob!, s.TankLevel, "tank"), new CombatPoint(0, 7.5), autoPilot: true);
                world.AddActor("dps", Kit(catalog, "THM", 30, "dps"), new CombatPoint(-2, 0), autoPilot: true);
                world.AddActor("healer", Kit(catalog, s.Job, s.Level, "healer"), new CombatPoint(2, 0), autoPilot: true);
            }
            // Tanks in melee reach of the boss (0,10) or the pack; healers inside Holy's 8 m caster-centred radius for the pack
            // (the healer-v1 model does not walk in for Holy; see docs/auto-rotation-design.md); ranged stand back.
            else world.AddActor("sim", Kit(catalog, s.Job, s.Level, "sim"), new CombatPoint(0, catalog.Job(s.Job).PartyRole switch
                { "tank" => 7.5, "healer" when s.Shape == "pack" => 4, _ => IsMelee(catalog, s.Job, s.Level) ? 7.5 : 0 }), autoPilot: false);
            golden.Append("## ").Append(s.Name).Append('\n');
            // 120 s loops (as JobSim simulate) so gauges reach their cap and an unspent gauge shows as overcap.
            var seconds = s.Shape == "party" ? 90 : 120;
            long seen = 0, maxGap = 0;
            int gcds = 0, area = 0;
            var rules = new Dictionary<(long, string), string>();
            var dotExpiry = new Dictionary<string, long>();
            var events = new List<CombatEvent>();
            var mana = new Dictionary<long, string>();
            for (var tick = 0; tick < seconds * CombatWorld.TicksPerSecond; tick++)
            {
                if (s.Shape == "party" && tick == 20 * CombatWorld.TicksPerSecond) world.DownActorForCheck("dps");
                world.Advance();
                var now = world.Snapshot();
                var me = now.Actors.Single(a => a.Id == main);
                mana[now.Tick] = $"mp {me.Mana} pos {me.Position.X:F1},{me.Position.Z:F1}";                foreach (var e in now.Events.Where(e => e.Sequence > seen))
                {
                    seen = e.Sequence;
                    events.Add(e);
                    if (e.Kind == "strategy-rule" && e.AbilityId is { } rid) rules[(e.Tick, e.ActorId + "/" + rid)] = e.Detail;
                }
            }
            foreach (var e in events)
            {
                var actorShown = s.Shape == "party" ? e.ActorId is "healer" or "tank" : e.ActorId == "sim";
                if (e.Kind == "cast-cancelled" && actorShown) Fail($"tick {e.Tick} {e.ActorId} {e.AbilityId} cancelled: {e.Detail} ({mana.GetValueOrDefault(e.Tick - 1)} -> {mana.GetValueOrDefault(e.Tick)})");
                if (e.Kind == "resource-overcapped" && actorShown && e.AbilityId is { } gauge &&
                    SpendsGauge(catalog, e.ActorId == "tank" ? s.TankJob! : s.Job, e.ActorId == "tank" ? s.TankLevel : s.Level, gauge))
                    Fail($"tick {e.Tick} {e.ActorId} overcapped {gauge} by {e.Amount}");
                if (!actorShown || e.AbilityId is null || e.Kind is not ("cast-started" or "utility-used")) continue;
                var ability = catalog.Ability(e.AbilityId);
                var gcd = e.Kind == "cast-started" && !Flag(ability, "ogcd") && Number(ability, "arrowChargeGroup") == 0;
                var rule = rules.GetValueOrDefault((e.Tick, e.ActorId + "/" + e.AbilityId), "");
                golden.Append(e.Tick).Append(' ').Append(e.ActorId).Append(gcd ? " " : " + ").Append(e.AbilityId).Append('(').Append(e.SourceActionId)
                    .Append(") ").Append(rule).Append('\n');
                if (e.ActorId != main || !gcd) continue;
                gcds++;
                if (Number(ability, "radiusMeters") > 0) area++;
                if (DotSeconds(ability) is var dot && dot > 0 && e.TargetId is { } target)
                {
                    // Instant casts: start == landing, so the 3 s window (+1 tick) is measured from the cast start.
                    var key = target + "/" + e.AbilityId;
                    if (dotExpiry.TryGetValue(key, out var expires) && expires - e.Tick > 3 * CombatWorld.TicksPerSecond + 1)
                        Fail($"tick {e.Tick} {e.AbilityId} refreshed with {(expires - e.Tick) / (double)CombatWorld.TicksPerSecond:F2} s left");
                    dotExpiry[key] = e.Tick + (long)(dot * CombatWorld.TicksPerSecond);
                }
            }
            if (s.Shape != "party")
            {
                // Idle: ticks beyond the 2.5 s recast between consecutive GCD starts of the main actor.
                var starts = events.Where(e => e.ActorId == main && e.Kind == "cast-started" && e.AbilityId is { } id && !Flag(catalog.Ability(id), "ogcd") &&
                    Number(catalog.Ability(id), "arrowChargeGroup") == 0).Select(e => e.Tick).ToArray();
                foreach (var (a, b) in starts.Zip(starts.Skip(1))) maxGap = Math.Max(maxGap, b - a - 150);
                if (maxGap > IdleGapTicks) Fail($"idle GCD: {maxGap} ticks beyond the 2.5 s recast between two GCDs");
                if (gcds < seconds / 3) Fail($"only {gcds} GCDs in {seconds} s");
            }
            if (s.Shape == "pack" && AreaOwned(catalog, s.Job, s.Level) && area * 2 < gcds)
                Fail($"only {area} of {gcds} GCDs hit the 4-mob pack with an area action");
            if (s.Shape == "party")
            {
                var downs = events.Where(e => e.Kind == "actor-downed").ToArray();
                if (downs.Any(e => e.ActorId != "dps")) Fail("someone other than the scripted THM died: " + string.Join(",", downs.Select(e => e.ActorId + "@" + e.Tick)));
                var raised = events.FirstOrDefault(e => e.Kind == "raised" && e.TargetId == "dps");
                var ownsRaise = Kit(catalog, s.Job, s.Level, "x").Abilities.Keys.Any(id => Flag(catalog.Ability(id), "raise"));
                if (ownsRaise && raised is null) Fail("the downed THM was never raised");
                var swift = events.FirstOrDefault(e => e.ActorId == "healer" && e.Kind == "utility-used" && e.AbilityId == "healer.swiftcast");
                if (raised is not null && swift is not null && swift.Tick < raised.Tick)
                {
                    var next = events.First(e => e.ActorId == "healer" && e.Kind == "cast-started" && e.Tick > swift.Tick && !Flag(catalog.Ability(e.AbilityId!), "ogcd"));
                    if (!Flag(catalog.Ability(next.AbilityId!), "raise") || next.Tick != raised.Tick)
                        Fail($"the GCD after Swiftcast ({swift.Tick}) was {next.AbilityId} at {next.Tick}, not an instant raise");
                }
                if (Kit(catalog, s.Job, s.Level, "x").Abilities.Keys.Any(id => Flag(catalog.Ability(id), "cleanseOrWard")) && !events.Any(e => e.Kind == "status-cleansed" && e.ActorId == "healer"))
                    Fail("Esuna never removed the poison");
                foreach (var cut in events.Where(e => e.Kind == "utility-used" && e.AbilityId is { } id && Flag(catalog.Ability(id), "interrupt")))
                {
                    var cast = events.LastOrDefault(e => e.Kind == "enemy-telegraph" && e.Tick <= cut.Tick);
                    if (cast?.AbilityId != "chant") Fail($"interrupt at {cut.Tick} hit {cast?.AbilityId ?? "nothing"}, not the flagged cast");
                }
                golden.Append("= downs ").Append(string.Join(",", downs.Select(e => e.ActorId + "@" + e.Tick))).Append(" raised ").Append(raised?.Tick.ToString() ?? "-")
                    .Append(" healed ").Append(events.Where(e => e.Kind == "healed" && e.ActorId == "healer").Sum(e => e.Amount)).Append('\n');
            }
            golden.Append("= gcds ").Append(gcds).Append(" area ").Append(area).Append(" maxIdleGap ").Append(maxGap).Append('\n');
        }
        var text = golden.ToString().Replace("\r\n", "\n");
        var expectedPath = Path.Combine(project, starters ? "tests/Reimagined.JobSim/starters-golden.txt" : "tests/Reimagined.JobSim/roles-golden.txt");
        var evidence = Path.Combine(Environment.GetEnvironmentVariable("REIMAGINED_JOBSIM_OUTPUT") ?? project, starters ? "evidence/jobs/rotation-golden-starters.txt" : "evidence/jobs/rotation-golden-roles.txt");
        Directory.CreateDirectory(Path.GetDirectoryName(evidence)!);
        File.WriteAllText(evidence, text);
        if (update) File.WriteAllText(expectedPath, text);
        else if (!File.Exists(expectedPath)) failures.Add("no golden at " + expectedPath + " (run with --update)");
        else if (File.ReadAllText(expectedPath).Replace("\r\n", "\n") != text) failures.Add("golden differs from " + expectedPath + "; see " + evidence);
        if (starters) { failures.AddRange(Recruitment(catalog)); failures.AddRange(AutoRotationModels(project, catalog)); }
        foreach (var failure in failures) Console.WriteLine("FAIL " + failure);
        Console.WriteLine($"{(starters ? "starters" : "roles")}: {scenarios.Length} scenarios, {failures.Count} failures -> {evidence}");
        return failures.Count == 0 ? 0 : 1;
    }

    static bool IsMelee(SkillCatalog catalog, string job, int level) =>
        Kit(catalog, job, level, "x").Abilities.Keys.Select(catalog.Ability).Any(a => Number(a, "potency") > 0 && Number(a, "rangeMeters", 25) is > 0 and <= 3.5);

    /// <summary>
    /// Acceptance for item A is recruitability, which FullKit bypasses: the companion planner must hand the new classes (and their
    /// jobs after the promotion level) to damage slots at Lv15, 30 and 50, each with a build; a class without starter town and weapon
    /// is not a candidate (ROG has none in the TC ClassJob sheet) and is reported, not hidden.
    /// </summary>
    static IEnumerable<string> Recruitment(SkillCatalog catalog)
    {
        foreach (var cls in new[] { "PGL", "LNC", "ACN" })
        {
            var job = catalog.Job(cls);
            if (job.StartingTownId is null || job.StarterEquipmentId is null) yield return $"recruit: {cls} has no starter town/weapon";
        }
        foreach (var level in new[] { 15, 30, 50 })
        {
            var plans = CompanionPlanner.PlanRoles(catalog, "THM", level, Enumerable.Repeat("damage", 8));
            var played = plans.Select(p => p.JobId).ToArray();
            foreach (var (cls, advanced) in new[] { ("PGL", "MNK"), ("LNC", "DRG"), ("ACN", "SMN") })
            {
                var expect = level >= 30 ? advanced : cls;
                if (!played.Contains(expect)) yield return $"recruit: Lv{level} damage slots {string.Join(",", played)} do not include {expect}";
            }
            foreach (var plan in plans)
                if (!catalog.Builds.Any(b => b.Id == plan.BuildId && b.JobIds.Contains(plan.JobId))) yield return $"recruit: Lv{level} {plan.JobId} has no build {plan.BuildId}";
        }
    }

    /// <summary>Guard D: every job named in curated/auto-rotation-models.json still carries its autoRotation block with that model.</summary>
    static IEnumerable<string> AutoRotationModels(string project, SkillCatalog catalog)
    {
        var path = Path.Combine(project, "data/jobs/curated/auto-rotation-models.json");
        if (!File.Exists(path)) { yield return "auto-rotation-models.json is missing"; yield break; }
        using var models = JsonDocument.Parse(File.ReadAllText(path));
        foreach (var entry in models.RootElement.GetProperty("models").EnumerateObject())
        {
            var kitPath = Path.Combine(project, "data/jobs/curated", entry.Name.ToLowerInvariant() + ".kit.json");
            if (!File.Exists(kitPath)) { yield return $"autoRotation: {entry.Name} kit file missing"; continue; }
            using var kit = JsonDocument.Parse(File.ReadAllText(kitPath));
            var model = kit.RootElement.TryGetProperty("autoRotation", out var block) && block.TryGetProperty("model", out var m) ? m.GetString() : null;
            if (model != entry.Value.GetString()) yield return $"autoRotation: {entry.Name} kit has model {model ?? "(none)"}, expected {entry.Value.GetString()}";
        }
    }

    /// <summary>A gauge overcap only counts when the actor owns an action that spends that gauge.</summary>
    static bool SpendsGauge(SkillCatalog catalog, string job, int level, string gauge) =>
        Kit(catalog, job, level, "x").Abilities.Keys.Select(catalog.Ability).Any(a => a.Gameplay.ValueKind == JsonValueKind.Object &&
            a.Gameplay.TryGetProperty("gaugeCost", out var cost) && cost.ValueKind == JsonValueKind.Object && cost.TryGetProperty(gauge, out _));

    static bool AreaOwned(SkillCatalog catalog, string job, int level) =>
        Kit(catalog, job, level, "x").Abilities.Keys.Select(catalog.Ability).Any(a => Number(a, "radiusMeters") > 0 && Number(a, "potency") > 0 && !Flag(a, "ogcd"));

    static double DotSeconds(AbilityDefinition a) =>
        Number(a, "dotSeconds") is > 0 and var seconds ? seconds :
        a.Gameplay.ValueKind == JsonValueKind.Object && a.Gameplay.TryGetProperty("applyStatus", out var st) && st.ValueKind == JsonValueKind.Object &&
        st.TryGetProperty("dotPotency", out _) && st.TryGetProperty("target", out var t) && t.GetString() == "target" &&
        st.TryGetProperty("seconds", out var sec) && sec.ValueKind == JsonValueKind.Number ? sec.GetDouble() : 0;

    static double Number(AbilityDefinition a, string key, double fallback = 0) =>
        a.Gameplay.ValueKind == JsonValueKind.Object && a.Gameplay.TryGetProperty(key, out var v) && v.ValueKind == JsonValueKind.Number ? v.GetDouble() : fallback;
    static bool Flag(AbilityDefinition a, string key) =>
        a.Gameplay.ValueKind == JsonValueKind.Object && a.Gameplay.TryGetProperty(key, out var v) && v.ValueKind == JsonValueKind.True;
}
