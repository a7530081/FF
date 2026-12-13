using System.Text.Json;
using Reimagined.Combat;
using Reimagined.Runs;

// E27 lane rotation-GLA checks: 劍術士 (GLA) Lv1-50 and 騎士 (PLD) Lv30-50 automatic rotation with the spec overlay
// (data/jobs/spec-overlays/gla.json, pld.json; src/Reimagined.Runs/GlaSpecOverlay.cs). Headless rules checks: they say what the
// planner chooses in this engine, not what the client shows. Usage: <project root> [--print]
var project = args.Length > 0 ? Path.GetFullPath(args[0]) : Directory.GetCurrentDirectory();
var print = args.Contains("--print");
var jobsDir = Path.Combine(project, "data/jobs");
var catalog = JobData.LoadManifest(jobsDir);
// Both specs are read fresh (generated file, and generated file + overlay), so the checks hold with or without the loader hook.
var hookActive = catalog.Kits["GLA"].Spec?.Rule?.Contains("e27-gla-overlay", StringComparison.Ordinal) == true;
Console.WriteLine("loader hook active (JobData + OF_GLA_SPEC_OVERLAY=1): " + (hookActive ? "yes" : "no"));
var baseSpec = new Dictionary<string, SpecRotationFile>(StringComparer.Ordinal);
var overlaid = new Dictionary<string, SpecRotationFile>(StringComparer.Ordinal);
var restore = new Dictionary<string, SpecRotationFile?>(StringComparer.Ordinal);
foreach (var job in new[] { "GLA", "PLD" })
{
    SpecRotationFile Load(bool overlay)
    {
        var raw = StrategyConditions.ReadSpec(Path.Combine(jobsDir, "spec-rotations", job.ToLowerInvariant() + ".json"));
        var spec = overlay ? GlaSpecOverlay.Apply(raw, jobsDir, job.ToLowerInvariant(), enabled: true) : raw;
        var errors = StrategyConditions.ValidateSpec(catalog, catalog.Job(job), spec);
        if (errors.Count > 0) throw new Exception(job + (overlay ? " overlay" : " generated") + " spec refused: " + string.Join("; ", errors));
        return spec;
    }
    baseSpec[job] = Load(false);
    overlaid[job] = Load(true);
    restore[job] = catalog.Kits[job].Spec;
}

var results = new List<(string Name, bool Passed, string Detail)>();
void Check(string name, Action body)
{
    try { body(); results.Add((name, true, "")); }
    catch (Exception e) { results.Add((name, false, e.Message)); }
}
void Require(bool condition, string message) { if (!condition) throw new InvalidOperationException(message); }
HashSet<int> AllQuests() => catalog.Abilities.Select(a => a.RequiredQuestId).Where(q => q > 0).ToHashSet();

// Same legal full kit as tests/Reimagined.Combat.Checks AutoRotationChecks.FullKit, minus the abilities whose quest is withheld.
RunState Kit(string jobId, int level, string id, params int[] withheldQuests)
{
    var job = catalog.Job(jobId);
    var buildId = jobId == "PLD" ? "pld.foundation" : "gla.foundation";
    var quests = AllQuests(); quests.ExceptWith(withheldQuests);
    var run = new RunState { Id = "glar-" + id, CharacterId = "glar-" + id, JobId = jobId, BuildId = buildId, PermanentLevelAtEntry = level,
        AbilityQuestsAtEntry = quests };
    bool Legal(AbilityDefinition a) => a.MinPermanentLevel <= level && job.CanUseClassSkill(a) && !a.UsesPassiveSlot &&
        (job.AllowedSkillIds.Contains(a.Id) || job.CoreAbilityIds.Contains(a.Id) || job.RequiredRoleAbilityIds.Contains(a.Id)) &&
        a.Category != AbilityCategory.Limit && (a.RequiredQuestId == 0 || quests.Contains(a.RequiredQuestId));
    var legal = catalog.Abilities.Where(Legal).ToList();
    foreach (var family in legal.Where(a => a.UsesActiveSlot).GroupBy(a => a.Family))
        run.Abilities[family.OrderByDescending(a => a.Rank).First().Id] = 1;
    foreach (var a in legal.Where(a => !a.UsesActiveSlot)) run.Abilities[a.Id] = 1;
    foreach (var start in catalog.Build(buildId).StartingAbilityIds)
        if (Legal(catalog.Ability(start)) && !run.Abilities.Keys.Any(k => catalog.Ability(k).Family == catalog.Ability(start).Family))
            run.Abilities[start] = 1;
    return run;
}

