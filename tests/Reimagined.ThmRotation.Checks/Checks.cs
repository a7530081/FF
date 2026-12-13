using System.Text.Json;
using Reimagined.Combat;
using Reimagined.Runs;

/// <summary>
/// rotation-THM lane checks (THM 咒術士 Lv1-50 and BLM 黑魔道士 Lv30-50, original kit, automatic rotation). Headless engineering checks on
/// the rules engine with inert dummies; they say nothing about the client. Bands: 1-15, 16-30, 31-50, each with gate quests absent and
/// complete. Run: Reimagined.ThmRotation.Checks &lt;project-root&gt; [--with-0002].
/// </summary>
internal static class Checks
{
    const int Seconds = 90;
    const double IdleLimit = 4.0;   // seconds without a GCD in 90 s (planner latency and oGCD clips; the Lv35 stall measured 66-69 s)

    static readonly string[] BlmOnly = ["blm.ice_shift", "blm.manafont", "blm.freeze", "blm.thunder_iii", "blm.flare", "blm.umbral_soul"];

    public static int RunAll(SkillCatalog _, string project, bool with0002)
    {
        var failed = 0;
        void Check(string name, Action test)
        {
            try { test(); Console.WriteLine("PASS " + name); }
            catch (Exception error) { failed++; Console.WriteLine("FAIL " + name + ": " + error.Message); }
        }
        static void Require(bool condition, string message) { if (!condition) throw new InvalidOperationException(message); }

        var generated = JobData.LoadManifest(Path.Combine(project, "data/jobs"));
        var catalog = Overlays.Load(project);
        string Trace(Harness.Result r) => string.Join(" ", r.Rules.Select(s => s.Ability.Replace("thm.", "").Replace("blm.", "B.")));
        Harness.Result Drive(string job, int level, bool quests, int enemies = 1, bool wander = false) =>
            Harness.Drive(catalog, job, level, quests ? null : job == "BLM" ? [66609] : [], Seconds, false, enemies, wander: wander);
        // area lists start at the bracket's aoeMinTargets (derived spec choice, e.g. 4 at THM Lv12-13 and Lv20-25)
        int Pack(string job, int level) => Math.Max(3, catalog.Kits[job].Spec!.For(level)!.AoeMinTargets ?? 3);
        void Legal(Harness.Result r, string job, int level, bool quests)
        {
            foreach (var used in r.Rules.Select(s => s.Ability).Distinct())
            {
                var a = catalog.Ability(used);
                Require(r.Kit.Contains(used), $"{job} Lv{level}: used {used} outside the original kit");
                Require(a.MinPermanentLevel <= level, $"{job} Lv{level}: used {used} (Lv{a.MinPermanentLevel})");
                Require(catalog.Job(job).CanUseClassSkill(a), $"{job} Lv{level}: {used} not usable by {job}");
                Require(quests || a.RequiredQuestId == 0 || job == "BLM" && a.RequiredQuestId == 66609,
                    $"{job} Lv{level} without gate quests used {used} (quest {a.RequiredQuestId})");
            }
        }

        Check("overlay_loads_validates_and_keeps_thm_coverage_contiguous_1_to_100", () =>
        {
            foreach (var job in new[] { "THM", "BLM" })
            {
                var spec = catalog.Kits[job].Spec!;
                var expect = spec.Brackets[0].FromLevel;
                foreach (var b in spec.Brackets)
                {
                    Require(b.FromLevel == expect && b.ToLevel >= b.FromLevel, $"{job}: bracket {b.FromLevel}-{b.ToLevel} after Lv{expect - 1}");
                    expect = b.ToLevel + 1;
                }
                Require(expect == 101, $"{job}: brackets end at Lv{expect - 1}");
            }
            var thm = catalog.Kits["THM"].Spec!;
            foreach (var level in new[] { 35, 41, 42, 44, 45, 49, 50, 51 })
                Require(thm.For(level)!.Source?.Contains("rotation-THM") == true, $"THM Lv{level} is not the overlay bracket");
            Require(thm.For(34)!.Source == generated.Kits["THM"].Spec!.For(34)!.Source && thm.For(52)!.Source == generated.Kits["THM"].Spec!.For(52)!.Source,
                "THM brackets outside 35-51 changed");
            Require(thm.Brackets.SelectMany(b => b.Lists()).SelectMany(l => l.Item2).All(e => !BlmOnly.Contains(e.Do)), "THM overlay names a BLM-only action");
            var blm = catalog.Kits["BLM"].Spec!;
            foreach (var level in new[] { 40, 41, 42, 44, 45, 49 })
                Require(blm.For(level)!.Aoe.Any(e => e.Do == "thm.fire_ii" && e.When.Contains("gauge:umbralIce>=1")), $"BLM Lv{level} AoE lacks Fire II from ice");
            // the BLM overlay is a copy of generated brackets: a regenerated blm.json must fail here until make_overlays.py is rerun
            var note = StrategyConditions.ReadSpec(SpecOverlay.PathFor(Path.Combine(project, "data/jobs"), "blm")).Note ?? "";
            var hash = Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(
                File.ReadAllBytes(Path.Combine(project, "data/jobs/spec-rotations/blm.json")))).ToLowerInvariant();
            Require(note.Contains(hash), "overlays/blm.json was made from another blm.json (rerun work/e27/lanes/rotation-THM/make_overlays.py): " + hash);
            var count = thm.Brackets.Count;
            // a second Apply (hook registered and the checks applying again) gives the same brackets; the new entries must be re-validated
            // (ValidateSpec parses conditions in place: an unparsed entry would fire unconditionally), so the hook goes before ValidateSpec
            Require(SpecOverlay.Apply(thm, Path.Combine(project, "data/jobs"), "thm").Count == 0 && thm.Brackets.Count == count, "overlay is not idempotent");
            Require(StrategyConditions.ValidateSpec(catalog, catalog.Job("THM"), thm).Count == 0, "THM spec invalid after a second Apply");
        });

