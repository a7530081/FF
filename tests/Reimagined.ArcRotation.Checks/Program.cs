using System.Text.Json;
using Reimagined.Combat;
using Reimagined.Runs;

// E27 rotation-ARC lane: headless rules checks for the ARC 弓術士 / BRD 吟遊詩人 spec overlay (data/jobs/spec-rotations/overlays).
// Engineering checks only (CombatWorld simulation against dummies); they say nothing about the original client.
// Usage: dotnet Reimagined.ArcRotation.Checks.dll <project-root>
var project = args.Length > 0 ? Path.GetFullPath(args[0]) : Directory.GetCurrentDirectory();
var jobs = Path.Combine(project, "data/jobs");
// The comparison catalog always runs the generated base spec, whether or not the JobData hook has landed.
void UseBaseSpec(SkillCatalog c)
{
    foreach (var job in new[] { "ARC", "BRD" })
    {
        var spec = StrategyConditions.ReadSpec(Path.Combine(jobs, "spec-rotations", job.ToLowerInvariant() + ".json"));
        var errors = StrategyConditions.ValidateSpec(c, c.Job(job), spec);
        if (errors.Count > 0) throw new InvalidOperationException(job + " base spec: " + string.Join("; ", errors));
        c.Kits[job].Spec = spec;
    }
}
var baseCatalog = JobData.LoadManifest(jobs);
UseBaseSpec(baseCatalog);
var catalog = JobData.LoadManifest(jobs);
var overlayErrors = new List<string>();
foreach (var job in new[] { "ARC", "BRD" })
{
    // The integrator hook does this inside JobData.Apply; applied here so the checks run before the hook lands (idempotent if it has).
    var kit = catalog.Kits[job];
    if (kit.Spec!.Note?.Contains("E27 rotation-ARC overlay", StringComparison.Ordinal) != true)
        kit.Spec = ArcherSpecOverlay.Apply(jobs, job, kit.Spec);
    else Console.WriteLine("  info " + job + ": JobData hook already applied the overlay");
    overlayErrors.AddRange(StrategyConditions.ValidateSpec(catalog, catalog.Job(job), kit.Spec).Select(e => job + ": " + e));
}
var failed = 0;
var passed = 0;
void Require(bool condition, string detail) { if (!condition) throw new InvalidOperationException(detail); }
void Check(string name, Action test)
{
    try { test(); passed++; Console.WriteLine("PASS " + name); }
    catch (Exception error) { failed++; Console.WriteLine("FAIL " + name + " " + error.Message); }
}

HashSet<int> AllQuests(SkillCatalog c) => c.Abilities.Select(a => a.RequiredQuestId).Where(q => q > 0).ToHashSet();

// The level-legal original kit: every job/class action at or below the level; quest-taught actions only with their quest.
RunState Kit(SkillCatalog c, string jobId, int level, bool quests)
{
    var job = c.Job(jobId);
    var build = c.Builds.First(b => b.JobIds.Contains(jobId));
    var run = new RunState { Id = "p", CharacterId = "p", JobId = jobId, BuildId = build.Id, PermanentLevelAtEntry = level,
        AbilityQuestsAtEntry = quests ? AllQuests(c) : [] };
    foreach (var a in c.Abilities.Where(a => a.MinPermanentLevel <= level && job.CanUseClassSkill(a) && !a.UsesPassiveSlot &&
                 (quests || a.RequiredQuestId == 0) &&
                 a.Category != AbilityCategory.Limit &&
                 (job.AllowedSkillIds.Contains(a.Id) || job.CoreAbilityIds.Contains(a.Id) || job.RequiredRoleAbilityIds.Contains(a.Id))))
        run.Abilities[a.Id] = 1;
    return run;
}