// Drives one actor against dummies; returns the planner's chosen abilities in order with the rule name.
List<(string Ability, string Rule, double At)> Drive(string jobId, int level, bool overlay, CombatPoint[] mobs, double seconds,
    params int[] withheldQuests)
{
    catalog.Kits[jobId].Spec = overlay ? overlaid[jobId] : baseSpec[jobId];
    try
    {
        var run = Kit(jobId, level, $"{jobId}{level}{(overlay ? "o" : "b")}{mobs.Length}", withheldQuests);
        var w = new CombatWorld(catalog, rules: new CombatRules(SpecRotations: true)) { AutoAttacks = true };
        w.AddActor("p", run, new CombatPoint(0, 0), false, 0, 0, 0, 0, true);
        w.SetAutoCast("p", true);
        for (var i = 0; i < mobs.Length; i++)
        {
            var m = new EnemyDefinition("m" + i, "rotation dummy", mobs[i], 50_000_000);
            w.AddEnemy(m, "p");
            if (i == 0) w.SetTarget("p", m.Id);
        }
        for (var i = 0; i < seconds * CombatWorld.TicksPerSecond; i++) w.Advance();
        var ev = new List<CombatEvent>(); w.EventsSince(0, ev);
        return ev.Where(e => e.Kind == "strategy-rule" && e.ActorId == "p")
            .Select(e => (e.AbilityId ?? "", e.Detail, e.Tick / (double)CombatWorld.TicksPerSecond)).ToList();
    }
    finally { catalog.Kits[jobId].Spec = restore[jobId]; }
}

var one = new[] { new CombatPoint(0, 2) };
var two = new[] { new CombatPoint(0, 2), new CombatPoint(0.8, 2.2) };
var three = new[] { new CombatPoint(0, 2), new CombatPoint(0.8, 2.2), new CombatPoint(-0.8, 2.2) };
string Seq(IEnumerable<(string Ability, string Rule, double At)> s) => string.Join(" ", s.Select(x => x.Ability.Split('.')[1]));
int Gcds(List<(string Ability, string Rule, double At)> s, string id) => s.Count(x => x.Ability == id);

if (print)
{
    foreach (var (job, level) in new[] { ("GLA", 1), ("GLA", 5), ("GLA", 10), ("GLA", 15), ("GLA", 20), ("GLA", 28), ("GLA", 45), ("PLD", 30), ("PLD", 45), ("PLD", 50) })
        foreach (var (label, mobs) in new[] { ("1", one), ("2", two), ("3", three) })
            foreach (var overlay in new[] { false, true })
            {
                var s = Drive(job, level, overlay, mobs, 30);
                Console.WriteLine($"{job} Lv{level} mobs={label} overlay={overlay}: {string.Join(" ", s.Take(16).Select(x => x.Ability.Split('.')[1] + "[" + x.Rule + "]"))}");
            }
    Console.WriteLine("GLA Lv20 mob at 12 m (no overlay): " + string.Join(" ", Drive("GLA", 20, false, [new CombatPoint(0, 12)], 6).Select(x => x.Ability + "[" + x.Rule + "@" + x.At.ToString("0.0") + "]")));
    Console.WriteLine("GLA Lv20 mob at 12 m, 65798 withheld: " + string.Join(" ", Drive("GLA", 20, false, [new CombatPoint(0, 12)], 6, 65798).Select(x => x.Ability + "[" + x.Rule + "@" + x.At.ToString("0.0") + "]")));
}

