using Reimagined.Combat;
using Reimagined.Runs;

// E27 lane rotation-ACN: headless engine checks of the ACN 巴術士 / SMN 召喚士 automatic rotation, Lv1-50, per level band
// (1-15, 16-30, 31-50). Engineering checks only: they run the rules engine against data/jobs, they say nothing about the client.
// Usage: dotnet run -- <project root containing data/jobs>   (needs patch 0002, the hooks, applied to that data/jobs)
var root = args.Length > 0 ? Path.GetFullPath(args[0]) : Path.GetFullPath(".");
var catalog = JobData.LoadManifest(Path.Combine(root, "data/jobs"));
var failures = new List<string>();
var passed = 0;
void Check(string name, Action body)
{
    try { body(); passed++; Console.WriteLine("PASS " + name); }
    catch (Exception e) { failures.Add(name + ": " + e.Message); Console.WriteLine("FAIL " + name + ": " + e.Message); }
}
void Require(bool condition, string message) { if (!condition) throw new InvalidOperationException(message); }

const int Tps = CombatWorld.TicksPerSecond;
string[] newIds = ["acn.summon_carbuncle", "acn.aethercharge", "acn.summon_ruby", "acn.ruby_ruin", "acn.summon_topaz", "acn.topaz_ruin",
    "acn.summon_emerald", "acn.emerald_ruin", "acn.ruby_outburst", "acn.topaz_outburst", "acn.emerald_outburst", "acn.physick",
    "acn.lucid_dreaming", "smn.summon_ifrit", "smn.summon_titan", "smn.summon_garuda"];
if (newIds.Any(id => !catalog.Abilities.Any(a => a.Id == id)))
{
    Console.WriteLine("FAIL hook: data/jobs/arcanist-rotation.json is not loaded (apply patch 0002: catalog-manifest.json + allowed lists).");
    return 1;
}

// The original kit for a level and a set of completed quests: the RunService.GrantOriginalKit rule (Active/Evolution with a TC row,
// PermanentlyEligible, replaced actions removed unless originalKeepsReplaced) plus the eligible role/core actions of the job.
RunState Kit(string jobId, int level, params int[] quests)
{
    var job = catalog.Job(jobId);
    var done = quests.ToHashSet();
    var run = new RunState { Id = $"acn-{jobId}-{level}", CharacterId = "acn-check", JobId = jobId,
        BuildId = catalog.Builds.First(b => b.JobIds.Contains(jobId)).Id, PermanentLevelAtEntry = level, AbilityQuestsAtEntry = done, OriginalKit = true };
    foreach (var a in catalog.Abilities.Where(a => a.Category is AbilityCategory.Active or AbilityCategory.Evolution && a.SourceActionIds.Count > 0 &&
                 RunService.PermanentlyEligible(job, level, done, a)))
        run.Abilities[a.Id] = 1;
    foreach (var a in catalog.Abilities.Where(a => a.Category == AbilityCategory.Evolution && run.Abilities.ContainsKey(a.Id)).ToArray())
        if (!(a.Gameplay.TryGetProperty("originalKeepsReplaced", out var keep) && keep.ValueKind == System.Text.Json.JsonValueKind.True))
            foreach (var replaced in a.Replaces) run.Abilities.Remove(replaced);
    foreach (var id in job.RequiredRoleAbilityIds.Concat(job.CoreAbilityIds))
        if (RunService.PermanentlyEligible(job, level, done, catalog.Ability(id))) run.Abilities[id] = 1;
    return run;
}

EncounterDefinition Targets(int count, bool boss = true, int damage = 0) => new("acn-check", "ACN rotation check",
    Enumerable.Range(0, count).Select(i => new EnemyDefinition(i == 0 ? "target" : "add" + i, "check target " + i, new CombatPoint(i * 1.5, 12),
        boss && i == 0 ? 5_000_000 : 3_000_000, boss && i == 0, 0,
        Attacks: damage > 0 ? [new EnemyAttackDefinition("hit", "single", 1, 2, Damage: damage, RecoverySeconds: 2, DamageKind: "magical")] : [])).ToArray());