// BRD has no kit "autoRotation" block, so its live planner is the legacy strategy and its spec never runs. To check the BRD overlay
// itself the test copies ARC's outline block onto the BRD kit of the overlay catalog only (test-only; see STATUS.md "BRD route").
void ForceBrdSpecPath(SkillCatalog c)
{
    var arc = c.Kits["ARC"].AdditionalData!["autoRotation"];
    var brd = c.Kits["BRD"];
    var extra = brd.AdditionalData;
    if (extra is null)
    {
        extra = new Dictionary<string, JsonElement>();
        typeof(JobKit).GetField("<AdditionalData>k__BackingField", System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic)!
            .SetValue(brd, extra);
    }
    extra["autoRotation"] = arc;
}

// mode: boss (party single-target list), field (one non-boss, alone: solo list), pair/pack (2 or 4 non-boss enemies 8 m away),
// split (2 non-boss enemies 16 m and 20 m away, the second beyond the engine's 12 m 連珠箭 circle),
// chain (field monsters of chainHealth HP one after another, the next spawned when one dies: the solo field workload).
Sim Run(SkillCatalog c, string job, int level, string mode, bool quests = true, int seconds = 120, int chainHealth = 0)
{
    var world = new CombatWorld(c, rules: new CombatRules(SpecRotations: true));
    world.AddActor("p", Kit(c, job, level, quests), new CombatPoint(0, 0));
    world.SetAutoCast("p", true);
    var count = mode switch { "pair" or "split" => 2, "pack" => 4, _ => 1 };
    var distance = mode is "pair" or "pack" ? 8.0 : 16.0;
    var health = mode == "chain" ? chainHealth : 50_000_000;
    for (var i = 0; i < count; i++)
        world.AddEnemy(new EnemyDefinition("m" + i, "dummy", mode == "split" ? new CombatPoint(0, 16 + 4 * i) : new CombatPoint(0.8 * i, distance),
            health, mode == "boss", 0, Attacks: []), "p");
    world.SetTarget("p", "m0");
    var spawned = 1;
    // The world keeps the last 1024 events only (CombatWorld.Emit): collect every simulated second.
    var events = new List<CombatEvent>();
    var batch = new List<CombatEvent>();
    long seen = 0;
    for (var t = 1; t <= seconds * CombatWorld.TicksPerSecond; t++)
    {
        world.Advance();
        if (t % CombatWorld.TicksPerSecond != 0) continue;
        world.EventsSince(seen, batch);
        events.AddRange(batch);
        if (batch.Count > 0) seen = batch[^1].Sequence;
        if (mode == "chain" && batch.Any(e => e.Kind == "enemy-defeated"))
        {
            var id = "m" + spawned++;
            world.AddEnemy(new EnemyDefinition(id, "dummy", new CombatPoint(0, 16), health, false, 0, Attacks: []), "p");
            world.SetTarget("p", id);
        }
    }
    return new Sim(events);
}

static double Num(AbilityDefinition a, string key) =>
    a.Gameplay.ValueKind == JsonValueKind.Object && a.Gameplay.TryGetProperty(key, out var v) && v.ValueKind == JsonValueKind.Number ? v.GetDouble() : 0;

double Recast(string abbr, int actionId)
{
    using var doc = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(jobs, "generated", abbr, "actions.json")));
    var actions = doc.RootElement.GetProperty("actions");
    foreach (var a in actions.ValueKind == JsonValueKind.Array ? actions.EnumerateArray() : actions.EnumerateObject().Select(p => p.Value))
        if (a.GetProperty("id").GetInt32() == actionId) return a.GetProperty("sheet").GetProperty("recastSeconds").GetDouble();
    throw new InvalidOperationException("no sheet row " + actionId);
}