        Check("hook_is_default_off_behind_OF_THM_SPEC_OVERLAY_and_serves_only_thm_blm", () =>
        {
            var jobs = Path.Combine(project, "data/jobs");
            var saved = Environment.GetEnvironmentVariable("OF_THM_SPEC_OVERLAY");
            try
            {
                Environment.SetEnvironmentVariable("OF_THM_SPEC_OVERLAY", null);
                var off = JobData.LoadManifest(jobs);
                Require(off.Kits["THM"].Spec!.For(35)!.Source?.Contains("rotation-THM") != true, "overlay active without OF_THM_SPEC_OVERLAY=1");
                Environment.SetEnvironmentVariable("OF_THM_SPEC_OVERLAY", "1");
                var on = JobData.LoadManifest(jobs);
                var hooked = new string[] { "THM", "BLM" }.All(j => on.Kits[j].Spec is not null);
                // only meaningful when the 0003 hook is applied: then Lv35 must come from the overlay
                var hookApplied = File.ReadAllText(Path.Combine(project, "src/Reimagined.Runs/JobData.cs")).Contains("SpecOverlay.Apply(");
                Require(!hookApplied || on.Kits["THM"].Spec!.For(35)!.Source?.Contains("rotation-THM") == true, "hook applied but OF_THM_SPEC_OVERLAY=1 does not load the overlay");
                Require(hooked, "THM/BLM spec missing");
                Console.WriteLine($"  info: hook {(hookApplied ? "applied" : "not applied")}; THM Lv35 source with switch: {on.Kits["THM"].Spec!.For(35)!.Source}");
            }
            finally { Environment.SetEnvironmentVariable("OF_THM_SPEC_OVERLAY", saved); }
            foreach (var other in new[] { "ARC", "BRD", "GLA", "MRD", "CNJ" })
            {
                Require(!SpecOverlay.Jobs.Contains(other), $"SpecOverlay serves {other}");
                if (generated.Kits.TryGetValue(other, out var kit) && kit.Spec is { } spec)
                {
                    var before = spec.Brackets.Count;
                    Require(SpecOverlay.Apply(spec, jobs, other.ToLowerInvariant()).Count == 0 && spec.Brackets.Count == before, $"SpecOverlay changed {other}");
                }
            }
        });