// Runs one actor (plus a CNJ healer so the fight is a party fight, like the rotation checks of tests/Reimagined.Combat.Checks) and returns
// the actor's actions in order: cast-started (GCD and oGCD attacks/heals) and utility-used (instant non-attack actions).
List<(long Tick, string Id)> Run(string jobId, int level, int seconds, int[] quests, int enemies = 1, bool party = true, bool boss = true, int damage = 0)
{
    var world = new CombatWorld(catalog, Targets(enemies, boss, damage), rules: new CombatRules(SpecRotations: true));   // live default (OF_SPEC_ROTATION on)
    world.AddActor("acn", Kit(jobId, level, quests), new CombatPoint(0, 0));
    if (party) world.AddActor("healer", Kit("CNJ", Math.Min(level, 29)), new CombatPoint(2, 0));
    world.Advance(seconds * Tps);
    return world.Snapshot().Events.Where(e => e.ActorId == "acn" && e.Kind is "cast-started" or "utility-used" && e.AbilityId is not null)
        .Select(e => (e.Tick, e.AbilityId!)).ToList();
}
int Count(List<(long Tick, string Id)> seq, string id) => seq.Count(x => x.Id == id);
string Show(List<(long Tick, string Id)> seq, int n = 40) => string.Join(" ", seq.Take(n).Select(x => x.Id.Split('.')[1]));
void Never(List<(long Tick, string Id)> seq, string context, params string[] ids)
{
    foreach (var id in ids) Require(Count(seq, id) == 0, $"{context}: {id} used {Count(seq, id)}x but not owned / not allowed here. Seq: {Show(seq)}");
}
void AtLeast(List<(long Tick, string Id)> seq, string context, string id, int n)
{
    Require(Count(seq, id) >= n, $"{context}: {id} used {Count(seq, id)}x, expected >= {n}. Seq: {Show(seq)}");
}
void Spacing(List<(long Tick, string Id)> seq, string id, double recastSeconds)
{
    var ticks = seq.Where(x => x.Id == id).Select(x => x.Tick).ToArray();
    for (var i = 1; i < ticks.Length; i++)
        Require(ticks[i] - ticks[i - 1] >= (long)(recastSeconds * Tps) - 1, $"{id} reused after {(ticks[i] - ticks[i - 1]) / (double)Tps:0.00} s (TC recast {recastSeconds} s)");
}
// Gem phase: after a summon, the next GCDs of that element are its attuned forms, as many as the attunement stacks (2 fire, 4 earth/wind).
void Phase(List<(long Tick, string Id)> seq, string summon, string[] forms, int stacks)
{
    var gcds = seq.Where(x => x.Id != "acn.energy_drain" && x.Id != "acn.fester" && x.Id != "smn.painflare" && x.Id != "acn.lucid_dreaming").Select(x => x.Id).ToList();
    var at = gcds.IndexOf(summon);
    Require(at >= 0, $"{summon} not cast. Seq: {Show(seq)}");
    var next = gcds.Skip(at + 1).Take(stacks).ToArray();
    Require(next.Length == stacks && next.All(forms.Contains), $"after {summon} expected {stacks} x {string.Join("/", forms)}, got {string.Join(",", next)}");
}

string[] gemIds = ["acn.summon_carbuncle", "acn.aethercharge", "acn.summon_ruby", "acn.ruby_ruin"];