// ---------- data ----------
Check("data_overlay_loads_validates_and_tiles_the_base_brackets", () =>
{
    Require(overlayErrors.Count == 0, string.Join("; ", overlayErrors));
    foreach (var job in new[] { "ARC", "BRD" })
    {
        var spec = catalog.Kits[job].Spec!;
        var expect = 1;
        foreach (var b in spec.Brackets) { Require(b.FromLevel == expect, $"{job} gap before {b.FromLevel}"); expect = b.ToLevel + 1; }
        Require(spec.Brackets.Count == baseCatalog.Kits[job].Spec!.Brackets.Count, $"{job} bracket count changed");
        Require(spec.Brackets.Where(b => b.FromLevel <= 51).All(b => b.Source?.Contains("e27") == true), $"{job} Lv1-51 not all from the overlay");
        Require(spec.Brackets.Where(b => b.FromLevel > 51).All(b => b.Source?.Contains("e27") != true), $"{job} overlay reaches past Lv51");
    }
});

Check("data_overlay_entries_are_owned_at_bracket_start_and_keep_quest_locks", () =>
{
    foreach (var job in new[] { "ARC", "BRD" })
    foreach (var b in catalog.Kits[job].Spec!.Brackets.Where(b => b.FromLevel <= 51))
    foreach (var (list, entries) in b.Lists())
    foreach (var e in entries)
    {
        var a = catalog.Ability(e.Do);
        Require(a.MinPermanentLevel <= b.FromLevel, $"{job} {b.FromLevel}.{list} {e.Do} unlocks at Lv{a.MinPermanentLevel}");
        Require(catalog.Job(job).CanUseClassSkill(a), $"{job} {b.FromLevel}.{list} {e.Do} not usable");
        Require(e.QuestLock == a.RequiredQuestId, $"{job} {b.FromLevel}.{list} {e.Do} questLock {e.QuestLock}");
    }
    // ARC (the class) never lists a BRD-only action.
    Require(catalog.Kits["ARC"].Spec!.Brackets.SelectMany(b => b.Lists()).SelectMany(l => l.Item2).All(e => !e.Do.StartsWith("brd.", StringComparison.Ordinal)),
        "ARC spec lists a BRD action");
});

Check("data_sheet_values_behind_the_overlay_constants", () =>
{
    // E5 song guard 75 s = recast 120 s (Action 114/116 Recast100ms 1200) - duration 45 s (tooltip text, catalog durationSeconds).
    Require(Recast("brd", 114) == 120 && Recast("brd", 116) == 120, "song recast is not 120 s");
    foreach (var id in new[] { "brd.mages_ballad", "brd.armys_paeon" })
        Require(Num(catalog.Ability(id), "durationSeconds") == 45 && Num(catalog.Ability(id), "cooldownSeconds") == 120, id + " duration/recast");
    // E4: 死亡箭雨 100 per target in 8 m vs 失血箭 130 single: 2 targets (200) win. Shared charges (arrowChargeGroup).
    var rain = catalog.Ability("brd.rain_of_death"); var blood = catalog.Ability("arc.bloodletter");
    Require(Num(rain, "potency") == 100 && Num(rain, "radiusMeters") == 8 && rain.RequiredQuestId == 66624, "rain of death values");
    Require(Num(rain, "arrowChargeGroup") == Num(blood, "arrowChargeGroup"), "rain/bloodletter charge group");
    // E7: 連珠箭 110 / 廣域群射 140 per target vs 強力射擊 160 / 直線射擊 200 single: 2 targets win (220 > 160, 280 > 200).
    Require(Num(catalog.Ability("arc.quick_nock"), "potency") == 110 && Num(catalog.Ability("arc.wide_volley"), "potency") == 140, "area potencies");
    // E1: 風蝕箭 status 45 s, quest 65612.
    var wind = catalog.Ability("arc.windbite");
    Require(wind.RequiredQuestId == 65612 && wind.Gameplay.GetProperty("applyStatus").GetProperty("seconds").GetDouble() == 45, "windbite status/quest");
    // 後躍射擊 (Action 112, Lv15, quest 65604) has no potency in its 7.3 text: no catalog ability, never in a rotation (owned, unused).
    Require(!catalog.Abilities.Any(a => a.SourceActionIds.Contains(112)), "後躍射擊 gained a catalog ability: review the overlay");
});

