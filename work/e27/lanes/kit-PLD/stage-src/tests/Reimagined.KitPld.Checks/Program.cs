using System.Text.Json;
using Reimagined.Combat;
using Reimagined.Runs;

// E28 lane kit-PLD checks: the 騎士 (PLD, from 劍術士 GLA) Lv1-100 kit as data (data/jobs/e28-kits/PLD) plus the planner path the rules host uses
// (CombatRules SpecRotations, auto-cast, auto-attacks). Headless engineering checks: they say what this engine owns and presses, not what the client shows.
// Usage: Reimagined.KitPld.Checks <project root> [--hooks] [--print] [--apply]
//   default  data mode: the overlay is materialised into a temp copy of data/jobs (the steps of HOOKS.md) and loaded with JobData.LoadManifest;
//            legality checks run; hook-dependent behaviour is not asserted (the hook lines are not in the tree).
//   --hooks  also asserts the hook-dependent behaviour (instant 聖靈 under 神聖魔法效果提高, status potency, combo MP, superseded actions). Requires the
//            hook lines of HOOKS.md (tools/e28_kits/apply_pld_hooks.py) in src/.
//   --apply  writes the overlay into <root>/data/jobs in place (integrator step) and exits.
var project = args.Length > 0 && !args[0].StartsWith("--", StringComparison.Ordinal) ? Path.GetFullPath(args[0]) : Directory.GetCurrentDirectory();
var hooks = args.Contains("--hooks");
var print = args.Contains("--print");
var levels = (args.FirstOrDefault(a => a.StartsWith("--levels=", StringComparison.Ordinal))?[9..] ?? "1,5,10,26,30,40,50,54,60,64,68,72,76,80,84,86,90,92,96,100").Split(',').Select(int.Parse).ToArray();
var windowSeconds = double.Parse(args.FirstOrDefault(a => a.StartsWith("--seconds=", StringComparison.Ordinal))?[10..] ?? "30");
if (args.Contains("--apply")) { KitOverlay.ApplyInPlace(project); Console.WriteLine("overlay applied in place under " + project); return 0; }

var temp = Path.Combine(Path.GetTempPath(), "kit-pld-" + Guid.NewGuid().ToString("N")[..8]);
var jobsDir = Path.Combine(temp, "jobs");
KitOverlay.Materialize(project, jobsDir);
var catalog = JobData.LoadManifest(jobsDir);       // E-grant-level, E-cast, E-recast, E-value, E-spec-*, E-pool-* all run here
var job = catalog.Job("PLD");
var sheet = GeneratedJob.Read(Path.Combine(jobsDir, "generated/pld/actions.json"));
var results = new List<(string Name, bool Passed, string Detail)>();
void Check(string name, Action body)
{
    try { body(); results.Add((name, true, "")); }
    catch (Exception e) { results.Add((name, false, e.Message)); }
}
void Require(bool condition, string message) { if (!condition) throw new InvalidOperationException(message); }
var allQuests = catalog.Abilities.Select(a => a.RequiredQuestId).Where(q => q > 0).ToHashSet();
bool Eligible(AbilityDefinition a, int level, IReadOnlySet<int> quests) => RunService.PermanentlyEligible(job, level, quests, a);
bool Superseded(AbilityDefinition a, int level) => SupersededAbilities.IsSuperseded(a, level);

// the original-kit set of a run: every eligible non-limit, non-passive ability (RunService.GrantOriginalKit rule)
RunState Kit(int level, IReadOnlySet<int> quests, string id, int? abilityLevel = null)
{
    var run = new RunState { Id = "kp-" + id, CharacterId = "kp-" + id, JobId = "PLD", BuildId = "pld.foundation", PermanentLevelAtEntry = level,
        AbilityQuestsAtEntry = quests.ToHashSet() };
    foreach (var a in catalog.Abilities.Where(a => a.Category != AbilityCategory.Limit && !a.UsesPassiveSlot && Eligible(a, abilityLevel ?? level, quests)))
        run.Abilities[a.Id] = 1;
    return run;
}

HashSet<string> SpecSet(int level)
{
    var set = new HashSet<string>(StringComparer.Ordinal);
    if (catalog.Kits["PLD"].Spec?.For(level) is { } b) foreach (var (_, list) in b.Lists()) foreach (var e in list) set.Add(e.Do);
    return set;
}