// ---------- data checks: the overlay thresholds follow from the sheet potencies (data/jobs/generated, parsed TC ActionTransient text) ----------
double Potency(string job, int action, int level, string key)
{
    using var doc = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(jobsDir, "generated", job, "actions.json")));
    foreach (var a in doc.RootElement.GetProperty("actions").EnumerateArray())
        if (a.GetProperty("id").GetInt32() == action)
            foreach (var b in a.GetProperty("parsed").GetProperty("levelBrackets").EnumerateArray())
                if (b.GetProperty("fromLevel").GetInt32() <= level && level <= b.GetProperty("toLevel").GetInt32())
                    return b.GetProperty("values").GetProperty(key).GetProperty("value").GetDouble();
    throw new Exception($"{job} action {action} Lv{level} has no {key}");
}
// Smallest target count at which the AoE GCD loop beats the single-target combo loop (per-GCD average potency, combo always kept).
int Breakpoint(string job, int level, bool prominence)
{
    var st = new List<double> { Potency(job, 9, level, "potency") };
    if (level >= 4) st.Add(Potency(job, 15, level, "comboPotency"));
    if (level >= 26) st.Add(Potency(job, 21, level, "comboPotency"));
    var aoe = new List<double> { Potency(job, 7381, level, "potency") };
    if (prominence) aoe.Add(Potency(job, 16457, level, "comboPotency"));
    for (var n = 1; n <= 8; n++) if (aoe.Average() * n > st.Average()) return n;
    return 99;
}
int? SpecThreshold(SpecRotationFile spec, int level) => spec.For(level)!.AoeMinTargets;

Check("data_overlay_thresholds_match_sheet_potency_arithmetic", () =>
{
    foreach (var level in Enumerable.Range(6, 45))   // GLA Lv6-50 (日全蝕 Lv6)
        Require(SpecThreshold(overlaid["GLA"], level) == Breakpoint("gla", level, false),
            $"GLA Lv{level}: overlay aoeMinTargets {SpecThreshold(overlaid["GLA"], level)} vs sheet breakpoint {Breakpoint("gla", level, false)}");
    foreach (var level in Enumerable.Range(30, 21))   // PLD Lv30-50; 日珥斬 Lv40 (quest 66593)
        Require(SpecThreshold(overlaid["PLD"], level) == Breakpoint("pld", level, level >= 40),
            $"PLD Lv{level}: overlay aoeMinTargets {SpecThreshold(overlaid["PLD"], level)} vs sheet breakpoint {Breakpoint("pld", level, level >= 40)}");
});
Check("data_overlay_is_inert_without_switch_and_keeps_quest_locks", () =>
{
    var raw = StrategyConditions.ReadSpec(Path.Combine(jobsDir, "spec-rotations", "gla.json"));
    Require(ReferenceEquals(GlaSpecOverlay.Apply(raw, jobsDir, "gla", enabled: false), raw), "enabled:false must return the generated spec");
    if (Environment.GetEnvironmentVariable(GlaSpecOverlay.Switch) != "1")
        Require(ReferenceEquals(GlaSpecOverlay.Apply(raw, jobsDir, "gla"), raw), "switch unset must return the generated spec");
    Require(ReferenceEquals(GlaSpecOverlay.Apply(raw, jobsDir, "mrd", enabled: true), raw), "other classes untouched");
    foreach (var job in new[] { "GLA", "PLD" })
    {
        var o = overlaid[job]; var b = baseSpec[job];
        Require(o.Brackets.Count == b.Brackets.Count && o.Brackets.Zip(b.Brackets).All(p => p.First.FromLevel == p.Second.FromLevel && p.First.ToLevel == p.Second.ToLevel),
            job + " bracket edges changed");
        // brackets above Lv51 are identical to the generated spec
        foreach (var (ob, bb) in o.Brackets.Zip(b.Brackets).Where(p => p.First.FromLevel > 51))
            Require(ob.AoeMinTargets == bb.AoeMinTargets && ob.Lists().Zip(bb.Lists()).All(l => l.First.Item2.Select(e => e.Do + string.Join("&", e.When))
                .SequenceEqual(l.Second.Item2.Select(e => e.Do + string.Join("&", e.When)))), $"{job} Lv{ob.FromLevel} changed above the lane range");
        foreach (var e in o.Brackets.SelectMany(x => x.Lists()).SelectMany(l => l.Item2))
            Require(e.QuestLock == catalog.Ability(e.Do).RequiredQuestId, $"{job} {e.Do} questLock {e.QuestLock}");
    }
});