// ---------------- band Lv1-15 ----------------
Check("band1_15.catalog_loads_with_the_hooks", () =>
{
    Require(catalog.Job("ACN").AllowedSkillIds.Contains("acn.summon_ruby") && catalog.Job("SMN").AllowedSkillIds.Contains("smn.summon_ifrit"), "allowed lists");
    Require(catalog.Ability("acn.summon_topaz").RequiredQuestId == 66639, "黃寶石召喚 gate 66639 (TC Action 25803 UnlockLink)");
    Require(catalog.Ability("smn.summon_ifrit").RequiredQuestId == 66627 && catalog.Ability("smn.summon_titan").RequiredQuestId == 66628 &&
            catalog.Ability("smn.summon_garuda").RequiredQuestId == 66631, "Egi gates 66627/66628/66631");
});
Check("band1_15.tc_25798_25800_cast_cost_and_recast_boundaries", () =>
{
    const string summon = "acn.summon_carbuncle", charge = "acn.aethercharge", ruin = "acn.ruin";
    const int cast = 3 * Tps / 2, gcd = 5 * Tps / 2, personal = 60 * Tps;
    var world = new CombatWorld(catalog, Targets(1), rules: new CombatRules(SpecRotations: true));
    world.AddActor("acn", Kit("ACN", 10), new CombatPoint(0, 0));
    world.SetAutoCast("acn", false);
    ActorSnapshot Actor() => world.Snapshot().Actors.Single();
    void Use(string id, string target)
    {
        var result = world.RequestAbility("acn", id, target);
        Require(result.Accepted, $"{id} refused at {world.Tick}: {result.Reason}");
    }
    void Events(string id, int action, long start, long end)
    {
        var events = world.Snapshot().Events.Where(e => e.ActorId == "acn" && e.AbilityId == id).ToArray();
        Require(events.Single(e => e.Kind == "cast-started" && e.SourceActionId == action).Tick == start &&
                events.Single(e => e.Kind == "cast-completed" && e.SourceActionId == action).Tick == end &&
                !events.Any(e => e.Kind == "utility-used"), $"{action}: expected one cast, no extra utility");
    }

    int mana = Actor().Mana;
    Use(summon, "acn");
    world.Advance(cast - 1);
    Require(Actor().Cast is { SourceActionId: 25798, StartedAt: 0, CompletesAt: cast } &&
            Actor().Mana == mana && Actor().NextCastAt == gcd, "25798 must cast 1.5s before spending MP");
    world.Advance();
    Require(Actor().Cast is null && Actor().Mana == mana - 400, "25798 must spend exactly 400 MP on completion");
    Events(summon, 25798, 0, cast);
    world.Advance(gcd - cast - 1);
    Require(!world.RequestAbility("acn", ruin, "target").Accepted, "25798 let Ruin through before 2.5s");
    world.Advance();
    Use(ruin, "target"); // Establish combat for Aethercharge.
    world.Advance(gcd - 1);
    Require(!world.RequestAbility("acn", charge, "acn").Accepted, "25800 weaved inside Ruin's GCD");
    world.Advance();
    mana = Actor().Mana;
    Use(charge, "acn");
    Events(charge, 25800, 2 * gcd, 2 * gcd);
    Require(Actor().Cast is null && Actor().Mana == mana && Actor().NextCastAt == 3 * gcd,
            "25800 must be instant, cost no MP and start group 58 for 2.5s");
    Require(Actor().AbilityCooldowns?.GetValueOrDefault(charge) == 2 * gcd + personal,
            "25800 group 10 must last 60s independently");
    world.Advance(gcd - 1);
    Require(!world.RequestAbility("acn", ruin, "target").Accepted, "25800 let Ruin through before 2.5s");
    world.Advance();
    Use(ruin, "target");
    world.Advance(personal - gcd - 1);
    Require(world.RequestAbility("acn", charge, "acn").Reason == "cooldown", "25800 ready before 60s");
    world.Advance();
    Use(charge, "acn");
});
Check("band1_15.auto_25798_25800_never_weave", () =>
{
    var seq = Run("ACN", 10, 80, []);
    AtLeast(seq, "Lv10", "acn.summon_carbuncle", 1);
    AtLeast(seq, "Lv10", "acn.aethercharge", 2);
    Spacing(seq, "acn.aethercharge", 60);
    var gcds = seq.Where(x => x.Id is not ("acn.energy_drain" or "acn.fester")).ToArray();
    for (var i = 1; i < gcds.Length; i++)
        Require(gcds[i].Tick - gcds[i - 1].Tick >= 5 * Tps / 2,
                $"Lv10 shared recast: {gcds[i - 1]} -> {gcds[i]}");
});
Check("band1_15.lv1_ruin_only", () =>
{
    var seq = Run("ACN", 1, 30, []);
    AtLeast(seq, "Lv1", "acn.ruin", 8);
    Require(seq.All(x => x.Id == "acn.ruin"), "Lv1 uses only 毀滅 (163): " + Show(seq));
});
Check("band1_15.lv2_summons_carbuncle_once_then_ruin", () =>
{
    var seq = Run("ACN", 2, 30, []);
    Require(Count(seq, "acn.summon_carbuncle") == 1, "卡邦庫爾召喚 once: " + Show(seq));
    Never(seq, "Lv2", "acn.aethercharge", "acn.summon_ruby", "acn.ruby_ruin", "acn.physick");
});
Check("band1_15.lv5_no_gem_actions_before_lv6", () =>
{
    var seq = Run("ACN", 5, 40, []);
    Never(seq, "Lv5", "acn.aethercharge", "acn.summon_ruby", "acn.ruby_ruin", "acn.energy_drain", "acn.fester");
});
Check("band1_15.lv6_aethercharge_ruby_phase", () =>
{
    var seq = Run("ACN", 6, 130, []);
    foreach (var id in gemIds) AtLeast(seq, "Lv6", id, 1);
    AtLeast(seq, "Lv6", "acn.aethercharge", 2);
    Spacing(seq, "acn.aethercharge", 60);
    Phase(seq, "acn.summon_ruby", ["acn.ruby_ruin"], 2);
    Never(seq, "Lv6", "acn.summon_topaz", "acn.topaz_ruin", "acn.summon_emerald", "acn.emerald_ruin", "acn.energy_drain", "acn.fester");
});
Check("band1_15.lv10_energy_drain_and_fester", () =>
{
    var seq = Run("ACN", 10, 130, []);
    AtLeast(seq, "Lv10", "acn.energy_drain", 2);
    AtLeast(seq, "Lv10", "acn.fester", 4);
    Spacing(seq, "acn.energy_drain", 60);
    Require(Count(seq, "acn.fester") <= 2 * Count(seq, "acn.energy_drain"), "Fester only spends the 2 stacks per Energy Drain");
});
Check("band1_15.lv15_topaz_needs_quest_66639", () =>
{
    var without = Run("ACN", 15, 70, []);
    Never(without, "Lv15 without 66639", "acn.summon_topaz", "acn.topaz_ruin");
    AtLeast(without, "Lv15 without 66639", "acn.summon_ruby", 1);
    var with = Run("ACN", 15, 70, [66639]);
    AtLeast(with, "Lv15 with 66639", "acn.summon_topaz", 1);
    Phase(with, "acn.summon_topaz", ["acn.topaz_ruin"], 4);
    Phase(with, "acn.summon_ruby", ["acn.ruby_ruin"], 2);
});
Check("band1_15.solo_field_lv15_topaz_and_ruby_phases", () =>
{
    // Alone against a non-boss: the spec "solo" list (醫術 below 50%, then the single-target list).
    var seq = Run("ACN", 15, 70, [66639], party: false, boss: false);
    Phase(seq, "acn.summon_topaz", ["acn.topaz_ruin"], 4);
    Phase(seq, "acn.summon_ruby", ["acn.ruby_ruin"], 2);
    AtLeast(seq, "ACN15 solo", "acn.fester", 2);
    Never(seq, "ACN15 solo, full HP", "acn.physick");
});
Check("band1_15.kit_matches_the_run_service_original_kit", () =>
{
    // The Kit() helper above against the real grant path (RunService.EnterFieldRun with OriginalKitRuns, no quests done).
    var dir = Path.Combine(Path.GetTempPath(), "acn-rotation-checks-" + Environment.ProcessId);
    Directory.CreateDirectory(dir);
    try
    {
        using var runs = new RunService(catalog, Path.Combine(dir, "careers.json"), CombatCapabilities.Supports, saveMode: SaveMode.Deferred) { OriginalKitRuns = true, QuestLockInterim = false };   // strict quest gates (the live default OF_QUEST_LOCK_INTERIM=1 counts route-unplayable gate quests such as 66639 as done)
        foreach (var level in new[] { 1, 2, 6, 10, 14, 22, 26, 30, 50 })
        {
            var op = 0;
            var owner = "acn-kit-" + level;
            var id = runs.CreateCharacter(new Operation($"k{level}-{++op}", owner, "acn-kit-" + level), "ACN", "巴術" + level).Career.CharacterId;
            long need = 0;
            for (var l = 1; l < level; l++) need += RunService.CareerExperienceToNext(l);
            if (need > 0) runs.GrantCareerExperience(new Operation($"k{level}-{++op}", owner, id), "ACN", need);
            var view = runs.EnterFieldRun(new Operation($"k{level}-{++op}", owner, id), "acn-kit-field", "acn.foundation", 1);
            var real = view.Run!.Abilities.Keys.OrderBy(k => k, StringComparer.Ordinal).ToArray();
            var mine = Kit("ACN", level).Abilities.Keys.OrderBy(k => k, StringComparer.Ordinal).ToArray();
            Require(real.SequenceEqual(mine), $"Lv{level}: RunService [{string.Join(",", real)}] != helper [{string.Join(",", mine)}]");
        }
    }
    finally { try { Directory.Delete(dir, true); } catch (IOException) { } }
});
Check("band1_15.lv14_lucid_when_mana_low", () =>
{
    var seq = Run("ACN", 14, 180, []);
    AtLeast(seq, "Lv14", "acn.lucid_dreaming", 1);
    Spacing(seq, "acn.lucid_dreaming", 60);
});