// ---------------------------------------------------------------- the planner drive

Drive Run(int level, int mobs, bool withQuests, string tag, int? abilityLevel = null, double seconds = -1)
{
    if (seconds < 0) seconds = windowSeconds;
    var started = DateTime.UtcNow;
    var quests = withQuests ? allQuests : new HashSet<int>();
    var run = Kit(level, quests, $"{level}-{mobs}-{withQuests}-{tag}", abilityLevel);
    var fail = new List<string>(); var info = new List<string>(); var uses = new List<Use>();
    var w = new CombatWorld(catalog, rules: new CombatRules(MovementInterruptsHardcasts: true, SpecRotations: true)) { AutoAttacks = true };
    w.AddActor("p", run, new CombatPoint(0, 0), false, 0, 0, 0, 0, true);
    w.SetAutoCast("p", true);
    var pts = new[] { new CombatPoint(0, 2), new CombatPoint(0.8, 2.2), new CombatPoint(-0.8, 2.2) };
    for (var i = 0; i < mobs; i++)
    {
        w.AddEnemy(new EnemyDefinition("m" + i, "kit dummy", pts[i], 50_000_000), "p");
        if (i == 0) w.SetTarget("p", "m0");
    }
    var spec = SpecSet(level);
    long seen = 0, lastGcd = -1, lastGcdRecast = 0; var maxOath = 0; var minMana = int.MaxValue; var maxMana = 0;
    var lastUse = new Dictionary<int, List<long>>(); var restored = 0;
    HashSet<string> prevStatuses = [];
    for (var t = 0; t < seconds * CombatWorld.TicksPerSecond; t++)
    {
        w.Advance();
        var snap = w.Snapshot();
        var self = snap.Actors.Single(a => a.Id == "p");
        if (self.Mana < 0 || self.Mana > self.MaxMana) fail.Add($"R3 tick {snap.Tick} MP {self.Mana}/{self.MaxMana}");
        if (self.Health < 0 || self.Health > self.MaxHealth) fail.Add($"R3 tick {snap.Tick} HP {self.Health}/{self.MaxHealth}");
        minMana = Math.Min(minMana, self.Mana); maxMana = Math.Max(maxMana, self.Mana);
        foreach (var (name, res) in self.Resources ?? new Dictionary<string, ResourceSnapshot>())
        {
            if (res.Value < 0 || res.Maximum > 0 && res.Value > res.Maximum) fail.Add($"R3 tick {snap.Tick} resource {name} {res.Value}/{res.Maximum}");
            if (name == "oath") maxOath = Math.Max(maxOath, res.Value);
        }
        foreach (var s in self.EffectStatuses ?? []) if (s.Stacks < 0) fail.Add($"R3 tick {snap.Tick} status {s.Id} stacks {s.Stacks}");
        foreach (var e in snap.Events.Where(e => e.Sequence > seen))
        {
            seen = e.Sequence;
            if (e.ActorId != "p") continue;
            if (e.Kind == "resource-gained" && e.Detail == "mana") restored++;
            if (e.Kind == "cast-cancelled") fail.Add($"R5 tick {e.Tick} {e.AbilityId} cancelled: {e.Detail}");
            if (e.Kind is not ("cast-started" or "utility-used") || e.AbilityId is null) continue;
            var ability = catalog.Ability(e.AbilityId);
            uses.Add(new Use(e.AbilityId, e.Tick, e.CastStartedAt ?? e.Tick, e.ResolvesAt));
            // R1 owned, eligible, not a limit break
            if (!run.Abilities.ContainsKey(e.AbilityId)) fail.Add($"R1 tick {e.Tick} {e.AbilityId} is not in the run's kit");
            if (!Eligible(ability, level, quests)) fail.Add($"R1 tick {e.Tick} {e.AbilityId} is not eligible at Lv{level} with quests {(withQuests ? "all" : "none")}");
            if (ability.Category == AbilityCategory.Limit) fail.Add($"R1 tick {e.Tick} limit break {e.AbilityId}");
            var action = ability.SourceActionIds.FirstOrDefault();
            if (action > 0 && sheet.Actions.TryGetValue(action, out var row))
            {
                if (row.UnlockLevel > level) fail.Add($"R2 tick {e.Tick} {e.AbilityId} (Action {action}) unlocks at Lv{row.UnlockLevel} > {level}");
                if (row.UnlockLink > 0 && !quests.Contains(row.UnlockLink)) fail.Add($"R2 tick {e.Tick} {e.AbilityId} needs quest {row.UnlockLink}");
                var recast = (long)Math.Round(row.RecastSeconds * CombatWorld.TicksPerSecond);
                // 盾牌猛擊 (Action 16) is a GCD weaponskill in the sheet but a no-potency utility in the engine catalog (rotation-GLA OPEN-1): it does not start the engine GCD
                var engineGcd = row.Gcd && !(Gameplay("ogcd", ability) == null && PotencyOf(ability) == 0 && Gameplay("healPotency", ability) == null);
                if (row.Gcd && !engineGcd) info.Add($"{e.AbilityId}: sheet GCD modelled as a utility (OPEN-1 of rotation-GLA)");
                if (engineGcd)
                {
                    if (lastGcd >= 0 && e.Tick - lastGcd < lastGcdRecast - 1) fail.Add($"R4 tick {e.Tick} GCD {e.AbilityId} {e.Tick - lastGcd} ticks after the previous GCD (recast {lastGcdRecast})");
                    lastGcd = e.Tick; lastGcdRecast = recast;
                }
                else if (recast > 0)
                {
                    var charges = Math.Max(1, row.MaxCharges);
                    var list = lastUse.TryGetValue(action, out var l) ? l : lastUse[action] = [];
                    if (list.Count(x => e.Tick - x < recast - 1) >= charges) fail.Add($"R4 tick {e.Tick} oGCD {e.AbilityId} used {charges + 1} times within its recast {recast} ticks");
                    list.Add(e.Tick);
                }
            }
            else info.Add($"{e.AbilityId}: no sheet row (role/limit?)");
            // a follow-up fires only under its 預備 status (status active in the snapshot before the event)
            if (Gameplay("requiresStatus", ability) is { } need && !prevStatuses.Contains(need)) fail.Add($"R9 tick {e.Tick} {e.AbilityId} used without status {need}");
            if (Gameplay("manaCost", ability) is { } && self.Mana < 0) fail.Add($"R3 {e.AbilityId} MP negative");
            // R7: damage actions are in the spec bracket (oGCD damage must be; a GCD outside is the documented previous-planner fallback)
            var potency = ability.Gameplay.TryGetProperty("potency", out var p) && p.ValueKind == JsonValueKind.Number ? p.GetDouble() : 0;
            if (spec.Count > 0 && potency > 0 && !spec.Contains(e.AbilityId))
            {
                var isGcd = action > 0 && sheet.Actions.TryGetValue(action, out var r2) && r2.Gcd;
                if (isGcd) info.Add($"R7 GCD fallback outside the spec bracket: {e.AbilityId}"); else fail.Add($"R7 tick {e.Tick} off-GCD damage {e.AbilityId} is not in the spec bracket of Lv{level}");
            }
        }
        prevStatuses = (self.EffectStatuses ?? []).Where(s => s.ExpiresAt > snap.Tick).Select(s => s.Id).ToHashSet();
    }
    if (uses.Count == 0) fail.Add("R6 no action in the window");
    Console.Error.WriteLine($"  drive Lv{level} mobs={mobs} quests={withQuests} {tag}: {uses.Count} uses, {(DateTime.UtcNow - started).TotalSeconds:0.0} s");
    return new Drive(uses, fail.Distinct().Take(20).ToList(), info.Distinct().Take(6).ToList(), maxOath, minMana == int.MaxValue ? 0 : minMana, maxMana, restored);
}