// ---------- band Lv1-15 ----------
Check("band1_lv1_heavy_shot_only", () =>
{
    var s = Run(catalog, "ARC", 1, "boss", seconds: 30);
    Require(s.Casts("arc.heavy_shot") >= 10 && s.Rules.All(e => e.AbilityId == "arc.heavy_shot"), s.Trace);
});

Check("band1_lv6_venomous_bite_kept_up_not_spammed", () =>
{
    var s = Run(catalog, "ARC", 6, "boss");
    Require(s.Casts("arc.venomous_bite") is >= 2 and <= 3, "venomous casts " + s.Casts("arc.venomous_bite") + ": " + s.Trace);
    Require(s.Casts("arc.raging_strikes") == 1, "raging strikes " + s.Casts("arc.raging_strikes"));
});

Check("band1_lv6_solo_spends_hawks_eye_on_straight_shot", () =>
{
    var over = Run(catalog, "ARC", 6, "field"); var before = Run(baseCatalog, "ARC", 6, "field");
    Require(over.Casts("arc.straight_shot") >= 1 && over.Rules.Any(e => e.Detail == "spec.solo"), "overlay: " + over.Trace);
    Require(before.Casts("arc.straight_shot") == 0, "base already used Straight Shot solo (test premise changed)");
    Require(over.Damage >= before.Damage, $"overlay {over.Damage} < base {before.Damage}");
});

Check("band1_lv7_and_lv11_solo_use_raging_strikes", () =>
{
    foreach (var level in new[] { 7, 11 })
    {
        var over = Run(catalog, "ARC", level, "field", seconds: 30); var before = Run(baseCatalog, "ARC", level, "field", seconds: 30);
        Require(over.Casts("arc.raging_strikes") == 1, $"Lv{level} overlay: {over.Trace}");
        Require(before.Casts("arc.raging_strikes") == 0, $"Lv{level} base already used it solo (test premise changed)");
    }
});

Check("band1_lv15_without_quests_same_kit_and_no_quest_action", () =>
{
    var with = Run(catalog, "ARC", 15, "boss", quests: true, seconds: 60); var without = Run(catalog, "ARC", 15, "boss", quests: false, seconds: 60);
    Require(with.Trace == without.Trace, "Lv15 rotation depends on a quest: " + with.Trace + " | " + without.Trace);
    Require(with.Casts("arc.bloodletter") + with.Casts("arc.straight_shot") + with.Casts("arc.heavy_shot") > 0, with.Trace);
});

Check("band1_field_chain_kills_not_below_base_lv6_11_15", () =>
{
    // Field-like monsters (about 12-15 s each for one archer; class-ARC.md: live Lv1 kills 10.1-14.6 s). HP values are test inputs.
    foreach (var (level, hp) in new[] { (6, 800), (11, 900), (15, 1000) })
    {
        var over = Run(catalog, "ARC", level, "chain", seconds: 120, chainHealth: hp); var before = Run(baseCatalog, "ARC", level, "chain", seconds: 120, chainHealth: hp);
        int Kills(Sim s) => s.Events.Count(e => e.Kind == "enemy-defeated");
        Console.WriteLine($"  info chain Lv{level} hp {hp}: kills {Kills(over)} vs base {Kills(before)}; venomous {over.Casts("arc.venomous_bite")} vs {before.Casts("arc.venomous_bite")}; " +
            $"raging {over.Casts("arc.raging_strikes")} vs {before.Casts("arc.raging_strikes")}; straight {over.Casts("arc.straight_shot")} vs {before.Casts("arc.straight_shot")}");
        Require(Kills(over) >= Kills(before), $"Lv{level} chain kills {Kills(over)} < base {Kills(before)}");
    }
});