// ---------------- band Lv16-30 ----------------
Check("band16_30.lv22_emerald_phase", () =>
{
    var seq = Run("ACN", 22, 70, [66639]);
    Phase(seq, "acn.summon_emerald", ["acn.emerald_ruin"], 4);
    Phase(seq, "acn.summon_topaz", ["acn.topaz_ruin"], 4);
    Phase(seq, "acn.summon_ruby", ["acn.ruby_ruin"], 2);
});
Check("band16_30.lv26_area_forms_from_3_targets", () =>
{
    var single = Run("ACN", 26, 70, [66639]);
    Never(single, "Lv26 one target", "acn.outburst", "acn.ruby_outburst", "acn.topaz_outburst", "acn.emerald_outburst");
    var pack = Run("ACN", 26, 70, [66639], enemies: 3);
    AtLeast(pack, "Lv26 three targets", "acn.topaz_outburst", 4);
    AtLeast(pack, "Lv26 three targets", "acn.emerald_outburst", 4);
    AtLeast(pack, "Lv26 three targets", "acn.ruby_outburst", 2);
    AtLeast(pack, "Lv26 three targets", "acn.outburst", 1);
    Never(pack, "Lv26 three targets", "acn.topaz_ruin", "acn.emerald_ruin", "acn.ruby_ruin");
});
Check("band16_30.lv30_ruin_ii_needs_quest_65997", () =>
{
    var without = Run("ACN", 30, 40, [66639]);
    Never(without, "Lv30 without 65997", "acn.ruin_ii");
    AtLeast(without, "Lv30 without 65997", "acn.ruin", 1);
    var with = Run("ACN", 30, 40, [66639, 65997]);
    AtLeast(with, "Lv30 with 65997", "acn.ruin_ii", 1);
    Never(with, "Lv30 with 65997", "acn.ruin");
});
Check("band16_30.smn30_ifrit_replaces_ruby", () =>
{
    var seq = Run("SMN", 30, 70, [66639, 65997, 66627]);
    Phase(seq, "smn.summon_ifrit", ["acn.ruby_ruin"], 2);
    Never(seq, "SMN30", "acn.summon_ruby", "smn.summon_titan", "smn.summon_garuda", "smn.painflare");
});