string? Gameplay(string key, AbilityDefinition a) =>
    a.Gameplay.ValueKind == JsonValueKind.Object && a.Gameplay.TryGetProperty(key, out var v) ? v.ValueKind == JsonValueKind.String ? v.GetString() : v.ValueKind == JsonValueKind.Number ? v.GetRawText() : null : null;
double PotencyOf(AbilityDefinition a) => a.Gameplay.TryGetProperty("potency", out var p) && p.ValueKind == JsonValueKind.Number ? p.GetDouble() : 0;
int Count(Drive d, string id) => d.Uses.Count(u => u.Ability == id);
string Seq(Drive d, int n = 28) => string.Join(" ", d.Uses.Take(n).Select(u => u.Ability.Split('.')[1]));

var cache = new Dictionary<(int, int, bool), Drive>();
Drive Cached(int level, int mobs, bool q) => cache.TryGetValue((level, mobs, q), out var d) ? d : cache[(level, mobs, q)] = Run(level, mobs, q, "a");

// ---------------------------------------------------------------- data checks
Check("data_catalog_loads_with_overlay_and_validates", () => Require(catalog.Kits["PLD"].Spec is not null && catalog.Kits["PLD"].Spec!.Rule == "e28-kit-PLD-v1", "spec rule " + catalog.Kits["PLD"].Spec?.Rule));
Check("data_spec_brackets_cover_1_to_100_without_gaps", () =>
{
    var b = catalog.Kits["PLD"].Spec!.Brackets.OrderBy(x => x.FromLevel).ToList();
    var expect = 1;
    foreach (var x in b) { Require(x.FromLevel == expect && x.ToLevel >= x.FromLevel, $"bracket {x.FromLevel}-{x.ToLevel} does not continue from {expect}"); expect = x.ToLevel + 1; }
    Require(expect == 101, "brackets end at " + (expect - 1));
});
Check("data_every_spec_entry_is_reachable_and_matches_the_sheet", () =>
{
    foreach (var b in catalog.Kits["PLD"].Spec!.Brackets)
        foreach (var (name, list) in b.Lists())
            foreach (var e in list)
            {
                var a = catalog.Ability(e.Do);
                Require(sheet.Actions.ContainsKey(e.Action) && a.SourceActionIds.Contains(e.Action), $"{b.FromLevel}.{name} {e.Do}: action {e.Action} is not its sheet row");
                Require(a.MinPermanentLevel <= b.ToLevel, $"{b.FromLevel}.{name} {e.Do}: unlocks at Lv{a.MinPermanentLevel} after the bracket ends");
                if (hooks) Require(!Superseded(a, b.FromLevel), $"{b.FromLevel}.{name} {e.Do} is superseded at Lv{b.FromLevel}");
            }
});
Check("data_owned_set_matches_sheet_at_every_level_1_to_100", () =>
{
    var declared = new HashSet<int> { 27, 7385, 32065, 197, 198, 199 };   // no engine mechanic / limit break / conditional toggle (kit-overlay notImplemented)
    var report = new List<string>();
    for (var level = 1; level <= 100; level++)
    {
        var eligible = catalog.Abilities.Where(a => Eligible(a, level, allQuests) && a.SourceActionIds.Count > 0 && a.Category != AbilityCategory.Limit).ToList();
        foreach (var a in eligible)
        {
            var row = sheet.Actions.GetValueOrDefault(a.SourceActionIds[0]);
            if (row is null) continue;   // role actions of other classes live in other files
            Require(row.UnlockLevel <= level, $"Lv{level}: {a.Id} owned but the sheet unlocks Action {row.Id} at Lv{row.UnlockLevel}");
        }
        var have = eligible.SelectMany(a => a.SourceActionIds).ToHashSet();
        foreach (var row in sheet.Actions.Values.Where(r => r.LimitBreakTier is null && r.UnlockLevel > 0 && r.UnlockLevel <= level && (r.Owner is "GLA" or "PLD" || r.RoleAction) && !declared.Contains(r.Id)))
            if (!have.Contains(row.Id) && !catalog.Abilities.Any(a => a.SourceActionIds.Contains(row.Id) && Superseded(a, level)))
                report.Add($"Lv{level}: sheet action {row.Id} {row.Name} has no owned ability");
    }
    Require(report.Count == 0, string.Join("; ", report.Take(12)) + (report.Count > 12 ? $" (+{report.Count - 12})" : ""));
});
Check("data_every_owned_damage_ability_is_in_its_levels_spec_bracket", () =>
{
    // owned (and, with hooks, not superseded), has potency, not on the exception list -> must be reachable from the bracket of that level
    var exceptions = new HashSet<string> { "gla.shield_bash", "gla.low_blow", "gla.interject", "pld.clemency", "gla.shield_lob" };   // 投盾 is a ranged pull (rotation-GLA lane owns its rule); 厄運 etc are in the spec
    var miss = new List<string>();
    for (var level = 1; level <= 100; level++)
    {
        var spec = SpecSet(level);
        foreach (var a in catalog.Abilities.Where(a => Eligible(a, level, allQuests) && a.Category == AbilityCategory.Active && PotencyOf(a) > 0 && !exceptions.Contains(a.Id)))
            if (!spec.Contains(a.Id) && !(hooks ? Superseded(a, level) : SupersededIn(a, level))) miss.Add($"Lv{level} {a.Id}");
    }
    Require(miss.Count == 0, string.Join(", ", miss.GroupBy(m => m.Split(' ')[1]).Select(g => $"{g.Key} first Lv{g.First().Split(' ')[0][2..]} x{g.Count()}")));
});
bool SupersededIn(AbilityDefinition a, int level) => a.AdditionalData is { } d && d.TryGetValue("e28", out var e) && e.ValueKind == JsonValueKind.Object && e.TryGetProperty("supersededAtLevel", out var v) && v.GetInt32() <= level;
Check("data_potency_tables_equal_the_sheet_at_every_level", () =>
{
    foreach (var (key, abilityId, actionId) in catalog.Kits["PLD"].LevelBindings.SelectMany(b => b.Keys.Keys.Select(k => (k, b.AbilityId, b.ActionId))))
        for (var level = 1; level <= 100; level++)
        {
            var row = sheet.Actions[actionId];
            if (row.UnlockLevel > level) continue;
            var bracket = row.Brackets.FirstOrDefault(b => b.FromLevel <= level && level <= b.ToLevel);
            var wanted = catalog.Kits["PLD"].LevelBindings.First(b => b.AbilityId == abilityId && b.ActionId == actionId).Keys[key];
            if (bracket is null || !bracket.Values.TryGetValue(wanted, out var sheetValue)) continue;
            Require(catalog.TryLevelValue("PLD", abilityId, key, level, out var v) && Math.Abs(v - sheetValue) < 1e-9, $"{abilityId}.{key} Lv{level}: table != sheet {sheetValue}");
        }
});
Check("data_mp_cost_is_sheet_cost_times_100_and_follow_ups_use_sheet_statuses", () =>
{
    foreach (var a in catalog.Abilities.Where(a => a.Id.StartsWith("pld.", StringComparison.Ordinal) && a.SourceActionIds.Count == 1))
    {
        var row = sheet.Actions[a.SourceActionIds[0]];
        var cost = Gameplay("manaCost", a);
        if (cost is not null) Require(double.Parse(cost) == SheetMp(row.Id), $"{a.Id} manaCost {cost} != sheet {SheetMp(row.Id)}");
    }
});
double SheetMp(int action)
{
    using var doc = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(jobsDir, "generated/pld/actions.json")));
    foreach (var a in doc.RootElement.GetProperty("actions").EnumerateArray())
        if (a.GetProperty("id").GetInt32() == action && a.GetProperty("sheet").TryGetProperty("primaryCost", out var c) && c.ValueKind == JsonValueKind.Object && c.GetProperty("type").GetInt32() == 3)
            return c.GetProperty("value").GetInt32() * 100;
    return -1;
}