// ---------- band 1-15 (GLA) ----------
Check("band_01_15_gla_lv1_fast_blade_only", () =>
{
    var s = Drive("GLA", 1, true, one, 20);
    Require(s.Count >= 5 && s.All(x => x.Ability is "gla.fast_blade"), "GLA Lv1: " + Seq(s));
});
Check("band_01_15_gla_lv5_combo_and_fight_or_flight_no_aoe", () =>
{
    var s = Drive("GLA", 5, true, three, 20);
    Require(Gcds(s, "gla.riot_blade") >= 2 && Gcds(s, "gla.fight_or_flight") >= 1 && Gcds(s, "gla.total_eclipse") == 0, "GLA Lv5 three mobs: " + Seq(s));
    var fb = s.FindIndex(x => x.Ability == "gla.fast_blade");
    Require(fb >= 0 && s.Skip(fb + 1).SkipWhile(x => x.Ability == "gla.fight_or_flight").First().Ability == "gla.riot_blade", "GLA Lv5 combo order: " + Seq(s));
});
Check("band_01_15_gla_lv10_two_mobs_total_eclipse_with_overlay_only", () =>
{
    var on = Drive("GLA", 10, true, two, 20);
    var off = Drive("GLA", 10, false, two, 20);
    Require(Gcds(on, "gla.total_eclipse") >= 5 && Gcds(on, "gla.fast_blade") == 0, "GLA Lv10 two mobs overlay: " + Seq(on));
    Require(Gcds(off, "gla.total_eclipse") == 0, "GLA Lv10 two mobs generated spec (threshold 3): " + Seq(off));
    var single = Drive("GLA", 10, true, one, 20);
    Require(Gcds(single, "gla.total_eclipse") == 0 && Gcds(single, "gla.riot_blade") >= 2, "GLA Lv10 one mob: " + Seq(single));
});

// ---------- band 16-30 (GLA) ----------
Check("band_16_30_gla_lv20_two_mobs_total_eclipse", () =>
{
    var on = Drive("GLA", 20, true, two, 20);
    Require(Gcds(on, "gla.total_eclipse") >= 5, "GLA Lv20 two mobs overlay: " + Seq(on));
});
Check("band_16_30_gla_lv28_rage_of_halone_combo_and_threshold_3_kept", () =>
{
    var two28 = Drive("GLA", 28, true, two, 24);
    Require(Gcds(two28, "gla.total_eclipse") == 0 && Gcds(two28, "gla.rage_of_halone") >= 2, "GLA Lv28 two mobs: " + Seq(two28));
    var gcd = two28.Where(x => x.Ability is "gla.fast_blade" or "gla.riot_blade" or "gla.rage_of_halone").Select(x => x.Ability).ToList();
    var i = gcd.IndexOf("gla.fast_blade");
    Require(i >= 0 && gcd.Count > i + 2 && gcd[i + 1] == "gla.riot_blade" && gcd[i + 2] == "gla.rage_of_halone", "GLA Lv28 combo order: " + string.Join(" ", gcd));
    var three28 = Drive("GLA", 28, true, three, 20);
    Require(Gcds(three28, "gla.total_eclipse") >= 5, "GLA Lv28 three mobs: " + Seq(three28));
});
Check("band_16_30_gla_lv20_shield_lob_out_of_reach_only_with_quest_65798", () =>
{
    var far = new[] { new CombatPoint(0, 12) };
    var withQuest = Drive("GLA", 20, true, far, 4);
    Require(withQuest.Any(x => x.Ability == "gla.shield_lob"), "GLA Lv20 target at 12 m with 65798: " + Seq(withQuest));
    var without = Drive("GLA", 20, true, far, 4, 65798);
    Require(!without.Any(x => x.Ability == "gla.shield_lob"), "GLA Lv20 target at 12 m without 65798: " + Seq(without));
    var near = Drive("GLA", 20, true, one, 20);
    Require(!near.Any(x => x.Ability == "gla.shield_lob"), "GLA Lv20 in melee never lobs: " + Seq(near));
});
Check("band_16_30_gla_lv20_fight_or_flight_waits_for_melee_reach", () =>
{
    var far = new[] { new CombatPoint(0, 12) };
    var on = Drive("GLA", 20, true, far, 6);
    Require(!on.Any(x => x.Ability == "gla.fight_or_flight"), "GLA Lv20 target at 12 m, overlay: " + Seq(on));
    var off = Drive("GLA", 20, false, far, 6);
    Require(off.Any(x => x.Ability == "gla.fight_or_flight"), "GLA Lv20 target at 12 m, generated spec (documents the change): " + Seq(off));
    var near = Drive("GLA", 20, true, one, 6);
    Require(near.Any(x => x.Ability == "gla.fight_or_flight"), "GLA Lv20 in melee, overlay: " + Seq(near));
});
Check("band_16_30_pld_lv30_spirits_within_only_with_quest_66591", () =>
{
    var with = Drive("PLD", 30, true, one, 40);
    Require(with.Any(x => x.Ability == "pld.spirits_within"), "PLD Lv30 with 66591: " + Seq(with));
    var without = Drive("PLD", 30, true, one, 40, 66591);
    Require(!without.Any(x => x.Ability == "pld.spirits_within"), "PLD Lv30 without 66591: " + Seq(without));
});