// ---------- band Lv16-30 ----------
Check("band2_lv18_two_targets_use_quick_nock", () =>
{
    var over = Run(catalog, "ARC", 18, "pair", seconds: 30); var before = Run(baseCatalog, "ARC", 18, "pair", seconds: 30);
    Require(over.Casts("arc.quick_nock") >= 5, "overlay: " + over.Trace);
    Require(before.Casts("arc.quick_nock") == 0, "base already used Quick Nock on 2 (test premise changed)");
    Require(over.Damage > before.Damage, $"overlay {over.Damage} <= base {before.Damage}");
});

Check("band2_lv18_split_pair_no_quick_nock_when_one_is_out_of_reach", () =>
{
    // Second enemy at 20 m: outside the engine's 12 m 連珠箭 circle and outside 5 m of the target, so the single-target list runs.
    var s = Run(catalog, "ARC", 18, "split", seconds: 30);
    Require(s.Casts("arc.quick_nock") == 0 && s.Casts("arc.heavy_shot") >= 8, s.Trace);
});

Check("band2_lv30_field_chain_kills_not_below_base", () =>
{
    var over = Run(catalog, "ARC", 30, "chain", seconds: 120, chainHealth: 1200); var before = Run(baseCatalog, "ARC", 30, "chain", seconds: 120, chainHealth: 1200);
    int Kills(Sim s) => s.Events.Count(e => e.Kind == "enemy-defeated");
    Console.WriteLine($"  info chain Lv30 hp 1200: kills {Kills(over)} vs base {Kills(before)}; windbite {over.Casts("arc.windbite")} vs {before.Casts("arc.windbite")}; venomous {over.Casts("arc.venomous_bite")} vs {before.Casts("arc.venomous_bite")}");
    Require(Kills(over) >= Kills(before), $"Lv30 chain kills {Kills(over)} < base {Kills(before)}");
});

Check("band2_lv25_pack_uses_wide_volley_on_proc", () =>
{
    var s = Run(catalog, "ARC", 25, "pack", seconds: 60);
    Require(s.Casts("arc.wide_volley") >= 1 && s.Casts("arc.quick_nock") >= 5, s.Trace);
});

Check("band2_lv30_windbite_kept_up_not_spammed_and_beats_base", () =>
{
    var over = Run(catalog, "ARC", 30, "boss"); var before = Run(baseCatalog, "ARC", 30, "boss");
    Require(over.Casts("arc.windbite") is >= 2 and <= 4, "windbite casts " + over.Casts("arc.windbite") + ": " + over.Trace);
    Require(over.Casts("arc.venomous_bite") >= 2 && over.Casts("arc.heavy_shot") >= 25, over.Trace);
    Require(before.Casts("arc.windbite") > 20, "base no longer spams Windbite (test premise changed): " + before.Casts("arc.windbite"));
    Require(over.Damage > before.Damage * 1.5, $"overlay {over.Damage} vs base {before.Damage}");
    Console.WriteLine($"  info Lv30 120 s boss damage overlay {over.Damage} base {before.Damage}; windbite casts {over.Casts("arc.windbite")} vs base {before.Casts("arc.windbite")}");
    var lv15 = Run(catalog, "ARC", 15, "boss");
    Require(over.Damage >= lv15.Damage, $"Lv30 {over.Damage} below Lv15 {lv15.Damage}");
});

Check("band2_lv30_without_65612_never_casts_windbite", () =>
{
    var s = Run(catalog, "ARC", 30, "boss", quests: false);
    Require(s.Casts("arc.windbite") == 0 && s.Casts("arc.venomous_bite") >= 2, s.Trace);
});