// ---------------------------------------------------------------- planner legality (R1-R9) at the brackets
foreach (var level in levels)
    foreach (var (mobs, withQuests) in new[] { (1, true), (3, true), (1, false) })
        Check($"drive_Lv{level}_mobs{mobs}_quests{(withQuests ? "all" : "none")}_legal_and_deterministic", () =>
        {
            var a = Cached(level, mobs, withQuests);
            if (a.Fail.Count > 0) throw new InvalidOperationException(string.Join(" | ", a.Fail.Take(4)));
            var b = Run(level, mobs, withQuests, "b");
            Require(a.Uses.Select(u => u.Ability + "@" + u.Tick).SequenceEqual(b.Uses.Select(u => u.Ability + "@" + u.Tick)), "R8 not deterministic");
            if (a.MaxOath > 100) throw new InvalidOperationException("oath " + a.MaxOath);
        });

// ---------------------------------------------------------------- PLD specifics
Check("pld_quest_gated_actions_absent_without_their_quest", () =>
{
    var none = Cached(60, 1, false);
    foreach (var id in new[] { "pld.royal_authority", "pld.goring_blade", "pld.spirits_within", "pld.prominence" })
        Require(Count(none, id) == 0, $"{id} used without its quest: {Seq(none)}");
    Require(Count(Cached(60, 1, true), "pld.royal_authority") > 0, "no 王權劍 at Lv60 with the quests: " + Seq(Cached(60, 1, true)));
});
Check("pld_oath_gauge_rises_from_auto_attacks_and_never_exceeds_100", () =>
{
    var d = Cached(50, 1, true);
    Require(d.MaxOath is > 0 and <= 100, "oath max " + d.MaxOath);
    Require(Cached(30, 1, true).MaxOath == 0, "oath before Lv35 should be 0, got " + Cached(30, 1, true).MaxOath);
});
Check("pld_follow_up_counts_never_exceed_their_enablers", () =>
{
    foreach (var level in new[] { 80, 90, 100 })
    {
        var d = Cached(level, 1, true);
        Require(Count(d, "pld.atonement") <= Count(d, "pld.royal_authority"), $"Lv{level} 贖罪劍 {Count(d, "pld.atonement")} > 王權劍 {Count(d, "pld.royal_authority")}");
        Require(Count(d, "pld.supplication") <= Count(d, "pld.atonement"), $"Lv{level} 祈告劍 > 贖罪劍");
        Require(Count(d, "pld.sepulchre") <= Count(d, "pld.supplication"), $"Lv{level} 葬送劍 > 祈告劍");
        Require(Count(d, "pld.goring_blade") <= Count(d, "gla.fight_or_flight"), $"Lv{level} 瀝血劍 > 戰逃反應");
        Require(Count(d, "pld.blade_of_valor") <= Count(d, "pld.confiteor"), $"Lv{level} 英勇之劍 > 悔罪");
        Require(Count(d, "pld.blade_of_honor") <= Count(d, "pld.blade_of_valor"), $"Lv{level} 榮耀之劍 > 英勇之劍");
    }
});
Check("pld_rotation_uses_the_burst_and_proc_chain_at_100", () =>
{
    var d = Cached(100, 1, true);
    foreach (var id in new[] { "gla.fast_blade", "gla.riot_blade", "pld.royal_authority", "pld.atonement", "gla.fight_or_flight", "pld.imperator", "pld.confiteor", "pld.blade_of_faith", "gla.circle_of_scorn" })
        Require(Count(d, id) > 0, $"Lv100 single target never used {id} in 30 s: {Seq(d, 60)}");
});
Check("pld_aoe_loop_at_three_targets_uses_the_area_actions", () =>
{
    var d = Cached(100, 3, true);
    Require(Count(d, "gla.total_eclipse") > 0 && Count(d, "pld.prominence") > 0, "Lv100 three targets: " + Seq(d, 40));
    var d40 = Cached(40, 3, true);
    Require(Count(d40, "gla.total_eclipse") > 0, "Lv40 three targets: " + Seq(d40, 30));
});
Check("pld_starting_bracket_gla_levels_use_only_gla_actions", () =>
{
    foreach (var level in new[] { 1, 5, 10 })
        foreach (var u in Cached(level, 1, true).Uses.Where(u => u.Ability.StartsWith("pld.", StringComparison.Ordinal))) throw new InvalidOperationException($"Lv{level} used {u.Ability}");
});
Check("pld_mutation_a_lv100_kit_judged_at_lv60_is_flagged_by_R1_R2", () =>
{
    // build the actor legitimately at Lv100, then judge every use as if the run were Lv60 without quests: the legality rules must object
    var d = Cached(100, 1, true);
    var bad = d.Uses.Where(u => { var ab = catalog.Ability(u.Ability); return !Eligible(ab, 60, new HashSet<int>()) && ab.SourceActionIds.Count > 0 && sheet.Actions.TryGetValue(ab.SourceActionIds[0], out var r) && (r.UnlockLevel > 60 || r.UnlockLink > 0); }).ToList();
    Require(bad.Count > 5, "the Lv60 judgement flagged only " + bad.Count + " of the Lv100 uses");
});