        Check("band_1_15_thm_uses_only_owned_actions_never_idles_and_scathe_needs_65886", () =>
        {
            foreach (var level in new[] { 1, 2, 4, 6, 8, 10, 12, 14, 15 })
            foreach (var quests in new[] { false, true })
            {
                var r = Drive("THM", level, quests);
                Legal(r, "THM", level, quests);
                Require(r.IdleSeconds <= IdleLimit, $"THM Lv{level} q={quests}: idle {r.IdleSeconds:F1} s: {Trace(r)}");
                var used = r.Rules.Select(s => s.Ability).ToHashSet();
                Require(level != 1 || used.SetEquals(["thm.blizzard"]), "THM Lv1 (only 暴雪 142 is learnt) used " + string.Join(",", used));
                Require(level < 2 || used.Contains("thm.fire"), $"THM Lv{level} never cast 火焰 141");
                Require(level < 6 || used.Contains("thm.thunder"), $"THM Lv{level} never cast 雷電 144");
                if (level >= 12)
                {
                    var aoe = Drive("THM", level, quests, enemies: Pack("THM", level));
                    Require(aoe.Rules.Any(s => s.Ability == "thm.blizzard_ii"), $"THM Lv{level} three targets never cast 中暴雪 25793: {Trace(aoe)}");
                }
            }
            var withQuest = Drive("THM", 15, true, wander: true);
            var without = Drive("THM", 15, false, wander: true);
            Require(withQuest.Kit.Contains("thm.scathe") && withQuest.Rules.Any(s => s.Ability == "thm.scathe"), "THM Lv15 with 65886 never cast 崩潰 156 while moving");
            Require(withQuest.Rules.Where(s => s.Ability == "thm.scathe").All(s => s.Rule == "elemental.move.scathe"), "崩潰 used outside the moving rule");
            Require(!without.Kit.Contains("thm.scathe") && without.Rules.All(s => s.Ability != "thm.scathe"), "THM Lv15 without 65886 owns or casts 崩潰");
            Require(Drive("THM", 14, true, wander: true).Rules.All(s => s.Ability != "thm.scathe"), "THM Lv14 cast 崩潰 (Lv15 action)");
        });

        Check("band_16_30_thm_area_spells_by_level_and_quest_gated_manaward", () =>
        {
            foreach (var level in new[] { 18, 20, 26, 30 })
            foreach (var quests in new[] { false, true })
            {
                var r = Drive("THM", level, quests);
                Legal(r, "THM", level, quests);
                Require(r.IdleSeconds <= IdleLimit, $"THM Lv{level} q={quests}: idle {r.IdleSeconds:F1} s: {Trace(r)}");
                var aoe = Drive("THM", level, quests, enemies: Pack("THM", level));
                Legal(aoe, "THM", level, quests);
                Require(aoe.Rules.Any(s => s.Ability == "thm.fire_ii"), $"THM Lv{level} three targets never cast 中火焰 147: {Trace(aoe)}");
                Require(level < 26 || aoe.Rules.Any(s => s.Ability == "thm.thunder_ii"), $"THM Lv{level} three targets never cast 中雷電 7447");
                Require(level < 18 || r.Kit.Contains("caster.swiftcast"), $"THM Lv{level} kit lacks 即刻詠唱 7561");
                Require(level < 30 || r.Kit.Contains("thm.manaward") == quests, $"THM Lv30 魔法護盾 157 owned={r.Kit.Contains("thm.manaward")} with 65889={quests}");
            }
        });

        Check("band_31_50_thm_class_returns_to_ice_and_keeps_casting", () =>
        {
            foreach (var level in new[] { 35, 38, 42, 45, 50 })
            foreach (var quests in new[] { false, true })
            {
                var r = Drive("THM", level, quests);
                Legal(r, "THM", level, quests);
                Require(r.IdleSeconds <= IdleLimit, $"THM Lv{level} q={quests}: idle {r.IdleSeconds:F1} s: {Trace(r)}");
                Require(r.Rules.Count(s => s.Ability == "blm.fire_shift") >= 2 && r.Rules.Any(s => s.Ability == "thm.transpose") &&
                        r.Rules.Any(s => s.Ability == "thm.blizzard") && r.Rules.Any(s => s.Ability == "thm.thunder"),
                    $"THM Lv{level}: expected 大火焰 152 cycles with 星靈移位 149, 暴雪 142 and 雷電 144: {Trace(r)}");
                var aoe = Drive("THM", level, quests, enemies: Pack("THM", level));
                Legal(aoe, "THM", level, quests);
                var gcds = aoe.Rules.Count(s => s.Ability is not ("thm.transpose" or "caster.lucid_dreaming"));
                Require(aoe.Rules.Count(s => s.Ability == "thm.fire_ii") * 3 >= gcds, $"THM Lv{level} three targets stays in ice: {Trace(aoe)}");
            }
            var gap = Harness.Drive(generated, "THM", 35, null, Seconds);
            Console.WriteLine($"  info: JobData.LoadManifest catalog (overlay only if the hook is registered), THM Lv35: idle {gap.IdleSeconds:F1} s of {Seconds} s");
        });