// ---------- band Lv31-50 ----------
Check("band3_lv38_barrage_used_and_spent_on_straight_shot", () =>
{
    var over = Run(catalog, "ARC", 38, "boss"); var before = Run(baseCatalog, "ARC", 38, "boss");
    Require(over.Casts("arc.barrage") == 1, "overlay: " + over.Trace);
    Require(before.Casts("arc.barrage") == 0, "base already used Barrage at 38 (test premise changed)");
    var rules = over.Rules.ToList();
    var at = rules.FindIndex(e => e.AbilityId == "arc.barrage");
    var next = rules.Skip(at + 1).FirstOrDefault(e => e.Detail.StartsWith("spec.st", StringComparison.Ordinal) || e.Detail.StartsWith("spec.aoe", StringComparison.Ordinal));
    Require(next?.AbilityId == "arc.straight_shot", "after Barrage: " + next?.AbilityId);
});

Check("band3_lv40_45_50_arc_dots_bounded_and_damage_not_below_base", () =>
{
    var previous = 0L;
    foreach (var level in new[] { 40, 45, 50 })
    {
        var over = Run(catalog, "ARC", level, "boss"); var before = Run(baseCatalog, "ARC", level, "boss");
        Console.WriteLine($"  info Lv{level} 120 s boss damage overlay {over.Damage} base {before.Damage}; windbite {over.Casts("arc.windbite")} vs {before.Casts("arc.windbite")}");
        Require(over.Casts("arc.windbite") <= 4 && over.Casts("arc.venomous_bite") <= 4, $"Lv{level}: {over.Trace}");
        Require(over.Damage >= before.Damage, $"Lv{level} overlay {over.Damage} < base {before.Damage}");
        Require(over.Damage >= previous * 0.95, $"Lv{level} {over.Damage} well below the lower level {previous}");
        previous = over.Damage;
    }
});

SkillCatalog ForcedBrd(bool overlay)
{
    var forced = JobData.LoadManifest(jobs);
    UseBaseSpec(forced);
    if (overlay)
        foreach (var job in new[] { "ARC", "BRD" })
        {
            var k = forced.Kits[job];
            k.Spec = ArcherSpecOverlay.Apply(jobs, job, k.Spec!);
            var errors = StrategyConditions.ValidateSpec(forced, forced.Job(job), k.Spec);
            Require(errors.Count == 0, job + ": " + string.Join("; ", errors));
        }
    ForceBrdSpecPath(forced);
    return forced;
}
var forcedOverlay = ForcedBrd(true);
var forcedBase = ForcedBrd(false);
List<CombatEvent> Songs(Sim s) => s.Events.Where(e => e.ActorId == "p" && e.Kind == "utility-used" && e.AbilityId is "brd.mages_ballad" or "brd.armys_paeon")
    .OrderBy(e => e.Tick).ToList();
bool Cut(List<CombatEvent> songs) => songs.Zip(songs.Skip(1)).Any(p => p.Second.Tick - p.First.Tick < 45 * CombatWorld.TicksPerSecond);
int Shots(Sim s, string id) => s.Events.Count(e => e.ActorId == "p" && e.Kind == "cast-started" && e.AbilityId == id);

Check("band3_brd_spec_path_songs_never_cut_each_other", () =>
{
    foreach (var level in new[] { 40, 50 })
    {
        var over = Songs(Run(forcedOverlay, "BRD", level, "boss", seconds: 240));
        Require(over.Count >= 3, $"Lv{level} songs: " + string.Join(",", over.Select(e => e.AbilityId)));
        Require(!Cut(over), $"Lv{level} overlay cut a song: " + string.Join(",", over.Select(e => e.AbilityId + "@" + e.Tick / 60)));
        var before = Songs(Run(forcedBase, "BRD", level, "boss", seconds: 240));
        Console.WriteLine($"  info Lv{level} base spec on the forced path cuts a song: {Cut(before)} ({string.Join(",", before.Select(e => e.AbilityId + "@" + e.Tick / 60))})");
    }
});

