using System.Text;
using System.Text.Json;
using Reimagined.Combat;
using Reimagined.Runs;

/// <summary>
/// Golden event traces: seeded scripted fights for every existing build at several permanent levels, solo and party,
/// stationary and moving, boss and pack. Used to prove that an engine refactor keeps behaviour identical (byte diff).
/// Only the public CombatWorld API is used so the same file runs against the pre-refactor engine.
/// </summary>
static class Golden
{
    public static readonly string[] LegacyFiles = ["blackmage-v31.json", "conjurer-starter.json", "marauder-starter.json",
        "archer-starter.json", "job-promotions.json", "job-quests.json"];

    public static SkillCatalog LoadLegacy(string dataDir) => SkillCatalog.Load(Path.Combine(dataDir, LegacyFiles[0]),
        LegacyFiles.Skip(1).Select(name => Path.Combine(dataDir, name)).ToArray());

    public static RunState FullKit(SkillCatalog catalog, string jobId, string buildId, int level, bool passives, string id)
    {
        var job = catalog.Job(jobId);
        var run = new RunState { Id = "golden-" + id, CharacterId = "golden-" + id, JobId = jobId, BuildId = buildId,
            PermanentLevelAtEntry = level, AbilityQuestsAtEntry = catalog.Abilities.Select(a => a.RequiredQuestId).Where(q => q > 0).ToHashSet() };
        bool Legal(AbilityDefinition a) => a.MinPermanentLevel <= level && job.CanUseClassSkill(a) &&
            (job.AllowedSkillIds.Contains(a.Id) || job.CoreAbilityIds.Contains(a.Id) || job.RequiredRoleAbilityIds.Contains(a.Id)) &&
            a.Category != AbilityCategory.Limit && (passives || !a.UsesPassiveSlot);
        var legal = catalog.Abilities.Where(Legal).ToList();
        foreach (var family in legal.Where(a => a.UsesActiveSlot).GroupBy(a => a.Family))
            run.Abilities[family.OrderByDescending(a => a.Rank).First().Id] = 1;
        foreach (var a in legal.Where(a => !a.UsesActiveSlot)) run.Abilities[a.Id] = 1;
        foreach (var start in catalog.Build(buildId).StartingAbilityIds)
            if (Legal(catalog.Ability(start)) && !run.Abilities.Keys.Any(k => catalog.Ability(k).Family == catalog.Ability(start).Family))
                run.Abilities[start] = 1;
        return run;
    }

    internal static EncounterDefinition Boss(bool attacks) => new("golden-boss", "Golden boss",
        [new EnemyDefinition("boss", "Golden boss", new CombatPoint(0, 10), 2_000_000, true, 100,
            Attacks: attacks ? [new EnemyAttackDefinition("slam", "circle", 2, 4, Damage: 90, RecoverySeconds: 3),
                new EnemyAttackDefinition("bolt", "single", 2, 2, Damage: 120, RecoverySeconds: 3, DamageKind: "magical")] : [])]);
    internal static EncounterDefinition Pack(bool attacks) => new("golden-pack", "Golden pack",
        Enumerable.Range(0, 4).Select(i => new EnemyDefinition("mob-" + i, "Golden mob", new CombatPoint(1.2 * i - 1.8, 9 + (i % 2)),
            9000, false, 30, Attacks: attacks ? [new EnemyAttackDefinition("bite", "single", 1.5, 2, Damage: 40, RecoverySeconds: 2.5)] : [],
            PursuitSpeed: attacks ? 1.5 : 0, MeleeReach: 1.15)).ToArray());

    static readonly int[] Levels = [1, 6, 15, 30, 45, 50, 60, 72, 80, 90, 100];

    public static int Run(string dataDir, string output)
    {
        var catalog = LoadLegacy(dataDir);
        var text = new StringBuilder();
        var scenarios = 0;
        text.Append("# supported ").Append(string.Join(',', CombatCapabilities.SupportedAbilityIds(catalog).OrderBy(x => x, StringComparer.Ordinal))).Append("\n");
        foreach (var build in catalog.Builds.OrderBy(b => b.Id, StringComparer.Ordinal))
        foreach (var jobId in build.JobIds)
        {
            var job = catalog.Job(jobId);
            foreach (var level in Levels.Where(l => l >= job.PromotionLevel))
            foreach (var passives in new[] { false, true })
            foreach (var shape in new[] { "boss", "pack", "boss-attacks", "pack-moving", "party" })
            {
                if (passives && shape is "pack-moving" or "party") continue;
                var name = $"{build.Id}/{jobId}/L{level}/{(passives ? "passives" : "bare")}/{shape}";
                var world = new CombatWorld(catalog, shape.StartsWith("boss") ? Boss(shape == "boss-attacks") : Pack(shape != "pack"));
                var run = FullKit(catalog, jobId, build.Id, level, passives, "main");
                world.AddActor("main", run, new CombatPoint(0, 0), autoPilot: shape is "boss-attacks" or "party");
                if (shape == "party")
                {
                    foreach (var (actor, partyJob, partyBuild, x) in new[] { ("tank", "WAR", "war.foundation", -2.0), ("healer", "WHM", "whm.foundation", 2.0) })
                        world.AddActor(actor, FullKit(catalog, partyJob, partyBuild, Math.Max(30, level), false, actor), new CombatPoint(x, -1), autoPilot: true);
                }
                var ticks = shape is "pack" or "pack-moving" ? 2400 : 3600;
                text.Append("# ").Append(name).Append('\n');
                long seen = 0;
                void Drain(CombatSnapshot snap)
                {
                    foreach (var e in snap.Events.Where(e => e.Sequence > seen))
                    {
                        seen = e.Sequence;
                        text.Append(e.Tick).Append(' ').Append(e.Kind).Append(' ').Append(e.ActorId).Append(' ').Append(e.TargetId)
                            .Append(' ').Append(e.AbilityId).Append(' ').Append(e.Amount).Append(' ').Append(e.Detail).Append('\n');
                    }
                }
                for (var tick = 0; tick < ticks; tick++)
                {
                    if (shape == "pack-moving") world.SetMoveInput("main", tick / 300 % 2 == 0 ? 1 : -1, 0);
                    world.Advance();
                    if (tick % 60 == 59) Drain(world.Snapshot());
                }
                var snapshot = world.Snapshot();
                Drain(snapshot);
                foreach (var a in snapshot.Actors)
                    text.Append("= ").Append(a.Id).Append(" hp=").Append(a.Health).Append(" mp=").Append(a.Mana).Append(" af=").Append(a.AstralFire)
                        .Append(" ui=").Append(a.UmbralIce).Append(" uh=").Append(a.UmbralHearts).Append(" pg=").Append(a.Polyglot)
                        .Append(" as=").Append(a.AstralSoul).Append(" px=").Append(a.Paradox).Append(" th=").Append(a.Thunderhead)
                        .Append(" fs=").Append(a.Firestarter).Append(" bar=").Append(a.Barrier).Append(" pos=")
                        .Append(a.Position.X.ToString("F3")).Append(',').Append(a.Position.Z.ToString("F3"))
                        .Append(" cds=").Append(string.Join(';', (a.AbilityCooldowns ?? new Dictionary<string, long>()).Select(p => p.Key + ":" + p.Value)))
                        .Append('\n');
                foreach (var e in snapshot.Enemies) text.Append("= ").Append(e.Id).Append(" hp=").Append(e.Health).Append('\n');
                scenarios++;
            }
        }
        File.WriteAllText(output, text.ToString());
        Console.WriteLine($"golden: {scenarios} scenarios, {text.Length} chars -> {output}");
        return 0;
    }
}