        Check("band_31_50_blm_job_quest_gates_and_area_without_freeze", () =>
        {
            foreach (var level in new[] { 30, 35, 40, 42, 45, 50 })
            foreach (var quests in new[] { false, true })
            {
                var r = Drive("BLM", level, quests);
                Legal(r, "BLM", level, quests);
                Require(r.IdleSeconds <= IdleLimit, $"BLM Lv{level} q={quests}: idle {r.IdleSeconds:F1} s: {Trace(r)}");
                Require(!quests || level < 35 || r.Rules.Any(s => s.Ability == "blm.ice_shift"), $"BLM Lv{level} with 66610 never cast 大暴雪 154");
                Require(!quests || level < 45 || r.Rules.Any(s => s.Ability == "blm.thunder_iii"), $"BLM Lv{level} with 66612 never cast 大雷電 153");
                var aoe = Drive("BLM", level, quests, enemies: Pack("BLM", level));
                Legal(aoe, "BLM", level, quests);
                Require(!quests || level < 40 || level >= 50 || aoe.Rules.Any(s => s.Ability == "blm.freeze"), $"BLM Lv{level} with 66611 never cast 冰寒 159");
                Require(!quests || level < 50 || aoe.Rules.Any(s => s.Ability == "blm.flare"), $"BLM Lv{level} with 66614 never cast 火光 162");
                if (!quests && level >= 35)
                    Require(aoe.Rules.Any(s => s.Ability == "thm.fire_ii"), $"BLM Lv{level} without 冰寒 stays in ice on three targets: {Trace(aoe)}");
            }
        });

        Check("value_parity_thm_blm_lv1_50_against_tc_sheet_extract", () =>
        {
            var problems = Parity.Compare(catalog, project);
            Require(problems.Count == 0, string.Join(" | ", problems));
        });

        if (with0002)
            Check("patch_0002_spec_fire_iii_entry_is_aimed_at_the_enemy", () =>
            {
                var r = Harness.Drive(catalog, "THM", 35, null, 8);
                Require(r.Rules.FirstOrDefault()?.Rule == "spec.st" && r.Rules[0].Ability == "blm.fire_shift",
                    "THM Lv35 at full MP: first rule " + r.Rules.FirstOrDefault());
            });
        else Console.WriteLine("SKIP patch_0002_spec_fire_iii_entry_is_aimed_at_the_enemy (run with --with-0002 after applying 0002)");

        Console.WriteLine(failed == 0 ? "ALL PASS" : failed + " FAILED");
        return failed;
    }
}

/// <summary>Loads the catalog and applies the THM/BLM overlays exactly as the JobData hook would (idempotent if the hook is registered).</summary>
internal static class Overlays
{
    public static SkillCatalog Load(string project)
    {
        var jobs = Path.Combine(project, "data/jobs");
        var catalog = JobData.LoadManifest(jobs);
        var errors = new List<string>();
        foreach (var job in new[] { "THM", "BLM" })
        {
            var spec = catalog.Kits[job].Spec!;
            errors.AddRange(SpecOverlay.Apply(spec, jobs, job));
            errors.AddRange(StrategyConditions.ValidateSpec(catalog, catalog.Job(job), spec));
        }
        if (errors.Count > 0) throw new InvalidOperationException("overlay: " + string.Join("; ", errors));
        return catalog;
    }
}

/// <summary>
/// Numbers the engine uses for THM/BLM actions learnt by Lv50 against data/jobs/generated/{thm,blm}/actions.json (read from the local TC
/// Action sheet and the SeString-evaluated description at each level bracket): potency, damage-over-time potency and seconds, cast seconds,
/// MP cost (PrimaryCostType 3), recast of off-GCD actions.
/// </summary>
internal static class Parity
{
    static double? Num(AbilityDefinition a, string key) => a.Gameplay.ValueKind == JsonValueKind.Object && a.Gameplay.TryGetProperty(key, out var v) &&
        v.ValueKind == JsonValueKind.Number ? v.GetDouble() : null;
    static bool Transition(AbilityDefinition a) => a.Category == AbilityCategory.Innate && ((Num(a, "grantsAstralFire") ?? 0) > 0 || (Num(a, "grantsUmbralIce") ?? 0) > 0);