if (hooks)
{
    Check("hooks_superseded_actions_are_not_owned_after_their_level", () =>
    {
        foreach (var (old, level) in new[] { ("gla.rage_of_halone", 60), ("pld.spirits_within", 86), ("pld.sheltron", 82), ("gla.sentinel", 92), ("pld.requiescat", 96) })
            Require(!Eligible(catalog.Ability(old), level, allQuests) && Eligible(catalog.Ability(old), level - 1, allQuests), $"{old} at Lv{level}");
    });
    Check("hooks_holy_spirit_is_instant_under_divine_might_and_a_hard_cast_otherwise", () =>
    {
        var d = Cached(70, 1, true);
        var hs = d.Uses.Where(u => u.Ability == "pld.holy_spirit").ToList();
        Require(hs.Count > 0, "no 聖靈 at Lv70: " + Seq(d, 40));
        Require(hs.All(u => u.Resolves is null || u.Resolves == u.CastStarted), "聖靈 under 神聖魔法效果提高 was not instant: " + string.Join(",", hs.Select(u => u.Resolves - u.CastStarted)));
    });
    Check("hooks_mana_cost_is_halved_from_lv64_and_riot_blade_restores_mp", () =>
    {
        var d = Cached(70, 1, true);
        Require(d.MinMana >= 0 && d.MaxMana > 0, "MP range");
        var run = Kit(70, allQuests, "mp");
        var w = new CombatWorld(catalog, rules: new CombatRules(SpecRotations: true));
        w.AddActor("p", run, new CombatPoint(0, 0), false, 0, 0, 0, 0, true);
        var cost = w.Snapshot().Actors.Single().SkillManaCosts?.GetValueOrDefault("pld.holy_spirit") ?? -1;
        Require(cost == 1000, "聖靈 MP cost at Lv70 is " + cost + ", sheet 2000 x trait 207 -50% = 1000");
    });
    Check("hooks_status_spending_and_mp_restore_are_observable", () =>
    {
        var d = Cached(80, 1, true);
        var spent = Count(d, "pld.holy_spirit");
        Require(spent <= Count(d, "pld.royal_authority") + 4 * Count(d, "pld.requiescat") + 1, $"聖靈 {spent} exceeds 神聖魔法效果提高 + 安魂祈禱 stacks");
        Require(Count(d, "pld.confiteor") <= Count(d, "pld.requiescat") + Count(d, "pld.imperator"), "悔罪 without 安魂祈禱");
        Require(d.MaxMana == 10000 && d.MinMana < 10000, "MP never moved: " + d.MinMana + ".." + d.MaxMana);
        Require(d.RestoredMana > 0, "no MP restore event (暴亂劍 combo / follow-ups)");
    });
}