// ---------- band 31-50 (GLA unpromoted, PLD) ----------
Check("band_31_50_gla_lv45_two_mobs_no_aoe_three_mobs_aoe", () =>
{
    var two45 = Drive("GLA", 45, true, two, 20);
    Require(Gcds(two45, "gla.total_eclipse") == 0 && Gcds(two45, "gla.rage_of_halone") >= 2, "GLA Lv45 two mobs: " + Seq(two45));
    Require(!two45.Any(x => x.Ability.StartsWith("pld.", StringComparison.Ordinal)), "GLA Lv45 used a PLD action: " + Seq(two45));
    var three45 = Drive("GLA", 45, true, three, 20);
    Require(Gcds(three45, "gla.total_eclipse") >= 5, "GLA Lv45 three mobs: " + Seq(three45));
});
Check("band_31_50_pld_lv45_two_mobs_prominence_combo_only_with_quest_66593", () =>
{
    var on = Drive("PLD", 45, true, two, 20);
    Require(Gcds(on, "gla.total_eclipse") >= 3 && Gcds(on, "pld.prominence") >= 3, "PLD Lv45 two mobs with 66593: " + Seq(on));
    var gcd = on.Where(x => x.Ability is "gla.total_eclipse" or "pld.prominence").Select(x => x.Ability).ToList();
    Require(gcd.Zip(gcd.Skip(1)).All(p => p.First != p.Second), "PLD Lv45 AoE combo alternates: " + string.Join(" ", gcd));
    var off = Drive("PLD", 45, false, two, 20);
    Require(Gcds(off, "pld.prominence") == 0 && Gcds(off, "gla.total_eclipse") == 0, "PLD Lv45 two mobs generated spec: " + Seq(off));
    var noQuest = Drive("PLD", 45, true, two, 20, 66593);
    Require(Gcds(noQuest, "gla.total_eclipse") == 0 && Gcds(noQuest, "pld.prominence") == 0, "PLD Lv45 two mobs without 66593: " + Seq(noQuest));
});
Check("band_31_50_pld_lv50_single_target_uses_circle_of_scorn_and_spirits_within", () =>
{
    var s = Drive("PLD", 50, true, one, 40);
    Require(s.Any(x => x.Ability == "gla.circle_of_scorn") && s.Any(x => x.Ability == "pld.spirits_within") && Gcds(s, "gla.rage_of_halone") >= 3 &&
        Gcds(s, "gla.total_eclipse") == 0, "PLD Lv50 one mob: " + Seq(s));
});

foreach (var r in results) Console.WriteLine($"{(r.Passed ? "PASS" : "FAIL")} {r.Name}{(r.Passed ? "" : " :: " + r.Detail)}");
Console.WriteLine($"{results.Count(r => r.Passed)}/{results.Count} passed");
return results.All(r => r.Passed) ? 0 : 1;