    public static List<string> Compare(SkillCatalog catalog, string project)
    {
        var problems = new List<string>();
        foreach (var job in new[] { "thm", "blm" })
        {
            using var doc = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(project, "data/jobs/generated", job, "actions.json")));
            foreach (var action in doc.RootElement.GetProperty("actions").EnumerateArray())
            {
                var sheet = action.GetProperty("sheet");
                var unlock = sheet.GetProperty("unlockLevel").ValueKind == JsonValueKind.Number ? sheet.GetProperty("unlockLevel").GetInt32() : 0;
                if (unlock is < 1 or > 50) continue;
                var id = action.GetProperty("id").GetInt32();
                foreach (var a in catalog.Abilities.Where(a => a.SourceActionIds.Contains(id) && a.JobIds.Contains(job.ToUpperInvariant())))
                {
                    var tag = $"{job.ToUpperInvariant()} {id} {action.GetProperty("name").GetString()} ({a.Id})";
                    var gcd = sheet.GetProperty("gcd").GetBoolean();
                    // utilities (no potency, not a transition: 靈極魂 16506, 催眠 25880) take the engine's utility path, which has no cast
                    if (gcd && (Num(a, "potency") > 0 || Transition(a) || catalog.TryLevelValue(job.ToUpperInvariant(), a.Id, "potency", unlock, out _)))
                    {
                        var cast = Num(a, "castSeconds") ?? (Transition(a) ? 3.5 : 2);   // engine defaults, Casting.cs CastDuration
                        if (Math.Abs(cast - sheet.GetProperty("castSeconds").GetDouble()) > 1e-6) problems.Add($"{tag} cast {cast} != sheet {sheet.GetProperty("castSeconds").GetDouble()}");
                    }
                    else if (sheet.GetProperty("recastSeconds").GetDouble() > 0)
                    {
                        var recast = Num(a, "cooldownSeconds");
                        if (a.Gameplay.TryGetProperty("cooldownByPermanentLevel", out var byLevel))
                            foreach (var p in byLevel.EnumerateObject().Where(p => int.Parse(p.Name) <= 50)) recast = p.Value.GetDouble();
                        if (recast is { } r && Math.Abs(r - sheet.GetProperty("recastSeconds").GetDouble()) > 1e-6)
                            problems.Add($"{tag} recast {r} != sheet {sheet.GetProperty("recastSeconds").GetDouble()}");
                    }
                    if (sheet.GetProperty("primaryCost") is { ValueKind: JsonValueKind.Object } cost && cost.GetProperty("type").GetInt32() == 3)
                    {
                        var mp = cost.GetProperty("value").GetInt32() * 100;
                        if ((Num(a, "manaCost") ?? 0) != mp) problems.Add($"{tag} MP {Num(a, "manaCost")} != sheet {mp}");
                    }
                    foreach (var bracket in action.GetProperty("parsed").GetProperty("levelBrackets").EnumerateArray())
                    {
                        var from = bracket.GetProperty("fromLevel").GetInt32();
                        if (from > 50) continue;
                        var values = bracket.GetProperty("values");
                        double? Engine(string key, double? fallback) =>
                            catalog.TryLevelValue(job.ToUpperInvariant(), a.Id, key, from, out var v) ? v : Num(a, key) ?? fallback;
                        foreach (var (key, fallback) in new[] { ("potency", Transition(a) ? 290.0 : (double?)null), ("dotPotency", null) })
                            if (values.TryGetProperty(key, out var sv) && sv.GetProperty("value").ValueKind == JsonValueKind.Number &&
                                Engine(key, fallback) is var ev && ev != sv.GetProperty("value").GetDouble())
                                problems.Add($"{tag} Lv{from} {key} {ev} != sheet {sv.GetProperty("value").GetDouble()}");
                        if (values.TryGetProperty("duration.雷屬性持續傷害", out var dot) && Num(a, "dotSeconds") is { } ds && ds != dot.GetProperty("value").GetDouble())
                            problems.Add($"{tag} Lv{from} dotSeconds {ds} != sheet {dot.GetProperty("value").GetDouble()}");
                    }
                }
            }
        }
        return problems;
    }
}