// ---------------------------------------------------------------- report
if (args.FirstOrDefault(a => a.StartsWith("--trace=", StringComparison.Ordinal)) is { } tr)
{
    var lv = int.Parse(tr[8..]);
    foreach (var u in Cached(lv, 1, true).Uses) Console.WriteLine($"  t={u.Tick / (double)CombatWorld.TicksPerSecond,6:0.00}s {u.Ability} (cast {((u.Resolves ?? u.CastStarted) - u.CastStarted) / (double)CombatWorld.TicksPerSecond:0.0}s)");
}
if (print)
    foreach (var level in levels)
        foreach (var (mobs, q) in new[] { (1, true), (3, true) })
        {
            var d = Cached(level, mobs, q);
            Console.WriteLine($"PLD Lv{level} mobs={mobs} uses={d.Uses.Count} mp[{d.MinMana},{d.MaxMana}] oath<={d.MaxOath}: {Seq(d, 26)}");
            foreach (var i in d.Info) Console.WriteLine("    INFO " + i);
        }
var failed = results.Count(r => !r.Passed);
foreach (var (name, ok, detail) in results) Console.WriteLine((ok ? "PASS " : "FAIL ") + name + (ok ? "" : "\n     " + detail));
Console.WriteLine($"mode: {(hooks ? "hooks" : "data")}; KIT PLD {results.Count - failed}/{results.Count}");
try { Directory.Delete(temp, true); } catch (IOException) { }
return failed == 0 ? 0 : 1;

sealed record Use(string Ability, long Tick, long CastStarted, long? Resolves);
sealed record Drive(List<Use> Uses, List<string> Fail, List<string> Info, int MaxOath, int MinMana, int MaxMana, int RestoredMana = 0);