Check("band3_brd_spec_path_rain_of_death_area_use_and_quest_gates", () =>
{
    // The shared outline-path "charged-arrow" selector (Planning.cs) fires the charged arrow before the spec weave and switches to
    // the area arrow only at >= 3 targets; the overlay's 2-target entry (E4) only decides once hook H2 lands (STATUS.md).
    var pack = Run(forcedOverlay, "BRD", 45, "pack", seconds: 60);
    Require(Shots(pack, "brd.rain_of_death") >= 2 && Shots(pack, "brd.rain_of_death") > Shots(pack, "arc.bloodletter"),
        $"pack: rain {Shots(pack, "brd.rain_of_death")} bloodletter {Shots(pack, "arc.bloodletter")}");
    var pair = Run(forcedOverlay, "BRD", 45, "pair", seconds: 60);
    Console.WriteLine($"  info Lv45 pair (2 targets): rain {Shots(pair, "brd.rain_of_death")} bloodletter {Shots(pair, "arc.bloodletter")} (H2 pending)");
    var single = Run(forcedOverlay, "BRD", 45, "boss", seconds: 60);
    Require(Shots(single, "brd.rain_of_death") == 0 && Shots(single, "arc.bloodletter") >= 2, "single target arrows");
    var none = Run(forcedOverlay, "BRD", 50, "boss", quests: false, seconds: 120);
    var gated = new[] { "arc.windbite", "brd.mages_ballad", "brd.armys_paeon", "brd.rain_of_death", "brd.battle_voice", "brd.wardens_paean" };
    Require(!none.Events.Any(e => e.ActorId == "p" && e.AbilityId is { } id && gated.Contains(id)), "quest-gated action without its quest");
    var with = Run(forcedOverlay, "BRD", 50, "boss", seconds: 120);
    Require(with.Events.Any(e => e.ActorId == "p" && e.AbilityId == "brd.battle_voice") && Shots(with, "arc.windbite") is >= 2 and <= 4,
        "Lv50 with quests: battle voice / windbite " + Shots(with, "arc.windbite"));
});

Check("band3_brd_info_legacy_live_path_vs_forced_overlay_spec_path", () =>
{
    // Evidence for decision H3 only: no assertion on which path is better.
    foreach (var level in new[] { 30, 40, 50 })
    foreach (var mode in new[] { "boss", "pack" })
    {
        var legacy = Run(catalog, "BRD", level, mode, seconds: 120); var spec = Run(forcedOverlay, "BRD", level, mode, seconds: 120);
        Console.WriteLine($"  info BRD Lv{level} {mode} 120 s: legacy {legacy.Damage} spec+overlay {spec.Damage}");
    }
});

Check("band3_brd_live_legacy_path_unchanged_by_overlay", () =>
{
    // BRD without an autoRotation block plans through data/jobs/strategies/brd.json; the overlay must not change it.
    foreach (var level in new[] { 30, 45, 50 })
    {
        var over = Run(catalog, "BRD", level, "boss", seconds: 60); var before = Run(baseCatalog, "BRD", level, "boss", seconds: 60);
        Require(over.Damage == before.Damage && !over.Rules.Any(e => e.Detail.StartsWith("spec.", StringComparison.Ordinal)),
            $"Lv{level} BRD live path changed: {over.Damage} vs {before.Damage}");
    }
});

Console.WriteLine($"{passed} passed, {failed} failed");
return failed == 0 ? 0 : 1;

sealed record Sim(List<CombatEvent> Events)
{
    public IEnumerable<CombatEvent> Rules => Events.Where(e => e.Kind == "strategy-rule" && e.ActorId == "p");
    public int Casts(string ability) => Rules.Count(e => e.AbilityId == ability);
    public long Damage => Events.Where(e => e.Kind == "damage" && e.ActorId == "p").Sum(e => (long)e.Amount);
    public string Trace => string.Join(" ", Rules.Take(24).Select(e => e.Detail + ":" + e.AbilityId));
}