// ---------------- band Lv31-50 ----------------
Check("band31_50.smn35_titan_needs_66628", () =>
{
    var without = Run("SMN", 35, 70, [66639, 65997, 66627]);
    Never(without, "SMN35 without 66628", "smn.summon_titan");
    AtLeast(without, "SMN35 without 66628", "acn.summon_topaz", 1);
    var with = Run("SMN", 35, 70, [66639, 65997, 66627, 66628]);
    Phase(with, "smn.summon_titan", ["acn.topaz_ruin"], 4);
    Never(with, "SMN35 with 66628", "acn.summon_topaz");
});
Check("band31_50.smn40_painflare_only_on_packs", () =>
{
    int[] q = [66639, 65997, 66627, 66628, 66629];
    var single = Run("SMN", 40, 70, q);
    Never(single, "SMN40 one target", "smn.painflare");
    AtLeast(single, "SMN40 one target", "acn.fester", 2);
    var pack = Run("SMN", 40, 70, q, enemies: 3);
    AtLeast(pack, "SMN40 three targets", "smn.painflare", 2);
    Never(pack, "SMN40 three targets", "acn.fester");
    var locked = Run("SMN", 40, 70, [66639, 65997, 66627, 66628], enemies: 3);
    Never(locked, "SMN40 before 66629", "smn.painflare");
    AtLeast(locked, "SMN40 before 66629", "acn.fester", 2);
});
Check("band31_50.smn45_garuda_replaces_emerald", () =>
{
    var seq = Run("SMN", 45, 70, [66639, 65997, 66627, 66628, 66629, 66631]);
    Phase(seq, "smn.summon_garuda", ["acn.emerald_ruin"], 4);
    Never(seq, "SMN45", "acn.summon_emerald", "acn.summon_ruby", "acn.summon_topaz");
});
Check("band31_50.acn50_class_keeps_gem_summons", () =>
{
    var seq = Run("ACN", 50, 130, [66639, 65997]);
    foreach (var id in new[] { "acn.summon_ruby", "acn.summon_topaz", "acn.summon_emerald", "acn.ruin_ii", "acn.fester", "acn.energy_drain" })
        AtLeast(seq, "ACN50", id, 1);
    Never(seq, "ACN50", "smn.summon_ifrit", "smn.summon_titan", "smn.summon_garuda", "smn.painflare", "acn.ruin");
    Spacing(seq, "acn.aethercharge", 60);
});
Check("band16_30.solo_field_lv26_emerald_phase", () =>
{
    var seq = Run("ACN", 26, 70, [66639], party: false, boss: false);
    Phase(seq, "acn.summon_emerald", ["acn.emerald_ruin"], 4);
    Never(seq, "ACN26 solo one target", "acn.outburst", "acn.emerald_outburst");
});
Check("band31_50.solo_field_smn45_egi_phases", () =>
{
    var seq = Run("SMN", 45, 70, [66639, 65997, 66627, 66628, 66629, 66631], party: false, boss: false);
    Phase(seq, "smn.summon_titan", ["acn.topaz_ruin"], 4);
    Phase(seq, "smn.summon_garuda", ["acn.emerald_ruin"], 4);
    Phase(seq, "smn.summon_ifrit", ["acn.ruby_ruin"], 2);
});
Check("band31_50.solo_physick_below_half_health_then_attacks_resume", () =>
{
    var seq = Run("ACN", 32, 90, [66639, 65997], party: false, boss: false, damage: 220);
    AtLeast(seq, "ACN32 solo under fire", "acn.physick", 1);
    var first = seq.FindIndex(x => x.Id == "acn.physick");
    var after = seq.Skip(first + 1).Count(x => catalog.Ability(x.Id).Gameplay.TryGetProperty("potency", out _));
    Require(after >= 3, $"only {after} attacks after the first 醫術: {Show(seq)}");
});

Console.WriteLine($"{passed} passed, {failures.Count} failed");
return failures.Count == 0 ? 0 : 1;
